import hashlib
import random
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Header, Request, status
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_optional_current_auth_context
from app.models.banner import BannerEvent, PromotionalBanner
from app.schemas.banner import (
    BannerEventCreate,
    BannerEventResponse,
    BannerResponse,
)

router = APIRouter()


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _hash_ip(ip: Optional[str]) -> Optional[str]:
    if not ip:
        return None
    return hashlib.sha256(ip.strip().encode("utf-8")).hexdigest()[:32]


def _eligible_banners_query():
    now = _utc_now()
    return select(PromotionalBanner).where(
        PromotionalBanner.is_active == True,  # noqa: E712
        or_(
            PromotionalBanner.start_time.is_(None),
            PromotionalBanner.start_time <= now,
        ),
        or_(
            PromotionalBanner.end_time.is_(None),
            PromotionalBanner.end_time >= now,
        ),
    )


@router.get("", response_model=List[BannerResponse])
async def list_active_banners(
    db: AsyncSession = Depends(get_db),
) -> Any:
    """List all currently eligible, active promotional banners.
    Returns empty list when global promotional_banners_enabled switch is OFF.
    """
    # Global master switch check
    from sqlalchemy import select as _select
    from app.models.config import AppConfig
    cfg_res = await db.execute(_select(AppConfig).where(AppConfig.id == 1))
    cfg = cfg_res.scalar_one_or_none()
    if cfg and not cfg.promotional_banners_enabled:
        return []

    stmt = _eligible_banners_query().order_by(PromotionalBanner.created_at.desc())
    result = await db.execute(stmt)
    banners = result.scalars().all()
    return [BannerResponse.model_validate(b) for b in banners]


@router.get("/random", response_model=Optional[BannerResponse])
async def get_random_banner(
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Fetch a single randomly selected eligible promotional banner.
    Returns null when global switch is OFF.
    """
    from sqlalchemy import select as _select
    from app.models.config import AppConfig
    cfg_res = await db.execute(_select(AppConfig).where(AppConfig.id == 1))
    cfg = cfg_res.scalar_one_or_none()
    if cfg and not cfg.promotional_banners_enabled:
        return None

    stmt = _eligible_banners_query()
    result = await db.execute(stmt)
    banners = result.scalars().all()

    if not banners:
        return None

    selected = random.choice(banners)
    return BannerResponse.model_validate(selected)


@router.post("/{banner_id}/impression", response_model=BannerEventResponse)
async def record_banner_impression(
    banner_id: uuid.UUID,
    payload: Optional[BannerEventCreate] = None,
    request: Request = None,
    idempotency_header: Optional[str] = Header(None, alias="X-Idempotency-Key"),
    db: AsyncSession = Depends(get_db),
    ctx: Optional[Any] = Depends(get_optional_current_auth_context),
) -> Any:
    """Record an impression telemetry event for a promotional banner with anti-spam deduplication."""
    return await _record_event(
        banner_id=banner_id,
        event_type="impression",
        payload=payload,
        request=request,
        idempotency_header=idempotency_header,
        db=db,
        ctx=ctx,
        debounce_seconds=5,
    )


@router.post("/{banner_id}/click", response_model=BannerEventResponse)
async def record_banner_click(
    banner_id: uuid.UUID,
    payload: Optional[BannerEventCreate] = None,
    request: Request = None,
    idempotency_header: Optional[str] = Header(None, alias="X-Idempotency-Key"),
    db: AsyncSession = Depends(get_db),
    ctx: Optional[Any] = Depends(get_optional_current_auth_context),
) -> Any:
    """Record a click telemetry event for a promotional banner with anti-spam deduplication."""
    return await _record_event(
        banner_id=banner_id,
        event_type="click",
        payload=payload,
        request=request,
        idempotency_header=idempotency_header,
        db=db,
        ctx=ctx,
        debounce_seconds=2,
    )


async def _record_event(
    banner_id: uuid.UUID,
    event_type: str,
    payload: Optional[BannerEventCreate],
    request: Optional[Request],
    idempotency_header: Optional[str],
    db: AsyncSession,
    ctx: Optional[Any],
    debounce_seconds: int = 5,
) -> BannerEventResponse:
    # 1. Verify banner exists
    b_res = await db.execute(
        select(PromotionalBanner).where(PromotionalBanner.id == banner_id)
    )
    banner = b_res.scalar_one_or_none()
    if not banner:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Promotional banner not found.",
        )

    # 2. Extract identity & telemetry metadata
    effective_idempotency = (
        (payload.idempotency_key if payload and payload.idempotency_key else None)
        or idempotency_header
    )
    session_id = payload.session_id if payload else None
    client_ip = request.client.host if request and request.client else None
    ip_hash = _hash_ip(client_ip)
    user_id = ctx.user.id if ctx and not ctx.is_guest and ctx.user else None

    now = _utc_now()
    cutoff_time = now - timedelta(seconds=debounce_seconds)

    # 3. Deduplication Check (Idempotency Key or IP debounce window)
    if effective_idempotency:
        dup_stmt = select(BannerEvent).where(
            BannerEvent.banner_id == banner_id,
            BannerEvent.event_type == event_type,
            BannerEvent.idempotency_key == effective_idempotency,
        )
        dup_res = await db.execute(dup_stmt)
        existing = dup_res.scalar_one_or_none()
        if existing:
            return BannerEventResponse(
                status="duplicate_ignored",
                event_type=event_type,
                banner_id=banner_id,
                event_id=existing.id,
            )
    elif ip_hash:
        debounce_stmt = select(BannerEvent).where(
            BannerEvent.banner_id == banner_id,
            BannerEvent.event_type == event_type,
            BannerEvent.ip_hash == ip_hash,
            BannerEvent.created_at >= cutoff_time,
        )
        deb_res = await db.execute(debounce_stmt)
        existing = deb_res.scalars().first()
        if existing:
            return BannerEventResponse(
                status="duplicate_ignored",
                event_type=event_type,
                banner_id=banner_id,
                event_id=existing.id,
            )

    # 4. Ingest Event
    new_event = BannerEvent(
        banner_id=banner_id,
        event_type=event_type,
        user_id=user_id,
        session_id=session_id,
        ip_hash=ip_hash,
        idempotency_key=effective_idempotency,
    )
    db.add(new_event)
    await db.commit()
    await db.refresh(new_event)

    return BannerEventResponse(
        status="recorded",
        event_type=event_type,
        banner_id=banner_id,
        event_id=new_event.id,
    )

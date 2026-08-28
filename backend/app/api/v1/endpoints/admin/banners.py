"""Admin management and SQL-aggregated analytics for promotional banners."""
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import case, delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, get_db
from app.models.banner import BannerEvent, PromotionalBanner
from app.models.user import User
from app.schemas.banner import (
    BannerAnalyticsItem,
    BannerAnalyticsSummary,
    BannerCreate,
    BannerResponse,
    BannerUpdate,
)
from app.services.audit_service import log_admin_action

router = APIRouter()


def _get_period_cutoff(period: str) -> Optional[datetime]:
    now = datetime.now(timezone.utc)
    p = period.lower().strip()
    if p == "today":
        return datetime(now.year, now.month, now.day, tzinfo=timezone.utc)
    elif p == "7d":
        return now - timedelta(days=7)
    elif p == "30d":
        return now - timedelta(days=30)
    elif p in ("12m", "1y", "365d"):
        return now - timedelta(days=365)
    return None  # "all"


@router.get("", response_model=List[BannerResponse])
async def list_banners_admin(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """List all promotional banners with lifetime metrics (impressions, clicks, CTR) using a single SQL query."""
    event_counts = (
        select(
            BannerEvent.banner_id,
            func.count(case((BannerEvent.event_type == "impression", 1))).label("impressions"),
            func.count(case((BannerEvent.event_type == "click", 1))).label("clicks"),
        )
        .group_by(BannerEvent.banner_id)
        .subquery()
    )

    stmt = (
        select(
            PromotionalBanner,
            func.coalesce(event_counts.c.impressions, 0).label("impressions"),
            func.coalesce(event_counts.c.clicks, 0).label("clicks"),
        )
        .outerjoin(event_counts, PromotionalBanner.id == event_counts.c.banner_id)
        .order_by(PromotionalBanner.created_at.desc())
    )
    result = await db.execute(stmt)
    rows = result.all()

    response_list = []
    for banner, imp, clk in rows:
        ctr = round((clk / imp * 100), 2) if imp > 0 else 0.0
        resp = BannerResponse.model_validate(banner)
        resp.impressions_count = imp
        resp.clicks_count = clk
        resp.ctr = ctr
        response_list.append(resp)

    return response_list


@router.post("", response_model=BannerResponse, status_code=status.HTTP_201_CREATED)
async def create_banner(
    payload: BannerCreate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Create a new promotional banner."""
    new_banner = PromotionalBanner(
        title=payload.title,
        media_url=payload.media_url,
        media_type=payload.media_type,
        destination_url=payload.destination_url,
        is_active=payload.is_active,
        start_time=payload.start_time,
        end_time=payload.end_time,
    )
    db.add(new_banner)
    await db.commit()
    await db.refresh(new_banner)

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="create_promotional_banner",
        target_type="banner",
        target_id=str(new_banner.id),
        details=f"Created promotional banner '{new_banner.title}'.",
    )

    resp = BannerResponse.model_validate(new_banner)
    resp.impressions_count = 0
    resp.clicks_count = 0
    resp.ctr = 0.0
    return resp


@router.get("/analytics", response_model=BannerAnalyticsSummary)
async def get_banner_analytics(
    period: str = Query("30d", description="Time period: 'today', '7d', '30d', '12m', 'all'"),
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Get platform-wide and per-banner aggregated impressions, clicks, and CTR (No N+1 queries)."""
    cutoff = _get_period_cutoff(period)

    # 1. Base Event subquery with period filter
    event_filter = []
    if cutoff:
        event_filter.append(BannerEvent.created_at >= cutoff)

    event_counts = (
        select(
            BannerEvent.banner_id,
            func.count(case((BannerEvent.event_type == "impression", 1))).label("impressions"),
            func.count(case((BannerEvent.event_type == "click", 1))).label("clicks"),
        )
        .where(*event_filter)
        .group_by(BannerEvent.banner_id)
        .subquery()
    )

    # 2. Join with PromotionalBanner
    stmt = (
        select(
            PromotionalBanner,
            func.coalesce(event_counts.c.impressions, 0).label("impressions"),
            func.coalesce(event_counts.c.clicks, 0).label("clicks"),
        )
        .outerjoin(event_counts, PromotionalBanner.id == event_counts.c.banner_id)
        .order_by(PromotionalBanner.created_at.desc())
    )
    result = await db.execute(stmt)
    rows = result.all()

    total_imp = 0
    total_clk = 0
    banner_items = []

    for banner, imp, clk in rows:
        ctr = round((clk / imp * 100), 2) if imp > 0 else 0.0
        total_imp += imp
        total_clk += clk

        banner_items.append(
            BannerAnalyticsItem(
                banner_id=banner.id,
                title=banner.title,
                media_url=banner.media_url,
                media_type=banner.media_type,
                destination_url=banner.destination_url,
                is_active=banner.is_active,
                impressions=imp,
                clicks=clk,
                ctr=ctr,
            )
        )

    avg_ctr = round((total_clk / total_imp * 100), 2) if total_imp > 0 else 0.0

    return BannerAnalyticsSummary(
        period=period,
        total_impressions=total_imp,
        total_clicks=total_clk,
        average_ctr=avg_ctr,
        banners=banner_items,
    )


@router.get("/{banner_id}", response_model=BannerResponse)
async def get_banner(
    banner_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Get banner details by ID."""
    b_res = await db.execute(
        select(PromotionalBanner).where(PromotionalBanner.id == banner_id)
    )
    banner = b_res.scalar_one_or_none()
    if not banner:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Promotional banner not found.",
        )

    # Fetch event counts
    c_res = await db.execute(
        select(
            func.count(case((BannerEvent.event_type == "impression", 1))).label("impressions"),
            func.count(case((BannerEvent.event_type == "click", 1))).label("clicks"),
        ).where(BannerEvent.banner_id == banner_id)
    )
    imp, clk = c_res.one()
    ctr = round((clk / imp * 100), 2) if imp > 0 else 0.0

    resp = BannerResponse.model_validate(banner)
    resp.impressions_count = imp
    resp.clicks_count = clk
    resp.ctr = ctr
    return resp


@router.put("/{banner_id}", response_model=BannerResponse)
async def update_banner(
    banner_id: uuid.UUID,
    payload: BannerUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Update promotional banner details."""
    b_res = await db.execute(
        select(PromotionalBanner).where(PromotionalBanner.id == banner_id)
    )
    banner = b_res.scalar_one_or_none()
    if not banner:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Promotional banner not found.",
        )

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(banner, field, value)

    await db.commit()
    await db.refresh(banner)

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="update_promotional_banner",
        target_type="banner",
        target_id=str(banner.id),
        details=f"Updated promotional banner '{banner.title}'.",
    )

    return await get_banner(banner_id=banner_id, db=db, admin_user=admin_user)


@router.patch("/{banner_id}/toggle", response_model=BannerResponse)
async def toggle_banner_active(
    banner_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Toggle active status of a promotional banner."""
    b_res = await db.execute(
        select(PromotionalBanner).where(PromotionalBanner.id == banner_id)
    )
    banner = b_res.scalar_one_or_none()
    if not banner:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Promotional banner not found.",
        )

    banner.is_active = not banner.is_active
    await db.commit()
    await db.refresh(banner)

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="toggle_promotional_banner",
        target_type="banner",
        target_id=str(banner.id),
        details=f"Set banner '{banner.title}' active status to {banner.is_active}.",
    )

    return await get_banner(banner_id=banner_id, db=db, admin_user=admin_user)


@router.delete("/{banner_id}")
async def delete_banner(
    banner_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Delete a promotional banner and its associated events."""
    b_res = await db.execute(
        select(PromotionalBanner).where(PromotionalBanner.id == banner_id)
    )
    banner = b_res.scalar_one_or_none()
    if not banner:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Promotional banner not found.",
        )

    await db.delete(banner)
    await db.commit()

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="delete_promotional_banner",
        target_type="banner",
        target_id=str(banner_id),
        details=f"Deleted promotional banner '{banner.title}'.",
    )

    return {"message": "Promotional banner deleted successfully."}

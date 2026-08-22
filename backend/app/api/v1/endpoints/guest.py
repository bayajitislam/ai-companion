import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_optional_current_user
from app.core.rate_limit import limiter
from app.core.security import create_guest_access_token
from app.db.session import get_db
from app.models.character import Character
from app.models.config import AppConfig
from app.models.guest import AnalyticsEvent, GuestSession
from app.models.user import User
from app.schemas.guest import (
    AnalyticsEventCreate,
    GuestChatRequest,
    GuestChatResponse,
    GuestSessionCreate,
    GuestSessionResponse,
)

router = APIRouter()


def hash_guest_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@router.post("/session", response_model=GuestSessionResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("20/minute")
async def create_guest_session(
    request: Request,
    body: Optional[GuestSessionCreate] = None,
    db: AsyncSession = Depends(get_db),
):
    """Create or resume an anonymous guest session by device_uuid, returning JWT guest token."""
    # Check if guest experience is enabled
    config_result = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    app_config = config_result.scalar_one_or_none()
    if not app_config:
        app_config = AppConfig(id=1)
        db.add(app_config)
        await db.commit()
        await db.refresh(app_config)

    if not app_config.guest_experience_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Guest experience is currently disabled. Please create an account to start chatting.",
        )

    guest_replies_limit = app_config.guest_ai_replies_limit if app_config else 1

    # Locate active featured guest waifu characters
    feat_result = await db.execute(
        select(Character).where(
            Character.is_featured == True, Character.is_active == True
        )
    )
    featured_characters = feat_result.scalars().all()

    if not featured_characters:
        fallback_result = await db.execute(
            select(Character).where(Character.is_public == True, Character.is_active == True)
        )
        featured_characters = fallback_result.scalars().all()

    featured_char_ids = [c.id for c in featured_characters]
    featured_char_id = featured_char_ids[0] if featured_char_ids else None

    now = datetime.now(timezone.utc)
    expires = now + timedelta(days=30)

    device_uuid_val = body.device_uuid.strip() if body and body.device_uuid and body.device_uuid.strip() else None

    # Check for existing guest session by device_uuid
    existing_session = None
    if device_uuid_val:
        sess_res = await db.execute(
            select(GuestSession).where(
                GuestSession.device_uuid == device_uuid_val,
                GuestSession.expires_at > now,
            ).order_by(GuestSession.created_at.desc())
        )
        existing_session = sess_res.scalars().first()

    if existing_session:
        already_converted = existing_session.converted_user_id is not None
        
        # Rotate/refresh token hash securely
        raw_guest_token = f"gst_{uuid.uuid4().hex}_{secrets.token_urlsafe(16)}"
        existing_session.guest_token_hash = hash_guest_token(raw_guest_token)
        existing_session.last_seen_at = now
        await db.commit()
        await db.refresh(existing_session)

        access_token = create_guest_access_token(
            guest_id=existing_session.id,
            guest_token=raw_guest_token,
        )

        remaining_replies = max(0, guest_replies_limit - existing_session.ai_replies_used)

        return GuestSessionResponse(
            access_token=access_token,
            token_type="bearer",
            guest_token=raw_guest_token,
            guest_id=existing_session.id,
            device_uuid=device_uuid_val,
            already_converted=already_converted,
            featured_character_id=featured_char_id,
            featured_character_ids=featured_char_ids,
            guest_ai_replies_remaining=remaining_replies,
            expires_at=existing_session.expires_at,
        )

    # Generate new guest session
    raw_guest_token = f"gst_{uuid.uuid4().hex}_{secrets.token_urlsafe(16)}"
    token_hash = hash_guest_token(raw_guest_token)

    # Safely validate first_character_id against database to prevent Foreign Key 500 errors
    first_char_id = body.first_character_id if body and body.first_character_id else featured_char_id
    if first_char_id:
        char_check = await db.execute(
            select(Character.id).where(Character.id == first_char_id)
        )
        if not char_check.scalar_one_or_none():
            first_char_id = featured_char_id

    guest_session = GuestSession(
        guest_token_hash=token_hash,
        device_uuid=device_uuid_val,
        ai_replies_used=0,
        first_character_id=first_char_id,
        created_at=now,
        last_seen_at=now,
        expires_at=expires,
    )
    db.add(guest_session)
    await db.commit()
    await db.refresh(guest_session)

    access_token = create_guest_access_token(
        guest_id=guest_session.id,
        guest_token=raw_guest_token,
    )

    return GuestSessionResponse(
        access_token=access_token,
        token_type="bearer",
        guest_token=raw_guest_token,
        guest_id=guest_session.id,
        device_uuid=device_uuid_val,
        already_converted=False,
        featured_character_id=featured_char_id,
        featured_character_ids=featured_char_ids,
        guest_ai_replies_remaining=max(0, guest_replies_limit - guest_session.ai_replies_used),
        expires_at=guest_session.expires_at,
    )


@router.post("/chat", response_model=GuestChatResponse)
@limiter.limit("10/minute")
async def guest_chat(
    request: Request,
    req: GuestChatRequest,
    db: AsyncSession = Depends(get_db),
):
    """Anonymous guest chat endpoint with limited waifu AI reply quota."""
    config_result = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    app_config = config_result.scalar_one_or_none()

    if app_config and not app_config.guest_experience_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Guest experience is currently disabled. Please register or log in.",
            headers={"X-Error-Code": "REGISTRATION_REQUIRED"},
        )

    if app_config and not app_config.ai_generation_enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI generation service is temporarily paused by administrator.",
        )

    from app.core.quota import check_global_ai_capacity
    if app_config and await check_global_ai_capacity(db, app_config):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Global daily AI capacity limit reached. Please try again tomorrow.",
        )

    guest_replies_limit = app_config.guest_ai_replies_limit if app_config else 1

    # Hash guest token & find session with DB row lock for atomic concurrency control
    token_hash = hash_guest_token(req.guest_token)
    session_result = await db.execute(
        select(GuestSession)
        .where(GuestSession.guest_token_hash == token_hash)
        .with_for_update()
    )
    guest_session = session_result.scalar_one_or_none()

    if not guest_session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired guest token. Please start a new guest session.",
        )

    now = datetime.now(timezone.utc)
    expires_at = guest_session.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at < now:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Guest session expired. Please register to continue.",
            headers={"X-Error-Code": "REGISTRATION_REQUIRED"},
        )

    # Check character restriction
    char_result = await db.execute(
        select(Character).where(Character.id == req.character_id)
    )
    character = char_result.scalar_one_or_none()

    if not character or not character.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Character not found or inactive.",
        )

    if not character.is_featured and character.access_level != "GUEST_ALLOWED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Registration required to chat with this character. Please register or log in.",
            headers={"X-Error-Code": "REGISTRATION_REQUIRED"},
        )

    # Quota check
    if guest_session.ai_replies_used >= guest_replies_limit:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Guest trial reply limit reached. Please register or log in to unlock unlimited conversations.",
            headers={"X-Error-Code": "GUEST_QUOTA_EXCEEDED"},
        )

    # Generate AI response
    try:
        from app.services.ai_gateway import generate_companion_ai_response
        ai_res = await generate_companion_ai_response(
            provider=app_config.free_user_provider if app_config else "gemini",
            model_name=app_config.free_user_model if app_config else "gemini-3.5-flash",
            system_prompt=character.system_prompt,
            character_name=character.name,
            message_history=[],
            user_message=req.message,
            config=app_config,
        )
        reply_text = ai_res.get("content") or character.greeting or "Hello! Ready to chat?"
    except Exception:
        reply_text = character.greeting or "Hello! I am excited to talk with you!"

    # Update guest session & record event
    guest_session.ai_replies_used += 1
    guest_session.last_seen_at = now
    if not guest_session.first_character_id:
        guest_session.first_character_id = character.id

    analytics_ev = AnalyticsEvent(
        event_name="guest_ai_response_generated",
        guest_session_id=guest_session.id,
        character_id=character.id,
        created_at=now,
    )
    db.add(analytics_ev)
    await db.commit()

    remaining = max(0, guest_replies_limit - guest_session.ai_replies_used)

    return GuestChatResponse(
        character_id=character.id,
        character_name=character.name,
        reply=reply_text,
        guest_ai_replies_remaining=remaining,
        registration_required=(remaining == 0),
    )


@router.post("/analytics", status_code=status.HTTP_201_CREATED)
async def record_analytics_event(
    req: AnalyticsEventCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Record high-value guest or user conversion analytics event."""
    guest_session_id = None
    if req.guest_token:
        token_hash = hash_guest_token(req.guest_token)
        sess_result = await db.execute(
            select(GuestSession).where(GuestSession.guest_token_hash == token_hash)
        )
        guest_session = sess_result.scalar_one_or_none()
        if guest_session:
            guest_session_id = guest_session.id

    import json
    metadata_str = json.dumps(req.metadata_json) if req.metadata_json else None

    event = AnalyticsEvent(
        event_name=req.event_name,
        guest_session_id=guest_session_id,
        user_id=current_user.id if current_user else None,
        character_id=req.character_id,
        metadata_json=metadata_str,
        created_at=datetime.now(timezone.utc),
    )
    db.add(event)
    await db.commit()
    return {"status": "recorded", "event_id": str(event.id)}

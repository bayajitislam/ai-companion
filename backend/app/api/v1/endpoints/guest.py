import asyncio
import hashlib
import logging
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_optional_current_auth_context, get_optional_current_user
from app.core.config import settings
from app.core.rate_limit import limiter
from app.core.security import create_guest_access_token
from app.db.session import AsyncSessionLocal, get_db
from app.models.character import Character
from app.models.config import AppConfig
from app.models.guest import AnalyticsEvent, GuestSession
from app.models.user import User
from app.schemas.guest import (
    AnalyticsEventCreate,
    GuestSessionCreate,
    GuestSessionResponse,
)
from app.services.fcm_service import send_fcm_notification

logger = logging.getLogger(__name__)

router = APIRouter()


async def schedule_guest_followup_notification(guest_session_id: uuid.UUID, delay_seconds: int = 300):
    """Wait 5 minutes and send a push notification if the guest has not yet registered an account."""
    if getattr(settings, "ENVIRONMENT", "").lower() in ["testing", "test"]:
        return
    try:
        if delay_seconds > 0:
            await asyncio.sleep(delay_seconds)
    except asyncio.CancelledError:
        return

    async with AsyncSessionLocal() as db:
        try:
            sess_res = await db.execute(select(GuestSession).where(GuestSession.id == guest_session_id))
            guest_session = sess_res.scalar_one_or_none()
            if not guest_session or guest_session.converted_user_id is not None:
                logger.info(f"[GUEST PUSH] Guest {guest_session_id} converted or deleted. Skipping follow-up notification.")
                return

            user_res = await db.execute(select(User).where(User.id == guest_session_id))
            guest_user = user_res.scalar_one_or_none()
            if not guest_user or not guest_user.fcm_token or not guest_user.push_notifications_enabled:
                logger.info(f"[GUEST PUSH] Guest {guest_session_id} has no registered FCM token or disabled push.")
                return

            title = "Lashara is waiting for you 💕"
            body = "Hey! I'm still here... Come chat with me and create your account to save our memories!"
            data_payload = {"target_screen": "/chats", "guest_followup": "true"}

            sent = await send_fcm_notification(
                fcm_token=guest_user.fcm_token,
                title=title,
                body=body,
                data_payload=data_payload,
            )
            if sent:
                logger.info(f"[GUEST PUSH SUCCESS] 5-min follow-up notification dispatched to guest {guest_session_id}.")
        except asyncio.CancelledError:
            return
        except Exception as e:
            logger.error(f"[GUEST PUSH ERROR] Error sending 5-min guest notification: {e}")


def hash_guest_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@router.post("/session", response_model=GuestSessionResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("20/minute")
async def create_guest_session(
    request: Request,
    background_tasks: BackgroundTasks,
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
        
        # Ensure a guest user record exists in users table to satisfy foreign keys
        guest_user = await db.scalar(select(User).where(User.id == existing_session.id))
        if not guest_user:
            guest_user = User(
                id=existing_session.id,
                email=f"guest_{existing_session.id.hex[:12]}@lashara.guest",
                hashed_password=f"guest_hash_{secrets.token_hex(16)}",
                full_name="Stranger!",
                is_active=True,
                is_verified=False,
                is_premium=False,
                created_at=now,
            )
            db.add(guest_user)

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
    new_guest_id = uuid.uuid4()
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

    # Provision matching User record for foreign key compatibility
    guest_user = User(
        id=new_guest_id,
        email=f"guest_{new_guest_id.hex[:12]}@lashara.guest",
        hashed_password=f"guest_hash_{secrets.token_hex(16)}",
        full_name="Stranger!",
        is_active=True,
        is_verified=False,
        is_premium=False,
        created_at=now,
    )
    db.add(guest_user)

    guest_session = GuestSession(
        id=new_guest_id,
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

    # Schedule 5-minute follow-up push notification for non-converted guest
    background_tasks.add_task(schedule_guest_followup_notification, guest_session.id, 300)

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

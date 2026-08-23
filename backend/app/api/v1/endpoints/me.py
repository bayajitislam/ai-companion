from datetime import datetime, timezone
from typing import Any, Optional
from fastapi import APIRouter, Depends, Header, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    get_current_active_user,
    get_db,
    get_optional_current_auth_context,
    get_optional_current_user,
    get_system_config,
)
from app.core.quota import get_start_of_day_utc, get_user_daily_quota_status
from app.models.config import AppConfig
from app.models.conversation import Conversation
from app.models.guest import GuestSession
from app.models.message import Message
from app.models.user import User
from app.schemas.user import UnifiedUserProfileResponse, UserResponse, UserUpdate

router = APIRouter()


@router.get("/me", response_model=UnifiedUserProfileResponse)
async def get_current_user_profile(
    request: Request,
    db: AsyncSession = Depends(get_db),
    ctx: Optional[Any] = Depends(get_optional_current_auth_context),
    x_guest_token: Optional[str] = Header(None, alias="X-Guest-Token"),
    guest_token: Optional[str] = Query(None),
) -> Any:
    """Fetch current unified profile & widget status for registered users, guests, or anonymous visitors."""
    config = await get_system_config(db)
    start_of_day = get_start_of_day_utc()

    current_user = ctx.user if ctx and not ctx.is_guest else None

    # 1. Registered Authenticated User Flow
    if current_user:
        quota_info = await get_user_daily_quota_status(db, current_user, config)

        # Compute today's estimated AI cost in USD incurred by this user
        cost_res = await db.execute(
            select(func.sum(Message.cost_usd))
            .join(Conversation, Message.conversation_id == Conversation.id)
            .where(
                Conversation.user_id == current_user.id,
                Message.sender == "user",
                Message.created_at >= start_of_day,
            )
        )
        total_cost = cost_res.scalar() or 0.0

        # Check if user converted from a guest session
        is_converted = current_user.signup_guest_session_id is not None

        return UnifiedUserProfileResponse(
            id=str(current_user.id),
            is_guest=False,
            email=current_user.email,
            full_name=current_user.full_name or current_user.email.split("@")[0],
            avatar_url=current_user.avatar_url,
            is_verified=current_user.is_verified,
            is_premium=current_user.is_premium,
            is_superuser=current_user.is_superuser,
            created_at=current_user.created_at,
            messages_sent_today=quota_info["messages_sent_today"],
            base_daily_limit=quota_info["base_daily_limit"],
            bonus_messages_today=quota_info["bonus_messages_today"],
            total_allowed_today=quota_info["total_allowed_today"],
            remaining_messages_today=quota_info["remaining_messages_today"],
            is_unlimited=quota_info["is_unlimited"],
            estimated_ai_cost_today_usd=round(float(total_cost), 6),
            rewarded_ads_enabled=quota_info["rewarded_ads_enabled"],
            rewarded_ad_bonus_per_view=quota_info["rewarded_ad_bonus_per_view"],
            guest_session_id=str(current_user.signup_guest_session_id) if current_user.signup_guest_session_id else None,
            is_converted_guest=is_converted,
        )

    # 2. Guest Session Flow
    guest_session = ctx.guest_session if ctx and ctx.is_guest else None
    raw_token = x_guest_token or guest_token or (ctx.guest_token if ctx else None)
    if not guest_session and raw_token:
        from app.api.v1.endpoints.guest import hash_guest_token
        token_hash = hash_guest_token(raw_token)
        sess_res = await db.execute(
            select(GuestSession).where(GuestSession.guest_token_hash == token_hash)
        )
        guest_session = sess_res.scalar_one_or_none()

    if guest_session:
            guest_limit = config.guest_ai_replies_limit if config else 1
            replies_used = guest_session.ai_replies_used
            remaining = max(0, guest_limit - replies_used)

            return UnifiedUserProfileResponse(
                id=str(guest_session.id),
                is_guest=True,
                email=None,
                full_name="Stranger!",
                is_verified=False,
                is_premium=False,
                is_superuser=False,
                created_at=guest_session.created_at,
                messages_sent_today=replies_used,
                base_daily_limit=guest_limit,
                bonus_messages_today=0,
                total_allowed_today=guest_limit,
                remaining_messages_today=remaining,
                is_unlimited=False,
                estimated_ai_cost_today_usd=0.0,
                rewarded_ads_enabled=config.rewarded_ads_enabled if config else True,
                rewarded_ad_bonus_per_view=config.rewarded_ad_bonus_messages if config else 5,
                guest_token=raw_token,
                guest_session_id=str(guest_session.id),
                is_converted_guest=guest_session.converted_user_id is not None,
            )

    # 3. Anonymous Unauthenticated Fallback Flow
    guest_limit = config.guest_ai_replies_limit if config else 1
    return UnifiedUserProfileResponse(
        id="anonymous_guest",
        is_guest=True,
        email=None,
        full_name="Stranger!",
        is_verified=False,
        is_premium=False,
        is_superuser=False,
        created_at=None,
        messages_sent_today=0,
        base_daily_limit=guest_limit,
        bonus_messages_today=0,
        total_allowed_today=guest_limit,
        remaining_messages_today=guest_limit,
        is_unlimited=False,
        estimated_ai_cost_today_usd=0.0,
        rewarded_ads_enabled=config.rewarded_ads_enabled if config else True,
        rewarded_ad_bonus_per_view=config.rewarded_ad_bonus_messages if config else 5,
        guest_token=None,
        guest_session_id=None,
        is_converted_guest=False,
    )


@router.put("/me", response_model=UnifiedUserProfileResponse)
async def update_current_user_profile(
    user_in: UserUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Update profile information (full_name, avatar_url) for authenticated user."""
    if user_in.full_name is not None:
        current_user.full_name = user_in.full_name.strip() if user_in.full_name else None
    if user_in.avatar_url is not None:
        current_user.avatar_url = user_in.avatar_url

    db.add(current_user)
    await db.commit()
    await db.refresh(current_user)

    config = await get_system_config(db)
    quota_info = await get_user_daily_quota_status(db, current_user, config)
    is_converted = current_user.signup_guest_session_id is not None

    return UnifiedUserProfileResponse(
        id=str(current_user.id),
        is_guest=False,
        email=current_user.email,
        full_name=current_user.full_name or current_user.email.split("@")[0],
        avatar_url=current_user.avatar_url,
        is_verified=current_user.is_verified,
        is_premium=current_user.is_premium,
        is_superuser=current_user.is_superuser,
        created_at=current_user.created_at,
        messages_sent_today=quota_info["messages_sent_today"],
        base_daily_limit=quota_info["base_daily_limit"],
        bonus_messages_today=quota_info["bonus_messages_today"],
        total_allowed_today=quota_info["total_allowed_today"],
        remaining_messages_today=quota_info["remaining_messages_today"],
        is_unlimited=quota_info["is_unlimited"],
        estimated_ai_cost_today_usd=0.0,
        rewarded_ads_enabled=quota_info["rewarded_ads_enabled"],
        rewarded_ad_bonus_per_view=quota_info["rewarded_ad_bonus_per_view"],
        guest_session_id=str(current_user.signup_guest_session_id) if current_user.signup_guest_session_id else None,
        is_converted_guest=is_converted,
    )


@router.delete("/me", status_code=status.HTTP_200_OK)
async def delete_current_user_account(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Permanently delete authenticated user account and all personal data (Google Play compliant)."""
    await db.delete(current_user)
    await db.commit()
    return {"message": "Account and all associated personal data have been permanently deleted."}

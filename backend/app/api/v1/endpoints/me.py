from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from app.core.security import get_password_hash
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    AuthContext,
    get_current_active_user,
    get_current_auth_context,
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
    now_utc = datetime.now(timezone.utc)
    next_reset_utc = (now_utc + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    reset_seconds_remaining = max(0, int((next_reset_utc - now_utc).total_seconds()))

    current_user = ctx.user if ctx and not ctx.is_guest else None

    # 1. Registered Authenticated User Flow
    if current_user:
        # Update and evaluate daily login streak & 7-day milestone rewards
        today_date = now_utc.date()
        if current_user.last_active_date is None:
            current_user.current_streak_days = 1
            current_user.last_active_date = today_date
            await db.commit()
        elif current_user.last_active_date == today_date - timedelta(days=1):
            current_user.current_streak_days += 1
            current_user.last_active_date = today_date
            if current_user.current_streak_days % 7 == 0:
                # 7-Day Streak Milestone Reward: Grant +10 Bonus Messages
                from app.models.daily_bonus import UserDailyBonus
                bonus_record = await db.execute(
                    select(UserDailyBonus).where(
                        UserDailyBonus.user_id == current_user.id,
                        UserDailyBonus.bonus_date == today_date,
                    )
                )
                existing_bonus = bonus_record.scalar_one_or_none()
                if existing_bonus:
                    existing_bonus.bonus_messages += 10
                else:
                    new_bonus = UserDailyBonus(
                        user_id=current_user.id,
                        bonus_date=today_date,
                        bonus_messages=10,
                    )
                    db.add(new_bonus)
            await db.commit()
        elif current_user.last_active_date < today_date - timedelta(days=1):
            current_user.current_streak_days = 1
            current_user.last_active_date = today_date
            await db.commit()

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

        # Compute total favorited companions count
        from app.models.favorite import UserFavorite
        fav_res = await db.execute(
            select(func.count(UserFavorite.id)).where(UserFavorite.user_id == current_user.id)
        )
        favorites_count = fav_res.scalar_one()

        # Compute total user messages sent across all time
        total_msg_res = await db.execute(
            select(func.count(Message.id))
            .join(Conversation, Message.conversation_id == Conversation.id)
            .where(
                Conversation.user_id == current_user.id,
                Message.sender == "user",
            )
        )
        total_messages_sent = total_msg_res.scalar_one()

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
            deletion_scheduled_at=current_user.deletion_scheduled_at,
            messages_sent_today=quota_info["messages_sent_today"],
            base_daily_limit=quota_info["base_daily_limit"],
            bonus_messages_today=quota_info["bonus_messages_today"],
            total_allowed_today=quota_info["total_allowed_today"],
            remaining_messages_today=quota_info["remaining_messages_today"],
            is_unlimited=quota_info["is_unlimited"],
            estimated_ai_cost_today_usd=round(float(total_cost), 6),
            rewarded_ads_enabled=quota_info["rewarded_ads_enabled"],
            rewarded_ad_bonus_per_view=quota_info["rewarded_ad_bonus_per_view"],
            favorites_count=favorites_count,
            total_messages_sent=total_messages_sent,
            daily_streak_days=current_user.current_streak_days,
            reset_seconds_remaining=reset_seconds_remaining,
            guest_session_id=str(current_user.signup_guest_session_id) if current_user.signup_guest_session_id else None,
            is_converted_guest=is_converted,
            is_google_user=current_user.google_id is not None,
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
                avatar_url=config.guest_avatar_url if config else None,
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
                favorites_count=0,
                total_messages_sent=replies_used,
                daily_streak_days=1,
                reset_seconds_remaining=reset_seconds_remaining,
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
        avatar_url=config.guest_avatar_url if config else None,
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
        favorites_count=0,
        total_messages_sent=0,
        daily_streak_days=1,
        reset_seconds_remaining=reset_seconds_remaining,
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
    if user_in.password:
        if len(user_in.password) < 8:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must be at least 8 characters long.",
            )
        current_user.hashed_password = get_password_hash(user_in.password)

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
    """Schedule account for deletion with 30-day grace period. User can log back in within 30 days to cancel."""
    now_utc = datetime.now(timezone.utc)
    permanent_deletion_at = now_utc + timedelta(days=30)

    current_user.is_active = False
    current_user.deletion_scheduled_at = now_utc
    await db.commit()

    return {
        "detail": "Account scheduled for deletion in 30 days. Log in anytime before then to restore your account.",
        "deletion_scheduled_at": now_utc.isoformat(),
        "permanent_deletion_at": permanent_deletion_at.isoformat(),
    }


@router.post("/me/device-token", status_code=status.HTTP_200_OK)
async def register_device_fcm_token(
    payload: dict,
    db: AsyncSession = Depends(get_db),
    auth_ctx: AuthContext = Depends(get_current_auth_context),
) -> Any:
    """Register or update device FCM token and push notification preference for authenticated user or guest."""
    token = payload.get("fcm_token")
    enabled = payload.get("push_enabled", True)

    target_user = auth_ctx.user
    if not target_user and auth_ctx.guest_session:
        res = await db.execute(select(User).where(User.id == auth_ctx.guest_session.id))
        target_user = res.scalar_one_or_none()

    if target_user:
        if token and isinstance(token, str) and token.strip():
            token = token.strip()
            # Disassociate token from any other user or guest record to prevent duplicate push notifications
            await db.execute(
                update(User)
                .where(User.fcm_token == token, User.id != target_user.id)
                .values(fcm_token=None)
            )

        target_user.fcm_token = token
        target_user.push_notifications_enabled = enabled
        await db.commit()
    return {"detail": "Device token updated successfully", "push_enabled": enabled}


@router.delete("/me/device-token", status_code=status.HTTP_200_OK)
async def unregister_device_fcm_token(
    db: AsyncSession = Depends(get_db),
    auth_ctx: AuthContext = Depends(get_current_auth_context),
) -> Any:
    """Clear device FCM token on logout."""
    if auth_ctx.user:
        auth_ctx.user.fcm_token = None
        await db.commit()
    return {"detail": "Device token removed successfully"}


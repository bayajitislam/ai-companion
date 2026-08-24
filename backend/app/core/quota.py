from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Tuple
from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.conversation_policy import (
    ConversationUsagePolicy,
    FREE_DAILY_MESSAGES,
    MAX_REWARDED_GRANTS_PER_DAY,
    REWARDED_MESSAGES_PER_GRANT,
    VIP_DAILY_MESSAGES,
)
from app.models.config import AppConfig
from app.models.daily_bonus import UserDailyBonus
from app.models.guest import AnalyticsEvent
from app.models.message import Message
from app.models.conversation import Conversation
from app.models.user import User


def get_start_of_day_utc() -> datetime:
    now = datetime.now(timezone.utc)
    return datetime(now.year, now.month, now.day, tzinfo=timezone.utc)


def get_next_reset_utc() -> datetime:
    return get_start_of_day_utc() + timedelta(days=1)


async def check_global_ai_capacity(
    db: AsyncSession,
    config: AppConfig,
) -> None:
    """Verify system-wide emergency AI kill-switch and global daily message limit."""
    if not config.ai_generation_enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI generation is temporarily paused by system administrator.",
            headers={"X-Error-Code": "AI_GENERATION_DISABLED"},
        )
    if config.maintenance_mode:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="System is currently undergoing scheduled maintenance. Please check back shortly.",
            headers={"X-Error-Code": "MAINTENANCE_MODE"},
        )

    start_of_day = get_start_of_day_utc()
    msg_count = (
        await db.execute(
            select(func.count(Message.id)).where(
                Message.created_at >= start_of_day,
            )
        )
    ).scalar() or 0

    guest_count = (
        await db.execute(
            select(func.count(AnalyticsEvent.id)).where(
                AnalyticsEvent.event_name == "guest_ai_response_generated",
                AnalyticsEvent.created_at >= start_of_day,
            )
        )
    ).scalar() or 0

    total_today = msg_count + guest_count

    global_limit = getattr(config, "global_daily_ai_limit", 100000) or 100000
    if total_today >= global_limit:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Global daily AI capacity limit reached across the platform. Please try again tomorrow.",
            headers={"X-Error-Code": "GLOBAL_CAPACITY_REACHED"},
        )


async def get_user_daily_quota_status(
    db: AsyncSession,
    user: Any,
    config: AppConfig,
) -> Dict[str, Any]:
    """Calculate exact daily AI message usage, limits, and bonus allocation for a user or guest session."""
    start_of_day = get_start_of_day_utc()
    next_reset = get_next_reset_utc()
    today_date = start_of_day.date()

    rewarded_ads_enabled = getattr(config, "rewarded_ads_enabled", True) if config else True
    rewarded_ad_bonus_per_view = (getattr(config, "rewarded_ad_bonus_messages", REWARDED_MESSAGES_PER_GRANT) or REWARDED_MESSAGES_PER_GRANT) if config else REWARDED_MESSAGES_PER_GRANT

    # Check if object is GuestSession
    is_guest_session = type(user).__name__ == "GuestSession" or getattr(user, "guest_token_hash", None) is not None

    if is_guest_session:
        guest_limit = getattr(config, "guest_ai_replies_limit", 1) or 1
        used_replies = getattr(user, "ai_replies_used", 0) or 0
        remaining_guest = max(0, guest_limit - used_replies)

        return {
            "tier": "GUEST",
            "user_id": str(getattr(user, "id", "")),
            "is_premium": False,
            "is_unlimited": False,
            "messages_sent_today": used_replies,
            "base_daily_limit": guest_limit,
            "bonus_messages_today": 0,
            "total_allowed_today": guest_limit,
            "remaining_messages_today": remaining_guest,
            "reset_at": next_reset.isoformat(),
            "rewarded_ads_enabled": False,
            "rewarded_ad_bonus_per_view": rewarded_ad_bonus_per_view,
            "rewarded_grants_used": 0,
            "rewarded_grants_remaining": 0,
            "max_rewarded_grants_per_day": 0,
        }

    user_id_val = user.id if hasattr(user, "id") else user

    # 1. Server-Authoritative Entitlement Expiration Validation
    now_utc = datetime.now(timezone.utc)
    is_premium = getattr(user, "is_premium", False)
    premium_until = getattr(user, "premium_until", None)

    if is_premium and premium_until is not None:
        if premium_until.tzinfo is None:
            premium_until = premium_until.replace(tzinfo=timezone.utc)
        if now_utc > premium_until:
            is_premium = False
            user.is_premium = False
            user.premium_until = None
            db.add(user)
            try:
                await db.commit()
            except Exception:
                pass

    # 2. Count distinct successful/accepted AI generations today
    message_count_res = await db.execute(
        select(func.count(func.distinct(Message.generation_id)))
        .join(Conversation, Message.conversation_id == Conversation.id)
        .where(
            Conversation.user_id == user_id_val,
            Message.sender == "user",
            Message.generation_id.isnot(None),
            Message.created_at >= start_of_day,
        )
    )
    daily_count = message_count_res.scalar() or 0

    # Fallback to general user message count if generation_id was omitted on historical records
    if daily_count == 0:
        fallback_res = await db.execute(
            select(func.count(Message.id))
            .join(Conversation, Message.conversation_id == Conversation.id)
            .where(
                Conversation.user_id == user_id_val,
                Message.sender == "user",
                Message.created_at >= start_of_day,
            )
        )
        daily_count = fallback_res.scalar() or 0

    # 3. Query today's rewarded ad bonus messages
    bonus_res = await db.execute(
        select(UserDailyBonus.bonus_messages).where(
            UserDailyBonus.user_id == user.id,
            UserDailyBonus.bonus_date == today_date,
        )
    )
    bonus_messages = bonus_res.scalar() or 0
    grants_used = bonus_messages // rewarded_ad_bonus_per_view if rewarded_ad_bonus_per_view > 0 else 0
    grants_remaining = max(0, MAX_REWARDED_GRANTS_PER_DAY - grants_used)

    # 4. Determine base quota limit and tier policy (FREE: 50/day, VIP: 500/day)
    policy = ConversationUsagePolicy.get_tier_policy(is_premium, config)
    base_limit = policy["daily_message_limit"]
    total_allowed = base_limit + bonus_messages
    remaining = max(0, total_allowed - daily_count)

    return {
        "tier": policy["tier"],
        "user_id": str(user.id),
        "is_premium": is_premium,
        "is_unlimited": False,
        "messages_sent_today": daily_count,
        "base_daily_limit": base_limit,
        "bonus_messages_today": bonus_messages,
        "total_allowed_today": total_allowed,
        "remaining_messages_today": remaining,
        "reset_at": next_reset.isoformat(),
        "rewarded_ads_enabled": rewarded_ads_enabled,
        "rewarded_ad_bonus_per_view": rewarded_ad_bonus_per_view,
        "rewarded_grants_used": grants_used,
        "rewarded_grants_remaining": grants_remaining,
        "max_rewarded_grants_per_day": MAX_REWARDED_GRANTS_PER_DAY if not is_premium else 0,
    }


async def enforce_user_daily_quota(
    db: AsyncSession,
    user: User,
    config: AppConfig,
) -> None:
    """Enforce daily AI message quota. Raises HTTP 402 with structured information if user reached allowed quota."""
    status_info = await get_user_daily_quota_status(db, user, config)

    messages_sent = status_info["messages_sent_today"]
    total_allowed = status_info["total_allowed_today"]

    if messages_sent >= total_allowed:
        tier = status_info["tier"]
        reset_at = status_info["reset_at"]
        if user.is_premium:
            msg_detail = f"VIP Daily AI generation limit reached ({messages_sent}/{total_allowed}). Please check back tomorrow for your renewed VIP allowance (500 generations/day)."
        else:
            bonus_amount = config.rewarded_ad_bonus_messages if config and hasattr(config, 'rewarded_ad_bonus_messages') else REWARDED_MESSAGES_PER_GRANT
            grants_left = status_info.get("rewarded_grants_remaining", 0)
            if grants_left > 0:
                msg_detail = f"Daily free AI generation limit reached ({messages_sent}/{total_allowed}). Watch a short ad for +{bonus_amount} extra generations or upgrade to VIP for 500 generations/day."
            else:
                msg_detail = f"Daily free AI generation limit reached ({messages_sent}/{total_allowed}). You have used all rewarded ad bonuses for today. Come back tomorrow or upgrade to VIP."

        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=msg_detail,
            headers={
                "X-Error-Code": "DAILY_AI_QUOTA_EXCEEDED",
                "X-Quota-Tier": tier,
                "X-Quota-Limit": str(total_allowed),
                "X-Quota-Used": str(messages_sent),
                "X-Quota-Remaining": "0",
                "X-Quota-Reset-At": reset_at,
            },
        )

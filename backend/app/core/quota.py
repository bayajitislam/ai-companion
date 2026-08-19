from datetime import datetime, timezone
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.config import AppConfig
from app.models.guest import AnalyticsEvent
from app.models.message import Message


async def check_global_ai_capacity(db: AsyncSession, config: AppConfig) -> bool:
    """Return True if global platform daily AI generation limit has been reached or exceeded."""
    if not config or not config.global_daily_ai_limit or config.global_daily_ai_limit <= 0:
        return False

    now_utc = datetime.now(timezone.utc)
    start_of_day = datetime(now_utc.year, now_utc.month, now_utc.day, tzinfo=timezone.utc)

    user_ai_count = (
        await db.execute(
            select(func.count(Message.id)).where(
                Message.sender == "assistant",
                Message.created_at >= start_of_day,
            )
        )
    ).scalar() or 0

    guest_ai_count = (
        await db.execute(
            select(func.count(AnalyticsEvent.id)).where(
                AnalyticsEvent.event_name == "guest_ai_response_generated",
                AnalyticsEvent.created_at >= start_of_day,
            )
        )
    ).scalar() or 0

    return (user_ai_count + guest_ai_count) >= config.global_daily_ai_limit

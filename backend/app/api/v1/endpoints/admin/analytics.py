"""Admin analytics routes — system metrics and guest funnel."""
from datetime import datetime, timedelta, timezone
from typing import Any
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, get_db
from app.models.conversation import Conversation
from app.models.guest import AnalyticsEvent, GuestSession
from app.models.message import Message
from app.models.report import Report
from app.models.system_error_log import SystemErrorLog
from app.models.user import User
from app.schemas.analytics import AnalyticsResponse, GuestFunnelMetrics

router = APIRouter()


@router.get("/analytics", response_model=AnalyticsResponse)
async def get_system_analytics(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Calculate system signups, active users, chat messages, token consumption, and model breakdown."""
    users_total = (await db.execute(select(func.count(User.id)))).scalar() or 0
    active_users = (await db.execute(select(func.count(User.id)).where(User.is_active == True))).scalar() or 0  # noqa: E712
    verified_users = (await db.execute(select(func.count(User.id)).where(User.is_verified == True))).scalar() or 0  # noqa: E712

    total_convs = (await db.execute(select(func.count(Conversation.id)))).scalar() or 0
    total_msgs = (await db.execute(select(func.count(Message.id)))).scalar() or 0
    total_tokens = (await db.execute(select(func.sum(Message.tokens_used)))).scalar() or 0
    total_cost_usd = (await db.execute(select(func.sum(Message.cost_usd)))).scalar() or 0.0
    pending_reports = (await db.execute(select(func.count(Report.id)).where(Report.status == "pending"))).scalar() or 0

    model_stats = (
        await db.execute(
            select(
                Message.model_used,
                func.sum(Message.input_tokens).label("in_tokens"),
                func.sum(Message.output_tokens).label("out_tokens"),
                func.sum(Message.tokens_used).label("tot_tokens"),
                func.sum(Message.cost_usd).label("tot_cost"),
            )
            .where(Message.sender == "assistant")
            .group_by(Message.model_used)
        )
    ).all()

    breakdown = [
        {
            "model_name": row.model_used or "gemini-2.5-flash",
            "input_tokens": row.in_tokens or 0,
            "output_tokens": row.out_tokens or 0,
            "total_tokens": row.tot_tokens or 0,
            "cost_usd": round(row.tot_cost or 0.0, 6),
        }
        for row in model_stats
    ]

    total_error_logs = (await db.execute(select(func.count(SystemErrorLog.id)))).scalar() or 0
    ai_quota_errors = (
        await db.execute(
            select(func.count(SystemErrorLog.id)).where(
                SystemErrorLog.error_type.in_(["ai_quota_exceeded", "ai_api_error"])
            )
        )
    ).scalar() or 0
    smtp_errors = (
        await db.execute(
            select(func.count(SystemErrorLog.id)).where(
                SystemErrorLog.error_type == "smtp_delivery_failed"
            )
        )
    ).scalar() or 0

    recent_errors_objs = (
        await db.execute(select(SystemErrorLog).order_by(SystemErrorLog.created_at.desc()).limit(10))
    ).scalars().all()
    recent_errors = [
        {
            "id": str(err.id),
            "error_type": err.error_type,
            "severity": err.severity,
            "source": err.source,
            "message": err.message,
            "user_email": err.user_email,
            "created_at": err.created_at.isoformat(),
        }
        for err in recent_errors_objs
    ]

    return {
        "total_users": users_total,
        "active_users": active_users,
        "verified_users": verified_users,
        "total_conversations": total_convs,
        "total_messages": total_msgs,
        "total_tokens_used": total_tokens,
        "estimated_ai_cost_usd": round(total_cost_usd, 4),
        "pending_reports_count": pending_reports,
        "model_breakdown": breakdown,
        "total_error_logs": total_error_logs,
        "ai_quota_errors": ai_quota_errors,
        "smtp_errors": smtp_errors,
        "recent_errors": recent_errors,
    }


@router.get("/analytics/guest-funnel", response_model=GuestFunnelMetrics)
async def get_guest_funnel_analytics(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Compute guest acquisition, conversion rate, and funnel analytics."""
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    seven_days_ago = now - timedelta(days=7)
    thirty_days_ago = now - timedelta(days=30)

    total_guests = (await db.execute(select(func.count(GuestSession.id)))).scalar() or 0
    guests_today = (await db.execute(select(func.count(GuestSession.id)).where(GuestSession.created_at >= today_start))).scalar() or 0
    guests_7d = (await db.execute(select(func.count(GuestSession.id)).where(GuestSession.created_at >= seven_days_ago))).scalar() or 0
    guests_30d = (await db.execute(select(func.count(GuestSession.id)).where(GuestSession.created_at >= thirty_days_ago))).scalar() or 0

    total_conversions = (
        await db.execute(select(func.count(GuestSession.id)).where(GuestSession.converted_user_id.isnot(None)))
    ).scalar() or 0
    conversion_rate = round((total_conversions / total_guests) * 100, 2) if total_guests > 0 else 0.0

    total_replies = (
        await db.execute(select(func.coalesce(func.sum(GuestSession.ai_replies_used), 0)))
    ).scalar() or 0

    chat_started_count = (
        await db.execute(select(func.count(AnalyticsEvent.id)).where(AnalyticsEvent.event_name == "guest_chat_started"))
    ).scalar() or 0
    gate_shown_count = (
        await db.execute(select(func.count(AnalyticsEvent.id)).where(AnalyticsEvent.event_name == "guest_login_gate_shown"))
    ).scalar() or 0
    converted_events_count = (
        await db.execute(
            select(func.count(AnalyticsEvent.id)).where(
                AnalyticsEvent.event_name == "guest_converted_to_registered_user"
            )
        )
    ).scalar() or 0

    return GuestFunnelMetrics(
        guests_today=guests_today,
        guests_7d=guests_7d,
        guests_30d=guests_30d,
        total_guests=total_guests,
        total_conversions=total_conversions,
        conversion_rate_pct=conversion_rate,
        total_guest_ai_replies=total_replies,
        funnel_sessions_created=total_guests,
        funnel_chat_started=chat_started_count or total_guests,
        funnel_gate_shown=gate_shown_count,
        funnel_converted=total_conversions or converted_events_count,
    )

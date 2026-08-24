"""Admin analytics routes — system metrics and guest funnel."""
from datetime import datetime, timedelta, timezone
from typing import Any
from fastapi import APIRouter, Depends, Query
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
            "model_name": row.model_used or "gemini-3.1-flash-lite",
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


@router.get("/analytics/trends")
async def get_analytics_trends(
    time_range: str = Query("1w", alias="range"),
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:

    """Query live historical PostgreSQL time-series metrics filtered by time range (1w, 1m, 1y, 5y)."""
    now = datetime.now(timezone.utc)
    points = []

    if time_range == "1w":
        # 7 Days — Daily points
        for i in range(6, -1, -1):
            day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            date_label = day_start.strftime("%b %d")

            total_users = (await db.execute(select(func.count(User.id)).where(User.created_at < day_end))).scalar() or 0
            premium_users = (await db.execute(select(func.count(User.id)).where(User.created_at < day_end, User.is_premium == True))).scalar() or 0  # noqa: E712
            free_users = max(0, total_users - premium_users)
            guest_sessions = (await db.execute(select(func.count(GuestSession.id)).where(GuestSession.created_at >= day_start, GuestSession.created_at < day_end))).scalar() or 0
            conversions = (await db.execute(select(func.count(GuestSession.id)).where(GuestSession.converted_at >= day_start, GuestSession.converted_at < day_end))).scalar() or 0
            tokens = (await db.execute(select(func.coalesce(func.sum(Message.tokens_used), 0)).where(Message.created_at >= day_start, Message.created_at < day_end))).scalar() or 0
            cost = (await db.execute(select(func.coalesce(func.sum(Message.cost_usd), 0.0)).where(Message.created_at >= day_start, Message.created_at < day_end))).scalar() or 0.0

            points.append({
                "date_label": date_label,
                "total_users": total_users,
                "premium_users": premium_users,
                "free_users": free_users,
                "guest_sessions": guest_sessions,
                "conversions": conversions,
                "tokens_used": tokens,
                "ai_cost_usd": round(cost, 6),
            })

    elif time_range == "1m":
        # 30 Days — 6 5-day step points
        for i in range(25, -1, -5):
            day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=5)
            date_label = day_start.strftime("%b %d")

            total_users = (await db.execute(select(func.count(User.id)).where(User.created_at < day_end))).scalar() or 0
            premium_users = (await db.execute(select(func.count(User.id)).where(User.created_at < day_end, User.is_premium == True))).scalar() or 0  # noqa: E712
            free_users = max(0, total_users - premium_users)
            guest_sessions = (await db.execute(select(func.count(GuestSession.id)).where(GuestSession.created_at >= day_start, GuestSession.created_at < day_end))).scalar() or 0
            conversions = (await db.execute(select(func.count(GuestSession.id)).where(GuestSession.converted_at >= day_start, GuestSession.converted_at < day_end))).scalar() or 0
            tokens = (await db.execute(select(func.coalesce(func.sum(Message.tokens_used), 0)).where(Message.created_at >= day_start, Message.created_at < day_end))).scalar() or 0
            cost = (await db.execute(select(func.coalesce(func.sum(Message.cost_usd), 0.0)).where(Message.created_at >= day_start, Message.created_at < day_end))).scalar() or 0.0

            points.append({
                "date_label": date_label,
                "total_users": total_users,
                "premium_users": premium_users,
                "free_users": free_users,
                "guest_sessions": guest_sessions,
                "conversions": conversions,
                "tokens_used": tokens,
                "ai_cost_usd": round(cost, 6),
            })

    elif time_range == "1y":
        # 12 Months — Monthly points
        for i in range(11, -1, -1):
            target_month = (now.month - i - 1) % 12 + 1
            target_year = now.year + (now.month - i - 1) // 12
            month_start = datetime(target_year, target_month, 1, tzinfo=timezone.utc)
            if target_month == 12:
                month_end = datetime(target_year + 1, 1, 1, tzinfo=timezone.utc)
            else:
                month_end = datetime(target_year, target_month + 1, 1, tzinfo=timezone.utc)
            date_label = month_start.strftime("%b %Y")

            total_users = (await db.execute(select(func.count(User.id)).where(User.created_at < month_end))).scalar() or 0
            premium_users = (await db.execute(select(func.count(User.id)).where(User.created_at < month_end, User.is_premium == True))).scalar() or 0  # noqa: E712
            free_users = max(0, total_users - premium_users)
            guest_sessions = (await db.execute(select(func.count(GuestSession.id)).where(GuestSession.created_at >= month_start, GuestSession.created_at < month_end))).scalar() or 0
            conversions = (await db.execute(select(func.count(GuestSession.id)).where(GuestSession.converted_at >= month_start, GuestSession.converted_at < month_end))).scalar() or 0
            tokens = (await db.execute(select(func.coalesce(func.sum(Message.tokens_used), 0)).where(Message.created_at >= month_start, Message.created_at < month_end))).scalar() or 0
            cost = (await db.execute(select(func.coalesce(func.sum(Message.cost_usd), 0.0)).where(Message.created_at >= month_start, Message.created_at < month_end))).scalar() or 0.0

            points.append({
                "date_label": date_label,
                "total_users": total_users,
                "premium_users": premium_users,
                "free_users": free_users,
                "guest_sessions": guest_sessions,
                "conversions": conversions,
                "tokens_used": tokens,
                "ai_cost_usd": round(cost, 6),
            })

    elif time_range == "5y":
        # 5 Years — Yearly points
        for i in range(4, -1, -1):
            year_val = now.year - i
            year_start = datetime(year_val, 1, 1, tzinfo=timezone.utc)
            year_end = datetime(year_val + 1, 1, 1, tzinfo=timezone.utc)
            date_label = str(year_val)

            total_users = (await db.execute(select(func.count(User.id)).where(User.created_at < year_end))).scalar() or 0
            premium_users = (await db.execute(select(func.count(User.id)).where(User.created_at < year_end, User.is_premium == True))).scalar() or 0  # noqa: E712
            free_users = max(0, total_users - premium_users)
            guest_sessions = (await db.execute(select(func.count(GuestSession.id)).where(GuestSession.created_at >= year_start, GuestSession.created_at < year_end))).scalar() or 0
            conversions = (await db.execute(select(func.count(GuestSession.id)).where(GuestSession.converted_at >= year_start, GuestSession.converted_at < year_end))).scalar() or 0
            tokens = (await db.execute(select(func.coalesce(func.sum(Message.tokens_used), 0)).where(Message.created_at >= year_start, Message.created_at < year_end))).scalar() or 0
            cost = (await db.execute(select(func.coalesce(func.sum(Message.cost_usd), 0.0)).where(Message.created_at >= year_start, Message.created_at < year_end))).scalar() or 0.0

            points.append({
                "date_label": date_label,
                "total_users": total_users,
                "premium_users": premium_users,
                "free_users": free_users,
                "guest_sessions": guest_sessions,
                "conversions": conversions,
                "tokens_used": tokens,
                "ai_cost_usd": round(cost, 6),
            })

    return {"range": time_range, "points": points}


@router.get("/analytics/character-distribution")
async def get_character_distribution(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Calculate live PostgreSQL message & conversation distribution per active character."""
    from app.models.character import Character
    chars = (await db.execute(select(Character).where(Character.is_active == True))).scalars().all()  # noqa: E712

    if not chars:
        return []

    # Calculate total messages per character from conversations
    stats = []
    total_all_msgs = 0

    for c in chars:
        conv_ids_stmt = select(Conversation.id).where(Conversation.character_id == c.id)
        msg_count = (await db.execute(select(func.count(Message.id)).where(Message.conversation_id.in_(conv_ids_stmt)))).scalar() or 0
        guest_count = (await db.execute(select(func.coalesce(func.sum(GuestSession.ai_replies_used), 0)).where(GuestSession.first_character_id == c.id))).scalar() or 0
        tot = msg_count + guest_count
        stats.append({
            "character_id": str(c.id),
            "character_name": c.name,
            "message_count": tot,
            "is_featured": c.is_featured,
        })
        total_all_msgs += tot

    # Calculate percentages
    result = []
    for item in stats:
        if total_all_msgs > 0:
            pct = round((item["message_count"] / total_all_msgs) * 100, 1)
        else:
            pct = 100.0 if item["is_featured"] else round(100.0 / len(stats), 1)
        result.append({
            "character_id": item["character_id"],
            "character_name": item["character_name"],
            "message_count": item["message_count"],
            "percentage": pct,
        })

    return result


@router.get("/ai-cost-stats")
async def get_admin_ai_cost_stats(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Read-only admin observability endpoint for daily AI cost, token usage, and tier breakdowns."""
    now_utc = datetime.now(timezone.utc)
    start_of_day = datetime(now_utc.year, now_utc.month, now_utc.day, tzinfo=timezone.utc)

    # Today's assistant message stats
    stmt_today = select(
        func.count(Message.id).label("total_generations"),
        func.coalesce(func.sum(Message.input_tokens), 0).label("total_input_tokens"),
        func.coalesce(func.sum(Message.output_tokens), 0).label("total_output_tokens"),
        func.coalesce(func.sum(Message.cost_usd), 0.0).label("total_cost_usd"),
    ).where(Message.sender == "assistant", Message.created_at >= start_of_day)

    row = (await db.execute(stmt_today)).one()

    tot_gens = row.total_generations or 0
    tot_in = row.total_input_tokens or 0
    tot_out = row.total_output_tokens or 0
    tot_cost = round(float(row.total_cost_usd or 0.0), 8)
    avg_cost = round(tot_cost / tot_gens, 8) if tot_gens > 0 else 0.0

    # Tier breakdowns
    # VIP vs Free vs Guest join
    vip_stmt = select(
        func.count(Message.id).label("generations"),
        func.coalesce(func.sum(Message.input_tokens), 0).label("input_tokens"),
        func.coalesce(func.sum(Message.output_tokens), 0).label("output_tokens"),
        func.coalesce(func.sum(Message.cost_usd), 0.0).label("cost_usd"),
    ).join(Conversation, Message.conversation_id == Conversation.id).join(User, Conversation.user_id == User.id).where(
        Message.sender == "assistant",
        Message.created_at >= start_of_day,
        User.is_premium == True,  # noqa: E712
    )
    vip_row = (await db.execute(vip_stmt)).one()

    free_stmt = select(
        func.count(Message.id).label("generations"),
        func.coalesce(func.sum(Message.input_tokens), 0).label("input_tokens"),
        func.coalesce(func.sum(Message.output_tokens), 0).label("output_tokens"),
        func.coalesce(func.sum(Message.cost_usd), 0.0).label("cost_usd"),
    ).join(Conversation, Message.conversation_id == Conversation.id).join(User, Conversation.user_id == User.id).where(
        Message.sender == "assistant",
        Message.created_at >= start_of_day,
        User.is_premium == False,  # noqa: E712
    )
    free_row = (await db.execute(free_stmt)).one()

    guest_stmt = select(
        func.count(Message.id).label("generations"),
        func.coalesce(func.sum(Message.input_tokens), 0).label("input_tokens"),
        func.coalesce(func.sum(Message.output_tokens), 0).label("output_tokens"),
        func.coalesce(func.sum(Message.cost_usd), 0.0).label("cost_usd"),
    ).join(Conversation, Message.conversation_id == Conversation.id).where(
        Message.sender == "assistant",
        Message.created_at >= start_of_day,
        Conversation.user_id == None,  # noqa: E711
    )
    guest_row = (await db.execute(guest_stmt)).one()

    def fmt_tier(r):
        g = r.generations or 0
        c = round(float(r.cost_usd or 0.0), 8)
        return {
            "generations": g,
            "input_tokens": r.input_tokens or 0,
            "output_tokens": r.output_tokens or 0,
            "cost_usd": c,
            "avg_cost_per_generation_usd": round(c / g, 8) if g > 0 else 0.0,
        }

    return {
        "date_utc": start_of_day.strftime("%Y-%m-%d"),
        "total_generations": tot_gens,
        "total_input_tokens": tot_in,
        "total_output_tokens": tot_out,
        "total_cost_usd": tot_cost,
        "avg_cost_per_generation_usd": avg_cost,
        "tiers": {
            "vip": fmt_tier(vip_row),
            "free": fmt_tier(free_row),
            "guest": fmt_tier(guest_row),
        },
    }


@router.get("/ai-cost-top-users")
async def get_admin_ai_cost_top_users(
    period: str = Query("today", description="Time period: today, 7d, or 30d"),
    limit: int = Query(20, ge=1, le=100, description="Max result count 1..100"),
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Read-only admin endpoint returning top AI cost users sorted by spend."""
    now_utc = datetime.now(timezone.utc)
    if period == "7d":
        start_time = now_utc - timedelta(days=7)
    elif period == "30d":
        start_time = now_utc - timedelta(days=30)
    else:
        start_time = datetime(now_utc.year, now_utc.month, now_utc.day, tzinfo=timezone.utc)

    stmt = (
        select(
            User.id.label("user_id"),
            User.email.label("email"),
            User.is_premium.label("is_premium"),
            func.count(Message.id).label("generations"),
            func.coalesce(func.sum(Message.input_tokens), 0).label("input_tokens"),
            func.coalesce(func.sum(Message.output_tokens), 0).label("output_tokens"),
            func.coalesce(func.sum(Message.cost_usd), 0.0).label("cost_usd"),
        )
        .join(Conversation, Conversation.user_id == User.id)
        .join(Message, Message.conversation_id == Conversation.id)
        .where(Message.sender == "assistant", Message.created_at >= start_time)
        .group_by(User.id, User.email, User.is_premium)
        .order_by(func.sum(Message.cost_usd).desc())
        .limit(limit)
    )

    rows = (await db.execute(stmt)).all()
    results = []
    for r in rows:
        gens = r.generations or 0
        cost = round(float(r.cost_usd or 0.0), 8)
        results.append({
            "user_id": str(r.user_id),
            "email": r.email,
            "tier": "VIP" if r.is_premium else "FREE",
            "generations": gens,
            "input_tokens": r.input_tokens or 0,
            "output_tokens": r.output_tokens or 0,
            "total_tokens": (r.input_tokens or 0) + (r.output_tokens or 0),
            "cost_usd": cost,
            "avg_cost_per_generation_usd": round(cost / gens, 8) if gens > 0 else 0.0,
        })

    return results


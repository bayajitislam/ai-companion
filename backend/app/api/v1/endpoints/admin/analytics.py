"""Admin analytics routes — system metrics, historical trends, guest funnel, and character distribution."""
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, distinct, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, get_db
from app.models.character import Character
from app.models.conversation import Conversation
from app.models.guest import AnalyticsEvent, GuestSession
from app.models.message import Message
from app.models.payment import PaymentTransaction
from app.models.report import Report
from app.models.system_error_log import SystemErrorLog
from app.models.user import User
from app.schemas.analytics import (
    AnalyticsResponse,
    AnalyticsTrendsResponse,
    CharacterDistributionPoint,
    GuestFunnelMetrics,
    TrendPoint,
)

router = APIRouter()


@router.get("/analytics", response_model=AnalyticsResponse)
async def get_system_analytics(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Calculate system signups, behavioral active users (DAU/WAU/MAU), chat messages, tokens, and error metrics."""
    now_utc = datetime.now(timezone.utc)
    today_start = now_utc.replace(hour=0, minute=0, second=0, microsecond=0)
    seven_days_ago = now_utc - timedelta(days=7)
    thirty_days_ago = now_utc - timedelta(days=30)
    today_date = today_start.date()
    seven_days_date = seven_days_ago.date()
    thirty_days_date = thirty_days_ago.date()

    # User base counts
    users_total = (await db.execute(select(func.count(User.id)))).scalar() or 0
    non_banned_users = (await db.execute(select(func.count(User.id)).where(User.is_active == True))).scalar() or 0  # noqa: E712
    verified_users = (await db.execute(select(func.count(User.id)).where(User.is_verified == True))).scalar() or 0  # noqa: E712

    # Behavioral Active Users (DAU, WAU, MAU) based on actual message sends and login activity
    dau_chatters = select(Conversation.user_id).join(Message, Message.conversation_id == Conversation.id).where(
        Message.created_at >= today_start,
        Conversation.user_id.isnot(None),
    )
    dau_stmt = select(func.count(distinct(User.id))).where(
        or_(
            User.id.in_(dau_chatters),
            User.last_active_date >= today_date,
        )
    )
    dau_count = (await db.execute(dau_stmt)).scalar() or 0

    wau_chatters = select(Conversation.user_id).join(Message, Message.conversation_id == Conversation.id).where(
        Message.created_at >= seven_days_ago,
        Conversation.user_id.isnot(None),
    )
    wau_stmt = select(func.count(distinct(User.id))).where(
        or_(
            User.id.in_(wau_chatters),
            User.last_active_date >= seven_days_date,
        )
    )
    wau_count = (await db.execute(wau_stmt)).scalar() or 0

    mau_chatters = select(Conversation.user_id).join(Message, Message.conversation_id == Conversation.id).where(
        Message.created_at >= thirty_days_ago,
        Conversation.user_id.isnot(None),
    )
    mau_stmt = select(func.count(distinct(User.id))).where(
        or_(
            User.id.in_(mau_chatters),
            User.last_active_date >= thirty_days_date,
        )
    )
    mau_count = (await db.execute(mau_stmt)).scalar() or 0

    total_convs = (await db.execute(select(func.count(Conversation.id)))).scalar() or 0
    total_msgs = (await db.execute(select(func.count(Message.id)))).scalar() or 0
    total_tokens = (await db.execute(select(func.coalesce(func.sum(Message.tokens_used), 0)))).scalar() or 0
    total_cost_usd = (await db.execute(select(func.coalesce(func.sum(Message.cost_usd), 0.0)))).scalar() or 0.0
    pending_reports = (await db.execute(select(func.count(Report.id)).where(Report.status == "pending"))).scalar() or 0

    # Model Breakdown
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
        "active_users": mau_count or (1 if users_total > 0 else 0),
        "non_banned_users": non_banned_users,
        "dau": dau_count,
        "wau": wau_count,
        "mau": mau_count,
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


@router.get("/analytics/trends", response_model=AnalyticsTrendsResponse)
async def get_analytics_trends(
    time_range: str = Query("1w", alias="range", description="Range: 7d/1w, 30d/1m, 12m/1y, 5y"),
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Historical time-series metrics generated via constant O(1) database queries and accurate VIP history."""
    now = datetime.now(timezone.utc)
    norm_range = time_range.lower().strip()

    buckets: List[tuple[datetime, datetime, str]] = []

    if norm_range in ("7d", "1w"):
        # 7 Days — Daily continuous points
        for i in range(6, -1, -1):
            day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            buckets.append((day_start, day_end, day_start.strftime("%b %d")))

    elif norm_range in ("30d", "1m"):
        # 30 Days — Daily continuous points
        for i in range(29, -1, -1):
            day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            buckets.append((day_start, day_end, day_start.strftime("%b %d")))

    elif norm_range in ("12m", "1y"):
        # 12 Months — Monthly continuous points
        for i in range(11, -1, -1):
            target_month = (now.month - i - 1) % 12 + 1
            target_year = now.year + (now.month - i - 1) // 12
            month_start = datetime(target_year, target_month, 1, tzinfo=timezone.utc)
            if target_month == 12:
                month_end = datetime(target_year + 1, 1, 1, tzinfo=timezone.utc)
            else:
                month_end = datetime(target_year, target_month + 1, 1, tzinfo=timezone.utc)
            buckets.append((month_start, month_end, month_start.strftime("%b %Y")))

    elif norm_range == "5y":
        # 5 Years — Yearly continuous points
        for i in range(4, -1, -1):
            year_val = now.year - i
            year_start = datetime(year_val, 1, 1, tzinfo=timezone.utc)
            year_end = datetime(year_val + 1, 1, 1, tzinfo=timezone.utc)
            buckets.append((year_start, year_end, str(year_val)))
    else:
        # Default 7d
        for i in range(6, -1, -1):
            day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            buckets.append((day_start, day_end, day_start.strftime("%b %d")))

    start_window = buckets[0][0]
    end_window = buckets[-1][1]

    # 1. Total users created before start_window (baseline)
    initial_user_count = (
        await db.execute(select(func.count(User.id)).where(User.created_at < start_window))
    ).scalar() or 0

    # 2. Fetch all user creation events in range in ONE query
    user_rows = (
        await db.execute(
            select(User.created_at).where(User.created_at >= start_window, User.created_at < end_window)
        )
    ).scalars().all()

    # 3. Fetch all guest session creation and conversion timestamps in ONE query
    guest_rows = (
        await db.execute(
            select(GuestSession.created_at, GuestSession.converted_at).where(
                or_(
                    GuestSession.created_at >= start_window,
                    GuestSession.converted_at >= start_window,
                )
            )
        )
    ).all()

    # 4. Fetch all assistant message tokens and costs in range in ONE query
    msg_rows = (
        await db.execute(
            select(Message.created_at, Message.tokens_used, Message.cost_usd).where(
                Message.created_at >= start_window,
                Message.created_at < end_window,
            )
        )
    ).all()

    # 5. Fetch all PaymentTransactions for accurate historical VIP calculations in ONE query
    # A user was active VIP at date D if they have a purchase/renewal created <= D with expires_at >= D
    # and no subsequent refund before D.
    tx_rows = (
        await db.execute(
            select(
                PaymentTransaction.user_id,
                PaymentTransaction.event_type,
                PaymentTransaction.status,
                PaymentTransaction.created_at,
                PaymentTransaction.expires_at,
            ).where(
                PaymentTransaction.created_at < end_window,
            )
        )
    ).all()

    # Build continuous timeline points
    points = []
    running_users = initial_user_count

    for b_start, b_end, label in buckets:
        # Users registered in this bucket
        bucket_new_users = sum(1 for created_at in user_rows if b_start <= created_at.replace(tzinfo=timezone.utc) < b_end)
        running_users += bucket_new_users

        # Guest sessions created and converted in this bucket
        b_guests = sum(1 for g in guest_rows if g[0] and b_start <= g[0].replace(tzinfo=timezone.utc) < b_end)
        b_convs = sum(1 for g in guest_rows if g[1] and b_start <= g[1].replace(tzinfo=timezone.utc) < b_end)

        # Message token usage and cost in this bucket
        b_msgs = [m for m in msg_rows if b_start <= m[0].replace(tzinfo=timezone.utc) < b_end]
        b_tokens = sum(m[1] or 0 for m in b_msgs)
        b_cost = sum(float(m[2] or 0.0) for m in b_msgs)

        # Accurate historical VIP: active subscriptions valid at the end of this bucket (b_end)
        # Check active purchase records valid at b_end
        active_vip_users = set()
        for tx in tx_rows:
            if not tx.user_id:
                continue
            tx_created = tx.created_at.replace(tzinfo=timezone.utc) if tx.created_at.tzinfo is None else tx.created_at
            if tx_created > b_end:
                continue
            
            # Determine expiration
            tx_expires = tx.expires_at.replace(tzinfo=timezone.utc) if tx.expires_at and tx.expires_at.tzinfo is None else tx.expires_at
            if not tx_expires:
                tx_expires = tx_created + timedelta(days=30)

            if tx.event_type in ("INITIAL_PURCHASE", "RENEWAL", "UNCANCELLATION", "PRODUCT_CHANGE", "NON_RENEWING_PURCHASE", "TEST"):
                if tx_expires >= b_end:
                    active_vip_users.add(tx.user_id)
            elif tx.event_type in ("REFUND", "EXPIRATION"):
                if tx_created <= b_end:
                    active_vip_users.discard(tx.user_id)

        historical_vip_count = len(active_vip_users)
        free_users = max(0, running_users - historical_vip_count)

        points.append(
            TrendPoint(
                date_label=label,
                total_users=running_users,
                new_users=bucket_new_users,
                premium_users=historical_vip_count,
                free_users=free_users,
                guest_sessions=b_guests,
                conversions=b_convs,
                tokens_used=b_tokens,
                ai_cost_usd=round(b_cost, 6),
            )
        )

    return AnalyticsTrendsResponse(range=time_range, points=points)


@router.get("/analytics/character-distribution", response_model=List[CharacterDistributionPoint])
async def get_character_distribution(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Calculate character interaction distribution via single aggregated SQL query (no N+1 per character)."""
    # 1. Fetch active characters
    chars_stmt = select(Character).where(Character.is_active == True).order_by(Character.created_at.desc())  # noqa: E712
    chars = (await db.execute(chars_stmt)).scalars().all()
    if not chars:
        return []

    # 2. Bulk aggregate registered messages & unique users grouped by character_id
    msg_agg_stmt = (
        select(
            Conversation.character_id,
            func.count(Message.id).label("msg_count"),
            func.count(distinct(Conversation.user_id)).label("unique_chatters"),
        )
        .join(Message, Message.conversation_id == Conversation.id)
        .group_by(Conversation.character_id)
    )
    msg_agg_rows = (await db.execute(msg_agg_stmt)).all()
    msg_map = {row.character_id: (row.msg_count or 0, row.unique_chatters or 0) for row in msg_agg_rows}

    # 3. Bulk aggregate guest replies grouped by first_character_id
    guest_agg_stmt = (
        select(
            GuestSession.first_character_id,
            func.coalesce(func.sum(GuestSession.ai_replies_used), 0).label("guest_replies"),
        )
        .where(GuestSession.first_character_id.isnot(None))
        .group_by(GuestSession.first_character_id)
    )
    guest_agg_rows = (await db.execute(guest_agg_stmt)).all()
    guest_map = {row.first_character_id: row.guest_replies or 0 for row in guest_agg_rows}

    # 4. Assemble aggregated stats
    stats = []
    total_all_msgs = 0

    for c in chars:
        reg_msgs, unique_u = msg_map.get(c.id, (0, 0))
        guest_msgs = guest_map.get(c.id, 0)
        tot = reg_msgs + guest_msgs
        total_all_msgs += tot
        stats.append({
            "character_id": str(c.id),
            "character_name": c.name,
            "avatar_url": c.avatar_url,
            "category": c.category,
            "is_featured": c.is_featured,
            "message_count": tot,
            "unique_users": unique_u,
        })

    # Calculate percentage share
    result = []
    for item in stats:
        pct = round((item["message_count"] / total_all_msgs) * 100, 1) if total_all_msgs > 0 else (100.0 if item["is_featured"] else round(100.0 / len(stats), 1))
        result.append(
            CharacterDistributionPoint(
                character_id=item["character_id"],
                character_name=item["character_name"],
                avatar_url=item["avatar_url"],
                category=item["category"],
                is_featured=item["is_featured"],
                message_count=item["message_count"],
                unique_users=item["unique_users"],
                percentage=pct,
            )
        )

    # Sort descending by message_count
    result.sort(key=lambda x: x.message_count, reverse=True)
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

    # Tier breakdowns: VIP vs Free vs Guest join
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

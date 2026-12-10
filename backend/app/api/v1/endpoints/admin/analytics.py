"""Admin analytics routes — system metrics, historical trends, guest funnel, and character distribution."""
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, distinct, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, get_db
from app.models.character import Character
from app.models.conversation import Conversation
from app.models.favorite import UserFavorite
from app.models.guest import AnalyticsEvent, GuestSession
from app.models.message import Message
from app.models.payment import PaymentTransaction
from app.models.report import Report
from app.models.system_error_log import SystemErrorLog
from app.models.user import User
from app.schemas.analytics import (
    AdminAIAnalyticsResponse,
    AdminCharacterAnalyticsResponse,
    AdminGuestFunnelResponse,
    AIModelBreakdownItem,
    AIProviderBreakdownItem,
    AITierBreakdownItem,
    AITopUserItem,
    AITrendPoint,
    AnalyticsResponse,
    AnalyticsTrendsResponse,
    CharacterAnalyticsItem,
    CharacterDistributionPoint,
    GuestFunnelMetrics,
    GuestFunnelStageItem,
    GuestFunnelTrendPoint,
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
                SystemErrorLog.error_type.in_(["ai_quota_exceeded", "ai_api_error", "ai_provider_error", "ai_quota_error"])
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


@router.get("/analytics/guest-funnel", response_model=AdminGuestFunnelResponse)
async def get_admin_guest_funnel(
    time_range: str = Query("7d", alias="range", description="Time range: 7d/1w, 30d/1m, 12m/1y, 5y"),
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Real-time Guest-to-VIP conversion funnel pipeline and drop-off analytics."""
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    seven_days_ago = now - timedelta(days=7)
    thirty_days_ago = now - timedelta(days=30)
    norm_range = time_range.lower().strip()

    if norm_range in ("today", "24h", "1d"):
        buckets = []
        for i in range(23, -1, -1):
            h_start = (now - timedelta(hours=i)).replace(minute=0, second=0, microsecond=0)
            h_end = h_start + timedelta(hours=1)
            buckets.append((h_start, h_end, h_start.strftime("%H:00")))
    elif norm_range in ("7d", "1w"):
        buckets = []
        for i in range(6, -1, -1):
            day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            buckets.append((day_start, day_end, day_start.strftime("%b %d")))
    elif norm_range in ("30d", "1m"):
        buckets = []
        for i in range(29, -1, -1):
            day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            buckets.append((day_start, day_end, day_start.strftime("%b %d")))
    elif norm_range in ("12m", "1y"):
        buckets = []
        for i in range(11, -1, -1):
            target_month = (now.month - i - 1) % 12 + 1
            target_year = now.year + (now.month - i - 1) // 12
            month_start = datetime(target_year, target_month, 1, tzinfo=timezone.utc)
            month_end = (
                datetime(target_year + 1, 1, 1, tzinfo=timezone.utc)
                if target_month == 12
                else datetime(target_year, target_month + 1, 1, tzinfo=timezone.utc)
            )
            buckets.append((month_start, month_end, month_start.strftime("%b %Y")))
    elif norm_range == "5y":
        buckets = []
        for i in range(4, -1, -1):
            year_val = now.year - i
            year_start = datetime(year_val, 1, 1, tzinfo=timezone.utc)
            year_end = datetime(year_val + 1, 1, 1, tzinfo=timezone.utc)
            buckets.append((year_start, year_end, str(year_val)))
    else:
        buckets = []
        for i in range(6, -1, -1):
            day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            buckets.append((day_start, day_end, day_start.strftime("%b %d")))

    start_window = buckets[0][0]
    end_window = buckets[-1][1]

    # 1. Total Guest Sessions & Conversions in window
    sessions_stmt = select(
        GuestSession.id,
        GuestSession.created_at,
        GuestSession.ai_replies_used,
        GuestSession.converted_user_id,
        GuestSession.converted_at,
    ).where(
        GuestSession.created_at >= start_window,
        GuestSession.created_at < end_window,
    )
    guest_rows = (await db.execute(sessions_stmt)).all()

    total_sessions = len(guest_rows)
    chats_started = sum(1 for g in guest_rows if g.ai_replies_used > 0)
    signups = sum(1 for g in guest_rows if g.converted_user_id is not None)

    # Legacy snapshot totals
    guests_today = sum(1 for g in guest_rows if (g.created_at.replace(tzinfo=timezone.utc) if g.created_at.tzinfo is None else g.created_at) >= today_start)
    guests_7d = sum(1 for g in guest_rows if (g.created_at.replace(tzinfo=timezone.utc) if g.created_at.tzinfo is None else g.created_at) >= seven_days_ago)
    guests_30d = sum(1 for g in guest_rows if (g.created_at.replace(tzinfo=timezone.utc) if g.created_at.tzinfo is None else g.created_at) >= thirty_days_ago)
    total_replies = sum(g.ai_replies_used or 0 for g in guest_rows)

    # 2. Gate shown count and returning user re-authentications from AnalyticsEvent
    gate_stmt = select(func.count(AnalyticsEvent.id)).where(
        AnalyticsEvent.event_name.in_(["guest_gate_shown", "guest_login_gate_shown"]),
        AnalyticsEvent.created_at >= start_window,
        AnalyticsEvent.created_at < end_window,
    )
    gates_shown = (await db.execute(gate_stmt)).scalar() or 0
    effective_gates = max(gates_shown, signups)

    returning_stmt = select(AnalyticsEvent.created_at).where(
        AnalyticsEvent.event_name == "returning_user_logged_in",
        AnalyticsEvent.created_at >= start_window,
        AnalyticsEvent.created_at < end_window,
    )
    returning_rows = (await db.execute(returning_stmt)).scalars().all()
    total_returning_logins = len(returning_rows)

    # 3. Converted Users Activity & VIP Status
    converted_uids = [g.converted_user_id for g in guest_rows if g.converted_user_id is not None]
    active_users_count = 0
    vip_conversions_count = 0

    if converted_uids:
        active_u_stmt = select(distinct(Conversation.user_id)).join(
            Message, Message.conversation_id == Conversation.id
        ).where(Conversation.user_id.in_(converted_uids))
        active_u_rows = (await db.execute(active_u_stmt)).scalars().all()
        active_users_count = len(active_u_rows)

        vip_u_stmt = select(func.count(User.id)).where(
            User.id.in_(converted_uids),
            User.is_premium == True,  # noqa: E712
        )
        vip_conversions_count = (await db.execute(vip_u_stmt)).scalar() or 0

    overall_conv_rate = round((signups / total_sessions * 100.0), 2) if total_sessions > 0 else 0.0

    # 4. Construct Funnel Stages with Drop-off
    stages_data = [
        ("guest_session", "Guest Session Created", total_sessions),
        ("chat_started", "Chat Started", chats_started),
        ("gate_shown", "Gate Shown", effective_gates),
        ("signup", "Signup / Account Created", signups),
        ("active_user", "Active User (Post-Conversion)", active_users_count),
        ("vip_converted", "VIP Subscription Purchased", vip_conversions_count),
    ]

    stages: List[GuestFunnelStageItem] = []
    prev_count = total_sessions
    for key, name, count in stages_data:
        conv_prev = round((count / prev_count * 100.0), 2) if prev_count > 0 else 0.0
        conv_start = round((count / total_sessions * 100.0), 2) if total_sessions > 0 else 0.0
        drop_off = max(0, prev_count - count)

        stages.append(
            GuestFunnelStageItem(
                stage_key=key,
                stage_name=name,
                count=count,
                conversion_from_previous_pct=min(100.0, conv_prev),
                conversion_from_start_pct=min(100.0, conv_start),
                drop_off_count=drop_off,
            )
        )
        prev_count = count

    # 5. Time-series Conversion Trends
    trends: List[GuestFunnelTrendPoint] = []
    for b_start, b_end, label in buckets:
        b_sess = 0
        b_chat = 0
        b_signups = 0
        b_returning = 0

        for g in guest_rows:
            g_dt = g.created_at.replace(tzinfo=timezone.utc) if g.created_at.tzinfo is None else g.created_at
            if not (b_start <= g_dt < b_end):
                continue
            b_sess += 1
            if g.ai_replies_used > 0:
                b_chat += 1
            if g.converted_user_id is not None:
                b_signups += 1

        for r_dt in returning_rows:
            dt = r_dt.replace(tzinfo=timezone.utc) if r_dt.tzinfo is None else r_dt
            if b_start <= dt < b_end:
                b_returning += 1

        b_conv_rate = round((b_signups / b_sess * 100.0), 2) if b_sess > 0 else 0.0

        trends.append(
            GuestFunnelTrendPoint(
                date_label=label,
                timestamp=b_start.isoformat(),
                sessions_created=b_sess,
                chats_started=b_chat,
                gates_shown=max(0, b_chat - b_signups),
                signups=b_signups,
                returning_logins=b_returning,
                vip_conversions=0,
                conversion_rate_pct=b_conv_rate,
            )
        )

    return AdminGuestFunnelResponse(
        range=time_range,
        total_guest_sessions=total_sessions,
        total_chats_started=chats_started,
        total_gates_shown=effective_gates,
        total_signups=signups,
        total_returning_logins=total_returning_logins,
        total_active_users=active_users_count,
        total_vip_conversions=vip_conversions_count,
        overall_conversion_rate_pct=overall_conv_rate,
        total_guests=total_sessions,
        total_conversions=signups,
        conversion_rate_pct=overall_conv_rate,
        guests_today=guests_today,
        guests_7d=guests_7d,
        guests_30d=guests_30d,
        total_guest_ai_replies=total_replies,
        funnel_sessions_created=total_sessions,
        funnel_chat_started=chats_started,
        funnel_gate_shown=effective_gates,
        funnel_converted=signups,
        stages=stages,
        trends=trends,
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

    if norm_range in ("today", "24h", "1d"):
        # Today / 24 Hours — Hourly continuous points
        for i in range(23, -1, -1):
            h_start = (now - timedelta(hours=i)).replace(minute=0, second=0, microsecond=0)
            h_end = h_start + timedelta(hours=1)
            buckets.append((h_start, h_end, h_start.strftime("%H:00")))

    elif norm_range in ("7d", "1w"):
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

        # Accurate historical VIP: active subscriptions valid at the end of this bucket (b_end).
        #
        # Entitlement logic (based on Google Play subscription lifecycle event semantics):
        # - INITIAL_PURCHASE / RENEWAL / UNCANCELLATION / PRODUCT_CHANGE / SUBSCRIPTION_EXTENDED:
        #     User is VIP if expires_at >= b_end (subscription has not yet expired at this point).
        #     If expires_at is NULL (incomplete payload):
        #       We include the user as VIP only if the event occurred within this bucket (point-in-time).
        #       We do NOT assume a 30-day extension — that would fabricate financial data.
        #       DATA QUALITY NOTE: Historical records without expires_at cannot be reliably projected
        #       across future time buckets; this is a known limitation of incomplete webhook payloads.
        # - NON_RENEWING_PURCHASE / TEST:
        #     Point-in-time only (included if event is within the bucket, not projected forward).
        # - REFUND / EXPIRATION:
        #     Remove user from active VIP set for this bucket and beyond.
        # - CANCELLATION:
        #     User retains access until expires_at (already paid), so NOT immediately removed.
        #     They are removed only when expires_at has passed.
        active_vip_users = set()
        for tx in tx_rows:
            if not tx.user_id:
                continue
            tx_created = tx.created_at.replace(tzinfo=timezone.utc) if tx.created_at.tzinfo is None else tx.created_at
            if tx_created > b_end:
                continue

            tx_expires = (tx.expires_at.replace(tzinfo=timezone.utc)
                          if tx.expires_at and tx.expires_at.tzinfo is None
                          else tx.expires_at)

            if tx.event_type in ("INITIAL_PURCHASE", "RENEWAL", "UNCANCELLATION", "PRODUCT_CHANGE",
                                  "SUBSCRIPTION_EXTENDED"):
                if tx_expires is not None:
                    # Normal case: check if the subscription is still valid at b_end
                    if tx_expires >= b_end:
                        active_vip_users.add(tx.user_id)
                else:
                    # expires_at is unknown — include as VIP only if event is within this bucket
                    # (point-in-time, no forward projection to avoid fabricating data)
                    if b_start <= tx_created < b_end:
                        active_vip_users.add(tx.user_id)

            elif tx.event_type in ("NON_RENEWING_PURCHASE", "TEST"):
                # One-time or test events: point-in-time only
                if b_start <= tx_created < b_end:
                    active_vip_users.add(tx.user_id)

            elif tx.event_type in ("REFUND", "EXPIRATION"):
                # Immediately terminates VIP entitlement
                active_vip_users.discard(tx.user_id)

            # CANCELLATION: user retains access until expires_at; handled by RENEWAL/expires_at logic above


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


# ==============================================================================
# 1. AI GENERATION & COST ANALYTICS (Prompt 5)
# ==============================================================================

@router.get("/analytics/ai", response_model=AdminAIAnalyticsResponse)
async def get_admin_ai_analytics(
    time_range: str = Query("7d", alias="range", description="Time range: 7d/1w, 30d/1m, 12m/1y, 5y"),
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Aggregated AI generation metrics, token counts, costs, provider/model breakdown, and user tiers."""
    now = datetime.now(timezone.utc)
    norm_range = time_range.lower().strip()

    if norm_range in ("today", "24h", "1d"):
        buckets = []
        for i in range(23, -1, -1):
            h_start = (now - timedelta(hours=i)).replace(minute=0, second=0, microsecond=0)
            h_end = h_start + timedelta(hours=1)
            buckets.append((h_start, h_end, h_start.strftime("%H:00")))
    elif norm_range in ("7d", "1w"):
        buckets = []
        for i in range(6, -1, -1):
            day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            buckets.append((day_start, day_end, day_start.strftime("%b %d")))
    elif norm_range in ("30d", "1m"):
        buckets = []
        for i in range(29, -1, -1):
            day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            buckets.append((day_start, day_end, day_start.strftime("%b %d")))
    elif norm_range in ("12m", "1y"):
        buckets = []
        for i in range(11, -1, -1):
            target_month = (now.month - i - 1) % 12 + 1
            target_year = now.year + (now.month - i - 1) // 12
            month_start = datetime(target_year, target_month, 1, tzinfo=timezone.utc)
            month_end = (
                datetime(target_year + 1, 1, 1, tzinfo=timezone.utc)
                if target_month == 12
                else datetime(target_year, target_month + 1, 1, tzinfo=timezone.utc)
            )
            buckets.append((month_start, month_end, month_start.strftime("%b %Y")))
    elif norm_range == "5y":
        buckets = []
        for i in range(4, -1, -1):
            year_val = now.year - i
            year_start = datetime(year_val, 1, 1, tzinfo=timezone.utc)
            year_end = datetime(year_val + 1, 1, 1, tzinfo=timezone.utc)
            buckets.append((year_start, year_end, str(year_val)))
    else:
        buckets = []
        for i in range(6, -1, -1):
            day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            buckets.append((day_start, day_end, day_start.strftime("%b %d")))

    start_window = buckets[0][0]
    end_window = buckets[-1][1]

    # 1. Total Range Summary
    summary_stmt = select(
        func.count(Message.id).label("total_generations"),
        func.coalesce(func.sum(Message.input_tokens), 0).label("input_tokens"),
        func.coalesce(func.sum(Message.output_tokens), 0).label("output_tokens"),
        func.coalesce(func.sum(Message.tokens_used), 0).label("total_tokens"),
        func.coalesce(func.sum(Message.cost_usd), 0.0).label("cost_usd"),
        func.count(case((Message.generation_status == "failed", 1))).label("failed_count"),
    ).where(
        Message.sender == "assistant",
        Message.created_at >= start_window,
        Message.created_at < end_window,
    )
    summary_row = (await db.execute(summary_stmt)).one()

    tot_gens = summary_row.total_generations or 0
    tot_in = summary_row.input_tokens or 0
    tot_out = summary_row.output_tokens or 0
    tot_tok = summary_row.total_tokens or (tot_in + tot_out)
    tot_cost = round(float(summary_row.cost_usd or 0.0), 6)
    avg_cost = round(tot_cost / tot_gens, 6) if tot_gens > 0 else 0.0
    failed_gens = summary_row.failed_count or 0

    # 2. Provider Breakdown
    provider_stmt = select(
        Message.provider,
        func.count(Message.id).label("generations"),
        func.coalesce(func.sum(Message.input_tokens), 0).label("input_tokens"),
        func.coalesce(func.sum(Message.output_tokens), 0).label("output_tokens"),
        func.coalesce(func.sum(Message.tokens_used), 0).label("total_tokens"),
        func.coalesce(func.sum(Message.cost_usd), 0.0).label("cost_usd"),
    ).where(
        Message.sender == "assistant",
        Message.created_at >= start_window,
        Message.created_at < end_window,
    ).group_by(Message.provider).order_by(func.count(Message.id).desc())

    provider_rows = (await db.execute(provider_stmt)).all()
    providers = []
    for r in provider_rows:
        p_name = r.provider or "gemini"
        p_gens = r.generations or 0
        p_cost = round(float(r.cost_usd or 0.0), 6)
        pct = round((p_gens / tot_gens) * 100.0, 2) if tot_gens > 0 else 0.0
        providers.append(
            AIProviderBreakdownItem(
                provider=p_name,
                generations=p_gens,
                input_tokens=r.input_tokens or 0,
                output_tokens=r.output_tokens or 0,
                total_tokens=r.total_tokens or 0,
                cost_usd=p_cost,
                percentage=pct,
            )
        )

    # 3. Model Breakdown
    model_stmt = select(
        Message.model_used,
        Message.provider,
        func.count(Message.id).label("generations"),
        func.coalesce(func.sum(Message.input_tokens), 0).label("input_tokens"),
        func.coalesce(func.sum(Message.output_tokens), 0).label("output_tokens"),
        func.coalesce(func.sum(Message.tokens_used), 0).label("total_tokens"),
        func.coalesce(func.sum(Message.cost_usd), 0.0).label("cost_usd"),
    ).where(
        Message.sender == "assistant",
        Message.created_at >= start_window,
        Message.created_at < end_window,
    ).group_by(Message.model_used, Message.provider).order_by(func.count(Message.id).desc())

    model_rows = (await db.execute(model_stmt)).all()
    models = []
    for r in model_rows:
        m_name = r.model_used or "gemini-2.0-flash"
        m_gens = r.generations or 0
        m_cost = round(float(r.cost_usd or 0.0), 6)
        pct = round((m_gens / tot_gens) * 100.0, 2) if tot_gens > 0 else 0.0
        models.append(
            AIModelBreakdownItem(
                model_name=m_name,
                provider=r.provider or "gemini",
                generations=m_gens,
                input_tokens=r.input_tokens or 0,
                output_tokens=r.output_tokens or 0,
                total_tokens=r.total_tokens or 0,
                cost_usd=m_cost,
                percentage=pct,
            )
        )

    # 4. User Tier Breakdown (VIP vs Free vs Guest)
    tier_base_stmt = select(
        case(
            (User.is_premium == True, "VIP"),  # noqa: E712
            (or_(User.email.like("guest_%"), User.email.like("%guest%"), Conversation.user_id == None), "GUEST"),  # noqa: E711
            else_="FREE",
        ).label("user_tier"),
        func.count(Message.id).label("generations"),
        func.coalesce(func.sum(Message.input_tokens), 0).label("input_tokens"),
        func.coalesce(func.sum(Message.output_tokens), 0).label("output_tokens"),
        func.coalesce(func.sum(Message.tokens_used), 0).label("total_tokens"),
        func.coalesce(func.sum(Message.cost_usd), 0.0).label("cost_usd"),
    ).join(
        Conversation, Message.conversation_id == Conversation.id
    ).outerjoin(
        User, Conversation.user_id == User.id
    ).where(
        Message.sender == "assistant",
        Message.created_at >= start_window,
        Message.created_at < end_window,
    ).group_by("user_tier")

    tier_rows = (await db.execute(tier_base_stmt)).all()
    tiers = []
    for r in tier_rows:
        t_gens = r.generations or 0
        t_cost = round(float(r.cost_usd or 0.0), 6)
        tiers.append(
            AITierBreakdownItem(
                tier=r.user_tier,
                generations=t_gens,
                input_tokens=r.input_tokens or 0,
                output_tokens=r.output_tokens or 0,
                total_tokens=r.total_tokens or 0,
                cost_usd=t_cost,
                avg_cost_per_generation_usd=round(t_cost / t_gens, 6) if t_gens > 0 else 0.0,
            )
        )

    # 5. Top Users by Cost (Top 20)
    top_user_stmt = select(
        User.id,
        User.email,
        User.full_name,
        User.is_premium,
        func.count(Message.id).label("generations"),
        func.coalesce(func.sum(Message.input_tokens), 0).label("input_tokens"),
        func.coalesce(func.sum(Message.output_tokens), 0).label("output_tokens"),
        func.coalesce(func.sum(Message.tokens_used), 0).label("total_tokens"),
        func.coalesce(func.sum(Message.cost_usd), 0.0).label("cost_usd"),
    ).join(
        Conversation, Conversation.user_id == User.id
    ).join(
        Message, Message.conversation_id == Conversation.id
    ).where(
        Message.sender == "assistant",
        Message.created_at >= start_window,
        Message.created_at < end_window,
    ).group_by(User.id, User.email, User.full_name, User.is_premium).order_by(
        func.sum(Message.cost_usd).desc()
    ).limit(20)

    top_user_rows = (await db.execute(top_user_stmt)).all()
    top_users = []
    for r in top_user_rows:
        u_gens = r.generations or 0
        u_cost = round(float(r.cost_usd or 0.0), 6)
        top_users.append(
            AITopUserItem(
                user_id=str(r.id),
                email=r.email,
                full_name=r.full_name,
                is_premium=r.is_premium or False,
                generations=u_gens,
                input_tokens=r.input_tokens or 0,
                output_tokens=r.output_tokens or 0,
                total_tokens=r.total_tokens or 0,
                cost_usd=u_cost,
                avg_cost_per_generation_usd=round(u_cost / u_gens, 6) if u_gens > 0 else 0.0,
            )
        )

    # 6. Time-series Trends (single bulk query)
    trend_msg_stmt = select(
        Message.created_at,
        Message.input_tokens,
        Message.output_tokens,
        Message.tokens_used,
        Message.cost_usd,
        Message.generation_status,
    ).where(
        Message.sender == "assistant",
        Message.created_at >= start_window,
        Message.created_at < end_window,
    )
    trend_rows = (await db.execute(trend_msg_stmt)).all()

    points = []
    for b_start, b_end, label in buckets:
        b_gens = 0
        b_in = 0
        b_out = 0
        b_tok = 0
        b_cost = 0.0
        b_fail = 0

        for r in trend_rows:
            r_dt = r.created_at.replace(tzinfo=timezone.utc) if r.created_at.tzinfo is None else r.created_at
            if not (b_start <= r_dt < b_end):
                continue
            b_gens += 1
            b_in += r.input_tokens or 0
            b_out += r.output_tokens or 0
            b_tok += r.tokens_used or (r.input_tokens or 0) + (r.output_tokens or 0)
            b_cost += float(r.cost_usd or 0.0)
            if r.generation_status == "failed":
                b_fail += 1

        points.append(
            AITrendPoint(
                date_label=label,
                timestamp=b_start.isoformat(),
                generations=b_gens,
                input_tokens=b_in,
                output_tokens=b_out,
                total_tokens=b_tok,
                cost_usd=round(b_cost, 6),
                failed_generations=b_fail,
            )
        )

    return AdminAIAnalyticsResponse(
        range=time_range,
        total_generations=tot_gens,
        input_tokens=tot_in,
        output_tokens=tot_out,
        total_tokens=tot_tok,
        estimated_cost_usd=tot_cost,
        avg_cost_per_generation_usd=avg_cost,
        failed_generations_count=failed_gens,
        provider_breakdown=providers,
        model_breakdown=models,
        tier_breakdown=tiers,
        top_users=top_users,
        trends=points,
    )


# ==============================================================================
# 2. CHARACTER ENGAGEMENT & RANKING ANALYTICS (Prompt 5)
# ==============================================================================

@router.get("/analytics/characters", response_model=AdminCharacterAnalyticsResponse)
async def get_admin_character_analytics(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    category: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: str = Query("popularity", description="Sort by: popularity, messages, users, favorites, conversations"),
    limit: int = Query(50, ge=1, le=100, description="Items per page"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Comprehensive companion engagement, favorites, popularity rankings, and interaction metrics."""
    # 1. Fetch filtered characters
    char_stmt = select(Character)
    if category:
        char_stmt = char_stmt.where(func.lower(Character.category) == category.lower().strip())
    if search:
        s_term = f"%{search.lower().strip()}%"
        char_stmt = char_stmt.where(
            or_(
                func.lower(Character.name).like(s_term),
                func.lower(Character.tagline).like(s_term),
            )
        )

    chars = (await db.execute(char_stmt)).scalars().all()
    if not chars:
        return AdminCharacterAnalyticsResponse(
            total_characters=0, total_messages=0, total_conversations=0, total_favorites=0, characters=[]
        )

    char_ids = [c.id for c in chars]

    # 2. Registered Messages, Conversations & Unique Users (single GROUP BY query)
    msg_stmt = select(
        Conversation.character_id,
        func.count(distinct(Conversation.id)).label("conv_count"),
        func.count(Message.id).label("msg_count"),
        func.count(distinct(Conversation.user_id)).label("unique_users"),
    ).join(
        Message, Message.conversation_id == Conversation.id
    ).where(
        Conversation.character_id.in_(char_ids)
    )
    if start_date:
        msg_stmt = msg_stmt.where(Message.created_at >= start_date)
    if end_date:
        msg_stmt = msg_stmt.where(Message.created_at <= end_date)

    msg_stmt = msg_stmt.group_by(Conversation.character_id)
    msg_rows = (await db.execute(msg_stmt)).all()
    msg_map = {
        r.character_id: (r.conv_count or 0, r.msg_count or 0, r.unique_users or 0)
        for r in msg_rows
    }

    # 3. Guest Replies (single GROUP BY query)
    guest_stmt = select(
        GuestSession.first_character_id,
        func.coalesce(func.sum(GuestSession.ai_replies_used), 0).label("guest_msgs"),
        func.count(distinct(GuestSession.id)).label("unique_guests"),
    ).where(
        GuestSession.first_character_id.in_(char_ids)
    )
    if start_date:
        guest_stmt = guest_stmt.where(GuestSession.created_at >= start_date)
    if end_date:
        guest_stmt = guest_stmt.where(GuestSession.created_at <= end_date)

    guest_stmt = guest_stmt.group_by(GuestSession.first_character_id)
    guest_rows = (await db.execute(guest_stmt)).all()
    guest_map = {
        r.first_character_id: (r.guest_msgs or 0, r.unique_guests or 0)
        for r in guest_rows
    }

    # 4. Favorites count (single GROUP BY query from user_favorites)
    fav_stmt = select(
        UserFavorite.character_id,
        func.count(UserFavorite.id).label("fav_count"),
    ).where(
        UserFavorite.character_id.in_(char_ids)
    ).group_by(UserFavorite.character_id)
    fav_rows = (await db.execute(fav_stmt)).all()
    fav_map = {r.character_id: r.fav_count or 0 for r in fav_rows}

    # 5. Assemble Character Analytics Items
    items: List[CharacterAnalyticsItem] = []
    tot_all_msgs = 0
    tot_all_convs = 0
    tot_all_favs = 0

    for c in chars:
        conv_c, reg_m, reg_u = msg_map.get(c.id, (0, 0, 0))
        guest_m, guest_u = guest_map.get(c.id, (0, 0))
        fav_c = fav_map.get(c.id, 0)

        tot_m = reg_m + guest_m
        tot_u = reg_u + guest_u

        tot_all_msgs += tot_m
        tot_all_convs += conv_c
        tot_all_favs += fav_c

        # Weighted Popularity Score: 50% messages, 30% unique chatters, 20% favorites
        pop_score = round((tot_m * 0.5) + (tot_u * 2.0) + (fav_c * 5.0), 2)

        items.append(
            CharacterAnalyticsItem(
                character_id=str(c.id),
                name=c.name,
                avatar_url=c.avatar_url,
                category=c.category or "General",
                is_featured=c.is_featured or False,
                is_active=c.is_active or False,
                conversations_count=conv_c,
                messages_count=tot_m,
                registered_messages=reg_m,
                guest_messages=guest_m,
                unique_users=tot_u,
                favorites_count=fav_c,
                popularity_score=pop_score,
            )
        )

    # 6. Sorting & Popularity Ranking
    sort_key = sort_by.lower().strip()
    if sort_key == "messages":
        items.sort(key=lambda x: x.messages_count, reverse=True)
    elif sort_key == "users":
        items.sort(key=lambda x: x.unique_users, reverse=True)
    elif sort_key == "favorites":
        items.sort(key=lambda x: x.favorites_count, reverse=True)
    elif sort_key == "conversations":
        items.sort(key=lambda x: x.conversations_count, reverse=True)
    else:  # popularity (default)
        items.sort(key=lambda x: (x.popularity_score, x.messages_count), reverse=True)

    # Assign 1-indexed popularity ranks
    for rank, item in enumerate(items, start=1):
        item.popularity_rank = rank

    paginated_items = items[offset : offset + limit]

    return AdminCharacterAnalyticsResponse(
        total_characters=len(chars),
        total_messages=tot_all_msgs,
        total_conversations=tot_all_convs,
        total_favorites=tot_all_favs,
        characters=paginated_items,
    )

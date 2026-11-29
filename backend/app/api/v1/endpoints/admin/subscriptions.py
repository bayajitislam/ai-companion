"""Admin VIP Subscription and subscriber visibility routes."""
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import case, distinct, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, get_db
from app.models.payment import PaymentTransaction
from app.models.user import User
from app.schemas.admin_payment import (
    AdminSubscriptionItemResponse,
    AdminSubscriptionListResponse,
    AdminSubscriptionSummaryResponse,
    AdminSubscriptionTrendPoint,
    AdminSubscriptionTrendsResponse,
)

router = APIRouter()


def map_plan_name(product_id: Optional[str]) -> str:
    """Map App Store / Google Play product identifiers to friendly plan titles."""
    if not product_id:
        return "VIP Subscription"
    p_lower = product_id.lower().strip()
    if any(k in p_lower for k in ("yearly", "annual", "$rc_annual")):
        return "Annual Plan"
    if any(k in p_lower for k in ("monthly", "$rc_monthly")):
        return "Monthly Plan"
    if "weekly" in p_lower:
        return "Weekly Plan"
    if "lifetime" in p_lower:
        return "Lifetime VIP"
    return product_id


def _safe_datetime(val: Any) -> Optional[datetime]:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
    from datetime import date
    if isinstance(val, date):
        return datetime.combine(val, datetime.min.time(), tzinfo=timezone.utc)
    return None


@router.get("", response_model=AdminSubscriptionListResponse)
@router.get("/", response_model=AdminSubscriptionListResponse, include_in_schema=False)
async def list_subscriptions(
    response: Response,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
    limit: int = Query(50, ge=1, le=100, description="Items per page"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    status: Optional[str] = Query(None, description="Filter: ACTIVE, CANCELLED, EXPIRED, or ALL"),
    product_id: Optional[str] = None,
    store: Optional[str] = None,
    environment: Optional[str] = None,
    search: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
) -> Any:
    """Paginated list of VIP subscribers with real-time status and transaction history."""
    now_utc = datetime.now(timezone.utc)

    # 1. Base query: Users who are currently premium OR have payment transaction history
    vip_user_subq = select(distinct(PaymentTransaction.user_id)).where(PaymentTransaction.user_id.isnot(None))
    base_user_stmt = select(User).where(
        or_(
            User.is_premium == True,  # noqa: E712
            User.id.in_(vip_user_subq),
        )
    )

    if search:
        term = f"%{search.lower().strip()}%"
        base_user_stmt = base_user_stmt.where(
            or_(
                func.lower(User.email).like(term),
                func.lower(User.full_name).like(term),
            )
        )

    if start_date:
        base_user_stmt = base_user_stmt.where(User.created_at >= start_date)
    if end_date:
        base_user_stmt = base_user_stmt.where(User.created_at <= end_date)

    users = (await db.execute(base_user_stmt)).scalars().all()
    if not users:
        response.headers["X-Total-Count"] = "0"
        return AdminSubscriptionListResponse(
            total=0, page=1, limit=limit, active_count=0, cancelled_count=0, expired_count=0, items=[]
        )

    user_ids = [u.id for u in users]

    # 2. Fetch all payment transactions for these users ordered by created_at desc
    tx_stmt = (
        select(PaymentTransaction)
        .where(PaymentTransaction.user_id.in_(user_ids))
        .order_by(PaymentTransaction.created_at.desc())
    )
    all_txs = (await db.execute(tx_stmt)).scalars().all()

    # Map latest transaction per user
    user_latest_tx: Dict[uuid.UUID, PaymentTransaction] = {}
    for tx in all_txs:
        if tx.user_id and tx.user_id not in user_latest_tx:
            user_latest_tx[tx.user_id] = tx

    # 3. Assemble subscription items and determine live status
    all_items: List[AdminSubscriptionItemResponse] = []
    active_count = 0
    cancelled_count = 0
    expired_count = 0

    for u in users:
        latest_tx = user_latest_tx.get(u.id)
        prod_id = latest_tx.product_id if latest_tx else None
        tx_store = latest_tx.store if latest_tx else None
        tx_env = latest_tx.environment if latest_tx else None
        tx_expires = _safe_datetime(latest_tx.expires_at) if latest_tx else None
        tx_purchased = _safe_datetime(latest_tx.purchased_at or latest_tx.created_at) if latest_tx else None
        orig_id = latest_tx.original_transaction_id if latest_tx else None
        latest_id = latest_tx.transaction_id if latest_tx else None

        # Determine status:
        if u.is_premium:
            if latest_tx and latest_tx.event_type == "CANCELLATION":
                sub_status = "CANCELLED"
                cancelled_count += 1
            else:
                sub_status = "ACTIVE"
                active_count += 1
        else:
            sub_status = "EXPIRED"
            expired_count += 1

        # Check in-memory filters (status, product_id, store, environment)
        if status and status.upper() != "ALL":
            if sub_status != status.upper().strip():
                continue
        if product_id and prod_id != product_id.strip():
            continue
        if store and tx_store != store.upper().strip():
            continue
        if environment and tx_env != environment.upper().strip():
            continue

        all_items.append(
            AdminSubscriptionItemResponse(
                user_id=u.id,
                user_email=u.email,
                user_full_name=u.full_name,
                is_premium=u.is_premium,
                status=sub_status,
                product_id=prod_id,
                plan_name=map_plan_name(prod_id),
                store=tx_store,
                environment=tx_env,
                original_transaction_id=orig_id,
                latest_transaction_id=latest_id,
                purchased_at=tx_purchased,
                expires_at=tx_expires,
                user_created_at=_safe_datetime(u.created_at) or now_utc,
                last_active_date=_safe_datetime(u.last_active_date),
            )
        )

    # Sort items: Active first, then Cancelled, then Expired (within groups by purchased_at desc)
    status_order = {"ACTIVE": 0, "CANCELLED": 1, "EXPIRED": 2}
    all_items.sort(
        key=lambda item: (
            status_order.get(item.status, 3),
            -(item.purchased_at.timestamp() if item.purchased_at else 0.0),
        )
    )

    total_filtered = len(all_items)
    paginated_items = all_items[offset : offset + limit]

    response.headers["X-Total-Count"] = str(total_filtered)
    response.headers["Access-Control-Expose-Headers"] = "X-Total-Count"

    current_page = (offset // limit) + 1 if limit > 0 else 1

    return AdminSubscriptionListResponse(
        total=total_filtered,
        page=current_page,
        limit=limit,
        active_count=active_count,
        cancelled_count=cancelled_count,
        expired_count=expired_count,
        items=paginated_items,
    )


@router.get("/summary", response_model=AdminSubscriptionSummaryResponse)
async def get_subscription_summary(
    environment: Optional[str] = Query("PRODUCTION", description="Environment: PRODUCTION, SANDBOX, or ALL"),
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """High-level summary of active VIP members, cancellations, expirations, and subscriber growth."""
    now_utc = datetime.now(timezone.utc)
    today_start = now_utc.replace(hour=0, minute=0, second=0, microsecond=0)
    seven_days_ago = now_utc - timedelta(days=7)
    thirty_days_ago = now_utc - timedelta(days=30)

    # 1. Authoritative active VIP count from User table
    active_vip_count = (
        await db.execute(select(func.count(User.id)).where(User.is_premium == True))  # noqa: E712
    ).scalar() or 0

    # 2. Financial & Event aggregates from PaymentTransaction
    env_filter = []
    if environment and environment.upper() != "ALL":
        env_filter.append(PaymentTransaction.environment == environment.upper().strip())

    # Count monthly vs yearly
    plan_stmt = select(
        func.count(case((PaymentTransaction.product_id.in_(["vip_monthly", "vip-monthly-plan", "vip_monthly:vip-monthly-plan", "$rc_monthly", "monthly"]), 1))).label("monthly_count"),
        func.count(case((PaymentTransaction.product_id.in_(["vip_yearly", "vip-yearly", "vip_monthly:vip-yearly", "vip_annual", "$rc_annual", "annual"]), 1))).label("yearly_count"),
        func.count(case((PaymentTransaction.event_type == "CANCELLATION", 1))).label("cancellations"),
        func.count(case((PaymentTransaction.event_type.in_(["EXPIRATION", "REFUND"]), 1))).label("expirations"),
        func.count(case(((PaymentTransaction.event_type == "INITIAL_PURCHASE") & (PaymentTransaction.created_at >= today_start), 1))).label("new_today"),
        func.count(case(((PaymentTransaction.event_type == "INITIAL_PURCHASE") & (PaymentTransaction.created_at >= seven_days_ago), 1))).label("new_7d"),
        func.count(case(((PaymentTransaction.event_type == "INITIAL_PURCHASE") & (PaymentTransaction.created_at >= thirty_days_ago), 1))).label("new_30d"),
    ).where(PaymentTransaction.event_type.in_(["INITIAL_PURCHASE", "RENEWAL", "CANCELLATION", "EXPIRATION", "REFUND"]))
    if env_filter:
        plan_stmt = plan_stmt.where(*env_filter)

    row = (await db.execute(plan_stmt)).one()

    monthly_count = row.monthly_count or 0
    yearly_count = row.yearly_count or 0
    cancelled_count = row.cancellations or 0
    expired_count = row.expirations or 0
    new_today = row.new_today or 0
    new_7d = row.new_7d or 0
    new_30d = row.new_30d or 0

    # Growth rate calculation: (new_30d / (active_vip_count - new_30d + 1) * 100)
    baseline = max(1, active_vip_count - new_30d)
    growth_rate = round((new_30d / baseline) * 100.0, 2)

    return AdminSubscriptionSummaryResponse(
        active_vip_count=active_vip_count,
        expired_vip_count=expired_count,
        cancelled_vip_count=cancelled_count,
        monthly_subscriptions_count=monthly_count,
        yearly_subscriptions_count=yearly_count,
        new_vip_today=new_today,
        new_vip_7d=new_7d,
        new_vip_30d=new_30d,
        vip_growth_rate_pct=growth_rate,
    )


@router.get("/trends", response_model=AdminSubscriptionTrendsResponse)
async def get_subscription_trends(
    time_range: str = Query("1w", alias="range", description="Time range: 7d/1w, 30d/1m, 12m/1y, 5y"),
    environment: Optional[str] = Query("PRODUCTION", description="Environment: PRODUCTION, SANDBOX, or ALL"),
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Historical subscription growth and lifecycle trends bucketed across time intervals."""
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

    # Fetch all payment transactions up to end_window in single query
    tx_stmt = select(
        PaymentTransaction.user_id,
        PaymentTransaction.created_at,
        PaymentTransaction.event_type,
        PaymentTransaction.expires_at,
        PaymentTransaction.environment,
    ).where(
        PaymentTransaction.created_at < end_window
    )
    if environment and environment.upper() != "ALL":
        tx_stmt = tx_stmt.where(PaymentTransaction.environment == environment.upper().strip())

    tx_rows = (await db.execute(tx_stmt)).all()

    points = []
    for b_start, b_end, label in buckets:
        # Point-in-time historical active VIP count
        active_vip_users = set()
        new_vips = 0
        renewals = 0
        cancellations = 0
        expirations = 0

        for r in tx_rows:
            if not r.user_id:
                continue
            r_created = r.created_at.replace(tzinfo=timezone.utc) if r.created_at.tzinfo is None else r.created_at
            if r_created > b_end:
                continue

            r_expires = (
                r.expires_at.replace(tzinfo=timezone.utc)
                if r.expires_at and r.expires_at.tzinfo is None
                else r.expires_at
            )

            # Entitlement tracking: user is VIP if their subscription is valid at check_point
            # For the current ongoing bucket, check_point is now (real-time active).
            # For past historical buckets, check_point is b_end (active at bucket conclusion).
            check_point = min(now, b_end)
            if r.event_type in ("INITIAL_PURCHASE", "RENEWAL", "UNCANCELLATION", "PRODUCT_CHANGE", "SUBSCRIPTION_EXTENDED"):
                if r_expires is not None:
                    if r_expires >= check_point:
                        active_vip_users.add(r.user_id)
                else:
                    if b_start <= r_created < b_end:
                        active_vip_users.add(r.user_id)
            elif r.event_type in ("REFUND", "EXPIRATION"):
                active_vip_users.discard(r.user_id)

            # Event counts within this specific bucket
            if b_start <= r_created < b_end:
                if r.event_type in ("INITIAL_PURCHASE", "UNCANCELLATION"):
                    new_vips += 1
                elif r.event_type == "RENEWAL":
                    renewals += 1
                elif r.event_type == "CANCELLATION":
                    cancellations += 1
                elif r.event_type in ("EXPIRATION", "REFUND"):
                    expirations += 1

        points.append(
            AdminSubscriptionTrendPoint(
                date_label=label,
                timestamp=b_start,
                active_vip_count=len(active_vip_users),
                new_vip_count=new_vips,
                renewals_count=renewals,
                cancellations_count=cancellations,
                expirations_count=expirations,
            )
        )

    return AdminSubscriptionTrendsResponse(range=time_range, points=points)


@router.get("/{user_id}", response_model=AdminSubscriptionItemResponse)
async def get_subscription_by_user_id(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Retrieve detailed VIP subscription and latest transaction for a specific user."""
    from fastapi import HTTPException
    u = await db.get(User, user_id)
    if not u:
        raise HTTPException(status_code=404, detail="User not found")

    tx_stmt = (
        select(PaymentTransaction)
        .where(PaymentTransaction.user_id == user_id)
        .order_by(PaymentTransaction.created_at.desc())
        .limit(1)
    )
    latest_tx = (await db.execute(tx_stmt)).scalar_one_or_none()

    prod_id = latest_tx.product_id if latest_tx else None
    tx_store = latest_tx.store if latest_tx else None
    tx_env = latest_tx.environment if latest_tx else None
    tx_expires = _safe_datetime(latest_tx.expires_at) if latest_tx else None
    tx_purchased = _safe_datetime(latest_tx.purchased_at or latest_tx.created_at) if latest_tx else None
    orig_id = latest_tx.original_transaction_id if latest_tx else None
    latest_id = latest_tx.transaction_id if latest_tx else None

    if u.is_premium:
        if latest_tx and latest_tx.event_type == "CANCELLATION":
            sub_status = "CANCELLED"
        else:
            sub_status = "ACTIVE"
    else:
        sub_status = "EXPIRED"

    now_utc = datetime.now(timezone.utc)
    return AdminSubscriptionItemResponse(
        user_id=u.id,
        user_email=u.email,
        user_full_name=u.full_name,
        is_premium=u.is_premium,
        status=sub_status,
        product_id=prod_id,
        plan_name=map_plan_name(prod_id),
        store=tx_store,
        environment=tx_env,
        original_transaction_id=orig_id,
        latest_transaction_id=latest_id,
        purchased_at=tx_purchased,
        expires_at=tx_expires,
        user_created_at=_safe_datetime(u.created_at) or now_utc,
        last_active_date=_safe_datetime(u.last_active_date),
    )


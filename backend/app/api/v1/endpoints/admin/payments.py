"""Admin payments and revenue management routes."""
from datetime import datetime, timedelta, timezone
from typing import Any, List, Optional
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_admin_user, get_db
from app.models.payment import PaymentTransaction
from app.models.user import User
from app.schemas.admin_payment import (
    AdminPaymentListResponse,
    AdminPaymentSummaryResponse,
    AdminPaymentTransactionResponse,
    AdminRevenueTrendPoint,
    AdminRevenueTrendsResponse,
)

router = APIRouter()


@router.get("/payments", response_model=AdminPaymentListResponse)
async def list_payments(
    response: Response,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
    limit: int = Query(50, ge=1, le=100, description="Items per page"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    search: Optional[str] = None,
    user_id: Optional[uuid.UUID] = None,
    event_type: Optional[str] = None,
    status: Optional[str] = None,
    product_id: Optional[str] = None,
    store: Optional[str] = None,
    environment: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
) -> Any:
    """Paginated list of payment transactions with robust filtering and total count."""
    base_stmt = select(PaymentTransaction)

    # Filtering
    if user_id:
        base_stmt = base_stmt.where(PaymentTransaction.user_id == user_id)
    if event_type:
        base_stmt = base_stmt.where(PaymentTransaction.event_type == event_type.upper().strip())
    if status:
        base_stmt = base_stmt.where(PaymentTransaction.status == status.upper().strip())
    if product_id:
        base_stmt = base_stmt.where(PaymentTransaction.product_id == product_id.strip())
    if store:
        base_stmt = base_stmt.where(PaymentTransaction.store == store.upper().strip())
    if environment:
        base_stmt = base_stmt.where(PaymentTransaction.environment == environment.upper().strip())
    if start_date:
        base_stmt = base_stmt.where(PaymentTransaction.created_at >= start_date)
    if end_date:
        base_stmt = base_stmt.where(PaymentTransaction.created_at <= end_date)

    if search:
        term = f"%{search.lower()}%"
        # Search transaction IDs, product_id, or user email
        matching_user_ids = select(User.id).where(
            or_(
                func.lower(User.email).like(term),
                func.lower(User.full_name).like(term),
            )
        )
        base_stmt = base_stmt.where(
            or_(
                func.lower(PaymentTransaction.transaction_id).like(term),
                func.lower(PaymentTransaction.original_transaction_id).like(term),
                func.lower(PaymentTransaction.product_id).like(term),
                PaymentTransaction.user_id.in_(matching_user_ids),
            )
        )

    # Total Count & Financial Metrics in Current Filter
    subq = base_stmt.subquery()
    count_stmt = select(func.count()).select_from(subq)
    total_count = (await db.execute(count_stmt)).scalar() or 0

    gross_stmt = select(
        func.coalesce(
            func.sum(
                case(
                    (subq.c.event_type.in_(["INITIAL_PURCHASE", "RENEWAL", "NON_RENEWING_PURCHASE"]), subq.c.amount_usd),
                    else_=0.0,
                )
            ),
            0.0,
        ).label("gross"),
        func.coalesce(
            func.sum(
                case(
                    (subq.c.event_type == "REFUND", subq.c.amount_usd),
                    else_=0.0,
                )
            ),
            0.0,
        ).label("refunds"),
    ).select_from(subq)

    
    fin_row = (await db.execute(gross_stmt)).one()
    gross_vol = float(fin_row.gross or 0.0)
    refund_vol = float(fin_row.refunds or 0.0)
    net_vol = gross_vol - refund_vol

    # Fetch paginated items
    items_stmt = base_stmt.order_by(PaymentTransaction.created_at.desc()).limit(limit).offset(offset)
    records = (await db.execute(items_stmt)).scalars().all()

    # Preload users for items
    user_ids = [r.user_id for r in records if r.user_id]
    user_map = {}
    if user_ids:
        u_res = await db.execute(select(User).where(User.id.in_(user_ids)))
        user_map = {u.id: u for u in u_res.scalars().all()}

    items = []
    for r in records:
        u = user_map.get(r.user_id) if r.user_id else None
        items.append(
            AdminPaymentTransactionResponse(
                id=r.id,
                user_id=r.user_id,
                user_email=u.email if u else None,
                user_full_name=u.full_name if u else None,
                provider=r.provider,
                product_id=r.product_id,
                transaction_id=r.transaction_id,
                original_transaction_id=r.original_transaction_id,
                event_type=r.event_type,
                status=r.status,
                amount_usd=r.amount_usd,
                currency=r.currency,
                store=r.store,
                environment=r.environment,
                expires_at=r.expires_at,
                purchased_at=r.purchased_at,
                created_at=r.created_at,
                updated_at=r.updated_at,
            )
        )

    # Expose total header for standard pagination
    response.headers["X-Total-Count"] = str(total_count)
    response.headers["Access-Control-Expose-Headers"] = "X-Total-Count"

    current_page = (offset // limit) + 1 if limit > 0 else 1

    return AdminPaymentListResponse(
        total=total_count,
        page=current_page,
        limit=limit,
        gross_revenue_usd=round(gross_vol, 4),
        refund_volume_usd=round(refund_vol, 4),
        net_revenue_usd=round(net_vol, 4),
        items=items,
    )


@router.get("/payments/summary", response_model=AdminPaymentSummaryResponse)
async def get_payment_summary(
    environment: Optional[str] = Query("PRODUCTION", description="Environment filter: PRODUCTION, SANDBOX, or ALL"),
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Summary of revenue, active VIP subscribers, and transaction health metrics."""
    base_filter = []
    if environment and environment.upper() != "ALL":
        base_filter.append(PaymentTransaction.environment == environment.upper().strip())

    summary_stmt = select(
        func.count(PaymentTransaction.id).label("total_tx"),
        func.count(case((PaymentTransaction.status == "ACTIVE", 1))).label("successful_tx"),
        func.count(case((PaymentTransaction.event_type == "REFUND", 1))).label("refund_count"),
        func.count(case((PaymentTransaction.amount_usd.isnot(None), 1))).label("with_amount"),
        func.count(case((PaymentTransaction.amount_usd.is_(None), 1))).label("missing_amount"),
        func.coalesce(
            func.sum(
                case(
                    (PaymentTransaction.event_type.in_(["INITIAL_PURCHASE", "RENEWAL", "NON_RENEWING_PURCHASE"]), PaymentTransaction.amount_usd),
                    else_=0.0,
                )
            ),
            0.0,
        ).label("gross_revenue"),
        func.coalesce(
            func.sum(
                case(
                    (PaymentTransaction.event_type == "REFUND", PaymentTransaction.amount_usd),
                    else_=0.0,
                )
            ),
            0.0,
        ).label("refund_revenue"),
        func.count(
            case(
                (
                    PaymentTransaction.product_id.in_(["vip_monthly", "$rc_monthly", "monthly"]),
                    1,
                )
            )
        ).label("monthly_count"),
        func.count(
            case(
                (
                    PaymentTransaction.product_id.in_(["vip_yearly", "vip_annual", "$rc_annual", "annual"]),
                    1,
                )
            )
        ).label("yearly_count"),
    )
    if base_filter:
        summary_stmt = summary_stmt.where(*base_filter)

    row = (await db.execute(summary_stmt)).one()

    # Active VIP users from authoritative User table
    active_vip_count = (
        await db.execute(select(func.count(User.id)).where(User.is_premium == True))  # noqa: E712
    ).scalar() or 0

    gross = float(row.gross_revenue or 0.0)
    refunds = float(row.refund_revenue or 0.0)
    net = gross - refunds

    return AdminPaymentSummaryResponse(
        gross_revenue_usd=round(gross, 4),
        refunds_usd=round(refunds, 4),
        net_revenue_usd=round(net, 4),
        total_transactions=row.total_tx or 0,
        successful_transactions=row.successful_tx or 0,
        refund_count=row.refund_count or 0,
        active_vip_count=active_vip_count,
        monthly_subscriptions_count=row.monthly_count or 0,
        yearly_subscriptions_count=row.yearly_count or 0,
        records_with_amount_count=row.with_amount or 0,
        records_missing_amount_count=row.missing_amount or 0,
    )


@router.get("/payments/trends", response_model=AdminRevenueTrendsResponse)
async def get_payment_trends(
    time_range: str = Query("1w", alias="range", description="Time range: 7d/1w, 30d/1m, 12m/1y, 5y"),
    environment: Optional[str] = Query("PRODUCTION", description="Environment: PRODUCTION, SANDBOX, or ALL"),
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Historical revenue and subscription trends aggregated with O(1) database queries."""
    now = datetime.now(timezone.utc)
    norm_range = time_range.lower().strip()

    buckets = []
    if norm_range in ("7d", "1w"):
        for i in range(6, -1, -1):
            day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            buckets.append((day_start, day_end, day_start.strftime("%b %d")))
    elif norm_range in ("30d", "1m"):
        for i in range(29, -1, -1):
            day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            buckets.append((day_start, day_end, day_start.strftime("%b %d")))
    elif norm_range in ("12m", "1y"):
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
        for i in range(4, -1, -1):
            year_val = now.year - i
            year_start = datetime(year_val, 1, 1, tzinfo=timezone.utc)
            year_end = datetime(year_val + 1, 1, 1, tzinfo=timezone.utc)
            buckets.append((year_start, year_end, str(year_val)))
    else:
        # Fallback to 7 days
        for i in range(6, -1, -1):
            day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            buckets.append((day_start, day_end, day_start.strftime("%b %d")))

    start_window = buckets[0][0]
    end_window = buckets[-1][1]

    # Fetch all payment transactions in the range in 1 single bulk query
    tx_query = select(
        PaymentTransaction.created_at,
        PaymentTransaction.event_type,
        PaymentTransaction.amount_usd,
        PaymentTransaction.environment,
    ).where(
        PaymentTransaction.created_at >= start_window,
        PaymentTransaction.created_at < end_window,
    )
    if environment and environment.upper() != "ALL":
        tx_query = tx_query.where(PaymentTransaction.environment == environment.upper().strip())

    tx_rows = (await db.execute(tx_query)).all()

    points = []
    for b_start, b_end, label in buckets:
        # Aggregate in-memory over the fetched rows for this bucket
        b_txs = [r for r in tx_rows if b_start <= r.created_at.replace(tzinfo=timezone.utc) < b_end]

        gross = sum(float(r.amount_usd or 0.0) for r in b_txs if r.event_type in ("INITIAL_PURCHASE", "RENEWAL", "NON_RENEWING_PURCHASE"))
        refunds = sum(float(r.amount_usd or 0.0) for r in b_txs if r.event_type == "REFUND")
        net = gross - refunds
        new_vips = sum(1 for r in b_txs if r.event_type in ("INITIAL_PURCHASE", "UNCANCELLATION"))
        cancelled = sum(1 for r in b_txs if r.event_type in ("CANCELLATION", "EXPIRATION", "REFUND"))

        points.append(
            AdminRevenueTrendPoint(
                date_label=label,
                timestamp=b_start,
                gross_revenue_usd=round(gross, 4),
                refunds_usd=round(refunds, 4),
                net_revenue_usd=round(net, 4),
                transaction_count=len(b_txs),
                new_vip_count=new_vips,
                cancelled_vip_count=cancelled,
            )
        )

    return AdminRevenueTrendsResponse(
        range=time_range,
        environment=environment or "PRODUCTION",
        points=points,
    )


@router.get("/payments/{payment_id}", response_model=AdminPaymentTransactionResponse)
async def get_payment_detail(
    payment_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Fetch single payment transaction details."""
    result = await db.execute(select(PaymentTransaction).where(PaymentTransaction.id == payment_id))
    transaction = result.scalar_one_or_none()
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Payment transaction '{payment_id}' not found.",
        )

    user = None
    if transaction.user_id:
        user_res = await db.execute(select(User).where(User.id == transaction.user_id))
        user = user_res.scalar_one_or_none()

    return AdminPaymentTransactionResponse(
        id=transaction.id,
        user_id=transaction.user_id,
        user_email=user.email if user else None,
        user_full_name=user.full_name if user else None,
        provider=transaction.provider,
        product_id=transaction.product_id,
        transaction_id=transaction.transaction_id,
        original_transaction_id=transaction.original_transaction_id,
        event_type=transaction.event_type,
        status=transaction.status,
        amount_usd=transaction.amount_usd,
        currency=transaction.currency,
        store=transaction.store,
        environment=transaction.environment,
        expires_at=transaction.expires_at,
        purchased_at=transaction.purchased_at,
        created_at=transaction.created_at,
        updated_at=transaction.updated_at,
    )

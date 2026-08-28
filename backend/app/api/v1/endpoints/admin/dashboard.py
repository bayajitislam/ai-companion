"""Admin Dashboard Aggregation API (Prompt 6).

Consumes verified Admin V2 analytics services (system analytics, revenue/payments,
VIP subscriptions, AI analytics, and guest funnel) to produce a ready-to-render
dashboard payload containing KPIs with period-over-period delta changes and
time-series chart series across 7d, 30d, 12m, and 5y.
"""
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, get_db
from app.models.user import User
from app.schemas.admin_dashboard import (
    AdminDashboardResponse,
    DashboardChartPoint,
    DashboardCharts,
    DashboardKPIItem,
    DashboardKPISummary,
)
from .analytics import (
    get_admin_ai_analytics,
    get_admin_guest_funnel,
    get_analytics_trends,
    get_system_analytics,
)
from .payments import get_payment_summary, get_payment_trends
from .subscriptions import get_subscription_summary, get_subscription_trends

router = APIRouter()

ALLOWED_PERIODS = {"today", "24h", "1d", "7d", "1w", "30d", "1m", "12m", "1y", "5y"}


def _calc_kpi_delta(
    key: str,
    label: str,
    current: float | int,
    previous: float | int,
    unit: Optional[str] = None,
    is_currency: bool = False,
    is_pct: bool = False,
) -> DashboardKPIItem:
    """Calculate percentage change, direction, and presentation-ready strings."""
    curr_f = float(current)
    prev_f = float(previous)

    if prev_f > 0:
        change_pct = round(((curr_f - prev_f) / prev_f) * 100.0, 2)
    elif curr_f > 0:
        change_pct = 100.0
    else:
        change_pct = 0.0

    if change_pct > 0:
        direction = "up"
        fmt_change = f"+{change_pct:.1f}%"
    elif change_pct < 0:
        direction = "down"
        fmt_change = f"{change_pct:.1f}%"
    else:
        direction = "flat"
        fmt_change = "0.0%"

    if is_currency:
        fmt_val = f"${curr_f:,.2f}"
    elif is_pct:
        fmt_val = f"{curr_f:.1f}%"
    elif isinstance(current, int) or curr_f.is_integer():
        fmt_val = f"{int(curr_f):,}"
    else:
        fmt_val = f"{curr_f:,.2f}"

    return DashboardKPIItem(
        key=key,
        label=label,
        current_value=round(curr_f, 4),
        previous_value=round(prev_f, 4),
        change_pct=change_pct,
        trend_direction=direction,
        formatted_value=fmt_val,
        formatted_change=fmt_change,
        unit=unit or ("$" if is_currency else ("%" if is_pct else None)),
    )


@router.get("/dashboard", response_model=AdminDashboardResponse)
async def get_admin_dashboard(
    period: str = Query("7d", description="Time period: 7d, 30d, 12m, 5y"),
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Consolidated Admin V2 Dashboard consuming domain analytics services.
    
    Provides ready-to-display KPI delta metrics and aligned chart points without
    requiring client-side calculations.
    """
    norm_period = period.lower().strip()
    if norm_period not in ALLOWED_PERIODS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid period '{period}'. Allowed periods: 7d, 30d, 12m, 5y",
        )

    # Normalize aliases
    canonical_period = (
        "today"
        if norm_period in ("today", "24h", "1d")
        else (
            "7d"
            if norm_period in ("7d", "1w")
            else (
                "30d"
                if norm_period in ("30d", "1m")
                else ("12m" if norm_period in ("12m", "1y") else "5y")
            )
        )
    )

    # 1. Fetch domain analytics concurrently / sequentially via shared services
    sys_analytics: Dict[str, Any] = await get_system_analytics(db=db, admin_user=admin_user)
    sys_trends = await get_analytics_trends(time_range=canonical_period, db=db, admin_user=admin_user)
    
    sub_summary = await get_subscription_summary(environment="ALL", db=db, admin_user=admin_user)
    sub_trends = await get_subscription_trends(time_range=canonical_period, environment="ALL", db=db, admin_user=admin_user)
    
    pay_summary = await get_payment_summary(environment="ALL", db=db, admin_user=admin_user)
    pay_trends = await get_payment_trends(time_range=canonical_period, environment="ALL", db=db, admin_user=admin_user)
    
    ai_analytics = await get_admin_ai_analytics(time_range=canonical_period, db=db, admin_user=admin_user)
    guest_funnel = await get_admin_guest_funnel(time_range=canonical_period, db=db, admin_user=admin_user)

    # 2. Extract Trend Points and Compute Period Halves for Previous-Period Delta
    gen_points = sys_trends.points
    sub_points = sub_trends.points
    pay_points = pay_trends.points
    ai_points = ai_analytics.trends
    guest_points = guest_funnel.trends

    n_pts = len(gen_points)
    mid_idx = max(1, n_pts // 2)

    # User Growth Deltas (split bucket window)
    curr_new_users = sum(p.new_users for p in gen_points[mid_idx:])
    prev_new_users = sum(p.new_users for p in gen_points[:mid_idx])

    # Revenue Deltas
    curr_revenue = sum(p.net_revenue_usd for p in pay_points[mid_idx:])
    prev_revenue = sum(p.net_revenue_usd for p in pay_points[:mid_idx])

    # AI Cost & Generations Deltas
    curr_ai_cost = sum(p.cost_usd for p in ai_points[mid_idx:])
    prev_ai_cost = sum(p.cost_usd for p in ai_points[:mid_idx])

    curr_ai_gens = sum(p.generations for p in ai_points[mid_idx:])
    prev_ai_gens = sum(p.generations for p in ai_points[:mid_idx])

    # Guest Signups / Conversion Deltas
    curr_guest_signups = sum(p.signups for p in guest_points[mid_idx:])
    prev_guest_signups = sum(p.signups for p in guest_points[:mid_idx])
    curr_guest_sess = sum(p.sessions_created for p in guest_points[mid_idx:])
    prev_guest_sess = sum(p.sessions_created for p in guest_points[:mid_idx])
    curr_guest_rate = (curr_guest_signups / curr_guest_sess * 100.0) if curr_guest_sess > 0 else 0.0
    prev_guest_rate = (prev_guest_signups / prev_guest_sess * 100.0) if prev_guest_sess > 0 else 0.0

    # 3. Assemble Presentation-Ready KPIs
    kpi_total_users = _calc_kpi_delta(
        "total_users", "Total Registered Users", sys_analytics.get("total_users", 0), sys_analytics.get("total_users", 0) - curr_new_users, unit="users"
    )
    kpi_active_users = _calc_kpi_delta(
        "active_users", "Active Users", sys_analytics.get("active_users", 0), sys_analytics.get("mau", 0), unit="users"
    )
    kpi_new_users = _calc_kpi_delta(
        "new_users", f"New Users ({canonical_period})", curr_new_users, prev_new_users, unit="users"
    )
    kpi_vip_users = _calc_kpi_delta(
        "vip_users", "Active VIP Subscribers", sub_summary.active_vip_count, sub_summary.active_vip_count - sub_summary.new_vip_30d, unit="VIPs"
    )
    kpi_revenue = _calc_kpi_delta(
        "revenue", f"Net Revenue ({canonical_period})", pay_summary.net_revenue_usd, prev_revenue, is_currency=True
    )
    kpi_ai_cost = _calc_kpi_delta(
        "ai_cost", f"AI Cost ({canonical_period})", ai_analytics.estimated_cost_usd, prev_ai_cost, is_currency=True
    )
    kpi_ai_gens = _calc_kpi_delta(
        "ai_generations", f"AI Generations ({canonical_period})", ai_analytics.total_generations, prev_ai_gens, unit="replies"
    )
    kpi_guest_conv = _calc_kpi_delta(
        "guest_conversion", "Guest Conversion Rate", guest_funnel.overall_conversion_rate_pct, prev_guest_rate, is_pct=True
    )
    kpi_reports = _calc_kpi_delta(
        "pending_reports", "Pending User Reports", sys_analytics.get("pending_reports_count", 0), 0, unit="reports"
    )
    kpi_errors = _calc_kpi_delta(
        "system_errors", "System Error Logs", sys_analytics.get("total_error_logs", 0), 0, unit="errors"
    )

    kpis_summary = DashboardKPISummary(
        total_users=kpi_total_users,
        active_users=kpi_active_users,
        new_users=kpi_new_users,
        vip_users=kpi_vip_users,
        revenue=kpi_revenue,
        ai_cost=kpi_ai_cost,
        ai_generations=kpi_ai_gens,
        guest_conversion=kpi_guest_conv,
        pending_reports=kpi_reports,
        system_errors=kpi_errors,
    )

    # 4. Construct Unified Aligned Chart Points
    merged_timeline: List[DashboardChartPoint] = []
    for i in range(n_pts):
        g_pt = gen_points[i] if i < len(gen_points) else None
        s_pt = sub_points[i] if i < len(sub_points) else None
        p_pt = pay_points[i] if i < len(pay_points) else None
        a_pt = ai_points[i] if i < len(ai_points) else None
        f_pt = guest_points[i] if i < len(guest_points) else None

        lbl = g_pt.date_label if g_pt else (s_pt.date_label if s_pt else (p_pt.date_label if p_pt else f"Point {i+1}"))
        ts = a_pt.timestamp if a_pt else (f_pt.timestamp if f_pt else datetime.now(timezone.utc).isoformat())

        chart_pt = DashboardChartPoint(
            date_label=lbl,
            timestamp=ts,
            new_users=g_pt.new_users if g_pt else 0,
            total_users=g_pt.total_users if g_pt else 0,
            active_vip_count=s_pt.active_vip_count if s_pt else 0,
            new_vips=s_pt.new_vip_count if s_pt else 0,
            gross_revenue_usd=p_pt.gross_revenue_usd if p_pt else 0.0,
            refund_usd=p_pt.refunds_usd if p_pt else 0.0,
            net_revenue_usd=p_pt.net_revenue_usd if p_pt else 0.0,
            ai_cost_usd=a_pt.cost_usd if a_pt else 0.0,
            ai_generations=a_pt.generations if a_pt else 0,
            guest_sessions=f_pt.sessions_created if f_pt else 0,
            guest_signups=f_pt.signups if f_pt else 0,
            guest_conversion_rate_pct=f_pt.conversion_rate_pct if f_pt else 0.0,
        )
        merged_timeline.append(chart_pt)

    charts_payload = DashboardCharts(
        user_growth=merged_timeline,
        vip_growth=merged_timeline,
        revenue=merged_timeline,
        ai_cost=merged_timeline,
        ai_generations=merged_timeline,
        guest_conversion=merged_timeline,
        timeline=merged_timeline,
    )

    return AdminDashboardResponse(
        period=canonical_period,
        generated_at=datetime.now(timezone.utc).isoformat(),
        kpis=kpis_summary,
        charts=charts_payload,
    )

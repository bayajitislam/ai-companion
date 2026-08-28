"""Admin AdMob Analytics and Monetization Tracking Routes."""
from datetime import datetime, timedelta, timezone
import json
from typing import Any, Dict, List, Optional
import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, get_db
from app.models.ad_telemetry import AdTelemetryEvent
from app.models.user import User
from app.schemas.ad_telemetry import (
    AdminAdBreakdownResponse,
    AdminAdCountryBreakdown,
    AdminAdCountryResponse,
    AdminAdPlacementMetric,
    AdminAdSummaryResponse,
    AdminAdTierMetric,
    AdminAdTrendPoint,
    AdminAdTrendsResponse,
)

router = APIRouter()

# ISO Country Code to Display Name Mapping
COUNTRY_NAMES: Dict[str, str] = {
    "BD": "Bangladesh",
    "IN": "India",
    "US": "United States",
    "GB": "United Kingdom",
    "PK": "Pakistan",
    "ID": "Indonesia",
    "PH": "Philippines",
    "BR": "Brazil",
    "DE": "Germany",
    "CA": "Canada",
    "FR": "France",
    "JP": "Japan",
    "KR": "South Korea",
    "VN": "Vietnam",
    "NG": "Nigeria",
    "EG": "Egypt",
    "MX": "Mexico",
    "TR": "Turkey",
    "SA": "Saudi Arabia",
    "AE": "United Arab Emirates",
    "MY": "Malaysia",
    "SG": "Singapore",
    "AU": "Australia",
    "IT": "Italy",
    "ES": "Spain",
    "RU": "Russia",
    "UNKNOWN": "Unknown / Direct",
}


@router.get("/summary", response_model=AdminAdSummaryResponse)
async def get_ad_analytics_summary(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Calculate aggregate AdMob performance, conversion funnel, bonus energy, and load failure diagnostics."""
    base_filter = []
    if start_date:
        base_filter.append(AdTelemetryEvent.created_at >= start_date)
    if end_date:
        base_filter.append(AdTelemetryEvent.created_at <= end_date)

    # 1. Main counts aggregation in a single query
    summary_stmt = select(
        func.count(case((AdTelemetryEvent.event_type == "IMPRESSION", 1))).label("total_imp"),
        func.count(case(((AdTelemetryEvent.event_type == "IMPRESSION") & (AdTelemetryEvent.ad_type == "INTERSTITIAL"), 1))).label("interstitial_imp"),
        func.count(case(((AdTelemetryEvent.event_type == "IMPRESSION") & (AdTelemetryEvent.ad_type == "REWARDED"), 1))).label("rewarded_imp"),
        func.count(case(((AdTelemetryEvent.event_type == "IMPRESSION") & (AdTelemetryEvent.ad_type == "BANNER"), 1))).label("banner_imp"),
        func.count(case((AdTelemetryEvent.event_type == "COMPLETED", 1))).label("rewarded_completed"),
        func.count(case((AdTelemetryEvent.event_type == "REWARD_CLAIMED", 1))).label("rewards_claimed"),
        func.count(case((AdTelemetryEvent.event_type == "FAILED_TO_LOAD", 1))).label("load_failures"),
        func.count(case((AdTelemetryEvent.event_type == "FAILED_TO_SHOW", 1))).label("show_failures"),
    )
    if base_filter:
        summary_stmt = summary_stmt.where(*base_filter)

    row = (await db.execute(summary_stmt)).one()

    total_imp = row.total_imp or 0
    interstitial_imp = row.interstitial_imp or 0
    rewarded_imp = row.rewarded_imp or 0
    banner_imp = row.banner_imp or 0
    rewarded_comp = row.rewarded_completed or 0
    rewards_claimed = row.rewards_claimed or 0
    load_failures = row.load_failures or 0
    show_failures = row.show_failures or 0

    # 2. Unique Viewers Breakdown (Users + Guests)
    viewer_stmt = select(
        func.count(distinct(AdTelemetryEvent.user_id)).label("unique_users"),
        func.count(distinct(AdTelemetryEvent.guest_session_id)).label("unique_guests"),
        func.count(distinct(case((AdTelemetryEvent.user_tier == "FREE", AdTelemetryEvent.user_id)))).label("free_users"),
        func.count(distinct(case((AdTelemetryEvent.user_tier == "VIP", AdTelemetryEvent.user_id)))).label("vip_users"),
    ).where(AdTelemetryEvent.event_type == "IMPRESSION")
    if base_filter:
        viewer_stmt = viewer_stmt.where(*base_filter)

    viewer_row = (await db.execute(viewer_stmt)).one()

    unique_free = (viewer_row.free_users or 0)
    unique_vip = (viewer_row.vip_users or 0)
    unique_guests = (viewer_row.unique_guests or 0)
    unique_total = (viewer_row.unique_users or 0) + unique_guests

    # 3. Calculate Bonus Messages Granted
    # Sum bonus_amount from REWARD_CLAIMED events
    bonus_stmt = select(AdTelemetryEvent.metadata_json).where(
        AdTelemetryEvent.event_type == "REWARD_CLAIMED"
    )
    if base_filter:
        bonus_stmt = bonus_stmt.where(*base_filter)
    bonus_rows = (await db.execute(bonus_stmt)).scalars().all()

    total_bonus_messages = 0
    for meta in bonus_rows:
        if meta:
            try:
                parsed = json.loads(meta)
                total_bonus_messages += parsed.get("bonus_amount", 5)
            except Exception:
                total_bonus_messages += 5
        else:
            total_bonus_messages += 5

    # Funnel Rates
    completion_rate = (rewarded_comp / rewarded_imp * 100.0) if rewarded_imp > 0 else 0.0
    claim_rate = (rewards_claimed / rewarded_comp * 100.0) if rewarded_comp > 0 else 0.0

    return AdminAdSummaryResponse(
        total_impressions=total_imp,
        interstitial_impressions=interstitial_imp,
        rewarded_impressions=rewarded_imp,
        banner_impressions=banner_imp,
        rewarded_completed_count=rewarded_comp,
        rewards_claimed_count=rewards_claimed,
        reward_completion_rate_pct=round(completion_rate, 2),
        reward_claim_rate_pct=round(claim_rate, 2),
        total_bonus_messages_granted=total_bonus_messages,
        unique_viewers_total=unique_total,
        unique_viewers_free=unique_free,
        unique_viewers_guest=unique_guests,
        unique_viewers_vip=unique_vip,
        load_failure_count=load_failures,
        show_failure_count=show_failures,
    )


@router.get("/trends", response_model=AdminAdTrendsResponse)
async def get_ad_trends(
    time_range: str = Query("1w", alias="range", description="Time range: 7d/1w, 30d/1m, 12m/1y, 5y"),
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Historical AdMob performance trends bucketed by time interval (7d, 30d, 12m, 5y)."""
    now = datetime.now(timezone.utc)
    norm_range = time_range.lower().strip()

    if norm_range in ("7d", "1w"):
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

    # Fetch narrow columns for the entire window in a single query
    stmt = select(
        AdTelemetryEvent.created_at,
        AdTelemetryEvent.ad_type,
        AdTelemetryEvent.event_type,
        AdTelemetryEvent.user_id,
        AdTelemetryEvent.guest_session_id,
        AdTelemetryEvent.metadata_json,
    ).where(
        AdTelemetryEvent.created_at >= start_window,
        AdTelemetryEvent.created_at < end_window,
    )
    rows = (await db.execute(stmt)).all()

    points = []
    for b_start, b_end, label in buckets:
        total_imp = 0
        interstitial_imp = 0
        rewarded_imp = 0
        rewarded_comp = 0
        rewards_claimed = 0
        bonus_messages = 0
        viewers = set()

        for r in rows:
            r_created = r.created_at
            if r_created.tzinfo is None:
                r_created = r_created.replace(tzinfo=timezone.utc)
            if not (b_start <= r_created < b_end):
                continue

            if r.event_type == "IMPRESSION":
                total_imp += 1
                if r.ad_type == "INTERSTITIAL":
                    interstitial_imp += 1
                elif r.ad_type == "REWARDED":
                    rewarded_imp += 1
                if r.user_id:
                    viewers.add(f"u_{r.user_id}")
                elif r.guest_session_id:
                    viewers.add(f"g_{r.guest_session_id}")

            elif r.event_type == "COMPLETED":
                rewarded_comp += 1

            elif r.event_type == "REWARD_CLAIMED":
                rewards_claimed += 1
                if r.metadata_json:
                    try:
                        parsed = json.loads(r.metadata_json)
                        bonus_messages += parsed.get("bonus_amount", 5)
                    except Exception:
                        bonus_messages += 5
                else:
                    bonus_messages += 5

        points.append(
            AdminAdTrendPoint(
                date_label=label,
                timestamp=b_start,
                total_impressions=total_imp,
                interstitial_impressions=interstitial_imp,
                rewarded_impressions=rewarded_imp,
                rewarded_completed=rewarded_comp,
                rewards_claimed=rewards_claimed,
                bonus_messages=bonus_messages,
                unique_viewers=len(viewers),
            )
        )

    return AdminAdTrendsResponse(range=time_range, points=points)


@router.get("/countries", response_model=AdminAdCountryResponse)
async def get_ad_country_breakdown(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Aggregate ad impressions and engagement by geographic country."""
    base_filter = [AdTelemetryEvent.event_type == "IMPRESSION"]
    if start_date:
        base_filter.append(AdTelemetryEvent.created_at >= start_date)
    if end_date:
        base_filter.append(AdTelemetryEvent.created_at <= end_date)

    # 1. Total impressions in scope for percentage calculations
    total_stmt = select(func.count(AdTelemetryEvent.id)).where(*base_filter)
    total_impressions = (await db.execute(total_stmt)).scalar() or 0

    if total_impressions == 0:
        return AdminAdCountryResponse(total_impressions=0, countries=[])

    # 2. Aggregation per country
    agg_stmt = (
        select(
            AdTelemetryEvent.country_code,
            func.count(AdTelemetryEvent.id).label("impressions"),
            func.count(case((AdTelemetryEvent.ad_type == "REWARDED", 1))).label("rewarded"),
            func.count(case((AdTelemetryEvent.ad_type == "INTERSTITIAL", 1))).label("interstitial"),
            func.count(distinct(AdTelemetryEvent.user_id)).label("unique_users"),
        )
        .where(*base_filter)
        .group_by(AdTelemetryEvent.country_code)
        .order_by(func.count(AdTelemetryEvent.id).desc())
        .limit(50)
    )
    rows = (await db.execute(agg_stmt)).all()

    countries = []
    for r in rows:
        c_code = (r.country_code or "UNKNOWN").upper().strip()
        c_name = COUNTRY_NAMES.get(c_code, c_code)
        pct = (r.impressions / total_impressions * 100.0) if total_impressions > 0 else 0.0

        countries.append(
            AdminAdCountryBreakdown(
                country_code=c_code,
                country_name=c_name,
                impressions=r.impressions or 0,
                rewarded=r.rewarded or 0,
                interstitial=r.interstitial or 0,
                unique_users=r.unique_users or 0,
                percentage=round(pct, 2),
            )
        )

    return AdminAdCountryResponse(
        total_impressions=total_impressions,
        countries=countries,
    )


@router.get("/breakdown", response_model=AdminAdBreakdownResponse)
async def get_ad_breakdown(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Breakdown ad impressions across User Tiers (VIP, Free, Guest) and UI Placement points."""
    base_filter = [AdTelemetryEvent.event_type == "IMPRESSION"]
    if start_date:
        base_filter.append(AdTelemetryEvent.created_at >= start_date)
    if end_date:
        base_filter.append(AdTelemetryEvent.created_at <= end_date)

    total_stmt = select(func.count(AdTelemetryEvent.id)).where(*base_filter)
    total_impressions = (await db.execute(total_stmt)).scalar() or 0

    # 1. Tier Breakdown
    tier_stmt = (
        select(
            AdTelemetryEvent.user_tier,
            func.count(AdTelemetryEvent.id).label("impressions"),
            func.count(distinct(AdTelemetryEvent.user_id)).label("unique_users"),
        )
        .where(*base_filter)
        .group_by(AdTelemetryEvent.user_tier)
    )
    tier_rows = (await db.execute(tier_stmt)).all()

    by_tier = []
    for r in tier_rows:
        tier_name = r.user_tier or "FREE"
        pct = (r.impressions / total_impressions * 100.0) if total_impressions > 0 else 0.0
        by_tier.append(
            AdminAdTierMetric(
                tier=tier_name,
                impressions=r.impressions or 0,
                unique_users=r.unique_users or 0,
                percentage=round(pct, 2),
            )
        )

    # 2. Placement Breakdown
    placement_stmt = (
        select(
            AdTelemetryEvent.placement,
            func.count(AdTelemetryEvent.id).label("impressions"),
            func.count(distinct(AdTelemetryEvent.user_id)).label("unique_users"),
        )
        .where(*base_filter)
        .group_by(AdTelemetryEvent.placement)
        .order_by(func.count(AdTelemetryEvent.id).desc())
    )
    placement_rows = (await db.execute(placement_stmt)).all()

    by_placement = []
    for r in placement_rows:
        place_name = r.placement or "default"
        pct = (r.impressions / total_impressions * 100.0) if total_impressions > 0 else 0.0
        by_placement.append(
            AdminAdPlacementMetric(
                placement=place_name,
                impressions=r.impressions or 0,
                unique_users=r.unique_users or 0,
                percentage=round(pct, 2),
            )
        )

    return AdminAdBreakdownResponse(
        by_tier=by_tier,
        by_placement=by_placement,
    )

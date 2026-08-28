"""AdMob Analytics & Telemetry API Test Suite.

Verifies:
1. Telemetry ingestion (single, batch, guest, user, country headers, user tiers).
2. Reward claim synchronization with AdTelemetryEvent.
3. Admin AdMob Summary API (impressions, completions, claims, conversion rates, bonus messages).
4. Admin AdMob Trends API (7d, 30d, 12m, 5y time-series aggregation).
5. Admin AdMob Country Distribution API (impressions by country, unique users, percentages).
6. Admin AdMob Tier & Placement Breakdown API.
7. Security & Admin Authorization.
"""
from datetime import datetime, timedelta, timezone
import json
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import status

from app.core.security import create_access_token, create_guest_access_token
from app.models.ad_telemetry import AdTelemetryEvent
from app.models.guest import GuestSession
from app.models.user import User


@pytest.fixture
async def admin_auth_ad(db_session: AsyncSession):
    admin = User(
        email="admin_ad_tester@example.com",
        hashed_password="hashed_admin_pwd",
        is_active=True,
        is_superuser=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)
    token = create_access_token(str(admin.id))
    return admin, {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def free_user_auth_ad(db_session: AsyncSession):
    user = User(
        email="free_ad_tester@example.com",
        hashed_password="hashed_user_pwd",
        is_active=True,
        is_premium=False,
        is_superuser=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    token = create_access_token(str(user.id))
    return user, {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def vip_user_auth_ad(db_session: AsyncSession):
    user = User(
        email="vip_ad_tester@example.com",
        hashed_password="hashed_vip_pwd",
        is_active=True,
        is_premium=True,
        is_superuser=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    token = create_access_token(str(user.id))
    return user, {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def guest_auth_ad(db_session: AsyncSession):
    guest = GuestSession(
        guest_token_hash="hash_ad_test_guest",
        ai_replies_used=0,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    db_session.add(guest)
    await db_session.commit()
    await db_session.refresh(guest)
    token = create_guest_access_token(guest_id=guest.id, guest_token="raw_guest_token")
    return guest, {"Authorization": f"Bearer {token}"}


# ==============================================================================
# 1. TELEMETRY INGESTION & COUNTRY RESOLUTION
# ==============================================================================

@pytest.mark.asyncio
async def test_post_ad_telemetry_single_with_cf_country(
    client: AsyncClient, db_session: AsyncSession, free_user_auth_ad
):
    """Single telemetry event with Cloudflare country header."""
    user, headers = free_user_auth_ad
    headers["CF-IPCountry"] = "BD"

    payload = {
        "ad_type": "INTERSTITIAL",
        "event_type": "IMPRESSION",
        "placement": "chat_open",
        "ad_unit_id": "ca-app-pub-test/123",
    }
    res = await client.post("/api/v1/ads/telemetry", headers=headers, json=payload)
    assert res.status_code == status.HTTP_201_CREATED
    data = res.json()
    assert data["status"] == "recorded"
    assert data["count"] == 1

    # Verify in DB
    event_stmt = select(AdTelemetryEvent).where(AdTelemetryEvent.user_id == user.id)
    event = (await db_session.execute(event_stmt)).scalar_one_or_none()
    assert event is not None
    assert event.ad_type == "INTERSTITIAL"
    assert event.event_type == "IMPRESSION"
    assert event.country_code == "BD"
    assert event.user_tier == "FREE"
    assert event.placement == "chat_open"


@pytest.mark.asyncio
async def test_post_ad_telemetry_batch_with_guest_and_fallback_country(
    client: AsyncClient, db_session: AsyncSession, guest_auth_ad
):
    """Batch telemetry event reporting from a guest user with client payload country code."""
    guest, headers = guest_auth_ad

    payload = {
        "events": [
            {
                "ad_type": "REWARDED",
                "event_type": "IMPRESSION",
                "placement": "manual_reward",
                "country_code": "IN",
            },
            {
                "ad_type": "REWARDED",
                "event_type": "COMPLETED",
                "placement": "manual_reward",
                "country_code": "IN",
            },
            {
                "ad_type": "INTERSTITIAL",
                "event_type": "FAILED_TO_LOAD",
                "placement": "transition",
                "error_code": "3",
                "error_message": "No fill",
                "country_code": "IN",
            },
        ]
    }
    res = await client.post("/api/v1/ads/telemetry", headers=headers, json=payload)
    assert res.status_code == status.HTTP_201_CREATED
    assert res.json()["count"] == 3

    # Check DB
    events = (await db_session.execute(
        select(AdTelemetryEvent).where(AdTelemetryEvent.guest_session_id == guest.id)
    )).scalars().all()
    assert len(events) == 3
    for ev in events:
        assert ev.user_tier == "GUEST"
        assert ev.country_code == "IN"


@pytest.mark.asyncio
async def test_post_ad_telemetry_vip_tier_detection(
    client: AsyncClient, db_session: AsyncSession, vip_user_auth_ad
):
    """VIP user reporting telemetry is tagged as VIP user tier."""
    vip_user, headers = vip_user_auth_ad
    headers["X-Country-Code"] = "US"

    payload = {
        "ad_type": "BANNER",
        "event_type": "IMPRESSION",
        "placement": "banner_main",
    }
    res = await client.post("/api/v1/ads/telemetry", headers=headers, json=payload)
    assert res.status_code == status.HTTP_201_CREATED

    event = (await db_session.execute(
        select(AdTelemetryEvent).where(AdTelemetryEvent.user_id == vip_user.id)
    )).scalar_one()
    assert event.user_tier == "VIP"
    assert event.country_code == "US"


# ==============================================================================
# 2. REWARD CLAIM TELEMETRY INTEGRATION
# ==============================================================================

@pytest.mark.asyncio
async def test_claim_reward_records_ad_telemetry(
    client: AsyncClient, db_session: AsyncSession, free_user_auth_ad
):
    """Claiming a rewarded ad automatically writes an AdTelemetryEvent with REWARD_CLAIMED."""
    user, headers = free_user_auth_ad
    headers["CF-IPCountry"] = "GB"

    payload = {
        "external_reward_id": "reward_claim_telemetry_test_1",
        "ad_unit_id": "ca-app-pub-test/reward",
    }
    res = await client.post("/api/v1/ads/claim-reward", headers=headers, json=payload)
    assert res.status_code == status.HTTP_200_OK

    # Verify telemetry event was recorded
    ev = (await db_session.execute(
        select(AdTelemetryEvent).where(
            AdTelemetryEvent.user_id == user.id,
            AdTelemetryEvent.event_type == "REWARD_CLAIMED",
        )
    )).scalar_one_or_none()

    assert ev is not None
    assert ev.ad_type == "REWARDED"
    assert ev.country_code == "GB"
    assert ev.placement == "manual_reward"
    assert "bonus_amount" in ev.metadata_json


# ==============================================================================
# 3. ADMIN SUMMARY & FUNNEL API
# ==============================================================================

@pytest.mark.asyncio
async def test_admin_ads_summary_funnel_and_errors(
    client: AsyncClient, db_session: AsyncSession, admin_auth_ad
):
    """Admin summary returns accurate funnel metrics, failure counts, and viewer counts."""
    _, admin_headers = admin_auth_ad
    now = datetime.now(timezone.utc)

    # Populate sample telemetry events
    # 10 Rewarded impressions, 8 completed, 6 claimed
    events = []
    for _ in range(10):
        events.append(AdTelemetryEvent(
            ad_type="REWARDED", event_type="IMPRESSION", user_tier="FREE", country_code="BD", created_at=now
        ))
    for _ in range(8):
        events.append(AdTelemetryEvent(
            ad_type="REWARDED", event_type="COMPLETED", user_tier="FREE", country_code="BD", created_at=now
        ))
    for _ in range(6):
        events.append(AdTelemetryEvent(
            ad_type="REWARDED", event_type="REWARD_CLAIMED", user_tier="FREE", country_code="BD",
            metadata_json=json.dumps({"bonus_amount": 5}), created_at=now
        ))
    # 5 Interstitials
    for _ in range(5):
        events.append(AdTelemetryEvent(
            ad_type="INTERSTITIAL", event_type="IMPRESSION", user_tier="FREE", country_code="IN", created_at=now
        ))
    # 2 Failures
    events.append(AdTelemetryEvent(ad_type="REWARDED", event_type="FAILED_TO_LOAD", user_tier="FREE", created_at=now))
    events.append(AdTelemetryEvent(ad_type="INTERSTITIAL", event_type="FAILED_TO_SHOW", user_tier="FREE", created_at=now))

    db_session.add_all(events)
    await db_session.commit()

    res = await client.get("/api/v1/admin/ads/summary", headers=admin_headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()

    assert data["total_impressions"] >= 15
    assert data["rewarded_impressions"] >= 10
    assert data["interstitial_impressions"] >= 5
    assert data["rewarded_completed_count"] >= 8
    assert data["rewards_claimed_count"] >= 6
    assert data["load_failure_count"] >= 1
    assert data["show_failure_count"] >= 1
    assert data["total_bonus_messages_granted"] >= 30  # 6 * 5 = 30
    assert data["reward_completion_rate_pct"] > 0.0


# ==============================================================================
# 4. ADMIN TRENDS API (ALL RANGES)
# ==============================================================================

@pytest.mark.asyncio
async def test_admin_ads_trends_all_ranges(
    client: AsyncClient, db_session: AsyncSession, admin_auth_ad
):
    """Admin trends returns correct bucket counts across 7d, 30d, 12m, 5y."""
    _, admin_headers = admin_auth_ad
    now = datetime.now(timezone.utc)

    # Add an impression today
    db_session.add(AdTelemetryEvent(
        ad_type="REWARDED", event_type="IMPRESSION", user_tier="FREE", created_at=now
    ))
    await db_session.commit()

    for r_val, exp_len in [("7d", 7), ("30d", 30), ("12m", 12), ("5y", 5)]:
        res = await client.get(f"/api/v1/admin/ads/trends?range={r_val}", headers=admin_headers)
        assert res.status_code == status.HTTP_200_OK
        data = res.json()
        assert len(data["points"]) == exp_len
        assert data["points"][-1]["total_impressions"] >= 1


# ==============================================================================
# 5. ADMIN COUNTRY DISTRIBUTION
# ==============================================================================

@pytest.mark.asyncio
async def test_admin_ads_country_breakdown(
    client: AsyncClient, db_session: AsyncSession, admin_auth_ad
):
    """Admin country breakdown aggregates impressions by country and computes percentages."""
    _, admin_headers = admin_auth_ad
    now = datetime.now(timezone.utc)

    # Add country events: 3 BD, 2 IN, 1 US
    events = [
        AdTelemetryEvent(ad_type="REWARDED", event_type="IMPRESSION", country_code="BD", created_at=now),
        AdTelemetryEvent(ad_type="REWARDED", event_type="IMPRESSION", country_code="BD", created_at=now),
        AdTelemetryEvent(ad_type="INTERSTITIAL", event_type="IMPRESSION", country_code="BD", created_at=now),
        AdTelemetryEvent(ad_type="INTERSTITIAL", event_type="IMPRESSION", country_code="IN", created_at=now),
        AdTelemetryEvent(ad_type="REWARDED", event_type="IMPRESSION", country_code="IN", created_at=now),
        AdTelemetryEvent(ad_type="BANNER", event_type="IMPRESSION", country_code="US", created_at=now),
    ]
    db_session.add_all(events)
    await db_session.commit()

    res = await client.get("/api/v1/admin/ads/countries", headers=admin_headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()

    assert data["total_impressions"] >= 6
    countries = data["countries"]
    assert len(countries) >= 3

    # Check top country is BD
    bd = next((c for c in countries if c["country_code"] == "BD"), None)
    assert bd is not None
    assert bd["country_name"] == "Bangladesh"
    assert bd["impressions"] >= 3
    assert bd["rewarded"] >= 2
    assert bd["interstitial"] >= 1
    assert bd["percentage"] > 0.0


# ==============================================================================
# 6. ADMIN BREAKDOWN (TIER & PLACEMENT)
# ==============================================================================

@pytest.mark.asyncio
async def test_admin_ads_tier_and_placement_breakdown(
    client: AsyncClient, db_session: AsyncSession, admin_auth_ad
):
    """Admin breakdown separates activity by user segment and UI placement."""
    _, admin_headers = admin_auth_ad
    now = datetime.now(timezone.utc)

    events = [
        AdTelemetryEvent(ad_type="INTERSTITIAL", event_type="IMPRESSION", user_tier="FREE", placement="chat_open", created_at=now),
        AdTelemetryEvent(ad_type="INTERSTITIAL", event_type="IMPRESSION", user_tier="FREE", placement="after_creation", created_at=now),
        AdTelemetryEvent(ad_type="REWARDED", event_type="IMPRESSION", user_tier="GUEST", placement="manual_reward", created_at=now),
    ]
    db_session.add_all(events)
    await db_session.commit()

    res = await client.get("/api/v1/admin/ads/breakdown", headers=admin_headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()

    assert "by_tier" in data
    assert "by_placement" in data
    assert len(data["by_tier"]) >= 2
    assert len(data["by_placement"]) >= 2


# ==============================================================================
# 7. SECURITY & AUTHORIZATION
# ==============================================================================

@pytest.mark.asyncio
async def test_admin_ads_endpoints_reject_non_admin(
    client: AsyncClient, free_user_auth_ad
):
    """Non-admin users cannot access admin ad analytics endpoints."""
    _, free_headers = free_user_auth_ad

    endpoints = [
        "/api/v1/admin/ads/summary",
        "/api/v1/admin/ads/trends",
        "/api/v1/admin/ads/countries",
        "/api/v1/admin/ads/breakdown",
    ]
    for ep in endpoints:
        res = await client.get(ep, headers=free_headers)
        assert res.status_code == status.HTTP_403_FORBIDDEN, f"{ep} did not reject non-admin"

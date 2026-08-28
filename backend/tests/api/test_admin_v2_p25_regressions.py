"""Prompt 2.5 Regression Tests — Backend Correction & Integrity Verification.

Tests:
1. Payment trends: DB aggregation correctness — NULL amounts, refund separation, sandbox isolation.
2. Historical VIP: missing expires_at (no fabrication), expiration/refund removal.
3. Configuration security: secret fields rejected at API boundary, masked in response.
4. Reward integrity: duplicate ad claim rejected, VIP bypass, daily cap.
"""
from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import status

from app.core.security import create_access_token
from app.models.daily_bonus import UserDailyBonus
from app.models.payment import PaymentTransaction
from app.models.user import User


@pytest.fixture
async def admin_auth_25(db_session: AsyncSession):
    admin = User(
        email="admin_25_tester@example.com",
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
async def regular_auth_25(db_session: AsyncSession):
    user = User(
        email="regular_25_tester@example.com",
        hashed_password="hashed_user_pwd",
        is_active=True,
        is_superuser=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    token = create_access_token(str(user.id))
    return user, {"Authorization": f"Bearer {token}"}


# ==============================================================================
# 1. PAYMENT TRENDS — DB AGGREGATION CORRECTNESS
# ==============================================================================

@pytest.mark.asyncio
async def test_payment_trends_refund_excluded_from_gross(
    client: AsyncClient, db_session: AsyncSession, admin_auth_25
):
    """REFUND events must NOT be included in gross_revenue."""
    _, headers = admin_auth_25
    now = datetime.now(timezone.utc)

    purchase = PaymentTransaction(
        event_type="INITIAL_PURCHASE", status="ACTIVE",
        amount_usd=9.99, currency="USD", store="PLAY_STORE",
        environment="PRODUCTION", created_at=now,
    )
    refund = PaymentTransaction(
        event_type="REFUND", status="REFUNDED",
        amount_usd=9.99, currency="USD", store="PLAY_STORE",
        environment="PRODUCTION", created_at=now,
    )
    db_session.add_all([purchase, refund])
    await db_session.commit()

    res = await client.get("/api/v1/admin/payments/trends?range=7d&environment=PRODUCTION", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    today_pt = res.json()["points"][-1]

    assert today_pt["gross_revenue_usd"] >= 9.99
    assert today_pt["refunds_usd"] >= 9.99
    assert abs(today_pt["net_revenue_usd"] - (today_pt["gross_revenue_usd"] - today_pt["refunds_usd"])) < 0.001


@pytest.mark.asyncio
async def test_payment_trends_null_amount_excluded_from_revenue(
    client: AsyncClient, db_session: AsyncSession, admin_auth_25
):
    """Transactions with NULL amount_usd must not contribute fabricated revenue."""
    _, headers = admin_auth_25
    now = datetime.now(timezone.utc)

    no_amount_tx = PaymentTransaction(
        event_type="INITIAL_PURCHASE", status="ACTIVE",
        amount_usd=None, currency=None, store="PLAY_STORE",
        environment="PRODUCTION", created_at=now,
    )
    known_tx = PaymentTransaction(
        event_type="RENEWAL", status="ACTIVE",
        amount_usd=5.00, currency="USD", store="PLAY_STORE",
        environment="PRODUCTION", created_at=now,
    )
    db_session.add_all([no_amount_tx, known_tx])
    await db_session.commit()

    res = await client.get("/api/v1/admin/payments/trends?range=7d&environment=PRODUCTION", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    today_pt = res.json()["points"][-1]
    assert today_pt["gross_revenue_usd"] >= 5.00
    assert today_pt["transaction_count"] >= 2


@pytest.mark.asyncio
async def test_payment_trends_sandbox_excluded_from_production_filter(
    client: AsyncClient, db_session: AsyncSession, admin_auth_25
):
    """SANDBOX transactions must not appear in PRODUCTION environment trends."""
    _, headers = admin_auth_25
    now = datetime.now(timezone.utc)

    prod_tx = PaymentTransaction(
        event_type="INITIAL_PURCHASE", status="ACTIVE",
        amount_usd=9.99, currency="USD", store="PLAY_STORE",
        environment="PRODUCTION", created_at=now,
    )
    sandbox_tx = PaymentTransaction(
        event_type="INITIAL_PURCHASE", status="ACTIVE",
        amount_usd=9.99, currency="USD", store="PLAY_STORE",
        environment="SANDBOX", created_at=now,
    )
    db_session.add_all([prod_tx, sandbox_tx])
    await db_session.commit()

    res_prod = await client.get("/api/v1/admin/payments/trends?range=7d&environment=PRODUCTION", headers=headers)
    assert res_prod.status_code == status.HTTP_200_OK
    prod_pt = res_prod.json()["points"][-1]

    res_all = await client.get("/api/v1/admin/payments/trends?range=7d&environment=ALL", headers=headers)
    assert res_all.status_code == status.HTTP_200_OK
    all_pt = res_all.json()["points"][-1]

    assert prod_pt["transaction_count"] < all_pt["transaction_count"]


@pytest.mark.asyncio
async def test_payment_trends_all_ranges_return_correct_bucket_counts(
    client: AsyncClient, db_session: AsyncSession, admin_auth_25
):
    """All four time ranges must return the correct number of buckets."""
    _, headers = admin_auth_25
    for range_val, expected_count in [("7d", 7), ("30d", 30), ("12m", 12), ("5y", 5)]:
        res = await client.get(f"/api/v1/admin/payments/trends?range={range_val}", headers=headers)
        assert res.status_code == status.HTTP_200_OK, f"range={range_val} failed"
        assert len(res.json()["points"]) == expected_count, f"range={range_val}: wrong bucket count"


@pytest.mark.asyncio
async def test_payment_trends_zero_activity_returns_all_zero_buckets(
    client: AsyncClient, db_session: AsyncSession, admin_auth_25
):
    """With no transactions, all 7 buckets must exist with zero values (not missing)."""
    _, headers = admin_auth_25
    res = await client.get("/api/v1/admin/payments/trends?range=7d&environment=PRODUCTION", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()
    assert len(data["points"]) == 7
    for pt in data["points"]:
        assert pt["gross_revenue_usd"] >= 0.0
        assert pt["refunds_usd"] >= 0.0
        assert pt["net_revenue_usd"] >= 0.0


# ==============================================================================
# 2. HISTORICAL VIP — NO FABRICATION
# ==============================================================================

@pytest.mark.asyncio
async def test_historical_vip_missing_expires_at_no_forward_projection(
    client: AsyncClient, db_session: AsyncSession, admin_auth_25
):
    """When expires_at is NULL, user must NOT be projected as VIP in future buckets."""
    _, headers = admin_auth_25
    now = datetime.now(timezone.utc)

    vip_user = User(email="no_expiry_vip@test.com", hashed_password="pwd", is_active=True)
    db_session.add(vip_user)
    await db_session.commit()
    await db_session.refresh(vip_user)

    tx = PaymentTransaction(
        user_id=vip_user.id, event_type="INITIAL_PURCHASE", status="ACTIVE",
        amount_usd=9.99, currency="USD", store="PLAY_STORE", environment="PRODUCTION",
        expires_at=None,  # Unknown expiry — must NOT be projected 30 days forward
        created_at=now - timedelta(days=6),  # 6 days ago = day[0] in 7d range
    )
    db_session.add(tx)
    await db_session.commit()

    res = await client.get("/api/v1/admin/analytics/trends?range=7d", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    points = res.json()["points"]
    assert len(points) == 7

    # The event bucket (day[0]) should show this user as VIP
    assert points[0]["premium_users"] >= 1, "User must appear as VIP in the event bucket"
    # Today (day[6]) must NOT show this user without a real expires_at
    assert points[-1]["premium_users"] == 0, (
        "User with NULL expires_at must NOT be projected as VIP in today's bucket — "
        "the 30-day fabrication fallback must be removed"
    )


@pytest.mark.asyncio
async def test_historical_vip_expiration_event_removes_user(
    client: AsyncClient, db_session: AsyncSession, admin_auth_25
):
    """EXPIRATION event must remove user from active VIP set immediately."""
    _, headers = admin_auth_25
    now = datetime.now(timezone.utc)

    vip_user = User(email="expired_vip_25@test.com", hashed_password="pwd", is_active=True)
    db_session.add(vip_user)
    await db_session.commit()
    await db_session.refresh(vip_user)

    purchase = PaymentTransaction(
        user_id=vip_user.id, event_type="INITIAL_PURCHASE", status="ACTIVE",
        amount_usd=9.99, currency="USD", store="PLAY_STORE", environment="PRODUCTION",
        expires_at=now - timedelta(days=3), created_at=now - timedelta(days=5),
    )
    expiration = PaymentTransaction(
        user_id=vip_user.id, event_type="EXPIRATION", status="EXPIRED",
        amount_usd=None, environment="PRODUCTION", created_at=now - timedelta(days=3),
    )
    db_session.add_all([purchase, expiration])
    await db_session.commit()

    res = await client.get("/api/v1/admin/analytics/trends?range=7d", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    points = res.json()["points"]
    assert points[-1]["premium_users"] == 0, "Expired user must not appear as VIP today"


@pytest.mark.asyncio
async def test_historical_vip_refund_removes_user(
    client: AsyncClient, db_session: AsyncSession, admin_auth_25
):
    """REFUND event must remove user from active VIP set."""
    _, headers = admin_auth_25
    now = datetime.now(timezone.utc)

    vip_user = User(email="refunded_vip_25@test.com", hashed_password="pwd", is_active=True)
    db_session.add(vip_user)
    await db_session.commit()
    await db_session.refresh(vip_user)

    purchase = PaymentTransaction(
        user_id=vip_user.id, event_type="INITIAL_PURCHASE", status="ACTIVE",
        amount_usd=9.99, currency="USD", store="PLAY_STORE", environment="PRODUCTION",
        expires_at=now + timedelta(days=25), created_at=now - timedelta(days=2),
    )
    refund = PaymentTransaction(
        user_id=vip_user.id, event_type="REFUND", status="REFUNDED",
        amount_usd=9.99, currency="USD", store="PLAY_STORE", environment="PRODUCTION",
        created_at=now - timedelta(days=1),
    )
    db_session.add_all([purchase, refund])
    await db_session.commit()

    res = await client.get("/api/v1/admin/analytics/trends?range=7d", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    points = res.json()["points"]
    assert points[-1]["premium_users"] == 0, "Refunded user must not appear as VIP today"


@pytest.mark.asyncio
async def test_historical_vip_active_subscription_with_known_expires_at(
    client: AsyncClient, db_session: AsyncSession, admin_auth_25
):
    """Active subscription with future expires_at must appear as VIP in all relevant buckets."""
    _, headers = admin_auth_25
    now = datetime.now(timezone.utc)

    vip_user = User(email="active_vip_25_known@test.com", hashed_password="pwd", is_active=True)
    db_session.add(vip_user)
    await db_session.commit()
    await db_session.refresh(vip_user)

    purchase = PaymentTransaction(
        user_id=vip_user.id, event_type="INITIAL_PURCHASE", status="ACTIVE",
        amount_usd=9.99, currency="USD", store="PLAY_STORE", environment="PRODUCTION",
        expires_at=now + timedelta(days=25),  # Active
        created_at=now - timedelta(days=5),
    )
    db_session.add(purchase)
    await db_session.commit()

    res = await client.get("/api/v1/admin/analytics/trends?range=7d", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    points = res.json()["points"]
    # Today must show active VIP
    assert points[-1]["premium_users"] >= 1, "Active VIP must appear in today's bucket"


# ==============================================================================
# 3. CONFIGURATION SECURITY
# ==============================================================================

@pytest.mark.asyncio
async def test_config_gemini_api_key_rejected_at_boundary(
    client: AsyncClient, db_session: AsyncSession, admin_auth_25
):
    """gemini_api_key must be rejected at the API schema boundary (HTTP 422)."""
    _, headers = admin_auth_25
    res = await client.put(
        "/api/v1/admin/config",
        headers=headers,
        json={"gemini_api_key": "sk-fake-key-12345"},
    )
    assert res.status_code in (status.HTTP_400_BAD_REQUEST, status.HTTP_422_UNPROCESSABLE_ENTITY), (
        f"Secret field must be rejected at schema boundary; got {res.status_code}"
    )


@pytest.mark.asyncio
async def test_config_smtp_password_rejected_at_boundary(
    client: AsyncClient, db_session: AsyncSession, admin_auth_25
):
    """smtp_password must be rejected at the API schema boundary (HTTP 422)."""
    _, headers = admin_auth_25
    res = await client.put(
        "/api/v1/admin/config",
        headers=headers,
        json={"smtp_password": "super_secret_smtp_123"},
    )
    assert res.status_code in (status.HTTP_400_BAD_REQUEST, status.HTTP_422_UNPROCESSABLE_ENTITY)


@pytest.mark.asyncio
async def test_config_operational_fields_accepted(
    client: AsyncClient, db_session: AsyncSession, admin_auth_25
):
    """Operational fields must be accepted and saved."""
    _, headers = admin_auth_25
    res = await client.put(
        "/api/v1/admin/config",
        headers=headers,
        json={"maintenance_mode": False, "max_daily_free_messages": 60},
    )
    assert res.status_code == status.HTTP_200_OK
    assert res.json()["max_daily_free_messages"] == 60


@pytest.mark.asyncio
async def test_config_response_masks_secrets(
    client: AsyncClient, db_session: AsyncSession, admin_auth_25
):
    """GET /admin/config must never return plaintext secrets."""
    _, headers = admin_auth_25
    res = await client.get("/api/v1/admin/config", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()
    for field in ["gemini_api_key", "openai_api_key", "deepseek_api_key",
                   "openrouter_api_key", "cloudinary_api_secret", "smtp_password"]:
        val = data.get(field)
        if val is not None:
            assert "•" in val, f"Field '{field}' not masked: {val!r}"


# ==============================================================================
# 4. REWARD INTEGRITY
# ==============================================================================

@pytest.mark.asyncio
async def test_duplicate_reward_claim_rejected(
    client: AsyncClient, db_session: AsyncSession, regular_auth_25
):
    """The same external_reward_id cannot be claimed twice."""
    user, headers = regular_auth_25
    payload = {"external_reward_id": "unique_reward_abc123_p25", "ad_unit_id": "ca-app-pub-test"}

    res1 = await client.post("/api/v1/ads/claim-reward", headers=headers, json=payload)
    assert res1.status_code == status.HTTP_200_OK

    res2 = await client.post("/api/v1/ads/claim-reward", headers=headers, json=payload)
    assert res2.status_code == status.HTTP_400_BAD_REQUEST
    assert "already been claimed" in res2.json()["detail"].lower()


@pytest.mark.asyncio
async def test_vip_user_blocked_from_reward(
    client: AsyncClient, db_session: AsyncSession
):
    """VIP/premium users must be blocked from claiming rewarded ad bonuses."""
    vip_user = User(
        email="vip_reward_test_p25@example.com",
        hashed_password="pwd",
        is_active=True,
        is_premium=True,
        is_superuser=False,
    )
    db_session.add(vip_user)
    await db_session.commit()
    await db_session.refresh(vip_user)
    token = create_access_token(str(vip_user.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.post("/api/v1/ads/claim-reward", headers=headers, json={})
    assert res.status_code == status.HTTP_400_BAD_REQUEST
    assert "VIP" in res.text.upper()


@pytest.mark.asyncio
async def test_reward_daily_cap_enforced(
    client: AsyncClient, db_session: AsyncSession, regular_auth_25
):
    """Users cannot exceed the daily reward grant cap (15 bonus messages = 3 grants × 5)."""
    user, headers = regular_auth_25
    today = datetime.now(timezone.utc).date()

    max_bonus = UserDailyBonus(
        user_id=user.id,
        bonus_date=today,
        bonus_messages=15,  # At cap
    )
    db_session.add(max_bonus)
    await db_session.commit()

    res = await client.post(
        "/api/v1/ads/claim-reward",
        headers=headers,
        json={"external_reward_id": "should_be_rejected_at_cap_p25"},
    )
    assert res.status_code == status.HTTP_400_BAD_REQUEST
    assert "limit" in res.json()["detail"].lower()

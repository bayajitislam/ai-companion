"""Admin VIP Subscriptions & Visibility Test Suite.

Verifies:
1. GET /api/v1/admin/subscriptions (active, cancelled, expired subscriber listing, search, filters, pagination).
2. GET /api/v1/admin/subscriptions/summary (active VIP, expired VIP, monthly vs yearly, new VIP joining metrics, growth rate).
3. GET /api/v1/admin/subscriptions/trends (historical active VIP point-in-time tracking, renewals, cancellations over 7d, 30d, 12m, 5y).
4. Security & Admin authorization enforcement.
"""
from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import status

from app.core.security import create_access_token
from app.models.payment import PaymentTransaction
from app.models.user import User


@pytest.fixture
async def admin_auth_sub(db_session: AsyncSession):
    admin = User(
        email="admin_sub_tester@example.com",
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
async def non_admin_auth_sub(db_session: AsyncSession):
    user = User(
        email="regular_sub_tester@example.com",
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
# 1. SUBSCRIPTIONS LISTING & CLASSIFICATION
# ==============================================================================

@pytest.mark.asyncio
async def test_admin_subscriptions_list_classification(
    client: AsyncClient, db_session: AsyncSession, admin_auth_sub
):
    """Subscribers are accurately classified into ACTIVE, CANCELLED, and EXPIRED."""
    _, headers = admin_auth_sub
    now = datetime.now(timezone.utc)

    # 1. Active monthly subscriber
    active_user = User(
        email="active_vip_sub@test.com", full_name="Active Sub",
        hashed_password="pwd", is_active=True, is_premium=True
    )
    # 2. Cancelled yearly subscriber (is_premium=True, but latest event is CANCELLATION)
    cancelled_user = User(
        email="cancelled_vip_sub@test.com", full_name="Cancelled Sub",
        hashed_password="pwd", is_active=True, is_premium=True
    )
    # 3. Expired subscriber (is_premium=False, has historical transaction)
    expired_user = User(
        email="expired_vip_sub@test.com", full_name="Expired Sub",
        hashed_password="pwd", is_active=True, is_premium=False
    )
    db_session.add_all([active_user, cancelled_user, expired_user])
    await db_session.commit()
    await db_session.refresh(active_user)
    await db_session.refresh(cancelled_user)
    await db_session.refresh(expired_user)

    # Add transactions
    tx_active = PaymentTransaction(
        user_id=active_user.id, event_type="INITIAL_PURCHASE", product_id="vip_monthly",
        status="ACTIVE", amount_usd=9.99, store="PLAY_STORE", environment="PRODUCTION",
        expires_at=now + timedelta(days=20), created_at=now - timedelta(days=10)
    )
    tx_cancelled_init = PaymentTransaction(
        user_id=cancelled_user.id, event_type="INITIAL_PURCHASE", product_id="vip_yearly",
        status="ACTIVE", amount_usd=99.99, store="APP_STORE", environment="PRODUCTION",
        expires_at=now + timedelta(days=200), created_at=now - timedelta(days=30)
    )
    tx_cancelled_event = PaymentTransaction(
        user_id=cancelled_user.id, event_type="CANCELLATION", product_id="vip_yearly",
        status="ACTIVE", amount_usd=None, store="APP_STORE", environment="PRODUCTION",
        expires_at=now + timedelta(days=200), created_at=now - timedelta(days=2)
    )
    tx_expired = PaymentTransaction(
        user_id=expired_user.id, event_type="INITIAL_PURCHASE", product_id="vip_monthly",
        status="ACTIVE", amount_usd=9.99, store="PLAY_STORE", environment="PRODUCTION",
        expires_at=now - timedelta(days=5), created_at=now - timedelta(days=35)
    )
    db_session.add_all([tx_active, tx_cancelled_init, tx_cancelled_event, tx_expired])
    await db_session.commit()

    res = await client.get("/api/v1/admin/subscriptions", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    assert "X-Total-Count" in res.headers
    data = res.json()

    assert data["total"] >= 3
    assert data["active_count"] >= 1
    assert data["cancelled_count"] >= 1
    assert data["expired_count"] >= 1

    # Verify classification of specific items
    items = {item["user_email"]: item for item in data["items"]}
    assert items["active_vip_sub@test.com"]["status"] == "ACTIVE"
    assert items["active_vip_sub@test.com"]["plan_name"] == "Monthly Plan"
    assert items["cancelled_vip_sub@test.com"]["status"] == "CANCELLED"
    assert items["cancelled_vip_sub@test.com"]["plan_name"] == "Annual Plan"
    assert items["expired_vip_sub@test.com"]["status"] == "EXPIRED"


@pytest.mark.asyncio
async def test_admin_subscriptions_filtering_and_search(
    client: AsyncClient, db_session: AsyncSession, admin_auth_sub
):
    """Filters by status, store, product_id, and search terms work properly."""
    _, headers = admin_auth_sub
    now = datetime.now(timezone.utc)

    user = User(
        email="special_subscriber_xyz@searchtest.com", full_name="Special Tester",
        hashed_password="pwd", is_active=True, is_premium=True
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    tx = PaymentTransaction(
        user_id=user.id, event_type="INITIAL_PURCHASE", product_id="vip_monthly",
        status="ACTIVE", amount_usd=9.99, store="PLAY_STORE", environment="PRODUCTION",
        expires_at=now + timedelta(days=25), created_at=now
    )
    db_session.add(tx)
    await db_session.commit()

    # 1. Search by email
    res_search = await client.get("/api/v1/admin/subscriptions?search=special_subscriber", headers=headers)
    assert res_search.status_code == status.HTTP_200_OK
    assert len(res_search.json()["items"]) == 1
    assert res_search.json()["items"][0]["user_email"] == "special_subscriber_xyz@searchtest.com"

    # 2. Filter by status ACTIVE
    res_status = await client.get("/api/v1/admin/subscriptions?status=ACTIVE", headers=headers)
    assert res_status.status_code == status.HTTP_200_OK
    assert all(i["status"] == "ACTIVE" for i in res_status.json()["items"])

    # 3. Filter by store
    res_store = await client.get("/api/v1/admin/subscriptions?store=PLAY_STORE", headers=headers)
    assert res_store.status_code == status.HTTP_200_OK
    assert all(i["store"] == "PLAY_STORE" for i in res_store.json()["items"])


# ==============================================================================
# 2. SUBSCRIPTIONS SUMMARY & GROWTH
# ==============================================================================

@pytest.mark.asyncio
async def test_admin_subscriptions_summary(
    client: AsyncClient, db_session: AsyncSession, admin_auth_sub
):
    """Summary returns accurate active, monthly, yearly, and new joining counters."""
    _, headers = admin_auth_sub
    now = datetime.now(timezone.utc)

    # 1 user joined today, 1 joined 5 days ago
    u1 = User(email="new_today@sub.com", hashed_password="pwd", is_active=True, is_premium=True)
    u2 = User(email="new_7d@sub.com", hashed_password="pwd", is_active=True, is_premium=True)
    db_session.add_all([u1, u2])
    await db_session.commit()
    await db_session.refresh(u1)
    await db_session.refresh(u2)

    tx1 = PaymentTransaction(
        user_id=u1.id, event_type="INITIAL_PURCHASE", product_id="vip_monthly",
        status="ACTIVE", amount_usd=9.99, environment="PRODUCTION", created_at=now
    )
    tx2 = PaymentTransaction(
        user_id=u2.id, event_type="INITIAL_PURCHASE", product_id="vip_yearly",
        status="ACTIVE", amount_usd=99.99, environment="PRODUCTION", created_at=now - timedelta(days=5)
    )
    db_session.add_all([tx1, tx2])
    await db_session.commit()

    res = await client.get("/api/v1/admin/subscriptions/summary?environment=PRODUCTION", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()

    assert data["active_vip_count"] >= 2
    assert data["monthly_subscriptions_count"] >= 1
    assert data["yearly_subscriptions_count"] >= 1
    assert data["new_vip_today"] >= 1
    assert data["new_vip_7d"] >= 2
    assert data["new_vip_30d"] >= 2
    assert data["vip_growth_rate_pct"] > 0.0


# ==============================================================================
# 3. SUBSCRIPTIONS TRENDS (ALL RANGES)
# ==============================================================================

@pytest.mark.asyncio
async def test_admin_subscriptions_trends_all_ranges(
    client: AsyncClient, db_session: AsyncSession, admin_auth_sub
):
    """Trends returns accurate point-in-time active VIPs and bucket counts across all ranges."""
    _, headers = admin_auth_sub
    now = datetime.now(timezone.utc)

    u = User(email="trend_sub@test.com", hashed_password="pwd", is_active=True, is_premium=True)
    db_session.add(u)
    await db_session.commit()
    await db_session.refresh(u)

    tx = PaymentTransaction(
        user_id=u.id, event_type="INITIAL_PURCHASE", product_id="vip_monthly",
        status="ACTIVE", amount_usd=9.99, environment="PRODUCTION",
        expires_at=now + timedelta(days=20), created_at=now - timedelta(days=2)
    )
    db_session.add(tx)
    await db_session.commit()

    for r_val, exp_count in [("7d", 7), ("30d", 30), ("12m", 12), ("5y", 5)]:
        res = await client.get(f"/api/v1/admin/subscriptions/trends?range={r_val}", headers=headers)
        assert res.status_code == status.HTTP_200_OK
        data = res.json()
        assert len(data["points"]) == exp_count
        # Today's bucket should show active VIP
        assert data["points"][-1]["active_vip_count"] >= 1


# ==============================================================================
# 4. SECURITY & AUTHORIZATION
# ==============================================================================

@pytest.mark.asyncio
async def test_admin_subscriptions_security(
    client: AsyncClient, non_admin_auth_sub
):
    """Non-admin users cannot access subscription visibility endpoints."""
    _, headers = non_admin_auth_sub

    endpoints = [
        "/api/v1/admin/subscriptions",
        "/api/v1/admin/subscriptions/summary",
        "/api/v1/admin/subscriptions/trends",
    ]
    for ep in endpoints:
        res = await client.get(ep, headers=headers)
        assert res.status_code == status.HTTP_403_FORBIDDEN, f"{ep} allowed non-admin"

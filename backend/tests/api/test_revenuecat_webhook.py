import pytest
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.user import User


@pytest.mark.asyncio
async def test_revenuecat_webhook_initial_purchase_upgrades_user(
    client: AsyncClient, db_session: AsyncSession
):
    # 1. Create a regular user
    user = User(
        email="vip_buyer@example.com",
        hashed_password="hashed_secret_password",
        full_name="VIP Buyer",
        is_active=True,
        is_premium=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    future_exp_ms = int((datetime.now(timezone.utc) + timedelta(days=30)).timestamp() * 1000)

    # 2. Simulate RevenueCat INITIAL_PURCHASE webhook
    payload = {
        "api_version": "1.0",
        "event": {
            "id": "evt_rc_123456",
            "type": "INITIAL_PURCHASE",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly_subscription",
            "transaction_id": "tx_gplay_98765",
            "expiration_at_ms": future_exp_ms,
            "environment": "PRODUCTION",
        },
    }

    response = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["event_type"] == "INITIAL_PURCHASE"

    # 3. Verify user upgraded to premium in DB
    await db_session.refresh(user)
    assert user.is_premium is True
    assert user.premium_until is not None


@pytest.mark.asyncio
async def test_revenuecat_webhook_expiration_downgrades_user(
    client: AsyncClient, db_session: AsyncSession
):
    # 1. Create a premium user
    user = User(
        email="vip_expired@example.com",
        hashed_password="hashed_secret_password",
        full_name="VIP Expired",
        is_active=True,
        is_premium=True,
        premium_until=datetime.now(timezone.utc) + timedelta(days=1),
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    # 2. Simulate RevenueCat EXPIRATION webhook
    payload = {
        "api_version": "1.0",
        "event": {
            "id": "evt_rc_99999",
            "type": "EXPIRATION",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly_subscription",
            "transaction_id": "tx_gplay_98765",
            "environment": "PRODUCTION",
        },
    }

    response = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert response.status_code == 200

    # 3. Verify user downgraded in DB
    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_revenuecat_webhook_refund_downgrades_user(
    client: AsyncClient, db_session: AsyncSession
):
    user = User(
        email="vip_refunded@example.com",
        hashed_password="hashed_secret_password",
        full_name="VIP Refunded",
        is_active=True,
        is_premium=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    payload = {
        "api_version": "1.0",
        "event": {
            "id": "evt_rc_88888",
            "type": "REFUND",
            "app_user_id": str(user.id),
            "product_id": "vip_annual",
            "transaction_id": "tx_refund_123",
            "environment": "PRODUCTION",
        },
    }

    response = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert response.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_revenuecat_webhook_unauthorized_when_secret_configured(
    client: AsyncClient, monkeypatch
):
    monkeypatch.setattr(settings, "REVENUECAT_WEBHOOK_SECRET", "super_secret_webhook_key")

    payload = {
        "api_version": "1.0",
        "event": {
            "id": "evt_rc_secret",
            "type": "INITIAL_PURCHASE",
            "app_user_id": "some_user_id",
        },
    }

    # No auth header -> 401
    res1 = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert res1.status_code == 401

    # Wrong auth header -> 401
    res2 = await client.post(
        "/api/v1/payments/revenuecat/webhook",
        json=payload,
        headers={"Authorization": "Bearer wrong_secret"},
    )
    assert res2.status_code == 401

    # Valid auth header -> 200
    res3 = await client.post(
        "/api/v1/payments/revenuecat/webhook",
        json=payload,
        headers={"Authorization": "Bearer super_secret_webhook_key"},
    )
    assert res3.status_code == 200


@pytest.mark.asyncio
async def test_direct_sync_and_subscription_status(
    client: AsyncClient, db_session: AsyncSession
):
    # Register user
    reg_res = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "sync_user@example.com",
            "password": "Password123!",
            "full_name": "Sync User",
        },
    )
    assert reg_res.status_code == 201

    res = await db_session.execute(select(User).where(User.email == "sync_user@example.com"))
    user = res.scalar_one()
    user.is_verified = True
    await db_session.commit()

    login_res = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "sync_user@example.com",
            "password": "Password123!",
        },
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Check initial subscription status
    status_res1 = await client.get("/api/v1/payments/subscription-status", headers=headers)
    assert status_res1.status_code == 200
    assert status_res1.json()["is_premium"] is False
    assert status_res1.json()["role_tier"] == "regular"

    # 2. Sync purchase directly
    sync_res = await client.post(
        "/api/v1/payments/sync",
        headers=headers,
        json={
            "product_id": "vip_monthly",
            "transaction_id": "rc_direct_tx_1001",
        },
    )
    assert sync_res.status_code == 200
    assert sync_res.json()["is_premium"] is True
    assert sync_res.json()["role_tier"] == "premium"

    # 3. Check updated subscription status
    status_res2 = await client.get("/api/v1/payments/subscription-status", headers=headers)
    assert status_res2.status_code == 200
    assert status_res2.json()["is_premium"] is True
    assert status_res2.json()["role_tier"] == "premium"


@pytest.mark.asyncio
async def test_direct_sync_guest_forbidden(client: AsyncClient):
    # Initialize Guest Session
    guest_res = await client.post("/api/v1/guest/session", json={})
    assert guest_res.status_code == 201
    token = guest_res.json()["access_token"]

    # Guest attempt to sync purchase -> 403 REGISTRATION_REQUIRED
    sync_res = await client.post(
        "/api/v1/payments/sync",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "product_id": "vip_monthly",
            "transaction_id": "rc_direct_tx_guest",
        },
    )
    assert sync_res.status_code == 403
    assert sync_res.headers.get("X-Error-Code") == "REGISTRATION_REQUIRED"

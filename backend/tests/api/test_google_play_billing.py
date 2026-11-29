import base64
import json
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.payment import PaymentTransaction
from app.models.user import User
from app.services.payment_service import PaymentService


def _make_rtdn_payload(notification_type: int, purchase_token: str, subscription_id: str = "vip_monthly") -> dict:
    inner = {
        "version": "1.0",
        "packageName": "com.lashara.ai",
        "eventTimeMillis": str(int(datetime.now(timezone.utc).timestamp() * 1000)),
        "subscriptionNotification": {
            "version": "1.0",
            "notificationType": notification_type,
            "purchaseToken": purchase_token,
            "subscriptionId": subscription_id,
        },
    }
    encoded = base64.b64encode(json.dumps(inner).encode("utf-8")).decode("utf-8")
    return {"message": {"data": encoded, "messageId": f"msg_{uuid.uuid4().hex[:8]}"}}


@pytest.mark.asyncio
async def test_google_play_verify_upgrades_user_and_acknowledges(
    client: AsyncClient, db_session: AsyncSession, monkeypatch
):
    user = User(
        email="gplay_buyer@example.com",
        hashed_password="hashed_secret_password",
        full_name="Play Buyer",
        is_active=True,
        is_premium=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    from app.core.security import create_access_token
    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    future_iso = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
    mock_fetch = AsyncMock(return_value={
        "subscriptionState": "SUBSCRIPTION_STATE_ACTIVE",
        "acknowledgementState": "ACKNOWLEDGEMENT_STATE_PENDING",
        "startTime": datetime.now(timezone.utc).isoformat(),
        "externalAccountIdentifiers": {"obfuscatedExternalAccountId": str(user.id)},
        "lineItems": [{
            "productId": "vip_monthly",
            "offerDetails": {"basePlanId": "vip-monthly-plan"},
            "expiryTime": future_iso,
            "latestSuccessfulOrderId": "GPA.3311-0001-0002-00001",
        }],
    })
    mock_ack = AsyncMock(return_value=None)
    monkeypatch.setattr(PaymentService, "fetch_google_play_subscription", mock_fetch)
    monkeypatch.setattr(PaymentService, "acknowledge_google_play_subscription", mock_ack)

    res = await client.post(
        "/api/v1/payments/google-play/verify",
        headers=headers,
        json={
            "product_id": "vip_monthly:vip-monthly-plan",
            "purchase_token": "tok_play_active_1",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["is_premium"] is True
    assert data["role_tier"] == "premium"
    assert data["active_product_id"] == "vip_monthly:vip-monthly-plan"
    assert data["status"] == "ACTIVE"

    mock_ack.assert_awaited_once()
    await db_session.refresh(user)
    assert user.is_premium is True
    assert user.premium_until is not None


@pytest.mark.asyncio
async def test_google_play_verify_yearly_base_plan_and_cross_account_block(
    client: AsyncClient, db_session: AsyncSession, monkeypatch
):
    user1 = User(email="gplay_u1@example.com", hashed_password="pw", is_active=True, is_premium=False)
    user2 = User(email="gplay_u2@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add_all([user1, user2])
    await db_session.commit()
    await db_session.refresh(user1)
    await db_session.refresh(user2)

    from app.core.security import create_access_token
    h1 = {"Authorization": f"Bearer {create_access_token(str(user1.id))}"}
    h2 = {"Authorization": f"Bearer {create_access_token(str(user2.id))}"}

    future_iso = (datetime.now(timezone.utc) + timedelta(days=365)).isoformat()
    monkeypatch.setattr(PaymentService, "fetch_google_play_subscription", AsyncMock(return_value={
        "subscriptionState": "SUBSCRIPTION_STATE_ACTIVE",
        "acknowledgementState": "ACKNOWLEDGEMENT_STATE_ACKNOWLEDGED",
        "externalAccountIdentifiers": {"obfuscatedExternalAccountId": str(user1.id)},
        "lineItems": [{
            "productId": "vip_monthly",
            "offerDetails": {"basePlanId": "vip-yearly"},
            "expiryTime": future_iso,
            "latestSuccessfulOrderId": "GPA.3311-YEARLY-0001",
        }],
    }))

    res1 = await client.post(
        "/api/v1/payments/google-play/verify",
        headers=h1,
        json={"product_id": "vip_monthly:vip-yearly", "purchase_token": "tok_yearly_shared"},
    )
    assert res1.status_code == 200
    assert res1.json()["is_premium"] is True

    # User 2 cannot replay user 1's purchase_token
    res2 = await client.post(
        "/api/v1/payments/google-play/verify",
        headers=h2,
        json={"product_id": "vip_monthly:vip-yearly", "purchase_token": "tok_yearly_shared"},
    )
    assert res2.status_code == 400
    assert "another user account" in res2.json()["detail"].lower()


@pytest.mark.asyncio
async def test_google_play_rtdn_lifecycle_upgrade_expiration_refund(
    client: AsyncClient, db_session: AsyncSession, monkeypatch
):
    user = User(email="rtdn_life@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    future_iso = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()

    # 1. PURCHASED (4)
    monkeypatch.setattr(PaymentService, "fetch_google_play_subscription", AsyncMock(return_value={
        "subscriptionState": "SUBSCRIPTION_STATE_ACTIVE",
        "externalAccountIdentifiers": {"obfuscatedExternalAccountId": str(user.id)},
        "lineItems": [{
            "productId": "vip_monthly",
            "offerDetails": {"basePlanId": "vip-monthly-plan"},
            "expiryTime": future_iso,
            "latestSuccessfulOrderId": "GPA.RTDN.1",
        }],
    }))
    r1 = await client.post("/api/v1/payments/google-play/rtdn", json=_make_rtdn_payload(4, "tok_rtdn_1"))
    assert r1.status_code == 200
    assert r1.json()["event_type"] == "INITIAL_PURCHASE"
    await db_session.refresh(user)
    assert user.is_premium is True

    # 2. EXPIRED (13)
    monkeypatch.setattr(PaymentService, "fetch_google_play_subscription", AsyncMock(return_value={
        "subscriptionState": "SUBSCRIPTION_STATE_EXPIRED",
        "externalAccountIdentifiers": {"obfuscatedExternalAccountId": str(user.id)},
        "lineItems": [{
            "productId": "vip_monthly",
            "expiryTime": (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat(),
            "latestSuccessfulOrderId": "GPA.RTDN.1",
        }],
    }))
    r2 = await client.post("/api/v1/payments/google-play/rtdn", json=_make_rtdn_payload(13, "tok_rtdn_1"))
    assert r2.status_code == 200
    await db_session.refresh(user)
    assert user.is_premium is False

    # 3. REVOKED / REFUND (12) on another purchase
    user.is_premium = True
    await db_session.commit()
    monkeypatch.setattr(PaymentService, "fetch_google_play_subscription", AsyncMock(return_value={
        "subscriptionState": "SUBSCRIPTION_STATE_EXPIRED",
        "externalAccountIdentifiers": {"obfuscatedExternalAccountId": str(user.id)},
        "lineItems": [{
            "productId": "vip_monthly",
            "latestSuccessfulOrderId": "GPA.RTDN.2",
        }],
    }))
    r3 = await client.post("/api/v1/payments/google-play/rtdn", json=_make_rtdn_payload(12, "tok_rtdn_2"))
    assert r3.status_code == 200
    assert r3.json()["event_type"] == "REFUND"
    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_google_play_rtdn_token_auth(
    client: AsyncClient, monkeypatch
):
    monkeypatch.setattr(settings, "GOOGLE_PLAY_RTDN_TOKEN", "rtdn_super_secret")
    test_notif = base64.b64encode(json.dumps({"testNotification": {"version": "1.0"}}).encode()).decode()
    payload = {"message": {"data": test_notif, "messageId": "m_test"}}

    # Missing auth -> 401
    r1 = await client.post("/api/v1/payments/google-play/rtdn", json=payload)
    assert r1.status_code == 401

    # Wrong token -> 401
    r2 = await client.post("/api/v1/payments/google-play/rtdn?token=wrong", json=payload)
    assert r2.status_code == 401

    # Valid query token -> 200
    r3 = await client.post("/api/v1/payments/google-play/rtdn?token=rtdn_super_secret", json=payload)
    assert r3.status_code == 200

    # Valid Bearer header -> 200
    r4 = await client.post(
        "/api/v1/payments/google-play/rtdn",
        json=payload,
        headers={"Authorization": "Bearer rtdn_super_secret"},
    )
    assert r4.status_code == 200


@pytest.mark.asyncio
async def test_google_play_rtdn_fails_closed_in_production_without_auth_config(
    client: AsyncClient, monkeypatch
):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "GOOGLE_PLAY_RTDN_TOKEN", None)
    monkeypatch.setattr(settings, "GOOGLE_PLAY_RTDN_AUDIENCE", None)
    test_notif = base64.b64encode(json.dumps({"testNotification": {"version": "1.0"}}).encode()).decode()
    res = await client.post(
        "/api/v1/payments/google-play/rtdn",
        json={"message": {"data": test_notif, "messageId": "m_prod_unconfigured"}},
    )
    assert res.status_code == 503


@pytest.mark.asyncio
async def test_direct_sync_and_guest_forbidden(client: AsyncClient, db_session: AsyncSession):
    reg_res = await client.post(
        "/api/v1/auth/register",
        json={"email": "sync_user@example.com", "password": "Password123!", "full_name": "Sync User"},
    )
    assert reg_res.status_code == 201
    user = (await db_session.execute(select(User).where(User.email == "sync_user@example.com"))).scalar_one()
    user.is_verified = True
    await db_session.commit()

    login_res = await client.post("/api/v1/auth/login", json={"email": "sync_user@example.com", "password": "Password123!"})
    headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

    status_res = await client.get("/api/v1/payments/subscription-status", headers=headers)
    assert status_res.status_code == 200
    assert status_res.json()["is_premium"] is False

    # Unverified sync without purchase_token -> 400
    sync_res = await client.post(
        "/api/v1/payments/sync",
        headers=headers,
        json={"product_id": "vip_monthly", "transaction_id": "fake_tx_1001"},
    )
    assert sync_res.status_code == 400

    # Guest forbidden -> 403 REGISTRATION_REQUIRED
    guest_res = await client.post("/api/v1/guest/session", json={})
    guest_headers = {"Authorization": f"Bearer {guest_res.json()['access_token']}"}
    g_sync = await client.post(
        "/api/v1/payments/google-play/verify",
        headers=guest_headers,
        json={"product_id": "vip_monthly", "purchase_token": "tok_guest"},
    )
    assert g_sync.status_code == 403
    assert g_sync.headers.get("X-Error-Code") == "REGISTRATION_REQUIRED"


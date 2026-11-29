import base64
import json
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, settings
from app.core.security import create_access_token
from app.models.payment import PaymentTransaction
from app.models.user import User
from app.services.payment_service import PaymentService


def _rtdn_body(notification_type: int, purchase_token: str, subscription_id: str = "vip_monthly") -> dict:
    inner = {
        "packageName": "com.lashara.ai",
        "subscriptionNotification": {
            "notificationType": notification_type,
            "purchaseToken": purchase_token,
            "subscriptionId": subscription_id,
        },
    }
    return {"message": {"data": base64.b64encode(json.dumps(inner).encode()).decode(), "messageId": uuid.uuid4().hex}}


@pytest.mark.asyncio
async def test_fake_transaction_cannot_grant_vip(client: AsyncClient, db_session: AsyncSession):
    """Verify calling /sync with a fake transaction ID without a prior verified purchase is REJECTED."""
    user = User(email="fake_sync_user@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.post(
        "/api/v1/payments/sync",
        json={"product_id": "vip_monthly", "transaction_id": "FAKE-TRANSACTION-123"},
        headers=headers,
    )
    assert res.status_code == 400
    assert "No verified purchase found" in res.json()["detail"]

    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_fake_transaction_future_expiration_cannot_grant_vip(client: AsyncClient, db_session: AsyncSession):
    """Verify fake transaction ID with future expiration parameters is REJECTED."""
    user = User(email="fake_exp_user@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.post(
        "/api/v1/payments/sync",
        json={
            "product_id": "vip_monthly",
            "transaction_id": "FAKE-EXP-TRANSACTION-999",
            "expires_at_ms": 4102444800000,
        },
        headers=headers,
    )
    assert res.status_code == 400
    assert "No verified purchase found" in res.json()["detail"]

    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_fake_product_cannot_grant_vip(client: AsyncClient, db_session: AsyncSession):
    """Verify unknown or unapproved product IDs are REJECTED."""
    user = User(email="fake_prod_user@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.post(
        "/api/v1/payments/sync",
        json={"product_id": "malicious_fake_sku", "transaction_id": "tx_some_id"},
        headers=headers,
    )
    assert res.status_code == 400
    assert "Unknown or unsupported product ID" in res.json()["detail"]


@pytest.mark.asyncio
async def test_sync_cannot_manufacture_verified_transaction(client: AsyncClient, db_session: AsyncSession):
    """Verify /payments/sync does NOT create unverified transactions."""
    user = User(email="no_manuf@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    tx_id = f"tx_unmanuf_{uuid.uuid4().hex[:8]}"
    res = await client.post(
        "/api/v1/payments/sync",
        json={"product_id": "vip_monthly", "transaction_id": tx_id},
        headers=headers,
    )
    assert res.status_code == 400

    tx_res = await db_session.execute(
        select(PaymentTransaction).where(PaymentTransaction.transaction_id == tx_id)
    )
    assert tx_res.scalar_one_or_none() is None


@pytest.mark.asyncio
async def test_existing_verified_transaction_reconciled(client: AsyncClient, db_session: AsyncSession):
    """Verify an existing verified Google Play transaction IS correctly reconciled."""
    user = User(email="reconcile_user@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    tx_id = f"verified_tx_{uuid.uuid4().hex[:8]}"
    exp_date = datetime.now(timezone.utc) + timedelta(days=30)
    verified_tx = PaymentTransaction(
        user_id=None,
        provider="google_play",
        product_id="vip_monthly",
        transaction_id=tx_id,
        event_type="INITIAL_PURCHASE",
        status="ACTIVE",
        expires_at=exp_date,
    )
    db_session.add(verified_tx)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.post(
        "/api/v1/payments/sync",
        json={"product_id": "vip_monthly", "transaction_id": tx_id},
        headers=headers,
    )
    assert res.status_code == 200
    assert res.json()["is_premium"] is True

    await db_session.refresh(user)
    assert user.is_premium is True
    await db_session.refresh(verified_tx)
    assert verified_tx.user_id == user.id


@pytest.mark.asyncio
async def test_cross_account_transaction_cannot_be_claimed(client: AsyncClient, db_session: AsyncSession):
    """Verify a verified transaction belonging to User A CANNOT be claimed by User B."""
    userA = User(email="userA_owner@example.com", hashed_password="pw", is_active=True, is_premium=True)
    userB = User(email="userB_attacker@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add_all([userA, userB])
    await db_session.commit()

    tx_id = f"tx_userA_{uuid.uuid4().hex[:8]}"
    txA = PaymentTransaction(
        user_id=userA.id,
        provider="google_play",
        product_id="vip_monthly",
        transaction_id=tx_id,
        event_type="INITIAL_PURCHASE",
        status="ACTIVE",
        expires_at=datetime.now(timezone.utc) + timedelta(days=30),
    )
    db_session.add(txA)
    await db_session.commit()

    tokenB = create_access_token(str(userB.id))
    headersB = {"Authorization": f"Bearer {tokenB}"}

    res = await client.post(
        "/api/v1/payments/sync",
        json={"product_id": "vip_monthly", "transaction_id": tx_id},
        headers=headersB,
    )
    assert res.status_code == 400
    assert "belongs to another user account" in res.json()["detail"]

    await db_session.refresh(userB)
    assert userB.is_premium is False


@pytest.mark.asyncio
async def test_unauthenticated_webhook_rejected(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify RTDN webhook without auth token is REJECTED when secret configured."""
    monkeypatch.setattr(settings, "GOOGLE_PLAY_RTDN_TOKEN", "test_webhook_secret_key")

    payload = _rtdn_body(4, f"tok_unauth_{uuid.uuid4().hex[:8]}")
    res = await client.post("/api/v1/payments/google-play/rtdn", json=payload)
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_invalid_webhook_authentication_rejected(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify RTDN webhook with wrong Bearer secret token is REJECTED."""
    monkeypatch.setattr(settings, "GOOGLE_PLAY_RTDN_TOKEN", "test_webhook_secret_key")

    payload = _rtdn_body(4, f"tok_bad_auth_{uuid.uuid4().hex[:8]}")
    res = await client.post(
        "/api/v1/payments/google-play/rtdn",
        json=payload,
        headers={"Authorization": "Bearer invalid_secret_token"},
    )
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_valid_google_play_rtdn_grants_entitlement(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify authenticated Google Play RTDN grants VIP entitlement to resolved user."""
    secret = "valid_secret_key_123"
    monkeypatch.setattr(settings, "GOOGLE_PLAY_RTDN_TOKEN", secret)

    user = User(email="webhook_grant_user@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    monkeypatch.setattr(PaymentService, "fetch_google_play_subscription", AsyncMock(return_value={
        "subscriptionState": "SUBSCRIPTION_STATE_ACTIVE",
        "externalAccountIdentifiers": {"obfuscatedExternalAccountId": str(user.id)},
        "lineItems": [{
            "productId": "vip_monthly",
            "expiryTime": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
            "latestSuccessfulOrderId": f"tx_valid_wh_{uuid.uuid4().hex[:8]}",
        }],
    }))

    payload = _rtdn_body(4, f"tok_valid_{uuid.uuid4().hex[:8]}")
    res = await client.post(
        "/api/v1/payments/google-play/rtdn",
        json=payload,
        headers={"Authorization": f"Bearer {secret}"},
    )
    assert res.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is True


@pytest.mark.asyncio
async def test_duplicate_webhook_is_idempotent(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify duplicate RTDN webhooks do not duplicate database records."""
    secret = "idem_key_999"
    monkeypatch.setattr(settings, "GOOGLE_PLAY_RTDN_TOKEN", secret)

    user = User(email="idem_tb_user@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    order_id = f"tx_idem_tb_{uuid.uuid4().hex[:8]}"
    monkeypatch.setattr(PaymentService, "fetch_google_play_subscription", AsyncMock(return_value={
        "subscriptionState": "SUBSCRIPTION_STATE_ACTIVE",
        "externalAccountIdentifiers": {"obfuscatedExternalAccountId": str(user.id)},
        "lineItems": [{
            "productId": "vip_monthly",
            "expiryTime": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
            "latestSuccessfulOrderId": order_id,
        }],
    }))

    payload = _rtdn_body(4, f"tok_idem_tb_{uuid.uuid4().hex[:8]}")
    res1 = await client.post("/api/v1/payments/google-play/rtdn", json=payload, headers={"Authorization": f"Bearer {secret}"})
    res2 = await client.post("/api/v1/payments/google-play/rtdn", json=payload, headers={"Authorization": f"Bearer {secret}"})
    assert res1.status_code == 200
    assert res2.status_code == 200
    assert res1.json()["transaction_id"] == res2.json()["transaction_id"]


@pytest.mark.asyncio
async def test_expiration_refund_revoke_and_renewal_rtdn(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify EXPIRATION, REFUND, BILLING_ISSUE, and RENEWAL RTDN transitions."""
    user = User(email="exp_tb_user@example.com", hashed_password="pw", is_active=True, is_premium=True)
    db_session.add(user)
    await db_session.commit()

    # EXPIRATION (13)
    monkeypatch.setattr(PaymentService, "fetch_google_play_subscription", AsyncMock(return_value={
        "subscriptionState": "SUBSCRIPTION_STATE_EXPIRED",
        "externalAccountIdentifiers": {"obfuscatedExternalAccountId": str(user.id)},
        "lineItems": [{"productId": "vip_monthly", "latestSuccessfulOrderId": f"tx_e_{uuid.uuid4().hex[:8]}"}],
    }))
    assert (await client.post("/api/v1/payments/google-play/rtdn", json=_rtdn_body(13, "tok_e"))).status_code == 200
    await db_session.refresh(user)
    assert user.is_premium is False

    # RENEWAL (2)
    monkeypatch.setattr(PaymentService, "fetch_google_play_subscription", AsyncMock(return_value={
        "subscriptionState": "SUBSCRIPTION_STATE_ACTIVE",
        "externalAccountIdentifiers": {"obfuscatedExternalAccountId": str(user.id)},
        "lineItems": [{
            "productId": "vip_monthly",
            "expiryTime": (datetime.now(timezone.utc) + timedelta(days=60)).isoformat(),
            "latestSuccessfulOrderId": f"tx_ren_{uuid.uuid4().hex[:8]}",
        }],
    }))
    assert (await client.post("/api/v1/payments/google-play/rtdn", json=_rtdn_body(2, "tok_ren"))).status_code == 200
    await db_session.refresh(user)
    assert user.is_premium is True

    # REFUND / REVOKED (12)
    monkeypatch.setattr(PaymentService, "fetch_google_play_subscription", AsyncMock(return_value={
        "subscriptionState": "SUBSCRIPTION_STATE_EXPIRED",
        "externalAccountIdentifiers": {"obfuscatedExternalAccountId": str(user.id)},
        "lineItems": [{"productId": "vip_monthly", "latestSuccessfulOrderId": f"tx_ref_{uuid.uuid4().hex[:8]}"}],
    }))
    assert (await client.post("/api/v1/payments/google-play/rtdn", json=_rtdn_body(12, "tok_ref"))).status_code == 200
    await db_session.refresh(user)
    assert user.is_premium is False

    # ON_HOLD / BILLING_ISSUE (5)
    user.is_premium = True
    await db_session.commit()
    monkeypatch.setattr(PaymentService, "fetch_google_play_subscription", AsyncMock(return_value={
        "subscriptionState": "SUBSCRIPTION_STATE_ON_HOLD",
        "externalAccountIdentifiers": {"obfuscatedExternalAccountId": str(user.id)},
        "lineItems": [{"productId": "vip_monthly", "latestSuccessfulOrderId": f"tx_hold_{uuid.uuid4().hex[:8]}"}],
    }))
    assert (await client.post("/api/v1/payments/google-play/rtdn", json=_rtdn_body(5, "tok_hold"))).status_code == 200
    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_missing_production_webhook_secret_fails_safely():
    """Verify Settings validation in production mode fails safely if GOOGLE_PLAY_RTDN_TOKEN is missing."""
    with pytest.raises(ValueError) as exc_info:
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="a_very_long_secure_secret_key_32chars_long_1234567",
            POSTGRES_PASSWORD="secure_prod_password_123",
            FIRST_SUPERUSER_PASSWORD="SecureAdminPassword123!",
            GOOGLE_PLAY_RTDN_TOKEN=None,
        )
    assert "GOOGLE_PLAY_RTDN_TOKEN must be explicitly configured" in str(exc_info.value)

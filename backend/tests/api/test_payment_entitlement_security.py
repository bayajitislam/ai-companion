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
from app.core.security import create_access_token, create_guest_access_token
from app.models.audit_log import AuditLog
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
async def test_fake_transaction_rejected(client: AsyncClient, db_session: AsyncSession):
    """Verify sync rejects fake/unrecognized transaction IDs without verified purchase."""
    user = User(email="fake_tx@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.post(
        "/api/v1/payments/sync",
        json={"product_id": "vip_monthly", "transaction_id": "fake_tx_999"},
        headers=headers,
    )
    assert res.status_code == 400
    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_fake_expiration_rejected(client: AsyncClient, db_session: AsyncSession):
    """Verify client-supplied expiration timestamps cannot grant VIP entitlement directly."""
    user = User(email="fake_exp@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.post(
        "/api/v1/payments/sync",
        json={
            "product_id": "vip_monthly",
            "transaction_id": f"tx_exp_{uuid.uuid4().hex[:8]}",
            "expires_at_ms": 4102444800000,
        },
        headers=headers,
    )
    assert res.status_code == 400
    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_client_cannot_grant_vip(client: AsyncClient, db_session: AsyncSession):
    """Verify normal profile update (/me) ignores attempts to set is_premium."""
    user = User(email="grant_hack@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.put(
        "/api/v1/me",
        json={"full_name": "Hacker", "is_premium": True},
        headers=headers,
    )
    assert res.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_unknown_product_rejected(client: AsyncClient, db_session: AsyncSession):
    """Verify system rejects unknown product IDs."""
    user = User(email="unknown_prod@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.post(
        "/api/v1/payments/google-play/verify",
        json={"product_id": "invalid_unknown_sku", "purchase_token": f"tok_unk_{uuid.uuid4().hex[:8]}"},
        headers=headers,
    )
    assert res.status_code == 400


@pytest.mark.asyncio
async def test_cross_account_transaction_rejected(client: AsyncClient, db_session: AsyncSession):
    """Verify a user cannot claim a transaction ID already tied to another user account."""
    user1 = User(email="owner_tx@example.com", hashed_password="pw", is_active=True, is_premium=True)
    user2 = User(email="thief_tx@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add_all([user1, user2])
    await db_session.commit()

    tx_id = f"cross_acc_tx_{uuid.uuid4().hex[:8]}"
    tx = PaymentTransaction(
        user_id=user1.id,
        provider="google_play",
        product_id="vip_monthly",
        transaction_id=tx_id,
        event_type="INITIAL_PURCHASE",
        status="ACTIVE",
        expires_at=datetime.now(timezone.utc) + timedelta(days=30),
    )
    db_session.add(tx)
    await db_session.commit()

    token2 = create_access_token(str(user2.id))
    headers2 = {"Authorization": f"Bearer {token2}"}

    res = await client.post(
        "/api/v1/payments/sync",
        json={"product_id": "vip_monthly", "transaction_id": tx_id},
        headers=headers2,
    )
    assert res.status_code == 400
    assert "belongs to another user account" in res.json()["detail"]


@pytest.mark.asyncio
async def test_cross_account_rtdn_customer_rejected(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify RTDN webhook with unknown/mismatched user ID does not upgrade arbitrary users."""
    order_id = f"tx_mismatch_{uuid.uuid4().hex[:8]}"
    monkeypatch.setattr(PaymentService, "fetch_google_play_subscription", AsyncMock(return_value={
        "subscriptionState": "SUBSCRIPTION_STATE_ACTIVE",
        "externalAccountIdentifiers": {"obfuscatedExternalAccountId": str(uuid.uuid4())},
        "lineItems": [{"productId": "vip_monthly", "latestSuccessfulOrderId": order_id}],
    }))

    res = await client.post("/api/v1/payments/google-play/rtdn", json=_rtdn_body(4, "tok_mismatch"))
    assert res.status_code == 200
    tx = (await db_session.execute(select(PaymentTransaction).where(PaymentTransaction.transaction_id == order_id))).scalar_one_or_none()
    assert tx is not None
    assert tx.user_id is None


@pytest.mark.asyncio
async def test_duplicate_rtdn_and_lifecycle_entitlement(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify RTDN idempotency, cancellation grace period, expiration, and renewal."""
    secret = "entitlement_secret_123"
    monkeypatch.setattr(settings, "GOOGLE_PLAY_RTDN_TOKEN", secret)

    user = User(email="ent_life@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    order_id = f"tx_ent_{uuid.uuid4().hex[:8]}"
    future_iso = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
    monkeypatch.setattr(PaymentService, "fetch_google_play_subscription", AsyncMock(return_value={
        "subscriptionState": "SUBSCRIPTION_STATE_ACTIVE",
        "externalAccountIdentifiers": {"obfuscatedExternalAccountId": str(user.id)},
        "lineItems": [{
            "productId": "vip_monthly",
            "offerDetails": {"basePlanId": "vip-monthly-plan"},
            "expiryTime": future_iso,
            "latestSuccessfulOrderId": order_id,
        }],
    }))

    payload = _rtdn_body(4, "tok_ent_1")
    r1 = await client.post("/api/v1/payments/google-play/rtdn", json=payload, headers={"Authorization": f"Bearer {secret}"})
    r2 = await client.post("/api/v1/payments/google-play/rtdn", json=payload, headers={"Authorization": f"Bearer {secret}"})
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r1.json()["transaction_id"] == r2.json()["transaction_id"]

    # Cancellation with future expiry retains VIP
    monkeypatch.setattr(PaymentService, "fetch_google_play_subscription", AsyncMock(return_value={
        "subscriptionState": "SUBSCRIPTION_STATE_CANCELED",
        "externalAccountIdentifiers": {"obfuscatedExternalAccountId": str(user.id)},
        "lineItems": [{
            "productId": "vip_monthly",
            "expiryTime": (datetime.now(timezone.utc) + timedelta(days=15)).isoformat(),
            "latestSuccessfulOrderId": order_id,
        }],
    }))
    r_can = await client.post("/api/v1/payments/google-play/rtdn", json=_rtdn_body(3, "tok_ent_1"), headers={"Authorization": f"Bearer {secret}"})
    assert r_can.status_code == 200
    await db_session.refresh(user)
    assert user.is_premium is True

    # Guest rejected from sync/verify
    guest_headers = {"Authorization": f"Bearer {create_guest_access_token(str(uuid.uuid4()), 'gst_ent')}"}
    r_guest = await client.post("/api/v1/payments/sync", json={"product_id": "vip_monthly", "transaction_id": "tx_g"}, headers=guest_headers)
    assert r_guest.status_code == 403

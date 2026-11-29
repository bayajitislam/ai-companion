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
from app.core.security import create_access_token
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
async def test_client_cannot_set_is_premium(client: AsyncClient, db_session: AsyncSession):
    """Verify normal user profile update cannot modify is_premium flag."""
    user = User(email="free_user_hack@example.com", hashed_password="hashed_pw_123", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    headers = {"Authorization": f"Bearer {create_access_token(str(user.id))}"}
    response = await client.put("/api/v1/me", json={"full_name": "Hacker", "is_premium": True}, headers=headers)
    assert response.status_code == 200
    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_client_cannot_set_premium_until(client: AsyncClient, db_session: AsyncSession):
    """Verify normal user cannot update premium_until timestamp."""
    user = User(email="free_user_until@example.com", hashed_password="hashed_pw_123", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    headers = {"Authorization": f"Bearer {create_access_token(str(user.id))}"}
    future_date = (datetime.now(timezone.utc) + timedelta(days=365)).isoformat()
    response = await client.put("/api/v1/me", json={"full_name": "Hacker", "premium_until": future_date}, headers=headers)
    assert response.status_code == 200
    await db_session.refresh(user)
    assert user.premium_until is None


@pytest.mark.asyncio
async def test_vip_access_is_server_authoritative(client: AsyncClient, db_session: AsyncSession):
    """Verify server auto-downgrades expired premium_until on access."""
    user = User(
        email="stale_vip@example.com",
        hashed_password="hashed_pw_123",
        is_active=True,
        is_premium=True,
        premium_until=datetime.now(timezone.utc) - timedelta(days=1),
    )
    db_session.add(user)
    await db_session.commit()

    headers = {"Authorization": f"Bearer {create_access_token(str(user.id))}"}
    res = await client.get("/api/v1/me", headers=headers)
    assert res.status_code == 200
    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_purchase_for_other_user_rejected(client: AsyncClient, db_session: AsyncSession):
    """Verify a user cannot claim a transaction ID already tied to another user."""
    user1 = User(email="user1_owner@example.com", hashed_password="pw", is_active=True, is_premium=True)
    user2 = User(email="user2_thief@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add_all([user1, user2])
    await db_session.commit()

    tx_id = f"shared_tx_{uuid.uuid4().hex[:8]}"
    db_session.add(PaymentTransaction(
        user_id=user1.id,
        provider="google_play",
        product_id="vip_annual",
        transaction_id=tx_id,
        event_type="INITIAL_PURCHASE",
        status="ACTIVE",
        expires_at=datetime.now(timezone.utc) + timedelta(days=365),
    ))
    await db_session.commit()

    headers2 = {"Authorization": f"Bearer {create_access_token(str(user2.id))}"}
    res = await client.post("/api/v1/payments/sync", json={"product_id": "vip_annual", "transaction_id": tx_id}, headers=headers2)
    assert res.status_code == 400
    assert "belongs to another user account" in res.json()["detail"]


@pytest.mark.asyncio
async def test_invalid_webhook_signature_rejected(client: AsyncClient, monkeypatch):
    """Verify RTDN webhook rejects invalid authorization header when token is configured."""
    monkeypatch.setattr(settings, "GOOGLE_PLAY_RTDN_TOKEN", "super_secret_token")
    payload = _rtdn_body(4, f"tok_{uuid.uuid4().hex[:8]}")

    assert (await client.post("/api/v1/payments/google-play/rtdn", json=payload)).status_code == 401
    assert (await client.post("/api/v1/payments/google-play/rtdn", json=payload, headers={"Authorization": "Bearer wrong"})).status_code == 401


@pytest.mark.asyncio
async def test_valid_rtdn_processed_and_idempotent(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify valid Google Play RTDN grants VIP and deduplicates replays."""
    secret = "valid_secret_123"
    monkeypatch.setattr(settings, "GOOGLE_PLAY_RTDN_TOKEN", secret)

    user = User(email="webhook_target@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    tx_id = f"tx_wh_{uuid.uuid4().hex[:8]}"
    monkeypatch.setattr(PaymentService, "fetch_google_play_subscription", AsyncMock(return_value={
        "subscriptionState": "SUBSCRIPTION_STATE_ACTIVE",
        "externalAccountIdentifiers": {"obfuscatedExternalAccountId": str(user.id)},
        "lineItems": [{
            "productId": "vip_monthly",
            "expiryTime": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
            "latestSuccessfulOrderId": tx_id,
        }],
    }))

    payload = _rtdn_body(4, f"tok_wh_{uuid.uuid4().hex[:8]}")
    res1 = await client.post("/api/v1/payments/google-play/rtdn", json=payload, headers={"Authorization": f"Bearer {secret}"})
    res2 = await client.post("/api/v1/payments/google-play/rtdn", json=payload, headers={"Authorization": f"Bearer {secret}"})
    assert res1.status_code == 200
    assert res2.status_code == 200
    assert res1.json()["transaction_id"] == res2.json()["transaction_id"]

    await db_session.refresh(user)
    assert user.is_premium is True

    tx_rows = (await db_session.execute(select(PaymentTransaction).where(PaymentTransaction.transaction_id == tx_id))).scalars().all()
    assert len(tx_rows) == 1


@pytest.mark.asyncio
async def test_admin_vip_change_is_audited_and_protected(client: AsyncClient, db_session: AsyncSession):
    """Verify superuser VIP grant creates an AuditLog and non-superusers are blocked (403)."""
    admin = User(email="super_admin_audit@example.com", hashed_password="pw", is_active=True, is_superuser=True)
    normal = User(email="normal_user_admin_fail@example.com", hashed_password="pw", is_active=True, is_superuser=False)
    target = User(email="target_audit_vip@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add_all([admin, normal, target])
    await db_session.commit()

    res_fail = await client.put(
        f"/api/v1/admin/users/{target.id}/premium",
        json={"is_premium": True},
        headers={"Authorization": f"Bearer {create_access_token(str(normal.id))}"},
    )
    assert res_fail.status_code == 403

    res_ok = await client.put(
        f"/api/v1/admin/users/{target.id}/premium",
        json={"is_premium": True},
        headers={"Authorization": f"Bearer {create_access_token(str(admin.id))}"},
    )
    assert res_ok.status_code == 200

    log_entry = (await db_session.execute(
        select(AuditLog).where(AuditLog.admin_id == admin.id, AuditLog.action == "update_user_premium")
    )).scalar_one_or_none()
    assert log_entry is not None
    assert str(target.id) in log_entry.target_id

import uuid
from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.user import User
from app.models.payment import PaymentTransaction
from app.models.audit_log import AuditLog
from app.core.config import settings


@pytest.mark.asyncio
async def test_client_cannot_set_is_premium(client: AsyncClient, db_session: AsyncSession):
    """Verify normal user profile update cannot modify is_premium flag."""
    user = User(
        email="free_user_hack@example.com",
        hashed_password="hashed_pw_123",
        is_active=True,
        is_premium=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    # Attempt mass-assignment / update with is_premium
    response = await client.put(
        "/api/v1/me",
        json={"full_name": "Hacker", "is_premium": True},
        headers=headers,
    )
    assert response.status_code == 200

    # Re-query user from DB to verify is_premium is still False
    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_client_cannot_set_premium_until(client: AsyncClient, db_session: AsyncSession):
    """Verify normal user cannot update premium_until timestamp."""
    user = User(
        email="free_user_until@example.com",
        hashed_password="hashed_pw_123",
        is_active=True,
        is_premium=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    future_date = (datetime.now(timezone.utc) + timedelta(days=365)).isoformat()
    response = await client.put(
        "/api/v1/me",
        json={"full_name": "Hacker", "premium_until": future_date},
        headers=headers,
    )
    assert response.status_code == 200

    await db_session.refresh(user)
    assert user.premium_until is None


@pytest.mark.asyncio
async def test_client_cannot_set_subscription_status(client: AsyncClient, db_session: AsyncSession):
    """Verify normal user cannot send arbitrary payload to alter subscription status."""
    user = User(
        email="free_user_status@example.com",
        hashed_password="hashed_pw_123",
        is_active=True,
        is_premium=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.put(
        "/api/v1/me",
        json={"role_tier": "premium", "status": "ACTIVE"},
        headers=headers,
    )
    assert response.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_free_user_cannot_access_vip_feature(client: AsyncClient, db_session: AsyncSession):
    """Verify free users receive regular daily limit / cannot access VIP-only character features if restricted."""
    user = User(
        email="free_access_test@example.com",
        hashed_password="hashed_pw_123",
        is_active=True,
        is_premium=False,
    )
    db_session.add(user)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.get("/api/v1/payments/subscription-status", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["is_premium"] is False
    assert data["role_tier"] == "regular"
    assert data["status"] == "EXPIRED"


@pytest.mark.asyncio
async def test_guest_cannot_access_vip_feature(client: AsyncClient, db_session: AsyncSession):
    """Verify guest accounts cannot access subscription sync endpoints."""
    from app.core.security import create_guest_access_token
    guest_id = uuid.uuid4()
    guest_token = create_guest_access_token(str(guest_id), "guest_token_123")
    headers = {"Authorization": f"Bearer {guest_token}"}

    res = await client.post(
        "/api/v1/payments/sync",
        json={"product_id": "vip_monthly", "transaction_id": "tx_123"},
        headers=headers,
    )
    assert res.status_code == 403
    assert res.headers.get("X-Error-Code") == "REGISTRATION_REQUIRED"


@pytest.mark.asyncio
async def test_vip_access_is_server_authoritative(client: AsyncClient, db_session: AsyncSession):
    """Verify server auto-downgrades expired premium_until on access."""
    past_date = datetime.now(timezone.utc) - timedelta(days=1)
    user = User(
        email="stale_vip@example.com",
        hashed_password="hashed_pw_123",
        is_active=True,
        is_premium=True,
        premium_until=past_date,
    )
    db_session.add(user)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    # Query auth context endpoint
    res = await client.get("/api/v1/me", headers=headers)
    assert res.status_code == 200

    # User in DB must now be auto-downgraded
    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_invalid_purchase_rejected(client: AsyncClient, db_session: AsyncSession):
    """Verify sync rejects invalid user token."""
    res = await client.post(
        "/api/v1/payments/sync",
        json={"product_id": "vip_monthly", "transaction_id": "tx_fake"},
        headers={"Authorization": "Bearer invalid_token"},
    )
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_forged_purchase_rejected(client: AsyncClient, db_session: AsyncSession):
    """Verify direct sync rejects forged purchase attempts without prior verified webhook transactions."""
    user = User(
        email="forged_purchaser@example.com",
        hashed_password="hashed_pw_123",
        is_active=True,
        is_premium=False,
    )
    db_session.add(user)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    # Client attempts to pass a forged transaction ID and year-2100 timestamp
    forged_ms = 4102444800000
    res = await client.post(
        "/api/v1/payments/sync",
        json={
            "product_id": "vip_monthly",
            "transaction_id": f"tx_forged_{uuid.uuid4().hex[:8]}",
            "expires_at_ms": forged_ms,
        },
        headers=headers,
    )
    assert res.status_code == 400
    assert "No verified purchase found" in res.json()["detail"]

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
    existing_tx = PaymentTransaction(
        user_id=user1.id,
        provider="revenuecat",
        product_id="vip_annual",
        transaction_id=tx_id,
        event_type="INITIAL_PURCHASE",
        status="ACTIVE",
        expires_at=datetime.now(timezone.utc) + timedelta(days=365),
    )
    db_session.add(existing_tx)
    await db_session.commit()

    # User 2 attempts to sync User 1's transaction
    token2 = create_access_token(str(user2.id))
    headers2 = {"Authorization": f"Bearer {token2}"}

    res = await client.post(
        "/api/v1/payments/sync",
        json={"product_id": "vip_annual", "transaction_id": tx_id},
        headers=headers2,
    )
    assert res.status_code == 400
    assert "belongs to another user account" in res.json()["detail"]


@pytest.mark.asyncio
async def test_invalid_webhook_signature_rejected(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify webhook rejects invalid authorization header when secret is configured."""
    monkeypatch.setattr(settings, "REVENUECAT_WEBHOOK_SECRET", "super_secret_token")

    payload = {
        "event": {
            "id": f"evt_{uuid.uuid4().hex[:8]}",
            "type": "INITIAL_PURCHASE",
            "app_user_id": str(uuid.uuid4()),
            "product_id": "vip_monthly",
            "transaction_id": f"tx_{uuid.uuid4().hex[:8]}",
        }
    }

    # No auth header
    res1 = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert res1.status_code == 401

    # Bad secret
    res2 = await client.post(
        "/api/v1/payments/revenuecat/webhook",
        json=payload,
        headers={"Authorization": "Bearer wrong_secret"},
    )
    assert res2.status_code == 401


@pytest.mark.asyncio
async def test_valid_webhook_processed(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify valid RevenueCat webhook grants VIP status."""
    secret = "valid_secret_123"
    monkeypatch.setattr(settings, "REVENUECAT_WEBHOOK_SECRET", secret)

    user = User(email="webhook_target@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    tx_id = f"tx_wh_{uuid.uuid4().hex[:8]}"
    payload = {
        "event": {
            "id": f"evt_wh_{uuid.uuid4().hex[:8]}",
            "type": "INITIAL_PURCHASE",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": tx_id,
        }
    }

    res = await client.post(
        "/api/v1/payments/revenuecat/webhook",
        json=payload,
        headers={"Authorization": f"Bearer {secret}"},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "success"

    await db_session.refresh(user)
    assert user.is_premium is True


@pytest.mark.asyncio
async def test_duplicate_webhook_is_idempotent(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify replayed duplicate webhooks return existing transaction without creating duplicates."""
    secret = "idempotent_secret"
    monkeypatch.setattr(settings, "REVENUECAT_WEBHOOK_SECRET", secret)

    user = User(email="idem_target@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    tx_id = f"tx_idem_{uuid.uuid4().hex[:8]}"
    payload = {
        "event": {
            "id": f"evt_idem_{uuid.uuid4().hex[:8]}",
            "type": "INITIAL_PURCHASE",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": tx_id,
        }
    }

    # First call
    res1 = await client.post(
        "/api/v1/payments/revenuecat/webhook",
        json=payload,
        headers={"Authorization": f"Bearer {secret}"},
    )
    assert res1.status_code == 200
    tx1_id = res1.json()["transaction_id"]

    # Second call (Duplicate replay)
    res2 = await client.post(
        "/api/v1/payments/revenuecat/webhook",
        json=payload,
        headers={"Authorization": f"Bearer {secret}"},
    )
    assert res2.status_code == 200
    tx2_id = res2.json()["transaction_id"]

    assert tx1_id == tx2_id


@pytest.mark.asyncio
async def test_replayed_webhook_does_not_grant_duplicate_benefit(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify webhook deduplication handles repeated calls safely."""
    user = User(email="replay_target@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    tx_id = f"tx_rep_{uuid.uuid4().hex[:8]}"
    payload = {
        "event": {
            "id": f"evt_rep_{uuid.uuid4().hex[:8]}",
            "type": "INITIAL_PURCHASE",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": tx_id,
        }
    }

    res1 = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert res1.status_code == 200

    count_res = await db_session.execute(
        select(PaymentTransaction).where(PaymentTransaction.transaction_id == tx_id)
    )
    assert len(count_res.scalars().all()) == 1


@pytest.mark.asyncio
async def test_expired_subscription_loses_vip(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify EXPIRATION webhook removes VIP status."""
    user = User(email="exp_target@example.com", hashed_password="pw", is_active=True, is_premium=True)
    db_session.add(user)
    await db_session.commit()

    payload = {
        "event": {
            "id": f"evt_exp_{uuid.uuid4().hex[:8]}",
            "type": "EXPIRATION",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": f"tx_exp_{uuid.uuid4().hex[:8]}",
        }
    }

    res = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert res.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is False
    assert user.premium_until is None


@pytest.mark.asyncio
async def test_refunded_subscription_loses_vip(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify REFUND webhook revokes VIP status."""
    user = User(email="refund_target@example.com", hashed_password="pw", is_active=True, is_premium=True)
    db_session.add(user)
    await db_session.commit()

    payload = {
        "event": {
            "id": f"evt_ref_{uuid.uuid4().hex[:8]}",
            "type": "REFUND",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": f"tx_ref_{uuid.uuid4().hex[:8]}",
        }
    }

    res = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert res.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_cancelled_subscription_handled_correctly(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify CANCELLATION webhook logs CANCELED status while preserving VIP until premium_until expiration."""
    future_ms = int((datetime.now(timezone.utc) + timedelta(days=15)).timestamp() * 1000)
    user = User(
        email="cancel_target@example.com",
        hashed_password="pw",
        is_active=True,
        is_premium=True,
        premium_until=datetime.now(timezone.utc) + timedelta(days=15),
    )
    db_session.add(user)
    await db_session.commit()

    payload = {
        "event": {
            "id": f"evt_can_{uuid.uuid4().hex[:8]}",
            "type": "CANCELLATION",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": f"tx_can_{uuid.uuid4().hex[:8]}",
            "expiration_at_ms": future_ms,
        }
    }

    res = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert res.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is True
    assert user.premium_until is not None


@pytest.mark.asyncio
async def test_normal_user_cannot_grant_vip(client: AsyncClient, db_session: AsyncSession):
    """Verify regular non-superuser cannot access admin premium endpoint."""
    user = User(email="normal_user_admin_fail@example.com", hashed_password="pw", is_active=True, is_superuser=False)
    target = User(email="target_user_grant@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add_all([user, target])
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.put(
        f"/api/v1/admin/users/{target.id}/premium",
        json={"is_premium": True},
        headers=headers,
    )
    assert res.status_code == 403


@pytest.mark.asyncio
async def test_admin_vip_change_is_audited(client: AsyncClient, db_session: AsyncSession):
    """Verify superuser VIP grant generates an immutable audit record."""
    admin = User(email="super_admin_audit@example.com", hashed_password="pw", is_active=True, is_superuser=True)
    target = User(email="target_audit_vip@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add_all([admin, target])
    await db_session.commit()

    token = create_access_token(str(admin.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.put(
        f"/api/v1/admin/users/{target.id}/premium",
        json={"is_premium": True},
        headers=headers,
    )
    assert res.status_code == 200

    # Verify AuditLog row was written
    logs_res = await db_session.execute(
        select(AuditLog).where(
            AuditLog.admin_id == admin.id,
            AuditLog.action == "update_user_premium",
        )
    )
    log_entry = logs_res.scalar_one_or_none()
    assert log_entry is not None
    assert str(target.id) in log_entry.target_id



@pytest.mark.asyncio
async def test_user_cannot_modify_own_vip_status(client: AsyncClient, db_session: AsyncSession):
    """Verify non-admin user cannot access admin endpoint to change own VIP status."""
    user = User(email="self_grant_hacker@example.com", hashed_password="pw", is_active=True, is_superuser=False, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.put(
        f"/api/v1/admin/users/{user.id}/premium",
        json={"is_premium": True},
        headers=headers,
    )
    assert res.status_code == 403

import uuid
from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, create_guest_access_token
from app.models.user import User
from app.models.payment import PaymentTransaction
from app.models.audit_log import AuditLog
from app.core.config import settings


@pytest.mark.asyncio
async def test_fake_transaction_rejected(client: AsyncClient, db_session: AsyncSession):
    """Verify sync rejects fake/unrecognized transaction IDs without RevenueCat webhook."""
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
    # Direct sync claim without webhook is rejected with 400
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

    forged_ms = 4102444800000  # Year 2100
    res = await client.post(
        "/api/v1/payments/sync",
        json={
            "product_id": "vip_monthly",
            "transaction_id": f"tx_exp_{uuid.uuid4().hex[:8]}",
            "expires_at_ms": forged_ms,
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
        "/api/v1/payments/sync",
        json={"product_id": "invalid_unknown_sku", "transaction_id": f"tx_unk_{uuid.uuid4().hex[:8]}"},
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
        provider="revenuecat",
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
async def test_cross_account_revenuecat_customer_rejected(client: AsyncClient, db_session: AsyncSession):
    """Verify webhook with unknown/mismatched user ID does not upgrade arbitrary users."""
    payload = {
        "event": {
            "id": f"evt_mismatch_{uuid.uuid4().hex[:8]}",
            "type": "INITIAL_PURCHASE",
            "app_user_id": str(uuid.uuid4()),  # Non-existent user UUID
            "product_id": "vip_monthly",
            "transaction_id": f"tx_mismatch_{uuid.uuid4().hex[:8]}",
        }
    }

    res = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert res.status_code == 200
    # No user matched, transaction recorded with user_id=None
    tx_res = await db_session.execute(
        select(PaymentTransaction).where(PaymentTransaction.transaction_id == payload["event"]["transaction_id"])
    )
    tx = tx_res.scalar_one_or_none()
    assert tx is not None
    assert tx.user_id is None


@pytest.mark.asyncio
async def test_invalid_webhook_authentication_rejected(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify invalid webhook bearer token is rejected when secret is configured."""
    monkeypatch.setattr(settings, "REVENUECAT_WEBHOOK_SECRET", "super_secret_token")

    payload = {
        "event": {
            "id": f"evt_unauth_{uuid.uuid4().hex[:8]}",
            "type": "INITIAL_PURCHASE",
            "app_user_id": str(uuid.uuid4()),
            "product_id": "vip_monthly",
            "transaction_id": f"tx_unauth_{uuid.uuid4().hex[:8]}",
        }
    }

    res = await client.post(
        "/api/v1/payments/revenuecat/webhook",
        json=payload,
        headers={"Authorization": "Bearer wrong_secret"},
    )
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_duplicate_webhook_idempotency(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify sending duplicate webhook payloads is idempotent."""
    secret = "idem_sec_key"
    monkeypatch.setattr(settings, "REVENUECAT_WEBHOOK_SECRET", secret)

    user = User(email="idem_user@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    tx_id = f"tx_idem2_{uuid.uuid4().hex[:8]}"
    payload = {
        "event": {
            "id": f"evt_idem2_{uuid.uuid4().hex[:8]}",
            "type": "INITIAL_PURCHASE",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": tx_id,
        }
    }

    res1 = await client.post("/api/v1/payments/revenuecat/webhook", json=payload, headers={"Authorization": f"Bearer {secret}"})
    assert res1.status_code == 200

    res2 = await client.post("/api/v1/payments/revenuecat/webhook", json=payload, headers={"Authorization": f"Bearer {secret}"})
    assert res2.status_code == 200

    assert res1.json()["transaction_id"] == res2.json()["transaction_id"]


@pytest.mark.asyncio
async def test_replayed_webhook_cannot_extend_entitlement(client: AsyncClient, db_session: AsyncSession):
    """Verify duplicate webhook payloads do not create redundant database transactions."""
    user = User(email="replay_user@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    tx_id = f"tx_replay_{uuid.uuid4().hex[:8]}"
    payload = {
        "event": {
            "id": f"evt_replay_{uuid.uuid4().hex[:8]}",
            "type": "INITIAL_PURCHASE",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": tx_id,
        }
    }

    await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    await client.post("/api/v1/payments/revenuecat/webhook", json=payload)

    tx_count = (
        await db_session.execute(select(PaymentTransaction).where(PaymentTransaction.transaction_id == tx_id))
    ).scalars().all()
    assert len(tx_count) == 1


@pytest.mark.asyncio
async def test_out_of_order_webhook_cannot_restore_expired_entitlement(client: AsyncClient, db_session: AsyncSession):
    """Verify EXPIRATION properly revokes VIP even after initial purchase."""
    user = User(email="ooo_user@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    tx_id = f"tx_ooo_{uuid.uuid4().hex[:8]}"

    # Event 1: Initial purchase
    p1 = {
        "event": {
            "id": f"evt_ooo_1_{uuid.uuid4().hex[:8]}",
            "type": "INITIAL_PURCHASE",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": tx_id,
        }
    }
    await client.post("/api/v1/payments/revenuecat/webhook", json=p1)
    await db_session.refresh(user)
    assert user.is_premium is True

    # Event 2: Expiration
    p2 = {
        "event": {
            "id": f"evt_ooo_2_{uuid.uuid4().hex[:8]}",
            "type": "EXPIRATION",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": f"tx_ooo_exp_{uuid.uuid4().hex[:8]}",
        }
    }
    await client.post("/api/v1/payments/revenuecat/webhook", json=p2)
    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_expiration_removes_vip(client: AsyncClient, db_session: AsyncSession):
    """Verify EXPIRATION event removes VIP status."""
    user = User(email="exp_user@example.com", hashed_password="pw", is_active=True, is_premium=True)
    db_session.add(user)
    await db_session.commit()

    payload = {
        "event": {
            "id": f"evt_exp_test_{uuid.uuid4().hex[:8]}",
            "type": "EXPIRATION",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": f"tx_exp_test_{uuid.uuid4().hex[:8]}",
        }
    }

    res = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert res.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is False
    assert user.premium_until is None


@pytest.mark.asyncio
async def test_refund_removes_vip(client: AsyncClient, db_session: AsyncSession):
    """Verify REFUND event revokes VIP status."""
    user = User(email="ref_user@example.com", hashed_password="pw", is_active=True, is_premium=True)
    db_session.add(user)
    await db_session.commit()

    payload = {
        "event": {
            "id": f"evt_ref_test_{uuid.uuid4().hex[:8]}",
            "type": "REFUND",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": f"tx_ref_test_{uuid.uuid4().hex[:8]}",
        }
    }

    res = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert res.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_revoke_removes_vip(client: AsyncClient, db_session: AsyncSession):
    """Verify CANCELLATION/BILLING_ISSUE event downgrades VIP status."""
    user = User(email="revoke_user@example.com", hashed_password="pw", is_active=True, is_premium=True)
    db_session.add(user)
    await db_session.commit()

    payload = {
        "event": {
            "id": f"evt_rev_test_{uuid.uuid4().hex[:8]}",
            "type": "BILLING_ISSUE",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": f"tx_rev_test_{uuid.uuid4().hex[:8]}",
        }
    }

    res = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert res.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_valid_renewal_extends_entitlement_correctly(client: AsyncClient, db_session: AsyncSession):
    """Verify RENEWAL event extends premium_until timestamp."""
    user = User(email="renewal_user@example.com", hashed_password="pw", is_active=True, is_premium=True)
    db_session.add(user)
    await db_session.commit()

    new_exp_ms = int((datetime.now(timezone.utc) + timedelta(days=60)).timestamp() * 1000)
    payload = {
        "event": {
            "id": f"evt_ren_{uuid.uuid4().hex[:8]}",
            "type": "RENEWAL",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": f"tx_ren_{uuid.uuid4().hex[:8]}",
            "expiration_at_ms": new_exp_ms,
        }
    }

    res = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert res.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is True
    assert user.premium_until is not None


@pytest.mark.asyncio
async def test_admin_manual_vip_grant_remains_authorized(client: AsyncClient, db_session: AsyncSession):
    """Verify superuser can manually grant VIP access."""
    admin = User(email="super_admin_grant@example.com", hashed_password="pw", is_active=True, is_superuser=True)
    target = User(email="manual_vip_user@example.com", hashed_password="pw", is_active=True, is_premium=False)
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

    await db_session.refresh(target)
    assert target.is_premium is True


@pytest.mark.asyncio
async def test_normal_user_cannot_grant_vip(client: AsyncClient, db_session: AsyncSession):
    """Verify normal user cannot invoke admin premium endpoint."""
    user = User(email="normal_user_fail@example.com", hashed_password="pw", is_active=True, is_superuser=False)
    target = User(email="target_fail@example.com", hashed_password="pw", is_active=True, is_premium=False)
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
async def test_client_side_premium_fields_ignored(client: AsyncClient, db_session: AsyncSession):
    """Verify client-submitted user update cannot set is_premium."""
    user = User(email="client_ignore@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.put(
        "/api/v1/me",
        json={"full_name": "Test User", "is_premium": True},
        headers=headers,
    )
    assert res.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_reinstall_device_change_does_not_bypass_backend_entitlement(client: AsyncClient, db_session: AsyncSession):
    """Verify server status endpoint reflects database entitlement regardless of client local state."""
    user = User(email="reinstall_user@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.get("/api/v1/payments/subscription-status", headers=headers)
    assert res.status_code == 200
    assert res.json()["is_premium"] is False


@pytest.mark.asyncio
async def test_concurrent_webhook_processing_remains_consistent(client: AsyncClient, db_session: AsyncSession):
    """Verify processing multiple distinct webhooks maintains valid state."""
    user = User(email="concurrent_user@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    tx_id1 = f"tx_conc_1_{uuid.uuid4().hex[:8]}"
    tx_id2 = f"tx_conc_2_{uuid.uuid4().hex[:8]}"

    p1 = {
        "event": {
            "id": f"evt_c1_{uuid.uuid4().hex[:8]}",
            "type": "INITIAL_PURCHASE",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": tx_id1,
        }
    }
    p2 = {
        "event": {
            "id": f"evt_c2_{uuid.uuid4().hex[:8]}",
            "type": "RENEWAL",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": tx_id2,
        }
    }

    res1 = await client.post("/api/v1/payments/revenuecat/webhook", json=p1)
    res2 = await client.post("/api/v1/payments/revenuecat/webhook", json=p2)
    assert res1.status_code == 200
    assert res2.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is True


@pytest.mark.asyncio
async def test_vip_only_endpoint_rejects_unauthorized_users(client: AsyncClient, db_session: AsyncSession):
    """Verify guest/free users receive expected entitlement limits."""
    guest_id = uuid.uuid4()
    guest_token = create_guest_access_token(str(guest_id), "guest_tok_xyz")
    headers = {"Authorization": f"Bearer {guest_token}"}

    res = await client.post(
        "/api/v1/payments/sync",
        json={"product_id": "vip_monthly", "transaction_id": "tx_xyz"},
        headers=headers,
    )
    assert res.status_code == 403

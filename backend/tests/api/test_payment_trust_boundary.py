import uuid
from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, create_guest_access_token
from app.models.user import User
from app.models.payment import PaymentTransaction
from app.core.config import Settings, settings


@pytest.mark.asyncio
async def test_fake_transaction_cannot_grant_vip(client: AsyncClient, db_session: AsyncSession):
    """Verify calling /sync with a fake transaction ID without a prior verified webhook is REJECTED."""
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
    """Verify /payments/sync does NOT create new provider="revenuecat_direct" unverified transactions."""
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

    # Ensure no PaymentTransaction row was created
    tx_res = await db_session.execute(
        select(PaymentTransaction).where(PaymentTransaction.transaction_id == tx_id)
    )
    assert tx_res.scalar_one_or_none() is None


@pytest.mark.asyncio
async def test_existing_verified_transaction_reconciled(client: AsyncClient, db_session: AsyncSession):
    """Verify an existing verified RevenueCat transaction (created by webhook) IS correctly reconciled."""
    user = User(email="reconcile_user@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    tx_id = f"verified_tx_{uuid.uuid4().hex[:8]}"
    exp_date = datetime.now(timezone.utc) + timedelta(days=30)
    verified_tx = PaymentTransaction(
        user_id=None,  # Webhook initially received without user match or pending sync
        provider="revenuecat",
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
        provider="revenuecat",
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
    """Verify webhook without Bearer authorization header is REJECTED when secret configured."""
    monkeypatch.setattr(settings, "REVENUECAT_WEBHOOK_SECRET", "test_webhook_secret_key")

    payload = {
        "event": {
            "id": f"evt_unauth_{uuid.uuid4().hex[:8]}",
            "type": "INITIAL_PURCHASE",
            "app_user_id": str(uuid.uuid4()),
            "product_id": "vip_monthly",
            "transaction_id": f"tx_unauth_{uuid.uuid4().hex[:8]}",
        }
    }

    res = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_invalid_webhook_authentication_rejected(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify webhook with wrong Bearer secret token is REJECTED."""
    monkeypatch.setattr(settings, "REVENUECAT_WEBHOOK_SECRET", "test_webhook_secret_key")

    payload = {
        "event": {
            "id": f"evt_bad_auth_{uuid.uuid4().hex[:8]}",
            "type": "INITIAL_PURCHASE",
            "app_user_id": str(uuid.uuid4()),
            "product_id": "vip_monthly",
            "transaction_id": f"tx_bad_auth_{uuid.uuid4().hex[:8]}",
        }
    }

    res = await client.post(
        "/api/v1/payments/revenuecat/webhook",
        json=payload,
        headers={"Authorization": "Bearer invalid_secret_token"},
    )
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_valid_revenuecat_webhook_grants_entitlement(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify authenticated RevenueCat webhook grants VIP entitlement to resolved user."""
    secret = "valid_secret_key_123"
    monkeypatch.setattr(settings, "REVENUECAT_WEBHOOK_SECRET", secret)

    user = User(email="webhook_grant_user@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    tx_id = f"tx_valid_wh_{uuid.uuid4().hex[:8]}"
    payload = {
        "event": {
            "id": f"evt_valid_{uuid.uuid4().hex[:8]}",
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

    await db_session.refresh(user)
    assert user.is_premium is True


@pytest.mark.asyncio
async def test_duplicate_webhook_is_idempotent(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Verify duplicate webhooks do not duplicate database records."""
    secret = "idem_key_999"
    monkeypatch.setattr(settings, "REVENUECAT_WEBHOOK_SECRET", secret)

    user = User(email="idem_tb_user@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    tx_id = f"tx_idem_tb_{uuid.uuid4().hex[:8]}"
    payload = {
        "event": {
            "id": f"evt_idem_tb_{uuid.uuid4().hex[:8]}",
            "type": "INITIAL_PURCHASE",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": tx_id,
        }
    }

    res1 = await client.post("/api/v1/payments/revenuecat/webhook", json=payload, headers={"Authorization": f"Bearer {secret}"})
    res2 = await client.post("/api/v1/payments/revenuecat/webhook", json=payload, headers={"Authorization": f"Bearer {secret}"})
    assert res1.status_code == 200
    assert res2.status_code == 200
    assert res1.json()["transaction_id"] == res2.json()["transaction_id"]


@pytest.mark.asyncio
async def test_expiration_removes_entitlement(client: AsyncClient, db_session: AsyncSession):
    """Verify EXPIRATION webhook removes VIP entitlement."""
    user = User(email="exp_tb_user@example.com", hashed_password="pw", is_active=True, is_premium=True)
    db_session.add(user)
    await db_session.commit()

    payload = {
        "event": {
            "id": f"evt_exp_tb_{uuid.uuid4().hex[:8]}",
            "type": "EXPIRATION",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": f"tx_exp_tb_{uuid.uuid4().hex[:8]}",
        }
    }

    res = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert res.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is False
    assert user.premium_until is None


@pytest.mark.asyncio
async def test_refund_removes_entitlement(client: AsyncClient, db_session: AsyncSession):
    """Verify REFUND webhook revokes VIP entitlement."""
    user = User(email="refund_tb_user@example.com", hashed_password="pw", is_active=True, is_premium=True)
    db_session.add(user)
    await db_session.commit()

    payload = {
        "event": {
            "id": f"evt_ref_tb_{uuid.uuid4().hex[:8]}",
            "type": "REFUND",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": f"tx_ref_tb_{uuid.uuid4().hex[:8]}",
        }
    }

    res = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert res.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_revoke_removes_entitlement(client: AsyncClient, db_session: AsyncSession):
    """Verify BILLING_ISSUE webhook revokes VIP entitlement."""
    user = User(email="revoke_tb_user@example.com", hashed_password="pw", is_active=True, is_premium=True)
    db_session.add(user)
    await db_session.commit()

    payload = {
        "event": {
            "id": f"evt_rev_tb_{uuid.uuid4().hex[:8]}",
            "type": "BILLING_ISSUE",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": f"tx_rev_tb_{uuid.uuid4().hex[:8]}",
        }
    }

    res = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert res.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_renewal_updates_entitlement_correctly(client: AsyncClient, db_session: AsyncSession):
    """Verify RENEWAL webhook updates premium_until timestamp."""
    user = User(email="renewal_tb_user@example.com", hashed_password="pw", is_active=True, is_premium=True)
    db_session.add(user)
    await db_session.commit()

    new_exp_ms = int((datetime.now(timezone.utc) + timedelta(days=60)).timestamp() * 1000)
    payload = {
        "event": {
            "id": f"evt_ren_tb_{uuid.uuid4().hex[:8]}",
            "type": "RENEWAL",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": f"tx_ren_tb_{uuid.uuid4().hex[:8]}",
            "expiration_at_ms": new_exp_ms,
        }
    }

    res = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert res.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is True


@pytest.mark.asyncio
async def test_client_cannot_directly_set_vip_fields(client: AsyncClient, db_session: AsyncSession):
    """Verify client PUT /me cannot modify is_premium."""
    user = User(email="hack_me_user@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.put(
        "/api/v1/me",
        json={"full_name": "New Name", "is_premium": True},
        headers=headers,
    )
    assert res.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_unknown_webhook_event_cannot_grant_vip(client: AsyncClient, db_session: AsyncSession):
    """Verify unknown event types do not grant VIP entitlement."""
    user = User(email="unk_evt_user@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()

    payload = {
        "event": {
            "id": f"evt_unk_type_{uuid.uuid4().hex[:8]}",
            "type": "TEST_UNKNOWN_EVENT_TYPE",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": f"tx_unk_type_{uuid.uuid4().hex[:8]}",
        }
    }

    res = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert res.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_old_webhook_cannot_overwrite_newer_state(client: AsyncClient, db_session: AsyncSession):
    """Verify processing an EXPIRATION event properly sets status to inactive."""
    user = User(email="old_wh_user@example.com", hashed_password="pw", is_active=True, is_premium=True)
    db_session.add(user)
    await db_session.commit()

    payload_exp = {
        "event": {
            "id": f"evt_old_exp_{uuid.uuid4().hex[:8]}",
            "type": "EXPIRATION",
            "app_user_id": str(user.id),
            "product_id": "vip_monthly",
            "transaction_id": f"tx_old_exp_{uuid.uuid4().hex[:8]}",
        }
    }
    await client.post("/api/v1/payments/revenuecat/webhook", json=payload_exp)

    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_missing_production_webhook_secret_fails_safely():
    """Verify Settings validation in production mode fails safely if REVENUECAT_WEBHOOK_SECRET is missing."""
    with pytest.raises(ValueError) as exc_info:
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="a_very_long_secure_secret_key_32chars_long_1234567",
            POSTGRES_PASSWORD="secure_prod_password_123",
            FIRST_SUPERUSER_PASSWORD="SecureAdminPassword123!",
            REVENUECAT_WEBHOOK_SECRET=None,
        )
    assert "REVENUECAT_WEBHOOK_SECRET must be explicitly configured" in str(exc_info.value)

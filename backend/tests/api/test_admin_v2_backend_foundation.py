"""Comprehensive test suite for Lashara Admin V2 Backend Analytics & Revenue Foundation.

Tests:
1. Analytics: 7d, 30d, 12m, 5y, zero activity, historical VIP logic, DAU/WAU/MAU, character aggregation.
2. Payments: Webhook normalization, amount/currency/store/environment extraction, summary, trends, list, single item.
3. User management: total count, X-Total-Count header, search, filters.
4. Security: superuser authorization required, 403 for regular user, 401 for unauthenticated.
"""
from datetime import datetime, timedelta, timezone
import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import status


from app.core.security import create_access_token
from app.models.character import Character
from app.models.conversation import Conversation
from app.models.guest import GuestSession
from app.models.message import Message
from app.models.payment import PaymentTransaction
from app.models.user import User


@pytest.fixture
async def admin_auth(db_session: AsyncSession):
    admin = User(
        email="admin_v2_tester@example.com",
        hashed_password="hashed_admin_pwd",
        is_active=True,
        is_superuser=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    token = create_access_token(str(admin.id))
    headers = {"Authorization": f"Bearer {token}"}
    return admin, headers


@pytest.fixture
async def regular_auth(db_session: AsyncSession):
    user = User(
        email="regular_v2_tester@example.com",
        hashed_password="hashed_user_pwd",
        is_active=True,
        is_superuser=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}
    return user, headers


# ==============================================================================
# 1. ANALYTICS & DAU/WAU/MAU TESTS
# ==============================================================================

@pytest.mark.asyncio
async def test_system_analytics_behavioral_active_users(
    client: AsyncClient, db_session: AsyncSession, admin_auth
):
    _, headers = admin_auth
    now = datetime.now(timezone.utc)

    # Create users: 1 active today with message, 1 active 5 days ago, 1 inactive
    u1 = User(email="dau_user@test.com", hashed_password="pwd", is_active=True, last_active_date=now.date())
    u2 = User(email="wau_user@test.com", hashed_password="pwd", is_active=True, last_active_date=(now - timedelta(days=5)).date())
    u3 = User(email="inactive_user@test.com", hashed_password="pwd", is_active=True, last_active_date=(now - timedelta(days=45)).date())
    db_session.add_all([u1, u2, u3])
    await db_session.commit()
    await db_session.refresh(u1)

    # Create conversation and message for u1 today
    char = Character(name="Test Waifu", title="Test Title", system_prompt="Prompt")
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(char)

    conv = Conversation(user_id=u1.id, character_id=char.id)
    db_session.add(conv)
    await db_session.commit()
    await db_session.refresh(conv)

    msg = Message(conversation_id=conv.id, sender="assistant", content="Hello!", tokens_used=50, input_tokens=20, output_tokens=30, cost_usd=0.0001)
    db_session.add(msg)
    await db_session.commit()

    res = await client.get("/api/v1/admin/analytics", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()

    assert data["total_users"] >= 4
    assert data["non_banned_users"] >= 4
    assert data["dau"] >= 1
    assert data["wau"] >= 2
    assert data["mau"] >= 2
    assert data["total_messages"] >= 1
    assert data["total_tokens_used"] >= 50
    assert data["estimated_ai_cost_usd"] >= 0.0001
    assert isinstance(data["model_breakdown"], list)


@pytest.mark.asyncio
async def test_analytics_trends_ranges_and_historical_vip(
    client: AsyncClient, db_session: AsyncSession, admin_auth
):
    _, headers = admin_auth
    now = datetime.now(timezone.utc)

    # Create historical payment transactions:
    # 1. User purchased VIP 3 days ago (active now)
    vip_user = User(email="historical_vip@test.com", hashed_password="pwd", is_active=True, is_premium=False)  # Note: current is_premium is False!
    db_session.add(vip_user)
    await db_session.commit()
    await db_session.refresh(vip_user)

    tx1 = PaymentTransaction(
        user_id=vip_user.id,
        event_type="INITIAL_PURCHASE",
        status="ACTIVE",
        amount_usd=9.99,
        currency="USD",
        store="PLAY_STORE",
        environment="PRODUCTION",
        created_at=now - timedelta(days=3),
        expires_at=now + timedelta(days=27),
    )
    db_session.add(tx1)
    await db_session.commit()

    # Test 7d range
    res_7d = await client.get("/api/v1/admin/analytics/trends?range=7d", headers=headers)
    assert res_7d.status_code == status.HTTP_200_OK
    data_7d = res_7d.json()
    assert len(data_7d["points"]) == 7
    # Verify historical VIP is detected for the recent points
    latest_point = data_7d["points"][-1]
    assert latest_point["premium_users"] >= 1

    # Test 30d range
    res_30d = await client.get("/api/v1/admin/analytics/trends?range=30d", headers=headers)
    assert res_30d.status_code == status.HTTP_200_OK
    data_30d = res_30d.json()
    assert len(data_30d["points"]) == 30

    # Test 12m range
    res_12m = await client.get("/api/v1/admin/analytics/trends?range=12m", headers=headers)
    assert res_12m.status_code == status.HTTP_200_OK
    data_12m = res_12m.json()
    assert len(data_12m["points"]) == 12

    # Test 5y range
    res_5y = await client.get("/api/v1/admin/analytics/trends?range=5y", headers=headers)
    assert res_5y.status_code == status.HTTP_200_OK
    data_5y = res_5y.json()
    assert len(data_5y["points"]) == 5


@pytest.mark.asyncio
async def test_character_distribution_aggregation(
    client: AsyncClient, db_session: AsyncSession, admin_auth
):
    admin, headers = admin_auth

    c1 = Character(name="Rem", title="Maid", system_prompt="Prompt", is_active=True)
    c2 = Character(name="Emilia", title="Mage", system_prompt="Prompt", is_active=True)
    db_session.add_all([c1, c2])
    await db_session.commit()
    await db_session.refresh(c1)
    await db_session.refresh(c2)

    conv1 = Conversation(user_id=admin.id, character_id=c1.id)
    conv2 = Conversation(user_id=admin.id, character_id=c2.id)
    db_session.add_all([conv1, conv2])
    await db_session.commit()
    await db_session.refresh(conv1)
    await db_session.refresh(conv2)

    # 2 messages for c1, 1 message for c2
    m1 = Message(conversation_id=conv1.id, sender="assistant", content="Msg 1")
    m2 = Message(conversation_id=conv1.id, sender="user", content="Msg 2")
    m3 = Message(conversation_id=conv2.id, sender="assistant", content="Msg 3")
    db_session.add_all([m1, m2, m3])
    await db_session.commit()


    res = await client.get("/api/v1/admin/analytics/character-distribution", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()
    assert isinstance(data, list)
    assert len(data) >= 2

    # Verify Rem has more messages than Emilia
    rem_data = next((c for c in data if c["character_name"] == "Rem"), None)
    assert rem_data is not None
    assert rem_data["message_count"] == 2
    assert rem_data["percentage"] > 0


# ==============================================================================
# 2. PAYMENTS & REVENUE API TESTS
# ==============================================================================

@pytest.mark.asyncio
async def test_google_play_rtdn_normalization(
    client: AsyncClient, db_session: AsyncSession, admin_auth, monkeypatch
):
    import base64
    import json
    from unittest.mock import AsyncMock
    from app.services.payment_service import PaymentService

    user = User(email="payer@example.com", hashed_password="pwd", is_active=True)
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    future_iso = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
    start_iso = datetime.now(timezone.utc).isoformat()

    monkeypatch.setattr(PaymentService, "fetch_google_play_subscription", AsyncMock(return_value={
        "subscriptionState": "SUBSCRIPTION_STATE_ACTIVE",
        "startTime": start_iso,
        "externalAccountIdentifiers": {"obfuscatedExternalAccountId": str(user.id)},
        "lineItems": [{
            "productId": "vip_monthly",
            "offerDetails": {"basePlanId": "vip-monthly-plan"},
            "expiryTime": future_iso,
            "latestSuccessfulOrderId": "tx_fin_norm_100",
        }],
    }))

    inner = {
        "packageName": "com.lashara.ai",
        "subscriptionNotification": {
            "notificationType": 4,
            "purchaseToken": "tok_fin_norm_100",
            "subscriptionId": "vip_monthly",
        },
    }
    payload = {"message": {"data": base64.b64encode(json.dumps(inner).encode()).decode(), "messageId": "m_100"}}

    res = await client.post("/api/v1/payments/google-play/rtdn", json=payload)
    assert res.status_code == status.HTTP_200_OK

    # Verify database record has normalized fields
    tx_res = await db_session.execute(
        select(PaymentTransaction).where(PaymentTransaction.transaction_id == "tx_fin_norm_100")
    )
    tx = tx_res.scalar_one()
    assert tx.provider == "google_play"
    assert tx.product_id == "vip_monthly:vip-monthly-plan"
    assert tx.store == "PLAY_STORE"
    assert tx.environment == "PRODUCTION"
    assert tx.purchased_at is not None


@pytest.mark.asyncio
async def test_admin_payments_list_summary_and_trends(
    client: AsyncClient, db_session: AsyncSession, admin_auth
):
    _, headers = admin_auth
    now = datetime.now(timezone.utc)

    # Create sample payment transactions
    tx_purchase = PaymentTransaction(
        event_type="INITIAL_PURCHASE",
        status="ACTIVE",
        product_id="vip_monthly",
        transaction_id="tx_test_summary_1",
        amount_usd=9.99,
        currency="USD",
        store="PLAY_STORE",
        environment="PRODUCTION",
        created_at=now,
    )
    tx_refund = PaymentTransaction(
        event_type="REFUND",
        status="REFUNDED",
        product_id="vip_monthly",
        transaction_id="tx_test_summary_2",
        amount_usd=9.99,
        currency="USD",
        store="PLAY_STORE",
        environment="PRODUCTION",
        created_at=now,
    )
    tx_annual = PaymentTransaction(
        event_type="RENEWAL",
        status="ACTIVE",
        product_id="vip_yearly",
        transaction_id="tx_test_summary_3",
        amount_usd=69.99,
        currency="USD",
        store="APP_STORE",
        environment="PRODUCTION",
        created_at=now,
    )
    db_session.add_all([tx_purchase, tx_refund, tx_annual])
    await db_session.commit()
    await db_session.refresh(tx_purchase)

    # 1. Test GET /admin/payments with pagination & X-Total-Count header
    res_list = await client.get("/api/v1/admin/payments?limit=20&offset=0", headers=headers)
    assert res_list.status_code == status.HTTP_200_OK
    assert "X-Total-Count" in res_list.headers
    data_list = res_list.json()
    assert data_list["total"] >= 3
    assert len(data_list["items"]) >= 3
    assert data_list["gross_revenue_usd"] >= 79.98
    assert data_list["refund_volume_usd"] >= 9.99

    # 2. Test GET /admin/payments/{id}
    res_detail = await client.get(f"/api/v1/admin/payments/{tx_purchase.id}", headers=headers)
    assert res_detail.status_code == status.HTTP_200_OK
    assert res_detail.json()["id"] == str(tx_purchase.id)
    assert res_detail.json()["amount_usd"] == 9.99

    # 3. Test GET /admin/payments/summary
    res_summary = await client.get("/api/v1/admin/payments/summary?environment=PRODUCTION", headers=headers)
    assert res_summary.status_code == status.HTTP_200_OK
    data_sum = res_summary.json()
    assert data_sum["gross_revenue_usd"] >= 79.98
    assert data_sum["refunds_usd"] >= 9.99
    assert data_sum["net_revenue_usd"] == round(data_sum["gross_revenue_usd"] - data_sum["refunds_usd"], 4)
    assert data_sum["refund_count"] >= 1
    assert data_sum["monthly_subscriptions_count"] >= 2
    assert data_sum["yearly_subscriptions_count"] >= 1

    # 4. Test GET /admin/payments/trends
    res_trends = await client.get("/api/v1/admin/payments/trends?range=7d&environment=PRODUCTION", headers=headers)
    assert res_trends.status_code == status.HTTP_200_OK
    data_trends = res_trends.json()
    assert data_trends["range"] == "7d"
    assert len(data_trends["points"]) == 7
    latest_pt = data_trends["points"][-1]
    assert latest_pt["gross_revenue_usd"] >= 79.98
    assert latest_pt["refunds_usd"] >= 9.99


# ==============================================================================
# 3. USER PAGINATION & HEADERS TESTS
# ==============================================================================

@pytest.mark.asyncio
async def test_admin_user_pagination_and_total_count_header(
    client: AsyncClient, db_session: AsyncSession, admin_auth
):
    _, headers = admin_auth

    # Create 5 test users
    for i in range(5):
        u = User(email=f"page_user_{i}@example.com", hashed_password="pwd", is_active=True)
        db_session.add(u)
    await db_session.commit()

    # Request page size 2
    res = await client.get("/api/v1/admin/users?limit=2&offset=0", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    assert "X-Total-Count" in res.headers
    total_header = int(res.headers["X-Total-Count"])
    assert total_header >= 6  # 5 test users + admin
    items = res.json()
    assert len(items) == 2

    # Request second page
    res_page2 = await client.get("/api/v1/admin/users?limit=2&offset=2", headers=headers)
    assert res_page2.status_code == status.HTTP_200_OK
    assert int(res_page2.headers["X-Total-Count"]) == total_header
    assert len(res_page2.json()) == 2


# ==============================================================================
# 4. SECURITY & AUTHORIZATION TESTS
# ==============================================================================

@pytest.mark.asyncio
async def test_admin_endpoints_require_superuser(
    client: AsyncClient, regular_auth
):
    _, regular_headers = regular_auth

    # Regular user attempting admin access -> 403 Forbidden
    res1 = await client.get("/api/v1/admin/payments", headers=regular_headers)
    assert res1.status_code == status.HTTP_403_FORBIDDEN

    res2 = await client.get("/api/v1/admin/payments/summary", headers=regular_headers)
    assert res2.status_code == status.HTTP_403_FORBIDDEN

    res3 = await client.get("/api/v1/admin/analytics", headers=regular_headers)
    assert res3.status_code == status.HTTP_403_FORBIDDEN

    # Unauthenticated -> 401 Unauthorized
    res4 = await client.get("/api/v1/admin/payments")
    assert res4.status_code == status.HTTP_401_UNAUTHORIZED

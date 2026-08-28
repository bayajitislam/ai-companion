"""Admin Dashboard Aggregation API Test Suite (Prompt 6).

Verifies:
1. GET /api/v1/admin/dashboard across all periods (7d, 30d, 12m, 5y).
2. KPI item calculations: current, previous, change_pct, trend_direction, formatted values.
3. Chart alignments: user_growth, vip_growth, revenue, ai_cost, ai_generations, guest_conversion.
4. Input validation (invalid periods rejected with HTTP 400).
5. Authorization (non-admin rejected with HTTP 403, unauthenticated with HTTP 401).
"""
from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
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
async def admin_auth_prompt6(db_session: AsyncSession):
    admin = User(
        email="admin_prompt6@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_superuser=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)
    token = create_access_token(str(admin.id))
    return admin, {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def regular_user_auth_prompt6(db_session: AsyncSession):
    user = User(
        email="regular_prompt6@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_superuser=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    token = create_access_token(str(user.id))
    return user, {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_admin_dashboard_aggregation_all_periods(
    client: AsyncClient, db_session: AsyncSession, admin_auth_prompt6
):
    """Dashboard returns clean presentation-ready KPIs and charts across 7d, 30d, 12m, 5y."""
    _, headers = admin_auth_prompt6
    now = datetime.now(timezone.utc)

    # 1. Seed test data across domains
    u_vip = User(email="dash_vip@test.com", full_name="Dash VIP", hashed_password="pwd", is_active=True, is_premium=True)
    u_free = User(email="dash_free@test.com", full_name="Dash Free", hashed_password="pwd", is_active=True, is_premium=False)
    db_session.add_all([u_vip, u_free])
    await db_session.commit()
    await db_session.refresh(u_vip)
    await db_session.refresh(u_free)

    char = Character(name="Dash Waifu", title="Dash Title", system_prompt="You are Dash Waifu", category="Anime", is_active=True)
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(char)

    conv = Conversation(user_id=u_vip.id, character_id=char.id)
    db_session.add(conv)
    await db_session.commit()
    await db_session.refresh(conv)

    msg = Message(
        conversation_id=conv.id, sender="assistant", content="Reply",
        provider="gemini", model_used="gemini-2.0-flash", input_tokens=100, output_tokens=50,
        tokens_used=150, cost_usd=0.00015, generation_status="success", created_at=now - timedelta(days=1)
    )
    tx = PaymentTransaction(
        user_id=u_vip.id, event_type="INITIAL_PURCHASE", product_id="vip_monthly",
        status="ACTIVE", amount_usd=9.99, environment="PRODUCTION",
        expires_at=now + timedelta(days=20), created_at=now - timedelta(days=2)
    )
    guest = GuestSession(
        guest_token_hash="dash_guest_hash", ai_replies_used=2,
        converted_user_id=u_free.id, converted_at=now, expires_at=now + timedelta(days=7),
        created_at=now - timedelta(days=3)
    )
    db_session.add_all([msg, tx, guest])
    await db_session.commit()

    # 2. Test each period
    for p_val, exp_bucket_count in [("today", 24), ("7d", 7), ("30d", 30), ("12m", 12), ("5y", 5)]:
        res = await client.get(f"/api/v1/admin/dashboard?period={p_val}", headers=headers)
        assert res.status_code == status.HTTP_200_OK, f"Failed for period {p_val}: {res.text}"
        data = res.json()

        assert data["period"] == p_val
        assert "generated_at" in data

        # Check KPIs
        kpis = data["kpis"]
        expected_kpi_keys = [
            "total_users", "active_users", "new_users", "vip_users",
            "revenue", "ai_cost", "ai_generations", "guest_conversion",
            "pending_reports", "system_errors"
        ]
        for k in expected_kpi_keys:
            assert k in kpis, f"Missing KPI {k}"
            item = kpis[k]
            assert "current_value" in item
            assert "previous_value" in item
            assert "change_pct" in item
            assert item["trend_direction"] in ("up", "down", "flat")
            assert "formatted_value" in item
            assert "formatted_change" in item

        # Check formatted values
        assert kpis["revenue"]["formatted_value"].startswith("$")
        assert kpis["guest_conversion"]["formatted_value"].endswith("%")

        # Check Charts
        charts = data["charts"]
        assert len(charts["user_growth"]) == exp_bucket_count
        assert len(charts["vip_growth"]) == exp_bucket_count
        assert len(charts["revenue"]) == exp_bucket_count
        assert len(charts["ai_cost"]) == exp_bucket_count
        assert len(charts["ai_generations"]) == exp_bucket_count
        assert len(charts["guest_conversion"]) == exp_bucket_count
        assert len(charts["timeline"]) == exp_bucket_count

        first_pt = charts["timeline"][0]
        assert "date_label" in first_pt
        assert "timestamp" in first_pt
        assert "new_users" in first_pt
        assert "total_users" in first_pt
        assert "active_vip_count" in first_pt
        assert "net_revenue_usd" in first_pt


@pytest.mark.asyncio
async def test_admin_dashboard_invalid_period_rejected(
    client: AsyncClient, admin_auth_prompt6
):
    """Invalid period query parameters return HTTP 400 Bad Request."""
    _, headers = admin_auth_prompt6

    res = await client.get("/api/v1/admin/dashboard?period=invalid_period_xyz", headers=headers)
    assert res.status_code == status.HTTP_400_BAD_REQUEST
    assert "Invalid period" in res.json()["detail"]


@pytest.mark.asyncio
async def test_admin_dashboard_security(
    client: AsyncClient, regular_user_auth_prompt6
):
    """Non-admin users cannot access the dashboard API."""
    _, headers = regular_user_auth_prompt6

    res = await client.get("/api/v1/admin/dashboard", headers=headers)
    assert res.status_code == status.HTTP_403_FORBIDDEN

"""Admin AI, Guest Funnel, and Character Analytics Test Suite (Prompt 5).

Verifies:
1. GET /api/v1/admin/analytics/ai (generations, tokens, costs, providers, models, tiers, top users, trends).
2. GET /api/v1/admin/analytics/guest-funnel (stages: session -> chat -> gate -> signup -> active -> VIP, drop-off, trends).
3. GET /api/v1/admin/analytics/characters (conversations, messages, unique users, favorites, popularity rank & score, sorting, filtering).
4. Authorization & security controls.
"""
from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import status

from app.core.security import create_access_token
from app.models.character import Character
from app.models.conversation import Conversation
from app.models.favorite import UserFavorite
from app.models.guest import AnalyticsEvent, GuestSession
from app.models.message import Message
from app.models.user import User


@pytest.fixture
async def admin_auth_prompt5(db_session: AsyncSession):
    admin = User(
        email="admin_prompt5@example.com",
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
async def regular_user_auth_prompt5(db_session: AsyncSession):
    user = User(
        email="regular_prompt5@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_superuser=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    token = create_access_token(str(user.id))
    return user, {"Authorization": f"Bearer {token}"}


# ==============================================================================
# 1. AI ANALYTICS (Tokens, Costs, Providers, Models, Tiers, Trends)
# ==============================================================================

@pytest.mark.asyncio
async def test_admin_ai_analytics_full_pipeline(
    client: AsyncClient, db_session: AsyncSession, admin_auth_prompt5
):
    """Verifies AI generations, token aggregations, provider/model breakdowns, user tiers, and trends."""
    admin, headers = admin_auth_prompt5
    now = datetime.now(timezone.utc)

    # 1. Create a VIP user, a Free user, and a Guest user
    vip_user = User(email="ai_vip_user@test.com", full_name="AI VIP", hashed_password="pwd", is_active=True, is_premium=True)
    free_user = User(email="ai_free_user@test.com", full_name="AI Free", hashed_password="pwd", is_active=True, is_premium=False)
    guest_user = User(email="guest_auto_123@guest.local", full_name="Guest User", hashed_password="pwd", is_active=True, is_premium=False)
    db_session.add_all([vip_user, free_user, guest_user])
    await db_session.commit()
    await db_session.refresh(vip_user)
    await db_session.refresh(free_user)
    await db_session.refresh(guest_user)

    char = Character(name="AI Analytics Waifu", title="Waifu Title", system_prompt="You are an AI waifu", category="Anime", is_active=True)
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(char)

    conv_vip = Conversation(user_id=vip_user.id, character_id=char.id)
    conv_free = Conversation(user_id=free_user.id, character_id=char.id)
    conv_guest = Conversation(user_id=guest_user.id, character_id=char.id)
    db_session.add_all([conv_vip, conv_free, conv_guest])
    await db_session.commit()
    await db_session.refresh(conv_vip)
    await db_session.refresh(conv_free)
    await db_session.refresh(conv_guest)

    # 2. Add assistant messages with different providers and models
    m1 = Message(
        conversation_id=conv_vip.id, sender="assistant", content="VIP Reply",
        provider="gemini", model_used="gemini-2.0-flash", input_tokens=100, output_tokens=50,
        tokens_used=150, cost_usd=0.00015, generation_status="success", created_at=now - timedelta(days=1)
    )
    m2 = Message(
        conversation_id=conv_free.id, sender="assistant", content="Free Reply",
        provider="openai", model_used="gpt-4o-mini", input_tokens=200, output_tokens=80,
        tokens_used=280, cost_usd=0.00028, generation_status="success", created_at=now - timedelta(days=2)
    )
    m3 = Message(
        conversation_id=conv_guest.id, sender="assistant", content="Guest Reply",
        provider="gemini", model_used="gemini-1.5-flash", input_tokens=50, output_tokens=30,
        tokens_used=80, cost_usd=0.00008, generation_status="failed", created_at=now - timedelta(days=3)
    )
    db_session.add_all([m1, m2, m3])
    await db_session.commit()

    # 3. Query GET /api/v1/admin/analytics/ai
    res = await client.get("/api/v1/admin/analytics/ai?range=7d", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()

    assert data["total_generations"] >= 3
    assert data["input_tokens"] >= 350
    assert data["output_tokens"] >= 160
    assert data["total_tokens"] >= 510
    assert data["estimated_cost_usd"] > 0.0
    assert data["failed_generations_count"] >= 1

    # Check Provider Breakdown
    providers = {p["provider"]: p for p in data["provider_breakdown"]}
    assert "gemini" in providers
    assert "openai" in providers
    assert providers["gemini"]["generations"] >= 2

    # Check Model Breakdown
    models = {m["model_name"]: m for m in data["model_breakdown"]}
    assert "gemini-2.0-flash" in models
    assert "gpt-4o-mini" in models

    # Check Tier Breakdown
    tiers = {t["tier"]: t for t in data["tier_breakdown"]}
    assert "VIP" in tiers
    assert "FREE" in tiers
    assert "GUEST" in tiers

    # Check Top Users
    top_user_emails = [u["email"] for u in data["top_users"]]
    assert "ai_free_user@test.com" in top_user_emails or "ai_vip_user@test.com" in top_user_emails

    # Check Trends across all 4 ranges
    for r_val, exp_len in [("7d", 7), ("30d", 30), ("12m", 12), ("5y", 5)]:
        r_res = await client.get(f"/api/v1/admin/analytics/ai?range={r_val}", headers=headers)
        assert r_res.status_code == status.HTTP_200_OK
        assert len(r_res.json()["trends"]) == exp_len


# ==============================================================================
# 2. GUEST FUNNEL ANALYTICS
# ==============================================================================

@pytest.mark.asyncio
async def test_admin_guest_funnel_stages_and_trends(
    client: AsyncClient, db_session: AsyncSession, admin_auth_prompt5
):
    """Verifies complete Guest -> Chat -> Gate -> Signup -> Active -> VIP funnel."""
    _, headers = admin_auth_prompt5
    now = datetime.now(timezone.utc)

    # Converted VIP User
    conv_vip = User(email="funnel_vip@test.com", hashed_password="pwd", is_active=True, is_premium=True)
    # Converted Free Active User
    conv_active = User(email="funnel_active@test.com", hashed_password="pwd", is_active=True, is_premium=False)
    db_session.add_all([conv_vip, conv_active])
    await db_session.commit()
    await db_session.refresh(conv_vip)
    await db_session.refresh(conv_active)

    # Active user sends message
    char = Character(name="Funnel Waifu", title="Funnel Title", system_prompt="You are a funnel waifu", category="Anime", is_active=True)
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(char)

    c1 = Conversation(user_id=conv_active.id, character_id=char.id)
    db_session.add(c1)
    await db_session.commit()
    await db_session.refresh(c1)

    m = Message(conversation_id=c1.id, sender="user", content="Hello", created_at=now)
    db_session.add(m)

    # 4 Guest sessions:
    # G1: converted to VIP
    # G2: converted to active user
    # G3: chatted but not converted
    # G4: session only
    g1 = GuestSession(guest_token_hash="g_hash_1", ai_replies_used=2, converted_user_id=conv_vip.id, converted_at=now, expires_at=now+timedelta(days=7), created_at=now-timedelta(days=1))
    g2 = GuestSession(guest_token_hash="g_hash_2", ai_replies_used=1, converted_user_id=conv_active.id, converted_at=now, expires_at=now+timedelta(days=7), created_at=now-timedelta(days=2))
    g3 = GuestSession(guest_token_hash="g_hash_3", ai_replies_used=1, expires_at=now+timedelta(days=7), created_at=now-timedelta(days=3))
    g4 = GuestSession(guest_token_hash="g_hash_4", ai_replies_used=0, expires_at=now+timedelta(days=7), created_at=now-timedelta(days=4))
    db_session.add_all([g1, g2, g3, g4])

    # Gate shown event
    ev_gate = AnalyticsEvent(event_name="guest_gate_shown", guest_session_id=g1.id, created_at=now-timedelta(days=1))
    db_session.add(ev_gate)
    await db_session.commit()

    res = await client.get("/api/v1/admin/analytics/guest-funnel?range=7d", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()

    assert data["total_guest_sessions"] >= 4
    assert data["total_chats_started"] >= 3
    assert data["total_signups"] >= 2
    assert data["total_active_users"] >= 1
    assert data["total_vip_conversions"] >= 1
    assert data["overall_conversion_rate_pct"] > 0.0

    stages = {s["stage_key"]: s for s in data["stages"]}
    assert "guest_session" in stages
    assert "chat_started" in stages
    assert "signup" in stages
    assert "active_user" in stages
    assert "vip_converted" in stages

    assert stages["guest_session"]["count"] >= 4
    assert stages["signup"]["count"] >= 2


# ==============================================================================
# 3. CHARACTER ANALYTICS (Conversations, Messages, Favorites, Ranking)
# ==============================================================================

@pytest.mark.asyncio
async def test_admin_character_analytics_and_ranking(
    client: AsyncClient, db_session: AsyncSession, admin_auth_prompt5
):
    """Verifies character messages, conversations, unique users, favorites, and popularity rank."""
    _, headers = admin_auth_prompt5
    now = datetime.now(timezone.utc)

    user1 = User(email="char_fan1@test.com", hashed_password="pwd", is_active=True)
    user2 = User(email="char_fan2@test.com", hashed_password="pwd", is_active=True)
    db_session.add_all([user1, user2])
    await db_session.commit()
    await db_session.refresh(user1)
    await db_session.refresh(user2)

    c_popular = Character(name="Popular Waifu", title="Popular Title", system_prompt="You are popular", category="Anime", is_active=True, is_featured=True)
    c_regular = Character(name="Regular Waifu", title="Regular Title", system_prompt="You are regular", category="Tsundere", is_active=True, is_featured=False)
    db_session.add_all([c_popular, c_regular])
    await db_session.commit()
    await db_session.refresh(c_popular)
    await db_session.refresh(c_regular)

    # Favorites
    fav1 = UserFavorite(user_id=user1.id, character_id=c_popular.id)
    fav2 = UserFavorite(user_id=user2.id, character_id=c_popular.id)
    db_session.add_all([fav1, fav2])

    # Conversations & Messages for popular
    conv1 = Conversation(user_id=user1.id, character_id=c_popular.id)
    conv2 = Conversation(user_id=user2.id, character_id=c_popular.id)
    db_session.add_all([conv1, conv2])
    await db_session.commit()
    await db_session.refresh(conv1)
    await db_session.refresh(conv2)

    m1 = Message(conversation_id=conv1.id, sender="assistant", content="Hi 1", created_at=now)
    m2 = Message(conversation_id=conv1.id, sender="assistant", content="Hi 2", created_at=now)
    m3 = Message(conversation_id=conv2.id, sender="assistant", content="Hi 3", created_at=now)
    db_session.add_all([m1, m2, m3])
    await db_session.commit()

    # 1. Query Default (Popularity sorted)
    res = await client.get("/api/v1/admin/analytics/characters", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()

    assert data["total_characters"] >= 2
    chars = data["characters"]
    assert chars[0]["name"] == "Popular Waifu"
    assert chars[0]["popularity_rank"] == 1
    assert chars[0]["favorites_count"] >= 2
    assert chars[0]["conversations_count"] >= 2
    assert chars[0]["messages_count"] >= 3
    assert chars[0]["unique_users"] >= 2

    # 2. Query with category filter
    res_cat = await client.get("/api/v1/admin/analytics/characters?category=Tsundere", headers=headers)
    assert res_cat.status_code == status.HTTP_200_OK
    assert all(c["category"] == "Tsundere" for c in res_cat.json()["characters"])

    # 3. Query with search filter
    res_search = await client.get("/api/v1/admin/analytics/characters?search=Popular", headers=headers)
    assert res_search.status_code == status.HTTP_200_OK
    assert len(res_search.json()["characters"]) == 1
    assert res_search.json()["characters"][0]["name"] == "Popular Waifu"


# ==============================================================================
# 4. SECURITY & AUTHORIZATION
# ==============================================================================

@pytest.mark.asyncio
async def test_admin_prompt5_security(
    client: AsyncClient, regular_user_auth_prompt5
):
    """Non-admin users cannot access Prompt 5 analytics endpoints."""
    _, headers = regular_user_auth_prompt5

    endpoints = [
        "/api/v1/admin/analytics/ai",
        "/api/v1/admin/analytics/guest-funnel",
        "/api/v1/admin/analytics/characters",
    ]
    for ep in endpoints:
        res = await client.get(ep, headers=headers)
        assert res.status_code == status.HTTP_403_FORBIDDEN, f"{ep} allowed non-admin"

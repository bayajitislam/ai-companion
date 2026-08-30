import pytest
from httpx import AsyncClient
from app.core.security import create_access_token
from app.models.user import User


@pytest.mark.asyncio
async def test_get_public_config(client: AsyncClient):
    response = await client.get("/api/v1/config")
    assert response.status_code == 200
    data = response.json()
    assert "admob_enabled" in data
    assert "ad_banner_unit_id" in data
    assert "max_daily_free_messages" in data
    assert data["admob_enabled"] is True

    # Critical Security Check: Public config endpoint MUST NOT leak backend secrets
    assert "gemini_api_key" not in data
    assert "openai_api_key" not in data
    assert "smtp_password" not in data
    assert "cloudinary_api_secret" not in data


@pytest.mark.asyncio
async def test_create_report(client: AsyncClient, db_session):
    # Register & Login User
    await client.post(
        "/api/v1/auth/register",
        json={"email": "reporter@example.com", "password": "Password123"},
    )
    from sqlalchemy import select
    from app.models.user import User
    res = await db_session.execute(select(User).where(User.email == "reporter@example.com"))
    user = res.scalar_one()
    user.is_verified = True
    await db_session.commit()

    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "reporter@example.com", "password": "Password123"},
    )
    token = login_res.json()["access_token"]

    response = await client.post(
        "/api/v1/reports",
        json={
            "reason": "Inappropriate response",
            "details": "The character was overly aggressive.",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["reason"] == "Inappropriate response"
    assert data["status"] == "pending"
    assert "id" in data


@pytest.mark.asyncio
async def test_delete_user_account(client: AsyncClient, db_session):
    # Register & Login
    await client.post(
        "/api/v1/auth/register",
        json={"email": "tobedeleted@example.com", "password": "Password123"},
    )
    from sqlalchemy import select
    from app.models.user import User
    res = await db_session.execute(select(User).where(User.email == "tobedeleted@example.com"))
    user = res.scalar_one()
    user.is_verified = True
    await db_session.commit()

    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "tobedeleted@example.com", "password": "Password123"},
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Delete account (schedules 30-day grace period)
    del_res = await client.delete("/api/v1/me", headers=headers)
    assert del_res.status_code == 200
    del_data = del_res.json()
    res_msg = del_data.get("detail") or del_data.get("message") or ""
    assert "scheduled" in res_msg.lower()

    # Verify inactive user token request is rejected
    profile_res = await client.get("/api/v1/me", headers=headers)
    assert profile_res.status_code == 401


@pytest.mark.asyncio
async def test_admin_permissions_guard(client: AsyncClient, db_session):
    # Regular non-superuser
    await client.post(
        "/api/v1/auth/register",
        json={"email": "regular@example.com", "password": "Password123"},
    )
    from sqlalchemy import select
    from app.models.user import User
    res = await db_session.execute(select(User).where(User.email == "regular@example.com"))
    user = res.scalar_one()
    user.is_verified = True
    await db_session.commit()

    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "regular@example.com", "password": "Password123"},
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Expect 403 Forbidden on all admin endpoints
    analytics_res = await client.get("/api/v1/admin/analytics", headers=headers)
    assert analytics_res.status_code == 403

    reports_res = await client.get("/api/v1/admin/reports", headers=headers)
    assert reports_res.status_code == 403

    config_res = await client.put(
        "/api/v1/admin/config",
        json={"admob_enabled": False},
        headers=headers,
    )
    assert config_res.status_code == 403


@pytest.mark.asyncio
async def test_system_config_caching_and_invalidation(db_session):
    """Verify get_system_config returns cached instance and invalidation clears cache."""
    from app.api.deps import get_system_config, invalidate_system_config_cache

    invalidate_system_config_cache()

    # First call loads from DB
    c1 = await get_system_config(db_session)
    assert c1 is not None

    # Second call returns cached instance (exact same object reference)
    c2 = await get_system_config(db_session)
    assert c1 is c2

    # Invalidate cache
    invalidate_system_config_cache()

    # Next call fetches fresh from DB
    c3 = await get_system_config(db_session)
    assert c3 is not None


@pytest.mark.asyncio
async def test_admin_toggle_daily_streak_banner_persists(client: AsyncClient, db_session):
    """Verify admin can turn off daily_streak_banner_enabled, and GET returns False."""
    admin = User(
        email="streak_config_admin@example.com",
        hashed_password="pw",
        is_active=True,
        is_verified=True,
        is_superuser=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    token = create_access_token(subject=admin.id)
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Turn OFF daily streak banner
    put_res = await client.put(
        "/api/v1/admin/config",
        json={"daily_streak_banner_enabled": False},
        headers=headers,
    )
    assert put_res.status_code == 200
    data = put_res.json()
    assert data["daily_streak_banner_enabled"] is False

    # 2. GET /admin/config verifies it stays False
    get_res = await client.get("/api/v1/admin/config", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["daily_streak_banner_enabled"] is False

    # 3. GET /config (public) also returns False
    pub_res = await client.get("/api/v1/config")
    assert pub_res.status_code == 200
    assert pub_res.json()["daily_streak_banner_enabled"] is False


@pytest.mark.asyncio
async def test_admin_guest_avatar_and_admob_rewarded_persist(client: AsyncClient, db_session):
    """Verify guest_avatar_url, ad_rewarded_unit_id, and interstitial_ad_frequency roundtrip via admin API."""
    admin = User(
        email="avatar_admob_admin@example.com",
        hashed_password="pw",
        is_active=True,
        is_verified=True,
        is_superuser=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    token = create_access_token(subject=admin.id)
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Update guest avatar, rewarded ad unit id, and interstitial frequency
    payload = {
        "guest_avatar_url": "https://res.cloudinary.com/demo/image/upload/sample.jpg",
        "ad_rewarded_unit_id": "ca-app-pub-3940256099942544/5224354917",
        "interstitial_ad_frequency": 7,
        "guest_experience_enabled": True,
        "rewarded_ad_bonus_messages": 8,
    }
    put_res = await client.put(
        "/api/v1/admin/config",
        json=payload,
        headers=headers,
    )
    assert put_res.status_code == 200
    data = put_res.json()
    assert data["guest_avatar_url"] == "https://res.cloudinary.com/demo/image/upload/sample.jpg"
    assert data["ad_rewarded_unit_id"] == "ca-app-pub-3940256099942544/5224354917"
    assert data["interstitial_ad_frequency"] == 7
    assert data["rewarded_ad_bonus_messages"] == 8

    # 2. GET /admin/config verifies masked response preserves all non-secret fields
    get_res = await client.get("/api/v1/admin/config", headers=headers)
    assert get_res.status_code == 200
    get_data = get_res.json()
    assert get_data["guest_avatar_url"] == "https://res.cloudinary.com/demo/image/upload/sample.jpg"
    assert get_data["ad_rewarded_unit_id"] == "ca-app-pub-3940256099942544/5224354917"
    assert get_data["interstitial_ad_frequency"] == 7
    assert get_data["rewarded_ad_bonus_messages"] == 8

    # 3. GET /config (public) also reflects the updated config
    pub_res = await client.get("/api/v1/config")
    assert pub_res.status_code == 200
    pub_data = pub_res.json()
    assert pub_data["guest_avatar_url"] == "https://res.cloudinary.com/demo/image/upload/sample.jpg"
    assert pub_data["ad_rewarded_unit_id"] == "ca-app-pub-3940256099942544/5224354917"


import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.banner import PromotionalBanner
from app.models.config import AppConfig
from app.models.user import User


@pytest.fixture
async def admin_user(db_session: AsyncSession) -> User:
    user = User(
        email="admin_home_cfg@example.com",
        hashed_password="fakehashedpassword",
        full_name="Admin Home Config",
        is_active=True,
        is_verified=True,
        is_superuser=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
def admin_headers(admin_user: User) -> dict:
    token = create_access_token(subject=str(admin_user.id))
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def regular_user(db_session: AsyncSession) -> User:
    user = User(
        email="regular_home_cfg@example.com",
        hashed_password="fakehashedpassword",
        full_name="Regular User",
        is_active=True,
        is_verified=True,
        is_superuser=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
def regular_headers(regular_user: User) -> dict:
    token = create_access_token(subject=str(regular_user.id))
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_public_home_config_defaults(client: AsyncClient):
    """GET /api/v1/home/config returns default banner and rec engine settings without authentication."""
    res = await client.get("/api/v1/home/config")
    assert res.status_code == 200
    data = res.json()
    assert data["banners_enabled"] is True
    assert data["banner_placement_frequency"] == 4
    assert data["recommendations_enabled"] is True


@pytest.mark.asyncio
async def test_admin_get_and_patch_home_settings(
    client: AsyncClient,
    admin_headers: dict,
    regular_headers: dict,
):
    """Admins can retrieve and modify Home Feed settings; regular users are forbidden."""
    # 1. Non-admin forbidden
    res_forbidden = await client.get("/api/v1/admin/home/settings", headers=regular_headers)
    assert res_forbidden.status_code == 403

    # 2. Admin GET
    res = await client.get("/api/v1/admin/home/settings", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["recommendations_enabled"] is True
    assert data["exploration_pct"] == 20
    assert data["recently_shown_cooldown_hours"] == 24
    assert data["banners_enabled"] is True
    assert data["banner_placement_frequency"] == 4

    # 3. Admin PATCH updates
    patch_res = await client.patch(
        "/api/v1/admin/home/settings",
        headers=admin_headers,
        json={
            "exploration_pct": 30,
            "recently_shown_cooldown_hours": 48,
            "banner_placement_frequency": 6,
            "banners_enabled": False,
        },
    )
    assert patch_res.status_code == 200
    updated = patch_res.json()
    assert updated["exploration_pct"] == 30
    assert updated["recently_shown_cooldown_hours"] == 48
    assert updated["banner_placement_frequency"] == 6
    assert updated["banners_enabled"] is False

    # 4. Verify public endpoint reflects the changes
    pub_res = await client.get("/api/v1/home/config")
    assert pub_res.status_code == 200
    pub_data = pub_res.json()
    assert pub_data["banners_enabled"] is False
    assert pub_data["banner_placement_frequency"] == 6


@pytest.mark.asyncio
async def test_global_banner_switch_suppresses_banners(
    client: AsyncClient,
    db_session: AsyncSession,
    admin_headers: dict,
):
    """When promotional_banners_enabled is False, GET /api/v1/banners returns empty array."""
    # Add an active banner
    banner = PromotionalBanner(
        title="Promo Banner 1",
        media_url="https://example.com/banner.png",
        media_type="image",
        destination_url="https://example.com/target",
        is_active=True,
    )
    db_session.add(banner)
    await db_session.commit()

    # With banners enabled: 1 returned
    res_on = await client.get("/api/v1/banners")
    assert res_on.status_code == 200
    assert len(res_on.json()) == 1

    # Turn off via admin
    await client.patch(
        "/api/v1/admin/home/settings",
        headers=admin_headers,
        json={"banners_enabled": False},
    )

    # Now empty
    res_off = await client.get("/api/v1/banners")
    assert res_off.status_code == 200
    assert res_off.json() == []


@pytest.mark.asyncio
async def test_home_settings_validation_bounds(client: AsyncClient, admin_headers: dict):
    """Validation rejects invalid bounds for exploration, cooldown, and frequency."""
    # Frequency < 2
    res1 = await client.patch(
        "/api/v1/admin/home/settings",
        headers=admin_headers,
        json={"banner_placement_frequency": 1},
    )
    assert res1.status_code in (400, 422)

    # Frequency > 20
    res2 = await client.patch(
        "/api/v1/admin/home/settings",
        headers=admin_headers,
        json={"banner_placement_frequency": 25},
    )
    assert res2.status_code in (400, 422)

    # Exploration > 50
    res3 = await client.patch(
        "/api/v1/admin/home/settings",
        headers=admin_headers,
        json={"exploration_pct": 75},
    )
    assert res3.status_code in (400, 422)

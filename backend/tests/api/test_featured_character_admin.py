import pytest
import uuid
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.character import Character
from app.models.config import AppConfig
from app.models.featured_character import HomeFeaturedCharacter
from app.models.user import User


@pytest.fixture
async def admin_user(db_session: AsyncSession) -> User:
    user = User(
        email="admin_featured@example.com",
        hashed_password="fakehashedpassword",
        full_name="Admin Featured",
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
        email="regular_user@example.com",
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
async def test_admin_authorization_required(client: AsyncClient, regular_headers: dict):
    """Ensure non-admin users cannot access featured character admin endpoints."""
    res_get = await client.get("/api/v1/admin/featured-characters", headers=regular_headers)
    assert res_get.status_code == 403

    res_post = await client.post(
        "/api/v1/admin/featured-characters",
        json={"character_id": str(uuid.uuid4())},
        headers=regular_headers,
    )
    assert res_post.status_code == 403


@pytest.mark.asyncio
async def test_featured_character_crud_and_limits(
    client: AsyncClient, db_session: AsyncSession, admin_headers: dict
):
    """Test add, duplicate prevention, max 10 limit, reorder, remove, and ineligible character rejection."""
    # 1. Create 12 public active characters + 1 private character + 1 pending character
    chars = []
    for i in range(12):
        c = Character(
            name=f"FeaturedChar_{i:02d}",
            title=f"Title {i:02d}",
            system_prompt="Prompt",
            is_public=True,
            is_active=True,
            approval_status="approved",
            is_deleted=False,
        )
        db_session.add(c)
        chars.append(c)

    char_private = Character(
        name="PrivateChar",
        title="Private",
        system_prompt="Prompt",
        is_public=False,
        is_active=True,
        approval_status="approved",
        is_deleted=False,
    )
    char_pending = Character(
        name="PendingChar",
        title="Pending",
        system_prompt="Prompt",
        is_public=True,
        is_active=True,
        approval_status="pending",
        is_deleted=False,
    )
    db_session.add_all([char_private, char_pending])
    await db_session.commit()

    # 2. Ineligible character rejection
    res_priv = await client.post(
        "/api/v1/admin/featured-characters",
        json={"character_id": str(char_private.id)},
        headers=admin_headers,
    )
    assert res_priv.status_code == 400
    assert "Only active, approved public characters" in res_priv.json()["detail"]

    res_pend = await client.post(
        "/api/v1/admin/featured-characters",
        json={"character_id": str(char_pending.id)},
        headers=admin_headers,
    )
    assert res_pend.status_code == 400

    # 3. Add first character
    res_add1 = await client.post(
        "/api/v1/admin/featured-characters",
        json={"character_id": str(chars[0].id)},
        headers=admin_headers,
    )
    assert res_add1.status_code == 201
    data1 = res_add1.json()
    assert len(data1["items"]) == 1
    assert data1["items"][0]["character_id"] == str(chars[0].id)
    assert data1["items"][0]["display_order"] == 1

    # 4. Duplicate prevention
    res_dup = await client.post(
        "/api/v1/admin/featured-characters",
        json={"character_id": str(chars[0].id)},
        headers=admin_headers,
    )
    assert res_dup.status_code == 400
    assert "already in the featured" in res_dup.json()["detail"]

    # 5. Add up to 10 characters (fill max capacity)
    for i in range(1, 10):
        res_fill = await client.post(
            "/api/v1/admin/featured-characters",
            json={"character_id": str(chars[i].id)},
            headers=admin_headers,
        )
        assert res_fill.status_code == 201

    # 6. Verify 11th addition is rejected
    res_overflow = await client.post(
        "/api/v1/admin/featured-characters",
        json={"character_id": str(chars[10].id)},
        headers=admin_headers,
    )
    assert res_overflow.status_code == 400
    assert "Maximum limit of 10" in res_overflow.json()["detail"]

    # 7. Reorder characters (Swap char 0 and char 1)
    reordered_ids = [str(chars[1].id), str(chars[0].id)] + [str(chars[i].id) for i in range(2, 10)]
    res_reorder = await client.put(
        "/api/v1/admin/featured-characters/reorder",
        json={"character_ids": reordered_ids},
        headers=admin_headers,
    )
    assert res_reorder.status_code == 200
    reorder_items = res_reorder.json()["items"]
    assert reorder_items[0]["character_id"] == str(chars[1].id)
    assert reorder_items[0]["display_order"] == 1
    assert reorder_items[1]["character_id"] == str(chars[0].id)
    assert reorder_items[1]["display_order"] == 2

    # 8. Remove character
    res_del = await client.delete(
        f"/api/v1/admin/featured-characters/{chars[0].id}",
        headers=admin_headers,
    )
    assert res_del.status_code == 200
    assert len(res_del.json()["items"]) == 9
    assert not any(it["character_id"] == str(chars[0].id) for it in res_del.json()["items"])


@pytest.mark.asyncio
async def test_public_discovery_respects_featured_configuration(
    client: AsyncClient, db_session: AsyncSession, admin_headers: dict
):
    """Test that configured characters appear first on page 1, followed by randomized items without duplicates."""
    # 1. Create 25 public approved characters
    chars = []
    for i in range(25):
        c = Character(
            name=f"Companion_{i:02d}",
            title=f"Title {i:02d}",
            system_prompt="Prompt",
            is_public=True,
            is_active=True,
            approval_status="approved",
            is_deleted=False,
        )
        db_session.add(c)
        chars.append(c)
    await db_session.commit()

    # 2. Configure 3 characters in specific order: [chars[10], chars[5], chars[20]]
    cfg_ids = [chars[10], chars[5], chars[20]]
    for idx, c in enumerate(cfg_ids, start=1):
        fc = HomeFeaturedCharacter(character_id=c.id, display_order=idx)
        db_session.add(fc)
    await db_session.commit()

    # 3. Request Page 1 (limit=10)
    res_p1 = await client.get("/api/v1/characters?limit=10")
    assert res_p1.status_code == 200
    data_p1 = res_p1.json()

    assert len(data_p1["items"]) == 10
    assert data_p1["has_more"] is True

    # The first 3 items MUST match the configured order exactly
    assert data_p1["items"][0]["id"] == str(chars[10].id)
    assert data_p1["items"][1]["id"] == str(chars[5].id)
    assert data_p1["items"][2]["id"] == str(chars[20].id)

    p1_ids = [it["id"] for it in data_p1["items"]]
    assert len(set(p1_ids)) == 10

    # 4. Request Page 2 using next_cursor
    res_p2 = await client.get(f"/api/v1/characters?cursor={data_p1['next_cursor']}&limit=10")
    assert res_p2.status_code == 200
    data_p2 = res_p2.json()

    assert len(data_p2["items"]) == 10
    assert data_p2["has_more"] is True

    p2_ids = [it["id"] for it in data_p2["items"]]
    assert len(set(p2_ids)) == 10

    # Configured characters MUST NOT be duplicated in Page 2
    for cfg_char in cfg_ids:
        assert str(cfg_char.id) not in p2_ids, f"Configured character {cfg_char.name} duplicated on page 2!"

    # 0 overlap between Page 1 and Page 2
    assert len(set(p1_ids).intersection(set(p2_ids))) == 0

    # 5. Request Page 3 (Final 5 items)
    res_p3 = await client.get(f"/api/v1/characters?cursor={data_p2['next_cursor']}&limit=10")
    assert res_p3.status_code == 200
    data_p3 = res_p3.json()

    assert len(data_p3["items"]) == 5
    assert data_p3["has_more"] is False

    p3_ids = [it["id"] for it in data_p3["items"]]
    all_traversed = set(p1_ids) | set(p2_ids) | set(p3_ids)
    assert len(all_traversed) == 25, "All 25 characters must be traversed without loss"

    # 6. Test Disable Toggle
    res_toggle = await client.patch(
        "/api/v1/admin/featured-characters/toggle",
        json={"is_enabled": False},
        headers=admin_headers,
    )
    assert res_toggle.status_code == 200
    assert res_toggle.json()["is_enabled"] is False

    # When disabled, normal randomized discovery is used (configured first 3 are not pinned)
    res_disabled = await client.get("/api/v1/characters?limit=10&seed=test_random_seed")
    assert res_disabled.status_code == 200
    data_disabled = res_disabled.json()
    assert len(data_disabled["items"]) == 10

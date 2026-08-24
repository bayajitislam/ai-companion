import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.character import Character
from app.models.user import User
from app.core.security import create_access_token


@pytest.mark.asyncio
async def test_non_premium_user_cannot_create_character(
    client: AsyncClient, db_session: AsyncSession
):
    """Verify that regular non-premium users get 1 free private character slot, but 2nd attempt or public publishing is blocked with HTTP 403."""
    free_user = User(
        email="regular_free_user@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_verified=True,
        is_premium=False,
        is_superuser=False,
    )
    db_session.add(free_user)
    await db_session.commit()
    await db_session.refresh(free_user)

    token = create_access_token(str(free_user.id))

    # Attempt 1: First private character creation -> Allowed (201 Created)
    res1 = await client.post(
        "/api/v1/characters",
        json={
            "name": "Custom Waifu 1",
            "title": "My Waifu 1",
            "system_prompt": "Prompt",
            "is_public": False,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res1.status_code == 201

    # Attempt 2: Second character creation -> Blocked (403 Forbidden)
    res2 = await client.post(
        "/api/v1/characters",
        json={
            "name": "Custom Waifu 2",
            "title": "My Waifu 2",
            "system_prompt": "Prompt",
            "is_public": False,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res2.status_code == 403
    assert "maximum of 1 private character" in res2.json()["detail"]

    # Cleanup
    await db_session.delete(free_user)
    await db_session.commit()


@pytest.mark.asyncio
async def test_premium_user_can_create_character_with_banner_and_tags(
    client: AsyncClient, db_session: AsyncSession
):
    """Verify that Premium VIP users can create custom characters with tagline, banner_url, personality_tags, relationship_status."""
    vip_user = User(
        email="vip_creator_user@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_verified=True,
        is_premium=True,
        is_superuser=False,
    )
    db_session.add(vip_user)
    await db_session.commit()
    await db_session.refresh(vip_user)

    token = create_access_token(str(vip_user.id))

    res = await client.post(
        "/api/v1/characters",
        json={
            "name": "Akari Hoshino",
            "title": "Childhood Friend Companion",
            "tagline": "Your cheerful childhood friend who secretly has a crush on you.",
            "description": "Custom anime waifu created by VIP user.",
            "system_prompt": "You are Akari Hoshino.",
            "greeting": "Hi darling! Glad you're here!",
            "avatar_url": "https://example.com/avatar.gif",
            "banner_url": "https://example.com/banner.gif",
            "personality_tags": ["Childhood Friend", "Cheerful", "Cute"],
            "relationship_status": "Childhood Friend",
            "category": "Anime",
            "is_public": True,
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert res.status_code == 201
    data = res.json()
    assert data["name"] == "Akari Hoshino"
    assert data["tagline"] == "Your cheerful childhood friend who secretly has a crush on you."
    assert data["banner_url"] == "https://example.com/banner.gif"
    assert data["personality_tags"] == ["Childhood Friend", "Cheerful", "Cute"]
    assert data["relationship_status"] == "Childhood Friend"
    assert data["is_public"] is True
    assert data["approval_status"] == "pending"

    # Cleanup
    char_id = uuid.UUID(data["id"])
    char_obj = await db_session.get(Character, char_id)
    if char_obj:
        await db_session.delete(char_obj)
    await db_session.delete(vip_user)
    await db_session.commit()


@pytest.mark.asyncio
async def test_public_character_approval_and_moderation_flow(
    client: AsyncClient, db_session: AsyncSession
):
    """Verify that user public creations start as pending, become approved via admin endpoint, or rejected with a reason."""
    vip_user = User(
        email="creator_mod_user@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_verified=True,
        is_premium=True,
        is_superuser=False,
    )
    admin_user = User(
        email="admin_mod_user@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_verified=True,
        is_premium=True,
        is_superuser=True,
    )
    db_session.add(vip_user)
    db_session.add(admin_user)
    await db_session.commit()

    user_token = create_access_token(str(vip_user.id))
    admin_token = create_access_token(str(admin_user.id))

    # 1. Create public character as VIP user -> Pending status
    res = await client.post(
        "/api/v1/characters",
        json={
            "name": "Pending Companion",
            "title": "Pending Waifu",
            "system_prompt": "Test Prompt",
            "is_public": True,
        },
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert res.status_code == 201
    char_data = res.json()
    char_id = char_data["id"]
    assert char_data["approval_status"] == "pending"

    # 2. Public catalog query as guest -> Should NOT be visible yet
    pub_res1 = await client.get("/api/v1/characters")
    assert pub_res1.status_code == 200
    pub_ids = [c["id"] for c in pub_res1.json()]
    assert char_id not in pub_ids

    # 3. Creator catalog query (`creator_only=true`) -> Visible with pending status
    my_res = await client.get("/api/v1/characters?creator_only=true", headers={"Authorization": f"Bearer {user_token}"})
    assert my_res.status_code == 200
    my_ids = [c["id"] for c in my_res.json()]
    assert char_id in my_ids

    # 4. Admin approves character via moderate endpoint
    mod_res = await client.put(
        f"/api/v1/admin/characters/{char_id}/moderate",
        json={"status": "approved"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert mod_res.status_code == 200
    assert mod_res.json()["approval_status"] == "approved"

    # 5. Public catalog query -> Now visible to everyone
    pub_res2 = await client.get("/api/v1/characters")
    assert pub_res2.status_code == 200
    pub_ids2 = [c["id"] for c in pub_res2.json()]
    assert char_id in pub_ids2

    # Cleanup
    char_obj = await db_session.get(Character, uuid.UUID(char_id))
    if char_obj:
        await db_session.delete(char_obj)
    await db_session.delete(vip_user)
    await db_session.delete(admin_user)
    await db_session.commit()


@pytest.mark.asyncio
async def test_edit_lock_and_soft_delete(
    client: AsyncClient, db_session: AsyncSession
):
    """Verify that published public characters cannot be edited by creators, and deletion performs soft delete."""
    vip_user = User(
        email="edit_lock_user@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_verified=True,
        is_premium=True,
        is_superuser=False,
    )
    db_session.add(vip_user)
    await db_session.commit()

    user_token = create_access_token(str(vip_user.id))

    # Create character and set is_public=True
    char = Character(
        name="Locked Waifu",
        title="Title",
        system_prompt="Prompt",
        is_public=True,
        approval_status="approved",
        creator_id=vip_user.id,
    )
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(char)

    # 1. Edit attempt by creator -> 403 Forbidden
    edit_res = await client.put(
        f"/api/v1/characters/{char.id}",
        json={"name": "Modified Name"},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert edit_res.status_code == 403
    assert "Published public characters cannot be edited" in edit_res.json()["detail"]

    # 2. Delete attempt by creator -> 200 OK (Soft Delete)
    del_res = await client.delete(
        f"/api/v1/characters/{char.id}",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert del_res.status_code == 200

    # 3. Verify in DB -> is_deleted == True
    await db_session.refresh(char)
    assert char.is_deleted is True
    assert char.is_active is False

    # Cleanup
    await db_session.delete(char)
    await db_session.delete(vip_user)
    await db_session.commit()


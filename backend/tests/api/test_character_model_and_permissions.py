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
    """Verify that regular non-premium users are blocked with HTTP 403 when creating characters."""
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

    res = await client.post(
        "/api/v1/characters",
        json={
            "name": "Custom Waifu",
            "title": "My Waifu",
            "system_prompt": "Prompt",
            "is_public": False,
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert res.status_code == 403
    assert "Only Premium VIP users" in res.json()["detail"]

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

    # Cleanup
    char_id = uuid.UUID(data["id"])
    char_obj = await db_session.get(Character, char_id)
    if char_obj:
        await db_session.delete(char_obj)
    await db_session.delete(vip_user)
    await db_session.commit()

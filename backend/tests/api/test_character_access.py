import pytest
from app.core.character_access import CharacterAccessPolicy
from app.models.character import Character
from app.models.user import User


def test_guest_access_featured_character_unlocked():
    """Verify featured character returns GUEST_ALLOWED and locked=False for anonymous guest."""
    char = Character(
        name="Aiko Featured Waifu",
        title="Featured Companion",
        system_prompt="Test prompt",
        is_public=True,
        is_featured=True,
        access_level="GUEST_ALLOWED",
        is_active=True,
    )
    result = CharacterAccessPolicy.evaluate(char, user=None)
    assert result["allowed"] is True
    assert result["access_code"] == "GUEST_ALLOWED"
    assert result["locked"] is False


def test_guest_access_other_character_locked():
    """Verify non-featured character returns LOGIN_REQUIRED and locked=True for anonymous guest."""
    char = Character(
        name="Reina Waifu",
        title="Anime Character",
        system_prompt="Test prompt",
        is_public=True,
        is_featured=False,
        access_level="FREE",
        is_active=True,
    )
    result = CharacterAccessPolicy.evaluate(char, user=None)
    assert result["allowed"] is False
    assert result["access_code"] == "LOGIN_REQUIRED"
    assert result["locked"] is True


def test_registered_user_free_character_unlocked():
    """Verify registered user gets ALLOWED and locked=False for FREE characters."""
    user = User(email="test@example.com", is_premium=False)
    char = Character(
        name="Reina Waifu",
        title="Anime Character",
        system_prompt="Test prompt",
        is_public=True,
        is_featured=False,
        access_level="FREE",
        is_active=True,
    )
    result = CharacterAccessPolicy.evaluate(char, user=user)
    assert result["allowed"] is True
    assert result["access_code"] == "ALLOWED"
    assert result["locked"] is False


def test_registered_user_premium_character_locked():
    """Verify non-premium registered user gets VIP_REQUIRED and locked=True for PREMIUM character."""
    user = User(email="test@example.com", is_premium=False)
    char = Character(
        name="Yuna Premium Waifu",
        title="VIP Companion",
        system_prompt="Test prompt",
        is_public=True,
        is_featured=False,
        access_level="PREMIUM",
        is_active=True,
    )
    result = CharacterAccessPolicy.evaluate(char, user=user)
    assert result["allowed"] is False
    assert result["access_code"] == "VIP_REQUIRED"
    assert result["locked"] is True


@pytest.mark.asyncio
async def test_free_user_cannot_create_conversation_with_vip_character(
    client, db_session
):
    """Verify free user attempting to create conversation with VIP_REQUIRED character gets HTTP 403."""
    from app.core.security import create_access_token
    user = User(email="free_user_access@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)

    vip_char = Character(
        name="VIP Exclusive Waifu",
        title="VIP Only",
        system_prompt="VIP prompt",
        is_public=True,
        access_level="PREMIUM",
        is_active=True,
    )
    db_session.add(vip_char)
    await db_session.commit()
    await db_session.refresh(user)
    await db_session.refresh(vip_char)

    token = create_access_token(subject=user.id)
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.post(
        "/api/v1/conversations",
        json={"character_id": str(vip_char.id)},
        headers=headers,
    )
    assert res.status_code == 403
    assert "VIP subscription required" in res.json()["detail"]


@pytest.mark.asyncio
async def test_normal_user_cannot_create_featured_character(
    client, db_session
):
    """Verify normal user attempting to create featured character has is_featured sanitized to False."""
    from app.core.security import create_access_token
    user = User(email="creator_access@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = create_access_token(subject=user.id)
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.post(
        "/api/v1/characters",
        json={
            "name": "Custom User Waifu",
            "title": "My Waifu",
            "system_prompt": "Prompt",
            "is_featured": True,
            "access_level": "GUEST_ALLOWED",
        },
        headers=headers,
    )
    assert res.status_code == 201
    data = res.json()
    assert data["is_featured"] is False
    assert data["access_level"] == "FREE"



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

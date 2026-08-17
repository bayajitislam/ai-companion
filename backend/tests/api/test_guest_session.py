import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from app.models.character import Character
from app.models.config import AppConfig


@pytest.mark.asyncio
async def test_create_guest_session_success(client: AsyncClient):
    """Verify that an anonymous guest session is created with a secure guest token."""
    res = await client.post("/api/v1/guest/session")
    assert res.status_code == 201
    data = res.json()
    assert "guest_token" in data
    assert data["guest_token"].startswith("gst_")
    assert "guest_id" in data
    assert data["guest_ai_replies_remaining"] == 1


@pytest.mark.asyncio
async def test_guest_session_returns_featured_character(client: AsyncClient, db_session: AsyncSession):
    """Verify that create_guest_session automatically returns the active featured character ID."""
    # Seed a featured character
    char = Character(
        name="Aiko Featured Waifu",
        title="Cyberpunk Companion",
        system_prompt="You are a flirty waifu.",
        greeting="Hey darling!",
        is_public=True,
        is_featured=True,
        is_active=True,
    )
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(char)

    res = await client.post("/api/v1/guest/session")
    assert res.status_code == 201
    data = res.json()
    assert data["featured_character_id"] == str(char.id)

    # Cleanup
    await db_session.delete(char)
    await db_session.commit()


@pytest.mark.asyncio
async def test_create_guest_session_disabled(client: AsyncClient, db_session: AsyncSession):
    """Verify that guest session creation returns 403 when guest_experience_enabled is False."""
    # Turn off guest experience in config
    config_res = await db_session.execute(select(AppConfig).where(AppConfig.id == 1))
    config = config_res.scalar_one_or_none()
    if not config:
        config = AppConfig(id=1, guest_experience_enabled=False)
        db_session.add(config)
    else:
        config.guest_experience_enabled = False
    await db_session.commit()

    res = await client.post("/api/v1/guest/session")
    assert res.status_code == 403
    assert "disabled" in res.json()["detail"]

    # Re-enable guest experience
    config.guest_experience_enabled = True
    await db_session.commit()

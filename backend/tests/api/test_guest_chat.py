import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.character import Character
from app.models.config import AppConfig


@pytest.mark.asyncio
async def test_guest_chat_flow(client: AsyncClient, db_session: AsyncSession):
    """Verify full guest chat trial workflow via unified conversations endpoint."""
    # 1. Seed featured waifu and non-featured waifu
    featured_char = Character(
        name="Aiko Featured Waifu",
        title="Featured Companion",
        system_prompt="You are a flirty waifu.",
        greeting="Hey darling!",
        is_public=True,
        is_featured=True,
        is_active=True,
    )
    locked_char = Character(
        name="Reina Locked Waifu",
        title="Standard Companion",
        system_prompt="You are an anime waifu.",
        greeting="Hello user!",
        is_public=True,
        is_featured=False,
        access_level="FREE",
        is_active=True,
    )
    db_session.add_all([featured_char, locked_char])
    await db_session.commit()
    await db_session.refresh(featured_char)
    await db_session.refresh(locked_char)

    # 2. Create guest session & get JWT token
    sess_res = await client.post("/api/v1/guest/session")
    assert sess_res.status_code == 201
    guest_access_token = sess_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {guest_access_token}"}

    # 3. Create conversation with locked character -> DENIED (403 Forbidden REGISTRATION_REQUIRED)
    locked_res = await client.post(
        "/api/v1/conversations",
        json={"character_id": str(locked_char.id)},
        headers=headers,
    )
    assert locked_res.status_code == 403
    assert locked_res.headers.get("X-Error-Code") == "REGISTRATION_REQUIRED"

    # 4. Create conversation with featured character -> SUCCESS (201 Created)
    conv_res = await client.post(
        "/api/v1/conversations",
        json={"character_id": str(featured_char.id)},
        headers=headers,
    )
    assert conv_res.status_code == 201
    conv_data = conv_res.json()
    assert "id" in conv_data

    # Cleanup
    await db_session.delete(featured_char)
    await db_session.delete(locked_char)
    await db_session.commit()


import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.character import Character
from app.models.user import User
from app.core.security import create_access_token


@pytest.mark.asyncio
async def test_set_featured_character_preserves_multiple_featured(
    client: AsyncClient, db_session: AsyncSession
):
    """Verify that setting a character as featured allows multiple featured waifus to coexist."""
    # Seed superuser
    admin = User(
        email="admin_featured_test@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_superuser=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    token = create_access_token(str(admin.id))

    # Seed 2 characters
    char_a = Character(
        name="Aiko",
        title="First Waifu",
        system_prompt="Prompt A",
        is_public=True,
        is_featured=True,
        is_active=True,
    )
    char_b = Character(
        name="Reina",
        title="Second Waifu",
        system_prompt="Prompt B",
        is_public=True,
        is_featured=False,
        is_active=True,
    )
    db_session.add_all([char_a, char_b])
    await db_session.commit()
    await db_session.refresh(char_a)
    await db_session.refresh(char_b)

    assert char_a.is_featured is True
    assert char_b.is_featured is False

    # Admin sets char_b as featured
    res = await client.put(
        f"/api/v1/admin/characters/{char_b.id}",
        json={"is_featured": True},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200

    await db_session.refresh(char_a)
    await db_session.refresh(char_b)

    # Both characters remain featured
    assert char_a.is_featured is True
    assert char_b.is_featured is True

    # Cleanup
    await db_session.delete(char_a)
    await db_session.delete(char_b)
    await db_session.delete(admin)
    await db_session.commit()


@pytest.mark.asyncio
async def test_inactive_character_cannot_be_featured(
    client: AsyncClient, db_session: AsyncSession
):
    """Verify that setting an inactive character as featured fails with 400 Bad Request."""
    admin = User(
        email="admin_inactive_test@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_superuser=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    token = create_access_token(str(admin.id))

    char_inactive = Character(
        name="Disabled Waifu",
        title="Inactive Companion",
        system_prompt="Prompt",
        is_public=True,
        is_featured=False,
        is_active=False,
    )
    db_session.add(char_inactive)
    await db_session.commit()
    await db_session.refresh(char_inactive)

    res = await client.put(
        f"/api/v1/admin/characters/{char_inactive.id}",
        json={"is_featured": True},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 400
    assert "Disabled or inactive" in res.json()["detail"]

    # Cleanup
    await db_session.delete(char_inactive)
    await db_session.delete(admin)
    await db_session.commit()

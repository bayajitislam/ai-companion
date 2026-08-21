import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.character import Character
from app.models.user import User
from app.core.security import create_access_token


@pytest.mark.asyncio
async def test_character_favorite_toggle_and_list_flow(
    client: AsyncClient, db_session: AsyncSession
):
    """Verify user can favorite/unfavorite a character and retrieve favorited characters list."""
    # Seed user
    user = User(
        email="favorite_test_user@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = create_access_token(str(user.id))

    # Seed 2 characters
    char_a = Character(
        name="Akari Favorite",
        title="Anime Companion",
        system_prompt="Prompt A",
        is_public=True,
        is_active=True,
    )
    char_b = Character(
        name="Luna Standard",
        title="Cyberpunk Companion",
        system_prompt="Prompt B",
        is_public=True,
        is_active=True,
    )
    db_session.add_all([char_a, char_b])
    await db_session.commit()
    await db_session.refresh(char_a)
    await db_session.refresh(char_b)

    # 1. Initial list -> is_favorite is False for both
    res_list1 = await client.get(
        "/api/v1/characters",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_list1.status_code == 200
    chars_data1 = res_list1.json()
    char_a_data1 = next(c for c in chars_data1 if c["id"] == str(char_a.id))
    assert char_a_data1["is_favorite"] is False

    # 2. Favorite char_a -> 200 OK (is_favorite: True)
    res_fav = await client.post(
        f"/api/v1/characters/{char_a.id}/favorite",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_fav.status_code == 200
    assert res_fav.json()["is_favorite"] is True

    # 3. Get user favorites list -> contains char_a
    res_my_favs = await client.get(
        "/api/v1/characters/favorites",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_my_favs.status_code == 200
    my_favs = res_my_favs.json()
    assert len(my_favs) == 1
    assert my_favs[0]["id"] == str(char_a.id)
    assert my_favs[0]["is_favorite"] is True

    # 4. Unfavorite char_a -> 200 OK (is_favorite: False)
    res_unfav = await client.post(
        f"/api/v1/characters/{char_a.id}/favorite",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_unfav.status_code == 200
    assert res_unfav.json()["is_favorite"] is False

    # Cleanup
    await db_session.delete(char_a)
    await db_session.delete(char_b)
    await db_session.delete(user)
    await db_session.commit()

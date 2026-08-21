import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_characters_empty(client: AsyncClient):
    response = await client.get("/api/v1/characters")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_create_character_unauthenticated(client: AsyncClient):
    response = await client.post(
        "/api/v1/characters",
        json={
            "name": "Luna",
            "title": "Stargazer",
            "system_prompt": "You are Luna, a curious stargazer.",
            "is_public": False,
        },
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_create_character_authenticated(client: AsyncClient, db_session):
    # Register & login User 1
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "creator@example.com",
            "password": "Password123",
            "full_name": "Character Creator",
        },
    )
    from sqlalchemy import select
    from app.models.user import User
    res = await db_session.execute(select(User).where(User.email == "creator@example.com"))
    user = res.scalar_one()
    user.is_verified = True
    user.is_premium = True
    await db_session.commit()

    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "creator@example.com", "password": "Password123"},
    )
    token = login_res.json()["access_token"]

    response = await client.post(
        "/api/v1/characters",
        json={
            "name": "Aria",
            "title": "AI Companion & Scholar",
            "description": "A wise companion who loves astrophysics.",
            "system_prompt": "You are Aria, an insightful and empathetic companion.",
            "greeting": "Greetings! What stellar mysteries shall we explore today?",
            "is_public": False,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Aria"
    assert data["title"] == "AI Companion & Scholar"
    assert data["is_public"] is False
    assert "id" in data
    assert "creator_id" in data


@pytest.mark.asyncio
async def test_get_and_update_character_permissions(client: AsyncClient, db_session):
    from sqlalchemy import select
    from app.models.user import User

    # User 1 creates character
    await client.post(
        "/api/v1/auth/register",
        json={"email": "user1@example.com", "password": "Password123"},
    )
    res1 = await db_session.execute(select(User).where(User.email == "user1@example.com"))
    u1 = res1.scalar_one()
    u1.is_verified = True
    u1.is_premium = True
    await db_session.commit()

    u1_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "user1@example.com", "password": "Password123"},
    )
    t1 = u1_login.json()["access_token"]

    create_res = await client.post(
        "/api/v1/characters",
        json={
            "name": "Orion",
            "title": "The Explorer",
            "system_prompt": "You are Orion.",
            "is_public": False,
        },
        headers={"Authorization": f"Bearer {t1}"},
    )
    char_id = create_res.json()["id"]

    # User 2 tries to update User 1's character
    await client.post(
        "/api/v1/auth/register",
        json={"email": "user2@example.com", "password": "Password123"},
    )
    res2 = await db_session.execute(select(User).where(User.email == "user2@example.com"))
    u2 = res2.scalar_one()
    u2.is_verified = True
    await db_session.commit()

    u2_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "user2@example.com", "password": "Password123"},
    )
    t2 = u2_login.json()["access_token"]

    forbidden_update = await client.put(
        f"/api/v1/characters/{char_id}",
        json={"title": "Hacked Title"},
        headers={"Authorization": f"Bearer {t2}"},
    )
    assert forbidden_update.status_code == 403

    # User 1 updates own character
    valid_update = await client.put(
        f"/api/v1/characters/{char_id}",
        json={"title": "Master Explorer"},
        headers={"Authorization": f"Bearer {t1}"},
    )
    assert valid_update.status_code == 200
    assert valid_update.json()["title"] == "Master Explorer"


@pytest.mark.asyncio
async def test_delete_character_permissions(client: AsyncClient, db_session):
    from sqlalchemy import select
    from app.models.user import User

    # User 1 creates character
    await client.post(
        "/api/v1/auth/register",
        json={"email": "deleter@example.com", "password": "Password123"},
    )
    res1 = await db_session.execute(select(User).where(User.email == "deleter@example.com"))
    u1 = res1.scalar_one()
    u1.is_verified = True
    u1.is_premium = True
    await db_session.commit()

    u1_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "deleter@example.com", "password": "Password123"},
    )
    t1 = u1_login.json()["access_token"]

    create_res = await client.post(
        "/api/v1/characters",
        json={
            "name": "Zephyr",
            "title": "Wind Spirit",
            "system_prompt": "You are Zephyr.",
            "is_public": False,
        },
        headers={"Authorization": f"Bearer {t1}"},
    )
    char_id = create_res.json()["id"]

    # User 2 tries to delete
    await client.post(
        "/api/v1/auth/register",
        json={"email": "other@example.com", "password": "Password123"},
    )
    res2 = await db_session.execute(select(User).where(User.email == "other@example.com"))
    u2 = res2.scalar_one()
    u2.is_verified = True
    await db_session.commit()

    u2_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "other@example.com", "password": "Password123"},
    )
    t2 = u2_login.json()["access_token"]

    forbidden_del = await client.delete(
        f"/api/v1/characters/{char_id}",
        headers={"Authorization": f"Bearer {t2}"},
    )
    assert forbidden_del.status_code == 403

    # User 1 deletes own character
    valid_del = await client.delete(
        f"/api/v1/characters/{char_id}",
        headers={"Authorization": f"Bearer {t1}"},
    )
    assert valid_del.status_code == 200

    # Fetch deleted character returns 404
    get_res = await client.get(
        f"/api/v1/characters/{char_id}",
        headers={"Authorization": f"Bearer {t1}"},
    )
    assert get_res.status_code == 404

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import status

from app.core.security import create_access_token
from app.models.user import User


@pytest.mark.asyncio
async def test_get_analytics_trends_1w(client: AsyncClient, db_session: AsyncSession):
    admin = User(
        email="admin_trends_test@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_superuser=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    token = create_access_token(str(admin.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.get("/api/v1/admin/analytics/trends?range=1w", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()
    assert data["range"] == "1w"
    assert isinstance(data["points"], list)
    assert len(data["points"]) == 7
    point = data["points"][0]
    assert "date_label" in point
    assert "total_users" in point
    assert "premium_users" in point
    assert "guest_sessions" in point

    await db_session.delete(admin)
    await db_session.commit()


@pytest.mark.asyncio
async def test_get_analytics_trends_1m(client: AsyncClient, db_session: AsyncSession):
    admin = User(
        email="admin_trends_1m@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_superuser=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    token = create_access_token(str(admin.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.get("/api/v1/admin/analytics/trends?range=1m", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()
    assert data["range"] == "1m"
    assert len(data["points"]) in (6, 30)

    await db_session.delete(admin)

    await db_session.commit()


@pytest.mark.asyncio
async def test_get_analytics_trends_1y(client: AsyncClient, db_session: AsyncSession):
    admin = User(
        email="admin_trends_1y@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_superuser=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    token = create_access_token(str(admin.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.get("/api/v1/admin/analytics/trends?range=1y", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()
    assert data["range"] == "1y"
    assert len(data["points"]) == 12

    await db_session.delete(admin)
    await db_session.commit()


@pytest.mark.asyncio
async def test_get_analytics_trends_5y(client: AsyncClient, db_session: AsyncSession):
    admin = User(
        email="admin_trends_5y@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_superuser=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    token = create_access_token(str(admin.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.get("/api/v1/admin/analytics/trends?range=5y", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()
    assert data["range"] == "5y"
    assert len(data["points"]) == 5

    await db_session.delete(admin)
    await db_session.commit()


@pytest.mark.asyncio
async def test_get_character_distribution(client: AsyncClient, db_session: AsyncSession):
    admin = User(
        email="admin_chardist_test@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_superuser=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    token = create_access_token(str(admin.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.get("/api/v1/admin/analytics/character-distribution", headers=headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()
    assert isinstance(data, list)

    await db_session.delete(admin)
    await db_session.commit()


import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.core.security import create_access_token
from app.models.user import User


@pytest.mark.asyncio
async def test_unified_me_endpoint_anonymous_fallback(client: AsyncClient):
    """Verify GET /api/v1/me returns anonymous guest profile without crashing when unauthenticated."""
    res = await client.get("/api/v1/me")
    assert res.status_code == 200
    data = res.json()
    assert data["is_guest"] is True
    assert data["email"] is None
    assert data["full_name"] == "Guest User"
    assert data["is_premium"] is False
    assert data["remaining_messages_today"] >= 0


@pytest.mark.asyncio
async def test_unified_me_endpoint_guest_token(client: AsyncClient):
    """Verify GET /api/v1/me with X-Guest-Token header returns guest session usage."""
    # 1. Create Guest Session
    sess_res = await client.post("/api/v1/guest/session")
    assert sess_res.status_code == 201
    guest_token = sess_res.json()["guest_token"]

    # 2. Call GET /api/v1/me with X-Guest-Token header
    res = await client.get("/api/v1/me", headers={"X-Guest-Token": guest_token})
    assert res.status_code == 200
    data = res.json()
    assert data["is_guest"] is True
    assert data["guest_token"] == guest_token
    assert data["guest_session_id"] is not None
    assert data["is_converted_guest"] is False


@pytest.mark.asyncio
async def test_unified_me_endpoint_registered_user(client: AsyncClient, db_session):
    """Verify GET /api/v1/me for authenticated registered user returns full quota and premium status."""
    user = User(
        email="me_registered@example.com",
        hashed_password="hashed_pwd",
        full_name="Alice Stargazer",
        is_active=True,
        is_verified=True,
        is_premium=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = create_access_token(str(user.id))

    res = await client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    data = res.json()
    assert data["id"] == str(user.id)
    assert data["is_guest"] is False
    assert data["email"] == "me_registered@example.com"
    assert data["full_name"] == "Alice Stargazer"
    assert data["is_verified"] is True
    assert data["is_premium"] is True
    assert data["rewarded_ads_enabled"] is True

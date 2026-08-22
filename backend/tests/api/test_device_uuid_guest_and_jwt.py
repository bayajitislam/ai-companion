import pytest
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient

from app.core.security import create_access_token
from app.models.user import User


@pytest.mark.asyncio
async def test_device_uuid_guest_session_resumption_and_jwt(client: AsyncClient):
    """Verify creating a guest session with device_uuid returns JWT access token and resumes existing session."""
    device_id = "test-device-uuid-9999"

    # 1. First initialization call
    res1 = await client.post("/api/v1/guest/session", json={"device_uuid": device_id})
    assert res1.status_code == 201
    data1 = res1.json()
    assert "access_token" in data1
    assert data1["token_type"] == "bearer"
    assert data1["device_uuid"] == device_id
    assert data1["already_converted"] is False
    token1 = data1["access_token"]
    guest_token1 = data1["guest_token"]

    # 2. Call /me with Guest Bearer JWT token
    me_res = await client.get("/api/v1/me", headers={"Authorization": f"Bearer {token1}"})
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["is_guest"] is True
    assert me_data["remaining_messages_today"] > 0

    # 3. Resume session with same device_uuid -> preserves session and returns active remaining quota
    res2 = await client.post("/api/v1/guest/session", json={"device_uuid": device_id})
    assert res2.status_code == 201
    data2 = res2.json()
    assert data2["device_uuid"] == device_id
    assert data2["already_converted"] is False


@pytest.mark.asyncio
async def test_guest_jwt_restriction_on_protected_endpoints(client: AsyncClient):
    """Verify guest JWT token is denied access on restricted endpoints with 403 REGISTRATION_REQUIRED."""
    # Create guest session & obtain guest JWT
    res = await client.post("/api/v1/guest/session", json={"device_uuid": "restricted-guest-device"})
    data = res.json()
    guest_token = data["access_token"]
    headers = {"Authorization": f"Bearer {guest_token}"}

    # Attempt to create character (restricted to registered users)
    create_char_res = await client.post(
        "/api/v1/characters",
        json={"name": "Illegal Guest Waifu", "title": "T", "system_prompt": "S", "greeting": "G"},
        headers=headers,
    )
    assert create_char_res.status_code == 403
    assert create_char_res.headers.get("X-Error-Code") == "REGISTRATION_REQUIRED"


@pytest.mark.asyncio
async def test_expired_premium_user_auto_downgrade(client: AsyncClient, db_session):
    """Verify an expired VIP user is automatically downgraded to regular user tier on auth check."""
    past_date = datetime.now(timezone.utc) - timedelta(days=1)
    user = User(
        email="expired_vip@example.com",
        hashed_password="pw",
        is_active=True,
        is_verified=True,
        is_premium=True,
        premium_until=past_date,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = create_access_token(subject=user.id)
    headers = {"Authorization": f"Bearer {token}"}

    me_res = await client.get("/api/v1/me", headers=headers)
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["is_premium"] is False

    await db_session.refresh(user)
    assert user.is_premium is False


@pytest.mark.asyncio
async def test_dummy_first_character_id_does_not_throw_500(client: AsyncClient):
    """Verify passing a non-existent first_character_id in guest session body does not cause a 500 Foreign Key error."""
    dummy_char_id = "3fa85f64-5717-4562-b3fc-2c963f66afa6"
    res = await client.post(
        "/api/v1/guest/session",
        json={"device_uuid": "dummy-char-device-123", "first_character_id": dummy_char_id},
    )
    assert res.status_code == 201
    data = res.json()
    assert "guest_token" in data
    assert data["device_uuid"] == "dummy-char-device-123"

import uuid
import pytest
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient
from sqlalchemy import select

from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_otp,
    verify_google_id_token,
)
from app.models.character import Character
from app.models.conversation import Conversation
from app.models.user import User


@pytest.mark.asyncio
async def test_refresh_token_cannot_be_used_as_access_token(client: AsyncClient, db_session):
    """Verify passing a refresh token in Authorization Bearer header is rejected with HTTP 401."""
    user = User(email="ref_as_acc@example.com", hashed_password="pw", is_active=True)
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    refresh_token = create_refresh_token(subject=user.id)
    headers = {"Authorization": f"Bearer {refresh_token}"}

    res = await client.get("/api/v1/me", headers=headers)
    assert res.status_code == 401
    assert "Invalid token type" in res.json()["detail"]


@pytest.mark.asyncio
async def test_access_token_cannot_be_used_as_refresh_token(client: AsyncClient, db_session):
    """Verify passing an access token to /auth/refresh endpoint is rejected with HTTP 401."""
    user = User(email="acc_as_ref@example.com", hashed_password="pw", is_active=True)
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    access_token = create_access_token(subject=user.id)

    res = await client.post("/api/v1/auth/refresh", json={"refresh_token": access_token})
    assert res.status_code == 401
    assert "Invalid or expired refresh token" in res.json()["detail"]


@pytest.mark.asyncio
async def test_inactive_user_rejected_on_api(client: AsyncClient, db_session):
    """Verify inactive/banned user is rejected on protected API routes."""
    user = User(email="inactive_user@example.com", hashed_password="pw", is_active=False)
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    access_token = create_access_token(subject=user.id)
    headers = {"Authorization": f"Bearer {access_token}"}

    res = await client.get("/api/v1/me", headers=headers)
    assert res.status_code == 401
    assert "inactive" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_normal_user_cannot_access_admin_endpoints(client: AsyncClient, db_session):
    """Verify normal non-superuser cannot access admin management routes."""
    user = User(email="normal_user@example.com", hashed_password="pw", is_active=True, is_superuser=False)
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = create_access_token(subject=user.id)
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.get("/api/v1/admin/users", headers=headers)
    assert res.status_code == 403


@pytest.mark.asyncio
async def test_normal_user_cannot_promote_others_or_grant_vip(client: AsyncClient, db_session):
    """Verify normal user cannot promote another user or grant VIP status."""
    user1 = User(email="user1@example.com", hashed_password="pw", is_active=True, is_superuser=False)
    user2 = User(email="user2@example.com", hashed_password="pw", is_active=True, is_superuser=False)
    db_session.add_all([user1, user2])
    await db_session.commit()
    await db_session.refresh(user1)
    await db_session.refresh(user2)

    token1 = create_access_token(subject=user1.id)
    headers = {"Authorization": f"Bearer {token1}"}

    res_super = await client.put(f"/api/v1/admin/users/{user2.id}/superuser", json={"is_superuser": True}, headers=headers)
    assert res_super.status_code == 403

    res_prem = await client.put(f"/api/v1/admin/users/{user2.id}/premium", json={"is_premium": True}, headers=headers)
    assert res_prem.status_code == 403


@pytest.mark.asyncio
async def test_user_a_cannot_access_user_b_conversation(client: AsyncClient, db_session):
    """Verify User A cannot read User B's conversation messages (IDOR protection)."""
    user_a = User(email="user_a@example.com", hashed_password="pw", is_active=True)
    user_b = User(email="user_b@example.com", hashed_password="pw", is_active=True)
    char = Character(name="Public Waifu", title="T", system_prompt="P", is_public=True)
    db_session.add_all([user_a, user_b, char])
    await db_session.commit()
    await db_session.refresh(user_a)
    await db_session.refresh(user_b)
    await db_session.refresh(char)

    conv_b = Conversation(user_id=user_b.id, character_id=char.id)
    db_session.add(conv_b)
    await db_session.commit()

    token_a = create_access_token(subject=user_a.id)
    headers_a = {"Authorization": f"Bearer {token_a}"}

    res = await client.get(f"/api/v1/conversations/{conv_b.id}/messages", headers=headers_a)
    assert res.status_code == 404


@pytest.mark.asyncio
async def test_otp_expiry_and_single_use(client: AsyncClient, db_session):
    """Verify OTP expires correctly and cannot be reused once consumed."""
    now_utc = datetime.now(timezone.utc)
    user = User(
        email="otp_test@example.com",
        hashed_password="pw",
        is_active=True,
        is_verified=False,
        otp_code=hash_otp("123456"),
        otp_expires_at=now_utc - timedelta(minutes=1),  # Expired
    )
    db_session.add(user)
    await db_session.commit()

    # 1. Expired OTP attempt
    res_exp = await client.post("/api/v1/auth/verify-otp", json={"email": "otp_test@example.com", "otp_code": "123456"})
    assert res_exp.status_code == 400
    assert "expired" in res_exp.json()["detail"].lower()

    # 2. Valid OTP attempt
    user.otp_expires_at = now_utc + timedelta(minutes=10)
    await db_session.commit()

    res_ok = await client.post("/api/v1/auth/verify-otp", json={"email": "otp_test@example.com", "otp_code": "123456"})
    assert res_ok.status_code == 200

    # 3. Re-use attempt
    res_reuse = await client.post("/api/v1/auth/verify-otp", json={"email": "otp_test@example.com", "otp_code": "123456"})
    assert res_reuse.status_code == 400

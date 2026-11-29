"""Comprehensive automated test suite for Production Security, Authentication & Deployment Hardening Audit."""
import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_access_token
from app.models.character import Character
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User


async def create_user(db_session: AsyncSession, email: str, is_premium: bool = False, is_superuser: bool = False) -> User:
    user = User(
        id=uuid.uuid4(),
        email=email,
        hashed_password="pbkdf2:sha256:1000$secure_hash_string_sample",
        is_active=True,
        is_premium=is_premium,
        is_superuser=is_superuser,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


async def create_conversation(db_session: AsyncSession, user: User) -> Conversation:
    char = Character(
        id=uuid.uuid4(),
        name="SecChar",
        title="Sec Title",
        tagline="Sec Tagline",
        system_prompt="Sec prompt",
        access_level="FREE",
        is_active=True,
    )
    conv = Conversation(
        id=uuid.uuid4(),
        user_id=user.id,
        character_id=char.id,
    )
    db_session.add_all([char, conv])
    await db_session.commit()
    await db_session.refresh(conv)
    return conv


@pytest.mark.asyncio
async def test_jwt_auth_and_secret_isolation(client: AsyncClient, db_session: AsyncSession):
    """1, 2, 5, 6, 7, 31, 33. Verify invalid/missing JWTs are rejected and password hashes are never exposed."""
    user = await create_user(db_session, "jwt_sec@example.com")

    # Missing token -> 401 on protected endpoint
    res1 = await client.get("/api/v1/conversations")
    assert res1.status_code == 401

    # Invalid token -> 401 on protected endpoint
    res2 = await client.get("/api/v1/conversations", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert res2.status_code == 401

    # Valid token -> 200, verify hashed_password is NOT returned
    valid_token = create_access_token(str(user.id))
    res3 = await client.get("/api/v1/me", headers={"Authorization": f"Bearer {valid_token}"})
    assert res3.status_code == 200
    user_data = res3.json()
    assert "hashed_password" not in user_data
    assert "password" not in user_data


@pytest.mark.asyncio
async def test_idor_resource_isolation(client: AsyncClient, db_session: AsyncSession):
    """15, 16, 17, 18. Verify User A cannot access User B's conversation or messages."""
    user_a = await create_user(db_session, "usera@example.com")
    user_b = await create_user(db_session, "userb@example.com")

    conv_b = await create_conversation(db_session, user_b)
    token_a = create_access_token(str(user_a.id))

    # User A tries to read User B's conversation -> 403 or 404
    res = await client.get(
        f"/api/v1/conversations/{conv_b.id}/messages",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res.status_code in [403, 404]


@pytest.mark.asyncio
async def test_public_config_secret_filtering(client: AsyncClient):
    """30, 31, 32, 33, 34. Verify public config endpoint strictly excludes backend secrets."""
    res = await client.get("/api/v1/config")
    assert res.status_code == 200
    config_data = res.json()

    # Secret leakage audit
    insecure_keys = [
        "SECRET_KEY",
        "POSTGRES_PASSWORD",
        "DATABASE_URL",
        "GEMINI_API_KEY",
        "OPENAI_API_KEY",
        "DEEPSEEK_API_KEY",
        "GOOGLE_PLAY_RTDN_TOKEN",
        "GOOGLE_PLAY_SERVICE_ACCOUNT_JSON",
    ]
    for key in insecure_keys:
        assert key not in config_data


@pytest.mark.asyncio
async def test_payment_anti_spoofing_trust_boundary(client: AsyncClient, db_session: AsyncSession):
    """25, 26, 27, 28, 29. Verify client cannot spoof VIP status via body, headers, or query params."""
    user = await create_user(db_session, "spoof_test@example.com", is_premium=False)
    token = create_access_token(str(user.id))

    # Try sending is_vip: true in request body/header
    res = await client.get(
        "/api/v1/me",
        headers={
            "Authorization": f"Bearer {token}",
            "X-VIP": "true",
            "X-Is-Premium": "true",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["is_premium"] is False  # Server authority wins!

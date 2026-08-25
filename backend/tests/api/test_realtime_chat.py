import json
import uuid
import pytest
from httpx import AsyncClient
from unittest.mock import patch

from app.api.v1.endpoints.websocket import get_ws_auth_context
from app.core.security import create_access_token, create_guest_access_token
from app.models.character import Character
from app.models.conversation import Conversation
from app.models.guest import GuestSession
from app.models.user import User


@pytest.mark.asyncio
async def test_stream_messages_sse(client: AsyncClient, db_session):
    """Verify SSE message streaming endpoint returns text/event-stream chunks."""
    user = User(
        email="ssestream@example.com",
        hashed_password="hashed_password_123",
        is_active=True,
        is_verified=True,
        is_premium=True,
    )
    char = Character(name="SSEBot", title="Streamer", system_prompt="Prompt", is_public=False)
    db_session.add_all([user, char])
    await db_session.commit()
    await db_session.refresh(user)
    await db_session.refresh(char)

    conv = Conversation(user_id=user.id, character_id=char.id)
    db_session.add(conv)
    await db_session.commit()
    await db_session.refresh(conv)

    token = create_access_token(subject=user.id)
    headers = {"Authorization": f"Bearer {token}"}

    async def mock_stream(*args, **kwargs):
        if "usage_out" in kwargs and isinstance(kwargs["usage_out"], dict):
            kwargs["usage_out"].update({
                "status": "success",
                "tokens_used": 10,
                "input_tokens": 5,
                "output_tokens": 5,
                "cost_usd": 0.000005,
                "input_price_per_1m": 0.25,
                "output_price_per_1m": 1.50,
            })
        yield "Hello "
        yield "world!"

    with patch("app.services.conversation_generation_service.generate_companion_ai_response_stream", side_effect=mock_stream):
        stream_res = await client.post(
            f"/api/v1/conversations/{conv.id}/messages/stream",
            json={"content": "Hello via SSE stream!"},
            headers=headers,
        )
        assert stream_res.status_code == 200
        assert "text/event-stream" in stream_res.headers["content-type"]
        body_text = stream_res.text
        assert "chunk" in body_text
        assert "done" in body_text


@pytest.mark.asyncio
async def test_websocket_auth_context_resolution(db_session):
    """Verify WebSocket authentication context resolution for users, guests, and invalid tokens."""
    # 1. Invalid or missing token
    assert await get_ws_auth_context(None, db_session) is None
    assert await get_ws_auth_context("invalid_token_xyz", db_session) is None

    # 2. Valid Registered User
    user = User(
        email="wsauth@example.com",
        hashed_password="pw",
        is_active=True,
        is_verified=True,
        is_premium=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    user_token = create_access_token(subject=user.id)
    auth_ctx = await get_ws_auth_context(user_token, db_session)
    assert auth_ctx is not None
    assert auth_ctx.is_guest is False
    assert auth_ctx.user.id == user.id
    assert auth_ctx.role_tier == "premium"

    # 3. Valid Guest Session
    from datetime import datetime, timezone, timedelta
    guest = GuestSession(
        device_uuid="ws-guest-device-1",
        guest_token_hash="dummy_hash_for_test_123",
        expires_at=datetime.now(timezone.utc) + timedelta(days=30),
    )
    db_session.add(guest)
    await db_session.commit()
    await db_session.refresh(guest)

    guest_token = create_guest_access_token(guest_id=str(guest.id), guest_token="raw_guest_token_123")
    guest_ctx = await get_ws_auth_context(guest_token, db_session)
    assert guest_ctx is not None
    assert guest_ctx.is_guest is True
    assert guest_ctx.guest_session.id == guest.id
    assert guest_ctx.role_tier == "guest"

import json
import uuid
import pytest
from httpx import AsyncClient
from unittest.mock import patch

from app.api.v1.endpoints.websocket import get_ws_auth_context, websocket_chat_endpoint
from app.core.security import create_access_token, create_guest_access_token
from app.models.character import Character
from app.models.conversation import Conversation
from app.models.guest import GuestSession
from app.models.user import User


class MockWebSocket:
    def __init__(self, incoming_messages):
        self.incoming = list(incoming_messages)
        self.sent = []
        self.accepted = False
        self.closed = False
        self.close_code = None

    async def accept(self):
        self.accepted = True

    async def receive_text(self):
        if not self.incoming:
            from fastapi import WebSocketDisconnect
            raise WebSocketDisconnect()
        return self.incoming.pop(0)

    async def send_json(self, data):
        self.sent.append(data)

    async def close(self, code=1000):
        self.closed = True
        self.close_code = code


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


@pytest.mark.asyncio
async def test_websocket_in_band_auth_and_messaging(db_session):
    """Verify WebSocket connection with in-band auth frame payload."""
    user = User(
        email="wsinband@example.com",
        hashed_password="pw",
        is_active=True,
        is_verified=True,
        is_premium=True,
    )
    char = Character(name="WSChar", title="Char", system_prompt="Prompt", is_public=False)
    db_session.add_all([user, char])
    await db_session.commit()
    await db_session.refresh(user)
    await db_session.refresh(char)

    conv = Conversation(user_id=user.id, character_id=char.id)
    db_session.add(conv)
    await db_session.commit()
    await db_session.refresh(conv)

    token = create_access_token(subject=user.id)

    # Prepare Mock WebSocket with auth frame then message frame
    mock_ws = MockWebSocket([
        json.dumps({"type": "auth", "token": token}),
        json.dumps({"content": "Hello via in-band authenticated WS!"}),
    ])

    async def mock_stream(*args, **kwargs):
        if "usage_out" in kwargs and isinstance(kwargs["usage_out"], dict):
            kwargs["usage_out"].update({
                "status": "success",
                "tokens_used": 15,
                "input_tokens": 8,
                "output_tokens": 7,
                "cost_usd": 0.00001,
                "input_price_per_1m": 0.25,
                "output_price_per_1m": 1.50,
            })
        yield "AI "
        yield "response payload"

    with patch("app.services.conversation_generation_service.generate_companion_ai_response_stream", side_effect=mock_stream):
        await websocket_chat_endpoint(
            websocket=mock_ws,  # type: ignore
            conversation_id=conv.id,
            db=db_session,
        )

    assert mock_ws.accepted is True
    # Verify sent responses
    assert len(mock_ws.sent) >= 3
    assert mock_ws.sent[0]["type"] == "authenticated"
    assert mock_ws.sent[1]["type"] == "chunk"
    assert mock_ws.sent[1]["content"] == "AI "
    assert mock_ws.sent[2]["type"] == "chunk"
    assert mock_ws.sent[2]["content"] == "response payload"
    assert mock_ws.sent[3]["type"] == "done"
    assert mock_ws.sent[3]["tokens_used"] == 15


@pytest.mark.asyncio
async def test_websocket_unauthenticated_rejected(db_session):
    """Verify WebSocket closes connection if first frame is not valid auth."""
    char = Character(name="WSChar2", title="Char", system_prompt="Prompt", is_public=False)
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(char)

    conv = Conversation(user_id=uuid.uuid4(), character_id=char.id)
    db_session.add(conv)
    await db_session.commit()
    await db_session.refresh(conv)

    mock_ws = MockWebSocket([
        json.dumps({"content": "Trying to chat without auth"}),
    ])

    await websocket_chat_endpoint(
        websocket=mock_ws,  # type: ignore
        conversation_id=conv.id,
        db=db_session,
    )

    assert mock_ws.accepted is True
    assert len(mock_ws.sent) == 1
    assert mock_ws.sent[0]["type"] == "error"
    assert mock_ws.sent[0]["message"] == "Authentication required"
    assert mock_ws.closed is True
    assert mock_ws.close_code == 1008


@pytest.mark.asyncio
async def test_websocket_message_rate_limiting_cooldown(db_session):
    """Verify WebSocket enforces a 2.0s cooldown between successive user messages."""
    user = User(
        email="cooldown_ws@example.com",
        hashed_password="pw",
        is_active=True,
        is_verified=True,
        is_premium=True,
    )
    char = Character(name="CooldownChar", title="Char", system_prompt="Prompt", is_public=False)
    db_session.add_all([user, char])
    await db_session.commit()
    await db_session.refresh(user)
    await db_session.refresh(char)

    conv = Conversation(user_id=user.id, character_id=char.id)
    db_session.add(conv)
    await db_session.commit()
    await db_session.refresh(conv)

    token = create_access_token(subject=user.id)

    mock_ws = MockWebSocket([
        json.dumps({"type": "auth", "token": token}),
        json.dumps({"content": "First message"}),
        json.dumps({"content": "Immediate second message (spam)"}),
    ])

    async def mock_stream(*args, **kwargs):
        if "usage_out" in kwargs and isinstance(kwargs["usage_out"], dict):
            kwargs["usage_out"].update({
                "status": "success",
                "tokens_used": 10,
            })
        yield "Response"

    with patch("app.services.conversation_generation_service.generate_companion_ai_response_stream", side_effect=mock_stream):
        await websocket_chat_endpoint(
            websocket=mock_ws,  # type: ignore
            conversation_id=conv.id,
            db=db_session,
        )

    assert mock_ws.accepted is True
    # Find cooldown error message
    error_frames = [f for f in mock_ws.sent if f.get("type") == "error"]
    assert len(error_frames) >= 1
    assert "Please wait" in error_frames[0]["message"]


@pytest.mark.asyncio
async def test_websocket_banned_ip_rejected(db_session):
    """Verify WebSocket connection is immediately closed without accepting if client IP is banned."""
    from app.core.ip_guard import IPGuardMiddleware

    banned_ip = "198.51.100.88"
    IPGuardMiddleware._banned_ips.add(banned_ip)

    class MockBannedWebSocket(MockWebSocket):
        def __init__(self):
            super().__init__([])
            self.client = type("Client", (), {"host": banned_ip})()

    mock_ws = MockBannedWebSocket()
    try:
        await websocket_chat_endpoint(
            websocket=mock_ws,  # type: ignore
            conversation_id=uuid.uuid4(),
            db=db_session,
        )
        assert mock_ws.accepted is False
        assert mock_ws.closed is True
    finally:
        IPGuardMiddleware._banned_ips.remove(banned_ip)


@pytest.mark.asyncio
async def test_websocket_normalizes_ai_error_and_logs_admin_telemetry(db_session):
    """Verify WebSocket returns a normalized user error while persisting raw AI error to Admin Telemetry."""
    from sqlalchemy import select
    from app.models.system_error_log import SystemErrorLog

    user = User(email="ws_err_telemetry@example.com", hashed_password="pw", is_active=True, is_verified=True)
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    char = Character(
        name="Aiko",
        title="Companion",
        tagline="Tag",
        system_prompt="Prompt",
        is_active=True,
    )
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(char)

    conv = Conversation(user_id=user.id, character_id=char.id)
    db_session.add(conv)
    await db_session.commit()
    await db_session.refresh(conv)

    token = create_access_token(subject=user.id)
    mock_ws = MockWebSocket([
        json.dumps({"type": "auth", "token": token}),
        json.dumps({"content": "Hello Aiko"}),
    ])

    raw_provider_err = "404 NOT_FOUND. {'error': {'code': 404, 'message': 'models/gemini-2.0-flash is no longer available'}}"

    async def failing_stream(*args, **kwargs):
        raise RuntimeError(raw_provider_err)
        yield ""

    with patch("app.services.conversation_generation_service.generate_companion_ai_response_stream", side_effect=failing_stream):
        await websocket_chat_endpoint(
            websocket=mock_ws,  # type: ignore
            conversation_id=conv.id,
            db=db_session,
        )

    error_frames = [f for f in mock_ws.sent if f.get("type") == "error"]
    assert len(error_frames) == 1
    assert error_frames[0]["error_code"] == "AI_GENERATION_FAILED"
    assert "404" not in error_frames[0]["message"]
    assert "gemini-2.0-flash" not in error_frames[0]["message"]
    assert "NOT_FOUND" not in error_frames[0]["message"]

    logs = (await db_session.execute(select(SystemErrorLog))).scalars().all()
    assert len(logs) == 1
    assert logs[0].error_type == "ai_provider_error"
    assert logs[0].user_email == "ws_err_telemetry@example.com"
    assert "gemini-2.0-flash" in logs[0].message

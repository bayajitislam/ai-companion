import json
import uuid
import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient

from app.api.deps import get_db
from app.main import app
from tests.conftest import override_get_db


@pytest.mark.asyncio
async def test_stream_messages_sse(client: AsyncClient, db_session):
    # Register & Login User
    await client.post(
        "/api/v1/auth/register",
        json={"email": "ssestream@example.com", "password": "Password123"},
    )
    from sqlalchemy import select
    from app.models.user import User
    res = await db_session.execute(select(User).where(User.email == "ssestream@example.com"))
    user = res.scalar_one()
    user.is_verified = True
    user.is_premium = True
    await db_session.commit()

    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "ssestream@example.com", "password": "Password123"},
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create character
    char_res = await client.post(
        "/api/v1/characters",
        json={"name": "SSEBot", "title": "Streamer", "system_prompt": "Prompt", "is_public": False},
        headers=headers,
    )
    char_id = char_res.json()["id"]

    # Create conversation
    conv_res = await client.post(
        "/api/v1/conversations",
        json={"character_id": char_id},
        headers=headers,
    )
    conv_id = conv_res.json()["id"]

    async def mock_stream(*args, **kwargs):
        yield "Hello "
        yield "world!"

    from unittest.mock import patch
    with patch("app.api.v1.endpoints.conversations.generate_companion_ai_response_stream", side_effect=mock_stream):
        # POST stream message
        stream_res = await client.post(
            f"/api/v1/conversations/{conv_id}/messages/stream",
            json={"content": "Hello via SSE stream!"},
            headers=headers,
        )
        assert stream_res.status_code == 200
        assert "text/event-stream" in stream_res.headers["content-type"]
        body_text = stream_res.text
        assert "chunk" in body_text
        assert "done" in body_text


def test_websocket_chat_streaming():
    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)
    unique_email = f"wsuser_{uuid.uuid4().hex[:8]}@example.com"

    try:
        # Register user
        reg_res = test_client.post(
            "/api/v1/auth/register",
            json={"email": unique_email, "password": "Password123"},
        )
        assert reg_res.status_code == 201

        # Mark user verified in DB for test
        import asyncio
        from sqlalchemy import select
        from app.models.user import User
        from tests.conftest import TestingSessionLocal

        async def _verify():
            async with TestingSessionLocal() as session:
                res = await session.execute(select(User).where(User.email == unique_email))
                u = res.scalar_one()
                u.is_verified = True
                u.is_premium = True
                await session.commit()

        asyncio.run(_verify())

        # Login user
        login_res = test_client.post(
            "/api/v1/auth/login",
            json={"email": unique_email, "password": "Password123"},
        )
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Create character
        char_res = test_client.post(
            "/api/v1/characters",
            json={"name": "WSBot", "title": "WebSocket Character", "system_prompt": "Prompt", "is_public": False},
            headers=headers,
        )
        char_id = char_res.json()["id"]

        # Create conversation
        conv_res = test_client.post(
            "/api/v1/conversations",
            json={"character_id": char_id},
            headers=headers,
        )
        conv_id = conv_res.json()["id"]

        async def mock_stream_ws(*args, **kwargs):
            yield "WebSocket "
            yield "response!"

        from unittest.mock import patch
        with patch("app.api.v1.endpoints.websocket.generate_companion_ai_response_stream", side_effect=mock_stream_ws):
            # Connect to WebSocket
            with test_client.websocket_connect(f"/api/v1/ws/conversations/{conv_id}?token={token}") as websocket:
                websocket.send_json({"content": "Hello real-time WebSocket!"})
                
                chunks = []
                done_received = False

                while not done_received:
                    data = websocket.receive_json()
                    if data["type"] == "chunk":
                        chunks.append(data["content"])
                    elif data["type"] == "done":
                        done_received = True
                        assert "message_id" in data
                        assert "full_content" in data

                assert len(chunks) > 0
    finally:
        app.dependency_overrides.clear()

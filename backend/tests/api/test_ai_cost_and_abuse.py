import uuid
import pytest
from unittest.mock import patch
from httpx import AsyncClient
from sqlalchemy import select

from app.core.security import create_access_token
from app.models.character import Character
from app.models.config import AppConfig
from app.models.conversation import Conversation
from app.models.guest import GuestSession
from app.api.v1.endpoints.guest import hash_guest_token
from app.models.user import User
from app.services.ai_gateway import generate_companion_ai_response, generate_companion_ai_response_stream
from app.services.gemini import summarize_conversation_history


@pytest.mark.asyncio
async def test_kill_switch_blocks_ai_gateway_calls():
    """Verify kill switch blocks AI gateway direct calls."""
    config = AppConfig(id=1, ai_generation_enabled=False)
    with pytest.raises(RuntimeError) as exc_info:
        await generate_companion_ai_response(
            provider="gemini",
            model_name="gemini-3.5-flash",
            system_prompt="Test",
            character_name="TestChar",
            message_history=[],
            user_message="Hi",
            config=config,
        )
    assert "disabled by system administrator" in str(exc_info.value)

    with pytest.raises(RuntimeError) as stream_exc_info:
        async for _ in generate_companion_ai_response_stream(
            provider="gemini",
            model_name="gemini-3.5-flash",
            system_prompt="Test",
            character_name="TestChar",
            message_history=[],
            user_message="Hi",
            config=config,
        ):
            pass
    assert "disabled by system administrator" in str(stream_exc_info.value)


@pytest.mark.asyncio
async def test_kill_switch_blocks_guest_chat(client: AsyncClient, db_session):
    """Verify kill switch blocks guest chat with HTTP 503."""
    config_res = await db_session.execute(select(AppConfig).where(AppConfig.id == 1))
    app_config = config_res.scalar_one_or_none()
    if not app_config:
        app_config = AppConfig(id=1, ai_generation_enabled=False)
        db_session.add(app_config)
    else:
        app_config.ai_generation_enabled = False
    await db_session.commit()

    char = Character(name="Guest Waifu", title="Title", system_prompt="Prompt", is_public=True, is_featured=True)
    db_session.add(char)
    await db_session.commit()

    sess_res = await client.post("/api/v1/guest/session")
    access_token = sess_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    conv_res = await client.post(
        "/api/v1/conversations",
        json={"character_id": str(char.id)},
        headers=headers,
    )
    assert conv_res.status_code == 201
    conv_id = conv_res.json()["id"]

    chat_res = await client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        json={"content": "Hello"},
        headers=headers,
    )
    assert chat_res.status_code == 503
    assert "temporarily paused" in chat_res.json()["detail"]

    # Restore kill switch
    app_config.ai_generation_enabled = True
    await db_session.commit()


@pytest.mark.asyncio
async def test_oversized_message_rejected(client: AsyncClient, db_session):
    """Verify messages > 2000 characters are rejected with HTTP 422 schema validation error."""
    user = User(email="size_test@example.com", hashed_password="pw", is_active=True)
    db_session.add(user)
    char = Character(name="Size Waifu", title="Title", system_prompt="Prompt", is_public=True)
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(user)
    await db_session.refresh(char)

    conv = Conversation(user_id=user.id, character_id=char.id)
    db_session.add(conv)
    await db_session.commit()
    await db_session.refresh(conv)

    token = create_access_token(subject=user.id)
    headers = {"Authorization": f"Bearer {token}"}

    oversized_msg = "A" * 10005
    res = await client.post(
        f"/api/v1/conversations/{conv.id}/messages",
        json={"content": oversized_msg},
        headers=headers,
    )
    assert res.status_code in [400, 422]


@pytest.mark.asyncio
async def test_idempotency_prevents_duplicate_ai_generation(client: AsyncClient, db_session):
    """Verify repeating identical idempotency_key returns cached assistant response without duplicate AI billing."""
    config_res = await db_session.execute(select(AppConfig).where(AppConfig.id == 1))
    app_config = config_res.scalar_one_or_none()
    if not app_config:
        app_config = AppConfig(id=1, ai_generation_enabled=True)
        db_session.add(app_config)
    else:
        app_config.ai_generation_enabled = True
    await db_session.commit()

    user = User(email="idempotent@example.com", hashed_password="pw", is_active=True)
    db_session.add(user)
    char = Character(name="Idempotent Waifu", title="Title", system_prompt="Prompt", is_public=True)
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(user)
    await db_session.refresh(char)

    conv = Conversation(user_id=user.id, character_id=char.id)
    db_session.add(conv)
    await db_session.commit()
    await db_session.refresh(conv)

    token = create_access_token(subject=user.id)
    headers = {"Authorization": f"Bearer {token}"}
    key = f"idem_{uuid.uuid4().hex}"

    with patch("app.services.conversation_generation_service.generate_companion_ai_response") as mock_ai:
        mock_ai.return_value = {
            "provider": "gemini",
            "content": "First response",
            "tokens_used": 10,
            "input_tokens": 5,
            "output_tokens": 5,
            "model_used": "gemini-3.1-flash-lite",
            "cost_usd": 0.000005,
            "status": "success",
            "usage_source": "provider",
            "input_price_per_1m": 0.25,
            "output_price_per_1m": 1.50,
        }

        # 1. First Call
        res1 = await client.post(
            f"/api/v1/conversations/{conv.id}/messages",
            json={"content": "Hello Aiko", "idempotency_key": key},
            headers=headers,
        )
        assert res1.status_code == 201
        assert res1.json()["content"] == "First response"
        assert mock_ai.call_count == 1

        # 2. Retry Call with same idempotency_key
        res2 = await client.post(
            f"/api/v1/conversations/{conv.id}/messages",
            json={"content": "Hello Aiko", "idempotency_key": key},
            headers=headers,
        )
        assert res2.status_code == 201
        assert res2.json()["content"] == "First response"
        # Mock AI provider should NOT be called a second time
        assert mock_ai.call_count == 1


@pytest.mark.asyncio
async def test_summarization_failure_does_not_crash():
    """Verify memory summarization failure returns fallback without raising uncaught exception."""
    with patch("google.genai.Client", side_effect=Exception("Summarization API error")):
        summary = await summarize_conversation_history(
            character_name="Aiko",
            system_prompt="Prompt",
            existing_summary="Past memory.",
            messages_to_summarize=[{"sender": "user", "content": "I like gaming."}],
        )
        assert summary is not None
        assert "Aiko" in summary or "gaming" in summary

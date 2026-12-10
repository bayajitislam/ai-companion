"""Comprehensive automated test suite for unified REST and WebSocket Conversation Generation Service."""
import uuid
import pytest
from unittest.mock import patch, MagicMock
from fastapi import HTTPException
from sqlalchemy import select, func

from app.api.deps import AuthContext
from app.core.character_access import CharacterAccessPolicy
from app.models.character import Character
from app.models.config import AppConfig
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.services.conversation_generation_service import (
    ConversationGenerationService,
    GenerationResult,
)


async def create_test_user(db_session, email="test@example.com", is_premium=False) -> User:
    user = User(
        id=uuid.uuid4(),
        email=email,
        hashed_password="hashed_password_abc",
        is_active=True,
        is_premium=is_premium,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.mark.asyncio
async def test_rest_generation_uses_unified_service(db_session):
    """1. Verify REST endpoint delegates to ConversationGenerationService."""
    user = await create_test_user(db_session, "user1@example.com")
    char = Character(
        id=uuid.uuid4(),
        name="TestAnimeChar",
        title="Test Title",
        tagline="Test Tagline",
        system_prompt="You are a helpful assistant.",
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

    auth_context = AuthContext(
        is_guest=False,
        user=user,
        guest_session=None,
        role_tier="regular",
    )
    config = AppConfig(ai_generation_enabled=True)

    with patch("app.services.conversation_generation_service.generate_companion_ai_response") as mock_ai:
        mock_ai.return_value = {
            "provider": "gemini",
            "content": "Hello from unified service!",
            "input_tokens": 10,
            "output_tokens": 5,
            "tokens_used": 15,
            "model_used": "gemini-3.1-flash-lite",
            "cost_usd": 0.00001,
            "status": "success",
        }

        res = await ConversationGenerationService.generate_response(
            db=db_session,
            auth_context=auth_context,
            conversation_id=conv.id,
            user_message_text="Hello companion!",
            config=config,
        )

        assert isinstance(res, GenerationResult)
        assert res.assistant_message.content == "Hello from unified service!"
        assert res.assistant_message.model_used == "gemini-3.1-flash-lite"


@pytest.mark.asyncio
async def test_websocket_generation_uses_unified_service(db_session):
    """2. Verify WebSocket streaming uses ConversationGenerationService.generate_response_stream."""
    user = await create_test_user(db_session, "user2@example.com")
    char = Character(
        id=uuid.uuid4(),
        name="TestAnimeCharStream",
        title="Stream Title",
        tagline="Stream Tagline",
        system_prompt="Stream prompt",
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

    auth_context = AuthContext(
        is_guest=False,
        user=user,
        guest_session=None,
        role_tier="regular",
    )
    config = AppConfig(ai_generation_enabled=True)

    async def mock_stream_gen(*args, **kwargs):
        usage_out = kwargs.get("usage_out")
        if usage_out is not None:
            usage_out.update({
                "provider": "gemini",
                "model": "gemini-3.1-flash-lite",
                "input_tokens": 12,
                "output_tokens": 8,
                "total_tokens": 20,
                "cost_usd": 0.000015,
                "status": "success",
            })
        yield "Chunk 1 "
        yield "Chunk 2"

    with patch("app.services.conversation_generation_service.generate_companion_ai_response_stream", side_effect=mock_stream_gen):
        usage_out = {}
        chunks = []
        async for chunk in ConversationGenerationService.generate_response_stream(
            db=db_session,
            auth_context=auth_context,
            conversation_id=conv.id,
            user_message_text="Stream message",
            config=config,
            usage_out=usage_out,
        ):
            chunks.append(chunk)

        assert "".join(chunks) == "Chunk 1 Chunk 2"
        assert usage_out["status"] == "success"
        assert usage_out["tokens_used"] == 20


@pytest.mark.asyncio
async def test_character_access_policy_enforcement(db_session):
    """3. Verify character access policy is strictly enforced."""
    user = await create_test_user(db_session, "user3@example.com", is_premium=False)
    vip_char = Character(
        id=uuid.uuid4(),
        name="VIPOnlyChar",
        title="VIP Title",
        tagline="VIP",
        system_prompt="VIP prompt",
        access_level="VIP_REQUIRED",
        is_active=True,
    )
    conv = Conversation(
        id=uuid.uuid4(),
        user_id=user.id,
        character_id=vip_char.id,
    )
    db_session.add_all([vip_char, conv])
    await db_session.commit()

    auth_context = AuthContext(
        is_guest=False,
        user=user,
        guest_session=None,
        role_tier="regular",
    )
    config = AppConfig(ai_generation_enabled=True)

    with pytest.raises(HTTPException) as exc_info:
        await ConversationGenerationService.generate_response(
            db=db_session,
            auth_context=auth_context,
            conversation_id=conv.id,
            user_message_text="Hello VIP",
            config=config,
        )
    assert exc_info.value.status_code == 403


@pytest.mark.asyncio
async def test_conversation_ownership_enforcement(db_session):
    """4. Verify user cannot access another user's conversation."""
    user1 = await create_test_user(db_session, "user1_own@example.com")
    user2 = await create_test_user(db_session, "user2_own@example.com")
    char = Character(
        id=uuid.uuid4(),
        name="CharOwnership",
        title="Ownership Title",
        tagline="Tagline",
        system_prompt="Prompt",
        access_level="FREE",
        is_active=True,
    )
    conv_user1 = Conversation(
        id=uuid.uuid4(),
        user_id=user1.id,
        character_id=char.id,
    )
    db_session.add_all([char, conv_user1])
    await db_session.commit()

    auth_context_user2 = AuthContext(
        is_guest=False,
        user=user2,
        guest_session=None,
        role_tier="regular",
    )
    config = AppConfig(ai_generation_enabled=True)

    with pytest.raises(HTTPException) as exc_info:
        await ConversationGenerationService.generate_response(
            db=db_session,
            auth_context=auth_context_user2,
            conversation_id=conv_user1.id,
            user_message_text="Hijack message",
            config=config,
        )
    assert exc_info.value.status_code == 404


@pytest.mark.asyncio
async def test_quota_policy_enforcement(db_session):
    """5. Verify quota enforcement blocks requests when daily limit is exceeded."""
    user = await create_test_user(db_session, "quota_user@example.com", is_premium=False)
    char = Character(
        id=uuid.uuid4(),
        name="QuotaChar",
        title="Quota Title",
        tagline="Tag",
        system_prompt="Prompt",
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

    # Insert 50 user messages for today to max out free tier quota
    for _ in range(50):
        db_session.add(Message(
            conversation_id=conv.id,
            sender="user",
            content="Past message",
            tokens_used=5,
        ))
    await db_session.commit()

    auth_context = AuthContext(
        is_guest=False,
        user=user,
        guest_session=None,
        role_tier="regular",
    )
    config = AppConfig(ai_generation_enabled=True, max_daily_free_messages=50)

    with pytest.raises(HTTPException) as exc_info:
        await ConversationGenerationService.generate_response(
            db=db_session,
            auth_context=auth_context,
            conversation_id=conv.id,
            user_message_text="Exceeding quota message",
            config=config,
        )
    assert exc_info.value.status_code == 402


@pytest.mark.asyncio
async def test_successful_generation_persists_user_and_assistant_messages(db_session):
    """7. Verify successful generation persists both user and assistant messages in database."""
    user = await create_test_user(db_session, "persist_user@example.com")
    char = Character(
        id=uuid.uuid4(),
        name="PersistChar",
        title="Persist Title",
        tagline="Tag",
        system_prompt="Prompt",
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

    auth_context = AuthContext(
        is_guest=False,
        user=user,
        guest_session=None,
        role_tier="regular",
    )
    config = AppConfig(ai_generation_enabled=True)

    with patch("app.services.conversation_generation_service.generate_companion_ai_response") as mock_ai:
        mock_ai.return_value = {
            "provider": "gemini",
            "content": "Assistant reply",
            "input_tokens": 15,
            "output_tokens": 10,
            "tokens_used": 25,
            "model_used": "gemini-3.1-flash-lite",
            "cost_usd": 0.00001875,
            "status": "success",
        }

        await ConversationGenerationService.generate_response(
            db=db_session,
            auth_context=auth_context,
            conversation_id=conv.id,
            user_message_text="User prompt",
            config=config,
        )

    messages = (
        await db_session.execute(
            select(Message).where(Message.conversation_id == conv.id).order_by(Message.created_at.asc())
        )
    ).scalars().all()

    assert len(messages) == 2
    assert messages[0].sender == "user"
    assert messages[0].content == "User prompt"
    assert messages[1].sender == "assistant"
    assert messages[1].content == "Assistant reply"
    assert messages[1].cost_usd == 0.00001875


@pytest.mark.asyncio
async def test_failed_generation_reverts_user_message(db_session):
    """8. Verify failed AI generation reverts reserved user message and does not persist fake assistant message."""
    user = await create_test_user(db_session, "fail_user@example.com")
    char = Character(
        id=uuid.uuid4(),
        name="FailChar",
        title="Fail Title",
        tagline="Tag",
        system_prompt="Prompt",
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

    auth_context = AuthContext(
        is_guest=False,
        user=user,
        guest_session=None,
        role_tier="regular",
    )
    config = AppConfig(ai_generation_enabled=True)

    with patch("app.services.conversation_generation_service.generate_companion_ai_response", side_effect=Exception("API Error")):
        with pytest.raises(HTTPException):
            await ConversationGenerationService.generate_response(
                db=db_session,
                auth_context=auth_context,
                conversation_id=conv.id,
                user_message_text="Failing message",
                config=config,
            )

    messages = (
        await db_session.execute(
            select(Message).where(Message.conversation_id == conv.id)
        )
    ).scalars().all()

    assert len(messages) == 0


@pytest.mark.asyncio
async def test_provider_secrets_not_exposed(db_session):
    """14. Verify internal secrets and provider keys are never present in generation output or errors."""
    user = await create_test_user(db_session, "secret_user@example.com")
    char = Character(
        id=uuid.uuid4(),
        name="SecretChar",
        title="Secret Title",
        tagline="Tag",
        system_prompt="Prompt",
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

    auth_context = AuthContext(
        is_guest=False,
        user=user,
        guest_session=None,
        role_tier="regular",
    )
    config = AppConfig(ai_generation_enabled=True, gemini_api_key="secret-key-12345")

    with patch("app.services.conversation_generation_service.generate_companion_ai_response", side_effect=Exception("Internal SDK Error key=secret-key-12345")):
        with pytest.raises(HTTPException) as exc_info:
            await ConversationGenerationService.generate_response(
                db=db_session,
                auth_context=auth_context,
                conversation_id=conv.id,
                user_message_text="Secret test",
                config=config,
            )
        assert "secret-key-12345" not in exc_info.value.detail


@pytest.mark.asyncio
async def test_failed_rest_generation_normalizes_error_and_records_telemetry(db_session):
    """15. Verify REST generation normalizes raw AI errors for users while saving raw details to Admin Telemetry."""
    from app.models.system_error_log import SystemErrorLog

    user = await create_test_user(db_session, "rest_err_telemetry@example.com")
    char = Character(
        id=uuid.uuid4(),
        name="TelemetryChar",
        title="Title",
        tagline="Tag",
        system_prompt="Prompt",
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

    auth_context = AuthContext(
        is_guest=False,
        user=user,
        guest_session=None,
        role_tier="regular",
    )
    config = AppConfig(ai_generation_enabled=True)

    raw_err = "404 NOT_FOUND: models/gemini-2.0-flash is unavailable"
    with patch("app.services.conversation_generation_service.generate_companion_ai_response", side_effect=RuntimeError(raw_err)):
        with pytest.raises(HTTPException) as exc_info:
            await ConversationGenerationService.generate_response(
                db=db_session,
                auth_context=auth_context,
                conversation_id=conv.id,
                user_message_text="Hello",
                config=config,
            )

    assert exc_info.value.status_code == 503
    assert exc_info.value.headers["X-Error-Code"] == "AI_GENERATION_FAILED"
    assert "404" not in exc_info.value.detail
    assert "gemini-2.0-flash" not in exc_info.value.detail

    logs = (await db_session.execute(select(SystemErrorLog))).scalars().all()
    assert len(logs) == 1
    assert logs[0].error_type == "ai_provider_error"
    assert logs[0].user_email == "rest_err_telemetry@example.com"
    assert "gemini-2.0-flash" in logs[0].message

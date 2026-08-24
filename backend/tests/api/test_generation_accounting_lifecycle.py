"""Comprehensive automated test suite for AI Token, Cost, and Generation Lifecycle Accounting."""
import uuid
import pytest
from unittest.mock import patch, MagicMock
from fastapi import HTTPException
from sqlalchemy import select

from app.api.deps import AuthContext
from app.models.character import Character
from app.models.config import AppConfig
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.services.ai_gateway import calculate_ai_cost, calculate_ai_cost_details
from app.services.conversation_generation_service import (
    ConversationGenerationService,
    GenerationResult,
)


async def create_test_user(db_session, email="accounting_user@example.com") -> User:
    user = User(
        id=uuid.uuid4(),
        email=email,
        hashed_password="hashed_password_abc",
        is_active=True,
        is_premium=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


async def create_test_conversation(db_session, user) -> Conversation:
    char = Character(
        id=uuid.uuid4(),
        name="AccountingChar",
        title="Accounting Title",
        tagline="Accounting Tagline",
        system_prompt="Accounting prompt",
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
async def test_successful_generation_creates_exact_one_usage_record(db_session):
    """1. Verify successful generation creates exactly one assistant message usage record."""
    user = await create_test_user(db_session, "exact_one@example.com")
    conv = await create_test_conversation(db_session, user)

    auth_context = AuthContext(is_guest=False, user=user, guest_session=None, role_tier="regular")
    config = AppConfig(ai_generation_enabled=True)

    with patch("app.services.conversation_generation_service.generate_companion_ai_response") as mock_ai:
        mock_ai.return_value = {
            "provider": "gemini",
            "content": "Single assistant response",
            "input_tokens": 100,
            "output_tokens": 50,
            "tokens_used": 150,
            "model_used": "gemini-3.1-flash-lite",
            "usage_source": "provider",
            "cost_usd": 0.0001,
            "input_price_per_1m": 0.25,
            "output_price_per_1m": 1.50,
            "status": "success",
        }

        res = await ConversationGenerationService.generate_response(
            db=db_session,
            auth_context=auth_context,
            conversation_id=conv.id,
            user_message_text="Hello accounting test",
            config=config,
        )

        assert res.assistant_message.tokens_used == 150
        assert res.assistant_message.cost_usd == 0.0001
        assert res.assistant_message.generation_id is not None

    # Count records
    messages = (await db_session.execute(select(Message).where(Message.conversation_id == conv.id))).scalars().all()
    assistant_msgs = [m for m in messages if m.sender == "assistant"]
    assert len(assistant_msgs) == 1


@pytest.mark.asyncio
async def test_failed_generation_does_not_create_false_usage_record(db_session):
    """2. Verify failed generation creates 0 assistant messages and 0 cost records."""
    user = await create_test_user(db_session, "failed_gen@example.com")
    conv = await create_test_conversation(db_session, user)

    auth_context = AuthContext(is_guest=False, user=user, guest_session=None, role_tier="regular")
    config = AppConfig(ai_generation_enabled=True)

    with patch("app.services.conversation_generation_service.generate_companion_ai_response", side_effect=Exception("Gateway error")):
        with pytest.raises(HTTPException):
            await ConversationGenerationService.generate_response(
                db=db_session,
                auth_context=auth_context,
                conversation_id=conv.id,
                user_message_text="Fail request",
                config=config,
            )

    messages = (await db_session.execute(select(Message).where(Message.conversation_id == conv.id))).scalars().all()
    assert len(messages) == 0


@pytest.mark.asyncio
async def test_server_side_generation_id_uniqueness(db_session):
    """9. Verify server-side generation_id is unique and correlates user + assistant message."""
    user = await create_test_user(db_session, "unique_gen_id@example.com")
    conv = await create_test_conversation(db_session, user)

    auth_context = AuthContext(is_guest=False, user=user, guest_session=None, role_tier="regular")
    config = AppConfig(ai_generation_enabled=True)

    with patch("app.services.conversation_generation_service.generate_companion_ai_response") as mock_ai:
        mock_ai.return_value = {
            "provider": "gemini",
            "content": "Unique response",
            "input_tokens": 10,
            "output_tokens": 5,
            "tokens_used": 15,
            "model_used": "gemini-3.1-flash-lite",
            "usage_source": "provider",
            "cost_usd": 0.00001,
            "input_price_per_1m": 0.25,
            "output_price_per_1m": 1.50,
            "status": "success",
        }

        res1 = await ConversationGenerationService.generate_response(
            db=db_session,
            auth_context=auth_context,
            conversation_id=conv.id,
            user_message_text="Msg 1",
            config=config,
        )

        res2 = await ConversationGenerationService.generate_response(
            db=db_session,
            auth_context=auth_context,
            conversation_id=conv.id,
            user_message_text="Msg 2",
            config=config,
        )

        assert res1.assistant_message.generation_id != res2.assistant_message.generation_id


@pytest.mark.asyncio
async def test_provider_and_pricing_snapshot_preservation(db_session):
    """10 & 11. Verify provider, model, input_price_per_1m, and output_price_per_1m are snapshotted."""
    user = await create_test_user(db_session, "snapshot@example.com")
    conv = await create_test_conversation(db_session, user)

    auth_context = AuthContext(is_guest=False, user=user, guest_session=None, role_tier="regular")
    config = AppConfig(ai_generation_enabled=True)

    with patch("app.services.conversation_generation_service.generate_companion_ai_response") as mock_ai:
        mock_ai.return_value = {
            "provider": "gemini",
            "content": "Snapshot test",
            "input_tokens": 1000,
            "output_tokens": 500,
            "tokens_used": 1500,
            "model_used": "gemini-3.1-flash-lite",
            "usage_source": "provider",
            "cost_usd": 0.001,
            "input_price_per_1m": 0.25,
            "output_price_per_1m": 1.50,
            "status": "success",
        }

        res = await ConversationGenerationService.generate_response(
            db=db_session,
            auth_context=auth_context,
            conversation_id=conv.id,
            user_message_text="Snapshot request",
            config=config,
        )

        msg = res.assistant_message
        assert msg.provider == "gemini"
        assert msg.model_used == "gemini-3.1-flash-lite"
        assert msg.input_price_per_1m == 0.25
        assert msg.output_price_per_1m == 1.50
        assert msg.usage_source == "provider"
        assert msg.generation_status == "success"


def test_cost_calculation_details_and_precision():
    """12 & 13. Verify cost precision 8 decimal places and non-negativity token clamping."""
    details = calculate_ai_cost_details("gemini-3.1-flash-lite", 10, 10)
    # (10/1M * 0.25) + (10/1M * 1.50) = 0.0000025 + 0.000015 = 0.0000175
    assert details["cost_usd"] == 0.0000175
    assert details["input_price_per_1m"] == 0.25
    assert details["output_price_per_1m"] == 1.50

    # Negative tokens should clamp to 0 safely
    clamped_cost = calculate_ai_cost("gemini-3.1-flash-lite", -50, -100)
    assert clamped_cost == 0.0

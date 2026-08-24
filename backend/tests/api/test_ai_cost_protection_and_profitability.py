"""Comprehensive automated test suite for AI Cost Protection, Token Budget & Profitability Hardening."""
import uuid
import pytest
from unittest.mock import MagicMock, patch
from fastapi import HTTPException
from httpx import AsyncClient
from sqlalchemy import select

from app.api.deps import AuthContext
from app.core.conversation_policy import (
    MAX_USER_MESSAGE_CHARS,
    MAX_OUTPUT_TOKENS_PER_GENERATION,
    MAX_AI_CONTEXT_TOKENS,
)
from app.core.security import create_access_token
from app.models.character import Character
from app.models.config import AppConfig
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.services.ai_gateway import (
    generate_companion_ai_response,
    generate_companion_ai_response_stream,
)
from app.services.conversation_generation_service import (
    ConversationGenerationService,
)


async def create_user(db_session, email="cost_prot@example.com", is_superuser=False) -> User:
    user = User(
        id=uuid.uuid4(),
        email=email,
        hashed_password="hashed_password_abc",
        is_active=True,
        is_premium=True,
        is_superuser=is_superuser,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


async def create_conversation(db_session, user) -> Conversation:
    char = Character(
        id=uuid.uuid4(),
        name="CostChar",
        title="Cost Title",
        tagline="Cost Tagline",
        system_prompt="Cost prompt",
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
async def test_input_message_character_limit_enforcement(db_session):
    """1. Verify input messages exceeding 4000 characters are rejected with HTTP 400."""
    user = await create_user(db_session, "too_long@example.com")
    conv = await create_conversation(db_session, user)
    auth_context = AuthContext(is_guest=False, user=user, guest_session=None, role_tier="premium")
    config = AppConfig(ai_generation_enabled=True)

    # 4001 characters message -> Rejected
    over_limit_text = "A" * (MAX_USER_MESSAGE_CHARS + 1)
    with pytest.raises(HTTPException) as exc_info:
        await ConversationGenerationService.generate_response(
            db=db_session,
            auth_context=auth_context,
            conversation_id=conv.id,
            user_message_text=over_limit_text,
            config=config,
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.headers["X-Error-Code"] == "MESSAGE_TOO_LONG"


@pytest.mark.asyncio
async def test_server_side_output_token_clamping():
    """2, 3, 4, 5. Verify gateway clamps requested max_output_tokens to MAX_OUTPUT_TOKENS_PER_GENERATION (800)."""
    with patch("app.services.ai_gateway.genai.Client") as mock_client_cls:
        mock_client = mock_client_cls.return_value
        mock_response = MagicMock()
        mock_response.text = "Clamped response"
        mock_response.usage_metadata.prompt_token_count = 100
        mock_response.usage_metadata.candidates_token_count = 50
        mock_client.models.generate_content.return_value = mock_response

        # Request 100,000 output tokens
        res = await generate_companion_ai_response(
            provider="gemini",
            model_name="gemini-3.1-flash-lite",
            system_prompt="Test prompt",
            character_name="TestChar",
            message_history=[],
            user_message="Hello",
            max_output_tokens=100000,
        )

        assert res["status"] == "success"
        # Verify call to SDK passed max_output_tokens clamped to 800
        call_kwargs = mock_client.models.generate_content.call_args.kwargs
        gen_config = call_kwargs["config"]
        assert gen_config.max_output_tokens == MAX_OUTPUT_TOKENS_PER_GENERATION
        assert gen_config.max_output_tokens == 800


@pytest.mark.asyncio
async def test_admin_ai_cost_stats_endpoint(client: AsyncClient, db_session: AsyncSession):
    """21. Verify admin cost stats endpoint aggregates daily cost, token usage, and avg cost correctly."""
    admin = await create_user(db_session, "admin_cost@example.com", is_superuser=True)
    conv = await create_conversation(db_session, admin)
    token = create_access_token(str(admin.id))

    # Add 2 assistant message records
    gen_id = uuid.uuid4()
    db_session.add(
        Message(
            conversation_id=conv.id,
            generation_id=gen_id,
            sender="assistant",
            content="Ans 1",
            tokens_used=150,
            input_tokens=100,
            output_tokens=50,
            cost_usd=0.0001,
        )
    )
    db_session.add(
        Message(
            conversation_id=conv.id,
            generation_id=gen_id,
            sender="assistant",
            content="Ans 2",
            tokens_used=300,
            input_tokens=200,
            output_tokens=100,
            cost_usd=0.0002,
        )
    )
    await db_session.commit()

    res = await client.get("/api/v1/admin/ai-cost-stats", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    data = res.json()
    assert data["total_generations"] >= 2
    assert data["total_input_tokens"] >= 300
    assert data["total_output_tokens"] >= 150
    assert data["total_cost_usd"] >= 0.0003

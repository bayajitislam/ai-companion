import uuid
import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch
from httpx import AsyncClient
from sqlalchemy import select

from app.core.security import create_access_token
from app.models.character import Character
from app.models.config import AppConfig
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User


@pytest.mark.asyncio
async def test_free_user_under_limit_allowed(client: AsyncClient, db_session):
    """Verify free user with daily usage < limit is allowed to send message."""
    user = User(email="under_limit@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    char = Character(name="Budget Waifu", title="Title", system_prompt="Prompt", is_public=True)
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

    with patch("app.services.conversation_generation_service.generate_companion_ai_response") as mock_ai:
        mock_ai.return_value = {
            "provider": "gemini",
            "content": "AI response",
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
        res = await client.post(
            f"/api/v1/conversations/{conv.id}/messages",
            json={"content": "Hello budget test"},
            headers=headers,
        )
        assert res.status_code == 201
        assert res.json()["content"] == "AI response"


@pytest.mark.asyncio
async def test_free_user_at_limit_rejected(client: AsyncClient, db_session):
    """Verify free user who reached max_daily_free_messages is rejected with HTTP 402."""
    config_res = await db_session.execute(select(AppConfig).where(AppConfig.id == 1))
    app_config = config_res.scalar_one_or_none()
    if not app_config:
        app_config = AppConfig(id=1, max_daily_free_messages=50)
        db_session.add(app_config)
    else:
        app_config.max_daily_free_messages = 50
    await db_session.commit()

    user = User(email="at_limit@example.com", hashed_password="pw", is_active=True, is_premium=False, is_superuser=False)
    db_session.add(user)
    char = Character(name="Quota Waifu", title="Title", system_prompt="Prompt", is_public=True)
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(user)
    await db_session.refresh(char)

    conv = Conversation(user_id=user.id, character_id=char.id)
    db_session.add(conv)
    await db_session.commit()

    # Pre-populate 50 messages today for this user
    for i in range(50):
        m = Message(
            conversation_id=conv.id,
            sender="user",
            content=f"Pre-existing message {i}",
        )
        db_session.add(m)
    await db_session.commit()

    token = create_access_token(subject=user.id)
    headers = {"Authorization": f"Bearer {token}"}

    with patch("app.services.conversation_generation_service.generate_companion_ai_response") as mock_ai:
        mock_ai.return_value = {
            "provider": "gemini",
            "content": "AI response",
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
        res = await client.post(
            f"/api/v1/conversations/{conv.id}/messages",
            json={"content": "Exceeding message"},
            headers=headers,
        )
        assert res.status_code == 402
        assert "daily free ai" in res.json()["detail"].lower() and "limit reached" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_vip_user_bypasses_free_daily_limit(client: AsyncClient, db_session):
    """Verify VIP user with > 50 messages today is NOT restricted by max_daily_free_messages."""
    user = User(email="vip_unlimited@example.com", hashed_password="pw", is_active=True, is_premium=True)
    db_session.add(user)
    char = Character(name="VIP Waifu", title="Title", system_prompt="Prompt", is_public=True)
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(user)
    await db_session.refresh(char)

    conv = Conversation(user_id=user.id, character_id=char.id)
    db_session.add(conv)
    await db_session.commit()

    # Pre-populate 55 messages today
    now = datetime.now(timezone.utc)
    for i in range(55):
        m = Message(
            conversation_id=conv.id,
            sender="user",
            content=f"VIP message {i}",
            created_at=now,
        )
        db_session.add(m)
    await db_session.commit()

    token = create_access_token(subject=user.id)
    headers = {"Authorization": f"Bearer {token}"}

    with patch("app.services.conversation_generation_service.generate_companion_ai_response") as mock_ai:
        mock_ai.return_value = {
            "provider": "gemini",
            "content": "VIP exclusive response",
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
        res = await client.post(
            f"/api/v1/conversations/{conv.id}/messages",
            json={"content": "VIP message 56"},
            headers=headers,
        )
        assert res.status_code == 201
        assert res.json()["content"] == "VIP exclusive response"


@pytest.mark.asyncio
async def test_daily_limit_resets_next_utc_day(client: AsyncClient, db_session):
    """Verify messages sent on previous UTC days do not count towards today's daily limit."""
    user = User(email="reset_day@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    char = Character(name="Reset Waifu", title="Title", system_prompt="Prompt", is_public=True)
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(user)
    await db_session.refresh(char)

    conv = Conversation(user_id=user.id, character_id=char.id)
    db_session.add(conv)
    await db_session.commit()

    # Pre-populate 50 messages from yesterday
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    for i in range(50):
        m = Message(
            conversation_id=conv.id,
            sender="user",
            content=f"Yesterday message {i}",
            created_at=yesterday,
        )
        db_session.add(m)
    await db_session.commit()

    token = create_access_token(subject=user.id)
    headers = {"Authorization": f"Bearer {token}"}

    with patch("app.services.conversation_generation_service.generate_companion_ai_response") as mock_ai:
        mock_ai.return_value = {
            "provider": "gemini",
            "content": "Fresh day response",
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
        res = await client.post(
            f"/api/v1/conversations/{conv.id}/messages",
            json={"content": "Today's message 1"},
            headers=headers,
        )
        assert res.status_code == 201
        assert res.json()["content"] == "Fresh day response"

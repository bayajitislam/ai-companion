import asyncio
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
from app.models.guest import AnalyticsEvent, GuestSession
from app.models.message import Message
from app.models.user import User


@pytest.mark.asyncio
async def test_global_quota_under_limit_allowed(client: AsyncClient, db_session):
    """Verify requests allowed when global AI capacity is under global_daily_ai_limit."""
    config_res = await db_session.execute(select(AppConfig).where(AppConfig.id == 1))
    app_config = config_res.scalar_one_or_none()
    if not app_config:
        app_config = AppConfig(id=1, global_daily_ai_limit=100)
        db_session.add(app_config)
    else:
        app_config.global_daily_ai_limit = 100
    await db_session.commit()

    user = User(email="global_under@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    char = Character(name="Global Waifu", title="Title", system_prompt="Prompt", is_public=True)
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(user)
    await db_session.refresh(char)

    conv = Conversation(user_id=user.id, character_id=char.id)
    db_session.add(conv)
    await db_session.commit()

    token = create_access_token(subject=user.id)
    headers = {"Authorization": f"Bearer {token}"}

    with patch("app.api.v1.endpoints.conversations.generate_companion_ai_response") as mock_ai:
        mock_ai.return_value = {
            "content": "Global under response",
            "tokens_used": 10,
            "input_tokens": 5,
            "output_tokens": 5,
            "model_used": "gemini-3.5-flash",
            "cost_usd": 0.0001,
        }
        res = await client.post(
            f"/api/v1/conversations/{conv.id}/messages",
            json={"content": "Test global under"},
            headers=headers,
        )
        assert res.status_code == 201


@pytest.mark.asyncio
async def test_global_quota_exhausted_blocks_rest_and_vip(client: AsyncClient, db_session):
    """Verify global AI capacity exhausted blocks REST messages with HTTP 503 for all users including VIP."""
    config_res = await db_session.execute(select(AppConfig).where(AppConfig.id == 1))
    app_config = config_res.scalar_one_or_none()
    if not app_config:
        app_config = AppConfig(id=1, global_daily_ai_limit=10)
        db_session.add(app_config)
    else:
        app_config.global_daily_ai_limit = 10
    await db_session.commit()

    # Pre-populate 10 assistant messages today to exhaust global limit
    now = datetime.now(timezone.utc)
    user_dummy = User(email="dummy_global@example.com", hashed_password="pw", is_active=True)
    db_session.add(user_dummy)
    char_dummy = Character(name="Dummy", title="Title", system_prompt="P", is_public=True)
    db_session.add(char_dummy)
    await db_session.commit()
    await db_session.refresh(user_dummy)
    await db_session.refresh(char_dummy)

    conv_dummy = Conversation(user_id=user_dummy.id, character_id=char_dummy.id)
    db_session.add(conv_dummy)
    await db_session.commit()

    for i in range(10):
        m = Message(
            conversation_id=conv_dummy.id,
            sender="assistant",
            content=f"Global response {i}",
            created_at=now,
        )
        db_session.add(m)
    await db_session.commit()

    # Create VIP User
    vip_user = User(email="vip_global_test@example.com", hashed_password="pw", is_active=True, is_premium=True)
    db_session.add(vip_user)
    await db_session.commit()
    await db_session.refresh(vip_user)

    conv_vip = Conversation(user_id=vip_user.id, character_id=char_dummy.id)
    db_session.add(conv_vip)
    await db_session.commit()

    vip_token = create_access_token(subject=vip_user.id)
    headers = {"Authorization": f"Bearer {vip_token}"}

    res = await client.post(
        f"/api/v1/conversations/{conv_vip.id}/messages",
        json={"content": "Should be blocked by global capacity"},
        headers=headers,
    )
    assert res.status_code == 503
    assert "Global daily AI capacity limit reached" in res.json()["detail"]

    # Restore global limit
    app_config.global_daily_ai_limit = 10000
    await db_session.commit()


@pytest.mark.asyncio
async def test_global_quota_exhausted_blocks_guest_chat(client: AsyncClient, db_session):
    """Verify global AI capacity exhausted blocks guest chat with HTTP 503."""
    config_res = await db_session.execute(select(AppConfig).where(AppConfig.id == 1))
    app_config = config_res.scalar_one_or_none()
    if not app_config:
        app_config = AppConfig(id=1, global_daily_ai_limit=5)
        db_session.add(app_config)
    else:
        app_config.global_daily_ai_limit = 5
    await db_session.commit()

    # Pre-populate 5 guest_ai_response_generated analytics events today
    now = datetime.now(timezone.utc)
    for _ in range(5):
        ev = AnalyticsEvent(event_name="guest_ai_response_generated", created_at=now)
        db_session.add(ev)
    await db_session.commit()

    char = Character(name="Guest Global Waifu", title="Title", system_prompt="P", is_public=True, is_featured=True)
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
        json={"content": "Hi"},
        headers=headers,
    )
    assert chat_res.status_code == 503
    assert "Global daily AI capacity limit reached" in chat_res.json()["detail"]

    # Restore global limit
    app_config.global_daily_ai_limit = 10000
    await db_session.commit()


@pytest.mark.asyncio
async def test_idempotent_retry_does_not_consume_global_or_user_quota(client: AsyncClient, db_session):
    """Verify idempotent retries return cached response without consuming additional quota unit."""
    user = User(email="idem_quota@example.com", hashed_password="pw", is_active=True, is_premium=False)
    db_session.add(user)
    char = Character(name="Idem Quota Waifu", title="Title", system_prompt="Prompt", is_public=True)
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(user)
    await db_session.refresh(char)

    conv = Conversation(user_id=user.id, character_id=char.id)
    db_session.add(conv)
    await db_session.commit()

    token = create_access_token(subject=user.id)
    headers = {"Authorization": f"Bearer {token}"}
    key = f"idem_q_{uuid.uuid4().hex}"

    with patch("app.services.conversation_generation_service.generate_companion_ai_response") as mock_ai:
        mock_ai.return_value = {
            "provider": "gemini",
            "content": "Single response",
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

        # 1. Initial Request
        res1 = await client.post(
            f"/api/v1/conversations/{conv.id}/messages",
            json={"content": "Unique message", "idempotency_key": key},
            headers=headers,
        )
        assert res1.status_code == 201

        # 2. Retry Request
        res2 = await client.post(
            f"/api/v1/conversations/{conv.id}/messages",
            json={"content": "Unique message", "idempotency_key": key},
            headers=headers,
        )
        assert res2.status_code == 201
        assert res1.json()["id"] == res2.json()["id"]
        assert mock_ai.call_count == 1

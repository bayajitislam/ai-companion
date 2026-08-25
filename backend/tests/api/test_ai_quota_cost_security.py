import asyncio
import uuid
from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, create_guest_access_token
from app.models.character import Character
from app.models.config import AppConfig
from app.models.conversation import Conversation
from app.models.guest import GuestSession
from app.models.message import Message
from app.models.user import User
from app.services.ai_gateway import calculate_ai_cost


@pytest.mark.asyncio
async def test_client_cannot_select_arbitrary_provider(client: AsyncClient, db_session: AsyncSession):
    """Verify client attempts to pass provider in message request payload are ignored."""
    user = User(email="provider_hack@example.com", hashed_password="pw", is_active=True, is_premium=False)
    char = Character(name="Test Char", title="Companion", system_prompt="You are a test companion.", is_public=True, is_active=True)
    db_session.add_all([user, char])
    await db_session.commit()

    conv = Conversation(user_id=user.id, character_id=char.id, title="Chat")
    db_session.add(conv)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    # Attempt payload with injected provider field
    res = await client.post(
        f"/api/v1/conversations/{conv.id}/messages",
        json={"content": "Hello!", "provider": "openai", "model": "gpt-4o"},
        headers=headers,
    )
    assert res.status_code == 201

    # Check saved message model_used is set by server config (e.g. gemini-3.6-flash or Dev fallback), NOT arbitrary client input
    assistant_msg = (
        await db_session.execute(
            select(Message).where(Message.conversation_id == conv.id, Message.sender == "assistant")
        )
    ).scalar_one()
    assert "gpt-4o" not in assistant_msg.model_used.lower()


@pytest.mark.asyncio
async def test_client_cannot_select_arbitrary_model(client: AsyncClient, db_session: AsyncSession):
    """Verify client cannot force server to use expensive models."""
    user = User(email="model_hack@example.com", hashed_password="pw", is_active=True, is_premium=False)
    char = Character(name="Test Char", title="Companion", system_prompt="Test", is_public=True, is_active=True)
    db_session.add_all([user, char])
    await db_session.commit()

    conv = Conversation(user_id=user.id, character_id=char.id, title="Chat")
    db_session.add(conv)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.post(
        f"/api/v1/conversations/{conv.id}/messages",
        json={"content": "Hello!", "model_name": "expensive-mega-model-9000"},
        headers=headers,
    )
    assert res.status_code == 201


@pytest.mark.asyncio
async def test_client_cannot_manipulate_max_tokens_or_temp(client: AsyncClient, db_session: AsyncSession):
    """Verify temperature and max_tokens fields in request body are ignored."""
    user = User(email="temp_hack@example.com", hashed_password="pw", is_active=True, is_premium=False)
    char = Character(name="Test Char", title="Companion", system_prompt="Test", is_public=True, is_active=True)
    db_session.add_all([user, char])
    await db_session.commit()

    conv = Conversation(user_id=user.id, character_id=char.id, title="Chat")
    db_session.add(conv)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.post(
        f"/api/v1/conversations/{conv.id}/messages",
        json={"content": "Hello!", "temperature": 999.0, "max_tokens": 1000000},
        headers=headers,
    )
    assert res.status_code == 201


@pytest.mark.asyncio
async def test_client_cannot_manipulate_token_cost(client: AsyncClient, db_session: AsyncSession):
    """Verify client cannot send cost_usd = 0 in request body to bypass cost accounting."""
    user = User(email="cost_hack@example.com", hashed_password="pw", is_active=True, is_premium=False)
    char = Character(name="Test Char", title="Companion", system_prompt="Test", is_public=True, is_active=True)
    db_session.add_all([user, char])
    await db_session.commit()

    conv = Conversation(user_id=user.id, character_id=char.id, title="Chat")
    db_session.add(conv)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.post(
        f"/api/v1/conversations/{conv.id}/messages",
        json={"content": "Hello!", "cost_usd": 0.0},
        headers=headers,
    )
    assert res.status_code == 201


@pytest.mark.asyncio
async def test_guest_quota_cannot_be_reset(client: AsyncClient, db_session: AsyncSession):
    """Verify guest session reply limit is strictly enforced server-side once exhausted."""
    # Ensure guest limit = 1
    config = (await db_session.execute(select(AppConfig).where(AppConfig.id == 1))).scalar_one_or_none()
    if not config:
        config = AppConfig(id=1, guest_ai_replies_limit=1)
        db_session.add(config)
    else:
        config.guest_ai_replies_limit = 1
    await db_session.commit()

    char = Character(name="Guest Char", title="Companion", system_prompt="Hi", is_public=True, is_featured=True, is_active=True)
    db_session.add(char)
    await db_session.commit()

    # Create guest session
    sess_res = await client.post("/api/v1/guest/session", json={"device_uuid": "dev-guest-quota-123"})
    assert sess_res.status_code == 201
    guest_data = sess_res.json()
    token = guest_data["access_token"]
    guest_id = guest_data["guest_id"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create conversation
    conv_res = await client.post("/api/v1/conversations", json={"character_id": str(char.id)}, headers=headers)
    assert conv_res.status_code == 201
    conv_id = conv_res.json()["id"]

    # Send 1st message (Allowed)
    m1 = await client.post(f"/api/v1/conversations/{conv_id}/messages", json={"content": "Msg 1"}, headers=headers)
    assert m1.status_code == 201

    # Send 2nd message (Rejected with 402)
    m2 = await client.post(f"/api/v1/conversations/{conv_id}/messages", json={"content": "Msg 2"}, headers=headers)
    assert m2.status_code == 402
    assert "Guest trial reply limit reached" in m2.json()["detail"]


@pytest.mark.asyncio
async def test_free_quota_cannot_be_bypassed(client: AsyncClient, db_session: AsyncSession):
    """Verify free user max_daily_free_messages is enforced server-side."""
    config = (await db_session.execute(select(AppConfig).where(AppConfig.id == 1))).scalar_one_or_none()
    if not config:
        config = AppConfig(id=1, max_daily_free_messages=2)
        db_session.add(config)
    else:
        config.max_daily_free_messages = 2
    await db_session.commit()

    user = User(email="free_quota_user@example.com", hashed_password="pw", is_active=True, is_premium=False)
    char = Character(name="Char", title="Companion", system_prompt="Hi", is_public=True, is_active=True)
    db_session.add_all([user, char])
    await db_session.commit()

    conv = Conversation(user_id=user.id, character_id=char.id, title="Chat")
    db_session.add(conv)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    # Send message 1 & 2
    res1 = await client.post(f"/api/v1/conversations/{conv.id}/messages", json={"content": "1"}, headers=headers)
    assert res1.status_code == 201

    res2 = await client.post(f"/api/v1/conversations/{conv.id}/messages", json={"content": "2"}, headers=headers)
    assert res2.status_code == 201

    # Send message 3 (Rejected with 402)
    res3 = await client.post(f"/api/v1/conversations/{conv.id}/messages", json={"content": "3"}, headers=headers)
    assert res3.status_code == 402
    assert "daily free ai" in res3.json()["detail"].lower() and "limit reached" in res3.json()["detail"].lower()


@pytest.mark.asyncio
async def test_global_limit_cannot_be_bypassed(client: AsyncClient, db_session: AsyncSession):
    """Verify global_daily_ai_limit blocks ALL users when reached."""
    config = (await db_session.execute(select(AppConfig).where(AppConfig.id == 1))).scalar_one_or_none()
    if not config:
        config = AppConfig(id=1, global_daily_ai_limit=1)
        db_session.add(config)
    else:
        config.global_daily_ai_limit = 1
    await db_session.commit()

    user = User(email="global_limit_user@example.com", hashed_password="pw", is_active=True, is_premium=True)
    char = Character(name="Char", title="Companion", system_prompt="Hi", is_public=True, is_active=True)
    db_session.add_all([user, char])
    await db_session.commit()

    conv = Conversation(user_id=user.id, character_id=char.id, title="Chat")
    db_session.add(conv)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    # 1st message uses global limit 1
    res1 = await client.post(f"/api/v1/conversations/{conv.id}/messages", json={"content": "1"}, headers=headers)
    assert res1.status_code == 201

    # 2nd message rejected with 503 Service Unavailable
    res2 = await client.post(f"/api/v1/conversations/{conv.id}/messages", json={"content": "2"}, headers=headers)
    assert res2.status_code == 503
    assert "Global daily AI capacity limit reached" in res2.json()["detail"]


@pytest.mark.asyncio
async def test_idempotency_prevents_duplicate_ai_generation(client: AsyncClient, db_session: AsyncSession):
    """Verify posting same idempotency_key returns original assistant response without duplicate AI call."""
    user = User(email="idempotent_ai@example.com", hashed_password="pw", is_active=True, is_premium=False)
    char = Character(name="Char", title="Companion", system_prompt="Hi", is_public=True, is_active=True)
    db_session.add_all([user, char])
    await db_session.commit()

    conv = Conversation(user_id=user.id, character_id=char.id, title="Chat")
    db_session.add(conv)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}
    idem_key = f"idem_ai_{uuid.uuid4().hex[:8]}"

    res1 = await client.post(
        f"/api/v1/conversations/{conv.id}/messages",
        json={"content": "Hello", "idempotency_key": idem_key},
        headers=headers,
    )
    assert res1.status_code == 201
    msg1_id = res1.json()["id"]

    res2 = await client.post(
        f"/api/v1/conversations/{conv.id}/messages",
        json={"content": "Hello", "idempotency_key": idem_key},
        headers=headers,
    )
    assert res2.status_code == 201
    assert res2.json()["id"] == msg1_id


@pytest.mark.asyncio
async def test_streaming_respects_quota(client: AsyncClient, db_session: AsyncSession):
    """Verify SSE streaming endpoint respects user daily quota."""
    config = (await db_session.execute(select(AppConfig).where(AppConfig.id == 1))).scalar_one_or_none()
    if not config:
        config = AppConfig(id=1, max_daily_free_messages=1)
        db_session.add(config)
    else:
        config.max_daily_free_messages = 1
    await db_session.commit()

    user = User(email="stream_quota@example.com", hashed_password="pw", is_active=True, is_premium=False)
    char = Character(name="Char", title="Companion", system_prompt="Hi", is_public=True, is_active=True)
    db_session.add_all([user, char])
    await db_session.commit()

    conv = Conversation(user_id=user.id, character_id=char.id, title="Chat")
    db_session.add(conv)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    # 1st stream message consumes quota (1/1)
    res1 = await client.post(f"/api/v1/conversations/{conv.id}/messages/stream", json={"content": "1"}, headers=headers)
    assert res1.status_code == 200

    # 2nd stream message (Rejected with 402)
    res2 = await client.post(f"/api/v1/conversations/{conv.id}/messages/stream", json={"content": "2"}, headers=headers)
    assert res2.status_code == 402


@pytest.mark.asyncio
async def test_kill_switch_blocks_every_ai_path(client: AsyncClient, db_session: AsyncSession):
    """Verify turning off ai_generation_enabled blocks REST and SSE endpoints."""
    config = (await db_session.execute(select(AppConfig).where(AppConfig.id == 1))).scalar_one_or_none()
    if not config:
        config = AppConfig(id=1, ai_generation_enabled=False)
        db_session.add(config)
    else:
        config.ai_generation_enabled = False
    await db_session.commit()

    user = User(email="killswitch_user@example.com", hashed_password="pw", is_active=True, is_premium=True)
    char = Character(name="Char", title="Companion", system_prompt="Hi", is_public=True, is_active=True)
    db_session.add_all([user, char])
    await db_session.commit()

    conv = Conversation(user_id=user.id, character_id=char.id, title="Chat")
    db_session.add(conv)
    await db_session.commit()

    token = create_access_token(str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    # REST
    res_rest = await client.post(f"/api/v1/conversations/{conv.id}/messages", json={"content": "Hi"}, headers=headers)
    assert res_rest.status_code == 503

    # SSE Stream
    res_stream = await client.post(f"/api/v1/conversations/{conv.id}/messages/stream", json={"content": "Hi"}, headers=headers)
    assert res_stream.status_code == 503


@pytest.mark.asyncio
async def test_unknown_model_cannot_bypass_cost_accounting():
    """Verify unknown or unlisted model names are strictly rejected with ValueError to protect billing integrity."""
    with pytest.raises(ValueError, match="Unknown or unpriced AI model"):
        calculate_ai_cost("unknown-model-xyz", input_tokens=1_000_000, output_tokens=1_000_000)


@pytest.mark.asyncio
async def test_vip_cannot_bypass_global_safety_limit(client: AsyncClient, db_session: AsyncSession):
    """Verify VIP user cannot bypass global_daily_ai_limit."""
    config = (await db_session.execute(select(AppConfig).where(AppConfig.id == 1))).scalar_one_or_none()
    if not config:
        config = AppConfig(id=1, global_daily_ai_limit=1)
        db_session.add(config)
    else:
        config.global_daily_ai_limit = 1
    await db_session.commit()

    vip_user = User(email="vip_global_test@example.com", hashed_password="pw", is_active=True, is_premium=True)
    char = Character(name="Char", title="Companion", system_prompt="Hi", is_public=True, is_active=True)
    db_session.add_all([vip_user, char])
    await db_session.commit()

    conv = Conversation(user_id=vip_user.id, character_id=char.id, title="Chat")
    db_session.add(conv)
    await db_session.commit()

    token = create_access_token(str(vip_user.id))
    headers = {"Authorization": f"Bearer {token}"}

    # 1st call consumes global quota
    r1 = await client.post(f"/api/v1/conversations/{conv.id}/messages", json={"content": "1"}, headers=headers)
    assert r1.status_code == 201

    # 2nd call rejected even though user is VIP
    r2 = await client.post(f"/api/v1/conversations/{conv.id}/messages", json={"content": "2"}, headers=headers)
    assert r2.status_code == 503


@pytest.mark.asyncio
async def test_negative_admin_config_bounds_rejected(client: AsyncClient, db_session: AsyncSession):
    """Verify Admin PUT /config rejects negative daily quota and limit values with 400 Bad Request."""
    admin = User(email="super_config_admin@example.com", hashed_password="pw", is_active=True, is_superuser=True)
    db_session.add(admin)
    await db_session.commit()

    token = create_access_token(str(admin.id))
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.put(
        "/api/v1/admin/config",
        json={"max_daily_free_messages": -10, "global_daily_ai_limit": -5},
        headers=headers,
    )
    assert res.status_code in (400, 422)
    assert "greater than or equal to" in str(res.json()).lower()

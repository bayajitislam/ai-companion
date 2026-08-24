"""Comprehensive automated test suite for Hardened AI Generation Quota Counting & VIP Entitlement Enforcement."""
import uuid
import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from fastapi import HTTPException
from httpx import AsyncClient
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext
from app.core.config import settings
from app.core.quota import (
    enforce_user_daily_quota,
    get_user_daily_quota_status,
    get_start_of_day_utc,
)
from app.models.character import Character
from app.models.config import AppConfig
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.services.conversation_generation_service import (
    ConversationGenerationService,
)


async def create_test_user(db_session, email="hardened_quota@example.com", is_premium=False, premium_until=None) -> User:
    user = User(
        id=uuid.uuid4(),
        email=email,
        hashed_password="hashed_password_abc",
        is_active=True,
        is_premium=is_premium,
        premium_until=premium_until,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


async def create_test_conversation(db_session, user) -> Conversation:
    char = Character(
        id=uuid.uuid4(),
        name="HardenedChar",
        title="Hardened Title",
        tagline="Hardened Tagline",
        system_prompt="Hardened prompt",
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
async def test_generation_counting_semantics(db_session):
    """1, 2, 4, 5, 6. Verify quota counting semantics: system msgs & standalone msgs do not consume quota."""
    user = await create_test_user(db_session, "semantics@example.com", is_premium=False)
    conv = await create_test_conversation(db_session, user)
    config = AppConfig()

    start_of_day = get_start_of_day_utc()

    # 4. System message -> Should NOT count as user generation
    db_session.add(
        Message(
            conversation_id=conv.id,
            sender="system",
            content="System preamble",
            created_at=start_of_day + timedelta(minutes=1),
        )
    )
    # Assistant message without user generation_id -> Should NOT count
    db_session.add(
        Message(
            conversation_id=conv.id,
            sender="assistant",
            content="System assistant welcome",
            created_at=start_of_day + timedelta(minutes=2),
        )
    )
    await db_session.commit()

    status1 = await get_user_daily_quota_status(db_session, user, config)
    assert status1["messages_sent_today"] == 0

    # 1. Real generation with generation_id -> Counts as 1
    gen_id = uuid.uuid4()
    db_session.add(
        Message(
            conversation_id=conv.id,
            generation_id=gen_id,
            sender="user",
            content="Real generation input",
            created_at=start_of_day + timedelta(minutes=3),
        )
    )
    db_session.add(
        Message(
            conversation_id=conv.id,
            generation_id=gen_id,
            sender="assistant",
            content="Real generation response",
            created_at=start_of_day + timedelta(minutes=4),
        )
    )
    await db_session.commit()

    status2 = await get_user_daily_quota_status(db_session, user, config)
    assert status2["messages_sent_today"] == 1


@pytest.mark.asyncio
async def test_failed_generation_reverts_quota_reservation(db_session):
    """3. Verify failed AI generation reverts reserved user message & quota slot."""
    user = await create_test_user(db_session, "fail_revert@example.com", is_premium=False)
    conv = await create_test_conversation(db_session, user)
    auth_context = AuthContext(is_guest=False, user=user, guest_session=None, role_tier="regular")
    config = AppConfig(ai_generation_enabled=True)

    with patch("app.services.conversation_generation_service.generate_companion_ai_response", side_effect=Exception("Provider crash")):
        with pytest.raises(HTTPException):
            await ConversationGenerationService.generate_response(
                db=db_session,
                auth_context=auth_context,
                conversation_id=conv.id,
                user_message_text="Will fail",
                config=config,
            )

    # Usage must be 0 because reserved message was rolled back
    status_info = await get_user_daily_quota_status(db_session, user, config)
    assert status_info["messages_sent_today"] == 0
    assert status_info["remaining_messages_today"] == 50


@pytest.mark.asyncio
async def test_expired_vip_entitlement_auto_downgrades_to_free(db_session):
    """12 & 14. Verify expired entitlement (premium_until in past) auto-downgrades to FREE tier (50/day)."""
    past_time = datetime.now(timezone.utc) - timedelta(days=1)
    user = await create_test_user(db_session, "expired_vip@example.com", is_premium=True, premium_until=past_time)
    config = AppConfig()

    status_info = await get_user_daily_quota_status(db_session, user, config)
    assert status_info["tier"] == "FREE"
    assert status_info["base_daily_limit"] == 50
    assert status_info["is_premium"] is False

    # Check DB update
    await db_session.refresh(user)
    assert user.is_premium is False
    assert user.premium_until is None


@pytest.mark.asyncio
async def test_cancelled_unexpired_entitlement_retains_vip(db_session):
    """13. Verify cancelled subscription with future expiration timestamp retains VIP (500/day)."""
    future_time = datetime.now(timezone.utc) + timedelta(days=15)
    user = await create_test_user(db_session, "cancelled_active@example.com", is_premium=True, premium_until=future_time)
    config = AppConfig()

    status_info = await get_user_daily_quota_status(db_session, user, config)
    assert status_info["tier"] == "VIP"
    assert status_info["base_daily_limit"] == 500
    assert status_info["is_premium"] is True


@pytest.mark.asyncio
async def test_revenuecat_webhook_secret_authentication(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """15. Verify invalid webhook authorization secret receives HTTP 401."""
    monkeypatch.setattr(settings, "REVENUECAT_WEBHOOK_SECRET", "super_secret_key_123")

    payload = {
        "event": {
            "type": "INITIAL_PURCHASE",
            "app_user_id": "invalid_user",
            "product_id": "vip_monthly",
            "transaction_id": "tx_secret_test",
        }
    }

    # Missing auth header -> HTTP 401
    res1 = await client.post("/api/v1/payments/revenuecat/webhook", json=payload)
    assert res1.status_code == 401

    # Invalid auth header -> HTTP 401
    res2 = await client.post("/api/v1/payments/revenuecat/webhook", json=payload, headers={"Authorization": "Bearer wrong_secret"})
    assert res2.status_code == 401

    # Valid auth header -> HTTP 200
    res3 = await client.post("/api/v1/payments/revenuecat/webhook", json=payload, headers={"Authorization": "Bearer super_secret_key_123"})
    assert res3.status_code == 200


@pytest.mark.asyncio
async def test_tier_transitions_preserve_daily_usage(db_session):
    """17, 18, 19. Verify tier transition preserves usage: Free (40/50) -> VIP (40/500, remaining 460)."""
    user = await create_test_user(db_session, "preserve_usage@example.com", is_premium=False)
    conv = await create_test_conversation(db_session, user)
    config = AppConfig()
    start_of_day = get_start_of_day_utc()

    # Add 40 user generations today
    for i in range(40):
        gen_id = uuid.uuid4()
        db_session.add(Message(conversation_id=conv.id, generation_id=gen_id, sender="user", content=f"M{i}", created_at=start_of_day + timedelta(seconds=i)))
    await db_session.commit()

    # 1. Free status
    status_free = await get_user_daily_quota_status(db_session, user, config)
    assert status_free["messages_sent_today"] == 40
    assert status_free["base_daily_limit"] == 50
    assert status_free["remaining_messages_today"] == 10

    # 2. Upgrade to VIP
    user.is_premium = True
    await db_session.commit()

    status_vip = await get_user_daily_quota_status(db_session, user, config)
    assert status_vip["messages_sent_today"] == 40
    assert status_vip["base_daily_limit"] == 500
    assert status_vip["remaining_messages_today"] == 460

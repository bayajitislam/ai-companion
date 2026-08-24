"""Comprehensive automated test suite for Free (50/day) and VIP (500/day) Daily AI Quota System."""
import uuid
import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from fastapi import HTTPException
from sqlalchemy import select, func

from app.api.deps import AuthContext
from app.core.quota import (
    enforce_user_daily_quota,
    get_user_daily_quota_status,
    get_start_of_day_utc,
    get_next_reset_utc,
)
from app.models.character import Character
from app.models.config import AppConfig
from app.models.conversation import Conversation
from app.models.guest import GuestSession
from app.models.message import Message
from app.models.user import User
from app.services.conversation_generation_service import (
    ConversationGenerationService,
)


async def create_user(db_session, email="quota_user@example.com", is_premium=False) -> User:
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


async def create_conversation(db_session, user) -> Conversation:
    char = Character(
        id=uuid.uuid4(),
        name="QuotaChar",
        title="Quota Title",
        tagline="Quota Tagline",
        system_prompt="Quota prompt",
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
async def test_free_user_daily_quota_limits(db_session):
    """1, 2, 5, 6. Verify Free user daily quota limit (50/day), remaining accurate, non-negative."""
    user = await create_user(db_session, "free_quota@example.com", is_premium=False)
    conv = await create_conversation(db_session, user)
    config = AppConfig()

    start_of_day = get_start_of_day_utc()

    # Add 49 user messages for today
    for i in range(49):
        msg = Message(
            conversation_id=conv.id,
            sender="user",
            content=f"Msg {i}",
            created_at=start_of_day + timedelta(minutes=i),
        )
        db_session.add(msg)
    await db_session.commit()

    # 1. 49 sent -> allowed, remaining is 1
    status_info = await get_user_daily_quota_status(db_session, user, config)
    assert status_info["tier"] == "FREE"
    assert status_info["base_daily_limit"] == 50
    assert status_info["messages_sent_today"] == 49
    assert status_info["remaining_messages_today"] == 1
    assert status_info["is_unlimited"] is False

    # Should not raise exception
    await enforce_user_daily_quota(db_session, user, config)

    # Add 50th user message
    msg50 = Message(
        conversation_id=conv.id,
        sender="user",
        content="Msg 50",
        created_at=start_of_day + timedelta(minutes=50),
    )
    db_session.add(msg50)
    await db_session.commit()

    # 2. 50 sent -> 51st request blocked with HTTP 402 and structured headers
    status_info2 = await get_user_daily_quota_status(db_session, user, config)
    assert status_info2["messages_sent_today"] == 50
    assert status_info2["remaining_messages_today"] == 0

    with pytest.raises(HTTPException) as exc_info:
        await enforce_user_daily_quota(db_session, user, config)

    err = exc_info.value
    assert err.status_code == 402
    assert err.headers["X-Error-Code"] == "DAILY_AI_QUOTA_EXCEEDED"
    assert err.headers["X-Quota-Tier"] == "FREE"
    assert err.headers["X-Quota-Limit"] == "50"
    assert err.headers["X-Quota-Used"] == "50"
    assert err.headers["X-Quota-Remaining"] == "0"


@pytest.mark.asyncio
async def test_vip_user_daily_quota_limits(db_session):
    """3, 4, 19. Verify VIP user daily quota limit is 500/day and NOT unlimited."""
    vip_user = await create_user(db_session, "vip_quota@example.com", is_premium=True)
    conv = await create_conversation(db_session, vip_user)
    config = AppConfig()

    start_of_day = get_start_of_day_utc()

    # Verify initial VIP status
    status_info = await get_user_daily_quota_status(db_session, vip_user, config)
    assert status_info["tier"] == "VIP"
    assert status_info["base_daily_limit"] == 500
    assert status_info["total_allowed_today"] == 500
    assert status_info["messages_sent_today"] == 0
    assert status_info["remaining_messages_today"] == 500
    assert status_info["is_unlimited"] is False

    # Simulate 500 sent messages
    for i in range(500):
        db_session.add(
            Message(
                conversation_id=conv.id,
                sender="user",
                content=f"VIP Msg {i}",
                created_at=start_of_day + timedelta(seconds=i),
            )
        )
    await db_session.commit()

    # 4. 500 sent -> 501st blocked
    status_info2 = await get_user_daily_quota_status(db_session, vip_user, config)
    assert status_info2["messages_sent_today"] == 500
    assert status_info2["remaining_messages_today"] == 0

    with pytest.raises(HTTPException) as exc_info:
        await enforce_user_daily_quota(db_session, vip_user, config)

    err = exc_info.value
    assert err.status_code == 402
    assert err.headers["X-Error-Code"] == "DAILY_AI_QUOTA_EXCEEDED"
    assert err.headers["X-Quota-Tier"] == "VIP"
    assert err.headers["X-Quota-Limit"] == "500"
    assert "VIP Daily AI generation limit reached (500/500)" in err.detail


@pytest.mark.asyncio
async def test_utc_daily_reset_boundary(db_session):
    """7 & 8. Verify daily quota reset strictly follows UTC day boundary."""
    user = await create_user(db_session, "utc_reset@example.com", is_premium=False)
    conv = await create_conversation(db_session, user)
    config = AppConfig()

    start_of_day = get_start_of_day_utc()
    yesterday = start_of_day - timedelta(days=1)

    # 50 messages sent YESTERDAY
    for i in range(50):
        db_session.add(
            Message(
                conversation_id=conv.id,
                sender="user",
                content=f"Yesterday Msg {i}",
                created_at=yesterday + timedelta(minutes=i),
            )
        )
    await db_session.commit()

    # Today's quota is fresh (0 messages sent today)
    status_info = await get_user_daily_quota_status(db_session, user, config)
    assert status_info["messages_sent_today"] == 0
    assert status_info["remaining_messages_today"] == 50
    await enforce_user_daily_quota(db_session, user, config)  # Allowed


@pytest.mark.asyncio
async def test_entitlement_transitions_free_to_vip_and_back(db_session):
    """15 & 16. Verify Free -> VIP immediately applies 500 limit and VIP -> Free applies 50 limit."""
    user = await create_user(db_session, "transition@example.com", is_premium=False)
    config = AppConfig()

    # 1. As FREE user
    status_free = await get_user_daily_quota_status(db_session, user, config)
    assert status_free["tier"] == "FREE"
    assert status_free["base_daily_limit"] == 50

    # 2. Upgrade to VIP
    user.is_premium = True
    await db_session.commit()

    status_vip = await get_user_daily_quota_status(db_session, user, config)
    assert status_vip["tier"] == "VIP"
    assert status_vip["base_daily_limit"] == 500

    # 3. Downgrade to Free
    user.is_premium = False
    await db_session.commit()

    status_back = await get_user_daily_quota_status(db_session, user, config)
    assert status_back["tier"] == "FREE"
    assert status_back["base_daily_limit"] == 50


@pytest.mark.asyncio
async def test_guest_quota_remains_separate(db_session):
    """17. Verify guest quota is separate from user quotas."""
    guest = GuestSession(
        id=uuid.uuid4(),
        guest_token_hash="hash_guest_123",
        ai_replies_used=1,
    )
    config = AppConfig(guest_ai_replies_limit=1)

    status_info = await get_user_daily_quota_status(db_session, guest, config)
    assert status_info["tier"] == "GUEST"
    assert status_info["base_daily_limit"] == 1
    assert status_info["messages_sent_today"] == 1
    assert status_info["remaining_messages_today"] == 0

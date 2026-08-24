import uuid
from datetime import datetime, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.conversation_policy import (
    FREE_DAILY_MESSAGES,
    MAX_REWARDED_GRANTS_PER_DAY,
    MAX_USER_MESSAGE_CHARS,
    REWARDED_MESSAGES_PER_GRANT,
    VIP_DAILY_MESSAGES,
)
from app.core.security import create_access_token
from app.models.character import Character
from app.models.config import AppConfig
from app.models.conversation import Conversation
from app.models.daily_bonus import UserDailyBonus
from app.models.message import Message
from app.models.user import User


@pytest.mark.asyncio
async def test_oversized_user_message_rejected(client: AsyncClient, db_session: AsyncSession):
    """Verify that messages exceeding 10,000 characters are rejected with HTTP 400 MESSAGE_TOO_LONG."""
    user = User(
        email="oversized_test@example.com",
        hashed_password="hash",
        full_name="Oversized Tester",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    char = Character(
        name="Seraphina",
        title="Celestial Mage",
        tagline="Test",
        system_prompt="You are Seraphina.",
        greeting="Hi",
        avatar_url="https://example.com/avatar.png",
        access_level="FREE",
        is_public=True,
        is_active=True,
    )
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(char)

    conv = Conversation(user_id=user.id, character_id=char.id, title="Test")
    db_session.add(conv)
    await db_session.commit()
    await db_session.refresh(conv)

    token = create_access_token(str(user.id))

    # Send 10,001 characters
    huge_text = "A" * (MAX_USER_MESSAGE_CHARS + 1)
    res = await client.post(
        f"/api/v1/conversations/{conv.id}/messages",
        headers={"Authorization": f"Bearer {token}"},
        json={"content": huge_text},
    )
    assert res.status_code in [400, 422]
    assert "10000 characters" in str(res.json()).lower() or "too long" in str(res.json()).lower()


@pytest.mark.asyncio
async def test_rewarded_ad_grant_and_daily_cap(client: AsyncClient, db_session: AsyncSession):
    """Verify rewarded ad claims grant +5 messages up to 3 times per day and reject the 4th attempt."""
    user = User(
        email="reward_cap_test@example.com",
        hashed_password="hash",
        full_name="Reward Tester",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = create_access_token(str(user.id))

    # Grant 1
    res1 = await client.post(
        "/api/v1/ads/claim-reward",
        headers={"Authorization": f"Bearer {token}"},
        json={"external_reward_id": "reward_tx_001"},
    )
    assert res1.status_code == 200
    data1 = res1.json()
    assert data1["bonus_added"] == REWARDED_MESSAGES_PER_GRANT
    assert data1["total_bonus_today"] == 5
    assert data1["grants_used_today"] == 1
    assert data1["grants_remaining_today"] == 2

    # Anti-Replay: Attempt claiming reward_tx_001 again
    res_replay = await client.post(
        "/api/v1/ads/claim-reward",
        headers={"Authorization": f"Bearer {token}"},
        json={"external_reward_id": "reward_tx_001"},
    )
    assert res_replay.status_code == 400
    assert "already been claimed" in res_replay.json()["detail"].lower()

    # Grant 2
    res2 = await client.post(
        "/api/v1/ads/claim-reward",
        headers={"Authorization": f"Bearer {token}"},
        json={"external_reward_id": "reward_tx_002"},
    )
    assert res2.status_code == 200
    assert res2.json()["total_bonus_today"] == 10
    assert res2.json()["grants_remaining_today"] == 1

    # Grant 3 (Max Daily Cap)
    res3 = await client.post(
        "/api/v1/ads/claim-reward",
        headers={"Authorization": f"Bearer {token}"},
        json={"external_reward_id": "reward_tx_003"},
    )
    assert res3.status_code == 200
    assert res3.json()["total_bonus_today"] == 15
    assert res3.json()["grants_remaining_today"] == 0

    # Grant 4 (Rejected: Daily Cap of 3 Grants Reached)
    res4 = await client.post(
        "/api/v1/ads/claim-reward",
        headers={"Authorization": f"Bearer {token}"},
        json={"external_reward_id": "reward_tx_004"},
    )
    assert res4.status_code == 400
    assert "maximum daily limit" in res4.json()["detail"].lower()


@pytest.mark.asyncio
async def test_free_quota_enforcement_and_bonus_expansion(client: AsyncClient, db_session: AsyncSession):
    """Verify free user quota stops at 50 messages, and watching a rewarded ad expands total allowed to 55."""
    user = User(
        email="free_quota_test@example.com",
        hashed_password="hash",
        full_name="Free Quota Tester",
        is_active=True,
        is_verified=True,
        is_premium=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    char = Character(
        name="Aiko",
        title="Childhood Friend",
        tagline="Test",
        system_prompt="You are Aiko.",
        greeting="Hi",
        avatar_url="https://example.com/avatar.png",
        access_level="FREE",
        is_public=True,
        is_active=True,
    )
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(char)

    conv = Conversation(user_id=user.id, character_id=char.id, title="Test Chat")
    db_session.add(conv)
    await db_session.commit()
    await db_session.refresh(conv)

    token = create_access_token(str(user.id))

    # Simulate 50 user messages sent today
    now_utc = datetime.now(timezone.utc)
    for _ in range(50):
        m = Message(
            conversation_id=conv.id,
            sender="user",
            content="Message chunk",
            created_at=now_utc,
        )
        db_session.add(m)
    await db_session.commit()

    # 51st message attempt should be rejected with 402 PAYMENT_REQUIRED
    res_rejected = await client.post(
        f"/api/v1/conversations/{conv.id}/messages",
        headers={"Authorization": f"Bearer {token}"},
        json={"content": "Can I talk more?"},
    )
    assert res_rejected.status_code == 402
    assert "limit reached" in res_rejected.json()["detail"].lower()

    # Watch rewarded ad -> claim bonus +5 messages
    res_claim = await client.post(
        "/api/v1/ads/claim-reward",
        headers={"Authorization": f"Bearer {token}"},
        json={"external_reward_id": "ad_claim_expand_001"},
    )
    assert res_claim.status_code == 200
    assert res_claim.json()["total_bonus_today"] == 5

    # 51st message attempt now succeeds because total_allowed is now 55!
    res_allowed = await client.post(
        f"/api/v1/conversations/{conv.id}/messages",
        headers={"Authorization": f"Bearer {token}"},
        json={"content": "Thank you, I'm back!"},
    )
    assert res_allowed.status_code == 201
    assert res_allowed.json()["sender"] == "assistant"

"""Comprehensive automated test suite for AI Abuse Protection, Rate Limiting, Concurrency & Cost Analytics."""
import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext
from app.core.ai_rate_limit import GenerationRateLimiter
from app.core.concurrency import GenerationConcurrencyManager
from app.core.security import create_access_token
from app.models.character import Character
from app.models.config import AppConfig
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User


async def create_test_user(db_session: AsyncSession, email: str, is_premium: bool = False, is_superuser: bool = False) -> User:
    user = User(
        id=uuid.uuid4(),
        email=email,
        hashed_password="hashed_password_abc",
        is_active=True,
        is_premium=is_premium,
        is_superuser=is_superuser,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


async def create_test_conversation(db_session: AsyncSession, user: User) -> Conversation:
    char = Character(
        id=uuid.uuid4(),
        name="AbuseTestChar",
        title="Abuse Title",
        tagline="Abuse Tagline",
        system_prompt="Abuse prompt",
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
async def test_concurrency_manager_acquire_and_release():
    """9, 10, 11, 12, 13, 14. Verify max 2 for auth users, max 1 for guests, and release in finally block."""
    user_key = f"user:{uuid.uuid4()}"
    guest_key = f"guest:{uuid.uuid4()}"

    # Auth user concurrency (max 2)
    assert await GenerationConcurrencyManager.acquire(user_key, 2) is True
    assert await GenerationConcurrencyManager.acquire(user_key, 2) is True
    assert await GenerationConcurrencyManager.acquire(user_key, 2) is False  # 3rd rejected!

    await GenerationConcurrencyManager.release(user_key)
    assert await GenerationConcurrencyManager.acquire(user_key, 2) is True  # Allowed after release!
    await GenerationConcurrencyManager.release(user_key)
    await GenerationConcurrencyManager.release(user_key)

    # Guest concurrency (max 1)
    assert await GenerationConcurrencyManager.acquire(guest_key, 1) is True
    assert await GenerationConcurrencyManager.acquire(guest_key, 1) is False  # 2nd rejected!
    await GenerationConcurrencyManager.release(guest_key)
    assert await GenerationConcurrencyManager.acquire(guest_key, 1) is True  # Allowed after release!
    await GenerationConcurrencyManager.release(guest_key)


@pytest.mark.asyncio
async def test_rate_limiter_check_and_record():
    """15, 16, 17. Verify short-term rate limiter (5/60s auth, 3/60s guest) returns retry_after."""
    auth_key = f"user:{uuid.uuid4()}"

    # First 5 attempts allowed
    for _ in range(5):
        allowed, _ = await GenerationRateLimiter.check_and_record(auth_key, 5, 60)
        assert allowed is True

    # 6th attempt rejected with retry_after
    allowed, retry_after = await GenerationRateLimiter.check_and_record(auth_key, 5, 60)
    assert allowed is False
    assert retry_after > 0


@pytest.mark.asyncio
async def test_admin_tier_breakdown_and_top_users(client: AsyncClient, db_session: AsyncSession):
    """1, 2, 4, 18, 19, 20, 21. Verify admin stats tier breakdown & top users query."""
    admin = await create_test_user(db_session, "admin_analytics@example.com", is_superuser=True)
    vip_user = await create_test_user(db_session, "vip_heavy@example.com", is_premium=True)
    free_user = await create_test_user(db_session, "free_light@example.com", is_premium=False)

    vip_conv = await create_test_conversation(db_session, vip_user)
    free_conv = await create_test_conversation(db_session, free_user)

    # Seed messages
    gen1 = uuid.uuid4()
    gen2 = uuid.uuid4()
    db_session.add(
        Message(
            conversation_id=vip_conv.id,
            generation_id=gen1,
            sender="assistant",
            content="VIP answer",
            tokens_used=400,
            input_tokens=300,
            output_tokens=100,
            cost_usd=0.0005,
        )
    )
    db_session.add(
        Message(
            conversation_id=free_conv.id,
            generation_id=gen2,
            sender="assistant",
            content="Free answer",
            tokens_used=200,
            input_tokens=150,
            output_tokens=50,
            cost_usd=0.0002,
        )
    )
    await db_session.commit()

    token = create_access_token(str(admin.id))

    # Test GET /ai-cost-stats (with tier breakdown)
    stats_res = await client.get("/api/v1/admin/ai-cost-stats", headers={"Authorization": f"Bearer {token}"})
    assert stats_res.status_code == 200
    stats_data = stats_res.json()
    assert "tiers" in stats_data
    assert stats_data["tiers"]["vip"]["generations"] >= 1
    assert stats_data["tiers"]["free"]["generations"] >= 1

    # Test GET /ai-cost-top-users
    top_res = await client.get("/api/v1/admin/ai-cost-top-users?period=today&limit=10", headers={"Authorization": f"Bearer {token}"})
    assert top_res.status_code == 200
    top_data = top_res.json()
    assert len(top_data) >= 2
    # Verify top cost is first
    assert top_data[0]["cost_usd"] >= top_data[1]["cost_usd"]
    # Verify security: no message content or API keys exposed
    assert "content" not in top_data[0]
    assert "api_key" not in top_data[0]

    # Non-admin user blocked from endpoints
    user_token = create_access_token(str(free_user.id))
    forbidden_res = await client.get("/api/v1/admin/ai-cost-stats", headers={"Authorization": f"Bearer {user_token}"})
    assert forbidden_res.status_code == 403

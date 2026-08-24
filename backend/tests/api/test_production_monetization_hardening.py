"""Comprehensive automated test suite for Production Monetization, Rewarded Bonus & Entitlement Hardening."""
import uuid
import pytest
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_access_token
from app.models.character import Character
from app.models.config import AppConfig
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User


async def create_monetization_user(db_session: AsyncSession, email: str, is_premium: bool = False, premium_until: datetime = None) -> User:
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


@pytest.mark.asyncio
async def test_rewarded_ad_claim_vip_rejection(client: AsyncClient, db_session: AsyncSession):
    """20. Verify VIP users are rejected from claiming rewarded ad bonuses with HTTP 400 VIP_REWARD_NOT_NEEDED."""
    vip_user = await create_monetization_user(db_session, "vip_ad_claim@example.com", is_premium=True, premium_until=datetime.now(timezone.utc) + timedelta(days=30))
    token = create_access_token(str(vip_user.id))

    res = await client.post(
        "/api/v1/ads/claim-reward",
        json={"external_reward_id": "reward_123"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 400
    assert res.json()["detail"] != ""
    assert res.headers["X-Error-Code"] == "VIP_REWARD_NOT_NEEDED"


@pytest.mark.asyncio
async def test_rewarded_ad_claim_guest_rejection(client: AsyncClient):
    """22. Verify unauthenticated guest requests are rejected from claiming rewarded ad bonuses with HTTP 401/400."""
    res = await client.post("/api/v1/ads/claim-reward", json={"external_reward_id": "reward_guest"})
    assert res.status_code in [400, 401]


@pytest.mark.asyncio
async def test_rewarded_ad_anti_replay_and_daily_cap(client: AsyncClient, db_session: AsyncSession):
    """14, 15, 16, 17, 18, 19. Verify single-use external_reward_id anti-replay and daily cap (15 max)."""
    free_user = await create_monetization_user(db_session, "free_ad_claim@example.com", is_premium=False)
    token = create_access_token(str(free_user.id))

    # 1. First claim succeeds (+5)
    res1 = await client.post(
        "/api/v1/ads/claim-reward",
        json={"external_reward_id": "ext_reward_101"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res1.status_code == 200
    assert res1.json()["bonus_added"] == 5

    # 2. Replay identical external_reward_id -> Rejected 400 REWARD_ALREADY_CLAIMED
    res2 = await client.post(
        "/api/v1/ads/claim-reward",
        json={"external_reward_id": "ext_reward_101"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res2.status_code == 400
    assert res2.headers["X-Error-Code"] == "REWARD_ALREADY_CLAIMED"

    # 3. Two more claims (+5 each -> 15 max)
    res3 = await client.post(
        "/api/v1/ads/claim-reward",
        json={"external_reward_id": "ext_reward_102"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res3.status_code == 200

    res4 = await client.post(
        "/api/v1/ads/claim-reward",
        json={"external_reward_id": "ext_reward_103"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res4.status_code == 200

    # 4. 4th claim exceeds 15 max daily bonus limit -> Rejected 400 REWARDED_LIMIT_REACHED
    res5 = await client.post(
        "/api/v1/ads/claim-reward",
        json={"external_reward_id": "ext_reward_104"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res5.status_code == 400
    assert res5.headers["X-Error-Code"] == "REWARDED_LIMIT_REACHED"


@pytest.mark.asyncio
async def test_revenuecat_unknown_product_rejection(db_session: AsyncSession):
    """7, 36. Verify unknown product IDs cannot grant VIP entitlement."""
    from app.schemas.payment import RevenueCatEvent, RevenueCatWebhookPayload
    from app.services.payment_service import PaymentService

    user = await create_monetization_user(db_session, "unknown_product@example.com", is_premium=False)

    payload = RevenueCatWebhookPayload(
        event=RevenueCatEvent(
            id="evt_unknown",
            type="INITIAL_PURCHASE",
            app_user_id=str(user.id),
            product_id="fake_unauthorized_sku",
            transaction_id="tx_fake_sku",
            expiration_at_ms=int((datetime.now(timezone.utc) + timedelta(days=30)).timestamp() * 1000),
        )
    )

    tx = await PaymentService.process_revenuecat_webhook(db_session, payload)
    await db_session.refresh(user)

    assert user.is_premium is False  # Unknown SKU prevented VIP grant!

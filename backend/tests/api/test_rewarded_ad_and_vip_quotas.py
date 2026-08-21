import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.config import AppConfig
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.core.security import create_access_token


@pytest.mark.asyncio
async def test_rewarded_ad_claim_and_quota_extension(
    client: AsyncClient, db_session: AsyncSession
):
    """Verify free user rewarded ad claim and daily limit extension."""
    user = User(
        email="rewarded_ad_user@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_verified=True,
        is_premium=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = create_access_token(str(user.id))

    # 1. Query initial quota status
    res_status1 = await client.get(
        "/api/v1/ads/quota-status",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_status1.status_code == 200
    data1 = res_status1.json()
    assert data1["bonus_messages_today"] == 0

    # 2. Claim rewarded ad (+5 bonus messages)
    res_claim = await client.post(
        "/api/v1/ads/claim-reward",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_claim.status_code == 200
    claim_data = res_claim.json()
    assert claim_data["success"] is True
    assert claim_data["bonus_added"] == 5
    assert claim_data["total_bonus_today"] == 5

    # 3. Query updated quota status -> bonus_messages_today is 5
    res_status2 = await client.get(
        "/api/v1/ads/quota-status",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_status2.status_code == 200
    data2 = res_status2.json()
    assert data2["bonus_messages_today"] == 5
    assert data2["total_allowed_today"] == data2["base_daily_limit"] + 5

    # Cleanup
    await db_session.delete(user)
    await db_session.commit()


@pytest.mark.asyncio
async def test_vip_user_quota_limits(
    client: AsyncClient, db_session: AsyncSession
):
    """Verify VIP user behavior when vip_limits_enabled is toggled."""
    vip_user = User(
        email="vip_quota_user@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_verified=True,
        is_premium=True,
    )
    db_session.add(vip_user)
    await db_session.commit()
    await db_session.refresh(vip_user)

    token = create_access_token(str(vip_user.id))

    # By default, VIP limits are disabled (is_unlimited is True)
    res_status1 = await client.get(
        "/api/v1/ads/quota-status",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_status1.status_code == 200
    data1 = res_status1.json()
    assert data1["is_unlimited"] is True

    # Enable VIP limits with cap of 100
    config_res = await db_session.execute(select(AppConfig).where(AppConfig.id == 1))
    config = config_res.scalar_one_or_none()
    if not config:
        config = AppConfig(id=1)
        db_session.add(config)
    config.vip_limits_enabled = True
    config.vip_daily_ai_limit = 100
    await db_session.commit()

    # Now VIP limits are active -> base_daily_limit is 100
    res_status2 = await client.get(
        "/api/v1/ads/quota-status",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_status2.status_code == 200
    data2 = res_status2.json()
    assert data2["is_unlimited"] is False
    assert data2["base_daily_limit"] == 100

    # Reset config & Cleanup
    config.vip_limits_enabled = False
    await db_session.delete(vip_user)
    await db_session.commit()

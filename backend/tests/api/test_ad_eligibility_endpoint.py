import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.user import User


@pytest.mark.asyncio
async def test_ad_eligibility_endpoint_guest(client: AsyncClient):
    """Verify guest can fetch ad eligibility."""
    res = await client.get("/api/v1/config/monetization/ad-eligibility")
    assert res.status_code == 200
    data = res.json()
    assert "admob_enabled" in data
    assert "interstitial_frequency" in data
    assert data["user_is_vip"] is False


@pytest.mark.asyncio
async def test_ad_eligibility_endpoint_vip_user(
    client: AsyncClient, db_session: AsyncSession
):
    """Verify VIP user receives user_is_vip = True."""
    vip = User(
        email="vip_ad_test@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_premium=True,
    )
    db_session.add(vip)
    await db_session.commit()
    await db_session.refresh(vip)

    token = create_access_token(str(vip.id))

    res = await client.get(
        "/api/v1/config/monetization/ad-eligibility",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["user_is_vip"] is True

    # Cleanup
    await db_session.delete(vip)
    await db_session.commit()

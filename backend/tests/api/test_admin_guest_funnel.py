import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.user import User


@pytest.mark.asyncio
async def test_admin_guest_funnel_analytics_endpoint(
    client: AsyncClient, db_session: AsyncSession
):
    """Verify that admin guest funnel analytics endpoint calculates metrics and returns 200 OK."""
    admin = User(
        email="admin_funnel_test@example.com",
        hashed_password="hashed_pwd",
        is_active=True,
        is_superuser=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    token = create_access_token(str(admin.id))

    res = await client.get(
        "/api/v1/admin/analytics/guest-funnel",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    data = res.json()
    assert "guests_today" in data
    assert "conversion_rate_pct" in data
    assert "total_guest_ai_replies" in data
    assert "funnel_sessions_created" in data

    # Cleanup
    await db_session.delete(admin)
    await db_session.commit()

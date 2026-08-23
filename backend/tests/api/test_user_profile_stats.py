import pytest
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient
from sqlalchemy import select

from app.core.security import create_access_token
from app.models.user import User


@pytest.mark.asyncio
async def test_get_my_profile_returns_stats_and_reset_time(client: AsyncClient, db_session):
    """Verify GET /api/v1/me returns favorites_count, total_messages_sent, daily_streak_days, and reset_seconds_remaining."""
    user = User(
        email="stats_user@example.com",
        hashed_password="pw",
        is_active=True,
        is_verified=True,
        current_streak_days=3,
        last_active_date=datetime.now(timezone.utc).date(),
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = create_access_token(subject=user.id)
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.get("/api/v1/me", headers=headers)
    assert res.status_code == 200
    data = res.json()

    assert "favorites_count" in data
    assert "total_messages_sent" in data
    assert "daily_streak_days" in data
    assert "reset_seconds_remaining" in data
    assert data["daily_streak_days"] >= 1
    assert data["reset_seconds_remaining"] > 0
    assert data["reset_seconds_remaining"] <= 86400

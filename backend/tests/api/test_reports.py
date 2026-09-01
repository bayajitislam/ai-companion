import pytest
import uuid
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.character import Character
from app.models.user import User
from app.core.security import create_access_token


@pytest.mark.asyncio
async def test_submit_report_as_authenticated_user(client: AsyncClient, db_session: AsyncSession):
    """Verify authenticated user can submit a safety report."""
    user = User(
        email="reporter@example.com",
        hashed_password="pw",
        is_active=True,
        is_verified=True,
    )
    char = Character(
        name="ReportedChar",
        title="Title",
        system_prompt="Prompt",
        is_public=True,
    )
    db_session.add_all([user, char])
    await db_session.commit()
    await db_session.refresh(user)
    await db_session.refresh(char)

    token = create_access_token(subject=user.id)

    response = await client.post(
        "/api/v1/reports",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "character_id": str(char.id),
            "reason": "Inappropriate AI content",
            "details": "The character said something rude.",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["reason"] == "Inappropriate AI content"
    assert data["status"] == "pending"
    assert data["character_id"] == str(char.id)
    assert data["user_id"] == str(user.id)


@pytest.mark.asyncio
async def test_submit_report_as_guest(client: AsyncClient, db_session: AsyncSession):
    """Verify guest can submit a safety report."""
    char = Character(
        name="GuestReportedChar",
        title="Title",
        system_prompt="Prompt",
        is_public=True,
    )
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(char)

    # Create guest session first
    guest_res = await client.post(
        "/api/v1/guest/session",
        json={"device_uuid": "report-guest-device-123"},
    )
    assert guest_res.status_code in [200, 201]
    access_token = guest_res.json()["access_token"]

    response = await client.post(
        "/api/v1/reports",
        headers={"Authorization": f"Bearer {access_token}"},
        json={
            "character_id": str(char.id),
            "reason": "Harmful content",
            "details": "Guest reported harmful output",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["reason"] == "Harmful content"
    assert data["status"] == "pending"
    assert data["user_id"] is None

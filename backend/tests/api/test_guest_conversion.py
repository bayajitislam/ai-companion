import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.guest import AnalyticsEvent, GuestSession
from app.models.user import User


@pytest.mark.asyncio
async def test_registration_with_guest_token_links_session_and_records_conversion(
    client: AsyncClient, db_session: AsyncSession
):
    """Verify that registering with a valid guest_token attributes the user, sets conversion timestamp, and creates analytics event."""
    # 1. Create a guest session
    sess_res = await client.post("/api/v1/guest/session")
    assert sess_res.status_code == 201
    guest_token = sess_res.json()["guest_token"]
    guest_id = sess_res.json()["guest_id"]

    # 2. Register new user passing guest_token
    reg_email = "converted_guest_test@example.com"
    reg_res = await client.post(
        "/api/v1/auth/register",
        json={
            "email": reg_email,
            "password": "Password123!",
            "full_name": "Converted Guest",
            "guest_token": guest_token,
        },
    )
    assert reg_res.status_code == 201
    user_id = reg_res.json()["id"]

    # 3. Verify User model attribution
    user_res = await db_session.execute(select(User).where(User.email == reg_email))
    user = user_res.scalar_one()
    assert str(user.signup_guest_session_id) == str(guest_id)

    # 4. Verify GuestSession conversion
    sess_db_res = await db_session.execute(
        select(GuestSession).where(GuestSession.id == user.signup_guest_session_id)
    )
    guest_sess_db = sess_db_res.scalar_one()
    assert str(guest_sess_db.converted_user_id) == str(user.id)
    assert guest_sess_db.converted_at is not None

    # 5. Verify AnalyticsEvent
    event_res = await db_session.execute(
        select(AnalyticsEvent).where(
            AnalyticsEvent.guest_session_id == guest_sess_db.id,
            AnalyticsEvent.event_name == "guest_converted_to_registered_user",
        )
    )
    event = event_res.scalar_one_or_none()
    assert event is not None
    assert str(event.user_id) == str(user.id)

    # Cleanup
    await db_session.delete(event)
    await db_session.delete(guest_sess_db)
    await db_session.delete(user)
    await db_session.commit()

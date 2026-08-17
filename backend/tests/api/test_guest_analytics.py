import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.guest import AnalyticsEvent


@pytest.mark.asyncio
async def test_record_analytics_event_flow(
    client: AsyncClient, db_session: AsyncSession
):
    """Verify that posting analytics events persists records linked to guest sessions or standalone."""
    # 1. Create guest session
    sess_res = await client.post("/api/v1/guest/session")
    assert sess_res.status_code == 201
    guest_token = sess_res.json()["guest_token"]
    guest_id = sess_res.json()["guest_id"]

    # 2. Record high-value event with guest_token
    ev_res1 = await client.post(
        "/api/v1/guest/analytics",
        json={
            "guest_token": guest_token,
            "event_name": "locked_character_clicked",
            "metadata_json": {"source": "waifu_gallery"},
        },
    )
    assert ev_res1.status_code == 201
    event_id1 = ev_res1.json()["event_id"]

    import uuid
    # Verify event DB record
    db_ev1 = (
        await db_session.execute(
            select(AnalyticsEvent).where(AnalyticsEvent.id == uuid.UUID(event_id1))
        )
    ).scalar_one()
    assert db_ev1.event_name == "locked_character_clicked"
    assert str(db_ev1.guest_session_id) == str(guest_id)
    import json
    assert json.loads(db_ev1.metadata_json) == {"source": "waifu_gallery"}

    # 3. Record standalone event without guest token
    ev_res2 = await client.post(
        "/api/v1/guest/analytics",
        json={
            "event_name": "guest_login_gate_shown",
            "metadata_json": {"screen": "chat_dialog"},
        },
    )
    assert ev_res2.status_code == 201
    event_id2 = ev_res2.json()["event_id"]

    db_ev2 = (
        await db_session.execute(
            select(AnalyticsEvent).where(AnalyticsEvent.id == uuid.UUID(event_id2))
        )
    ).scalar_one()
    assert db_ev2.event_name == "guest_login_gate_shown"
    assert db_ev2.guest_session_id is None

    # Cleanup
    await db_session.delete(db_ev1)
    await db_session.delete(db_ev2)
    await db_session.commit()

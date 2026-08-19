import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.character import Character
from app.models.config import AppConfig


@pytest.mark.asyncio
async def test_guest_chat_flow(client: AsyncClient, db_session: AsyncSession):
    """Verify full guest chat trial workflow: 1st response succeeds, 2nd response denied, non-featured denied."""
    # 1. Seed featured waifu and non-featured waifu
    featured_char = Character(
        name="Aiko Featured Waifu",
        title="Featured Companion",
        system_prompt="You are a flirty waifu.",
        greeting="Hey darling!",
        is_public=True,
        is_featured=True,
        is_active=True,
    )
    locked_char = Character(
        name="Reina Locked Waifu",
        title="Standard Companion",
        system_prompt="You are an anime waifu.",
        greeting="Hello user!",
        is_public=True,
        is_featured=False,
        access_level="FREE",
        is_active=True,
    )
    db_session.add_all([featured_char, locked_char])
    await db_session.commit()
    await db_session.refresh(featured_char)
    await db_session.refresh(locked_char)

    # 2. Create guest session
    sess_res = await client.post("/api/v1/guest/session")
    assert sess_res.status_code == 201
    guest_token = sess_res.json()["guest_token"]

    # 3. Chat with locked character -> DENIED (403 Forbidden)
    locked_res = await client.post(
        "/api/v1/guest/chat",
        json={
            "guest_token": guest_token,
            "character_id": str(locked_char.id),
            "message": "Hi Reina!",
        },
    )
    assert locked_res.status_code == 403
    assert "Registration required" in locked_res.json()["detail"]

    # 4. First chat with featured character -> SUCCESS (200 OK)
    chat_res1 = await client.post(
        "/api/v1/guest/chat",
        json={
            "guest_token": guest_token,
            "character_id": str(featured_char.id),
            "message": "Hello Aiko!",
        },
    )
    assert chat_res1.status_code == 200
    data1 = chat_res1.json()
    assert "reply" in data1
    assert data1["guest_ai_replies_remaining"] == 0
    assert data1["registration_required"] is True

    # 5. Second chat with featured character -> DENIED (402 Payment/Registration Required)
    chat_res2 = await client.post(
        "/api/v1/guest/chat",
        json={
            "guest_token": guest_token,
            "character_id": str(featured_char.id),
            "message": "Are you still there?",
        },
    )
    assert chat_res2.status_code == 402
    assert "trial reply limit reached" in chat_res2.json()["detail"]

    # Cleanup
    await db_session.delete(featured_char)
    await db_session.delete(locked_char)
    await db_session.commit()


@pytest.mark.asyncio
async def test_guest_chat_ai_gateway_contract_and_fallback(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Regression test proving guest chat consumes AIGatewayService content and uses greeting only as fallback."""
    char = Character(
        name="Elena Waifu",
        title="Test Companion",
        system_prompt="You are Elena.",
        greeting="Unique Custom Greeting!",
        is_public=True,
        is_featured=True,
        is_active=True,
    )
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(char)

    # 1. Test AI Gateway returning generated content
    sess_res = await client.post("/api/v1/guest/session")
    guest_token = sess_res.json()["guest_token"]

    async def mock_ai_response_success(*args, **kwargs):
        return {
            "content": "AI Generated Companion Response Text",
            "input_tokens": 10,
            "output_tokens": 15,
            "tokens_used": 25,
            "model_used": "test-model",
            "cost_usd": 0.0001,
        }

    monkeypatch.setattr("app.services.ai_gateway.generate_companion_ai_response", mock_ai_response_success)

    res1 = await client.post(
        "/api/v1/guest/chat",
        json={
            "guest_token": guest_token,
            "character_id": str(char.id),
            "message": "Hello Elena!",
        },
    )
    assert res1.status_code == 200
    assert res1.json()["reply"] == "AI Generated Companion Response Text"
    assert res1.json()["reply"] != char.greeting

    # 2. Test Fallback to character.greeting when AI Gateway fails / returns empty
    sess_res2 = await client.post("/api/v1/guest/session")
    guest_token2 = sess_res2.json()["guest_token"]

    async def mock_ai_response_exception(*args, **kwargs):
        raise RuntimeError("Simulated AI Provider Outage")

    monkeypatch.setattr("app.services.ai_gateway.generate_companion_ai_response", mock_ai_response_exception)

    res2 = await client.post(
        "/api/v1/guest/chat",
        json={
            "guest_token": guest_token2,
            "character_id": str(char.id),
            "message": "Are you working?",
        },
    )
    assert res2.status_code == 200
    assert res2.json()["reply"] == char.greeting

    # Cleanup
    await db_session.delete(char)
    await db_session.commit()


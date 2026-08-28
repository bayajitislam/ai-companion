import uuid
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_start_conversation(client: AsyncClient, db_session):
    # Register & Login User
    await client.post(
        "/api/v1/auth/register",
        json={"email": "chatuser@example.com", "password": "Password123"},
    )
    from sqlalchemy import select
    from app.models.user import User
    res = await db_session.execute(select(User).where(User.email == "chatuser@example.com"))
    user = res.scalar_one()
    user.is_verified = True
    user.is_premium = True
    await db_session.commit()

    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "chatuser@example.com", "password": "Password123"},
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create character
    char_res = await client.post(
        "/api/v1/characters",
        json={
            "name": "Nova",
            "title": "Cosmic AI",
            "system_prompt": "You are Nova.",
            "greeting": "Welcome to the stars!",
            "is_public": False,
        },
        headers=headers,
    )
    char_id = char_res.json()["id"]

    # Start conversation
    conv_res = await client.post(
        "/api/v1/conversations",
        json={"character_id": char_id},
        headers=headers,
    )
    assert conv_res.status_code == 201
    conv_data = conv_res.json()
    assert conv_data["character_id"] == char_id
    conv_id = conv_data["id"]

    # Verify initial greeting message was created
    msg_res = await client.get(
        f"/api/v1/conversations/{conv_id}/messages",
        headers=headers,
    )
    assert msg_res.status_code == 200
    messages = msg_res.json()
    assert len(messages) == 1
    assert messages[0]["sender"] == "assistant"
    assert messages[0]["content"] == "Welcome to the stars!"


@pytest.mark.asyncio
async def test_send_message_and_receive_ai_response(client: AsyncClient, db_session):
    # Setup user & character
    await client.post(
        "/api/v1/auth/register",
        json={"email": "talker@example.com", "password": "Password123"},
    )
    from sqlalchemy import select
    from app.models.user import User
    res = await db_session.execute(select(User).where(User.email == "talker@example.com"))
    user = res.scalar_one()
    user.is_verified = True
    user.is_premium = True
    await db_session.commit()

    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "talker@example.com", "password": "Password123"},
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    char_res = await client.post(
        "/api/v1/characters",
        json={
            "name": "Atlas",
            "title": "Philosopher",
            "system_prompt": "You are Atlas.",
            "is_public": False,
        },
        headers=headers,
    )
    char_id = char_res.json()["id"]

    conv_res = await client.post(
        "/api/v1/conversations",
        json={"character_id": char_id},
        headers=headers,
    )
    conv_id = conv_res.json()["id"]

    from unittest.mock import patch
    with patch("app.api.v1.endpoints.conversations.generate_companion_ai_response") as mock_ai:
        mock_ai.return_value = {
            "content": "Existence is beauty.",
            "tokens_used": 10,
            "input_tokens": 5,
            "output_tokens": 5,
            "model_used": "gemini-3.5-flash",
            "cost_usd": 0.0001,
        }
        # Send user message
        send_res = await client.post(
            f"/api/v1/conversations/{conv_id}/messages",
            json={"content": "What is the meaning of existence?"},
            headers=headers,
        )
        assert send_res.status_code == 201
        ai_msg = send_res.json()
        assert ai_msg["sender"] == "assistant"
        assert "content" in ai_msg
        assert len(ai_msg["content"]) > 0
        assert ai_msg["tokens_used"] >= 0

    # Fetch history
    history_res = await client.get(
        f"/api/v1/conversations/{conv_id}/messages",
        headers=headers,
    )
    history = history_res.json()
    assert len(history) == 2  # user message + assistant message
    assert history[0]["sender"] == "user"
    assert history[0]["content"] == "What is the meaning of existence?"
    assert history[1]["sender"] == "assistant"


@pytest.mark.asyncio
async def test_message_idempotency_prevents_duplicate_generation(client: AsyncClient, db_session):
    """Verify sending duplicate message with same idempotency_key returns cached response."""
    await client.post("/api/v1/auth/register", json={"email": "idem@example.com", "password": "Password123"})
    from sqlalchemy import select
    from app.models.user import User
    res = await db_session.execute(select(User).where(User.email == "idem@example.com"))
    user = res.scalar_one()
    user.is_verified = True
    user.is_premium = True
    await db_session.commit()

    login = await client.post("/api/v1/auth/login", json={"email": "idem@example.com", "password": "Password123"})
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    char = await client.post("/api/v1/characters", json={"name": "IdemChar", "title": "Test", "system_prompt": "Hi"}, headers=headers)
    conv = await client.post("/api/v1/conversations", json={"character_id": char.json()["id"]}, headers=headers)
    conv_id = conv.json()["id"]

    idem_key = "unique_mobile_retry_12345"

    from unittest.mock import patch
    with patch("app.api.v1.endpoints.conversations.generate_companion_ai_response") as mock_ai:
        mock_ai.return_value = {
            "content": "Cached response",
            "tokens_used": 10,
            "input_tokens": 5,
            "output_tokens": 5,
            "model_used": "gemini-3.5-flash",
            "cost_usd": 0.0001,
        }
        # 1st Send
        res1 = await client.post(
            f"/api/v1/conversations/{conv_id}/messages",
            json={"content": "Hello world", "idempotency_key": idem_key},
            headers=headers,
        )
        assert res1.status_code == 201
        msg1 = res1.json()

        # 2nd Send (Retry with same idempotency key)
        res2 = await client.post(
            f"/api/v1/conversations/{conv_id}/messages",
            json={"content": "Hello world", "idempotency_key": idem_key},
            headers=headers,
        )
        assert res2.status_code == 201
        msg2 = res2.json()

        # Verify same assistant response message ID returned
        assert msg1["id"] == msg2["id"]


@pytest.mark.asyncio
async def test_conversation_user_isolation(client: AsyncClient, db_session):
    from sqlalchemy import select
    from app.models.user import User

    # User 1 starts conversation
    await client.post(
        "/api/v1/auth/register",
        json={"email": "owner@example.com", "password": "Password123"},
    )
    res1 = await db_session.execute(select(User).where(User.email == "owner@example.com"))
    u1 = res1.scalar_one()
    u1.is_verified = True
    u1.is_premium = True
    await db_session.commit()

    u1_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "Password123"},
    )
    t1 = u1_login.json()["access_token"]

    char_res = await client.post(
        "/api/v1/characters",
        json={"name": "PrivChar", "title": "Private", "system_prompt": "Priv", "is_public": False},
        headers={"Authorization": f"Bearer {t1}"},
    )
    char_id = char_res.json()["id"]

    conv_res = await client.post(
        "/api/v1/conversations",
        json={"character_id": char_id},
        headers={"Authorization": f"Bearer {t1}"},
    )
    conv_id = conv_res.json()["id"]

    # User 2 tries to access User 1's conversation
    await client.post(
        "/api/v1/auth/register",
        json={"email": "intruder@example.com", "password": "Password123"},
    )
    res2 = await db_session.execute(select(User).where(User.email == "intruder@example.com"))
    u2 = res2.scalar_one()
    u2.is_verified = True
    await db_session.commit()

    u2_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "intruder@example.com", "password": "Password123"},
    )
    t1 = u1_login.json()["access_token"]

    char_res = await client.post(
        "/api/v1/characters",
        json={"name": "PrivChar", "title": "Private", "system_prompt": "Priv", "is_public": False},
        headers={"Authorization": f"Bearer {t1}"},
    )
    char_id = char_res.json()["id"]

    conv_res = await client.post(
        "/api/v1/conversations",
        json={"character_id": char_id},
        headers={"Authorization": f"Bearer {t1}"},
    )
    conv_id = conv_res.json()["id"]

    # User 2 tries to access User 1's conversation
    await client.post(
        "/api/v1/auth/register",
        json={"email": "intruder@example.com", "password": "Password123"},
    )
    u2_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "intruder@example.com", "password": "Password123"},
    )
    t2 = u2_login.json()["access_token"]

    # User 2 tries GET conversation
    get_res = await client.get(
        f"/api/v1/conversations/{conv_id}",
        headers={"Authorization": f"Bearer {t2}"},
    )
    assert get_res.status_code == 404

    # User 2 tries POST message
    post_res = await client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        json={"content": "Can I read your chat?"},
        headers={"Authorization": f"Bearer {t2}"},
    )
    assert post_res.status_code == 404


@pytest.mark.asyncio
async def test_delete_archived_conversation_permanently(client: AsyncClient, db_session):
    # 1. Setup User & Character
    await client.post(
        "/api/v1/auth/register",
        json={"email": "archivedel@example.com", "password": "Password123"},
    )
    from sqlalchemy import select
    from app.models.user import User
    from app.models.character import Character
    res = await db_session.execute(select(User).where(User.email == "archivedel@example.com"))
    user = res.scalar_one()
    user.is_verified = True
    user.is_premium = True
    await db_session.commit()

    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "archivedel@example.com", "password": "Password123"},
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create character
    char_res = await client.post(
        "/api/v1/characters",
        json={"name": "TempChar", "title": "To be deleted", "system_prompt": "Temp", "is_public": False},
        headers=headers,
    )
    char_id = char_res.json()["id"]

    # Start conversation
    conv_res = await client.post(
        "/api/v1/conversations",
        json={"character_id": char_id},
        headers=headers,
    )
    conv_id = conv_res.json()["id"]

    # Send a message
    await client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        json={"content": "Hello TempChar!"},
        headers=headers,
    )

    # 2. Soft-delete the character (make it archived)
    char_db = await db_session.get(Character, uuid.UUID(char_id))
    char_db.is_deleted = True
    char_db.is_active = False
    await db_session.commit()

    # Verify GET /conversations returns it with is_archived=True
    list_res = await client.get("/api/v1/conversations", headers=headers)
    assert list_res.status_code == 200
    assert any(c["id"] == conv_id and c["is_archived"] is True for c in list_res.json())

    # 3. DELETE /conversations/{conv_id}
    del_res = await client.delete(f"/api/v1/conversations/{conv_id}", headers=headers)
    assert del_res.status_code == 200
    assert "permanently deleted" in del_res.json()["message"]

    # 4. Verify GET /conversations NO LONGER returns the conversation!
    list_res_after = await client.get("/api/v1/conversations", headers=headers)
    assert list_res_after.status_code == 200
    assert not any(c["id"] == conv_id for c in list_res_after.json())


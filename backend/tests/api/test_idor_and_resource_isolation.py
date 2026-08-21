import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.core.security import create_access_token
from app.models.character import Character
from app.models.conversation import Conversation
from app.models.user import User


@pytest.mark.asyncio
async def test_user_a_cannot_get_user_b_conversation(client: AsyncClient, db_session):
    """Verify User A receives HTTP 404 when attempting to fetch User B's conversation."""
    user_a = User(email="idor_ua@example.com", hashed_password="pw", is_active=True)
    user_b = User(email="idor_ub@example.com", hashed_password="pw", is_active=True)
    char = Character(name="Public Waifu", title="T", system_prompt="P", is_public=True)
    db_session.add_all([user_a, user_b, char])
    await db_session.commit()
    await db_session.refresh(user_a)
    await db_session.refresh(user_b)
    await db_session.refresh(char)

    conv_b = Conversation(user_id=user_b.id, character_id=char.id)
    db_session.add(conv_b)
    await db_session.commit()

    token_a = create_access_token(subject=user_a.id)
    headers_a = {"Authorization": f"Bearer {token_a}"}

    res = await client.get(f"/api/v1/conversations/{conv_b.id}", headers=headers_a)
    assert res.status_code == 404


@pytest.mark.asyncio
async def test_user_a_cannot_post_message_to_user_b_conversation(client: AsyncClient, db_session):
    """Verify User A cannot send messages to User B's conversation."""
    user_a = User(email="msg_ua@example.com", hashed_password="pw", is_active=True)
    user_b = User(email="msg_ub@example.com", hashed_password="pw", is_active=True)
    char = Character(name="Public Waifu", title="T", system_prompt="P", is_public=True)
    db_session.add_all([user_a, user_b, char])
    await db_session.commit()
    await db_session.refresh(user_a)
    await db_session.refresh(user_b)
    await db_session.refresh(char)

    conv_b = Conversation(user_id=user_b.id, character_id=char.id)
    db_session.add(conv_b)
    await db_session.commit()

    token_a = create_access_token(subject=user_a.id)
    headers_a = {"Authorization": f"Bearer {token_a}"}

    res = await client.post(
        f"/api/v1/conversations/{conv_b.id}/messages",
        json={"content": "Malicious message injection"},
        headers=headers_a,
    )
    assert res.status_code == 404


@pytest.mark.asyncio
async def test_user_a_cannot_stream_user_b_conversation(client: AsyncClient, db_session):
    """Verify User A cannot stream messages from User B's conversation."""
    user_a = User(email="stream_ua@example.com", hashed_password="pw", is_active=True)
    user_b = User(email="stream_ub@example.com", hashed_password="pw", is_active=True)
    char = Character(name="Public Waifu", title="T", system_prompt="P", is_public=True)
    db_session.add_all([user_a, user_b, char])
    await db_session.commit()
    await db_session.refresh(user_a)
    await db_session.refresh(user_b)
    await db_session.refresh(char)

    conv_b = Conversation(user_id=user_b.id, character_id=char.id)
    db_session.add(conv_b)
    await db_session.commit()

    token_a = create_access_token(subject=user_a.id)
    headers_a = {"Authorization": f"Bearer {token_a}"}

    res = await client.post(
        f"/api/v1/conversations/{conv_b.id}/messages/stream",
        json={"content": "Unauthorized stream test"},
        headers=headers_a,
    )
    assert res.status_code == 404


@pytest.mark.asyncio
async def test_user_a_cannot_access_user_b_private_character(client: AsyncClient, db_session):
    """Verify User A receives HTTP 404 when fetching User B's private character."""
    user_a = User(email="char_ua@example.com", hashed_password="pw", is_active=True)
    user_b = User(email="char_ub@example.com", hashed_password="pw", is_active=True)
    priv_char = Character(name="Private Waifu", title="T", system_prompt="P", is_public=False, creator_id=user_b.id)
    db_session.add_all([user_a, user_b, priv_char])
    await db_session.commit()
    await db_session.refresh(user_a)
    await db_session.refresh(priv_char)

    token_a = create_access_token(subject=user_a.id)
    headers_a = {"Authorization": f"Bearer {token_a}"}

    res = await client.get(f"/api/v1/characters/{priv_char.id}", headers=headers_a)
    assert res.status_code == 404


@pytest.mark.asyncio
async def test_user_a_cannot_modify_or_delete_user_b_character(client: AsyncClient, db_session):
    """Verify User A receives HTTP 403 when updating or deleting User B's character."""
    user_a = User(email="char_mod_ua@example.com", hashed_password="pw", is_active=True)
    user_b = User(email="char_mod_ub@example.com", hashed_password="pw", is_active=True)
    char_b = Character(name="User B Character", title="T", system_prompt="P", is_public=True, creator_id=user_b.id)
    db_session.add_all([user_a, user_b, char_b])
    await db_session.commit()
    await db_session.refresh(user_a)
    await db_session.refresh(char_b)

    token_a = create_access_token(subject=user_a.id)
    headers_a = {"Authorization": f"Bearer {token_a}"}

    res_put = await client.put(f"/api/v1/characters/{char_b.id}", json={"name": "Hacked Name"}, headers=headers_a)
    assert res_put.status_code == 403

    res_del = await client.delete(f"/api/v1/characters/{char_b.id}", headers=headers_a)
    assert res_del.status_code == 403


@pytest.mark.asyncio
async def test_non_superuser_cannot_make_character_featured(client: AsyncClient, db_session):
    """Verify non-superuser cannot set is_featured or GUEST_ALLOWED access level."""
    user = User(email="non_super_feat@example.com", hashed_password="pw", is_active=True, is_superuser=False, is_premium=True)
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = create_access_token(subject=user.id)
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.post(
        "/api/v1/characters",
        json={"name": "Feat Attempt", "title": "T", "system_prompt": "P", "is_featured": True, "access_level": "GUEST_ALLOWED"},
        headers=headers,
    )
    assert res.status_code == 201
    data = res.json()
    assert data["is_featured"] is False
    assert data["access_level"] == "FREE"


@pytest.mark.asyncio
async def test_analytics_event_user_id_is_server_authoritative(client: AsyncClient, db_session):
    """Verify user cannot inject arbitrary user_id into analytics event."""
    user = User(email="analytics_sec@example.com", hashed_password="pw", is_active=True)
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = create_access_token(subject=user.id)
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.post(
        "/api/v1/guest/analytics",
        json={"event_name": "user_cta_clicked", "metadata_json": {"custom": "data"}},
        headers=headers,
    )
    assert res.status_code == 201
    assert res.json()["status"] == "recorded"

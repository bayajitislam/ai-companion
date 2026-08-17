import pytest
from httpx import AsyncClient
from app.core.security import create_access_token
from app.models.character import Character
from app.models.conversation import Conversation
from app.models.user import User
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_user_cannot_access_other_user_conversation(
    client: AsyncClient, db_session: AsyncSession
):
    """Verify User B cannot view User A's conversation details."""
    # 1. Create User A
    user_a = User(
        email="usera_iso@example.com",
        hashed_password="hash_password_a",
        is_active=True,
    )
    # 2. Create User B
    user_b = User(
        email="userb_iso@example.com",
        hashed_password="hash_password_b",
        is_active=True,
    )
    db_session.add_all([user_a, user_b])
    await db_session.commit()
    await db_session.refresh(user_a)
    await db_session.refresh(user_b)

    # 3. Create Character
    char = Character(
        name="Nova Isolation",
        title="Cosmic Guide",
        system_prompt="You are Nova.",
        is_public=True,
    )
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(char)

    # 4. Create User A's Conversation
    conv_a = Conversation(
        user_id=user_a.id,
        character_id=char.id,
    )
    db_session.add(conv_a)
    await db_session.commit()
    await db_session.refresh(conv_a)

    # 5. Authenticate as User B
    token_b = create_access_token(subject=user_b.id)
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # 6. User B tries to GET User A's conversation
    response = await client.get(f"/api/v1/conversations/{conv_a.id}", headers=headers_b)
    assert response.status_code in [403, 404]

    # 7. User B tries to send a message to User A's conversation
    response_msg = await client.post(
        f"/api/v1/conversations/{conv_a.id}/messages",
        headers=headers_b,
        json={"content": "Malicious intrusion attempt"},
    )
    assert response_msg.status_code in [403, 404]

    # 8. User B tries to stream a message to User A's conversation
    response_stream = await client.post(
        f"/api/v1/conversations/{conv_a.id}/messages/stream",
        headers=headers_b,
        json={"content": "Malicious stream attempt"},
    )
    assert response_stream.status_code in [403, 404]


@pytest.mark.asyncio
async def test_user_cannot_access_other_user_private_character(
    client: AsyncClient, db_session: AsyncSession
):
    """Verify User B cannot access User A's private character."""
    # 1. Create User A and User B
    user_a = User(email="user_a_priv@example.com", hashed_password="pwd", is_active=True)
    user_b = User(email="user_b_priv@example.com", hashed_password="pwd", is_active=True)
    db_session.add_all([user_a, user_b])
    await db_session.commit()
    await db_session.refresh(user_a)
    await db_session.refresh(user_b)

    # 2. Create User A's private character
    priv_char = Character(
        name="Private Companion A",
        title="Personal Journal",
        system_prompt="Private thoughts.",
        is_public=False,
        creator_id=user_a.id,
    )
    db_session.add(priv_char)
    await db_session.commit()
    await db_session.refresh(priv_char)

    # 3. User B attempts to access private character
    token_b = create_access_token(subject=user_b.id)
    headers_b = {"Authorization": f"Bearer {token_b}"}

    response = await client.get(f"/api/v1/characters/{priv_char.id}", headers=headers_b)
    assert response.status_code in [403, 404]

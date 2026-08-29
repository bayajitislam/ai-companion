import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.conversation_policy import (
    apply_companion_placeholders,
    extract_clean_display_name,
    format_clean_user_display_name,
)
from app.api.deps import AuthContext
from app.models.character import Character
from app.models.guest import GuestSession
from app.models.user import User


def test_apply_companion_placeholders_unit():
    """Verify all variations of user and character placeholders are substituted correctly."""
    user_name = "Bayajit"
    char_name = "Aiko"

    # User placeholder variations
    assert apply_companion_placeholders("Hello {{user.name}}!", user_name=user_name) == "Hello Bayajit!"
    assert apply_companion_placeholders("Hello {user.name}!", user_name=user_name) == "Hello Bayajit!"
    assert apply_companion_placeholders("Hello {{user_name}}!", user_name=user_name) == "Hello Bayajit!"
    assert apply_companion_placeholders("Hello {user_name}!", user_name=user_name) == "Hello Bayajit!"
    assert apply_companion_placeholders("Hello {{userName}}!", user_name=user_name) == "Hello Bayajit!"
    assert apply_companion_placeholders("Hello {userName}!", user_name=user_name) == "Hello Bayajit!"
    assert apply_companion_placeholders("Hello {{user}}!", user_name=user_name) == "Hello Bayajit!"
    assert apply_companion_placeholders("Hello {user}!", user_name=user_name) == "Hello Bayajit!"

    # Character placeholder variations
    assert apply_companion_placeholders("I am {{char.name}}", user_name=user_name, char_name=char_name) == "I am Aiko"
    assert apply_companion_placeholders("I am {char.name}", user_name=user_name, char_name=char_name) == "I am Aiko"
    assert apply_companion_placeholders("I am {{char_name}}", user_name=user_name, char_name=char_name) == "I am Aiko"
    assert apply_companion_placeholders("I am {char_name}", user_name=user_name, char_name=char_name) == "I am Aiko"
    assert apply_companion_placeholders("I am {{char}}", user_name=user_name, char_name=char_name) == "I am Aiko"
    assert apply_companion_placeholders("I am {char}", user_name=user_name, char_name=char_name) == "I am Aiko"
    assert apply_companion_placeholders("I am {{character}}", user_name=user_name, char_name=char_name) == "I am Aiko"
    assert apply_companion_placeholders("I am {character}", user_name=user_name, char_name=char_name) == "I am Aiko"
    assert apply_companion_placeholders("I am {{bot}}", user_name=user_name, char_name=char_name) == "I am Aiko"

    # Combined complex template
    template = "Hey {{user.name}}, my name is {{char.name}}! Glad you're here, {user}. - {char}"
    expected = "Hey Bayajit, my name is Aiko! Glad you're here, Bayajit. - Aiko"
    assert apply_companion_placeholders(template, user_name=user_name, char_name=char_name) == expected


def test_extract_clean_display_name_unit():
    """Verify safe display name extraction without AttributeError for guest or registered users."""
    # Guest context
    guest_ctx = AuthContext(is_guest=True, guest_session=GuestSession())
    assert extract_clean_display_name(guest_ctx) == "Friend"

    # None context
    assert extract_clean_display_name(None) == "Friend"

    # Authenticated user context
    user = User(email="bayajit.islam@example.com", full_name="BAYAJIT ISLAM")
    user_ctx = AuthContext(is_guest=False, user=user)
    assert extract_clean_display_name(user_ctx, first_name_only=True) == "Bayajit"
    assert extract_clean_display_name(user_ctx, first_name_only=False) == "Bayajit Islam"


@pytest.mark.asyncio
async def test_guest_greeting_message_placeholders_integration(
    client: AsyncClient,
    db_session: AsyncSession,
):
    """Integration test: Verify guest user conversation receives greeting with properly resolved {{user.name}} and {{char.name}}."""
    # 1. Create a character with placeholders in greeting
    char = Character(
        name="Lashara Queen",
        title="Royal Waifu",
        system_prompt="You are {{char.name}} talking with {{user.name}}.",
        greeting="Hello {{user.name}}, welcome to my realm! I am {{char.name}}. Glad you came, {user}!",
        is_public=True,
        is_featured=True,
        is_active=True,
    )
    db_session.add(char)
    await db_session.commit()
    await db_session.refresh(char)

    # 2. Create guest session
    sess_res = await client.post("/api/v1/guest/session")
    assert sess_res.status_code == 201
    guest_token = sess_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {guest_token}"}

    # 3. Create conversation as guest
    conv_res = await client.post(
        "/api/v1/conversations",
        json={"character_id": str(char.id)},
        headers=headers,
    )
    assert conv_res.status_code == 201
    conv_id = conv_res.json()["id"]

    # 4. Fetch messages to check greeting
    msg_res = await client.get(
        f"/api/v1/conversations/{conv_id}/messages",
        headers=headers,
    )
    assert msg_res.status_code == 200
    messages = msg_res.json()
    assert len(messages) >= 1
    greeting_msgs = [m for m in messages if m["sender"] == "assistant"]
    assert len(greeting_msgs) >= 1
    greeting_content = greeting_msgs[0]["content"]

    # Verify placeholders are properly resolved to Friend and character name
    assert "{{user.name}}" not in greeting_content
    assert "{user.name}" not in greeting_content
    assert "{{char.name}}" not in greeting_content
    assert "{user}" not in greeting_content
    assert "Hello Friend, welcome to my realm! I am Lashara Queen. Glad you came, Friend!" == greeting_content

    # 5. Send message as guest to verify no AttributeError in generation service
    chat_res = await client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        json={"content": "Hi Lashara Queen!"},
        headers=headers,
    )
    assert chat_res.status_code == 201
    assert "reply" not in chat_res.json() or chat_res.json().get("content")

    # 6. Test Conversation Reset preserves clean greeting
    reset_res = await client.delete(
        f"/api/v1/conversations/{conv_id}",
        headers=headers,
    )
    assert reset_res.status_code == 200

    reset_msgs_res = await client.get(
        f"/api/v1/conversations/{conv_id}/messages",
        headers=headers,
    )
    assert reset_msgs_res.status_code == 200
    reset_messages = reset_msgs_res.json()
    assert len(reset_messages) == 1
    assert reset_messages[0]["content"] == "Hello Friend, welcome to my realm! I am Lashara Queen. Glad you came, Friend!"

    # Cleanup
    await db_session.delete(char)
    await db_session.commit()

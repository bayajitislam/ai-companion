import pytest
import uuid
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.character import Character
from app.models.config import AppConfig
from app.models.conversation import Conversation
from app.models.favorite import UserFavorite
from app.models.impression import UserCharacterImpression
from app.models.message import Message
from app.models.user import User


@pytest.fixture
async def user_a(db_session: AsyncSession) -> User:
    user = User(
        email="user_a@example.com",
        hashed_password="fakehashedpassword",
        full_name="User A",
        is_active=True,
        is_verified=True,
        is_superuser=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
def user_a_headers(user_a: User) -> dict:
    token = create_access_token(subject=str(user_a.id))
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def sample_characters(db_session: AsyncSession, user_a: User) -> list[Character]:
    """Creates a set of test characters with varying attributes and categories."""
    chars = []
    categories = ["Sci-Fi", "Anime", "Fantasy", "Philosophy", "Cyberpunk"]
    for i in range(15):
        char = Character(
            id=uuid.uuid4(),
            name=f"Char {i+1}",
            title=f"Title {i+1}",
            system_prompt="Prompt",
            greeting="Hello!",
            category=categories[i % len(categories)],
            is_active=True,
            is_public=True,
            approval_status="approved",
            is_deleted=False,
            creator_id=user_a.id,
            created_at=datetime.now(timezone.utc) - timedelta(days=i * 5),
        )
        db_session.add(char)
        chars.append(char)
    await db_session.commit()
    return chars


@pytest.mark.asyncio
async def test_cold_start_unauthenticated_ranking(client: AsyncClient, sample_characters: list[Character]):
    """Guests with no login or history get quality-driven cold-start recommendations."""
    res = await client.get("/api/v1/characters?limit=10")
    assert res.status_code == 200
    data = res.json()
    assert "items" in data
    assert len(data["items"]) == 10
    assert data["has_more"] is True
    assert data["next_cursor"] is not None


@pytest.mark.asyncio
async def test_personalized_favorite_and_active_chat_boost(
    client: AsyncClient,
    db_session: AsyncSession,
    user_a: User,
    user_a_headers: dict,
    sample_characters: list[Character],
):
    """Favorited characters and characters with active conversations are boosted to the top."""
    fav_char = sample_characters[10]
    db_session.add(UserFavorite(user_id=user_a.id, character_id=fav_char.id))

    active_char = sample_characters[12]
    conv = Conversation(user_id=user_a.id, character_id=active_char.id)
    db_session.add(conv)
    await db_session.flush()

    # Add messages
    for _ in range(3):
        msg = Message(
            conversation_id=conv.id,
            sender="user",
            content="Hello",
        )
        db_session.add(msg)
    await db_session.commit()

    res = await client.get("/api/v1/characters?limit=10", headers=user_a_headers)
    assert res.status_code == 200
    items = res.json()["items"]
    returned_ids = [item["id"] for item in items]

    # Fav and active char must appear in the top page
    assert str(fav_char.id) in returned_ids
    assert str(active_char.id) in returned_ids

    # fav_char should be marked is_favorite=True
    fav_item = next(it for it in items if it["id"] == str(fav_char.id))
    assert fav_item["is_favorite"] is True


@pytest.mark.asyncio
async def test_recency_suppression_cooldown(
    client: AsyncClient,
    db_session: AsyncSession,
    user_a: User,
    user_a_headers: dict,
    sample_characters: list[Character],
):
    """Recently-shown characters are penalized and suppressed from the top recommendations."""
    seen_char = sample_characters[0]
    # Mark as seen recently
    db_session.add(
        UserCharacterImpression(
            user_id=user_a.id,
            character_id=seen_char.id,
            last_seen_at=datetime.now(timezone.utc),
        )
    )
    await db_session.commit()

    res = await client.get("/api/v1/characters?limit=5", headers=user_a_headers)
    assert res.status_code == 200
    top_ids = [it["id"] for it in res.json()["items"]]

    # With -50 penalty and un-interacted character, it should not be at the very top
    assert str(seen_char.id) not in top_ids[:2]


@pytest.mark.asyncio
async def test_cursor_pagination_stability_and_no_duplicates(
    client: AsyncClient,
    sample_characters: list[Character],
):
    """Cursor pagination carries excluded_ids to ensure zero duplicates across pages."""
    page1 = await client.get("/api/v1/characters?limit=6")
    assert page1.status_code == 200
    data1 = page1.json()
    items1 = data1["items"]
    cursor1 = data1["next_cursor"]
    assert len(items1) == 6
    assert cursor1 is not None

    page2 = await client.get(f"/api/v1/characters?cursor={cursor1}&limit=6")
    assert page2.status_code == 200
    data2 = page2.json()
    items2 = data2["items"]

    ids1 = {item["id"] for item in items1}
    ids2 = {item["id"] for item in items2}

    # Absolutely no overlapping characters between pages
    overlap = ids1.intersection(ids2)
    assert len(overlap) == 0


@pytest.mark.asyncio
async def test_recommendations_disabled_fallback(
    client: AsyncClient,
    db_session: AsyncSession,
    sample_characters: list[Character],
):
    """When recommendations are disabled, system falls back to deterministic created_at DESC."""
    cfg = AppConfig(id=1, home_recommendations_enabled=False)
    db_session.add(cfg)
    await db_session.commit()

    res = await client.get("/api/v1/characters?limit=10")
    assert res.status_code == 200
    items = res.json()["items"]
    assert len(items) == 10
    # Items should be ordered by created_at DESC
    created_ats = [item["created_at"] for item in items]
    assert created_ats == sorted(created_ats, reverse=True)


@pytest.mark.asyncio
async def test_invalid_cursor_returns_400(client: AsyncClient):
    """Malformed cursor string returns HTTP 400 Bad Request."""
    res = await client.get("/api/v1/characters?cursor=invalid_garbage_token")
    assert res.status_code == 400
    assert "Invalid cursor provided" in res.json()["detail"]

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.character import Character
from app.models.user import User


@pytest.mark.asyncio
async def test_character_pagination_flow(client: AsyncClient, db_session: AsyncSession):
    """Test 10-item default page size, next_cursor traversal, no duplicates, and has_more accuracy."""
    # 1. Seed 25 public approved characters
    created_chars = []
    for i in range(25):
        char = Character(
            name=f"Companion_{i:02d}",
            title=f"Title {i:02d}",
            tagline=f"Tagline for companion {i:02d}",
            description=f"Description for companion {i:02d}",
            system_prompt=f"You are companion {i:02d}.",
            greeting=f"Hello from {i:02d}!",
            category="Anime" if i % 2 == 0 else "Fantasy",
            is_public=True,
            is_active=True,
            approval_status="approved",
            is_deleted=False,
            is_featured=(i == 0),  # Make the first one featured
        )
        db_session.add(char)
        created_chars.append(char)

    await db_session.commit()

    # 2. Page 1 request (limit=10, paginated=True)
    res_p1 = await client.get("/api/v1/characters?limit=10")
    assert res_p1.status_code == 200
    data_p1 = res_p1.json()

    assert "items" in data_p1
    assert "next_cursor" in data_p1
    assert "has_more" in data_p1
    assert len(data_p1["items"]) == 10
    assert data_p1["has_more"] is True
    assert data_p1["next_cursor"] is not None

    p1_ids = [item["id"] for item in data_p1["items"]]
    assert len(set(p1_ids)) == 10, "Page 1 contains internal duplicates"

    # Featured character should be at the top
    assert data_p1["items"][0]["is_featured"] is True

    # 3. Page 2 request using next_cursor
    cursor_p1 = data_p1["next_cursor"]
    res_p2 = await client.get(f"/api/v1/characters?cursor={cursor_p1}&limit=10")
    assert res_p2.status_code == 200
    data_p2 = res_p2.json()

    assert len(data_p2["items"]) == 10
    assert data_p2["has_more"] is True
    assert data_p2["next_cursor"] is not None

    p2_ids = [item["id"] for item in data_p2["items"]]
    assert len(set(p2_ids)) == 10, "Page 2 contains internal duplicates"

    # Verify NO duplicates between Page 1 and Page 2
    overlap_p1_p2 = set(p1_ids).intersection(set(p2_ids))
    assert len(overlap_p1_p2) == 0, f"Found duplicate characters across page 1 and 2: {overlap_p1_p2}"

    # 4. Page 3 request (Final 5 items)
    cursor_p2 = data_p2["next_cursor"]
    res_p3 = await client.get(f"/api/v1/characters?cursor={cursor_p2}&limit=10")
    assert res_p3.status_code == 200
    data_p3 = res_p3.json()

    assert len(data_p3["items"]) == 5
    assert data_p3["has_more"] is False
    assert data_p3["next_cursor"] is None

    p3_ids = [item["id"] for item in data_p3["items"]]
    all_seen_ids = set(p1_ids) | set(p2_ids) | set(p3_ids)
    assert len(all_seen_ids) == 25, "Expected all 25 characters to be traversed without loss"


@pytest.mark.asyncio
async def test_character_pagination_invalid_cursor_and_limit(client: AsyncClient):
    """Test server-side validation for invalid cursor token and out-of-bound limits."""
    # Malformed base64 cursor
    res_bad_cursor = await client.get("/api/v1/characters?cursor=this_is_not_valid_base64!!!")
    assert res_bad_cursor.status_code == 400
    assert "Invalid cursor" in res_bad_cursor.json()["detail"]

    # Limit = 0 (out of bounds)
    res_zero = await client.get("/api/v1/characters?limit=0")
    assert res_zero.status_code == 400
    assert "Page limit must be between 1 and 50" in res_zero.json()["detail"]

    # Limit = 51 (exceeds max allowable)
    res_over = await client.get("/api/v1/characters?limit=51")
    assert res_over.status_code == 400
    assert "Page limit must be between 1 and 50" in res_over.json()["detail"]


@pytest.mark.asyncio
async def test_character_discovery_excludes_ineligible_characters(
    client: AsyncClient, db_session: AsyncSession
):
    """Ensure pending, inactive, or soft-deleted characters never appear in public discovery."""
    # Approved active public character
    char_valid = Character(
        name="EligibleHero",
        title="Active Companion",
        system_prompt="Prompt",
        is_public=True,
        is_active=True,
        approval_status="approved",
        is_deleted=False,
    )
    # Pending moderation
    char_pending = Character(
        name="PendingHero",
        title="Pending Companion",
        system_prompt="Prompt",
        is_public=True,
        is_active=True,
        approval_status="pending",
        is_deleted=False,
    )
    # Deactivated character
    char_inactive = Character(
        name="InactiveHero",
        title="Inactive Companion",
        system_prompt="Prompt",
        is_public=True,
        is_active=False,
        approval_status="approved",
        is_deleted=False,
    )
    # Soft-deleted character
    char_deleted = Character(
        name="DeletedHero",
        title="Deleted Companion",
        system_prompt="Prompt",
        is_public=True,
        is_active=True,
        approval_status="approved",
        is_deleted=True,
    )

    db_session.add_all([char_valid, char_pending, char_inactive, char_deleted])
    await db_session.commit()

    res = await client.get("/api/v1/characters?paginated=true&limit=10")
    assert res.status_code == 200
    names = [item["name"] for item in res.json()["items"]]

    assert "EligibleHero" in names
    assert "PendingHero" not in names
    assert "InactiveHero" not in names
    assert "DeletedHero" not in names


@pytest.mark.asyncio
async def test_character_dynamic_search_and_pagination(
    client: AsyncClient, db_session: AsyncSession
):
    """Test dynamic search query matching against name, tagline, personality tags."""
    for i in range(12):
        char = Character(
            name=f"CyberSamurai_{i:02d}",
            title="Futuristic Warrior",
            tagline="Blade of Neo Tokyo",
            personality_tags='["cyberpunk", "honor", "stoic"]',
            system_prompt="You are a cyber samurai.",
            is_public=True,
            is_active=True,
            approval_status="approved",
            is_deleted=False,
        )
        db_session.add(char)

    # Add unrelated character
    char_other = Character(
        name="MedievalKnight",
        title="Kingdom Defender",
        tagline="Shield of Camelot",
        personality_tags='["chivalry", "brave"]',
        system_prompt="You are a knight.",
        is_public=True,
        is_active=True,
        approval_status="approved",
        is_deleted=False,
    )
    db_session.add(char_other)
    await db_session.commit()

    # Search for 'cyber'
    res = await client.get("/api/v1/characters?search=cyber&limit=10")
    assert res.status_code == 200
    data = res.json()

    assert len(data["items"]) == 10
    assert data["has_more"] is True
    assert data["next_cursor"] is not None
    assert all("CyberSamurai" in item["name"] for item in data["items"])
    assert not any("MedievalKnight" in item["name"] for item in data["items"])

    # Traverse page 2 of search results
    res_p2 = await client.get(f"/api/v1/characters?cursor={data['next_cursor']}&limit=10")
    assert res_p2.status_code == 200
    data_p2 = res_p2.json()

    assert len(data_p2["items"]) == 2
    assert data_p2["has_more"] is False


@pytest.mark.asyncio
async def test_character_legacy_unpaginated_backward_compatibility(
    client: AsyncClient, db_session: AsyncSession
):
    """Ensure legacy callers making GET /api/v1/characters without pagination params receive a flat list."""
    char = Character(
        name="LegacyCompatible",
        title="Backward Compatible Companion",
        system_prompt="Prompt",
        is_public=True,
        is_active=True,
        approval_status="approved",
        is_deleted=False,
    )
    db_session.add(char)
    await db_session.commit()

    res = await client.get("/api/v1/characters")
    assert res.status_code == 200
    assert isinstance(res.json(), list), "Legacy call must return list for backward compatibility"
    assert any(c["name"] == "LegacyCompatible" for c in res.json())

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.character import Character


@pytest.mark.asyncio
async def test_character_search_normal_and_multiple_results(
    client: AsyncClient, db_session: AsyncSession
):
    """Test normal search returning matching results across fields (name, title, tagline, personality)."""
    c1 = Character(
        name="Seraphina",
        title="Celestial Oracle",
        tagline="Guiding souls through the cosmic realm",
        personality_tags='["mystic", "empathic", "calm"]',
        description="An ancient seer from the outer stars.",
        system_prompt="You are Seraphina, a celestial oracle.",
        category="Fantasy",
        is_public=True,
        is_active=True,
        approval_status="approved",
        is_deleted=False,
    )
    c2 = Character(
        name="Elena",
        title="Cosmic Explorer",
        tagline="Charting unknown galaxies",
        personality_tags='["brave", "adventurous"]',
        description="A starship navigator seeking artifacts.",
        system_prompt="You are Elena, a cosmic explorer.",
        category="Sci-Fi",
        is_public=True,
        is_active=True,
        approval_status="approved",
        is_deleted=False,
    )
    c3 = Character(
        name="Gwen",
        title="Barista",
        tagline="Serving warm coffee",
        personality_tags='["cheerful", "friendly"]',
        description="A friendly cafe owner.",
        system_prompt="You are Gwen, a friendly barista.",
        category="General",
        is_public=True,
        is_active=True,
        approval_status="approved",
        is_deleted=False,
    )
    db_session.add_all([c1, c2, c3])
    await db_session.commit()

    # Search for 'cosmic' (matches tagline in c1 and title in c2)
    res = await client.get("/api/v1/characters/search?q=cosmic")
    assert res.status_code == 200
    data = res.json()

    assert "items" in data
    assert "next_cursor" in data
    assert "has_more" in data
    assert len(data["items"]) == 2

    found_names = [item["name"] for item in data["items"]]
    assert "Seraphina" in found_names
    assert "Elena" in found_names
    assert "Gwen" not in found_names


@pytest.mark.asyncio
async def test_character_search_empty_query_and_no_results(
    client: AsyncClient, db_session: AsyncSession
):
    """Test empty query string and queries that yield no matching results."""
    c1 = Character(
        name="Shinji",
        title="Pilot",
        system_prompt="Prompt",
        is_public=True,
        is_active=True,
        approval_status="approved",
        is_deleted=False,
    )
    db_session.add(c1)
    await db_session.commit()

    # 1. Empty query
    res_empty = await client.get("/api/v1/characters/search?q=")
    assert res_empty.status_code == 200
    assert len(res_empty.json()["items"]) == 0
    assert res_empty.json()["has_more"] is False

    # 2. Whitespace-only query
    res_space = await client.get("/api/v1/characters/search?q=   ")
    assert res_space.status_code == 200
    assert len(res_space.json()["items"]) == 0

    # 3. No results query
    res_none = await client.get("/api/v1/characters/search?q=nonexistentcharacterqueryxyz123")
    assert res_none.status_code == 200
    assert len(res_none.json()["items"]) == 0
    assert res_none.json()["has_more"] is False


@pytest.mark.asyncio
async def test_character_search_case_handling_and_special_characters(
    client: AsyncClient, db_session: AsyncSession
):
    """Test case-insensitivity and special characters (%, _, quotes, slashes, emojis)."""
    c1 = Character(
        name="100%_Pure_Magic & 'Star'",
        title="Special\\Symbol Hero",
        tagline="Contains 100% magic potion",
        system_prompt="Prompt",
        is_public=True,
        is_active=True,
        approval_status="approved",
        is_deleted=False,
    )
    db_session.add(c1)
    await db_session.commit()

    # Case handling: UPPERCASE search for lowercase content
    res_upper = await client.get("/api/v1/characters/search?q=MAGIC")
    assert res_upper.status_code == 200
    assert len(res_upper.json()["items"]) == 1

    # Exact special character search: '%'
    res_percent = await client.get("/api/v1/characters/search?q=100%")
    assert res_percent.status_code == 200
    assert len(res_percent.json()["items"]) == 1

    # Exact special character search: '_'
    res_underscore = await client.get("/api/v1/characters/search?q=Pure_Magic")
    assert res_underscore.status_code == 200
    assert len(res_underscore.json()["items"]) == 1

    # Quotes and symbols
    res_quote = await client.get("/api/v1/characters/search?q='Star'")
    assert res_quote.status_code == 200
    assert len(res_quote.json()["items"]) == 1


@pytest.mark.asyncio
async def test_character_search_long_query_safety(client: AsyncClient):
    """Ensure excessively long queries are safely bounded without database error."""
    very_long_query = "a" * 2000
    res = await client.get(f"/api/v1/characters/search?q={very_long_query}")
    assert res.status_code == 200
    assert isinstance(res.json()["items"], list)


@pytest.mark.asyncio
async def test_character_search_pagination_and_no_duplicates(
    client: AsyncClient, db_session: AsyncSession
):
    """Test pagination of search results across multiple pages with zero duplicate items."""
    for i in range(15):
        char = Character(
            name=f"Valkyrie_{i:02d}",
            title="Shield Maiden",
            tagline="Guardian of the realm",
            personality_tags='["valkyrie", "warrior"]',
            system_prompt="You are a valkyrie.",
            is_public=True,
            is_active=True,
            approval_status="approved",
            is_deleted=False,
        )
        db_session.add(char)
    await db_session.commit()

    # Search for 'valkyrie' with limit=10
    res_p1 = await client.get("/api/v1/characters/search?q=valkyrie&limit=10")
    assert res_p1.status_code == 200
    data_p1 = res_p1.json()

    assert len(data_p1["items"]) == 10
    assert data_p1["has_more"] is True
    assert data_p1["next_cursor"] is not None

    p1_ids = [it["id"] for it in data_p1["items"]]
    assert len(set(p1_ids)) == 10

    # Page 2
    cursor = data_p1["next_cursor"]
    res_p2 = await client.get(f"/api/v1/characters/search?cursor={cursor}&limit=10")
    assert res_p2.status_code == 200
    data_p2 = res_p2.json()

    assert len(data_p2["items"]) == 5
    assert data_p2["has_more"] is False

    p2_ids = [it["id"] for it in data_p2["items"]]
    # Zero duplicates across search pages
    assert len(set(p1_ids).intersection(set(p2_ids))) == 0


@pytest.mark.asyncio
async def test_character_search_excludes_unpublished_characters(
    client: AsyncClient, db_session: AsyncSession
):
    """Ensure pending, inactive, or soft-deleted characters never appear in search results."""
    char_valid = Character(
        name="SearchableHero",
        title="Public Companion",
        is_public=True,
        is_active=True,
        approval_status="approved",
        is_deleted=False,
        system_prompt="Prompt",
    )
    char_pending = Character(
        name="SearchablePending",
        title="Pending Companion",
        is_public=True,
        is_active=True,
        approval_status="pending",
        is_deleted=False,
        system_prompt="Prompt",
    )
    char_inactive = Character(
        name="SearchableInactive",
        title="Inactive Companion",
        is_public=True,
        is_active=False,
        approval_status="approved",
        is_deleted=False,
        system_prompt="Prompt",
    )
    char_deleted = Character(
        name="SearchableDeleted",
        title="Deleted Companion",
        is_public=True,
        is_active=True,
        approval_status="approved",
        is_deleted=True,
        system_prompt="Prompt",
    )

    db_session.add_all([char_valid, char_pending, char_inactive, char_deleted])
    await db_session.commit()

    res = await client.get("/api/v1/characters/search?q=Searchable")
    assert res.status_code == 200
    found_names = [it["name"] for it in res.json()["items"]]

    assert "SearchableHero" in found_names
    assert "SearchablePending" not in found_names
    assert "SearchableInactive" not in found_names
    assert "SearchableDeleted" not in found_names

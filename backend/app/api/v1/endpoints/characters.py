import base64
import json
import secrets
import uuid
from typing import Any, List, Optional, Set, Union
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    get_current_active_user,
    get_db,
    get_optional_current_auth_context,
    get_optional_current_user,
)
from app.core.character_access import CharacterAccessPolicy
from app.models.character import Character
from app.models.config import AppConfig
from app.models.favorite import UserFavorite
from app.models.featured_character import HomeFeaturedCharacter
from app.models.user import User
from app.schemas.character import (
    CharacterCreate,
    CharacterResponse,
    CharacterUpdate,
    PaginatedCharacterResponse,
)
from app.services.recommendation_service import RecommendationService, record_impressions

router = APIRouter()


# ---------------------------------------------------------------------------
# Cursor utilities — v2 format supports recommendation mode
# ---------------------------------------------------------------------------

def _encode_cursor(
    mode: str,
    seed: str,
    offset: int,
    excluded: List[str],
    category: Optional[str] = None,
    search: Optional[str] = None,
) -> str:
    payload: dict = {"m": mode, "s": seed, "o": offset, "x": excluded}
    if category:
        payload["c"] = category
    if search:
        payload["q"] = search
    json_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(json_bytes).decode("utf-8")


def _decode_cursor(cursor_str: str) -> Optional[dict]:
    try:
        json_bytes = base64.urlsafe_b64decode(cursor_str.encode("utf-8"))
        payload = json.loads(json_bytes.decode("utf-8"))
        if not isinstance(payload, dict):
            return None
        # Support old cursor format (v1: {s, o, c, q}) — invalidate gracefully
        if "s" not in payload or "o" not in payload:
            return None
        if not isinstance(payload["o"], int) or payload["o"] < 0:
            return None
        if not isinstance(payload["s"], str) or not payload["s"]:
            return None
        # v2 cursors have "m" (mode) and "x" (excluded)
        if "m" not in payload:
            # Old v1 cursor — treat as invalid so Flutter gets fresh session
            return None
        return payload
    except Exception:
        return None


def _sanitize_search_term(term: str) -> str:
    """Sanitize and limit search term length to prevent SQL LIKE wildcard abuse."""
    cleaned = term.strip()
    if len(cleaned) > 100:
        cleaned = cleaned[:100].strip()
    return cleaned.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_app_config(db: AsyncSession) -> AppConfig:
    cfg_res = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    cfg = cfg_res.scalar_one_or_none()
    if not cfg:
        cfg = AppConfig(id=1)
        db.add(cfg)
        await db.commit()
        await db.refresh(cfg)
    return cfg


async def _get_featured_characters(db: AsyncSession, cfg: AppConfig) -> List[Character]:
    """Return admin-curated first-page characters in configured display order."""
    if not cfg.home_featured_characters_enabled:
        return []
    feat_stmt = (
        select(Character)
        .join(HomeFeaturedCharacter, Character.id == HomeFeaturedCharacter.character_id)
        .where(
            Character.is_active == True,  # noqa: E712
            Character.is_public == True,  # noqa: E712
            Character.approval_status == "approved",
            Character.is_deleted == False,  # noqa: E712
        )
        .order_by(HomeFeaturedCharacter.display_order.asc())
    )
    feat_res = await db.execute(feat_stmt)
    return list(feat_res.scalars().all())


async def _enrich_characters(
    characters: List[Character],
    current_user: Optional[User],
    db: AsyncSession,
) -> List[CharacterResponse]:
    """Apply access policy and favorite flags to a list of characters."""
    fav_ids: Set[uuid.UUID] = set()
    if current_user:
        fav_result = await db.execute(
            select(UserFavorite.character_id).where(UserFavorite.user_id == current_user.id)
        )
        fav_ids = set(fav_result.scalars().all())

    response_list = []
    for char in characters:
        eval_res = CharacterAccessPolicy.evaluate(char, user=current_user)
        char_resp = CharacterResponse.model_validate(char)
        char_resp.access_code = eval_res["access_code"]
        char_resp.locked = eval_res["locked"]
        char_resp.is_favorite = char.id in fav_ids
        response_list.append(char_resp)
    return response_list


async def _fallback_deterministic_sort(
    db: AsyncSession,
    category_filter: Optional[str],
    excluded_ids: Set[uuid.UUID],
    page_size: int,
    offset: int,
) -> tuple:
    """Fallback ordering when recommendation engine is disabled.
    Uses created_at DESC — never ORDER BY RANDOM().
    """
    from sqlalchemy import desc

    stmt = (
        select(Character)
        .where(
            Character.is_active == True,  # noqa: E712
            Character.is_public == True,  # noqa: E712
            Character.is_deleted == False,  # noqa: E712
            Character.approval_status == "approved",
        )
        .order_by(Character.is_featured.desc(), Character.created_at.desc(), Character.id.asc())
    )

    if category_filter and category_filter not in ("All", "all"):
        if category_filter.lower() == "popular":
            from app.models.conversation import Conversation
            conv_counts = (
                select(Conversation.character_id, func.count(Conversation.id).label("conv_count"))
                .group_by(Conversation.character_id)
                .subquery()
            )
            stmt = stmt.outerjoin(conv_counts, Character.id == conv_counts.c.character_id)
            stmt = stmt.order_by(
                Character.is_featured.desc(),
                func.coalesce(conv_counts.c.conv_count, 0).desc(),
                Character.created_at.desc(),
            )
        else:
            stmt = stmt.where(Character.category == category_filter)

    if excluded_ids:
        stmt = stmt.where(Character.id.not_in(list(excluded_ids)))

    stmt = stmt.limit(page_size + 1).offset(offset)
    result = await db.execute(stmt)
    rows = result.scalars().all()
    has_more = len(rows) > page_size
    return list(rows[:page_size]), has_more


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get("/categories", response_model=List[str])
async def list_character_categories(
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Get all distinct categories that currently have active public characters."""
    query = (
        select(Character.category)
        .where(
            Character.is_active == True,  # noqa: E712
            Character.is_public == True,  # noqa: E712
            Character.is_deleted == False,  # noqa: E712
            Character.approval_status == "approved",
        )
        .distinct()
    )
    result = await db.execute(query)
    categories = [cat for cat in result.scalars().all() if cat]

    response_categories = ["All"]

    from app.models.conversation import Conversation
    pop_query = (
        select(func.count(Conversation.id))
        .join(Character, Character.id == Conversation.character_id)
        .where(
            Character.is_active == True,  # noqa: E712
            Character.is_public == True,  # noqa: E712
            Character.is_deleted == False,  # noqa: E712
            Character.approval_status == "approved",
        )
    )
    pop_count_res = await db.execute(pop_query)
    total_convs = pop_count_res.scalar() or 0

    if total_convs > 0 or len(categories) > 0:
        response_categories.append("Popular")

    for cat in sorted(categories):
        if cat != "Popular" and cat not in response_categories:
            response_categories.append(cat)

    return response_categories


@router.get("/favorites", response_model=List[CharacterResponse])
async def list_user_favorites(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """List all characters favorited by the authenticated user."""
    query = (
        select(Character)
        .join(UserFavorite, Character.id == UserFavorite.character_id)
        .where(
            UserFavorite.user_id == current_user.id,
            Character.is_deleted == False,  # noqa: E712
        )
        .order_by(UserFavorite.created_at.desc())
    )
    result = await db.execute(query)
    characters = result.scalars().all()
    return await _enrich_characters(list(characters), current_user, db)


@router.get("/search", response_model=PaginatedCharacterResponse)
async def search_characters(
    q: Optional[str] = Query(None, description="Search query string"),
    category: Optional[str] = Query(None, description="Filter search results by category"),
    cursor: Optional[str] = Query(None, description="Cursor token for next page"),
    limit: int = Query(10, ge=1, le=50, description="Number of results per page"),
    seed: Optional[str] = Query(None, description="Optional session seed"),
    db: AsyncSession = Depends(get_db),
    ctx: Optional[Any] = Depends(get_optional_current_auth_context),
) -> Any:
    """Server-side character search with cursor pagination. Search is independent of recommendation ranking."""
    # Parse or initialize cursor
    if cursor is not None:
        cursor_data = _decode_cursor(cursor)
        if not cursor_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid cursor provided.",
            )
        effective_seed = cursor_data["s"]
        effective_offset = cursor_data["o"]
        effective_category = cursor_data.get("c") or category
        effective_query = cursor_data.get("q") or q
    else:
        effective_seed = seed.strip() if (seed and seed.strip()) else secrets.token_hex(4)
        effective_offset = 0
        effective_category = category
        effective_query = q

    raw_query = effective_query.strip() if effective_query else ""
    if not raw_query:
        return PaginatedCharacterResponse(items=[], next_cursor=None, has_more=False)

    query = select(Character).where(
        Character.is_deleted == False,  # noqa: E712
        Character.is_active == True,  # noqa: E712
        Character.is_public == True,  # noqa: E712
        Character.approval_status == "approved",
    )

    if effective_category and effective_category.strip() and effective_category not in ("All", "all"):
        query = query.where(Character.category == effective_category.strip())

    sanitized = _sanitize_search_term(raw_query)
    s_term = f"%{sanitized.lower()}%"
    query = query.where(
        or_(
            func.lower(Character.name).like(s_term, escape="\\"),
            func.lower(Character.title).like(s_term, escape="\\"),
            func.lower(func.coalesce(Character.tagline, "")).like(s_term, escape="\\"),
            func.lower(func.coalesce(Character.personality_tags, "")).like(s_term, escape="\\"),
            func.lower(func.coalesce(Character.description, "")).like(s_term, escape="\\"),
            func.lower(Character.category).like(s_term, escape="\\"),
        )
    )

    # Search relevance ordering: featured first, then created_at (no random sort in search)
    query = query.order_by(
        Character.is_featured.desc(),
        Character.created_at.desc(),
        Character.id.asc(),
    )

    stmt = query.limit(limit + 1).offset(effective_offset)
    result = await db.execute(stmt)
    rows = result.scalars().all()
    has_more = len(rows) > limit
    characters = rows[:limit]

    current_user = ctx.user if ctx and not ctx.is_guest else None
    response_list = await _enrich_characters(list(characters), current_user, db)

    next_cursor = (
        _encode_cursor(
            mode="search",
            seed=effective_seed,
            offset=effective_offset + limit,
            excluded=[],
            category=effective_category,
            search=raw_query,
        )
        if has_more
        else None
    )

    return PaginatedCharacterResponse(items=response_list, next_cursor=next_cursor, has_more=has_more)


@router.get("", response_model=Union[PaginatedCharacterResponse, List[CharacterResponse]])
async def list_characters(
    category: Optional[str] = Query(None, description="Filter by category or 'Popular'"),
    creator_only: bool = Query(False, description="Filter only current user's characters"),
    search: Optional[str] = Query(None, description="Dynamic search"),
    cursor: Optional[str] = Query(None, description="Cursor token for next page"),
    limit: Optional[int] = Query(None, description="Page size (default 10, max 50)"),
    seed: Optional[str] = Query(None, description="Session seed for stable ordering"),
    paginated: Optional[bool] = Query(None, description="Explicit paginated flag"),
    record_impressions_flag: bool = Query(False, alias="record_impressions", description="Record shown char IDs for recency suppression"),
    db: AsyncSession = Depends(get_db),
    ctx: Optional[Any] = Depends(get_optional_current_auth_context),
) -> Any:
    """Home character discovery with personalized recommendation engine.

    Feed structure:
      Page 1: Admin-curated featured characters (up to 10)
              + Personalized recommendation fill
      Page 2+: Personalized recommendation feed (no featured repetition)

    Falls back to created_at DESC ordering when recommendations disabled.
    """
    is_paginated = (
        cursor is not None
        or limit is not None
        or paginated is True
        or search is not None
        or seed is not None
    )

    # --- Parse cursor ---
    excluded_ids: Set[uuid.UUID] = set()
    if cursor is not None:
        cursor_data = _decode_cursor(cursor)
        if not cursor_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid cursor provided.",
            )
        effective_seed = cursor_data["s"]
        effective_offset = cursor_data["o"]
        effective_category = cursor_data.get("c") or category
        effective_search = cursor_data.get("q") or search
        excluded_ids = {uuid.UUID(x) for x in cursor_data.get("x", []) if x}
    else:
        effective_seed = seed.strip() if (seed and seed.strip()) else secrets.token_hex(4)
        effective_offset = 0
        effective_category = category
        effective_search = search

    page_size = limit if limit is not None else 10
    if is_paginated and (page_size < 1 or page_size > 50):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Page limit must be between 1 and 50.",
        )

    current_user = ctx.user if ctx and not ctx.is_guest else None
    is_guest = ctx.is_guest if ctx else True

    # --- Non-paginated legacy path (unchanged) ---
    if not is_paginated:
        query = select(Character).where(Character.is_deleted == False)  # noqa: E712
        if is_guest:
            query = query.where(
                Character.is_active == True,  # noqa: E712
                Character.is_public == True,  # noqa: E712
                Character.approval_status == "approved",
            )
        elif creator_only and current_user:
            query = query.where(Character.creator_id == current_user.id)
        elif current_user:
            query = query.where(
                or_(
                    and_(
                        Character.is_public == True,  # noqa: E712
                        Character.is_active == True,  # noqa: E712
                        Character.approval_status == "approved",
                    ),
                    Character.creator_id == current_user.id,
                )
            )
        else:
            query = query.where(
                Character.is_active == True,  # noqa: E712
                Character.is_public == True,  # noqa: E712
                Character.approval_status == "approved",
            )
        query = query.order_by(Character.created_at.desc())
        result = await db.execute(query)
        characters = result.scalars().all()
        return await _enrich_characters(list(characters), current_user, db)

    # --- Creator-only path (unchanged) ---
    if creator_only:
        if not current_user:
            return PaginatedCharacterResponse(items=[], next_cursor=None, has_more=False)
        stmt = (
            select(Character)
            .where(
                Character.creator_id == current_user.id,
                Character.is_deleted == False,  # noqa: E712
            )
            .order_by(Character.created_at.desc())
            .limit(page_size + 1)
            .offset(effective_offset)
        )
        result = await db.execute(stmt)
        rows = result.scalars().all()
        has_more = len(rows) > page_size
        chars = list(rows[:page_size])
        response_list = await _enrich_characters(chars, current_user, db)
        next_cursor = (
            _encode_cursor(
                mode="creator",
                seed=effective_seed,
                offset=effective_offset + page_size,
                excluded=[],
            )
            if has_more
            else None
        )
        return PaginatedCharacterResponse(items=response_list, next_cursor=next_cursor, has_more=has_more)

    # --- Search path (independent of recommendation) ---
    if effective_search and effective_search.strip():
        sanitized = _sanitize_search_term(effective_search)
        s_term = f"%{sanitized.lower()}%"
        query = select(Character).where(
            Character.is_deleted == False,  # noqa: E712
            Character.is_active == True,  # noqa: E712
            Character.is_public == True,  # noqa: E712
            Character.approval_status == "approved",
            or_(
                func.lower(Character.name).like(s_term, escape="\\"),
                func.lower(Character.title).like(s_term, escape="\\"),
                func.lower(func.coalesce(Character.tagline, "")).like(s_term, escape="\\"),
                func.lower(func.coalesce(Character.personality_tags, "")).like(s_term, escape="\\"),
                func.lower(func.coalesce(Character.description, "")).like(s_term, escape="\\"),
                func.lower(Character.category).like(s_term, escape="\\"),
            ),
        ).order_by(Character.is_featured.desc(), Character.created_at.desc(), Character.id.asc())

        if effective_category and effective_category not in ("All", "all"):
            query = query.where(Character.category == effective_category)

        stmt = query.limit(page_size + 1).offset(effective_offset)
        result = await db.execute(stmt)
        rows = result.scalars().all()
        has_more = len(rows) > page_size
        chars = list(rows[:page_size])
        response_list = await _enrich_characters(chars, current_user, db)
        next_cursor = (
            _encode_cursor(
                mode="search",
                seed=effective_seed,
                offset=effective_offset + page_size,
                excluded=[],
                category=effective_category,
                search=effective_search,
            )
            if has_more
            else None
        )
        return PaginatedCharacterResponse(items=response_list, next_cursor=next_cursor, has_more=has_more)

    # --- Main home discovery path (recommendation engine) ---
    cfg = await _get_app_config(db)

    # Step A: Load admin-curated first-page characters
    configured_chars: List[Character] = []
    is_default_discovery = not effective_category or effective_category in ("All", "all")
    if is_default_discovery:
        configured_chars = await _get_featured_characters(db, cfg)

    featured_ids: Set[uuid.UUID] = {c.id for c in configured_chars}
    all_excluded: Set[uuid.UUID] = excluded_ids | featured_ids

    # Step B: Determine which characters to return for this page
    characters: List[Character] = []
    has_more = False

    num_configured = len(configured_chars)
    if num_configured > 0 and effective_offset < num_configured:
        # Still within the featured block
        page_configured = list(configured_chars[effective_offset: effective_offset + page_size])
        remaining_slots = page_size - len(page_configured)
        has_more_featured = effective_offset + page_size < num_configured

        if remaining_slots > 0:
            # Fill remaining slots from recommendation engine
            rec_chars, has_more_rec = await _get_recommendation_page(
                db=db,
                cfg=cfg,
                current_user=current_user,
                all_excluded=all_excluded | {c.id for c in page_configured},
                effective_category=effective_category,
                effective_seed=effective_seed,
                page_size=remaining_slots,
            )
            characters = page_configured + rec_chars
            has_more = has_more_featured or has_more_rec
        else:
            characters = page_configured
            has_more = has_more_featured
    else:
        # Beyond featured block — pure recommendation
        rec_offset_adjustment = max(0, effective_offset - num_configured)
        rec_chars, has_more = await _get_recommendation_page(
            db=db,
            cfg=cfg,
            current_user=current_user,
            all_excluded=all_excluded,
            effective_category=effective_category,
            effective_seed=effective_seed,
            page_size=page_size,
        )
        characters = rec_chars
        _ = rec_offset_adjustment  # offset is tracked via excluded_ids in cursor

    # Step C: Record impressions for authenticated users
    if record_impressions_flag and current_user and characters:
        try:
            await record_impressions(
                db=db,
                user_id=current_user.id,
                character_ids=[c.id for c in characters],
            )
        except Exception:
            pass  # Impression recording is best-effort; never fail the response

    # Step D: Build response
    response_list = await _enrich_characters(characters, current_user, db)

    # Build new excluded set = previous excluded + newly shown IDs
    new_excluded = list(all_excluded | {c.id for c in characters})
    # Cap excluded list to 200 IDs to prevent cursor bloat (drop oldest)
    if len(new_excluded) > 200:
        new_excluded = new_excluded[-200:]

    next_cursor = (
        _encode_cursor(
            mode="rec",
            seed=effective_seed,
            offset=effective_offset + page_size,
            excluded=[str(x) for x in new_excluded],
            category=effective_category,
        )
        if has_more
        else None
    )

    return PaginatedCharacterResponse(items=response_list, next_cursor=next_cursor, has_more=has_more)


async def _get_recommendation_page(
    db: AsyncSession,
    cfg: AppConfig,
    current_user: Optional[User],
    all_excluded: Set[uuid.UUID],
    effective_category: Optional[str],
    effective_seed: str,
    page_size: int,
) -> tuple:
    """Invoke recommendation engine or fallback based on AppConfig."""
    if cfg.home_recommendations_enabled:
        service = RecommendationService(db)
        return await service.rank_candidates(
            user_id=current_user.id if current_user else None,
            excluded_ids=all_excluded,
            category_filter=effective_category if effective_category not in ("All", "all") else None,
            cooldown_hours=cfg.home_recently_shown_cooldown_hours,
            exploration_pct=cfg.home_exploration_pct,
            page_size=page_size,
            seed=effective_seed,
        )
    else:
        return await _fallback_deterministic_sort(
            db=db,
            category_filter=effective_category if effective_category not in ("All", "all") else None,
            excluded_ids=all_excluded,
            page_size=page_size,
            offset=0,
        )


@router.post("", response_model=CharacterResponse, status_code=status.HTTP_201_CREATED)
async def create_character(
    char_in: CharacterCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Create a new custom character.
    - Free Users: Maximum 1 private character.
    - VIP / Superusers: Unlimited characters.
    """
    count_query = select(func.count(Character.id)).where(
        Character.creator_id == current_user.id,
        Character.is_deleted == False,  # noqa: E712
    )
    count_res = await db.execute(count_query)
    created_count = count_res.scalar() or 0

    is_vip = current_user.is_premium or current_user.is_superuser
    is_public = char_in.is_public

    if not is_vip:
        if created_count >= 1:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Free tier users can create a maximum of 1 private character. Upgrade to Premium VIP for unlimited custom AI companions!",
            )
        if is_public:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Publishing characters publicly is a Premium VIP feature. Free characters must remain private.",
            )
        is_public = False

    approval_status = "approved"
    if is_public:
        approval_status = "approved" if current_user.is_superuser else "pending"

    is_featured = char_in.is_featured if current_user.is_superuser else False
    access_level = char_in.access_level
    if not current_user.is_superuser and access_level == "GUEST_ALLOWED":
        access_level = "FREE"

    tags_str = ", ".join(char_in.personality_tags) if isinstance(char_in.personality_tags, list) else char_in.personality_tags

    db_char = Character(
        name=char_in.name,
        title=char_in.title,
        tagline=char_in.tagline,
        description=char_in.description,
        system_prompt=char_in.system_prompt,
        greeting=char_in.greeting,
        avatar_url=char_in.avatar_url,
        banner_url=char_in.banner_url,
        personality_tags=tags_str,
        relationship_status=char_in.relationship_status,
        category=char_in.category,
        is_public=is_public,
        access_level=access_level,
        is_featured=is_featured,
        is_active=char_in.is_active,
        approval_status=approval_status,
        creator_id=current_user.id,
    )
    db.add(db_char)
    await db.commit()
    await db.refresh(db_char)
    eval_res = CharacterAccessPolicy.evaluate(db_char, user=current_user)
    char_resp = CharacterResponse.model_validate(db_char)
    char_resp.access_code = eval_res["access_code"]
    char_resp.locked = eval_res["locked"]
    return char_resp


@router.get("/{character_id}", response_model=CharacterResponse)
async def get_character(
    character_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
) -> Any:
    """Get character details by ID."""
    result = await db.execute(
        select(Character).where(
            Character.id == character_id,
            Character.is_deleted == False,  # noqa: E712
        )
    )
    character = result.scalar_one_or_none()

    if not character:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")

    if not character.is_public or character.approval_status != "approved":
        if not current_user or (character.creator_id != current_user.id and not current_user.is_superuser):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")

    eval_res = CharacterAccessPolicy.evaluate(character, user=current_user)
    char_resp = CharacterResponse.model_validate(character)
    char_resp.access_code = eval_res["access_code"]
    char_resp.locked = eval_res["locked"]

    if current_user:
        fav_result = await db.execute(
            select(UserFavorite).where(
                UserFavorite.user_id == current_user.id,
                UserFavorite.character_id == character.id,
            )
        )
        char_resp.is_favorite = fav_result.scalar_one_or_none() is not None

    return char_resp


@router.post("/{character_id}/favorite")
async def toggle_favorite_character(
    character_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Toggle favorite status for a character."""
    result = await db.execute(
        select(Character).where(
            Character.id == character_id,
            Character.is_deleted == False,  # noqa: E712
        )
    )
    character = result.scalar_one_or_none()
    if not character:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")

    fav_query = await db.execute(
        select(UserFavorite).where(
            UserFavorite.user_id == current_user.id,
            UserFavorite.character_id == character.id,
        )
    )
    existing_fav = fav_query.scalar_one_or_none()

    if existing_fav:
        await db.delete(existing_fav)
        await db.commit()
        return {"character_id": str(character_id), "is_favorite": False, "message": f"Removed {character.name} from favorites."}
    else:
        new_fav = UserFavorite(user_id=current_user.id, character_id=character.id)
        db.add(new_fav)
        await db.commit()
        return {"character_id": str(character_id), "is_favorite": True, "message": f"Added {character.name} to favorites."}


@router.put("/{character_id}", response_model=CharacterResponse)
async def update_character(
    character_id: uuid.UUID,
    char_in: CharacterUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Update a character owned by the current user."""
    result = await db.execute(
        select(Character).where(
            Character.id == character_id,
            Character.is_deleted == False,  # noqa: E712
        )
    )
    character = result.scalar_one_or_none()
    if not character:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")

    if character.creator_id != current_user.id and not current_user.is_superuser:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have permission to modify this character.")

    is_vip = current_user.is_premium or current_user.is_superuser
    if not is_vip:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Free tier companions cannot be edited after creation. Upgrade to Premium VIP to edit and customize companions.",
        )

    if character.is_public and not current_user.is_superuser:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Published public characters cannot be edited after submission.")

    update_data = char_in.model_dump(exclude_unset=True)

    if "personality_tags" in update_data and isinstance(update_data["personality_tags"], list):
        import json as _json
        update_data["personality_tags"] = _json.dumps(update_data["personality_tags"])

    if not current_user.is_superuser:
        update_data.pop("is_featured", None)
        if update_data.get("access_level") == "GUEST_ALLOWED":
            update_data.pop("access_level", None)

    for field, value in update_data.items():
        setattr(character, field, value)

    await db.commit()
    await db.refresh(character)
    return character


@router.delete("/{character_id}")
async def delete_character(
    character_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Delete a character (soft delete for analytics retention)."""
    result = await db.execute(
        select(Character).where(
            Character.id == character_id,
            Character.is_deleted == False,  # noqa: E712
        )
    )
    character = result.scalar_one_or_none()
    if not character:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")

    if character.creator_id != current_user.id and not current_user.is_superuser:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have permission to delete this character.")

    is_vip = current_user.is_premium or current_user.is_superuser
    if not is_vip:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Free tier companions cannot be deleted. Upgrade to Premium VIP to manage and delete companions.",
        )

    character.is_deleted = True
    character.is_active = False
    await db.commit()
    return {"message": "Character deleted successfully."}

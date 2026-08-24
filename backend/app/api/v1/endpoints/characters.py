import uuid
from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    get_current_active_user,
    get_db,
    get_optional_current_auth_context,
    get_optional_current_user,
)
from app.core.character_access import CharacterAccessPolicy
from app.models.character import Character
from app.models.favorite import UserFavorite
from app.models.user import User
from app.schemas.character import CharacterCreate, CharacterResponse, CharacterUpdate

router = APIRouter()


from sqlalchemy import func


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

    # Prepend 'All'
    response_categories = ["All"]

    # Check if there are popular characters (e.g. active characters with conversations or featured)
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

    # Include 'Popular' category if there are featured characters or conversations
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
    """List all custom or public characters favorited by the authenticated user."""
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

    response_list = []
    for char in characters:
        eval_res = CharacterAccessPolicy.evaluate(char, user=current_user)
        char_resp = CharacterResponse.model_validate(char)
        char_resp.access_code = eval_res["access_code"]
        char_resp.locked = eval_res["locked"]
        char_resp.is_favorite = True
        response_list.append(char_resp)

    return response_list


@router.get("", response_model=List[CharacterResponse])
async def list_characters(
    category: Optional[str] = Query(None, description="Filter characters by category name or 'Popular'"),
    creator_only: bool = Query(False, description="Filter only characters created by current user"),
    db: AsyncSession = Depends(get_db),
    ctx: Optional[Any] = Depends(get_optional_current_auth_context),
) -> Any:
    """List public characters + user's custom private characters with access policy evaluation."""
    query = select(Character).where(Character.is_deleted == False)  # noqa: E712

    current_user = ctx.user if ctx and not ctx.is_guest else None
    is_guest = ctx.is_guest if ctx else True

    if is_guest:
        # Guests can view all active public characters that are approved
        query = query.where(
            Character.is_active == True,  # noqa: E712
            Character.is_public == True,  # noqa: E712
            Character.approval_status == "approved",
        )
    elif creator_only:
        if not current_user:
            return []
        query = query.where(Character.creator_id == current_user.id)
    else:
        if current_user:
            query = query.where(
                or_(
                    and_(
                        Character.is_public == True,  # noqa: E712
                        Character.approval_status == "approved",
                    ),
                    Character.creator_id == current_user.id,
                )
            )
        else:
            query = query.where(
                Character.is_public == True,  # noqa: E712
                Character.approval_status == "approved",
            )

    if category and category.strip() and category != "All":
        if category.lower() == "popular":
            # Sort popular characters by featured status and conversation usage count
            from app.models.conversation import Conversation
            conv_counts = (
                select(
                    Conversation.character_id,
                    func.count(Conversation.id).label("conv_count")
                )
                .group_by(Conversation.character_id)
                .subquery()
            )
            query = query.outerjoin(conv_counts, Character.id == conv_counts.c.character_id).order_by(
                Character.is_featured.desc(),
                func.coalesce(conv_counts.c.conv_count, 0).desc(),
                Character.created_at.desc(),
            )
        else:
            query = query.where(Character.category == category).order_by(Character.created_at.desc())
    else:
        query = query.order_by(Character.created_at.desc())
    result = await db.execute(query)
    characters = result.scalars().all()

    fav_ids = set()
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


@router.post("", response_model=CharacterResponse, status_code=status.HTTP_201_CREATED)
async def create_character(
    char_in: CharacterCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Create a new custom character.
    - Regular (Free) Users: Can create maximum 1 private character (is_public=False).
    - Premium VIP & Superusers: Can create unlimited characters (public or private).
    - Public characters created by non-superusers default to approval_status="pending".
    """
    # 0. Count existing non-deleted characters created by this user
    count_query = select(func.count(Character.id)).where(
        Character.creator_id == current_user.id,
        Character.is_deleted == False,  # noqa: E712
    )
    count_res = await db.execute(count_query)
    created_count = count_res.scalar() or 0

    is_vip = current_user.is_premium or current_user.is_superuser
    is_public = char_in.is_public

    if not is_vip:
        # Rule 1: Free users max 1 character
        if created_count >= 1:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Free tier users can create a maximum of 1 private character. Upgrade to Premium VIP for unlimited custom AI companions!",
            )
        # Rule 2: Free users cannot publish publicly
        if is_public:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Publishing characters publicly is a Premium VIP feature. Free characters must remain private.",
            )
        is_public = False

    # Approval Status Logic
    approval_status = "approved"
    if is_public:
        if current_user.is_superuser:
            approval_status = "approved"
        else:
            approval_status = "pending"
    else:
        approval_status = "approved"

    # Non-superusers cannot set is_featured or assign GUEST_ALLOWED access_level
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
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Character not found"
        )

    # Permission check for private or pending character
    if not character.is_public or character.approval_status != "approved":
        if not current_user or (character.creator_id != current_user.id and not current_user.is_superuser):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Character not found"
            )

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
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Character not found"
        )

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
        return {
            "character_id": str(character_id),
            "is_favorite": False,
            "message": f"Removed {character.name} from favorites.",
        }
    else:
        new_fav = UserFavorite(user_id=current_user.id, character_id=character.id)
        db.add(new_fav)
        await db.commit()
        return {
            "character_id": str(character_id),
            "is_favorite": True,
            "message": f"Added {character.name} to favorites.",
        }


@router.put("/{character_id}", response_model=CharacterResponse)
async def update_character(
    character_id: uuid.UUID,
    char_in: CharacterUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Update a character owned by current user.
    Note: Published/public characters cannot be edited by non-superusers after creation.
    """
    result = await db.execute(
        select(Character).where(
            Character.id == character_id,
            Character.is_deleted == False,  # noqa: E712
        )
    )
    character = result.scalar_one_or_none()

    if not character:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Character not found"
        )

    if character.creator_id != current_user.id and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to modify this character.",
        )

    # Edit Lock for Published characters
    if character.is_public and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Published public characters cannot be edited after submission. You can delete this companion if needed.",
        )

    update_data = char_in.model_dump(exclude_unset=True)

    if "personality_tags" in update_data and isinstance(update_data["personality_tags"], list):
        import json
        update_data["personality_tags"] = json.dumps(update_data["personality_tags"])

    # Non-superusers cannot set is_featured or assign GUEST_ALLOWED access_level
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
    """Delete a character owned by current user (performs soft deletion for analytics retention)."""
    result = await db.execute(
        select(Character).where(
            Character.id == character_id,
            Character.is_deleted == False,  # noqa: E712
        )
    )
    character = result.scalar_one_or_none()

    if not character:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Character not found"
        )

    if character.creator_id != current_user.id and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this character.",
        )

    # Soft Delete for Analytics Retention
    character.is_deleted = True
    character.is_active = False
    await db.commit()
    return {"message": "Character deleted successfully."}

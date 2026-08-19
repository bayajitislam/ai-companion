import uuid
from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, get_db, get_optional_current_user
from app.core.character_access import CharacterAccessPolicy
from app.models.character import Character
from app.models.user import User
from app.schemas.character import CharacterCreate, CharacterResponse, CharacterUpdate

router = APIRouter()


@router.get("", response_model=List[CharacterResponse])
async def list_characters(
    creator_only: bool = Query(False, description="Filter only characters created by current user"),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
) -> Any:
    """List public characters + user's custom private characters with access policy evaluation."""
    query = select(Character)

    if creator_only:
        if not current_user:
            return []
        query = query.where(Character.creator_id == current_user.id)
    else:
        if current_user:
            query = query.where(
                or_(
                    Character.is_public == True,  # noqa: E712
                    Character.creator_id == current_user.id,
                )
            )
        else:
            query = query.where(Character.is_public == True)  # noqa: E712

    query = query.order_by(Character.created_at.desc())
    result = await db.execute(query)
    characters = result.scalars().all()

    response_list = []
    for char in characters:
        eval_res = CharacterAccessPolicy.evaluate(char, user=current_user)
        char_resp = CharacterResponse.model_validate(char)
        char_resp.access_code = eval_res["access_code"]
        char_resp.locked = eval_res["locked"]
        response_list.append(char_resp)

    return response_list


@router.post("", response_model=CharacterResponse, status_code=status.HTTP_201_CREATED)
async def create_character(
    char_in: CharacterCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Create a new custom character for the authenticated user."""
    # Non-superusers cannot set is_featured or assign GUEST_ALLOWED access_level
    is_featured = char_in.is_featured if current_user.is_superuser else False
    access_level = char_in.access_level
    if not current_user.is_superuser and access_level == "GUEST_ALLOWED":
        access_level = "FREE"

    db_char = Character(
        name=char_in.name,
        title=char_in.title,
        description=char_in.description,
        system_prompt=char_in.system_prompt,
        greeting=char_in.greeting,
        avatar_url=char_in.avatar_url,
        is_public=char_in.is_public,
        access_level=access_level,
        is_featured=is_featured,
        is_active=char_in.is_active,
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
    result = await db.execute(select(Character).where(Character.id == character_id))
    character = result.scalar_one_or_none()

    if not character:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Character not found"
        )

    # Permission check for private character
    if not character.is_public:
        if not current_user or (character.creator_id != current_user.id and not current_user.is_superuser):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Character not found"
            )

    eval_res = CharacterAccessPolicy.evaluate(character, user=current_user)
    char_resp = CharacterResponse.model_validate(character)
    char_resp.access_code = eval_res["access_code"]
    char_resp.locked = eval_res["locked"]
    return char_resp


@router.put("/{character_id}", response_model=CharacterResponse)
async def update_character(
    character_id: uuid.UUID,
    char_in: CharacterUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Update a character owned by the current user."""
    result = await db.execute(select(Character).where(Character.id == character_id))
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

    update_data = char_in.model_dump(exclude_unset=True)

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
    """Delete a character owned by the current user."""
    result = await db.execute(select(Character).where(Character.id == character_id))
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

    await db.delete(character)
    await db.commit()
    return {"message": "Character deleted successfully."}

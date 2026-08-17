"""Admin character management routes — list, update, delete."""
import uuid
from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_admin_user, get_db
from app.core.character_access import CharacterAccessPolicy
from app.models.character import Character
from app.models.user import User
from app.schemas.character import CharacterResponse, CharacterUpdate
from app.services.audit_service import log_admin_action
from .shared import AdminCharacterResponse

router = APIRouter()


@router.get("/characters", response_model=List[AdminCharacterResponse])
async def list_all_characters_admin(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """List all system public and user private characters for administrative management."""
    result = await db.execute(
        select(Character)
        .options(selectinload(Character.creator))
        .order_by(Character.is_public.desc(), Character.created_at.desc())
    )
    characters = result.scalars().all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "title": c.title,
            "description": c.description,
            "system_prompt": c.system_prompt,
            "greeting": c.greeting,
            "avatar_url": c.avatar_url,
            "category": c.category,
            "is_public": c.is_public,
            "access_level": c.access_level,
            "is_featured": c.is_featured,
            "is_active": c.is_active,
            "creator_id": c.creator_id,
            "creator_email": c.creator.email if c.creator else "System Default",
            "created_at": c.created_at,
        }
        for c in characters
    ]


@router.delete("/characters/{character_id}")
async def delete_character_by_admin(
    character_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Admin delete any public system character or user-created character."""
    result = await db.execute(select(Character).where(Character.id == character_id))
    character = result.scalar_one_or_none()
    if not character:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")

    name = character.name
    await db.delete(character)
    await db.commit()
    await log_admin_action(
        db=db, admin_user=admin_user, action="delete_character",
        target_type="character", target_id=str(character_id),
        details=f"Deleted character {name}",
    )
    return {"message": "Character deleted successfully."}


@router.put("/characters/{character_id}", response_model=CharacterResponse)
async def update_character_by_admin(
    character_id: uuid.UUID,
    char_in: CharacterUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Admin update character metadata, access level, active status, and featured waifu status."""
    result = await db.execute(select(Character).where(Character.id == character_id))
    character = result.scalar_one_or_none()
    if not character:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found.")

    update_data = char_in.model_dump(exclude_unset=True)

    if update_data.get("is_featured") is True:
        target_active = update_data.get("is_active", character.is_active)
        if not target_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Disabled or inactive characters cannot be set as the featured guest waifu.",
            )
        await db.execute(
            update(Character).where(Character.id != character_id).values(is_featured=False)
        )

    for field, value in update_data.items():
        setattr(character, field, value)

    await db.commit()
    await db.refresh(character)

    await log_admin_action(
        db=db, admin_user=admin_user, action="update_character_by_admin",
        target_type="character", target_id=str(character_id),
        details=f"Updated character {character.name} (featured={character.is_featured}, access={character.access_level}, active={character.is_active})",
    )

    eval_res = CharacterAccessPolicy.evaluate(character, user=admin_user)
    char_resp = CharacterResponse.model_validate(character)
    char_resp.access_code = eval_res["access_code"]
    char_resp.locked = eval_res["locked"]
    return char_resp

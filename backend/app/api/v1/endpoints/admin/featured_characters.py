"""Admin management routes for home screen featured/first-page character curation."""
import uuid
from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_admin_user, get_db, invalidate_system_config_cache
from app.models.character import Character
from app.models.config import AppConfig
from app.models.featured_character import HomeFeaturedCharacter
from app.models.user import User
from app.schemas.character import CharacterResponse
from app.schemas.featured_character import (
    FeaturedCharacterAddRequest,
    FeaturedCharacterItem,
    FeaturedCharacterListResponse,
    FeaturedCharacterReorderRequest,
    FeaturedCharacterToggleRequest,
)
from app.services.audit_service import log_admin_action

router = APIRouter()

MAX_FEATURED_CHARACTERS = 10


async def _get_or_create_config(db: AsyncSession) -> AppConfig:
    result = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    cfg = result.scalar_one_or_none()
    if not cfg:
        cfg = AppConfig(id=1, home_featured_characters_enabled=True)
        db.add(cfg)
        await db.commit()
        await db.refresh(cfg)
    return cfg


@router.get("", response_model=FeaturedCharacterListResponse)
async def get_featured_characters(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Get list of current admin-configured first-page characters with ordering and active toggle."""
    cfg = await _get_or_create_config(db)
    
    stmt = (
        select(HomeFeaturedCharacter)
        .options(selectinload(HomeFeaturedCharacter.character))
        .order_by(HomeFeaturedCharacter.display_order.asc())
    )
    result = await db.execute(stmt)
    records = result.scalars().all()

    items = []
    for r in records:
        if r.character and not r.character.is_deleted:
            items.append(
                FeaturedCharacterItem(
                    id=r.id,
                    character_id=r.character_id,
                    display_order=r.display_order,
                    character=CharacterResponse.model_validate(r.character),
                    created_at=r.created_at,
                )
            )

    return FeaturedCharacterListResponse(
        is_enabled=cfg.home_featured_characters_enabled,
        items=items,
        max_allowed=MAX_FEATURED_CHARACTERS,
    )


@router.post("", response_model=FeaturedCharacterListResponse, status_code=status.HTTP_201_CREATED)
async def add_featured_character(
    payload: FeaturedCharacterAddRequest,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Add a character to the first-page curated list (Maximum 10, no duplicates, eligible/public only)."""
    # 1. Check if character exists and is eligible (active, public, approved, not deleted)
    char_res = await db.execute(
        select(Character).where(
            Character.id == payload.character_id,
            Character.is_deleted == False,  # noqa: E712
        )
    )
    character = char_res.scalar_one_or_none()
    if not character:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Character not found.",
        )

    if not character.is_public or not character.is_active or character.approval_status != "approved":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only active, approved public characters can be added to the featured home feed.",
        )

    # 2. Check for duplicate selection
    existing_res = await db.execute(
        select(HomeFeaturedCharacter).where(HomeFeaturedCharacter.character_id == payload.character_id)
    )
    if existing_res.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Character is already in the featured first-page list.",
        )

    # 3. Check max limit (10)
    count_res = await db.execute(select(HomeFeaturedCharacter))
    current_items = count_res.scalars().all()
    if len(current_items) >= MAX_FEATURED_CHARACTERS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum limit of {MAX_FEATURED_CHARACTERS} featured characters reached. Remove one before adding another.",
        )

    next_order = payload.display_order or (len(current_items) + 1)

    new_featured = HomeFeaturedCharacter(
        character_id=payload.character_id,
        display_order=next_order,
    )
    db.add(new_featured)
    await db.commit()

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="add_featured_character",
        target_type="character",
        target_id=str(payload.character_id),
        details=f"Added character '{character.name}' to home first-page curated list at order {next_order}.",
    )
    invalidate_system_config_cache()

    return await get_featured_characters(db=db, admin_user=admin_user)


@router.delete("/{character_id}", response_model=FeaturedCharacterListResponse)
async def remove_featured_character(
    character_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Remove a character from the first-page curated list."""
    existing_res = await db.execute(
        select(HomeFeaturedCharacter).where(HomeFeaturedCharacter.character_id == character_id)
    )
    item = existing_res.scalar_one_or_none()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Character is not in the featured first-page list.",
        )

    await db.delete(item)
    await db.commit()

    # Normalize display orders
    rem_res = await db.execute(
        select(HomeFeaturedCharacter).order_by(HomeFeaturedCharacter.display_order.asc())
    )
    remaining = rem_res.scalars().all()
    for idx, r in enumerate(remaining, start=1):
        r.display_order = idx
    await db.commit()

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="remove_featured_character",
        target_type="character",
        target_id=str(character_id),
        details="Removed character from home first-page curated list.",
    )
    invalidate_system_config_cache()

    return await get_featured_characters(db=db, admin_user=admin_user)


@router.put("/reorder", response_model=FeaturedCharacterListResponse)
async def reorder_featured_characters(
    payload: FeaturedCharacterReorderRequest,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Update display order sequence of featured characters."""
    if len(payload.character_ids) > MAX_FEATURED_CHARACTERS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum {MAX_FEATURED_CHARACTERS} characters allowed in ordering list.",
        )

    if len(payload.character_ids) != len(set(payload.character_ids)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Duplicate character IDs detected in reorder payload.",
        )

    # Verify all IDs exist in HomeFeaturedCharacter
    existing_res = await db.execute(
        select(HomeFeaturedCharacter).where(HomeFeaturedCharacter.character_id.in_(payload.character_ids))
    )
    existing_map = {item.character_id: item for item in existing_res.scalars().all()}

    if len(existing_map) != len(payload.character_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="One or more character IDs are not in the featured list.",
        )

    for order_idx, char_id in enumerate(payload.character_ids, start=1):
        existing_map[char_id].display_order = order_idx

    await db.commit()

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="reorder_featured_characters",
        target_type="config",
        target_id="home_featured_characters",
        details=f"Reordered {len(payload.character_ids)} featured characters.",
    )
    invalidate_system_config_cache()

    return await get_featured_characters(db=db, admin_user=admin_user)


@router.patch("/toggle", response_model=FeaturedCharacterListResponse)
async def toggle_featured_characters(
    payload: FeaturedCharacterToggleRequest,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Enable or disable the admin-curated first-page character configuration."""
    cfg = await _get_or_create_config(db)
    cfg.home_featured_characters_enabled = payload.is_enabled
    await db.commit()
    await db.refresh(cfg)

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="toggle_featured_characters",
        target_type="config",
        target_id="home_featured_characters_enabled",
        details=f"Set home_featured_characters_enabled to {payload.is_enabled}.",
    )
    invalidate_system_config_cache()

    return await get_featured_characters(db=db, admin_user=admin_user)

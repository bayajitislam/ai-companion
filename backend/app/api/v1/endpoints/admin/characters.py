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
from sqlalchemy import func
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.favorite import UserFavorite
from app.schemas.character import CharacterModerationRequest
from app.services.email import send_character_approval_email, send_character_rejection_email
from .shared import AdminCharacterResponse, AdminPopularCharacterResponse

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
            "tagline": c.tagline,
            "description": c.description,
            "system_prompt": c.system_prompt,
            "greeting": c.greeting,
            "avatar_url": c.avatar_url,
            "banner_url": c.banner_url,
            "personality_tags": c.personality_tags,
            "relationship_status": c.relationship_status,
            "category": c.category,
            "is_public": c.is_public,
            "access_level": c.access_level,
            "is_featured": c.is_featured,
            "is_active": c.is_active,
            "approval_status": c.approval_status,
            "rejection_reason": c.rejection_reason,
            "is_deleted": c.is_deleted,
            "total_time_spent_seconds": c.total_time_spent_seconds,
            "creator_id": c.creator_id,
            "creator_email": c.creator.email if c.creator else "System Default",
            "created_at": c.created_at,
        }
        for c in characters
    ]


@router.get("/characters/pending", response_model=List[AdminCharacterResponse])
async def list_pending_characters_admin(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """List all user-submitted public characters awaiting moderation approval."""
    result = await db.execute(
        select(Character)
        .options(selectinload(Character.creator))
        .where(
            Character.approval_status == "pending",
            Character.is_deleted == False,  # noqa: E712
        )
        .order_by(Character.created_at.desc())
    )
    characters = result.scalars().all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "title": c.title,
            "tagline": c.tagline,
            "description": c.description,
            "system_prompt": c.system_prompt,
            "greeting": c.greeting,
            "avatar_url": c.avatar_url,
            "banner_url": c.banner_url,
            "personality_tags": c.personality_tags,
            "relationship_status": c.relationship_status,
            "category": c.category,
            "is_public": c.is_public,
            "access_level": c.access_level,
            "is_featured": c.is_featured,
            "is_active": c.is_active,
            "approval_status": c.approval_status,
            "rejection_reason": c.rejection_reason,
            "is_deleted": c.is_deleted,
            "total_time_spent_seconds": c.total_time_spent_seconds,
            "creator_id": c.creator_id,
            "creator_email": c.creator.email if c.creator else "System Default",
            "created_at": c.created_at,
        }
        for c in characters
    ]


@router.put("/characters/{character_id}/moderate", response_model=AdminCharacterResponse)
async def moderate_character_admin(
    character_id: uuid.UUID,
    mod_in: CharacterModerationRequest,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Approve or Reject a user-submitted character and send email notification."""
    result = await db.execute(
        select(Character)
        .options(selectinload(Character.creator))
        .where(Character.id == character_id)
    )
    character = result.scalar_one_or_none()
    if not character:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found.")

    target_status = mod_in.status.lower().strip()
    if target_status not in ("approved", "rejected"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Status must be either 'approved' or 'rejected'.",
        )

    character.approval_status = target_status
    if target_status == "rejected":
        character.rejection_reason = mod_in.reason or "Content does not conform to community guidelines."
        character.is_public = False
    else:
        character.rejection_reason = None
        character.is_public = True

    await db.commit()
    await db.refresh(character)

    creator_email = character.creator.email if character.creator else None
    if creator_email:
        if target_status == "approved":
            await send_character_approval_email(to_email=creator_email, character_name=character.name)
        else:
            await send_character_rejection_email(
                to_email=creator_email,
                character_name=character.name,
                rejection_reason=character.rejection_reason or "Does not satisfy guidelines.",
            )

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="moderate_character",
        target_type="character",
        target_id=str(character_id),
        details=f"Moderated character {character.name} -> {target_status.upper()} (Reason: {character.rejection_reason})",
    )

    return {
        "id": character.id,
        "name": character.name,
        "title": character.title,
        "description": character.description,
        "system_prompt": character.system_prompt,
        "greeting": character.greeting,
        "avatar_url": character.avatar_url,
        "category": character.category,
        "is_public": character.is_public,
        "access_level": character.access_level,
        "is_featured": character.is_featured,
        "is_active": character.is_active,
        "approval_status": character.approval_status,
        "rejection_reason": character.rejection_reason,
        "is_deleted": character.is_deleted,
        "total_time_spent_seconds": character.total_time_spent_seconds,
        "creator_id": character.creator_id,
        "creator_email": creator_email or "System Default",
        "created_at": character.created_at,
    }


@router.get("/characters/popularity", response_model=List[AdminPopularCharacterResponse])
async def list_character_popularity_admin(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """List characters ranked by popularity usage, conversations, message count, favorites, and time spent (including archived/soft-deleted characters)."""
    # Fetch all characters with creator info
    result = await db.execute(
        select(Character).options(selectinload(Character.creator)).order_by(Character.created_at.desc())
    )
    characters = result.scalars().all()

    # Subqueries for metrics
    conv_res = await db.execute(
        select(Conversation.character_id, func.count(Conversation.id).label("cnt"))
        .group_by(Conversation.character_id)
    )
    conv_map = {row[0]: row[1] for row in conv_res.all()}

    msg_res = await db.execute(
        select(Conversation.character_id, func.count(Message.id).label("cnt"))
        .join(Message, Message.conversation_id == Conversation.id)
        .group_by(Conversation.character_id)
    )
    msg_map = {row[0]: row[1] for row in msg_res.all()}

    fav_res = await db.execute(
        select(UserFavorite.character_id, func.count(UserFavorite.id).label("cnt"))
        .group_by(UserFavorite.character_id)
    )
    fav_map = {row[0]: row[1] for row in fav_res.all()}

    output = []
    for c in characters:
        total_convs = conv_map.get(c.id, 0)
        total_msgs = msg_map.get(c.id, 0)
        total_favs = fav_map.get(c.id, 0)
        
        output.append({
            "id": c.id,
            "name": c.name,
            "title": c.title,
            "avatar_url": c.avatar_url,
            "category": c.category,
            "is_public": c.is_public,
            "approval_status": c.approval_status,
            "is_deleted": c.is_deleted,
            "creator_email": c.creator.email if c.creator else "System Default",
            "total_conversations": total_convs,
            "total_messages": total_msgs,
            "total_favorites": total_favs,
            "total_time_spent_seconds": c.total_time_spent_seconds,
            "created_at": c.created_at,
        })

    # Rank by messages count desc, conversations desc, favorites desc
    output.sort(key=lambda x: (x["total_messages"], x["total_conversations"], x["total_favorites"]), reverse=True)
    return output


@router.delete("/characters/{character_id}")
async def delete_character_by_admin(
    character_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Admin delete any public system character or user-created character (soft delete)."""
    result = await db.execute(select(Character).where(Character.id == character_id))
    character = result.scalar_one_or_none()
    if not character:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")

    name = character.name
    character.is_deleted = True
    character.is_active = False
    await db.commit()
    await log_admin_action(
        db=db, admin_user=admin_user, action="delete_character",
        target_type="character", target_id=str(character_id),
        details=f"Soft deleted character {name}",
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
                detail="Disabled or inactive characters cannot be set as a featured guest waifu.",
            )

    for field, value in update_data.items():
        if field == "personality_tags" and isinstance(value, list):
            value = ", ".join(value)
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


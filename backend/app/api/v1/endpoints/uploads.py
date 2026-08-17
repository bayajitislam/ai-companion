from typing import Any
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, get_db
from app.models.config import AppConfig
from app.models.user import User
from app.services.cdn_service import upload_avatar_to_cdn

router = APIRouter()


@router.post("/avatar")
async def upload_character_avatar(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Upload custom companion avatar image to Cloud CDN or local static storage."""
    # 1. Mime type validation
    allowed_content_types = ["image/png", "image/jpeg", "image/webp", "image/gif"]
    if file.content_type not in allowed_content_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image format. Allowed formats: PNG, JPEG, WEBP, GIF.",
        )

    # 2. File size validation (5MB max)
    file_bytes = await file.read()
    if len(file_bytes) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds maximum 5MB limit.",
        )

    # 3. Retrieve system config for Cloudinary CDN keys
    result = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    config = result.scalar_one_or_none()

    # 4. Upload to CDN / local storage
    avatar_url = upload_avatar_to_cdn(
        file_bytes=file_bytes,
        original_filename=file.filename or "avatar.png",
        config=config,
    )

    return {"avatar_url": avatar_url}

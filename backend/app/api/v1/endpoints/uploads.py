from typing import Any
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, get_current_admin_user, get_db
from app.models.config import AppConfig
from app.models.user import User
from app.services.cdn_service import upload_avatar_to_cdn, upload_media_to_cdn

router = APIRouter()


def validate_image_magic_bytes(file_bytes: bytes) -> bool:
    """Inspect header bytes to ensure payload is a valid PNG, JPEG, GIF, or WEBP image."""
    if len(file_bytes) < 12:
        return False
    # PNG: \x89PNG\r\n\x1a\n
    if file_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return True
    # JPEG: \xff\xd8\xff
    if file_bytes.startswith(b"\xff\xd8\xff"):
        return True
    # GIF: GIF87a or GIF89a
    if file_bytes.startswith(b"GIF87a") or file_bytes.startswith(b"GIF89a"):
        return True
    # WEBP: RIFF....WEBP
    if file_bytes.startswith(b"RIFF") and file_bytes[8:12] == b"WEBP":
        return True
    return False


@router.post("/avatar")
async def upload_character_avatar(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Upload custom companion avatar image or animated GIF to Cloud CDN or local static storage."""
    allowed_content_types = ["image/png", "image/jpeg", "image/webp", "image/gif"]
    if file.content_type not in allowed_content_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image format. Allowed formats: PNG, JPEG, WEBP, GIF.",
        )

    file_bytes = await file.read()
    if len(file_bytes) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds maximum 10MB limit.",
        )

    if not validate_image_magic_bytes(file_bytes):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image payload. File content does not match allowed image signatures (PNG, JPEG, WEBP, GIF).",
            headers={"X-Error-Code": "INVALID_IMAGE_PAYLOAD"},
        )

    result = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    config = result.scalar_one_or_none()

    avatar_url = upload_avatar_to_cdn(
        file_bytes=file_bytes,
        original_filename=file.filename or "avatar.png",
        config=config,
    )

    return {"avatar_url": avatar_url, "url": avatar_url}


@router.post("/banner")
@router.post("/image")  # Admin dashboard alias
async def upload_banner_media(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
) -> Any:
    """Upload promotional banner image or animated GIF to Cloud CDN (Admin only)."""
    allowed_content_types = ["image/png", "image/jpeg", "image/webp", "image/gif"]
    if file.content_type not in allowed_content_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image format. Allowed formats: PNG, JPEG, WEBP, GIF.",
        )

    file_bytes = await file.read()
    if len(file_bytes) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds maximum 10MB limit.",
        )

    if not validate_image_magic_bytes(file_bytes):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image payload. File content does not match allowed image signatures (PNG, JPEG, WEBP, GIF).",
            headers={"X-Error-Code": "INVALID_IMAGE_PAYLOAD"},
        )

    result = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    config = result.scalar_one_or_none()

    banner_url = upload_media_to_cdn(
        file_bytes=file_bytes,
        original_filename=file.filename or "banner.png",
        folder="ai_companion_banners",
        config=config,
    )

    return {"banner_url": banner_url, "url": banner_url}

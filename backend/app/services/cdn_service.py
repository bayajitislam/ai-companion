import logging
import os
import uuid
from typing import Optional
import cloudinary
import cloudinary.uploader
from app.core.config import settings
from app.models.config import AppConfig

logger = logging.getLogger("app.services.cdn_service")

# Ensure local upload fallback directory exists
UPLOAD_DIR = os.path.join(os.getcwd(), "uploads", "avatars")
os.makedirs(UPLOAD_DIR, exist_ok=True)


def upload_media_to_cdn(
    file_bytes: bytes,
    original_filename: str,
    folder: str = "ai_companion_media",
    config: Optional[AppConfig] = None,
) -> str:
    """Upload image or animated GIF to Cloudinary CDN or fallback to local static storage."""
    ext = os.path.splitext(original_filename)[1].lower()
    if ext not in [".png", ".jpg", ".jpeg", ".webp", ".gif"]:
        ext = ".png"

    unique_filename = f"media_{uuid.uuid4().hex[:12]}{ext}"

    # Determine Cloudinary Credentials from AppConfig DB or .env Settings fallback
    cloud_name = (config.cloudinary_cloud_name if config and config.cloudinary_cloud_name else settings.CLOUDINARY_CLOUD_NAME or "").strip()
    api_key = (config.cloudinary_api_key if config and config.cloudinary_api_key else settings.CLOUDINARY_API_KEY or "").strip()
    api_secret = (config.cloudinary_api_secret if config and config.cloudinary_api_secret else settings.CLOUDINARY_API_SECRET or "").strip()

    # 1. Cloudinary CDN Upload (if configured)
    if cloud_name and api_key and api_secret:
        try:
            cloudinary.config(
                cloud_name=cloud_name,
                api_key=api_key,
                api_secret=api_secret,
                secure=True,
            )

            upload_kwargs = {
                "folder": folder,
                "public_id": f"media_{uuid.uuid4().hex[:12]}",
                "overwrite": True,
                "resource_type": "image",
            }
            # For non-GIF static images, optimize with webp format
            if ext != ".gif":
                upload_kwargs["format"] = "webp"
                upload_kwargs["transformation"] = [{"width": 800, "height": 800, "crop": "limit"}]

            res = cloudinary.uploader.upload(file_bytes, **upload_kwargs)

            if "secure_url" in res:
                return res["secure_url"]
        except Exception as e:
            logger.error(f"Cloudinary CDN upload failed: {e}. Falling back to local storage.")

    # 2. Local Static Storage Fallback (Zero-Config Mode)
    local_file_path = os.path.join(UPLOAD_DIR, unique_filename)
    with open(local_file_path, "wb") as f:
        f.write(file_bytes)

    base_url = (settings.BACKEND_CORS_ORIGINS[0].rstrip("/") if settings.BACKEND_CORS_ORIGINS else "")
    if base_url.startswith("http"):
        return f"{base_url}/static/uploads/avatars/{unique_filename}"
    return f"/static/uploads/avatars/{unique_filename}"


def upload_avatar_to_cdn(
    file_bytes: bytes,
    original_filename: str,
    config: Optional[AppConfig] = None,
) -> str:
    """Upload companion avatar to Cloudinary CDN or fallback to local static storage."""
    return upload_media_to_cdn(
        file_bytes=file_bytes,
        original_filename=original_filename,
        folder="ai_companion_avatars",
        config=config,
    )

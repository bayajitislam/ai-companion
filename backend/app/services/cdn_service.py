import logging
import os
import uuid
from typing import Optional
import cloudinary
import cloudinary.uploader
from app.models.config import AppConfig

logger = logging.getLogger("app.services.cdn_service")

# Ensure local upload fallback directory exists
UPLOAD_DIR = os.path.join(os.getcwd(), "uploads", "avatars")
os.makedirs(UPLOAD_DIR, exist_ok=True)


def upload_avatar_to_cdn(
    file_bytes: bytes,
    original_filename: str,
    config: Optional[AppConfig] = None,
) -> str:
    """Upload companion avatar to Cloudinary CDN or fallback to local static storage."""
    ext = os.path.splitext(original_filename)[1].lower()
    if ext not in [".png", ".jpg", ".jpeg", ".webp", ".gif"]:
        ext = ".webp"

    unique_filename = f"avatar_{uuid.uuid4().hex[:12]}{ext}"

    # 1. Cloudinary CDN Upload (if configured)
    if config and config.cloudinary_cloud_name and config.cloudinary_api_key and config.cloudinary_api_secret:
        try:
            cloudinary.config(
                cloud_name=config.cloudinary_cloud_name.strip(),
                api_key=config.cloudinary_api_key.strip(),
                api_secret=config.cloudinary_api_secret.strip(),
                secure=True,
            )

            res = cloudinary.uploader.upload(
                file_bytes,
                folder="ai_companion_avatars",
                public_id=f"avatar_{uuid.uuid4().hex[:12]}",
                overwrite=True,
                resource_type="image",
                format="webp",
                transformation=[{"width": 400, "height": 400, "crop": "fill", "gravity": "face"}],
            )

            if "secure_url" in res:
                return res["secure_url"]
        except Exception as e:
            logger.error(f"Cloudinary CDN upload failed: {e}. Falling back to local storage.")

    # 2. Local Static Storage Fallback (Zero-Config Mode)
    local_file_path = os.path.join(UPLOAD_DIR, unique_filename)
    with open(local_file_path, "wb") as f:
        f.write(file_bytes)

    return f"http://localhost:8000/static/uploads/avatars/{unique_filename}"

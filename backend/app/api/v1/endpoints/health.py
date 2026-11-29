import logging
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_system_config
from app.core.config import settings

router = APIRouter()
logger = logging.getLogger("app.api.health")


@router.get("/health", response_model=dict)
async def health_check(
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Legacy / standard health endpoint checking process and DB state."""
    db_status = "unknown"
    try:
        result = await db.execute(text("SELECT 1"))
        if result.scalar() == 1:
            db_status = "connected"
    except Exception as e:
        logger.error(f"Health DB check failed: {e}")
        db_status = "disconnected"

    return {
        "status": "ok",
        "environment": settings.ENVIRONMENT,
        "database": db_status,
        "app_name": settings.PROJECT_NAME,
    }


@router.get("/health/liveness", response_model=dict)
async def liveness_check() -> Any:
    """Liveness probe: returns HTTP 200 if FastAPI process is running."""
    return {
        "status": "ok",
        "environment": settings.ENVIRONMENT,
        "app_name": settings.PROJECT_NAME,
    }


@router.get("/health/readiness", response_model=dict)
async def readiness_check(
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Readiness probe: verifies database connectivity and core operational parameters.
    
    Returns HTTP 200 if ready to serve requests, or HTTP 503 if database is unavailable.
    """
    db_connected = False
    try:
        result = await db.execute(text("SELECT 1"))
        if result.scalar() == 1:
            db_connected = True
    except Exception as e:
        logger.error(f"Readiness probe DB connection check failed: {e}")
        db_connected = False

    if not db_connected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "status": "not_ready",
                "environment": settings.ENVIRONMENT,
                "database": "disconnected",
                "message": "Database dependency is unavailable.",
            },
        )

    # Safe system telemetry (no credentials or API keys exposed)
    ai_kill_switch = False
    gemini_ready = bool(settings.GEMINI_API_KEY and not settings.GEMINI_API_KEY.startswith("YOUR_GEMINI"))
    openai_ready = False
    deepseek_ready = False
    smtp_ready = bool(settings.SMTP_HOST and settings.SMTP_USER)
    google_play_ready = bool(
        (settings.GOOGLE_PLAY_SERVICE_ACCOUNT_JSON and settings.GOOGLE_PLAY_SERVICE_ACCOUNT_JSON.strip())
        or (settings.GOOGLE_PLAY_RTDN_TOKEN and settings.GOOGLE_PLAY_RTDN_TOKEN.strip())
    )

    try:
        config = await get_system_config(db)
        if config:
            ai_kill_switch = not config.ai_generation_enabled
            if config.gemini_api_key:
                gemini_ready = True
            if config.openai_api_key:
                openai_ready = True
            if config.deepseek_api_key:
                deepseek_ready = True
            if config.smtp_host and config.smtp_user:
                smtp_ready = True
    except Exception as exc:
        logger.warning(f"Could not read AppConfig for readiness telemetry: {exc}")

    return {
        "status": "ready",
        "environment": settings.ENVIRONMENT,
        "database": "connected",
        "ai_kill_switch_active": ai_kill_switch,
        "ai_providers_configured": {
            "gemini": gemini_ready,
            "openai": openai_ready,
            "deepseek": deepseek_ready,
        },
        "smtp_configured": smtp_ready,
        "google_play_billing_configured": google_play_ready,
    }

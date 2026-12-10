import logging
import re
from typing import Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.system_error_log import SystemErrorLog

logger = logging.getLogger("app.services.telemetry")


def sanitize_log_content(text: Optional[str]) -> Optional[str]:
    """Redact sensitive authorization tokens, passwords, and API keys from telemetry logs."""
    if not text:
        return text
    clean = re.sub(r'Bearer\s+[A-Za-z0-9\-\._~\+\/]+=*', 'Bearer [REDACTED]', text, flags=re.IGNORECASE)
    clean = re.sub(r'password["\']?\s*[:=]\s*["\']?[^"\'\s,]+["\']?', 'password="[REDACTED]"', clean, flags=re.IGNORECASE)
    clean = re.sub(r'api_key["\']?\s*[:=]\s*["\']?[^"\'\s,]+["\']?', 'api_key="[REDACTED]"', clean, flags=re.IGNORECASE)
    return clean


async def log_system_error(
    db: AsyncSession,
    error_type: str,
    severity: str,
    source: str,
    message: str,
    user_email: Optional[str] = None,
) -> SystemErrorLog:
    """Log platform error, API quota failure, SMTP error, or crash log for admin dashboard telemetry."""
    sanitized_message = sanitize_log_content(message) or "Unknown error"
    try:
        error_log = SystemErrorLog(
            error_type=error_type,
            severity=severity,
            source=source,
            message=sanitized_message,
            user_email=user_email,
        )
        async with db.begin_nested():
            db.add(error_log)
        logger.info(f"[{severity.upper()}] Telemetry Logged ({source}): {sanitized_message[:100]}")
        return error_log
    except Exception as e:
        logger.error(f"Failed to record system error log: {e}")
        return SystemErrorLog(
            error_type=error_type,
            severity=severity,
            source=source,
            message=sanitized_message,
            user_email=user_email,
        )


def normalize_ai_user_error(err: Any) -> tuple[str, str]:
    """Map raw AI provider exceptions into a safe, user-friendly (error_code, message) pair."""
    err_str = str(err or "")
    if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
        return (
            "AI_RATE_LIMITED",
            "Your companion is a little busy right now. Please wait a moment and try again.",
        )
    return (
        "AI_GENERATION_FAILED",
        "Something went wrong while generating a reply. Please try again in a moment.",
    )


async def record_system_error_isolated(
    error_type: str,
    severity: str,
    source: str,
    message: str,
    user_email: Optional[str] = None,
) -> bool:
    """Persist a SystemErrorLog entry in an isolated committed session for Admin Telemetry."""
    try:
        from app.db.session import AsyncSessionLocal

        async with AsyncSessionLocal() as session:
            await log_system_error(
                db=session,
                error_type=error_type,
                severity=severity,
                source=source,
                message=message,
                user_email=user_email,
            )
            await session.commit()
        return True
    except Exception as exc:
        logger.error(f"Failed to commit isolated system error log: {exc}")
        return False

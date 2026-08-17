import logging
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.system_error_log import SystemErrorLog

logger = logging.getLogger("app.services.telemetry")


async def log_system_error(
    db: AsyncSession,
    error_type: str,
    severity: str,
    source: str,
    message: str,
    user_email: Optional[str] = None,
) -> SystemErrorLog:
    """Log platform error, API quota failure, SMTP error, or crash log for admin dashboard telemetry."""
    try:
        error_log = SystemErrorLog(
            error_type=error_type,
            severity=severity,
            source=source,
            message=message,
            user_email=user_email,
        )
        db.add(error_log)
        await db.commit()
        await db.refresh(error_log)
        logger.info(f"[{severity.upper()}] Telemetry Logged ({source}): {message[:100]}")
        return error_log
    except Exception as e:
        logger.error(f"Failed to record system error log: {e}")
        await db.rollback()
        raise e

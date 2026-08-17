import logging
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog
from app.models.user import User

logger = logging.getLogger("app.services.audit_service")


async def log_admin_action(
    db: AsyncSession,
    admin_user: User,
    action: str,
    target_type: Optional[str] = None,
    target_id: Optional[str] = None,
    details: Optional[str] = None,
) -> None:
    """Record administrative audit log entry in PostgreSQL."""
    try:
        entry = AuditLog(
            admin_id=admin_user.id,
            admin_email=admin_user.email,
            action=action,
            target_type=target_type,
            target_id=str(target_id) if target_id else None,
            details=details,
        )
        db.add(entry)
        await db.commit()
    except Exception as e:
        logger.error(f"Failed to record audit log: {e}")

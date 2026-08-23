from datetime import datetime, timedelta, timezone
from typing import List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.deleted_user_email import DeletedUserEmail
from app.models.user import User


async def purge_user_account_permanently(db: AsyncSession, user: User) -> DeletedUserEmail:
    """Permanently purges a user's account and personal data, recording their email silently."""
    now_utc = datetime.now(timezone.utc)
    deleted_record = DeletedUserEmail(
        email=user.email,
        original_user_id=user.id,
        deletion_requested_at=user.deletion_scheduled_at or now_utc,
        permanently_deleted_at=now_utc,
    )
    db.add(deleted_record)
    await db.delete(user)
    return deleted_record


async def purge_all_expired_deleted_accounts(db: AsyncSession) -> int:
    """Purges all user accounts whose 30-day deletion grace period has expired."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=30)
    result = await db.execute(
        select(User).where(
            User.deletion_scheduled_at.is_not(None),
            User.deletion_scheduled_at <= cutoff,
        )
    )
    expired_users: List[User] = result.scalars().all()
    count = 0
    for user in expired_users:
        await purge_user_account_permanently(db, user)
        count += 1

    if count > 0:
        await db.commit()

    return count

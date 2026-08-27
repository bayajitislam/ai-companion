"""Admin user management routes — list, ban, premium, superuser, delete."""
from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, get_db
from app.models.conversation import Conversation
from app.models.guest import GuestSession
from app.models.message import Message
from app.models.user import User
from app.services.audit_service import log_admin_action
from .shared import (
    AdminUserPremiumUpdate,
    AdminUserResponse,
    AdminUserStatusUpdate,
    AdminUserSuperuserUpdate,
)

router = APIRouter()


@router.get("/guest-sessions")
async def list_guest_sessions(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
    limit: int = 50,
    offset: int = 0,
) -> Any:
    """List guest trial sessions with message usage and account conversion status."""
    total_count = (await db.execute(select(func.count(GuestSession.id)))).scalar_one()

    result = await db.execute(
        select(GuestSession)
        .order_by(GuestSession.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    sessions = result.scalars().all()

    return {
        "total_guest_sessions": total_count,
        "sessions": [
            {
                "id": str(s.id),
                "ai_replies_used": s.ai_replies_used,
                "is_converted": s.converted_user_id is not None,
                "converted_user_id": str(s.converted_user_id) if s.converted_user_id else None,
                "converted_at": s.converted_at,
                "created_at": s.created_at,
                "last_seen_at": s.last_seen_at,
            }
            for s in sessions
        ],
    }



@router.get("/users", response_model=List[AdminUserResponse])
async def list_all_users(
    response: Response,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
    limit: int = 50,
    offset: int = 0,
    search: Optional[str] = None,
    filter: Optional[str] = None,  # all | active | banned | verified | google | premium
) -> Any:
    """List registered users with pagination, search, and filter support.
    Uses bulk aggregation to avoid N+1 queries and sets reliable X-Total-Count header.
    """
    query = select(User)

    if search:
        term = f"%{search.lower()}%"
        query = query.where(
            or_(
                func.lower(User.email).like(term),
                func.lower(User.full_name).like(term),
            )
        )

    if filter == "active":
        query = query.where(User.is_active == True)  # noqa: E712
    elif filter == "banned":
        query = query.where(User.is_active == False)  # noqa: E712
    elif filter == "verified":
        query = query.where(User.is_verified == True)  # noqa: E712
    elif filter == "google":
        query = query.where(User.google_id.isnot(None))
    elif filter == "premium":
        query = query.where(User.is_premium == True)  # noqa: E712

    # Accurate total count for current filter / search query
    count_stmt = select(func.count()).select_from(query.subquery())
    total_count = (await db.execute(count_stmt)).scalar() or 0

    response.headers["X-Total-Count"] = str(total_count)
    response.headers["Access-Control-Expose-Headers"] = "X-Total-Count"

    result = await db.execute(query.order_by(User.created_at.desc()).limit(limit).offset(offset))
    users = result.scalars().all()

    if not users:
        return []

    user_ids = [u.id for u in users]

    token_rows = (
        await db.execute(
            select(Conversation.user_id, func.sum(Message.tokens_used).label("total_tokens"))
            .join(Message, Message.conversation_id == Conversation.id)
            .where(Conversation.user_id.in_(user_ids))
            .group_by(Conversation.user_id)
        )
    ).all()
    token_map = {row.user_id: (row.total_tokens or 0) for row in token_rows}

    conv_rows = (
        await db.execute(
            select(Conversation.user_id, func.count(Conversation.id).label("conv_count"))
            .where(Conversation.user_id.in_(user_ids))
            .group_by(Conversation.user_id)
        )
    ).all()
    conv_map = {row.user_id: row.conv_count for row in conv_rows}

    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "is_active": u.is_active,
            "is_superuser": u.is_superuser,
            "is_verified": u.is_verified,
            "is_premium": u.is_premium,
            "premium_until": u.premium_until,
            "last_active_date": u.last_active_date,
            # Task 11 Fix 3: raw google_id replaced with safe boolean
            "has_google_account": u.google_id is not None,
            "has_fcm_token": u.fcm_token is not None,
            "push_notifications_enabled": u.push_notifications_enabled,
            "total_tokens_used": token_map.get(u.id, 0),
            "total_conversations": conv_map.get(u.id, 0),
            "created_at": u.created_at,
        }
        for u in users
    ]



@router.put("/users/{user_id}/status")
async def update_user_active_status(
    user_id: Any,
    body: AdminUserStatusUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Ban/Block or activate a user account."""
    import uuid
    user_id = uuid.UUID(str(user_id))
    if user_id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot ban your own superuser account.",
        )
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    user.is_active = body.is_active
    await db.commit()
    await log_admin_action(
        db=db, admin_user=admin_user, action="update_user_status",
        target_type="user", target_id=str(user_id),
        details=f"User {user.email} is_active set to {body.is_active}",
    )
    return {"message": f"User status updated to {'active' if body.is_active else 'banned'}."}


@router.put("/users/{user_id}/premium")
async def update_user_premium_status(
    user_id: Any,
    body: AdminUserPremiumUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Grant or revoke VIP Premium status for a user."""
    import uuid
    user_id = uuid.UUID(str(user_id))
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    user.is_premium = body.is_premium
    await db.commit()
    await log_admin_action(
        db=db, admin_user=admin_user, action="update_user_premium",
        target_type="user", target_id=str(user_id),
        details=f"User {user.email} VIP Premium set to {body.is_premium}",
    )
    return {"message": f"User VIP Premium status updated to {body.is_premium}."}


@router.put("/users/{user_id}/superuser")
async def update_user_superuser_status(
    user_id: Any,
    body: AdminUserSuperuserUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Promote or demote a user account to Superuser Admin status."""
    import uuid
    user_id = uuid.UUID(str(user_id))
    if user_id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot modify superuser privileges for your own active account session.",
        )
    result = await db.execute(select(User).where(User.id == user_id))
    target_user = result.scalar_one_or_none()
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User account not found.")

    # Task 11 Fix 4: Prevent last-superuser demotion platform-wide.
    # If we are removing superuser status, verify at least one other active superuser
    # will remain so the platform cannot be permanently locked out of admin access.
    if not body.is_superuser and target_user.is_superuser:
        remaining_superusers = (
            await db.execute(
                select(func.count(User.id)).where(
                    User.is_superuser == True,  # noqa: E712
                    User.id != user_id,
                )
            )
        ).scalar() or 0
        if remaining_superusers == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot demote the last remaining superuser account. "
                       "Promote another user to superuser first.",
            )

    target_user.is_superuser = body.is_superuser
    await db.commit()
    await log_admin_action(
        db=db, admin_user=admin_user, action="update_user_superuser",
        target_type="user", target_id=str(user_id),
        details=f"User {target_user.email} is_superuser set to {body.is_superuser}",
    )
    return {"message": f"User {target_user.email} superuser status set to {body.is_superuser}."}


@router.delete("/users/{user_id}")
async def delete_user_by_admin(
    user_id: Any,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Admin delete any user account and associated personal data."""
    import uuid
    user_id = uuid.UUID(str(user_id))
    if user_id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete your own superuser account.",
        )
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    email = user.email
    await db.delete(user)
    await db.commit()
    await log_admin_action(
        db=db, admin_user=admin_user, action="delete_user",
        target_type="user", target_id=str(user_id),
        details=f"Deleted user {email}",
    )
    return {"message": "User account deleted successfully."}


@router.get("/deleted-users")
async def list_deleted_user_emails(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
    limit: int = 50,
    offset: int = 0,
) -> Any:
    """List silently retained deleted user emails and deletion timestamps for admin auditing."""
    from app.models.deleted_user_email import DeletedUserEmail
    total_count = (await db.execute(select(func.count(DeletedUserEmail.id)))).scalar_one()

    result = await db.execute(
        select(DeletedUserEmail)
        .order_by(DeletedUserEmail.permanently_deleted_at.desc())
        .limit(limit)
        .offset(offset)
    )
    records = result.scalars().all()

    return {
        "total": total_count,
        "items": [
            {
                "id": str(r.id),
                "email": r.email,
                "original_user_id": str(r.original_user_id) if r.original_user_id else None,
                "deletion_requested_at": r.deletion_requested_at,
                "permanently_deleted_at": r.permanently_deleted_at,
            }
            for r in records
        ],
    }


@router.post("/users/purge-expired")
async def trigger_purge_expired_accounts(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Trigger sweep to permanently purge accounts past their 30-day deletion grace period."""
    from app.services.user_cleanup import purge_all_expired_deleted_accounts
    purged_count = await purge_all_expired_deleted_accounts(db)
    await log_admin_action(
        db=db, admin_user=admin_user, action="purge_expired_accounts",
        target_type="system", target_id="batch",
        details=f"Purged {purged_count} expired accounts past 30-day grace period.",
    )
    return {"message": f"Successfully purged {purged_count} expired user accounts."}


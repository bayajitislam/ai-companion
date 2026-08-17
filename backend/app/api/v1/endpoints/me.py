from typing import Any
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, get_db
from app.models.user import User
from app.schemas.user import UserResponse

router = APIRouter()


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Fetch current authenticated user profile."""
    return current_user


@router.delete("/me", status_code=status.HTTP_200_OK)
async def delete_current_user_account(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Permanently delete authenticated user account and all personal data (Google Play compliant)."""
    await db.delete(current_user)
    await db.commit()
    return {"message": "Account and all associated personal data have been permanently deleted."}

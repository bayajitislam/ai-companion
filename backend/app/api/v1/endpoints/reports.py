from typing import Any
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, get_db
from app.models.report import Report
from app.models.user import User
from app.schemas.report import ReportCreate, ReportResponse

router = APIRouter()


@router.post("", response_model=ReportResponse, status_code=status.HTTP_201_CREATED)
async def create_safety_report(
    body: ReportCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Submit a safety, content, or character response report."""
    report = Report(
        user_id=current_user.id,
        character_id=body.character_id,
        conversation_id=body.conversation_id,
        message_id=body.message_id,
        reason=body.reason.strip(),
        details=body.details.strip() if body.details else None,
        status="pending",
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)
    return report

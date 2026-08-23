import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, String, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base_class import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class DeletedUserEmail(Base):
    """Silently stores emails and metadata of user accounts purged after 30-day grace period."""

    __tablename__ = "deleted_user_emails"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(
        String(255), index=True, nullable=False
    )
    original_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    deletion_requested_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    permanently_deleted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

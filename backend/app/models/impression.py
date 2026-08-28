import uuid
from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, UUID, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class UserCharacterImpression(Base):
    """Tracks which characters a user has seen in the Home feed.

    Used by the recommendation engine to suppress recently-shown characters
    for the configured cooldown window (home_recently_shown_cooldown_hours).
    Upsert pattern: ON CONFLICT (user_id, character_id) UPDATE last_seen_at.
    """
    __tablename__ = "user_character_impressions"

    __table_args__ = (
        UniqueConstraint("user_id", "character_id", name="uq_user_character_impression"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    character_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("characters.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )

    # Relationships
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])  # type: ignore # noqa: F821
    character: Mapped["Character"] = relationship("Character", foreign_keys=[character_id])  # type: ignore # noqa: F821

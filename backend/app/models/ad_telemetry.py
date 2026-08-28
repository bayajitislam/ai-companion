import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class AdTelemetryEvent(Base):
    """Immutable telemetry event representing ad lifecycle actions (impressions, completions, failures, rewards)."""

    __tablename__ = "ad_telemetry_events"

    __table_args__ = (
        Index("ix_ad_telemetry_created_at_type", "created_at", "ad_type"),
        Index("ix_ad_telemetry_created_at_event", "created_at", "event_type"),
        Index("ix_ad_telemetry_country_code", "country_code"),
        Index("ix_ad_telemetry_user_tier", "user_tier"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    # Ad format: REWARDED, INTERSTITIAL, BANNER
    ad_type: Mapped[str] = mapped_column(String(50), index=True, nullable=False)

    # Event action: IMPRESSION, COMPLETED, FAILED_TO_LOAD, FAILED_TO_SHOW, REWARD_CLAIMED
    event_type: Mapped[str] = mapped_column(String(50), index=True, nullable=False)

    # User identification (optional — registered or guest)
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    guest_session_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("guest_sessions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # User segment tier: VIP, FREE, GUEST
    user_tier: Mapped[str] = mapped_column(String(20), default="FREE", nullable=False)

    # Geo telemetry
    country_code: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)

    # Ad context & unit metadata
    placement: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    ad_unit_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Failure diagnostics (for FAILED_TO_LOAD / FAILED_TO_SHOW)
    error_code: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Additional contextual payload (e.g. bonus amounts, reward IDs)
    metadata_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )

    # Relationships
    user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[user_id])  # type: ignore # noqa: F821
    guest_session: Mapped[Optional["GuestSession"]] = relationship("GuestSession", foreign_keys=[guest_session_id])  # type: ignore # noqa: F821

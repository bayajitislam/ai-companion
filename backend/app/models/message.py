import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Message(Base):
    __tablename__ = "messages"

    __table_args__ = (
        Index("ix_messages_created_at", "created_at"),
        Index("ix_messages_conv_created", "conversation_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sender: Mapped[str] = mapped_column(String(50), nullable=False)  # "user", "assistant", "system"
    content: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Client Message Idempotency Key (for mobile retry protection)
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(255), index=True, nullable=True)

    # Server-Side Generation Correlation ID
    generation_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), index=True, nullable=True)

    # Granular AI Token, Provider & Cost Analytics
    tokens_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    provider: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    model_used: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    usage_source: Mapped[Optional[str]] = mapped_column(String(50), default="provider", nullable=True)  # "provider", "estimated"
    generation_status: Mapped[Optional[str]] = mapped_column(String(50), default="success", nullable=True)  # "success", "failed", "partial"
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    input_price_per_1m: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    output_price_per_1m: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    # Relationship
    conversation: Mapped["Conversation"] = relationship(  # type: ignore # noqa: F821
        "Conversation", back_populates="messages"
    )

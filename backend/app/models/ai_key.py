from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base_class import Base
from app.core.security import decrypt_secret, mask_api_key


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class AIKeyConfig(Base):
    """Dynamic AI Provider API Key and Custom Model configuration table.
    
    API keys are stored encrypted at rest with AES-256 Fernet encryption.
    """
    __tablename__ = "ai_key_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    provider: Mapped[str] = mapped_column(String(50), nullable=False, default="gemini")
    model_name: Mapped[str] = mapped_column(String(100), nullable=False, default="gemini-3.1-flash-lite")
    encrypted_api_key: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Optional custom pricing overrides per 1 Million Tokens ($ USD)
    input_price_per_1m: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    output_price_per_1m: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    @property
    def api_key(self) -> str:
        """Decrypt and return plain API key for backend AI generation service only."""
        return decrypt_secret(self.encrypted_api_key) or ""

    @property
    def api_key_masked(self) -> str:
        """Return masked key for safe admin dashboard presentation."""
        return mask_api_key(self.encrypted_api_key)

import secrets
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.types import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

JsonType = JSON().with_variant(JSONB, "postgresql")


def generate_source_secret() -> str:
    return secrets.token_urlsafe(24)


class TelegramSource(Base):
    __tablename__ = "telegram_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    source_secret: Mapped[str] = mapped_column(
        String(128), unique=True, index=True, nullable=False, default=generate_source_secret
    )
    bot_token_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    chat_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    chat_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    allowed_chat_ids: Mapped[list[str]] = mapped_column(JsonType, default=list, nullable=False)
    allow_unknown_chats: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    user = relationship("User", back_populates="telegram_sources")
    signals = relationship("Signal", back_populates="telegram_source")

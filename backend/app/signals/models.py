from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.types import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


JsonType = JSON().with_variant(JSONB, "postgresql")


class Signal(Base):
    __tablename__ = "signals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    telegram_source_id: Mapped[int] = mapped_column(
        ForeignKey("telegram_sources.id"), nullable=False, index=True
    )
    telegram_message_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    telegram_chat_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    raw_update: Mapped[dict] = mapped_column(JsonType, nullable=False)
    parsed_json: Mapped[dict | None] = mapped_column(JsonType, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    intent: Mapped[str | None] = mapped_column(String(32), nullable=True)
    symbol: Mapped[str | None] = mapped_column(String(32), nullable=True)
    side: Mapped[str | None] = mapped_column(String(8), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="received", nullable=False)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_edit: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    duplicate_key: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    webhook_received_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    parser_started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    parser_completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    validation_started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    validation_completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    order_request_created_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    execution_adapter_called_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    execution_response_received_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    total_internal_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    parser_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    validation_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    execution_adapter_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    user = relationship("User", back_populates="signals")
    telegram_source = relationship("TelegramSource", back_populates="signals")
    trades = relationship("Trade", back_populates="signal")
    logs = relationship("ExecutionLog", back_populates="signal", order_by="ExecutionLog.created_at")

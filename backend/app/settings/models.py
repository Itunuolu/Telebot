from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.types import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


JsonType = JSON().with_variant(JSONB, "postgresql")


class RiskSettings(Base):
    __tablename__ = "risk_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, nullable=False)
    copying_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    execution_mode: Mapped[str] = mapped_column(String(32), default="MOCK", nullable=False)
    risk_mode: Mapped[str] = mapped_column(String(32), default="FIXED_LOT", nullable=False)
    fixed_lot: Mapped[Decimal] = mapped_column(Numeric(12, 4), default=Decimal("0.01"))
    risk_percent: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True)
    max_daily_trades: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    max_open_trades: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    max_daily_loss: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    require_stop_loss: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    require_take_profit: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    min_confidence: Mapped[Decimal] = mapped_column(Numeric(4, 2), default=Decimal("0.75"))
    allowed_symbols: Mapped[list[str]] = mapped_column(JsonType, default=list, nullable=False)
    symbol_mappings: Mapped[dict] = mapped_column(JsonType, default=dict, nullable=False)
    slippage_points: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    allow_market_execution: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    allow_pending_orders: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    user = relationship("User", back_populates="risk_settings")


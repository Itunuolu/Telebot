from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    telegram_sources = relationship("TelegramSource", back_populates="user")
    risk_settings = relationship("RiskSettings", back_populates="user", uselist=False)
    trading_accounts = relationship("TradingAccount", back_populates="user")
    signals = relationship("Signal", back_populates="user")
    trades = relationship("Trade", back_populates="user")


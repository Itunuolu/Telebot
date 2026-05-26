from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class RiskSettingsRead(BaseModel):
    id: int
    copying_enabled: bool
    execution_mode: Literal["MOCK", "REAL_DISABLED"]
    risk_mode: Literal["FIXED_LOT", "RISK_PERCENT"]
    fixed_lot: Decimal
    risk_percent: Decimal | None = None
    max_daily_trades: int
    max_open_trades: int
    max_daily_loss: Decimal | None = None
    require_stop_loss: bool
    require_take_profit: bool
    min_confidence: Decimal
    allowed_symbols: list[str]
    symbol_mappings: dict[str, str]
    slippage_points: int
    allow_market_execution: bool
    allow_pending_orders: bool

    model_config = {"from_attributes": True}


class RiskSettingsUpdate(BaseModel):
    copying_enabled: bool | None = None
    execution_mode: Literal["MOCK", "REAL_DISABLED"] | None = None
    risk_mode: Literal["FIXED_LOT", "RISK_PERCENT"] | None = None
    fixed_lot: Decimal | None = Field(default=None, ge=0)
    risk_percent: Decimal | None = Field(default=None, ge=0)
    max_daily_trades: int | None = Field(default=None, ge=0)
    max_open_trades: int | None = Field(default=None, ge=0)
    max_daily_loss: Decimal | None = Field(default=None, ge=0)
    require_stop_loss: bool | None = None
    require_take_profit: bool | None = None
    min_confidence: Decimal | None = Field(default=None, ge=0, le=1)
    allowed_symbols: list[str] | None = None
    symbol_mappings: dict[str, str] | None = None
    slippage_points: int | None = Field(default=None, ge=0)
    allow_market_execution: bool | None = None
    allow_pending_orders: bool | None = None


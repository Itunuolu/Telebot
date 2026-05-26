from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel

from app.signals.schemas import ExecutionLogRead


class TradeRead(BaseModel):
    id: int
    signal_id: int | None
    trading_account_id: int
    symbol: str
    side: str | None
    entry_type: str | None
    entry_price: float | None
    stop_loss: float | None
    take_profit: list[float]
    lot_size: Decimal
    status: str
    execution_mode: str
    broker_order_id: str | None
    error_message: str | None
    opened_at: datetime | None
    closed_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TradeDetail(TradeRead):
    logs: list[ExecutionLogRead] = []


class MockModifyTradeRequest(BaseModel):
    stop_loss: float | None = None
    take_profit: list[float] | None = None


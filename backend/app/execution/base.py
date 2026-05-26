from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class OrderRequest(BaseModel):
    user_id: int
    trading_account_id: int
    signal_id: int
    symbol: str
    side: Literal["BUY", "SELL"]
    entry_type: Literal["market", "limit", "stop"]
    entry_price: float | None = None
    stop_loss: float
    take_profits: list[float]
    lot_size: Decimal
    slippage_points: int
    execution_mode: Literal["MOCK", "REAL"]


class CloseRequest(BaseModel):
    user_id: int
    trading_account_id: int
    trade_id: int
    broker_order_id: str | None = None
    close_percent: int | None = Field(default=None, ge=1, le=100)


class ModifyRequest(BaseModel):
    user_id: int
    trading_account_id: int
    trade_id: int
    broker_order_id: str | None = None
    stop_loss: float | None = None
    take_profits: list[float] | None = None


class ExecutionResult(BaseModel):
    success: bool
    broker_order_id: str | None = None
    status: Literal["open", "pending", "failed", "rejected", "closed"]
    message: str
    raw_response: dict


class AccountInfo(BaseModel):
    account_id: int | str
    balance: Decimal
    currency: str
    provider: str


class Position(BaseModel):
    broker_order_id: str
    symbol: str
    side: Literal["BUY", "SELL"]
    lot_size: Decimal
    entry_price: float | None = None
    stop_loss: float | None = None
    take_profits: list[float] = Field(default_factory=list)


class ExecutionAdapter(ABC):
    @abstractmethod
    async def place_order(self, order_request: OrderRequest) -> ExecutionResult:
        raise NotImplementedError

    @abstractmethod
    async def close_order(self, close_request: CloseRequest) -> ExecutionResult:
        raise NotImplementedError

    @abstractmethod
    async def modify_order(self, modify_request: ModifyRequest) -> ExecutionResult:
        raise NotImplementedError

    @abstractmethod
    async def get_account_info(self, account_id: int | str) -> AccountInfo:
        raise NotImplementedError

    @abstractmethod
    async def get_open_positions(self, account_id: int | str) -> list[Position]:
        raise NotImplementedError


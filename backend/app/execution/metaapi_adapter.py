from decimal import Decimal

from app.core.config import settings
from app.execution.base import (
    AccountInfo,
    CloseRequest,
    ExecutionAdapter,
    ExecutionResult,
    ModifyRequest,
    OrderRequest,
    Position,
)


class RealExecutionDisabledError(RuntimeError):
    pass


class MetaApiExecutionAdapter(ExecutionAdapter):
    """Guarded skeleton for a future MetaApi MT4/MT5 adapter."""

    def __init__(self) -> None:
        self.token = settings.metaapi_token
        if not settings.enable_real_execution:
            raise RealExecutionDisabledError(
                "Real execution is disabled. Set ENABLE_REAL_EXECUTION=true only after completing broker safety review."
            )
        if not self.token:
            raise RealExecutionDisabledError("METAAPI_TOKEN is required for real execution")

    async def place_order(self, order_request: OrderRequest) -> ExecutionResult:
        # TODO: connect MetaApi account, map Symbol/volume, then place market or pending order.
        # TODO: enforce broker-specific filling mode, contract size, min/max volume, and precision.
        raise NotImplementedError("MetaApi order placement is intentionally not implemented in the MVP")

    async def close_order(self, close_request: CloseRequest) -> ExecutionResult:
        # TODO: resolve broker position/order and submit close by ticket/position id.
        raise NotImplementedError("MetaApi close is intentionally not implemented in the MVP")

    async def modify_order(self, modify_request: ModifyRequest) -> ExecutionResult:
        # TODO: call MetaApi modify position/order for SL/TP changes.
        raise NotImplementedError("MetaApi modify is intentionally not implemented in the MVP")

    async def get_account_info(self, account_id: int | str) -> AccountInfo:
        # TODO: fetch account equity/balance/currency from MetaApi.
        return AccountInfo(account_id=account_id, balance=Decimal("0"), currency="USD", provider="METAAPI")

    async def get_open_positions(self, account_id: int | str) -> list[Position]:
        # TODO: fetch open positions from MetaApi.
        return []


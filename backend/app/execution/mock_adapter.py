import uuid
from decimal import Decimal

from app.execution.base import (
    AccountInfo,
    CloseRequest,
    ExecutionAdapter,
    ExecutionResult,
    ModifyRequest,
    OrderRequest,
    Position,
)


class MockExecutionAdapter(ExecutionAdapter):
    async def place_order(self, order_request: OrderRequest) -> ExecutionResult:
        if order_request.lot_size <= 0:
            return ExecutionResult(
                success=False,
                broker_order_id=None,
                status="rejected",
                message="Mock adapter rejected non-positive lot size",
                raw_response={"adapter": "mock", "reason": "invalid_lot_size"},
            )
        if not order_request.symbol or order_request.side not in {"BUY", "SELL"}:
            return ExecutionResult(
                success=False,
                broker_order_id=None,
                status="rejected",
                message="Mock adapter rejected invalid order payload",
                raw_response={"adapter": "mock", "reason": "invalid_payload"},
            )

        broker_order_id = f"MOCK-{uuid.uuid4().hex[:12].upper()}"
        status = "open" if order_request.entry_type == "market" else "pending"
        return ExecutionResult(
            success=True,
            broker_order_id=broker_order_id,
            status=status,
            message="Mock order accepted",
            raw_response={
                "adapter": "mock",
                "broker_order_id": broker_order_id,
                "status": status,
                "request": order_request.model_dump(mode="json"),
            },
        )

    async def close_order(self, close_request: CloseRequest) -> ExecutionResult:
        return ExecutionResult(
            success=True,
            broker_order_id=close_request.broker_order_id,
            status="closed",
            message="Mock order closed",
            raw_response={"adapter": "mock", "request": close_request.model_dump(mode="json")},
        )

    async def modify_order(self, modify_request: ModifyRequest) -> ExecutionResult:
        return ExecutionResult(
            success=True,
            broker_order_id=modify_request.broker_order_id,
            status="open",
            message="Mock order modified",
            raw_response={"adapter": "mock", "request": modify_request.model_dump(mode="json")},
        )

    async def get_account_info(self, account_id: int | str) -> AccountInfo:
        return AccountInfo(account_id=account_id, balance=Decimal("10000.00"), currency="USD", provider="MOCK")

    async def get_open_positions(self, account_id: int | str) -> list[Position]:
        return []


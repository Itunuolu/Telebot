import asyncio
import threading
from datetime import datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.config import settings as app_settings
from app.execution.base import CloseRequest, ExecutionAdapter, ModifyRequest, OrderRequest
from app.execution.metaapi_adapter import MetaApiExecutionAdapter
from app.execution.mock_adapter import MockExecutionAdapter
from app.logs.service import add_execution_log
from app.parser.signal_parser import ParsedSignal, parse_signal
from app.risk.engine import calculate_lot_size, validate_signal
from app.settings.service import get_or_create_risk_settings
from app.signals.models import Signal
from app.signals.service import build_duplicate_key, claim_signal_idempotency, find_duplicate_signal
from app.trades.models import Trade
from app.trades.service import get_latest_open_trade, mark_trade_closed
from app.trading_accounts.service import get_active_trading_account


def _latency_ms(start: datetime | None, end: datetime | None) -> float | None:
    if start is None or end is None:
        return None
    return max((end - start).total_seconds() * 1000, 0)


def update_latency_metrics(signal: Signal, final_at: datetime | None = None) -> None:
    final = final_at or signal.execution_response_received_at or datetime.utcnow()
    signal.total_internal_latency_ms = _latency_ms(signal.webhook_received_at or signal.created_at, final)
    signal.parser_latency_ms = _latency_ms(signal.parser_started_at, signal.parser_completed_at)
    signal.validation_latency_ms = _latency_ms(
        signal.validation_started_at, signal.validation_completed_at
    )
    signal.execution_adapter_latency_ms = _latency_ms(
        signal.execution_adapter_called_at, signal.execution_response_received_at
    )


def run_async(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    result = []
    error = []

    def runner():
        try:
            result.append(asyncio.run(coro))
        except Exception as exc:  # pragma: no cover - defensive bridge
            error.append(exc)

    thread = threading.Thread(target=runner)
    thread.start()
    thread.join()
    if error:
        raise error[0]
    return result[0]


def get_execution_adapter(execution_mode: str) -> ExecutionAdapter:
    if execution_mode == "MOCK":
        return MockExecutionAdapter()
    if execution_mode == "REAL_DISABLED":
        raise RuntimeError("Real execution is disabled for this account")
    if not app_settings.enable_real_execution:
        raise RuntimeError("Real execution is disabled by feature flag")
    return MetaApiExecutionAdapter()


def reject_signal(db: Session, signal: Signal, reason: str) -> None:
    signal.status = "rejected"
    signal.rejection_reason = reason
    add_execution_log(
        db,
        user_id=signal.user_id,
        signal_id=signal.id,
        step="signal_rejected",
        status="rejected",
        message=reason,
    )


def require_manual_review(db: Session, signal: Signal, reason: str) -> None:
    signal.status = "requires_manual_review"
    signal.rejection_reason = reason
    add_execution_log(
        db,
        user_id=signal.user_id,
        signal_id=signal.id,
        step="manual_review_required",
        status="requires_manual_review",
        message=reason,
    )


def process_signal(db: Session, signal_id: int) -> Signal:
    signal = db.get(Signal, signal_id)
    if signal is None:
        raise ValueError(f"Signal {signal_id} not found")

    risk_settings = get_or_create_risk_settings(db, signal.user_id)
    account = get_active_trading_account(db, signal.user_id)

    signal.parser_started_at = datetime.utcnow()
    parsed = parse_signal(signal.raw_text, risk_settings.symbol_mappings)
    signal.parser_completed_at = datetime.utcnow()
    signal.parsed_json = parsed.model_dump(mode="json")
    signal.confidence = parsed.confidence
    signal.intent = parsed.intent
    signal.symbol = parsed.symbol
    signal.side = parsed.side
    signal.status = "parsed"
    signal.duplicate_key = build_duplicate_key(
        user_id=signal.user_id,
        telegram_chat_id=signal.telegram_chat_id,
        telegram_message_id=signal.telegram_message_id,
        raw_text=signal.raw_text,
    )
    add_execution_log(
        db,
        user_id=signal.user_id,
        signal_id=signal.id,
        step="signal_parsed",
        status="success",
        message="Signal parsed",
        metadata={"parsed": signal.parsed_json},
    )
    db.flush()

    redis_claimed = claim_signal_idempotency(signal)
    duplicate = None if not redis_claimed else find_duplicate_signal(db, signal)
    if not redis_claimed:
        duplicate_reason = "Duplicate detected by Redis idempotency"
    else:
        duplicate_reason = f"Duplicate of signal {duplicate.id}" if duplicate else None
    if duplicate:
        add_execution_log(
            db,
            user_id=signal.user_id,
            signal_id=signal.id,
            step="duplicate_detected",
            status="rejected",
            message=duplicate_reason or "Duplicate signal detected",
        )
    elif not redis_claimed:
        add_execution_log(
            db,
            user_id=signal.user_id,
            signal_id=signal.id,
            step="duplicate_detected",
            status="rejected",
            message=duplicate_reason,
        )

    if signal.is_edit and parsed.intent != "modify_trade":
        require_manual_review(db, signal, "edited_signal_requires_manual_review")
        update_latency_metrics(signal)
        db.commit()
        db.refresh(signal)
        return signal

    signal.validation_started_at = datetime.utcnow()
    validation = validate_signal(
        db=db,
        user_id=signal.user_id,
        parsed=parsed,
        risk_settings=risk_settings,
        account=account,
        is_duplicate=(duplicate is not None or not redis_claimed),
    )
    signal.validation_completed_at = datetime.utcnow()
    if not validation.accepted:
        reject_signal(db, signal, validation.reason or "validation_failed")
        update_latency_metrics(signal)
        db.commit()
        db.refresh(signal)
        return signal

    add_execution_log(
        db,
        user_id=signal.user_id,
        signal_id=signal.id,
        step="risk_validated",
        status="success",
        message="Signal passed validation",
    )

    try:
        if parsed.intent == "open_trade":
            _execute_open_trade(db, signal, parsed, risk_settings, account)
        elif parsed.intent == "close_trade":
            _execute_close_trade(db, signal, parsed, risk_settings, account)
        elif parsed.intent == "modify_trade":
            _execute_modify_trade(db, signal, parsed, risk_settings, account)
    except Exception as exc:
        signal.status = "failed"
        signal.rejection_reason = str(exc)
        signal.execution_response_received_at = datetime.utcnow()
        update_latency_metrics(signal)
        add_execution_log(
            db,
            user_id=signal.user_id,
            signal_id=signal.id,
            step="order_failed",
            status="failed",
            message=str(exc),
        )

    update_latency_metrics(signal)
    db.commit()
    db.refresh(signal)
    return signal


def _entry_type(parsed: ParsedSignal) -> str:
    return parsed.entry_type or "market"


def _execute_open_trade(db: Session, signal: Signal, parsed: ParsedSignal, risk_settings, account) -> None:
    lot_result = calculate_lot_size(parsed, risk_settings, account)
    if not lot_result.accepted or lot_result.lot_size is None:
        reject_signal(db, signal, lot_result.reason or "lot_size_calculation_failed")
        return

    order_request = OrderRequest(
        user_id=signal.user_id,
        trading_account_id=account.id,
        signal_id=signal.id,
        symbol=parsed.symbol or "",
        side=parsed.side or "BUY",
        entry_type=_entry_type(parsed),
        entry_price=parsed.entry_price,
        stop_loss=parsed.stop_loss or 0,
        take_profits=parsed.take_profits,
        lot_size=lot_result.lot_size,
        slippage_points=risk_settings.slippage_points,
        execution_mode="MOCK" if risk_settings.execution_mode == "MOCK" else "REAL",
    )
    signal.order_request_created_at = datetime.utcnow()
    add_execution_log(
        db,
        user_id=signal.user_id,
        signal_id=signal.id,
        step="order_request_created",
        status="success",
        message="Order request created",
        metadata=order_request.model_dump(mode="json"),
    )

    trade = Trade(
        user_id=signal.user_id,
        signal_id=signal.id,
        trading_account_id=account.id,
        symbol=order_request.symbol,
        side=order_request.side,
        entry_type=order_request.entry_type,
        entry_price=order_request.entry_price,
        stop_loss=order_request.stop_loss,
        take_profit=order_request.take_profits,
        lot_size=Decimal(order_request.lot_size),
        status="pending",
        execution_mode=order_request.execution_mode,
    )
    db.add(trade)
    db.flush()

    adapter = get_execution_adapter(risk_settings.execution_mode)
    add_execution_log(
        db,
        user_id=signal.user_id,
        signal_id=signal.id,
        trade_id=trade.id,
        step="order_sent",
        status="pending",
        message="Order sent to execution adapter",
    )
    signal.execution_adapter_called_at = datetime.utcnow()
    result = run_async(adapter.place_order(order_request))
    signal.execution_response_received_at = datetime.utcnow()
    trade.broker_order_id = result.broker_order_id
    trade.status = result.status if result.success else "failed"
    trade.error_message = None if result.success else result.message
    if result.success and result.status == "open":
        trade.opened_at = datetime.utcnow()
    signal.status = "executed" if result.success else "failed"
    if not result.success:
        signal.rejection_reason = result.message

    add_execution_log(
        db,
        user_id=signal.user_id,
        signal_id=signal.id,
        trade_id=trade.id,
        step="order_success" if result.success else "order_failed",
        status="success" if result.success else "failed",
        message=result.message,
        metadata=result.raw_response,
    )


def _execute_close_trade(db: Session, signal: Signal, parsed: ParsedSignal, risk_settings, account) -> None:
    trade = get_latest_open_trade(db, signal.user_id, parsed.symbol)
    if not trade:
        reject_signal(db, signal, "open_trade_not_found_for_close")
        return
    adapter = get_execution_adapter(risk_settings.execution_mode)
    request = CloseRequest(
        user_id=signal.user_id,
        trading_account_id=account.id,
        trade_id=trade.id,
        broker_order_id=trade.broker_order_id,
        close_percent=parsed.modification.get("close_percent"),
    )
    signal.order_request_created_at = datetime.utcnow()
    add_execution_log(
        db,
        user_id=signal.user_id,
        signal_id=signal.id,
        trade_id=trade.id,
        step="order_sent",
        status="pending",
        message="Close request sent to execution adapter",
        metadata=request.model_dump(mode="json"),
    )
    signal.execution_adapter_called_at = datetime.utcnow()
    result = run_async(adapter.close_order(request))
    signal.execution_response_received_at = datetime.utcnow()
    if result.success:
        mark_trade_closed(trade)
        signal.status = "executed"
    else:
        signal.status = "failed"
        trade.error_message = result.message
    add_execution_log(
        db,
        user_id=signal.user_id,
        signal_id=signal.id,
        trade_id=trade.id,
        step="order_success" if result.success else "order_failed",
        status="success" if result.success else "failed",
        message=result.message,
        metadata=result.raw_response,
    )


def _execute_modify_trade(db: Session, signal: Signal, parsed: ParsedSignal, risk_settings, account) -> None:
    trade = get_latest_open_trade(db, signal.user_id, parsed.symbol)
    if not trade:
        reject_signal(db, signal, "open_trade_not_found_for_modify")
        return
    new_stop = trade.entry_price if parsed.modification.get("move_sl_to_be") else parsed.stop_loss
    request = ModifyRequest(
        user_id=signal.user_id,
        trading_account_id=account.id,
        trade_id=trade.id,
        broker_order_id=trade.broker_order_id,
        stop_loss=new_stop,
        take_profits=parsed.take_profits or None,
    )
    signal.order_request_created_at = datetime.utcnow()
    adapter = get_execution_adapter(risk_settings.execution_mode)
    add_execution_log(
        db,
        user_id=signal.user_id,
        signal_id=signal.id,
        trade_id=trade.id,
        step="order_sent",
        status="pending",
        message="Modify request sent to execution adapter",
        metadata=request.model_dump(mode="json"),
    )
    signal.execution_adapter_called_at = datetime.utcnow()
    result = run_async(adapter.modify_order(request))
    signal.execution_response_received_at = datetime.utcnow()
    if result.success:
        if new_stop is not None:
            trade.stop_loss = new_stop
        if parsed.take_profits:
            trade.take_profit = parsed.take_profits
        signal.status = "executed"
    else:
        signal.status = "failed"
        trade.error_message = result.message
    add_execution_log(
        db,
        user_id=signal.user_id,
        signal_id=signal.id,
        trade_id=trade.id,
        step="order_success" if result.success else "order_failed",
        status="success" if result.success else "failed",
        message=result.message,
        metadata=result.raw_response,
    )

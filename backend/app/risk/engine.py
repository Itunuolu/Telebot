from datetime import datetime, time
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings as app_settings
from app.parser.signal_parser import ParsedSignal
from app.risk.schemas import LotSizeResult, RiskValidationResult
from app.settings.models import RiskSettings
from app.trades.models import Trade
from app.trading_accounts.models import TradingAccount


PIP_VALUE_PER_LOT = {
    "XAUUSD": Decimal("10"),
    "GOLD": Decimal("10"),
    "EURUSD": Decimal("10"),
    "GBPUSD": Decimal("10"),
    "BTCUSD": Decimal("1"),
    "NAS100": Decimal("1"),
    "US30": Decimal("1"),
}


def _today_start() -> datetime:
    return datetime.combine(datetime.utcnow().date(), time.min)


def count_daily_trades(db: Session, user_id: int) -> int:
    return (
        db.query(func.count(Trade.id))
        .filter(Trade.user_id == user_id, Trade.created_at >= _today_start())
        .scalar()
        or 0
    )


def count_open_trades(db: Session, user_id: int) -> int:
    return (
        db.query(func.count(Trade.id))
        .filter(Trade.user_id == user_id, Trade.status.in_(["open", "pending"]))
        .scalar()
        or 0
    )


def current_daily_loss(db: Session, user_id: int) -> Decimal:
    # MVP trades do not track realized PnL yet, so daily loss is zero until broker/PnL sync lands.
    return Decimal("0")


def calculate_lot_size(
    parsed: ParsedSignal, risk_settings: RiskSettings, account: TradingAccount
) -> LotSizeResult:
    if risk_settings.risk_mode == "FIXED_LOT":
        if risk_settings.fixed_lot <= 0:
            return LotSizeResult(accepted=False, reason="fixed_lot_must_be_positive")
        return LotSizeResult(accepted=True, lot_size=Decimal(risk_settings.fixed_lot))

    if risk_settings.risk_mode == "RISK_PERCENT":
        if not risk_settings.risk_percent or risk_settings.risk_percent <= 0:
            return LotSizeResult(accepted=False, reason="risk_percent_required")
        if account.balance is None:
            return LotSizeResult(accepted=False, reason="account_balance_required")
        if parsed.entry_price is None or parsed.stop_loss is None:
            return LotSizeResult(
                accepted=False,
                reason="entry_price_and_stop_loss_required_for_risk_percent",
            )
        pip_value = PIP_VALUE_PER_LOT.get(parsed.symbol or "")
        if pip_value is None:
            return LotSizeResult(accepted=False, reason="pip_value_unknown_for_symbol")
        stop_distance = abs(Decimal(str(parsed.entry_price)) - Decimal(str(parsed.stop_loss)))
        if stop_distance <= 0:
            return LotSizeResult(accepted=False, reason="invalid_stop_distance")

        # TODO: replace with broker contract-size and tick-value metadata per venue.
        risk_amount = Decimal(account.balance) * (Decimal(risk_settings.risk_percent) / Decimal("100"))
        lot_size = risk_amount / (stop_distance * pip_value)
        return LotSizeResult(accepted=True, lot_size=lot_size.quantize(Decimal("0.01")))

    return LotSizeResult(accepted=False, reason="unsupported_risk_mode")


def validate_signal(
    *,
    db: Session,
    user_id: int,
    parsed: ParsedSignal,
    risk_settings: RiskSettings | None,
    account: TradingAccount | None,
    is_duplicate: bool,
) -> RiskValidationResult:
    if risk_settings is None:
        return RiskValidationResult(accepted=False, reason="risk_settings_missing")
    if not risk_settings.copying_enabled:
        return RiskValidationResult(accepted=False, reason="copying_disabled")
    if is_duplicate:
        return RiskValidationResult(accepted=False, reason="duplicate_signal")
    if parsed.intent not in {"open_trade", "close_trade", "modify_trade"}:
        return RiskValidationResult(accepted=False, reason=parsed.rejection_reason or "unsupported_intent")
    if parsed.symbol is None:
        return RiskValidationResult(accepted=False, reason="symbol_missing")
    if parsed.symbol not in (risk_settings.allowed_symbols or []):
        return RiskValidationResult(accepted=False, reason="symbol_not_allowed")
    if parsed.confidence < float(risk_settings.min_confidence):
        return RiskValidationResult(accepted=False, reason="confidence_below_minimum")
    if account is None or account.status != "active":
        return RiskValidationResult(accepted=False, reason="active_trading_account_missing")
    if risk_settings.execution_mode == "REAL_DISABLED":
        return RiskValidationResult(accepted=False, reason="real_execution_disabled")
    if risk_settings.execution_mode != "MOCK" and not app_settings.enable_real_execution:
        return RiskValidationResult(accepted=False, reason="real_execution_disabled")

    if parsed.intent == "open_trade":
        if parsed.side is None:
            return RiskValidationResult(accepted=False, reason="side_missing")
        if parsed.entry_type == "market" and not risk_settings.allow_market_execution:
            return RiskValidationResult(accepted=False, reason="market_execution_disabled")
        if parsed.entry_type in {"limit", "stop"} and not risk_settings.allow_pending_orders:
            return RiskValidationResult(accepted=False, reason="pending_orders_disabled")
        if risk_settings.require_stop_loss and parsed.stop_loss is None:
            return RiskValidationResult(accepted=False, reason="stop_loss_required")
        if risk_settings.require_take_profit and not parsed.take_profits:
            return RiskValidationResult(accepted=False, reason="take_profit_required")
        if count_daily_trades(db, user_id) >= risk_settings.max_daily_trades:
            return RiskValidationResult(accepted=False, reason="max_daily_trades_exceeded")
        if count_open_trades(db, user_id) >= risk_settings.max_open_trades:
            return RiskValidationResult(accepted=False, reason="max_open_trades_exceeded")
        if risk_settings.max_daily_loss is not None and current_daily_loss(db, user_id) >= Decimal(
            risk_settings.max_daily_loss
        ):
            return RiskValidationResult(accepted=False, reason="max_daily_loss_exceeded")

    return RiskValidationResult(accepted=True)

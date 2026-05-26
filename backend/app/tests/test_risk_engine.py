from decimal import Decimal

from app.parser.signal_parser import parse_signal
from app.risk.engine import validate_signal
from app.settings.models import RiskSettings
from app.trading_accounts.models import TradingAccount


def make_settings(**overrides):
    values = {
        "user_id": 1,
        "copying_enabled": True,
        "execution_mode": "MOCK",
        "risk_mode": "FIXED_LOT",
        "fixed_lot": Decimal("0.01"),
        "risk_percent": Decimal("1"),
        "max_daily_trades": 5,
        "max_open_trades": 3,
        "max_daily_loss": None,
        "require_stop_loss": True,
        "require_take_profit": True,
        "min_confidence": Decimal("0.75"),
        "allowed_symbols": ["XAUUSD", "EURUSD", "GBPUSD", "BTCUSD", "NAS100", "US30"],
        "symbol_mappings": {"GOLD": "XAUUSD"},
        "slippage_points": 20,
        "allow_market_execution": True,
        "allow_pending_orders": True,
    }
    values.update(overrides)
    return RiskSettings(**values)


def make_account():
    return TradingAccount(
        user_id=1,
        provider="MOCK",
        name="Mock",
        account_ref="mock",
        status="active",
        balance=Decimal("10000"),
        currency="USD",
    )


def test_risk_rejects_missing_sl_when_required(db_session):
    parsed = parse_signal(
        """BUY XAUUSD
TP 2360"""
    )
    result = validate_signal(
        db=db_session,
        user_id=1,
        parsed=parsed,
        risk_settings=make_settings(),
        account=make_account(),
        is_duplicate=False,
    )

    assert not result.accepted
    assert result.reason == "stop_loss_required"


def test_copying_disabled_rejects_signal(db_session):
    parsed = parse_signal(
        """BUY XAUUSD
SL 2340
TP 2360"""
    )
    result = validate_signal(
        db=db_session,
        user_id=1,
        parsed=parsed,
        risk_settings=make_settings(copying_enabled=False),
        account=make_account(),
        is_duplicate=False,
    )

    assert not result.accepted
    assert result.reason == "copying_disabled"


def test_low_confidence_rejects_signal(db_session):
    parsed = parse_signal(
        """SELL GOLD NOW
SL 2380
TP 2350""",
        {"GOLD": "XAUUSD"},
    )
    result = validate_signal(
        db=db_session,
        user_id=1,
        parsed=parsed,
        risk_settings=make_settings(min_confidence=Decimal("0.99")),
        account=make_account(),
        is_duplicate=False,
    )

    assert not result.accepted
    assert result.reason == "confidence_below_minimum"

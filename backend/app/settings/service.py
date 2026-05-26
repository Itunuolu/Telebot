from decimal import Decimal
import json
import logging

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings as app_settings
from app.settings.models import RiskSettings
from app.trading_accounts.models import TradingAccount


logger = logging.getLogger(__name__)
DEFAULT_ALLOWED_SYMBOLS = ["XAUUSD", "EURUSD", "GBPUSD", "BTCUSD", "NAS100", "US30"]
DEFAULT_SYMBOL_MAPPINGS = {"GOLD": "XAUUSD", "NASDAQ": "NAS100", "DOW": "US30"}


def create_default_risk_settings(db: Session, user_id: int) -> RiskSettings:
    settings = RiskSettings(
        user_id=user_id,
        copying_enabled=False,
        execution_mode="MOCK",
        risk_mode="FIXED_LOT",
        fixed_lot=Decimal("0.01"),
        risk_percent=Decimal("1.00"),
        max_daily_trades=5,
        max_open_trades=3,
        max_daily_loss=None,
        require_stop_loss=True,
        require_take_profit=True,
        min_confidence=Decimal("0.75"),
        allowed_symbols=DEFAULT_ALLOWED_SYMBOLS,
        symbol_mappings=DEFAULT_SYMBOL_MAPPINGS,
        slippage_points=20,
        allow_market_execution=True,
        allow_pending_orders=True,
    )
    db.add(settings)
    return settings


def get_or_create_risk_settings(db: Session, user_id: int) -> RiskSettings:
    settings = db.query(RiskSettings).filter(RiskSettings.user_id == user_id).first()
    if settings:
        return settings
    settings = create_default_risk_settings(db, user_id)
    db.commit()
    db.refresh(settings)
    return settings


def update_risk_settings(db: Session, user_id: int, values: dict) -> RiskSettings:
    settings = get_or_create_risk_settings(db, user_id)
    for key, value in values.items():
        if value is not None:
            setattr(settings, key, value)
    db.commit()
    db.refresh(settings)
    publish_risk_settings_invalidation(user_id)
    sync_risk_settings_to_execution_engine(db, settings)
    return settings


def publish_risk_settings_invalidation(user_id: int) -> None:
    try:
        import redis

        client = redis.Redis.from_url(app_settings.redis_url)
        client.publish(
            "signalflow:risk-settings:invalidate",
            json.dumps({"user_id": str(user_id), "event": "risk_settings_updated"}),
        )
    except Exception as exc:
        logger.info("Risk settings cache invalidation publish skipped: %s", exc)


def sync_risk_settings_to_execution_engine(db: Session, risk_settings: RiskSettings) -> None:
    if not app_settings.enable_hot_path_execution:
        return
    account = (
        db.query(TradingAccount)
        .filter(
            TradingAccount.user_id == risk_settings.user_id,
            TradingAccount.status == "active",
        )
        .order_by(TradingAccount.id.desc())
        .first()
    )
    payload = {
        "user_id": str(risk_settings.user_id),
        "copying_enabled": risk_settings.copying_enabled,
        "execution_mode": risk_settings.execution_mode,
        "risk_mode": risk_settings.risk_mode,
        "fixed_lot": float(risk_settings.fixed_lot or 0),
        "require_stop_loss": risk_settings.require_stop_loss,
        "require_take_profit": risk_settings.require_take_profit,
        "min_confidence": float(risk_settings.min_confidence or 0),
        "allowed_symbols": {symbol: True for symbol in (risk_settings.allowed_symbols or [])},
        "symbol_mappings": risk_settings.symbol_mappings or {},
        "slippage_points": risk_settings.slippage_points,
        "allow_market_execution": risk_settings.allow_market_execution,
        "allow_pending_orders": risk_settings.allow_pending_orders,
        "trading_account_id": str(account.id if account else "mock-primary"),
    }
    try:
        with httpx.Client(timeout=0.5) as client:
            client.put(
                f"{app_settings.execution_engine_url.rstrip('/')}/cache/risk/{risk_settings.user_id}",
                json=payload,
            )
    except Exception as exc:
        logger.info("Risk settings cache sync skipped: %s", exc)

from datetime import datetime, time

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.settings.service import get_or_create_risk_settings
from app.signals.models import Signal
from app.trades.models import Trade


def _today_start() -> datetime:
    return datetime.combine(datetime.utcnow().date(), time.min)


def _percentile(values: list[float], percentile: float) -> float | None:
    if not values:
        return None
    sorted_values = sorted(values)
    if len(sorted_values) == 1:
        return round(sorted_values[0], 3)
    rank = (len(sorted_values) - 1) * percentile
    lower = int(rank)
    upper = min(lower + 1, len(sorted_values) - 1)
    weight = rank - lower
    value = sorted_values[lower] + (sorted_values[upper] - sorted_values[lower]) * weight
    return round(value, 3)


def build_dashboard_summary(db: Session, user_id: int) -> dict:
    settings = get_or_create_risk_settings(db, user_id)
    total_signals = db.query(func.count(Signal.id)).filter(Signal.user_id == user_id).scalar() or 0
    rejected_signals = (
        db.query(func.count(Signal.id))
        .filter(Signal.user_id == user_id, Signal.status == "rejected")
        .scalar()
        or 0
    )
    valid_signals = (
        db.query(func.count(Signal.id))
        .filter(Signal.user_id == user_id, Signal.status.in_(["valid", "executed"]))
        .scalar()
        or 0
    )
    copied_trades = (
        db.query(func.count(Trade.id))
        .filter(Trade.user_id == user_id, Trade.status.in_(["open", "pending", "closed"]))
        .scalar()
        or 0
    )
    failed_executions = (
        db.query(func.count(Trade.id))
        .filter(Trade.user_id == user_id, Trade.status.in_(["failed", "rejected"]))
        .scalar()
        or 0
    )
    duplicate_signals = (
        db.query(func.count(Signal.id))
        .filter(
            Signal.user_id == user_id,
            (Signal.rejection_reason == "duplicate_signal") | (Signal.status == "duplicate"),
        )
        .scalar()
        or 0
    )
    today_signals = (
        db.query(Signal)
        .filter(
            Signal.user_id == user_id,
            Signal.created_at >= _today_start(),
            Signal.total_internal_latency_ms.isnot(None),
        )
        .all()
    )
    latencies = [
        signal.total_internal_latency_ms
        for signal in today_signals
        if signal.total_internal_latency_ms is not None
    ]
    slowest_signal_today = None
    if today_signals:
        slowest_signal_today = max(
            today_signals,
            key=lambda signal: signal.total_internal_latency_ms or 0,
        )
    latest_signals = (
        db.query(Signal)
        .filter(Signal.user_id == user_id)
        .order_by(Signal.created_at.desc())
        .limit(5)
        .all()
    )
    latest_trades = (
        db.query(Trade)
        .filter(Trade.user_id == user_id)
        .order_by(Trade.created_at.desc())
        .limit(5)
        .all()
    )
    return {
        "total_signals": total_signals,
        "valid_signals": valid_signals,
        "rejected_signals": rejected_signals,
        "copied_trades": copied_trades,
        "failed_executions": failed_executions,
        "duplicate_signals": duplicate_signals,
        "p50_internal_latency_ms": _percentile(latencies, 0.50),
        "p95_internal_latency_ms": _percentile(latencies, 0.95),
        "p99_internal_latency_ms": _percentile(latencies, 0.99),
        "slowest_signal_today": slowest_signal_today,
        "copying_enabled": settings.copying_enabled,
        "execution_mode": settings.execution_mode,
        "latest_signals": latest_signals,
        "latest_trades": latest_trades,
    }

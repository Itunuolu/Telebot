from fastapi import APIRouter, Depends, Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.signals.models import Signal
from app.trades.models import Trade


router = APIRouter(tags=["observability"])


@router.get("/metrics", include_in_schema=False)
def metrics(db: Session = Depends(get_db)) -> Response:
    total_signals = db.query(func.count(Signal.id)).scalar() or 0
    rejected_signals = (
        db.query(func.count(Signal.id)).filter(Signal.status == "rejected").scalar() or 0
    )
    duplicate_signals = (
        db.query(func.count(Signal.id))
        .filter((Signal.status == "duplicate") | (Signal.rejection_reason == "duplicate_signal"))
        .scalar()
        or 0
    )
    manual_review_signals = (
        db.query(func.count(Signal.id)).filter(Signal.status == "requires_manual_review").scalar()
        or 0
    )
    failed_trades = db.query(func.count(Trade.id)).filter(Trade.status == "failed").scalar() or 0
    copied_trades = db.query(func.count(Trade.id)).scalar() or 0

    body = "\n".join(
        [
            "# HELP signalflow_signals_total Total ingested signals.",
            "# TYPE signalflow_signals_total gauge",
            f"signalflow_signals_total {total_signals}",
            "# HELP signalflow_signals_rejected_total Total rejected signals.",
            "# TYPE signalflow_signals_rejected_total gauge",
            f"signalflow_signals_rejected_total {rejected_signals}",
            "# HELP signalflow_signals_duplicate_total Total duplicate signals.",
            "# TYPE signalflow_signals_duplicate_total gauge",
            f"signalflow_signals_duplicate_total {duplicate_signals}",
            "# HELP signalflow_signals_manual_review_total Total signals requiring manual review.",
            "# TYPE signalflow_signals_manual_review_total gauge",
            f"signalflow_signals_manual_review_total {manual_review_signals}",
            "# HELP signalflow_trades_total Total copied trades.",
            "# TYPE signalflow_trades_total gauge",
            f"signalflow_trades_total {copied_trades}",
            "# HELP signalflow_trades_failed_total Total failed trades.",
            "# TYPE signalflow_trades_failed_total gauge",
            f"signalflow_trades_failed_total {failed_trades}",
            "",
        ]
    )
    return Response(content=body, media_type="text/plain; version=0.0.4")

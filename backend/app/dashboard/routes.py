from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.dashboard.service import build_dashboard_summary
from app.signals.schemas import SignalRead
from app.trades.schemas import TradeRead
from app.users.models import User


class DashboardSummary(BaseModel):
    total_signals: int
    valid_signals: int
    rejected_signals: int
    copied_trades: int
    failed_executions: int
    duplicate_signals: int
    p50_internal_latency_ms: float | None = None
    p95_internal_latency_ms: float | None = None
    p99_internal_latency_ms: float | None = None
    slowest_signal_today: SignalRead | None = None
    copying_enabled: bool
    execution_mode: str
    latest_signals: list[SignalRead]
    latest_trades: list[TradeRead]


router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def dashboard_summary(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return build_dashboard_summary(db, current_user.id)

from sqlalchemy.orm import Session

from app.logs.models import ExecutionLog


def add_execution_log(
    db: Session,
    *,
    user_id: int,
    step: str,
    status: str,
    message: str,
    signal_id: int | None = None,
    trade_id: int | None = None,
    metadata: dict | None = None,
    latency_ms: float | None = None,
) -> ExecutionLog:
    log = ExecutionLog(
        user_id=user_id,
        signal_id=signal_id,
        trade_id=trade_id,
        step=step,
        status=status,
        message=message,
        meta=metadata or {},
        latency_ms=latency_ms,
    )
    db.add(log)
    db.flush()
    return log

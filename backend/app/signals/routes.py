from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.execution.service import process_signal
from app.signals.models import Signal
from app.signals.schemas import SignalDetail, SignalRead
from app.signals.service import get_user_signal
from app.users.models import User


router = APIRouter(prefix="/api/signals", tags=["signals"])


@router.get("", response_model=list[SignalRead])
def list_signals(
    status: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Signal).filter(Signal.user_id == current_user.id)
    if status:
        query = query.filter(Signal.status == status)
    return query.order_by(Signal.created_at.desc()).limit(200).all()


@router.get("/{signal_id}", response_model=SignalDetail)
def get_signal(
    signal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    signal = get_user_signal(db, current_user.id, signal_id)
    if signal is None:
        raise HTTPException(status_code=404, detail="Signal not found")
    return signal


@router.post("/{signal_id}/reprocess", response_model=SignalDetail)
def reprocess_signal(
    signal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    signal = get_user_signal(db, current_user.id, signal_id)
    if signal is None:
        raise HTTPException(status_code=404, detail="Signal not found")
    signal.status = "received"
    signal.rejection_reason = None
    db.commit()
    processed = process_signal(db, signal_id)
    return processed


import hashlib
from datetime import datetime, timedelta

from sqlalchemy.orm import Session, joinedload

from app.parser.normalizer import normalize_text_for_hash
from app.signals.models import Signal

RECENT_DUPLICATE_WINDOW = timedelta(minutes=15)


def normalized_signal_hash(raw_text: str) -> str:
    normalized = normalize_text_for_hash(raw_text)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def build_duplicate_key(
    *, user_id: int, telegram_chat_id: str, telegram_message_id: str, raw_text: str
) -> str:
    digest = normalized_signal_hash(raw_text)
    return f"{user_id}:{telegram_chat_id}:{telegram_message_id}:{digest}"


def find_duplicate_signal(db: Session, signal: Signal) -> Signal | None:
    if not signal.duplicate_key:
        return None
    exact_duplicate = (
        db.query(Signal)
        .filter(Signal.id != signal.id, Signal.duplicate_key == signal.duplicate_key)
        .order_by(Signal.id.asc())
        .first()
    )
    if exact_duplicate:
        return exact_duplicate

    digest = signal.duplicate_key.rsplit(":", 1)[-1]
    cutoff = datetime.utcnow() - RECENT_DUPLICATE_WINDOW
    return (
        db.query(Signal)
        .filter(
            Signal.id != signal.id,
            Signal.user_id == signal.user_id,
            Signal.telegram_chat_id == signal.telegram_chat_id,
            Signal.duplicate_key.endswith(f":{digest}"),
            Signal.status.in_(["valid", "executed"]),
            Signal.created_at >= cutoff,
        )
        .order_by(Signal.id.asc())
        .first()
    )


def get_user_signal(db: Session, user_id: int, signal_id: int) -> Signal | None:
    return (
        db.query(Signal)
        .options(joinedload(Signal.logs))
        .filter(Signal.user_id == user_id, Signal.id == signal_id)
        .first()
    )

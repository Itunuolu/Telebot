import hashlib
import logging
from datetime import datetime, timedelta

from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.parser.normalizer import normalize_text_for_hash
from app.signals.models import Signal

RECENT_DUPLICATE_WINDOW = timedelta(minutes=15)
logger = logging.getLogger(__name__)


def normalized_signal_hash(raw_text: str) -> str:
    normalized = normalize_text_for_hash(raw_text)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def build_duplicate_key(
    *, user_id: int, telegram_chat_id: str, telegram_message_id: str, raw_text: str
) -> str:
    digest = normalized_signal_hash(raw_text)
    return f"{user_id}:{telegram_chat_id}:{telegram_message_id}:{digest}"


def build_content_idempotency_key(signal: Signal) -> str | None:
    if not signal.duplicate_key:
        return None
    return f"signalflow:idempotency:{signal.duplicate_key}"


def claim_signal_idempotency(signal: Signal) -> bool:
    key = build_content_idempotency_key(signal)
    if not key:
        return True
    try:
        import redis

        client = redis.Redis.from_url(settings.redis_url)
        return bool(client.set(key, str(signal.id), nx=True, ex=settings.signal_idempotency_ttl_seconds))
    except Exception as exc:
        logger.info("Redis idempotency skipped: %s", exc)
        return True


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

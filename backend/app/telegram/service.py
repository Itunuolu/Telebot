from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import settings
from app.execution.hot_path_client import HotPathSignalRequest, HotPathResult, submit_hot_path_signal
from app.execution.service import process_signal
from app.logs.service import add_execution_log
from app.signals.models import Signal
from app.trades.models import Trade
from app.trading_accounts.service import get_active_trading_account
from app.telegram.models import TelegramSource, generate_source_secret


SUPPORTED_UPDATE_KEYS = ("message", "channel_post", "edited_message", "edited_channel_post")


def create_default_telegram_source(db: Session, user_id: int) -> TelegramSource:
    source = TelegramSource(user_id=user_id, source_secret=generate_source_secret())
    db.add(source)
    return source


def get_or_create_source(db: Session, user_id: int) -> TelegramSource:
    source = db.query(TelegramSource).filter(TelegramSource.user_id == user_id).first()
    if source:
        return source
    source = create_default_telegram_source(db, user_id)
    db.commit()
    db.refresh(source)
    return source


def get_source_by_secret(db: Session, source_secret: str) -> TelegramSource | None:
    return (
        db.query(TelegramSource)
        .filter(TelegramSource.source_secret == source_secret, TelegramSource.status == "active")
        .first()
    )


def build_webhook_url(source_secret: str) -> str:
    return f"{settings.backend_public_url.rstrip('/')}/api/telegram/webhook/{source_secret}"


def serialize_source(source: TelegramSource) -> dict:
    return {
        "id": source.id,
        "source_secret": source.source_secret,
        "webhook_url": build_webhook_url(source.source_secret),
        "chat_id": source.chat_id,
        "chat_title": source.chat_title,
        "allowed_chat_ids": source.allowed_chat_ids or [],
        "allow_unknown_chats": source.allow_unknown_chats,
        "status": source.status,
        "created_at": source.created_at,
        "updated_at": source.updated_at,
    }


def regenerate_source_secret(db: Session, user_id: int) -> TelegramSource:
    source = get_or_create_source(db, user_id)
    source.source_secret = generate_source_secret()
    db.commit()
    db.refresh(source)
    return source


def update_source_security(
    db: Session,
    user_id: int,
    *,
    allowed_chat_ids: list[str] | None,
    allow_unknown_chats: bool | None,
) -> TelegramSource:
    source = get_or_create_source(db, user_id)
    if allowed_chat_ids is not None:
        source.allowed_chat_ids = [str(chat_id).strip() for chat_id in allowed_chat_ids if str(chat_id).strip()]
    if allow_unknown_chats is not None:
        source.allow_unknown_chats = allow_unknown_chats
    db.commit()
    db.refresh(source)
    return source


def extract_message(update: dict[str, Any]) -> dict[str, Any] | None:
    for key in SUPPORTED_UPDATE_KEYS:
        if key in update:
            message = update[key] or {}
            text = message.get("text") or message.get("caption")
            if not text or not text.strip():
                return None
            chat = message.get("chat") or {}
            return {
                "message": message,
                "message_id": str(message.get("message_id") or update.get("update_id") or ""),
                "chat_id": str(chat.get("id") or ""),
                "chat_title": chat.get("title") or chat.get("username") or chat.get("first_name") or "Telegram",
                "text": text.strip(),
                "is_edit": key in {"edited_message", "edited_channel_post"},
                "timestamp": message.get("edit_date") or message.get("date"),
            }
    return None


def is_chat_allowed(source: TelegramSource, chat_id: str) -> bool:
    allowed_chat_ids = source.allowed_chat_ids or []
    if chat_id in allowed_chat_ids:
        return True
    if source.allow_unknown_chats and not allowed_chat_ids:
        return True
    return False


def reject_untrusted_chat(
    db: Session,
    source: TelegramSource,
    update: dict[str, Any],
    extracted: dict[str, Any],
) -> Signal:
    signal = Signal(
        user_id=source.user_id,
        telegram_source_id=source.id,
        telegram_message_id=extracted["message_id"],
        telegram_chat_id=extracted["chat_id"],
        raw_text=extracted["text"],
        raw_update=update,
        status="rejected",
        rejection_reason="telegram_chat_not_allowed",
        is_edit=extracted["is_edit"],
        webhook_received_at=datetime.utcnow(),
    )
    db.add(signal)
    db.flush()
    add_execution_log(
        db,
        user_id=source.user_id,
        signal_id=signal.id,
        step="source_allowlist_rejected",
        status="rejected",
        message="Telegram chat is not in the source allowlist",
        metadata={"telegram_chat_id": extracted["chat_id"], "chat_title": extracted["chat_title"]},
    )
    db.commit()
    db.refresh(signal)
    return signal


def enqueue_processing(signal_id: int, db: Session | None = None) -> None:
    if settings.process_signals_inline:
        if db is None:
            raise ValueError("Inline processing requires a database session")
        process_signal(db, signal_id)
        return
    try:
        from app.workers.tasks import process_signal_task

        process_signal_task.delay(signal_id)
    except Exception:
        if db is not None:
            process_signal(db, signal_id)
        else:
            raise


def _parse_hot_path_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return None


def _apply_hot_path_metrics(signal: Signal, result: HotPathResult) -> None:
    metrics = result.metrics or {}
    signal.webhook_received_at = _parse_hot_path_time(metrics.get("webhook_received_at")) or signal.webhook_received_at
    signal.parser_started_at = _parse_hot_path_time(metrics.get("parser_started_at"))
    signal.parser_completed_at = _parse_hot_path_time(metrics.get("parser_completed_at"))
    signal.validation_started_at = _parse_hot_path_time(metrics.get("validation_started_at"))
    signal.validation_completed_at = _parse_hot_path_time(metrics.get("validation_completed_at"))
    signal.order_request_created_at = _parse_hot_path_time(metrics.get("order_request_created_at"))
    signal.execution_adapter_called_at = _parse_hot_path_time(metrics.get("execution_adapter_called_at"))
    signal.execution_response_received_at = _parse_hot_path_time(metrics.get("execution_response_received_at"))
    signal.total_internal_latency_ms = metrics.get("total_internal_latency_ms") or result.internal_latency_ms
    signal.parser_latency_ms = metrics.get("parser_latency_ms")
    signal.validation_latency_ms = metrics.get("validation_latency_ms")
    signal.execution_adapter_latency_ms = metrics.get("execution_adapter_latency_ms")


def _status_from_hot_path(result: HotPathResult) -> tuple[str, str | None]:
    if result.status == "executed":
        return "executed", None
    if result.status == "duplicate":
        return "duplicate", result.reason or "duplicate_signal"
    if result.status == "manual_review":
        return "requires_manual_review", result.reason
    if result.status == "rejected":
        return "rejected", result.reason
    return "failed", result.reason or "hot_path_failed"


def persist_hot_path_result(
    db: Session,
    source: TelegramSource,
    update: dict[str, Any],
    extracted: dict[str, Any],
    result: HotPathResult,
) -> Signal:
    parsed = result.parsed_signal or {}
    status, reason = _status_from_hot_path(result)
    signal = Signal(
        user_id=source.user_id,
        telegram_source_id=source.id,
        telegram_message_id=extracted["message_id"],
        telegram_chat_id=extracted["chat_id"],
        raw_text=extracted["text"],
        raw_update=update,
        parsed_json=parsed or None,
        confidence=parsed.get("confidence"),
        intent=parsed.get("intent"),
        symbol=parsed.get("symbol"),
        side=parsed.get("side"),
        status=status,
        rejection_reason=reason,
        is_edit=extracted["is_edit"],
        webhook_received_at=datetime.utcnow(),
    )
    _apply_hot_path_metrics(signal, result)
    db.add(signal)
    db.flush()
    add_execution_log(
        db,
        user_id=source.user_id,
        signal_id=signal.id,
        step="hot_path_completed",
        status=result.status,
        message=reason or "Hot path completed",
        metadata=result.model_dump(mode="json"),
    )

    execution_result = result.execution_result or {}
    order_request = result.order_request or {}
    account = get_active_trading_account(db, source.user_id)
    if result.status == "executed" and execution_result and order_request and account:
        trade = Trade(
            user_id=source.user_id,
            signal_id=signal.id,
            trading_account_id=account.id,
            symbol=order_request.get("symbol") or parsed.get("symbol") or "",
            side=order_request.get("side") or parsed.get("side"),
            entry_type=order_request.get("entry_type") or parsed.get("entry_type"),
            entry_price=order_request.get("entry_price"),
            stop_loss=order_request.get("stop_loss"),
            take_profit=order_request.get("take_profits") or [],
            lot_size=order_request.get("lot_size") or 0,
            status=execution_result.get("status") or "pending",
            execution_mode=order_request.get("execution_mode") or "MOCK",
            broker_order_id=execution_result.get("broker_order_id"),
            error_message=None if execution_result.get("success") else execution_result.get("message"),
            opened_at=datetime.utcnow() if execution_result.get("status") == "open" else None,
        )
        db.add(trade)
        db.flush()
        add_execution_log(
            db,
            user_id=source.user_id,
            signal_id=signal.id,
            trade_id=trade.id,
            step="order_success" if execution_result.get("success") else "order_failed",
            status="success" if execution_result.get("success") else "failed",
            message=execution_result.get("message") or "Hot path execution result persisted",
            metadata=execution_result,
        )

    db.commit()
    db.refresh(signal)
    return signal


async def ingest_telegram_update_hot_path(
    db: Session, source: TelegramSource, update: dict[str, Any]
) -> Signal | None:
    extracted = extract_message(update)
    if extracted is None:
        return None

    if not is_chat_allowed(source, extracted["chat_id"]):
        return reject_untrusted_chat(db, source, update, extracted)

    source.chat_id = extracted["chat_id"]
    source.chat_title = extracted["chat_title"]
    payload = HotPathSignalRequest(
        user_id=str(source.user_id),
        source_id=str(source.id),
        telegram_chat_id=extracted["chat_id"],
        telegram_message_id=extracted["message_id"],
        raw_text=extracted["text"],
        received_at=datetime.utcnow().isoformat() + "Z",
    )
    result = await submit_hot_path_signal(payload)
    return persist_hot_path_result(db, source, update, extracted, result)


def ingest_telegram_update(db: Session, source: TelegramSource, update: dict[str, Any]) -> Signal | None:
    extracted = extract_message(update)
    if extracted is None:
        return None

    if not is_chat_allowed(source, extracted["chat_id"]):
        return reject_untrusted_chat(db, source, update, extracted)

    source.chat_id = extracted["chat_id"]
    source.chat_title = extracted["chat_title"]
    signal = Signal(
        user_id=source.user_id,
        telegram_source_id=source.id,
        telegram_message_id=extracted["message_id"],
        telegram_chat_id=extracted["chat_id"],
        raw_text=extracted["text"],
        raw_update=update,
        status="received",
        is_edit=extracted["is_edit"],
        webhook_received_at=datetime.utcnow(),
    )
    db.add(signal)
    db.flush()
    add_execution_log(
        db,
        user_id=source.user_id,
        signal_id=signal.id,
        step="webhook_received",
        status="success",
        message="Telegram update stored",
        metadata={
            "telegram_message_id": signal.telegram_message_id,
            "telegram_chat_id": signal.telegram_chat_id,
            "is_edit": signal.is_edit,
            "telegram_timestamp": extracted["timestamp"],
        },
    )
    db.commit()
    db.refresh(signal)
    enqueue_processing(signal.id, db)
    return signal


def create_test_update(text: str, chat_id: str, chat_title: str, message_id: int) -> dict:
    return {
        "update_id": message_id,
        "message": {
            "message_id": message_id,
            "date": 1_700_000_000,
            "chat": {"id": chat_id, "title": chat_title, "type": "channel"},
            "text": text,
        },
    }

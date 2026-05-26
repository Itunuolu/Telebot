from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.telegram.schemas import (
    TelegramSourceRead,
    TelegramSourceUpdate,
    TelegramTestMessageRequest,
    TelegramTestMessageResponse,
)
from app.core.config import settings
from app.telegram.service import (
    create_test_update,
    get_or_create_source,
    get_source_by_secret,
    ingest_telegram_update_hot_path,
    ingest_telegram_update,
    regenerate_source_secret,
    serialize_source,
    update_source_security,
)
from app.telegram.verifier import verify_optional_telegram_header
from app.users.models import User


router = APIRouter(prefix="/api/telegram", tags=["telegram"])


@router.post("/webhook/{source_secret}")
async def telegram_webhook(source_secret: str, request: Request, db: Session = Depends(get_db)):
    verify_optional_telegram_header(request)
    source = get_source_by_secret(db, source_secret)
    if source is None:
        raise HTTPException(status_code=404, detail="Telegram source not found")
    update = await request.json()
    if settings.enable_hot_path_execution:
        signal = await ingest_telegram_update_hot_path(db, source, update)
    else:
        signal = ingest_telegram_update(db, source, update)
    return {"ok": True, "signal_id": signal.id if signal else None}


@router.get("/source", response_model=TelegramSourceRead)
def get_source(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    source = get_or_create_source(db, current_user.id)
    return serialize_source(source)


@router.put("/source", response_model=TelegramSourceRead)
def update_source(
    payload: TelegramSourceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    source = update_source_security(
        db,
        current_user.id,
        allowed_chat_ids=payload.allowed_chat_ids,
        allow_unknown_chats=payload.allow_unknown_chats,
    )
    return serialize_source(source)


@router.post("/source/regenerate-secret", response_model=TelegramSourceRead)
def regenerate_secret(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    source = regenerate_source_secret(db, current_user.id)
    return serialize_source(source)


@router.post("/test-message", response_model=TelegramTestMessageResponse)
def send_test_message(
    payload: TelegramTestMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    source = get_or_create_source(db, current_user.id)
    message_id = int(__import__("time").time() * 1000)
    update = create_test_update(payload.text, payload.chat_id, payload.chat_title, message_id)
    signal = ingest_telegram_update(db, source, update)
    if signal is None:
        raise HTTPException(status_code=400, detail="Test message did not contain text")
    db.refresh(signal)
    return TelegramTestMessageResponse(signal_id=signal.id, status=signal.status)

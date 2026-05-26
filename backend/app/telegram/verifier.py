from fastapi import HTTPException, Request, status

from app.core.config import settings


def verify_optional_telegram_header(request: Request) -> None:
    expected = settings.telegram_webhook_secret_header
    if not expected:
        return
    supplied = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
    if supplied != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Telegram secret header",
        )


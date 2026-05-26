from datetime import datetime
from typing import Any

import httpx
from pydantic import BaseModel, Field

from app.core.config import settings


class HotPathSignalRequest(BaseModel):
    user_id: str
    source_id: str
    telegram_chat_id: str
    telegram_message_id: str
    raw_text: str
    received_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")


class HotPathResult(BaseModel):
    accepted: bool
    status: str
    reason: str | None = None
    internal_latency_ms: float | None = None
    parsed_signal: dict[str, Any] = Field(default_factory=dict)
    order_request: dict[str, Any] | None = None
    execution_result: dict[str, Any] | None = None
    metrics: dict[str, Any] = Field(default_factory=dict)


async def submit_hot_path_signal(payload: HotPathSignalRequest) -> HotPathResult:
    url = f"{settings.execution_engine_url.rstrip('/')}/hot-path/signal"
    timeout = httpx.Timeout(connect=0.05, read=0.5, write=0.1, pool=0.05)
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(url, json=payload.model_dump())
        response.raise_for_status()
        return HotPathResult.model_validate(response.json())


from datetime import datetime

from pydantic import BaseModel


class ExecutionLogRead(BaseModel):
    id: int
    step: str
    status: str
    message: str
    meta: dict
    latency_ms: float | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class SignalRead(BaseModel):
    id: int
    telegram_source_id: int
    telegram_message_id: str
    telegram_chat_id: str
    raw_text: str
    parsed_json: dict | None
    confidence: float | None
    intent: str | None
    symbol: str | None
    side: str | None
    status: str
    rejection_reason: str | None
    is_edit: bool
    total_internal_latency_ms: float | None = None
    parser_latency_ms: float | None = None
    validation_latency_ms: float | None = None
    execution_adapter_latency_ms: float | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SignalDetail(SignalRead):
    raw_update: dict
    logs: list[ExecutionLogRead] = []

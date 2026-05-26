from datetime import datetime

from pydantic import BaseModel, Field


class TelegramSourceRead(BaseModel):
    id: int
    source_secret: str
    webhook_url: str
    chat_id: str | None = None
    chat_title: str | None = None
    allowed_chat_ids: list[str]
    allow_unknown_chats: bool
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TelegramTestMessageRequest(BaseModel):
    text: str = Field(min_length=1)
    chat_id: str = "signalflow-test"
    chat_title: str = "SignalFlow Test Source"


class TelegramTestMessageResponse(BaseModel):
    signal_id: int
    status: str


class TelegramSourceUpdate(BaseModel):
    allowed_chat_ids: list[str] | None = None
    allow_unknown_chats: bool | None = None

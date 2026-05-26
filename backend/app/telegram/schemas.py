from datetime import datetime

from pydantic import BaseModel, Field


class TelegramSourceRead(BaseModel):
    id: int
    source_secret: str
    webhook_url: str
    chat_id: str | None = None
    chat_title: str | None = None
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


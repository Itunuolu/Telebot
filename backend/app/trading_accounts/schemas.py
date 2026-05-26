from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class TradingAccountRead(BaseModel):
    id: int
    provider: str
    name: str
    account_ref: str
    status: str
    balance: Decimal
    currency: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MockTradingAccountUpsert(BaseModel):
    name: str = Field(default="Mock Account", min_length=1)
    account_ref: str = Field(default="mock-primary", min_length=1)
    balance: Decimal = Field(default=Decimal("10000.00"), ge=0)
    currency: str = Field(default="USD", min_length=3, max_length=12)
    status: str = "active"


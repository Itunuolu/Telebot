from decimal import Decimal

from pydantic import BaseModel


class RiskValidationResult(BaseModel):
    accepted: bool
    reason: str | None = None


class LotSizeResult(BaseModel):
    accepted: bool
    lot_size: Decimal | None = None
    reason: str | None = None


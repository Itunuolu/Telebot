import re
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.parser.confidence import score_signal
from app.parser.normalizer import normalize_text
from app.parser.regex_parser import (
    detect_entry,
    detect_side,
    detect_stop_loss,
    detect_symbol,
    detect_take_profits,
)


class ParsedSignal(BaseModel):
    intent: Literal["open_trade", "close_trade", "modify_trade", "unknown"]
    symbol: str | None = None
    side: Literal["BUY", "SELL"] | None = None
    entry_type: Literal["market", "limit", "stop"] | None = None
    entry_price: float | None = None
    entry_range: list[float] | None = None
    stop_loss: float | None = None
    take_profits: list[float] = Field(default_factory=list)
    modification: dict[str, Any] = Field(
        default_factory=lambda: {"move_sl_to_be": False, "close_percent": None}
    )
    confidence: float = 0.0
    rejection_reason: str | None = None
    raw_text: str


def parse_signal(raw_text: str, symbol_mappings: dict[str, str] | None = None) -> ParsedSignal:
    text = normalize_text(raw_text)
    text_upper = text.upper()
    modification = {"move_sl_to_be": False, "close_percent": None}

    symbol = detect_symbol(text_upper, symbol_mappings)
    side = detect_side(text_upper)

    if re.search(r"\b(MOVE|SET)\s+SL\s+(TO\s+)?(BE|BREAK ?EVEN)\b", text_upper):
        intent = "modify_trade"
        modification["move_sl_to_be"] = True
    elif re.search(r"\bCLOSE\s+(HALF|50%|PARTIAL)\b", text_upper):
        intent = "modify_trade"
        modification["close_percent"] = 50
    elif re.search(r"\bCLOSE\b", text_upper):
        intent = "close_trade"
    elif side:
        intent = "open_trade"
    else:
        intent = "unknown"

    entry_type, entry_price, entry_range = detect_entry(text_upper)
    stop_loss = detect_stop_loss(text_upper)
    take_profits = detect_take_profits(text_upper)

    if intent == "open_trade" and entry_type is None and re.search(r"\b(NOW|MARKET)\b", text_upper):
        entry_type = "market"

    confidence = score_signal(
        intent=intent,
        symbol=symbol,
        side=side,
        entry_type=entry_type,
        stop_loss=stop_loss,
        take_profits=take_profits,
        modification=modification,
    )

    rejection_reason = None
    if intent == "unknown":
        rejection_reason = "missing_side_or_supported_intent"
    elif intent == "open_trade" and side is None:
        rejection_reason = "missing_side"
    elif symbol is None and intent in {"open_trade", "close_trade", "modify_trade"}:
        rejection_reason = "missing_symbol"

    return ParsedSignal(
        intent=intent,
        symbol=symbol,
        side=side,
        entry_type=entry_type,
        entry_price=entry_price,
        entry_range=entry_range,
        stop_loss=stop_loss,
        take_profits=take_profits,
        modification=modification,
        confidence=round(confidence, 2),
        rejection_reason=rejection_reason,
        raw_text=raw_text,
    )


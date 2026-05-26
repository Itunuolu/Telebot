import re

from app.parser.normalizer import KNOWN_SYMBOLS, normalize_symbol


NUMBER = r"(?P<number>\d+(?:\.\d+)?)"
NUMBER_ANY = r"\d+(?:\.\d+)?"


def parse_number(value: str) -> float:
    return float(value.replace(",", ""))


def detect_side(text_upper: str) -> str | None:
    if re.search(r"\b(BUY|LONG)\b", text_upper):
        return "BUY"
    if re.search(r"\b(SELL|SHORT)\b", text_upper):
        return "SELL"
    return None


def detect_symbol(text_upper: str, mappings: dict[str, str] | None = None) -> str | None:
    for symbol in sorted(KNOWN_SYMBOLS, key=len, reverse=True):
        if re.search(rf"\b{re.escape(symbol)}\b", text_upper):
            return normalize_symbol(symbol, mappings)
    return None


def detect_entry(text_upper: str) -> tuple[str | None, float | None, list[float] | None]:
    range_match = re.search(
        rf"\b(?:ENTRY|ENTRIES|ENTER|BUY|SELL)\b[^\d\n]*({NUMBER_ANY})\s*(?:-|TO|–|—)\s*({NUMBER_ANY})",
        text_upper,
    )
    if range_match:
        return "limit", None, [parse_number(range_match.group(1)), parse_number(range_match.group(2))]

    explicit_entry = re.search(rf"\b(?:ENTRY|ENTER|ENTRY PRICE|EP)\b[^\d\n]*({NUMBER_ANY})", text_upper)
    if explicit_entry:
        return "limit", parse_number(explicit_entry.group(1)), None

    first_line = text_upper.splitlines()[0] if text_upper.splitlines() else text_upper
    line_price = re.search(rf"\b(?:BUY|SELL|LONG|SHORT)\b[^\d\n]*({NUMBER_ANY})\b", first_line)
    if line_price:
        return "limit", parse_number(line_price.group(1)), None

    reversed_price = re.search(rf"\b[A-Z]{{3,8}}\s+(?:BUY|SELL|LONG|SHORT)\s+({NUMBER_ANY})\b", first_line)
    if reversed_price:
        return "limit", parse_number(reversed_price.group(1)), None

    if re.search(r"\b(NOW|MARKET|INSTANT)\b", text_upper):
        return "market", None, None

    return None, None, None


def detect_stop_loss(text_upper: str) -> float | None:
    match = re.search(rf"\b(?:SL|S/L|STOP LOSS|STOP)\b[^\d\n]*({NUMBER_ANY})", text_upper)
    return parse_number(match.group(1)) if match else None


def detect_take_profits(text_upper: str) -> list[float]:
    values: list[float] = []
    for match in re.finditer(
        rf"\b(?:TP\d*|T/P\d*|TARGET\d*|TAKE PROFIT\d*)\b[^\d\n]*({NUMBER_ANY})",
        text_upper,
    ):
        number = parse_number(match.group(1))
        if number not in values:
            values.append(number)
    return values


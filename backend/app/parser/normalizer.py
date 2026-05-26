import re


DEFAULT_SYMBOL_MAPPINGS = {"GOLD": "XAUUSD", "NASDAQ": "NAS100", "DOW": "US30"}
KNOWN_SYMBOLS = {"XAUUSD", "GOLD", "BTCUSD", "EURUSD", "GBPUSD", "NAS100", "US30", "NASDAQ", "DOW"}


def normalize_text(raw_text: str) -> str:
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def normalize_text_for_hash(raw_text: str) -> str:
    text = normalize_text(raw_text).upper()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def normalize_symbol(symbol: str | None, mappings: dict[str, str] | None = None) -> str | None:
    if not symbol:
        return None
    clean = symbol.upper().replace("/", "").replace("-", "")
    merged = {**DEFAULT_SYMBOL_MAPPINGS, **{k.upper(): v.upper() for k, v in (mappings or {}).items()}}
    return merged.get(clean, clean)


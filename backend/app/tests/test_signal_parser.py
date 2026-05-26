from app.parser.signal_parser import parse_signal


def test_parser_detects_buy_xauusd():
    parsed = parse_signal(
        """BUY XAUUSD
Entry: 2350
SL: 2340
TP1: 2360
TP2: 2370"""
    )

    assert parsed.intent == "open_trade"
    assert parsed.symbol == "XAUUSD"
    assert parsed.side == "BUY"
    assert parsed.entry_price == 2350
    assert parsed.stop_loss == 2340
    assert parsed.take_profits == [2360, 2370]
    assert parsed.confidence >= 0.75


def test_parser_detects_sell_gold_and_maps_to_xauusd():
    parsed = parse_signal(
        """SELL GOLD NOW
SL 2380
TP 2350""",
        {"GOLD": "XAUUSD"},
    )

    assert parsed.intent == "open_trade"
    assert parsed.symbol == "XAUUSD"
    assert parsed.side == "SELL"
    assert parsed.entry_type == "market"


def test_parser_rejects_missing_side():
    parsed = parse_signal(
        """XAUUSD 2350
SL 2340
TP 2360"""
    )

    assert parsed.intent == "unknown"
    assert parsed.rejection_reason == "missing_side_or_supported_intent"


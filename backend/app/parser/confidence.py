def score_signal(
    *,
    intent: str,
    symbol: str | None,
    side: str | None,
    entry_type: str | None,
    stop_loss: float | None,
    take_profits: list[float],
    modification: dict,
) -> float:
    if intent == "unknown":
        return 0.2
    if intent == "modify_trade":
        score = 0.55
        if symbol:
            score += 0.15
        if modification.get("move_sl_to_be") or modification.get("close_percent"):
            score += 0.2
        return min(score, 0.9)
    if intent == "close_trade":
        return 0.8 if symbol else 0.55

    score = 0.25
    if symbol:
        score += 0.2
    if side:
        score += 0.2
    if entry_type:
        score += 0.1
    if stop_loss is not None:
        score += 0.15
    if take_profits:
        score += 0.1
    return min(score, 0.98)


from datetime import datetime

from sqlalchemy.orm import Session, joinedload

from app.trades.models import Trade


def get_user_trade(db: Session, user_id: int, trade_id: int) -> Trade | None:
    return (
        db.query(Trade)
        .options(joinedload(Trade.logs))
        .filter(Trade.user_id == user_id, Trade.id == trade_id)
        .first()
    )


def get_latest_open_trade(db: Session, user_id: int, symbol: str | None = None) -> Trade | None:
    query = db.query(Trade).filter(Trade.user_id == user_id, Trade.status == "open")
    if symbol:
        query = query.filter(Trade.symbol == symbol)
    return query.order_by(Trade.id.desc()).first()


def mark_trade_closed(trade: Trade) -> None:
    trade.status = "closed"
    trade.closed_at = datetime.utcnow()


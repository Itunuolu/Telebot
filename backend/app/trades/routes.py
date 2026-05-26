import asyncio
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.execution.base import CloseRequest, ModifyRequest
from app.execution.mock_adapter import MockExecutionAdapter
from app.logs.service import add_execution_log
from app.trades.models import Trade
from app.trades.schemas import MockModifyTradeRequest, TradeDetail, TradeRead
from app.trades.service import get_user_trade, mark_trade_closed
from app.users.models import User


router = APIRouter(prefix="/api/trades", tags=["trades"])


@router.get("", response_model=list[TradeRead])
def list_trades(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(Trade)
        .filter(Trade.user_id == current_user.id)
        .order_by(Trade.created_at.desc())
        .limit(200)
        .all()
    )


@router.get("/{trade_id}", response_model=TradeDetail)
def get_trade(
    trade_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    trade = get_user_trade(db, current_user.id, trade_id)
    if trade is None:
        raise HTTPException(status_code=404, detail="Trade not found")
    return trade


@router.post("/{trade_id}/mock-close", response_model=TradeDetail)
def mock_close_trade(
    trade_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    trade = get_user_trade(db, current_user.id, trade_id)
    if trade is None:
        raise HTTPException(status_code=404, detail="Trade not found")
    adapter = MockExecutionAdapter()
    result = asyncio.run(
        adapter.close_order(
            CloseRequest(
                user_id=current_user.id,
                trading_account_id=trade.trading_account_id,
                trade_id=trade.id,
                broker_order_id=trade.broker_order_id,
                close_percent=100,
            )
        )
    )
    if result.success:
        mark_trade_closed(trade)
    else:
        trade.status = "failed"
        trade.error_message = result.message
    add_execution_log(
        db,
        user_id=current_user.id,
        signal_id=trade.signal_id,
        trade_id=trade.id,
        step="order_success" if result.success else "order_failed",
        status="success" if result.success else "failed",
        message=result.message,
        metadata=result.raw_response,
    )
    db.commit()
    db.refresh(trade)
    return trade


@router.post("/{trade_id}/mock-modify", response_model=TradeDetail)
def mock_modify_trade(
    trade_id: int,
    payload: MockModifyTradeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    trade = get_user_trade(db, current_user.id, trade_id)
    if trade is None:
        raise HTTPException(status_code=404, detail="Trade not found")
    adapter = MockExecutionAdapter()
    result = asyncio.run(
        adapter.modify_order(
            ModifyRequest(
                user_id=current_user.id,
                trading_account_id=trade.trading_account_id,
                trade_id=trade.id,
                broker_order_id=trade.broker_order_id,
                stop_loss=payload.stop_loss,
                take_profits=payload.take_profit,
            )
        )
    )
    if result.success:
        if payload.stop_loss is not None:
            trade.stop_loss = payload.stop_loss
        if payload.take_profit is not None:
            trade.take_profit = payload.take_profit
        trade.updated_at = datetime.utcnow()
    else:
        trade.status = "failed"
        trade.error_message = result.message
    add_execution_log(
        db,
        user_id=current_user.id,
        signal_id=trade.signal_id,
        trade_id=trade.id,
        step="order_success" if result.success else "order_failed",
        status="success" if result.success else "failed",
        message=result.message,
        metadata=result.raw_response,
    )
    db.commit()
    db.refresh(trade)
    return trade


from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.trading_accounts.schemas import MockTradingAccountUpsert, TradingAccountRead
from app.trading_accounts.service import get_mock_account, upsert_mock_account
from app.users.models import User


router = APIRouter(prefix="/api/trading-account", tags=["trading-account"])


@router.get("", response_model=TradingAccountRead | None)
def get_trading_account(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return get_mock_account(db, current_user.id)


@router.post("/mock", response_model=TradingAccountRead)
def create_mock_account(
    payload: MockTradingAccountUpsert,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = get_mock_account(db, current_user.id)
    if existing:
        raise HTTPException(status_code=409, detail="Mock account already exists")
    return upsert_mock_account(db, current_user.id, payload.model_dump())


@router.put("/mock", response_model=TradingAccountRead)
def update_mock_account(
    payload: MockTradingAccountUpsert,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return upsert_mock_account(db, current_user.id, payload.model_dump())


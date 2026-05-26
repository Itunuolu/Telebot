from sqlalchemy.orm import Session

from app.settings.service import get_or_create_risk_settings, sync_risk_settings_to_execution_engine
from app.trading_accounts.models import TradingAccount


def get_active_trading_account(db: Session, user_id: int) -> TradingAccount | None:
    return (
        db.query(TradingAccount)
        .filter(
            TradingAccount.user_id == user_id,
            TradingAccount.status == "active",
        )
        .order_by(TradingAccount.id.desc())
        .first()
    )


def get_mock_account(db: Session, user_id: int) -> TradingAccount | None:
    return (
        db.query(TradingAccount)
        .filter(TradingAccount.user_id == user_id, TradingAccount.provider == "MOCK")
        .order_by(TradingAccount.id.desc())
        .first()
    )


def upsert_mock_account(db: Session, user_id: int, values: dict) -> TradingAccount:
    account = get_mock_account(db, user_id)
    if account is None:
        account = TradingAccount(user_id=user_id, provider="MOCK", **values)
        db.add(account)
    else:
        for key, value in values.items():
            setattr(account, key, value)
        account.provider = "MOCK"
    db.commit()
    db.refresh(account)
    sync_risk_settings_to_execution_engine(db, get_or_create_risk_settings(db, user_id))
    return account

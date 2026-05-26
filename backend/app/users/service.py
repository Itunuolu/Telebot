from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.settings.service import create_default_risk_settings
from app.telegram.service import create_default_telegram_source
from app.users.models import User


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email.lower()).first()


def create_user(db: Session, email: str, password: str) -> User:
    user = User(email=email.lower(), hashed_password=hash_password(password))
    db.add(user)
    db.flush()
    create_default_risk_settings(db, user.id)
    create_default_telegram_source(db, user.id)
    db.commit()
    db.refresh(user)
    return user


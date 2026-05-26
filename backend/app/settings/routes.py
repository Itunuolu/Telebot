from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.settings.schemas import RiskSettingsRead, RiskSettingsUpdate
from app.settings.service import get_or_create_risk_settings, update_risk_settings
from app.users.models import User


router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("/risk", response_model=RiskSettingsRead)
def get_risk_settings(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return get_or_create_risk_settings(db, current_user.id)


@router.put("/risk", response_model=RiskSettingsRead)
def put_risk_settings(
    payload: RiskSettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return update_risk_settings(
        db, current_user.id, payload.model_dump(exclude_unset=True)
    )


@router.post("/copying/pause", response_model=RiskSettingsRead)
def pause_copying(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return update_risk_settings(db, current_user.id, {"copying_enabled": False})


@router.post("/copying/resume", response_model=RiskSettingsRead)
def resume_copying(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return update_risk_settings(db, current_user.id, {"copying_enabled": True})


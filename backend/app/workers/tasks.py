from app.core.database import SessionLocal
from app.core import models as orm_models  # noqa: F401
from app.execution.service import process_signal
from app.workers.celery_app import celery_app


@celery_app.task(name="process_signal")
def process_signal_task(signal_id: int) -> int:
    db = SessionLocal()
    try:
        process_signal(db, signal_id)
        return signal_id
    finally:
        db.close()

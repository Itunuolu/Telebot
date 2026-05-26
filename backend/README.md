# SignalFlow Backend

FastAPI backend for the SignalFlow MVP.

## Local Commands

```bash
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

The API docs run at `http://localhost:8000/docs`.

Signal processing uses Celery with Redis in Docker. For tests or single-process local debugging, set:

```bash
PROCESS_SIGNALS_INLINE=true
AUTO_CREATE_TABLES=true
```

Real broker execution is intentionally disabled unless `ENABLE_REAL_EXECUTION=true`.


from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth.routes import router as auth_router
from app.core.config import settings
from app.core.database import Base, engine
from app.core.logging import configure_logging
from app.dashboard.routes import router as dashboard_router
from app.observability.routes import router as observability_router
from app.settings.routes import router as settings_router
from app.signals.routes import router as signals_router
from app.telegram.routes import router as telegram_router
from app.trades.routes import router as trades_router
from app.trading_accounts.routes import router as trading_account_router

# Import models so SQLAlchemy metadata and Alembic autogenerate see them.
from app.core import models as orm_models  # noqa: F401
from app.core.rate_limit import RateLimitMiddleware


configure_logging()

app = FastAPI(
    title="SignalFlow API",
    description="Cloud Telegram signal copier MVP with safe mock execution defaults.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(RateLimitMiddleware, limit_per_minute=settings.rate_limit_per_minute)


@app.on_event("startup")
def startup() -> None:
    if settings.auto_create_tables:
        Base.metadata.create_all(bind=engine)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "execution_default": settings.default_execution_mode}


app.include_router(auth_router)
app.include_router(telegram_router)
app.include_router(settings_router)
app.include_router(signals_router)
app.include_router(trades_router)
app.include_router(dashboard_router)
app.include_router(trading_account_router)
app.include_router(observability_router)

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = Field(
        default="postgresql://postgres:postgres@db:5432/signalflow",
        alias="DATABASE_URL",
    )
    redis_url: str = Field(default="redis://redis:6379/0", alias="REDIS_URL")
    jwt_secret: str = Field(default="change_me", alias="JWT_SECRET")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(default=60 * 24 * 7)
    backend_public_url: str = Field(
        default="http://localhost:8000", alias="BACKEND_PUBLIC_URL"
    )
    frontend_public_url: str = Field(
        default="http://localhost:3001", alias="FRONTEND_PUBLIC_URL"
    )
    execution_engine_url: str = Field(
        default="http://execution-engine:8080", alias="EXECUTION_ENGINE_URL"
    )
    enable_hot_path_execution: bool = Field(
        default=False, alias="ENABLE_HOT_PATH_EXECUTION"
    )
    telegram_bot_token: str | None = Field(default=None, alias="TELEGRAM_BOT_TOKEN")
    telegram_webhook_secret_header: str | None = Field(
        default=None, alias="TELEGRAM_WEBHOOK_SECRET_HEADER"
    )
    enable_real_execution: bool = Field(default=False, alias="ENABLE_REAL_EXECUTION")
    metaapi_token: str | None = Field(default=None, alias="METAAPI_TOKEN")
    default_execution_mode: Literal["MOCK", "REAL_DISABLED"] = Field(
        default="MOCK", alias="DEFAULT_EXECUTION_MODE"
    )
    process_signals_inline: bool = Field(default=False, alias="PROCESS_SIGNALS_INLINE")
    auto_create_tables: bool = Field(default=False, alias="AUTO_CREATE_TABLES")
    cors_origins: str = Field(default="http://localhost:3001", alias="CORS_ORIGINS")
    signal_idempotency_ttl_seconds: int = Field(
        default=15 * 60, alias="SIGNAL_IDEMPOTENCY_TTL_SECONDS"
    )
    rate_limit_per_minute: int = Field(default=120, alias="RATE_LIMIT_PER_MINUTE")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", populate_by_name=True)

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

import os
os.environ["DATABASE_URL"] = "sqlite:///./test_signalflow.db"
os.environ["PROCESS_SIGNALS_INLINE"] = "true"
os.environ["AUTO_CREATE_TABLES"] = "true"
os.environ["JWT_SECRET"] = "test_secret"
os.environ["RATE_LIMIT_PER_MINUTE"] = "10000"

import pytest
from fastapi.testclient import TestClient

from app.core.database import Base, engine
from app.core.database import SessionLocal
from app.core.config import settings
from app.main import app


def clear_redis_test_keys() -> None:
    try:
        import redis

        client = redis.Redis.from_url(settings.redis_url)
        for key in client.scan_iter("signalflow:*"):
            client.delete(key)
    except Exception:
        pass


@pytest.fixture(autouse=True)
def reset_db():
    clear_redis_test_keys()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    clear_redis_test_keys()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def auth_headers(client: TestClient, email: str = "user@example.com") -> dict[str, str]:
    response = client.post(
        "/api/auth/register",
        json={"email": email, "password": "password123"},
    )
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def authed_client(client: TestClient):
    headers = auth_headers(client)
    return client, headers

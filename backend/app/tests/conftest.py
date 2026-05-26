import os
os.environ["DATABASE_URL"] = "sqlite:///./test_signalflow.db"
os.environ["PROCESS_SIGNALS_INLINE"] = "true"
os.environ["AUTO_CREATE_TABLES"] = "true"
os.environ["JWT_SECRET"] = "test_secret"

import pytest
from fastapi.testclient import TestClient

from app.core.database import Base, engine
from app.core.database import SessionLocal
from app.main import app


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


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

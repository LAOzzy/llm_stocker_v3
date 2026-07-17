from __future__ import annotations

import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

os.environ["APP_SECRET_KEY"] = "test-secret-key"
os.environ["DATABASE_URL"] = "sqlite:////tmp/llm_stocker_v3_pytest.db"

from app.core.config import get_settings
from app.core.database import Base, get_engine, reset_database_state
import app.models  # noqa: F401


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    get_settings.cache_clear()
    reset_database_state()
    engine = get_engine()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client

    Base.metadata.drop_all(bind=engine)
    reset_database_state()


@pytest.fixture()
def setup_payload() -> dict:
    return {
        "admin": {"username": "admin", "password": "admin-password"},
        "mariadb": {
            "host": "localhost",
            "port": 3306,
            "database": "llm_stocker_v3",
            "user": "llm_stocker",
            "password": "db-secret",
        },
        "alpaca": {
            "api_key": "alpaca-key",
            "secret_key": "alpaca-secret",
            "base_url": "https://paper-api.alpaca.markets",
        },
        "openai": {"api_key": "openai-secret", "default_model": "gpt-4.1-mini"},
        "alerts": {"basic_threshold": 50},
    }


@pytest.fixture()
def csrf_headers(client: TestClient, setup_payload: dict) -> dict[str, str]:
    client.post("/api/setup/complete", json=setup_payload)
    response = client.post(
        "/api/auth/login", json={"username": "admin", "password": "admin-password"}
    )
    return {"X-CSRF-Token": response.json()["csrf_token"]}


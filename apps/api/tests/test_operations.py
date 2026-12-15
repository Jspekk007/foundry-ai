import os

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

import foundry_ai.main as main_module
from foundry_ai.core.config import Settings
from foundry_ai.main import create_app


class FailingConnection:
    async def execute(self, statement: object) -> None:
        raise RuntimeError("database unavailable")


class FailingConnectionContext:
    async def __aenter__(self) -> FailingConnection:
        return FailingConnection()

    async def __aexit__(self, *args: object) -> None:
        return None


class FailingEngine:
    disposed = False

    def connect(self) -> FailingConnectionContext:
        return FailingConnectionContext()

    async def dispose(self) -> None:
        self.disposed = True


def test_health_endpoints_return_a_request_id() -> None:
    database_url = os.getenv(
        "TEST_DATABASE_URL",
        "postgresql+asyncpg://foundry:foundry-local@localhost:5432/foundry_test",
    )
    app = create_app(
        Settings(
            app_env="test",
            trusted_hosts=["testserver"],
            database_url=SecretStr(database_url),
        ),
    )

    with TestClient(app) as client:
        response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}
    assert response.headers["x-request-id"]


async def test_db_engine_is_disposed_when_startup_probe_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    engine = FailingEngine()
    monkeypatch.setattr(
        main_module,
        "create_db_session_factory",
        lambda database_url: (engine, object()),
    )
    app = create_app(
        Settings(
            app_env="test",
            trusted_hosts=["testserver"],
            database_url=SecretStr("postgresql+asyncpg://test:test@localhost/test"),
        ),
    )

    with pytest.raises(RuntimeError, match="database unavailable"):
        async with app.router.lifespan_context(app):
            pass

    assert engine.disposed
    assert not app.state.is_ready

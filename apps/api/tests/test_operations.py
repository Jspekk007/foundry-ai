import os

from fastapi.testclient import TestClient
from pydantic import SecretStr

from foundry_ai.core.config import Settings
from foundry_ai.main import create_app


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

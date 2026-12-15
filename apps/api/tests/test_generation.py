import os
from collections.abc import AsyncIterator
from dataclasses import dataclass

import pytest
from fastapi.testclient import TestClient
from pydantic import AnyHttpUrl, SecretStr, ValidationError

from foundry_ai.core.config import Settings
from foundry_ai.features.generation.contracts import (
    GeneratedText,
    GenerateTextCommand,
)
from foundry_ai.main import create_app


@dataclass
class FakeLanguageModel:
    model_id: str = "test-model"

    async def generate(self, command: GenerateTextCommand) -> GeneratedText:
        return GeneratedText(text="Generated answer", model_id=self.model_id)

    async def stream(self, command: GenerateTextCommand) -> AsyncIterator[str]:
        yield "Generated "
        yield "answer"


def _get_test_database_url() -> str:
    return os.getenv(
        "TEST_DATABASE_URL",
        "postgresql+asyncpg://foundry:foundry-local@localhost:5432/foundry_test",
    )


def test_generation_response_is_explicitly_ungrounded() -> None:
    app = create_app(
        Settings(
            app_env="test",
            trusted_hosts=["testserver"],
            generation_enabled=True,
            ollama_base_url=AnyHttpUrl("http://localhost:11434"),
            ollama_model="test-model",
            database_url=SecretStr(_get_test_database_url()),
        ),
        FakeLanguageModel(),
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/generations",
            json={"messages": [{"role": "user", "content": "Hello"}]},
        )
        models_response = client.get("/api/v1/generations/models")

    assert response.status_code == 200
    assert response.json()["text"] == "Generated answer"
    assert response.json()["grounding_status"] == "not_grounded"
    assert models_response.status_code == 200
    assert models_response.json()["default_model_id"] == "test-model"
    assert models_response.json()["items"][0]["id"] == "test-model"


def test_generation_requires_a_user_message() -> None:
    app = create_app(
        Settings(
            app_env="test",
            trusted_hosts=["testserver"],
            generation_enabled=True,
            ollama_base_url=AnyHttpUrl("http://localhost:11434"),
            ollama_model="test-model",
            database_url=SecretStr(_get_test_database_url()),
        ),
        FakeLanguageModel(),
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/generations",
            json={"messages": [{"role": "system", "content": "Be concise"}]},
        )

    assert response.status_code == 422
    assert response.json()["type"] == "urn:foundry-ai:problem:validation-error"


def test_production_generation_requires_an_api_key() -> None:
    with pytest.raises(ValidationError, match="GENERATION_API_KEY"):
        Settings(
            app_env="production",
            generation_enabled=True,
            ollama_base_url=AnyHttpUrl("http://localhost:11434"),
            ollama_model="test-model",
            database_url=SecretStr(_get_test_database_url()),
        )

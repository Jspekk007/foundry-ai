from collections.abc import AsyncIterator
from types import SimpleNamespace
from typing import Any, ClassVar

import pytest

from foundry_ai.features.generation.contracts import (
    GenerateTextCommand,
    GenerationOptions,
    PromptMessage,
)
from foundry_ai.features.generation.ollama import OllamaLanguageModel


class FakeChatOllama:
    instances: ClassVar[list["FakeChatOllama"]] = []

    def __init__(self, **config: Any) -> None:
        self.config = config
        self.bound_options: dict[str, Any] = {}
        self.messages: list[Any] = []
        self.instances.append(self)

    def bind(self, **options: Any) -> "FakeChatOllama":
        self.bound_options = options
        return self

    async def astream(self, messages: list[Any]) -> AsyncIterator[SimpleNamespace]:
        self.messages = messages
        yield SimpleNamespace(content="Generated ")
        yield SimpleNamespace(content="by Ollama")


@pytest.mark.asyncio
async def test_ollama_adapter_streams_text_chunks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "foundry_ai.features.generation.ollama.ChatOllama", FakeChatOllama
    )
    model = OllamaLanguageModel(
        base_url="http://localhost:11434",
        model_id="test-model",
        timeout_seconds=30,
    )

    chunks = [
        chunk
        async for chunk in model.stream(
            GenerateTextCommand(
                messages=(PromptMessage(role="user", content="Hello"),),
                options=GenerationOptions(temperature=0.2, max_output_tokens=64),
            )
        )
    ]

    assert chunks == ["Generated ", "by Ollama"]
    assert model.model_id == "test-model"
    chat_model = FakeChatOllama.instances[-1]
    assert chat_model.bound_options == {
        "options": {"temperature": 0.2, "num_predict": 64}
    }
    assert chat_model.messages[0].content == "Hello"

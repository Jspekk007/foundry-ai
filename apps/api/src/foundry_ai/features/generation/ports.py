"""Ports that the generation use case depends on."""

from collections.abc import AsyncIterator
from typing import Protocol

from foundry_ai.features.generation.contracts import GeneratedText, GenerateTextCommand


class LanguageModel(Protocol):
    """Generate text without exposing a provider SDK to callers."""

    @property
    def model_id(self) -> str: ...

    async def generate(self, command: GenerateTextCommand) -> GeneratedText: ...

    def stream(self, command: GenerateTextCommand) -> AsyncIterator[str]: ...

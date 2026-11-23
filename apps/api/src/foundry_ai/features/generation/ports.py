"""Ports that the generation use case depends on."""

from typing import Protocol

from foundry_ai.features.generation.contracts import GeneratedText, GenerateTextCommand


class LanguageModel(Protocol):
    """Generate text without exposing a provider SDK to callers."""

    async def generate(self, command: GenerateTextCommand) -> GeneratedText: ...

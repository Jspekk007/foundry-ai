"""Application use case for one non-streaming generation request."""

from collections.abc import AsyncIterator
from dataclasses import dataclass

from foundry_ai.features.generation.contracts import GeneratedText, GenerateTextCommand
from foundry_ai.features.generation.ports import LanguageModel


@dataclass(frozen=True, slots=True)
class GenerateText:
    model: LanguageModel

    @property
    def model_id(self) -> str:
        return self.model.model_id

    async def execute(self, command: GenerateTextCommand) -> GeneratedText:
        return await self.model.generate(command)

    def stream(self, command: GenerateTextCommand) -> AsyncIterator[str]:
        return self.model.stream(command)

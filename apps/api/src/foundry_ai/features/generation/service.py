"""Application use case for one non-streaming generation request."""

from dataclasses import dataclass

from foundry_ai.features.generation.contracts import GeneratedText, GenerateTextCommand
from foundry_ai.features.generation.ports import LanguageModel


@dataclass(frozen=True, slots=True)
class GenerateText:
    model: LanguageModel

    async def execute(self, command: GenerateTextCommand) -> GeneratedText:
        return await self.model.generate(command)

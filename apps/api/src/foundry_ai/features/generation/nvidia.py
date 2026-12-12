"""LangChain-backed NVIDIA NIM adapter for the generation feature."""

from typing import Any, NoReturn

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from openai import APIConnectionError
from pydantic import SecretStr

from foundry_ai.features.generation.contracts import (
    GeneratedText,
    GenerateTextCommand,
    TokenUsage,
)
from foundry_ai.features.generation.errors import (
    GenerationError,
    GenerationRateLimitedError,
    GenerationUnavailableError,
    InvalidGenerationRequestError,
)


class NvidiaLanguageModel:
    """Adapt NVIDIA's OpenAI-compatible chat API to the generation port."""

    def __init__(
        self,
        *,
        api_key: SecretStr,
        base_url: str,
        model_id: str,
        timeout_seconds: int,
    ) -> None:
        self._model_id = model_id
        self._chat_model = ChatOpenAI(
            model=model_id,
            base_url=base_url,
            api_key=api_key,
            timeout=timeout_seconds,
        )

    async def generate(self, command: GenerateTextCommand) -> GeneratedText:
        messages: list[BaseMessage] = []
        for message in command.messages:
            if message.role == "user":
                messages.append(HumanMessage(content=message.content))
            elif message.role == "assistant":
                messages.append(AIMessage(content=message.content))
            else:
                messages.append(SystemMessage(content=message.content))

        options: dict[str, Any] = {}
        if command.options.temperature is not None:
            options["temperature"] = command.options.temperature
        if command.options.max_output_tokens is not None:
            options["max_tokens"] = command.options.max_output_tokens

        model = self._chat_model.bind(**options) if options else self._chat_model
        try:
            response = await model.ainvoke(messages)
        except APIConnectionError as error:
            raise GenerationUnavailableError from error
        except Exception as error:
            self._raise_provider_error(error)

        return GeneratedText(
            text=self._text_content(response.content),
            model_id=self._provider_model_id(response.response_metadata),
            usage=self._token_usage(response.usage_metadata),
        )

    def _provider_model_id(self, metadata: dict[str, Any] | None) -> str:
        if metadata is None:
            return self._model_id
        return str(metadata.get("model_name", metadata.get("model", self._model_id)))

    @staticmethod
    def _raise_provider_error(error: Exception) -> NoReturn:
        status_code = getattr(error, "status_code", None)
        if status_code == 429:
            raise GenerationRateLimitedError from error
        if isinstance(status_code, int) and 400 <= status_code < 500:
            raise InvalidGenerationRequestError from error
        if isinstance(status_code, int) and status_code >= 500:
            raise GenerationUnavailableError from error
        raise GenerationError from error

    @staticmethod
    def _text_content(content: Any) -> str:
        if isinstance(content, str) and content:
            return content
        if isinstance(content, list):
            text = "".join(
                block["text"]
                for block in content
                if isinstance(block, dict)
                and block.get("type") == "text"
                and isinstance(block.get("text"), str)
            )
            if text:
                return text
        raise GenerationError

    @staticmethod
    def _token_usage(metadata: Any) -> TokenUsage | None:
        if not isinstance(metadata, dict):
            return None
        input_tokens = metadata.get("input_tokens")
        output_tokens = metadata.get("output_tokens")
        total_tokens = metadata.get("total_tokens")
        if not all(
            isinstance(value, int) and value >= 0
            for value in (input_tokens, output_tokens, total_tokens)
        ):
            return None
        assert isinstance(input_tokens, int)
        assert isinstance(output_tokens, int)
        assert isinstance(total_tokens, int)
        return TokenUsage(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
        )

"""LangChain-backed NVIDIA NIM adapter for the generation feature."""

import logging
from collections.abc import AsyncIterator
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
    GenerationEndpointGoneError,
    GenerationError,
    GenerationRateLimitedError,
    GenerationUnavailableError,
    InvalidGenerationRequestError,
)

logger = logging.getLogger("foundry.generation")
MAX_NVIDIA_REASONING_BUDGET = 256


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

    @property
    def model_id(self) -> str:
        return self._model_id

    async def generate(self, command: GenerateTextCommand) -> GeneratedText:
        messages = self._messages(command)
        options = self._options(command)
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

    async def stream(self, command: GenerateTextCommand) -> AsyncIterator[str]:
        messages = self._messages(command)
        options = self._options(command)
        model = self._chat_model.bind(**options) if options else self._chat_model
        try:
            async for chunk in model.astream(messages):
                text = self._chunk_text(chunk.content)
                if text:
                    yield text
        except APIConnectionError as error:
            raise GenerationUnavailableError from error
        except Exception as error:
            self._raise_provider_error(error)

    @staticmethod
    def _messages(command: GenerateTextCommand) -> list[BaseMessage]:
        messages: list[BaseMessage] = []
        for message in command.messages:
            if message.role == "user":
                messages.append(HumanMessage(content=message.content))
            elif message.role == "assistant":
                messages.append(AIMessage(content=message.content))
            else:
                messages.append(SystemMessage(content=message.content))
        return messages

    @staticmethod
    def _options(command: GenerateTextCommand) -> dict[str, Any]:
        options: dict[str, Any] = {}
        if command.options.temperature is not None:
            options["temperature"] = command.options.temperature
        if command.options.max_output_tokens is not None:
            max_output_tokens = command.options.max_output_tokens
            options["max_tokens"] = max_output_tokens
            options["extra_body"] = {
                "reasoning_budget": min(
                    MAX_NVIDIA_REASONING_BUDGET,
                    max(1, max_output_tokens // 8),
                )
            }
        return options

    def _provider_model_id(self, metadata: dict[str, Any] | None) -> str:
        if metadata is None:
            return self._model_id
        return str(metadata.get("model_name", metadata.get("model", self._model_id)))

    def _raise_provider_error(self, error: Exception) -> NoReturn:
        status_code = getattr(error, "status_code", None)
        request_id = getattr(error, "request_id", None)
        logger.warning(
            "NVIDIA generation request failed",
            extra={
                "provider": "nvidia",
                "model_id": self._model_id,
                "upstream_status_code": (
                    status_code if isinstance(status_code, int) else None
                ),
                "upstream_request_id": (
                    request_id if isinstance(request_id, str) else None
                ),
                "exception_type": type(error).__name__,
            },
        )
        if status_code == 429:
            raise GenerationRateLimitedError from error
        if status_code == 410:
            raise GenerationEndpointGoneError from error
        if isinstance(status_code, int) and 400 <= status_code < 500:
            raise InvalidGenerationRequestError from error
        if isinstance(status_code, int) and status_code >= 500:
            raise GenerationUnavailableError from error
        raise GenerationError from error

    @staticmethod
    def _text_content(content: Any) -> str:
        text = NvidiaLanguageModel._chunk_text(content)
        if text:
            return text
        raise GenerationError

    @staticmethod
    def _chunk_text(content: Any) -> str:
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            return "".join(
                block["text"]
                for block in content
                if isinstance(block, dict)
                and block.get("type") == "text"
                and isinstance(block.get("text"), str)
            )
        return ""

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

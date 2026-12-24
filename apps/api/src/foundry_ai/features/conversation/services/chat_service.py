"""Application use cases for grounded chat responses."""

import logging
from collections.abc import AsyncIterator
from dataclasses import dataclass
from time import perf_counter
from uuid import UUID

from foundry_ai.features.conversation.exceptions.exceptions import (
    ConversationNotFoundError,
    ExternalProcessingApprovalRequiredError,
)
from foundry_ai.features.conversation.models.conversation import Conversation
from foundry_ai.features.conversation.models.message import Message
from foundry_ai.features.conversation.models.message_role import MessageRole
from foundry_ai.features.conversation.schemas.chat import ChatResponse
from foundry_ai.features.conversation.schemas.conversation import ConversationSummary
from foundry_ai.features.conversation.schemas.message import MessageResponse
from foundry_ai.features.conversation.schemas.source import ChatSource
from foundry_ai.features.conversation.services.chat_prompt import (
    MAX_CHAT_PASSAGES,
    build_chat_command,
)
from foundry_ai.features.conversation.services.conversation_service import (
    ConversationService,
)
from foundry_ai.features.generation.contracts import GenerateTextCommand
from foundry_ai.features.generation.errors import GenerationError
from foundry_ai.features.generation.service import GenerateText
from foundry_ai.features.knowledge.service import (
    KnowledgeService,
    RetrievedPassage,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class PreparedChatMessage:
    conversation: Conversation
    user_message: Message
    sources: list[ChatSource]
    command: GenerateTextCommand


class ChatService:
    """Coordinate retrieval, generation, and message persistence for chat."""

    def __init__(
        self,
        conversation_service: ConversationService,
        knowledge_service: KnowledgeService,
    ) -> None:
        self.conversation_service = conversation_service
        self.knowledge_service = knowledge_service

    async def prepare_message(
        self,
        conversation_id: UUID,
        message: str,
        *,
        approve_external_processing: bool,
        external_provider: bool,
    ) -> PreparedChatMessage:
        conversation = await self.conversation_service.get_conversation(conversation_id)
        if conversation is None:
            raise ConversationNotFoundError(conversation_id)

        passages = (await self.knowledge_service.retrieve(message))[:MAX_CHAT_PASSAGES]
        if passages and external_provider and not approve_external_processing:
            raise ExternalProcessingApprovalRequiredError

        user_message = await self.conversation_service.add_message_to_conversation(
            conversation_id=conversation_id,
            role=MessageRole.USER,
            content=message,
        )
        history = await self.conversation_service.get_conversation_messages(
            conversation_id
        )
        if not conversation.title:
            first_user_message = next(
                (item for item in history if item.role is MessageRole.USER),
                None,
            )
            if first_user_message is not None:
                conversation_service = self.conversation_service
                conversation = await conversation_service.update_conversation_title(
                    conversation_id,
                    _conversation_title(first_user_message.content),
                )
        return PreparedChatMessage(
            conversation=conversation,
            user_message=user_message,
            sources=_sources_from_passages(passages),
            command=build_chat_command(history, passages),
        )

    async def persist_user_message(self) -> None:
        """Commit the user turn before opening a streaming response."""
        await self.conversation_service.session.commit()

    async def complete(
        self,
        prepared: PreparedChatMessage,
        generation_service: GenerateText,
    ) -> ChatResponse:
        generated = await generation_service.execute(prepared.command)
        return await self._save_assistant_response(
            prepared,
            generated.text,
            generated.model_id,
        )

    async def stream(
        self,
        prepared: PreparedChatMessage,
        generation_service: GenerateText,
    ) -> AsyncIterator[dict[str, object]]:
        """Yield response deltas and a completion event while persisting the answer."""
        prompt_characters = sum(
            len(message.content) for message in prepared.command.messages
        )
        generation_started = perf_counter()
        first_token_at: float | None = None
        logger.info(
            "Chat generation started",
            extra={
                "model_id": generation_service.model_id,
                "prompt_characters": prompt_characters,
                "source_count": len(prepared.sources),
            },
        )

        response_parts: list[str] = []
        try:
            async for text in generation_service.stream(prepared.command):
                if not text:
                    continue
                if first_token_at is None:
                    first_token_at = perf_counter()
                    logger.info(
                        "First chat token generated",
                        extra={
                            "model_id": generation_service.model_id,
                            "time_to_first_token_ms": round(
                                (first_token_at - generation_started) * 1000, 2
                            ),
                        },
                    )
                response_parts.append(text)
                yield {"type": "delta", "text": text}
        except GenerationError as error:
            logger.warning(
                "Chat generation failed",
                extra={
                    "model_id": generation_service.model_id,
                    "problem_type": error.problem_type,
                    "generation_duration_ms": round(
                        (perf_counter() - generation_started) * 1000, 2
                    ),
                    "time_to_first_token_ms": _time_to_first_token_ms(
                        first_token_at, generation_started
                    ),
                },
            )
            yield {
                "type": "error",
                "detail": error.detail,
                "code": error.problem_type,
            }
            return

        response_text = "".join(response_parts)
        if not response_text:
            logger.warning(
                "Chat generation returned no user-visible content",
                extra={
                    "model_id": generation_service.model_id,
                    "problem_type": "generation-empty-response",
                    "generation_duration_ms": round(
                        (perf_counter() - generation_started) * 1000, 2
                    ),
                    "time_to_first_token_ms": _time_to_first_token_ms(
                        first_token_at, generation_started
                    ),
                },
            )
            yield {
                "type": "error",
                "detail": "The model returned an empty response.",
                "code": "generation-empty-response",
            }
            return

        logger.info(
            "Chat generation completed",
            extra={
                "model_id": generation_service.model_id,
                "generation_duration_ms": round(
                    (perf_counter() - generation_started) * 1000, 2
                ),
                "time_to_first_token_ms": _time_to_first_token_ms(
                    first_token_at, generation_started
                ),
                "output_characters": len(response_text),
            },
        )
        response = await self._save_assistant_response(
            prepared,
            response_text,
            generation_service.model_id,
        )
        yield {"type": "complete", "response": response.model_dump(mode="json")}

    async def _save_assistant_response(
        self,
        prepared: PreparedChatMessage,
        content: str,
        model_id: str,
    ) -> ChatResponse:
        assistant_message = await self.conversation_service.add_message_to_conversation(
            conversation_id=prepared.conversation.id,
            role=MessageRole.ASSISTANT,
            content=content,
            model_id=model_id,
        )
        assistant_message.sources = [
            source.model_dump(mode="json") for source in prepared.sources
        ]
        await self.conversation_service.session.commit()
        return ChatResponse(
            conversation=ConversationSummary.model_validate(prepared.conversation),
            user_message=MessageResponse.model_validate(prepared.user_message),
            assistant_message=MessageResponse.model_validate(assistant_message),
        )


def _sources_from_passages(passages: list[RetrievedPassage]) -> list[ChatSource]:
    sources: dict[UUID, ChatSource] = {}
    for passage in passages:
        if passage.document_id not in sources:
            sources[passage.document_id] = ChatSource(
                document_id=passage.document_id,
                document=passage.document,
                similarity=passage.similarity,
                excerpt=passage.content,
            )
    return list(sources.values())


def _conversation_title(message: str) -> str:
    normalized = " ".join(message.split())
    return f"{normalized[:79]}…" if len(normalized) > 80 else normalized


def _time_to_first_token_ms(
    first_token_at: float | None,
    generation_started: float,
) -> float | None:
    if first_token_at is None:
        return None
    return round((first_token_at - generation_started) * 1000, 2)

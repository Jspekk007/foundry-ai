"""Dependency providers and HTTP-facing model selection for conversations."""

from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from foundry_ai.core.database.dependencies import get_db
from foundry_ai.features.conversation.services.chat_service import ChatService
from foundry_ai.features.conversation.services.conversation_service import (
    ConversationService,
)
from foundry_ai.features.generation.service import GenerateText
from foundry_ai.features.knowledge.dependencies import get_knowledge_service
from foundry_ai.features.knowledge.service import KnowledgeService


def get_conversation_service(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ConversationService:
    return ConversationService(session)


def get_generation_service(request: Request) -> GenerateText:
    service = getattr(request.app.state, "generation_service", None)
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Generation service is not available.",
        )
    return service


def get_chat_service(
    conversation_service: Annotated[
        ConversationService, Depends(get_conversation_service)
    ],
    knowledge_service: Annotated[KnowledgeService, Depends(get_knowledge_service)],
) -> ChatService:
    return ChatService(conversation_service, knowledge_service)


def select_generation_service(
    request: Request,
    default_service: GenerateText,
    requested_model_id: str | None,
) -> GenerateText:
    if requested_model_id is None or requested_model_id == default_service.model_id:
        return default_service

    services: dict[str, GenerateText] = getattr(
        request.app.state,
        "generation_services",
        {},
    )
    service = services.get(requested_model_id)
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The selected model is not configured.",
        )
    return service


def external_provider_requires_approval(request: Request) -> bool:
    settings = request.app.state.settings
    if settings.generation_provider == "nvidia":
        return True
    if settings.generation_provider != "ollama" or settings.ollama_base_url is None:
        return False
    return settings.ollama_base_url.host.lower() not in {
        "localhost",
        "127.0.0.1",
        "::1",
    }

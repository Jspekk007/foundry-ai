"""HTTP endpoints for conversation management."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from foundry_ai.core.database.dependencies import get_db
from foundry_ai.features.conversation.exceptions.exceptions import (
    ConversationNotFoundError,
)
from foundry_ai.features.conversation.models.message_role import MessageRole
from foundry_ai.features.conversation.schemas.chat import ChatRequest, ChatResponse
from foundry_ai.features.conversation.schemas.conversation import (
    ConversationDetail,
    ConversationListResponse,
    ConversationSummary,
)
from foundry_ai.features.conversation.schemas.message import MessageResponse
from foundry_ai.features.conversation.services.conversation_service import (
    ConversationService,
)
from foundry_ai.features.generation.contracts import (
    GenerateTextCommand,
    GenerationOptions,
    PromptMessage,
)
from foundry_ai.features.generation.service import GenerateText

router = APIRouter(prefix="/api/v1/conversations", tags=["conversations"])


def get_conversation_service(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ConversationService:
    return ConversationService(session)


def get_generation_service(
    request: Request,
) -> GenerateText:
    service = getattr(request.app.state, "generation_service", None)
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Generation service is not available.",
        )
    return service


@router.post(
    "",
    response_model=ConversationSummary,
    status_code=status.HTTP_201_CREATED,
)
async def create_conversation(
    session: Annotated[AsyncSession, Depends(get_db)],
    title: str | None = None,
) -> ConversationSummary:
    """Create a new conversation."""
    service = get_conversation_service(session)
    conversation = await service.create_conversation(title=title)
    return ConversationSummary.model_validate(conversation)


@router.get("", response_model=ConversationListResponse)
async def list_conversations(
    session: Annotated[AsyncSession, Depends(get_db)],
    limit: int = 50,
    offset: int = 0,
) -> ConversationListResponse:
    """List conversations with pagination."""
    service = get_conversation_service(session)
    conversations = await service.list_conversations(limit=limit, offset=offset)
    return ConversationListResponse(
        items=[ConversationSummary.model_validate(c) for c in conversations]
    )


@router.get("/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(
    conversation_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ConversationDetail:
    """Get a conversation with all its messages."""
    service = get_conversation_service(session)
    try:
        messages = await service.get_conversation_messages(conversation_id)
    except ConversationNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e

    return ConversationDetail(
        messages=[MessageResponse.model_validate(m) for m in messages]
    )


@router.post(
    "/{conversation_id}/messages",
    response_model=ChatResponse,
)
async def send_message(
    conversation_id: UUID,
    body: ChatRequest,
    conversation_service: Annotated[
        ConversationService, Depends(get_conversation_service)
    ],
    generation_service: Annotated[GenerateText, Depends(get_generation_service)],
) -> ChatResponse:
    """Send a message in a conversation and get AI response."""
    # Verify conversation exists
    conversation = await conversation_service.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conversation {conversation_id} not found.",
        )

    # Add user message
    user_message = await conversation_service.add_message_to_conversation(
        conversation_id=conversation_id,
        role=MessageRole.USER,
        content=body.message,
    )

    # Get conversation history for context
    messages = await conversation_service.get_conversation_messages(conversation_id)

    # Build prompt with conversation history
    prompt_messages = [
        PromptMessage(role=m.role.value, content=m.content) for m in messages
    ]

    # Generate AI response
    command = GenerateTextCommand(
        messages=tuple(prompt_messages),
        options=GenerationOptions(),
    )
    result = await generation_service.execute(command)

    # Add assistant message
    assistant_message = await conversation_service.add_message_to_conversation(
        conversation_id=conversation_id,
        role=MessageRole.ASSISTANT,
        content=result.text,
        model_id=result.model_id,
    )

    return ChatResponse(
        conversation=ConversationSummary.model_validate(conversation),
        user_message=MessageResponse.model_validate(user_message),
        assistant_message=MessageResponse.model_validate(assistant_message),
    )


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    """Delete a conversation."""
    service = get_conversation_service(session)
    conversation = await service.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conversation {conversation_id} not found.",
        )

    await service.conversation_repository.delete(conversation_id)

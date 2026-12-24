"""HTTP endpoints for conversation history and feedback."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from foundry_ai.features.conversation.dependencies import get_conversation_service
from foundry_ai.features.conversation.exceptions.exceptions import (
    ConversationNotFoundError,
    MessageNotFoundError,
)
from foundry_ai.features.conversation.schemas.conversation import (
    ConversationDetail,
    ConversationListResponse,
    ConversationSummary,
)
from foundry_ai.features.conversation.schemas.feedback import (
    FeedbackRequest,
    FeedbackResponse,
)
from foundry_ai.features.conversation.schemas.message import MessageResponse
from foundry_ai.features.conversation.services.conversation_service import (
    ConversationService,
)

router = APIRouter(prefix="/api/v1/conversations", tags=["conversations"])


@router.post(
    "",
    response_model=ConversationSummary,
    status_code=status.HTTP_201_CREATED,
)
async def create_conversation(
    service: Annotated[ConversationService, Depends(get_conversation_service)],
    title: str | None = None,
) -> ConversationSummary:
    """Create a new conversation."""
    conversation = await service.create_conversation(title=title)
    return ConversationSummary.model_validate(conversation)


@router.get("", response_model=ConversationListResponse)
async def list_conversations(
    service: Annotated[ConversationService, Depends(get_conversation_service)],
    limit: int = 50,
    offset: int = 0,
) -> ConversationListResponse:
    """List conversations with pagination."""
    conversations = await service.list_conversations(limit=limit, offset=offset)
    return ConversationListResponse(
        items=[ConversationSummary.model_validate(item) for item in conversations]
    )


@router.get("/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(
    conversation_id: UUID,
    service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> ConversationDetail:
    """Get a conversation with all its messages."""
    try:
        messages = await service.get_conversation_messages(conversation_id)
    except ConversationNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error

    return ConversationDetail(
        messages=[MessageResponse.model_validate(message) for message in messages]
    )


@router.put(
    "/{conversation_id}/messages/{message_id}/feedback",
    response_model=FeedbackResponse,
)
async def submit_message_feedback(
    conversation_id: UUID,
    message_id: UUID,
    body: FeedbackRequest,
    service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> FeedbackResponse:
    try:
        feedback = await service.save_message_feedback(
            conversation_id=conversation_id,
            message_id=message_id,
            useful=body.useful,
            comment=body.comment,
        )
    except MessageNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error

    return FeedbackResponse.model_validate(feedback)


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: UUID,
    service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> None:
    """Delete a conversation and its messages."""
    try:
        await service.delete_conversation(conversation_id)
    except ConversationNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error

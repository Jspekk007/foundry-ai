"""HTTP endpoints for grounded chat requests and streamed responses."""

import json
from collections.abc import AsyncIterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from foundry_ai.features.conversation.dependencies import (
    external_provider_requires_approval,
    get_chat_service,
    get_generation_service,
    select_generation_service,
)
from foundry_ai.features.conversation.exceptions.exceptions import (
    ConversationNotFoundError,
    ExternalProcessingApprovalRequiredError,
)
from foundry_ai.features.conversation.schemas.chat import ChatRequest, ChatResponse
from foundry_ai.features.conversation.schemas.message import MessageResponse
from foundry_ai.features.conversation.services.chat_service import (
    ChatService,
    PreparedChatMessage,
)
from foundry_ai.features.generation.service import GenerateText
from foundry_ai.features.knowledge.service import KnowledgeDependenciesUnavailable

router = APIRouter(prefix="/api/v1/conversations", tags=["conversations"])


@router.post("/{conversation_id}/messages", response_model=ChatResponse)
async def send_message(
    conversation_id: UUID,
    body: ChatRequest,
    chat_service: Annotated[ChatService, Depends(get_chat_service)],
    generation_service: Annotated[GenerateText, Depends(get_generation_service)],
    request: Request,
) -> ChatResponse:
    """Generate and persist a grounded answer to one conversation message."""
    selected_service = select_generation_service(
        request,
        generation_service,
        body.model_id,
    )
    prepared = await _prepare_chat_message(chat_service, conversation_id, body, request)
    return await chat_service.complete(prepared, selected_service)


@router.post("/{conversation_id}/messages/stream")
async def stream_message(
    conversation_id: UUID,
    body: ChatRequest,
    chat_service: Annotated[ChatService, Depends(get_chat_service)],
    generation_service: Annotated[GenerateText, Depends(get_generation_service)],
    request: Request,
) -> StreamingResponse:
    """Stream chat response events as newline-delimited JSON."""
    selected_service = select_generation_service(
        request,
        generation_service,
        body.model_id,
    )
    prepared = await _prepare_chat_message(chat_service, conversation_id, body, request)
    await chat_service.persist_user_message()

    async def events() -> AsyncIterator[str]:
        yield _encode_event(
            {
                "type": "start",
                "user_message": MessageResponse.model_validate(
                    prepared.user_message
                ).model_dump(mode="json"),
            }
        )
        yield _encode_event(
            {"type": "status", "message": "Waiting for the model response..."}
        )
        async for event in chat_service.stream(prepared, selected_service):
            yield _encode_event(event)

    return StreamingResponse(
        events(),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",
        },
    )


async def _prepare_chat_message(
    chat_service: ChatService,
    conversation_id: UUID,
    body: ChatRequest,
    request: Request,
) -> PreparedChatMessage:
    try:
        return await chat_service.prepare_message(
            conversation_id,
            body.message,
            approve_external_processing=body.approve_external_processing,
            external_provider=external_provider_requires_approval(request),
        )
    except ConversationNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except ExternalProcessingApprovalRequiredError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "external_approval_required",
                "message": str(error),
            },
        ) from error
    except KnowledgeDependenciesUnavailable as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error


def _encode_event(event: dict[str, object]) -> str:
    return json.dumps(event, separators=(",", ":")) + "\n"

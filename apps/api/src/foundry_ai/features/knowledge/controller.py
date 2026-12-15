"""HTTP endpoints for the shared company knowledge base."""

from typing import Annotated, NoReturn
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from foundry_ai.features.knowledge.dependencies import get_knowledge_service
from foundry_ai.features.knowledge.models import KnowledgeDocument
from foundry_ai.features.knowledge.schemas import KnowledgeDocumentResponse
from foundry_ai.features.knowledge.service import (
    MAX_UPLOAD_BYTES,
    DocumentTooLargeError,
    InvalidDocumentError,
    KnowledgeDependenciesUnavailable,
    KnowledgeError,
    KnowledgeService,
    UnsupportedDocumentError,
)

router = APIRouter(prefix="/api/v1/knowledge/documents", tags=["knowledge"])


def _raise_knowledge_http_error(error: KnowledgeError) -> NoReturn:
    if isinstance(error, DocumentTooLargeError):
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=str(error),
        ) from error
    if isinstance(error, UnsupportedDocumentError):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=str(error),
        ) from error
    if isinstance(error, InvalidDocumentError):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error
    if isinstance(error, KnowledgeDependenciesUnavailable):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="The knowledge operation could not be completed.",
    ) from error


@router.get("", response_model=list[KnowledgeDocumentResponse])
async def list_documents(
    service: Annotated[KnowledgeService, Depends(get_knowledge_service)],
) -> list[KnowledgeDocument]:
    return await service.list_documents()


@router.post(
    "",
    response_model=KnowledgeDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: Annotated[UploadFile, File()],
    service: Annotated[KnowledgeService, Depends(get_knowledge_service)],
) -> KnowledgeDocument:
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    try:
        return await service.upload_document(
            filename=file.filename or "",
            content_type=file.content_type,
            content=content,
        )
    except (
        InvalidDocumentError,
        DocumentTooLargeError,
        KnowledgeDependenciesUnavailable,
        UnsupportedDocumentError,
    ) as error:
        _raise_knowledge_http_error(error)
        raise


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: UUID,
    service: Annotated[KnowledgeService, Depends(get_knowledge_service)],
) -> None:
    try:
        deleted = await service.delete_document(document_id)
    except KnowledgeDependenciesUnavailable as error:
        _raise_knowledge_http_error(error)
        raise
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Knowledge document {document_id} not found.",
        )

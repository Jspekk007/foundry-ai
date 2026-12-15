"""HTTP dependency providers for the knowledge feature."""

from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from foundry_ai.core.database.dependencies import get_db
from foundry_ai.features.knowledge.service import KnowledgeService


def get_knowledge_service(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> KnowledgeService:
    return KnowledgeService(
        session=session,
        storage_path=request.app.state.settings.knowledge_storage_path,
    )

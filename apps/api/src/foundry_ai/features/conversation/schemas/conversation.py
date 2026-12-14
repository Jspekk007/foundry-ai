from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from foundry_ai.features.conversation.schemas.message import MessageResponse


class ConversationSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str | None = None
    created_at: datetime
    updated_at: datetime


class ConversationListResponse(BaseModel):
    items: list[ConversationSummary]


class ConversationDetail(BaseModel):
    messages: list[MessageResponse]

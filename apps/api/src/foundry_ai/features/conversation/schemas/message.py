from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import UUID

from foundry_ai.features.conversation.models.message_role import MessageRole
from foundry_ai.features.conversation.models.message_status import MessageStatus


class MessageCreate(BaseModel):
    content: str = Field(min_length=1)


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    conversation_id: UUID
    role: MessageRole
    status: MessageStatus
    content: str
    model_id: str | None = None
    usage: dict[str, Any] | None = None
    created_at: datetime

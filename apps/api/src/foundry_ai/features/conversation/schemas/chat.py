from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from foundry_ai.features.conversation.schemas.conversation import ConversationSummary
from foundry_ai.features.conversation.schemas.message import MessageResponse


class ChatRequest(BaseModel):
    conversation_id: UUID | None = None
    message: str = Field(min_length=1, max_length=32_000)
    model_id: str | None = Field(default=None, min_length=1, max_length=255)
    approve_external_processing: bool = False

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Message cannot be empty.")

        return value


class ChatResponse(BaseModel):
    conversation: ConversationSummary
    user_message: MessageResponse
    assistant_message: MessageResponse

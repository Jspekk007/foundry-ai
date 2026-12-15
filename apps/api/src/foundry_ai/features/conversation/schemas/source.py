from uuid import UUID

from pydantic import BaseModel, Field


class ChatSource(BaseModel):
    document_id: UUID
    document: str
    similarity: float = Field(ge=0, le=1)
    excerpt: str | None = None

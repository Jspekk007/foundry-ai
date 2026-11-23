import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from foundry_ai.features.conversation.models.conversation import Conversation


class ConversationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, title: str | None = None) -> Conversation:
        conversation = Conversation(title=title)

        self.session.add(conversation)
        await self.session.flush()

        return conversation

    async def get_by_id(self, conversation_id: uuid.UUID) -> Conversation | None:
        statement = select(Conversation).where(Conversation.id == conversation_id)

        result = await self.session.execute(statement)

        return result.scalar_one_or_none()

    async def list_all(self) -> list[Conversation]:
        statement = select(Conversation).order_by(
            Conversation.updated_at.desc(), Conversation.id
        )

        result = await self.session.execute(statement)

        return list(result.scalars().all())

    async def delete(self, conversation: Conversation) -> None:
        await self.session.delete(conversation)

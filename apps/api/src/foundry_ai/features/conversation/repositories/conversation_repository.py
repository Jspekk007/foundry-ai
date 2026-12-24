import uuid
from datetime import UTC, datetime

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

    async def get_all(
        self,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Conversation]:
        statement = (
            select(Conversation)
            .order_by(Conversation.updated_at.desc(), Conversation.id.asc())
            .limit(limit)
            .offset(offset)
        )

        result = await self.session.execute(statement)

        return list(result.scalars().all())

    async def update_title(
        self,
        conversation: Conversation,
        title: str,
    ) -> Conversation:
        conversation.title = title

        await self.session.flush()

        return conversation

    async def touch(self, conversation: Conversation) -> None:
        conversation.updated_at = datetime.now(UTC)

        await self.session.flush()

    async def delete(self, conversation_id: uuid.UUID) -> bool:
        conversation = await self.get_by_id(conversation_id)
        if conversation is not None:
            await self.session.delete(conversation)
            await self.session.flush()
            return True
        return False

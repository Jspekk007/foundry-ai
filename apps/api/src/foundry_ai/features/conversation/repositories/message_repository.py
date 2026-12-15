import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from foundry_ai.features.conversation.models.message import Message
from foundry_ai.features.conversation.models.message_feedback import MessageFeedback
from foundry_ai.features.conversation.models.message_role import MessageRole


class MessageRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        conversation_id: uuid.UUID,
        role: MessageRole,
        content: str,
        model_id: str | None = None,
        usage: dict[str, Any] | None = None,
    ) -> Message:
        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            model_id=model_id,
            feedback=None,
        )

        self.session.add(message)
        await self.session.flush()

        return message

    async def get_by_conversation(
        self,
        conversation_id: uuid.UUID,
    ) -> list[Message]:
        statement = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .options(selectinload(Message.feedback))
            .order_by(Message.created_at.asc(), Message.id.asc())
        )

        result = await self.session.execute(statement)

        return list(result.scalars().all())

    async def get_by_id(self, message_id: uuid.UUID) -> Message | None:
        statement = (
            select(Message)
            .where(Message.id == message_id)
            .options(selectinload(Message.feedback))
        )
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def create_feedback(
        self,
        message: Message,
        useful: bool,
        comment: str | None,
    ) -> MessageFeedback:
        feedback = MessageFeedback(
            message_id=message.id,
            useful=useful,
            comment=comment,
        )
        message.feedback = feedback
        self.session.add(feedback)
        await self.session.flush()
        return feedback

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from foundry_ai.features.conversation.exceptions.exceptions import (
    ConversationNotFoundError,
    MessageNotFoundError,
)
from foundry_ai.features.conversation.models.conversation import Conversation
from foundry_ai.features.conversation.models.message import Message
from foundry_ai.features.conversation.models.message_feedback import MessageFeedback
from foundry_ai.features.conversation.models.message_role import MessageRole
from foundry_ai.features.conversation.repositories.conversation_repository import (
    ConversationRepository,
)
from foundry_ai.features.conversation.repositories.message_repository import (
    MessageRepository,
)


class ConversationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.conversation_repository = ConversationRepository(session)
        self.message_repository = MessageRepository(session)

    async def create_conversation(
        self,
        title: str | None = None,
    ) -> Conversation:
        async with self.session.begin():
            created_conversation = await self.conversation_repository.create(
                title=title
            )

            return created_conversation

    async def get_conversation(self, conversation_id: UUID) -> Conversation | None:
        return await self.conversation_repository.get_by_id(conversation_id)

    async def list_conversations(
        self, limit: int = 50, offset: int = 0
    ) -> list[Conversation]:
        return await self.conversation_repository.get_all(
            offset=offset,
            limit=limit,
        )

    async def delete_conversation(self, conversation_id: UUID) -> None:
        deleted = await self.conversation_repository.delete(conversation_id)
        if not deleted:
            raise ConversationNotFoundError(conversation_id)

        await self.session.commit()

    async def update_conversation_title(
        self,
        conversation_id: UUID,
        title: str,
    ) -> Conversation:
        conversation = await self.conversation_repository.get_by_id(conversation_id)
        if conversation is None:
            raise ConversationNotFoundError(conversation_id)
        return await self.conversation_repository.update_title(conversation, title)

    async def add_message_to_conversation(
        self,
        conversation_id: UUID,
        role: MessageRole,
        content: str,
        model_id: str | None = None,
    ) -> Message:
        conversation = await self.conversation_repository.get_by_id(conversation_id)

        if conversation is None:
            raise ConversationNotFoundError(conversation_id)

        created_message = await self.message_repository.create(
            conversation_id=conversation_id,
            role=role,
            content=content,
            model_id=model_id,
        )

        return created_message

    async def get_conversation_messages(self, conversation_id: UUID) -> list[Message]:
        conversation = await self.conversation_repository.get_by_id(conversation_id)

        if conversation is None:
            raise ConversationNotFoundError(conversation_id)

        return await self.message_repository.get_by_conversation(conversation_id)

    async def save_message_feedback(
        self,
        conversation_id: UUID,
        message_id: UUID,
        useful: bool,
        comment: str | None,
    ) -> MessageFeedback:
        message = await self.message_repository.get_by_id(message_id)
        if message is None or message.conversation_id != conversation_id:
            raise MessageNotFoundError(message_id)
        if message.role is not MessageRole.ASSISTANT:
            raise ValueError("Feedback can only be submitted for assistant messages.")

        if message.feedback is None:
            feedback = await self.message_repository.create_feedback(
                message=message,
                useful=useful,
                comment=comment,
            )
        else:
            feedback = message.feedback
            feedback.useful = useful
            feedback.comment = comment

        await self.session.commit()
        return feedback

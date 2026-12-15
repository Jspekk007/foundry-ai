from datetime import UTC, datetime
from uuid import UUID

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from foundry_ai.features.conversation.exceptions.exceptions import (
    ConversationNotFoundError,
)
from foundry_ai.features.conversation.models.message_role import MessageRole
from foundry_ai.features.conversation.services.conversation_service import (
    ConversationService,
)


class TestConversationService:
    async def test_create_conversation(
        self,
        db_session: AsyncSession,
    ) -> None:
        conversation_service = ConversationService(db_session)

        conversation = await conversation_service.create_conversation(
            title="Another Conversation"
        )

        assert conversation.id is not None
        assert conversation.title == "Another Conversation"

    async def test_retrieve_conversation_by_id(
        self,
        db_session: AsyncSession,
    ) -> None:
        conversation_service = ConversationService(db_session)

        conversation = await conversation_service.create_conversation(
            title="Retrieve Conversation"
        )

        retrieved_conversation = await conversation_service.get_conversation(
            conversation.id
        )

        assert retrieved_conversation is not None
        assert retrieved_conversation.id == conversation.id
        assert retrieved_conversation.title == "Retrieve Conversation"

    async def test_retrieve_conversation_by_id_not_found(
        self,
        db_session: AsyncSession,
    ) -> None:
        conversationService = ConversationService(db_session)

        retrieved_conversation = await conversationService.get_conversation(
            UUID("00000000-0000-0000-0000-000000000000")
        )

        assert retrieved_conversation is None

    async def test_list_conversations(self, db_session: AsyncSession) -> None:
        conversation_service = ConversationService(db_session)

        first_conversation = await conversation_service.create_conversation(
            title="Conversation 1"
        )
        second_conversation = await conversation_service.create_conversation(
            title="Conversation 2"
        )
        first_conversation.updated_at = datetime(2026, 1, 1, tzinfo=UTC)
        second_conversation.updated_at = datetime(2026, 1, 2, tzinfo=UTC)
        await db_session.flush()

        conversations = await conversation_service.list_conversations()

        assert len(conversations) == 2
        assert conversations[0].title == "Conversation 2"
        assert conversations[1].title == "Conversation 1"

    async def test_list_conversation_with_pagination(
        self,
        db_session: AsyncSession,
    ) -> None:
        conversation_service = ConversationService(db_session)

        for index in range(5):
            await conversation_service.create_conversation(
                title=f"Conversation {index + 1}"
            )

        conversations = await conversation_service.list_conversations(limit=2, offset=1)
        assert len(conversations) == 2

    async def test_add_message_to_conversation(self, db_session: AsyncSession) -> None:
        conversation_service = ConversationService(db_session)

        conversation = await conversation_service.create_conversation(
            title="Conversation with Messages"
        )

        message = await conversation_service.add_message_to_conversation(
            conversation_id=conversation.id,
            role=MessageRole.USER,
            content="Hello, how are you?",
        )

        assert message.id is not None
        assert message.conversation_id == conversation.id
        assert message.role == MessageRole.USER
        assert message.content == "Hello, how are you?"

    async def test_list_conversation_messages(self, db_session: AsyncSession) -> None:
        conversation_service = ConversationService(db_session)

        conversation = await conversation_service.create_conversation(
            title="Conversation with Messages"
        )

        await conversation_service.add_message_to_conversation(
            conversation_id=conversation.id,
            role=MessageRole.USER,
            content="Hello, how are you?",
        )
        await conversation_service.add_message_to_conversation(
            conversation_id=conversation.id,
            role=MessageRole.ASSISTANT,
            content="I'm good, thank you!",
        )

        messages = await conversation_service.get_conversation_messages(conversation.id)

        assert len(messages) == 2
        assert messages[0].role == MessageRole.USER
        assert messages[0].content == "Hello, how are you?"
        assert messages[1].role == MessageRole.ASSISTANT
        assert messages[1].content == "I'm good, thank you!"

    async def test_list_conversation_messages_not_found(
        self,
        db_session: AsyncSession,
    ) -> None:
        conversation_service = ConversationService(db_session)

        with pytest.raises(ConversationNotFoundError):
            await conversation_service.get_conversation_messages(
                UUID("00000000-0000-0000-0000-000000000000")
            )

    async def test_feedback_can_be_updated_for_assistant_message(
        self,
        db_session: AsyncSession,
    ) -> None:
        service = ConversationService(db_session)
        conversation = await service.create_conversation()
        message = await service.add_message_to_conversation(
            conversation_id=conversation.id,
            role=MessageRole.ASSISTANT,
            content="Grounded answer",
        )

        first_feedback = await service.save_message_feedback(
            conversation_id=conversation.id,
            message_id=message.id,
            useful=True,
            comment="",
        )
        updated_feedback = await service.save_message_feedback(
            conversation_id=conversation.id,
            message_id=message.id,
            useful=False,
            comment="The source did not support this.",
        )

        assert first_feedback.id == updated_feedback.id
        assert updated_feedback.useful is False
        assert updated_feedback.comment == "The source did not support this."

        messages = await service.get_conversation_messages(conversation.id)
        assert messages[0].feedback is not None
        assert messages[0].feedback.useful is False

    async def test_feedback_rejects_user_messages(
        self,
        db_session: AsyncSession,
    ) -> None:
        service = ConversationService(db_session)
        conversation = await service.create_conversation()
        message = await service.add_message_to_conversation(
            conversation_id=conversation.id,
            role=MessageRole.USER,
            content="Question",
        )

        with pytest.raises(ValueError, match="assistant messages"):
            await service.save_message_feedback(
                conversation_id=conversation.id,
                message_id=message.id,
                useful=True,
                comment=None,
            )

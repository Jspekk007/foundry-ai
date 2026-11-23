"""Integration tests for MessageRepository."""

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from foundry_ai.features.conversation.models.message_role import MessageRole
from foundry_ai.features.conversation.repositories.conversation_repository import (
    ConversationRepository,
)
from foundry_ai.features.conversation.repositories.message_repository import (
    MessageRepository,
)


@pytest.mark.asyncio
async def test_create_message(db_session: AsyncSession) -> None:
    conversation_repository = ConversationRepository(db_session)
    message_repository = MessageRepository(db_session)

    conversation = await conversation_repository.create()

    message = await message_repository.create(
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content="Hello, Foundry!",
    )

    assert message.id is not None
    assert isinstance(message.id, uuid.UUID)
    assert message.conversation_id == conversation.id
    assert message.role == "user"
    assert message.content == "Hello, Foundry!"
    assert message.model_id is None
    assert message.created_at is not None


@pytest.mark.asyncio
async def test_create_message_with_model_id(
    db_session: AsyncSession,
) -> None:
    conversation_repository = ConversationRepository(db_session)
    message_repository = MessageRepository(db_session)

    conversation = await conversation_repository.create()

    message = await message_repository.create(
        conversation_id=conversation.id,
        role=MessageRole.ASSISTANT,
        content="Hello!",
        model_id="qwen3:8b",
    )

    assert message.role == "assistant"
    assert message.model_id == "qwen3:8b"


@pytest.mark.asyncio
async def test_list_messages_by_conversation(
    db_session: AsyncSession,
) -> None:
    conversation_repository = ConversationRepository(db_session)
    message_repository = MessageRepository(db_session)

    conversation = await conversation_repository.create()

    await message_repository.create(
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content="First message",
    )
    await message_repository.create(
        conversation_id=conversation.id,
        role=MessageRole.ASSISTANT,
        content="Second message",
    )

    messages = await message_repository.list_by_conversation(conversation.id)

    assert len(messages) == 2
    assert [message.content for message in messages] == [
        "First message",
        "Second message",
    ]


@pytest.mark.asyncio
async def test_list_messages_returns_empty_list_for_unknown_conversation(
    db_session: AsyncSession,
) -> None:
    repository = MessageRepository(db_session)

    messages = await repository.list_by_conversation(uuid.uuid4())

    assert messages == []


@pytest.mark.asyncio
async def test_messages_are_isolated_by_conversation(
    db_session: AsyncSession,
) -> None:
    conversation_repository = ConversationRepository(db_session)
    message_repository = MessageRepository(db_session)

    first_conversation = await conversation_repository.create()
    second_conversation = await conversation_repository.create()

    await message_repository.create(
        conversation_id=first_conversation.id,
        role=MessageRole.USER,
        content="First conversation",
    )
    await message_repository.create(
        conversation_id=second_conversation.id,
        role=MessageRole.USER,
        content="Second conversation",
    )

    messages = await message_repository.list_by_conversation(first_conversation.id)

    assert len(messages) == 1
    assert messages[0].content == "First conversation"

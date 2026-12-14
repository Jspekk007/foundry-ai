"""Integration tests for conversation repositories."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from foundry_ai.features.conversation.models.message import Message
from foundry_ai.features.conversation.models.message_role import MessageRole
from foundry_ai.features.conversation.repositories.conversation_repository import (
    ConversationRepository,
)
from foundry_ai.features.conversation.repositories.message_repository import (
    MessageRepository,
)


@pytest.mark.asyncio
async def test_create_and_retrieve_conversation(
    db_session: AsyncSession,
) -> None:
    repository = ConversationRepository(db_session)

    conversation = await repository.create(title="Integration test")

    retrieved = await repository.get_by_id(conversation.id)

    assert retrieved is not None
    assert retrieved.id == conversation.id
    assert retrieved.title == "Integration test"


@pytest.mark.asyncio
async def test_messages_are_returned_in_chronological_order(
    db_session: AsyncSession,
) -> None:
    conversation_repository = ConversationRepository(db_session)
    message_repository = MessageRepository(db_session)

    conversation = await conversation_repository.create()

    first = await message_repository.create(
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content="First message",
    )

    second = await message_repository.create(
        conversation_id=conversation.id,
        role=MessageRole.ASSISTANT,
        content="Second message",
    )

    # Explicit timestamps make ordering deterministic.
    first.created_at = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)
    second.created_at = datetime(2026, 1, 1, 10, 1, tzinfo=UTC)

    await db_session.flush()

    messages = await message_repository.get_by_conversation(conversation.id)

    assert len(messages) == 2
    assert messages[0].content == "First message"
    assert messages[1].content == "Second message"


@pytest.mark.asyncio
async def test_deleting_conversation_cascades_to_messages(
    db_session: AsyncSession,
) -> None:
    conversation_repository = ConversationRepository(db_session)
    message_repository = MessageRepository(db_session)

    conversation = await conversation_repository.create()

    await message_repository.create(
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content="This message should be deleted",
    )

    await conversation_repository.delete(conversation.id)
    await db_session.flush()

    remaining_messages = await db_session.scalar(
        select(func.count())
        .select_from(Message)
        .where(Message.conversation_id == conversation.id)
    )

    assert remaining_messages == 0

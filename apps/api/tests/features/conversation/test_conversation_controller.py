from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

from foundry_ai.features.conversation.controllers.conversation_controller import (
    get_conversation_service,
    get_generation_service,
    router,
)
from foundry_ai.features.conversation.models.message_role import MessageRole
from foundry_ai.features.conversation.models.message_status import MessageStatus
from foundry_ai.features.generation.contracts import GeneratedText, GenerateTextCommand


class FakeConversationService:
    def __init__(self) -> None:
        self.conversation_id = uuid4()
        self.created_at = datetime.now(UTC)
        self.user_message: SimpleNamespace | None = None

    async def get_conversation(self, conversation_id: UUID) -> SimpleNamespace:
        assert conversation_id == self.conversation_id
        return SimpleNamespace(
            id=conversation_id,
            title="Test conversation",
            created_at=self.created_at,
            updated_at=self.created_at,
        )

    async def add_message_to_conversation(
        self,
        conversation_id: UUID,
        role: MessageRole,
        content: str,
        model_id: str | None = None,
    ) -> SimpleNamespace:
        assert conversation_id == self.conversation_id
        message = SimpleNamespace(
            id=uuid4(),
            conversation_id=conversation_id,
            role=role,
            status=MessageStatus.COMPLETED,
            content=content,
            model_id=model_id,
            usage=None,
            created_at=self.created_at,
        )
        if role is MessageRole.USER:
            self.user_message = message
        return message

    async def get_conversation_messages(
        self, conversation_id: UUID
    ) -> list[SimpleNamespace]:
        assert conversation_id == self.conversation_id
        assert self.user_message is not None
        return [self.user_message]


class FakeGenerationService:
    async def execute(self, command: GenerateTextCommand) -> GeneratedText:
        assert command.messages[0].content == "Hello"
        return GeneratedText(text="Generated answer", model_id="test-model")


def test_send_message_uses_injected_services() -> None:
    app = FastAPI()
    app.include_router(router)
    conversation_service = FakeConversationService()
    generation_service = FakeGenerationService()
    app.dependency_overrides[get_conversation_service] = lambda: conversation_service
    app.dependency_overrides[get_generation_service] = lambda: generation_service

    with TestClient(app) as client:
        response = client.post(
            f"/api/v1/conversations/{conversation_service.conversation_id}/messages",
            json={"message": "Hello"},
        )

    assert response.status_code == 200
    assert response.json()["user_message"]["content"] == "Hello"
    assert response.json()["assistant_message"]["content"] == "Generated answer"

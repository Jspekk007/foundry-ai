import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

from foundry_ai.features.conversation import conversation_router as router
from foundry_ai.features.conversation.dependencies import (
    get_conversation_service,
    get_generation_service,
)
from foundry_ai.features.conversation.models.message_role import MessageRole
from foundry_ai.features.conversation.models.message_status import MessageStatus
from foundry_ai.features.generation.contracts import (
    GeneratedText,
    GenerateTextCommand,
)
from foundry_ai.features.knowledge.dependencies import get_knowledge_service
from foundry_ai.features.knowledge.service import RetrievedPassage


class FakeConversationService:
    def __init__(self) -> None:
        self.conversation_id = uuid4()
        self.created_at = datetime.now(UTC)
        self.user_message: SimpleNamespace | None = None
        self.history_messages: list[SimpleNamespace] = []
        self.session = SimpleNamespace(commit=self._commit)

    async def _commit(self) -> None:
        return None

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
        return [*self.history_messages, self.user_message]


class FakeGenerationService:
    def __init__(self, model_id: str = "test-model") -> None:
        self.model_id = model_id
        self.last_command: GenerateTextCommand | None = None

    async def execute(self, command: GenerateTextCommand) -> GeneratedText:
        assert any(message.content == "Hello" for message in command.messages)
        return GeneratedText(text="Generated answer", model_id=self.model_id)

    async def stream(self, command: GenerateTextCommand) -> AsyncIterator[str]:
        self.last_command = command
        assert any(message.content == "Hello" for message in command.messages)
        assert command.options.max_output_tokens == 512
        yield "Generated "
        yield "answer"


class FakeKnowledgeService:
    def __init__(self, passages: list[RetrievedPassage] | None = None) -> None:
        self.passages = passages or []

    async def retrieve(self, query: str) -> list[RetrievedPassage]:
        assert query == "Hello"
        return self.passages


def test_send_message_uses_injected_services() -> None:
    app = FastAPI()
    app.include_router(router)
    app.state.settings = SimpleNamespace(
        generation_provider="ollama",
        ollama_base_url=None,
    )
    conversation_service = FakeConversationService()
    generation_service = FakeGenerationService()
    app.dependency_overrides[get_conversation_service] = lambda: conversation_service
    app.dependency_overrides[get_generation_service] = lambda: generation_service
    app.dependency_overrides[get_knowledge_service] = lambda: FakeKnowledgeService()

    with TestClient(app) as client:
        response = client.post(
            f"/api/v1/conversations/{conversation_service.conversation_id}/messages",
            json={"message": "Hello"},
        )

    assert response.status_code == 200
    assert response.json()["user_message"]["content"] == "Hello"
    assert response.json()["assistant_message"]["content"] == "Generated answer"


def test_stream_message_uses_selected_configured_model() -> None:
    app = FastAPI()
    app.include_router(router)
    app.state.settings = SimpleNamespace(
        generation_provider="nvidia",
        ollama_base_url=None,
    )
    conversation_service = FakeConversationService()
    default_service = FakeGenerationService("deep-model")
    fast_service = FakeGenerationService("fast-model")
    app.state.generation_services = {
        "deep-model": default_service,
        "fast-model": fast_service,
    }
    app.dependency_overrides[get_conversation_service] = lambda: conversation_service
    app.dependency_overrides[get_generation_service] = lambda: default_service
    app.dependency_overrides[get_knowledge_service] = lambda: FakeKnowledgeService()

    with TestClient(app) as client:
        response = client.post(
            f"/api/v1/conversations/{conversation_service.conversation_id}/messages/stream",
            json={"message": "Hello", "model_id": "fast-model"},
        )

    events = [json.loads(line) for line in response.text.splitlines()]
    assert response.status_code == 200
    assert events[-1]["response"]["assistant_message"]["model_id"] == "fast-model"
    assert fast_service.last_command is not None
    assert default_service.last_command is None


def test_send_message_returns_retrieved_sources() -> None:
    app = FastAPI()
    app.include_router(router)
    app.state.settings = SimpleNamespace(
        generation_provider="ollama",
        ollama_base_url=None,
    )
    conversation_service = FakeConversationService()
    document_id = uuid4()
    app.dependency_overrides[get_conversation_service] = lambda: conversation_service
    app.dependency_overrides[get_generation_service] = lambda: FakeGenerationService()
    app.dependency_overrides[get_knowledge_service] = lambda: FakeKnowledgeService(
        [
            RetrievedPassage(
                document_id=document_id,
                document="policy.pdf",
                content="Vacation policy details.",
                similarity=0.82,
            ),
            RetrievedPassage(
                document_id=document_id,
                document="policy.pdf",
                content="Additional vacation details.",
                similarity=0.77,
            ),
        ]
    )

    with TestClient(app) as client:
        response = client.post(
            f"/api/v1/conversations/{conversation_service.conversation_id}/messages",
            json={"message": "Hello"},
        )

    assert response.status_code == 200
    assert response.json()["assistant_message"]["sources"] == [
        {
            "document_id": str(document_id),
            "document": "policy.pdf",
            "similarity": 0.82,
            "excerpt": "Vacation policy details.",
        }
    ]


def test_stream_message_emits_deltas_and_sources() -> None:
    app = FastAPI()
    app.include_router(router)
    app.state.settings = SimpleNamespace(
        generation_provider="ollama",
        ollama_base_url=None,
    )
    conversation_service = FakeConversationService()
    document_id = uuid4()
    app.dependency_overrides[get_conversation_service] = lambda: conversation_service
    app.dependency_overrides[get_generation_service] = lambda: FakeGenerationService()
    app.dependency_overrides[get_knowledge_service] = lambda: FakeKnowledgeService(
        [
            RetrievedPassage(
                document_id=document_id,
                document="policy.pdf",
                content="Vacation policy details.",
                similarity=0.82,
            )
        ]
    )

    with TestClient(app) as client:
        response = client.post(
            f"/api/v1/conversations/{conversation_service.conversation_id}/messages/stream",
            json={"message": "Hello"},
        )

    events = [json.loads(line) for line in response.text.splitlines()]
    assert response.status_code == 200
    assert [event["type"] for event in events] == [
        "start",
        "status",
        "delta",
        "delta",
        "complete",
    ]
    assert "sources" not in events[0]
    assert events[2]["text"] + events[3]["text"] == "Generated answer"
    assert events[4]["response"]["assistant_message"]["content"] == "Generated answer"
    assert events[4]["response"]["assistant_message"]["sources"][0]["document"] == (
        "policy.pdf"
    )


def test_stream_message_bounds_prompt_context() -> None:
    app = FastAPI()
    app.include_router(router)
    app.state.settings = SimpleNamespace(
        generation_provider="ollama",
        ollama_base_url=None,
    )
    conversation_service = FakeConversationService()
    conversation_service.history_messages = [
        SimpleNamespace(role=MessageRole.USER, content=f"Old question {index}")
        for index in range(10)
    ]
    generation_service = FakeGenerationService()
    app.dependency_overrides[get_conversation_service] = lambda: conversation_service
    app.dependency_overrides[get_generation_service] = lambda: generation_service
    app.dependency_overrides[get_knowledge_service] = lambda: FakeKnowledgeService(
        [
            RetrievedPassage(
                document_id=uuid4(),
                document=f"policy-{index}.pdf",
                content=f"Passage {index}",
                similarity=1.0 - index / 10,
            )
            for index in range(6)
        ]
    )

    with TestClient(app) as client:
        response = client.post(
            f"/api/v1/conversations/{conversation_service.conversation_id}/messages/stream",
            json={"message": "Hello"},
        )

    assert response.status_code == 200
    assert generation_service.last_command is not None
    messages = generation_service.last_command.messages
    history = [message for message in messages if message.role != "system"]
    assert len(history) == 8
    assert "Passage 4" in messages[0].content
    assert "Passage 5" not in messages[0].content
    events = [json.loads(line) for line in response.text.splitlines()]
    assert len(events[-1]["response"]["assistant_message"]["sources"]) == 5


def test_remote_knowledge_context_requires_explicit_approval() -> None:
    app = FastAPI()
    app.include_router(router)
    app.state.settings = SimpleNamespace(
        generation_provider="nvidia",
        ollama_base_url=None,
    )
    conversation_service = FakeConversationService()
    generation_service = FakeGenerationService()
    app.dependency_overrides[get_conversation_service] = lambda: conversation_service
    app.dependency_overrides[get_generation_service] = lambda: generation_service
    app.dependency_overrides[get_knowledge_service] = lambda: FakeKnowledgeService(
        [
            RetrievedPassage(
                document_id=uuid4(),
                document="policy.pdf",
                content="Vacation policy details.",
                similarity=0.82,
            )
        ]
    )

    with TestClient(app) as client:
        response = client.post(
            f"/api/v1/conversations/{conversation_service.conversation_id}/messages",
            json={"message": "Hello"},
        )
        stream_response = client.post(
            f"/api/v1/conversations/{conversation_service.conversation_id}/messages/stream",
            json={"message": "Hello"},
        )

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "external_approval_required"
    assert stream_response.status_code == 409
    assert stream_response.json()["detail"]["code"] == "external_approval_required"
    assert conversation_service.user_message is None

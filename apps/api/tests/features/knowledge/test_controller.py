from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

from foundry_ai.features.knowledge.controller import router
from foundry_ai.features.knowledge.dependencies import get_knowledge_service


class FakeKnowledgeService:
    async def upload_document(
        self,
        filename: str,
        content_type: str | None,
        content: bytes,
    ) -> SimpleNamespace:
        assert filename == "policy.txt"
        assert content_type == "text/plain"
        assert content == b"Company policy."
        return SimpleNamespace(
            id=uuid4(),
            filename=filename,
            content_type=content_type,
            size_bytes=len(content),
            chunk_count=1,
            created_at=datetime.now(UTC),
        )


def test_upload_document_accepts_multipart_file(tmp_path: Path) -> None:
    app = FastAPI()
    app.include_router(router)
    app.state.settings = SimpleNamespace(knowledge_storage_path=tmp_path)
    app.dependency_overrides[get_knowledge_service] = lambda: FakeKnowledgeService()

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/knowledge/documents",
            files={"file": ("policy.txt", b"Company policy.", "text/plain")},
        )

    assert response.status_code == 201
    assert response.json()["filename"] == "policy.txt"
    assert response.json()["chunk_count"] == 1

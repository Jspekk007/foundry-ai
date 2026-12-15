import uuid
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from foundry_ai.features.knowledge import service as knowledge_service
from foundry_ai.features.knowledge.service import (
    KnowledgeService,
    UnsupportedDocumentError,
    _cosine_similarity,
    chunk_text,
)


def test_chunk_text_creates_overlapping_search_passages() -> None:
    source = "alpha " * 400
    chunks = chunk_text(source)

    assert len(chunks) > 1
    assert all(len(chunk) <= knowledge_service.CHUNK_SIZE for chunk in chunks)
    assert chunks[0][-40:] in chunks[1]


def test_cosine_similarity_returns_normalized_score() -> None:
    assert _cosine_similarity([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)
    assert _cosine_similarity([1.0, 0.0], [0.0, 1.0]) == 0.0
    assert _cosine_similarity([0.0, 0.0], [0.0, 1.0]) == 0.0


@pytest.mark.asyncio
async def test_upload_indexes_and_persists_document(
    db_session: AsyncSession,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    indexed: list[tuple[uuid.UUID, str, list[str]]] = []

    def fake_index(
        index_path: Path,
        document_id: uuid.UUID,
        filename: str,
        chunks: list[str],
    ) -> None:
        indexed.append((document_id, filename, chunks))

    monkeypatch.setattr(knowledge_service, "_index_chunks", fake_index)
    service = KnowledgeService(db_session, tmp_path)

    document = await service.upload_document(
        filename="../company-policy.txt",
        content_type="text/plain",
        content=b"Company vacation policy.",
    )

    assert document.filename == "company-policy.txt"
    assert document.chunk_count == 1
    assert indexed[0][0] == document.id
    assert indexed[0][1] == document.filename
    assert indexed[0][2] == ["Company vacation policy."]
    assert (tmp_path / "documents" / document.storage_key).read_bytes() == (
        b"Company vacation policy."
    )
    assert [item.id for item in await service.list_documents()] == [document.id]


@pytest.mark.asyncio
async def test_upload_rejects_unsupported_file_before_indexing(
    db_session: AsyncSession,
    tmp_path: Path,
) -> None:
    service = KnowledgeService(db_session, tmp_path)

    with pytest.raises(UnsupportedDocumentError):
        await service.upload_document(
            filename="script.exe",
            content_type="application/octet-stream",
            content=b"not a document",
        )

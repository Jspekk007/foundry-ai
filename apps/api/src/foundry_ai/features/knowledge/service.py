"""Upload, index, search, and remove shared company documents."""

import hashlib
import importlib
import math
import os
import re
import uuid
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from foundry_ai.features.knowledge import ingestion
from foundry_ai.features.knowledge.models import KnowledgeDocument

MAX_UPLOAD_BYTES = 20 * 1024 * 1024
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200
MAX_SEARCH_RESULTS = 5
MAX_SEMANTIC_CANDIDATES = 20
MAX_LEXICAL_CANDIDATES = 20
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
SUPPORTED_EXTENSIONS = frozenset(ingestion.PARSERS)
FILENAME_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")
SEARCH_TOKEN_PATTERN = re.compile(r"[a-z0-9]+")
SEARCH_STOPWORDS = frozenset(
    {
        "a",
        "about",
        "after",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "been",
        "before",
        "but",
        "by",
        "can",
        "could",
        "did",
        "do",
        "does",
        "for",
        "from",
        "give",
        "has",
        "have",
        "how",
        "i",
        "in",
        "is",
        "it",
        "its",
        "me",
        "my",
        "of",
        "on",
        "or",
        "our",
        "please",
        "should",
        "tell",
        "that",
        "the",
        "their",
        "this",
        "to",
        "was",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "with",
        "would",
        "you",
        "your",
    }
)
EXACT_IDENTIFIER_PATTERN = re.compile(
    r"\b[A-Z][A-Z0-9]{0,9}-[A-Z0-9]{2,16}\b",
    re.IGNORECASE,
)
EXACT_NUMERIC_IDENTIFIER_PATTERN = re.compile(r"(?<!\d)\d{5,10}(?!\d)")
MAX_EXACT_IDENTIFIER_QUERIES = 5


def _search_terms(text: str) -> list[str]:
    """Normalize query and passage words for lightweight lexical matching."""
    terms: list[str] = []
    for token in SEARCH_TOKEN_PATTERN.findall(text.lower()):
        if token in SEARCH_STOPWORDS or len(token) < 3:
            continue
        if len(token) > 5 and token.endswith("ies"):
            token = f"{token[:-3]}y"
        elif len(token) > 6 and token.endswith("ing"):
            token = token[:-3]
            if len(token) > 2 and token[-1] == token[-2]:
                token = token[:-1]
        elif len(token) > 5 and token.endswith("ed"):
            token = token[:-2]
            if len(token) > 2 and token[-1] == token[-2]:
                token = token[:-1]
        elif len(token) > 4 and token.endswith("s") and not token.endswith("ss"):
            token = token[:-1]
        terms.append(token)
    return terms


def _lexical_relevance(query_terms: list[str], text: str, filename: str) -> float:
    if not query_terms:
        return 0.0

    passage_terms = _search_terms(text)
    filename_terms = _search_terms(filename)
    frequencies = [
        min(3, passage_terms.count(term) + 2 * filename_terms.count(term))
        for term in query_terms
    ]
    coverage = sum(frequency > 0 for frequency in frequencies) / len(query_terms)
    frequency_score = sum(frequencies) / (3 * len(query_terms))
    return 0.75 * coverage + 0.25 * frequency_score


class KnowledgeError(Exception):
    """Base error for document ingestion and retrieval."""


class UnsupportedDocumentError(KnowledgeError):
    """The uploaded file type is not supported."""


class InvalidDocumentError(KnowledgeError):
    """The uploaded file cannot be parsed into useful text."""


class DocumentTooLargeError(KnowledgeError):
    """The uploaded file exceeds the configured request limit."""


class KnowledgeDependenciesUnavailable(KnowledgeError):
    """The optional document-indexing dependencies are not installed."""


@dataclass(frozen=True, slots=True)
class RetrievedPassage:
    document_id: uuid.UUID
    document: str
    content: str
    similarity: float


def _safe_filename(filename: str) -> str:
    filename = filename.replace("\\", "/").rsplit("/", maxsplit=1)[-1]
    filename = FILENAME_CONTROL_CHARS.sub("", filename).strip()
    if not filename or filename in {".", ".."}:
        raise InvalidDocumentError("A valid filename is required.")
    if len(filename) > 255:
        suffix = Path(filename).suffix
        if len(suffix) >= 255:
            raise InvalidDocumentError("The uploaded filename is too long.")
        filename = f"{Path(filename).stem[: 255 - len(suffix)]}{suffix}"
    return filename


def chunk_text(text: str) -> list[str]:
    """Split extracted text into overlapping passages for semantic search."""
    normalized = re.sub(r"\s+", " ", text).strip()
    if not normalized:
        return []

    chunks: list[str] = []
    start = 0
    while start < len(normalized):
        end = min(start + CHUNK_SIZE, len(normalized))
        if end < len(normalized):
            boundary = normalized.rfind(" ", start, end)
            if boundary > start + CHUNK_SIZE // 2:
                end = boundary
        chunk = normalized[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == len(normalized):
            break
        start = max(start + 1, end - CHUNK_OVERLAP)
    return chunks


def chunk_csv_text(text: str) -> list[str]:
    """Pack complete CSV records into passages without splitting row values."""
    records = [
        re.sub(r"\s+", " ", record).strip()
        for record in text.splitlines()
        if record.strip()
    ]
    chunks: list[str] = []
    current_records: list[str] = []
    current_length = 0

    for record in records:
        if len(record) > CHUNK_SIZE:
            if current_records:
                chunks.append(" ".join(current_records))
                current_records = []
                current_length = 0
            chunks.extend(chunk_text(record))
            continue

        added_length = len(record) + (1 if current_records else 0)
        if current_records and current_length + added_length > CHUNK_SIZE:
            chunks.append(" ".join(current_records))
            current_records = []
            current_length = 0

        current_records.append(record)
        current_length += len(record) + (1 if len(current_records) > 1 else 0)

    if current_records:
        chunks.append(" ".join(current_records))
    return chunks


@lru_cache(maxsize=1)
def _embedding_model() -> Any:
    try:
        module = importlib.import_module("sentence_transformers")
    except ImportError as error:
        raise KnowledgeDependenciesUnavailable(
            "Install the API's 'knowledge' extra to index and search documents."
        ) from error
    return module.SentenceTransformer(EMBEDDING_MODEL)


def _collection(index_path: Path, *, create: bool) -> Any:
    try:
        chromadb = importlib.import_module("chromadb")
    except ImportError as error:
        raise KnowledgeDependenciesUnavailable(
            "Install the API's 'knowledge' extra to index and search documents."
        ) from error

    client = chromadb.PersistentClient(path=str(index_path))
    if create:
        return client.get_or_create_collection(
            name="company_docs",
            metadata={"hnsw:space": "cosine"},
        )
    return client.get_collection(name="company_docs")


def _index_chunks(
    index_path: Path,
    document_id: uuid.UUID,
    filename: str,
    chunks: list[str],
) -> None:
    index_path.mkdir(parents=True, exist_ok=True)
    collection = _collection(index_path, create=True)
    model = _embedding_model()
    embeddings = model.encode(chunks, convert_to_tensor=False).tolist()
    collection.upsert(
        ids=[f"{document_id}:{index}" for index in range(len(chunks))],
        documents=chunks,
        embeddings=embeddings,
        metadatas=[
            {
                "document_id": str(document_id),
                "filename": filename,
                "chunk_index": index,
            }
            for index in range(len(chunks))
        ],
    )


def _remove_indexed_chunks(
    index_path: Path, document_id: uuid.UUID, chunk_count: int
) -> None:
    collection = _collection(index_path, create=False)
    collection.delete(ids=[f"{document_id}:{index}" for index in range(chunk_count)])


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    score = sum(a * b for a, b in zip(left, right, strict=True)) / (
        left_norm * right_norm
    )
    return max(0.0, min(1.0, score))


class KnowledgeService:
    def __init__(self, session: AsyncSession, storage_path: Path) -> None:
        self.session = session
        self.storage_path = storage_path
        self.index_path = storage_path / "vector-index"

    async def list_documents(self) -> list[KnowledgeDocument]:
        statement = select(KnowledgeDocument).order_by(
            KnowledgeDocument.created_at.desc(),
            KnowledgeDocument.id.asc(),
        )
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def upload_document(
        self,
        filename: str,
        content_type: str | None,
        content: bytes,
    ) -> KnowledgeDocument:
        if not content:
            raise InvalidDocumentError("The uploaded file is empty.")
        if len(content) > MAX_UPLOAD_BYTES:
            raise DocumentTooLargeError("Files must be 20 MiB or smaller.")

        safe_name = _safe_filename(filename)
        extension = Path(safe_name).suffix.lower()
        parser = ingestion.get_parser(extension)
        if extension not in SUPPORTED_EXTENSIONS or parser is None:
            raise UnsupportedDocumentError(
                "Supported file types are TXT, Markdown, HTML, CSV, JSON, "
                "JSONL, XLSX, and PDF."
            )

        document_id = uuid.uuid4()
        self.storage_path.mkdir(parents=True, exist_ok=True)
        staging_path = self.storage_path / ".staging"
        document_path = self.storage_path / "documents"
        staging_path.mkdir(parents=True, exist_ok=True)
        document_path.mkdir(parents=True, exist_ok=True)

        temporary_file = staging_path / f"{document_id}{extension}"
        storage_key = f"{document_id}{extension}"
        stored_file = document_path / storage_key
        temporary_file.write_bytes(content)

        try:
            try:
                extracted_text = await run_in_threadpool(parser, temporary_file)
            except ImportError as error:
                raise KnowledgeDependenciesUnavailable(
                    "Install the API's 'knowledge' extra to parse this file type."
                ) from error
            except ValueError as error:
                raise InvalidDocumentError(
                    "The uploaded file could not be parsed."
                ) from error
            if (
                not extracted_text.strip()
                or extracted_text.startswith("[ERROR")
                or extracted_text.startswith("[PDF parsing not available")
            ):
                raise InvalidDocumentError(
                    "The uploaded file could not be read as a supported document."
                )

            searchable_text = ingestion.redact_pii(extracted_text)
            chunks = (
                chunk_csv_text(searchable_text)
                if extension == ".csv"
                else chunk_text(searchable_text)
            )
            if not chunks:
                raise InvalidDocumentError(
                    "The uploaded file contains no searchable text."
                )

            await run_in_threadpool(
                _index_chunks,
                self.index_path,
                document_id,
                safe_name,
                chunks,
            )
            os.replace(temporary_file, stored_file)

            document = KnowledgeDocument(
                id=document_id,
                filename=safe_name,
                content_type=content_type,
                size_bytes=len(content),
                checksum=hashlib.sha256(content).hexdigest(),
                storage_key=storage_key,
                chunk_count=len(chunks),
            )
            self.session.add(document)
            try:
                await self.session.commit()
            except SQLAlchemyError:
                await run_in_threadpool(
                    _remove_indexed_chunks,
                    self.index_path,
                    document_id,
                    len(chunks),
                )
                stored_file.unlink(missing_ok=True)
                raise
            return document
        finally:
            temporary_file.unlink(missing_ok=True)

    async def delete_document(self, document_id: uuid.UUID) -> bool:
        document = await self.session.get(KnowledgeDocument, document_id)
        if document is None:
            return False

        await run_in_threadpool(
            _remove_indexed_chunks,
            self.index_path,
            document.id,
            document.chunk_count,
        )
        (self.storage_path / "documents" / document.storage_key).unlink(missing_ok=True)
        await self.session.delete(document)
        await self.session.commit()
        return True

    async def retrieve(self, query: str) -> list[RetrievedPassage]:
        statement = select(KnowledgeDocument.id, KnowledgeDocument.filename)
        result = await self.session.execute(statement)
        document_names = {
            document_id: filename for document_id, filename in result.all()
        }
        if not document_names:
            return []

        collection = _collection(self.index_path, create=False)
        count = collection.count()
        if count == 0:
            return []

        model = _embedding_model()
        query_embedding = model.encode([query], convert_to_tensor=False)[0].tolist()
        candidates: dict[str, RetrievedPassage] = {}
        exact_chunk_ids: set[str] = set()

        def append_matches(
            chunk_ids: list[str],
            documents: list[str | None],
            metadatas: list[dict[str, Any] | None],
            embeddings: list[list[float] | None],
            exact_identifier: str | None = None,
        ) -> None:
            for chunk_id, text, metadata, embedding in zip(
                chunk_ids, documents, metadatas, embeddings, strict=True
            ):
                if text is None or metadata is None:
                    continue
                if (
                    exact_identifier is not None
                    and re.search(
                        rf"(?<![A-Z0-9]){re.escape(exact_identifier)}(?![A-Z0-9])",
                        text,
                        re.IGNORECASE,
                    )
                    is None
                ):
                    continue
                document_id = uuid.UUID(metadata["document_id"])
                filename = document_names.get(document_id)
                if filename is None or embedding is None:
                    continue
                similarity = (
                    1.0
                    if exact_identifier is not None
                    else _cosine_similarity(
                        query_embedding, [float(value) for value in embedding]
                    )
                )
                existing = candidates.get(chunk_id)
                if existing is None or similarity > existing.similarity:
                    candidates[chunk_id] = RetrievedPassage(
                        document_id=document_id,
                        document=filename,
                        content=text,
                        similarity=similarity,
                    )
                if exact_identifier is not None:
                    exact_chunk_ids.add(chunk_id)

        structured_identifiers = [
            identifier.upper()
            for identifier in EXACT_IDENTIFIER_PATTERN.findall(query)
            if any(character.isdigit() for character in identifier)
        ]
        structured_numbers = {
            number
            for identifier in structured_identifiers
            for number in EXACT_NUMERIC_IDENTIFIER_PATTERN.findall(identifier)
        }
        numeric_identifiers = [
            number
            for number in EXACT_NUMERIC_IDENTIFIER_PATTERN.findall(query)
            if number not in structured_numbers
        ]
        identifiers = list(
            dict.fromkeys([*structured_identifiers, *numeric_identifiers])
        )[:MAX_EXACT_IDENTIFIER_QUERIES]
        for identifier in identifiers:
            exact_results = collection.get(
                where_document={"$contains": identifier},
                include=["documents", "metadatas", "embeddings"],
            )
            append_matches(
                exact_results["ids"],
                exact_results["documents"],
                exact_results["metadatas"],
                exact_results["embeddings"],
                exact_identifier=identifier,
            )

        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=min(count, MAX_SEMANTIC_CANDIDATES),
            include=["documents", "metadatas", "embeddings"],
        )
        append_matches(
            results["ids"][0],
            results["documents"][0],
            results["metadatas"][0],
            results["embeddings"][0],
        )

        query_terms = list(dict.fromkeys(_search_terms(query)))[:6]
        for term in query_terms:
            lexical_results = collection.get(
                where_document={"$contains": term},
                limit=MAX_LEXICAL_CANDIDATES,
                include=["documents", "metadatas", "embeddings"],
            )
            append_matches(
                lexical_results["ids"],
                lexical_results["documents"],
                lexical_results["metadatas"],
                lexical_results["embeddings"],
            )

        ranked: list[RetrievedPassage] = []
        for chunk_id, passage in candidates.items():
            if chunk_id in exact_chunk_ids:
                ranked.append(passage)
                continue
            lexical_score = _lexical_relevance(
                query_terms, passage.content, passage.document
            )
            ranked.append(
                RetrievedPassage(
                    document_id=passage.document_id,
                    document=passage.document,
                    content=passage.content,
                    similarity=min(1.0, passage.similarity + 0.25 * lexical_score),
                )
            )

        ranked.sort(key=lambda passage: passage.similarity, reverse=True)
        return ranked[:MAX_SEARCH_RESULTS]

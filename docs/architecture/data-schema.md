# Data Schema: Corporate Compliance & Contract Management

This document records the current persistence boundary and a proposed future
data model for the **Foundry AI** knowledge engine. The current PostgreSQL
schema persists conversations, messages, feedback, and knowledge-document
metadata through Alembic migrations. Uploaded originals and the current
retrieval index are stored outside PostgreSQL; document vectors are indexed in
Chroma, not pgvector.

The legal-document and structured-extraction fields below are proposals, not
implemented schema. Refine them against a selected customer workflow before
adding migrations. See `apps/api/migrations/versions/` for the authoritative
current database schema.

## Core Design Principles

1.  **Ownership of Context:** We do not just store "chunks." We store the **context** of those chunks (e.g., which Section Header they belong to).
2.  **Hybrid Search Ready:** By extracting specific fields (Dates, Financials) into structured columns, we allow for "Hard Filtering" (e.g., "Only find penalties over $5,000") before the LLM ever sees the data.
3.  **Immutable Records:** Once a document is versioned, older versions are preserved to maintain an audit trail of what the policy *was* at any point in time.

---

## Data Models

### 1. Document (Source of Truth)
Represents a legal document as a single entity.

| Field | Type | Description |
| --- | --- | --- |
| `id` | UUID | Primary Key |
| `title` | String | Human-readable title (e.g., "NDA - Vendor X") |
| `type` | Enum | NDA, MSA, Policy, etc. |
| `status` | Enum | Draft, Active, Expired |
| `jurisdiction` | String | Region of legal applicability (e.g., "California") |
| `effective_date` | Date | When the document becomes active |
| `expiration_date` | Date | When the document is no longer valid |
| `raw_content` | Text | The full, raw text of the document |
| `metadata_json` | JSONB | Flexible storage for department-specific fields |
| `last_reviewed_at` | DateTime | Timestamp of the last compliance audit |

### 2. Chunk (The Retrieval Unit)
The granular segments of a document used for RAG.

| Field | Type | Description |
| --- | --- | --- |
| `id` | UUID | Primary Key |
| `document_id` | FK | Link to the parent Document |
| `sequence` | Integer | Order of appearance in the document |
| `content` | Text | The actual text segment |
| `summary` | Text | A 1-sentence abstract of this specific chunk |
| `section_header` | String | The header under which this chunk falls |
| `page_number` | Integer | The physical page number |
| **`financial_entities`** | **JSONB** | **Structured values (e.g., `{"amount": 5000, "currency": "USD", "type": "Penalty"}`)** |
| **`key_dates`** | **JSONB** | **Key milestones (e.g., `{"notice_period": "30 days"}`)** |
| **`entities`** | **List[String]** | **Identified parties (e.g., ["Employee X", "Vendor Y"])** |
| `embedding` | Vector | The high-dimensional vector for pgvector |

---

## Proposed Technical Direction

### Persistence
- **Database:** PostgreSQL. The current schema is managed with Alembic.
- **ORM:** SQLAlchemy asynchronous models and sessions.
- **Vector storage:** pgvector is a future direction; the current document
  retrieval index uses Chroma.

### Vector Strategy
- **Model:** Choose and evaluate an embedding model for `content` and any
  future summaries before persisting new vector fields.
- **Search:** Hybrid search—combining semantic similarity with metadata
  filters—is a future capability, not part of the current schema.

### Chunking Strategy: Context-Aware
Instead of fixed-size windows, we will implement **Semantic Chunking**:
1.  **Parser:** Identifies headers and paragraphs.
2.  **Contextual Injection:** Every chunk is stored with its `section_header`.
3.  **Retrieval:** When a user asks a question, we provide the LLM with the **Contextual Frame**:
    > **Document:** [Title]
    > **Section:** [Header]
    > **Content:** [Chunk]

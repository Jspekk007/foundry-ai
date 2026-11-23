# Data Schema: Corporate Compliance & Contract Management

This document proposes a data model for the **Foundry AI** knowledge engine.
It is designed for complex legal and financial documents and high-precision
retrieval. PostgreSQL/pgvector is selected, but no schema or migration has been
implemented yet; refine these fields with the first persistence use case.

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

## Technical Implementation

### Persistence
- **Database:** PostgreSQL with the `pgvector` extension.
- **ORM:** SQLAlchemy 2.0 (Asynchronous).
- **Migrations:** Alembic for versioned schema changes.

### Vector Strategy
- **Model:** We will utilize an embedding model (via Ollama or Bedrock) to generate vectors for the `content` and `summary` fields.
- **Search:** We will prioritize "Hybrid Search"—combining semantic similarity (Vector) with filtered metadata (SQL) for high-precision legal retrieval.

### Chunking Strategy: Context-Aware
Instead of fixed-size windows, we will implement **Semantic Chunking**:
1.  **Parser:** Identifies headers and paragraphs.
2.  **Contextual Injection:** Every chunk is stored with its `section_header`.
3.  **Retrieval:** When a user asks a question, we provide the LLM with the **Contextual Frame**:
    > **Document:** [Title]
    > **Section:** [Header]
    > **Content:** [Chunk]

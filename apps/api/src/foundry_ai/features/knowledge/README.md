# Company knowledge base

The knowledge feature provides a shared company document library, upload and
delete endpoints, vector indexing, and retrieval-augmented chat responses.
Uploaded originals and the Chroma index are stored beneath
`KNOWLEDGE_STORAGE_PATH` (default: `apps/api/var/knowledge`). Configure this to
a persistent volume for deployments.

Install the optional parsing and retrieval dependencies from `apps/api`:

```bash
uv sync --extra knowledge
```

Supported uploads: TXT, Markdown, HTML, CSV, JSON, JSONL, XLSX, and PDF. Each
file is limited to 20 MiB. The first indexing request downloads the
`all-MiniLM-L6-v2` sentence-transformer model.

The HTTP API exposes:

- `GET /api/v1/knowledge/documents` to list indexed documents
- `POST /api/v1/knowledge/documents` with multipart field `file` to upload
- `DELETE /api/v1/knowledge/documents/{document_id}` to remove a document
- `PUT /api/v1/conversations/{conversation_id}/messages/{message_id}/feedback`
  with `{"useful": true|false, "comment": "optional"}` to record or update an
  answer rating

Chat retrieves up to five passages by combining vector similarity with
keyword matches, then stores the contributing filenames and match scores on
the assistant message. Contact details and payment card numbers are redacted
from indexed text. If a remote generation provider is configured, the user must
approve sending retrieved excerpts before the answer is generated.

Feedback is associated with its answer and retrieved sources for later
evaluation or training-data curation; it does not automatically train a model.
This first version uses one company-wide corpus and has no built-in user
authentication or tenant isolation. Protect the deployment with organizational
access controls before uploading confidential files.

The original CLI pipeline remains available from `apps/api`:

```bash
uv run --extra knowledge python -m foundry_ai.features.knowledge.ingestion \
  --src ./source_docs --out ./data/ingested.jsonl
uv run --extra knowledge python -m foundry_ai.features.knowledge.indexing \
  --src ./data/ingested.jsonl --db-path ./data/vector-store
uv run --extra knowledge python -m foundry_ai.features.knowledge.retrieval \
  --query "example question" --db-path ./data/vector-store --k 5
```

The ingestion command supports the same file types as the upload API.

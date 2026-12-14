# Knowledge pipeline prototypes

This package contains standalone document-ingestion, vector-indexing, and
retrieval command-line prototypes. They are not yet exposed through an upload
API or connected to conversation generation.

Install the optional dependencies from `apps/api`:

```bash
uv sync --extra knowledge
```

Then run the pipeline from `apps/api`:

```bash
uv run --extra knowledge python -m foundry_ai.features.knowledge.ingestion \
  --src ./source_docs --out ./data/ingested.jsonl
uv run --extra knowledge python -m foundry_ai.features.knowledge.indexing \
  --src ./data/ingested.jsonl --db-path ./data/vector-store
uv run --extra knowledge python -m foundry_ai.features.knowledge.retrieval \
  --query "example question" --db-path ./data/vector-store --k 5
```

The ingestion command currently supports plain text, Markdown, HTML, CSV,
JSON/JSONL, Excel, and PDF inputs. Excel and PDF parsing depend on the optional
knowledge extra.

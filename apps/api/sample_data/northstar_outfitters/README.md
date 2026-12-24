# Northstar Outfitters enterprise sample corpus

This fictional company corpus extends the original five-document Northstar
sample pack with finance, competitor analysis, product planning, suppliers,
inventory, security controls, marketing, and synthetic support records. Every
company, amount, estimate, vendor, transaction, and policy is invented. The
corpus contains no real customer, employee, or vendor personal data. Financial
figures are unaudited; competitor figures are estimates inside the fictional
scenario. Do not treat any file as a real contract, policy, or public-company
fact.

The root `apps/api/sample_data/northstar_outfitters` folder is the editable
source. It contains five original PDF fixtures and 13 additional TXT/CSV
documents. Paired TXT files provide a fallback copy of the five PDF fixtures
when PDF parsing is unavailable; the upload helper uses one version of each
fixture to avoid duplicate search results. The new CSVs provide structured
finance, channel, competitor, supplier, inventory, and support data.

## Load the corpus

Install the API's knowledge dependencies and start the API with the local
configuration and database available:

```bash
cd apps/api
uv sync --extra knowledge
```

From `apps/api`, upload the five PDF fixtures and all new TXT/CSV documents:

```bash
uv run python sample_data/northstar_outfitters/upload_sample_data.py
```

The helper uploads to `http://127.0.0.1:8000` by default, skips filenames or
paired fixtures already listed by the API, and prints each document's indexed
chunk count.
When using the frontend's API proxy, pass
`--base-url http://127.0.0.1:3000 --api-prefix /api/chat`. Override the API URL
with `--base-url`. Use `--skip-pdf-fixtures` when PDF parsing is unavailable;
the helper uploads the paired TXT copies of the five original documents
instead. This keeps their shipping, catalog, returns, and support guidance
available to chat. If the five fixtures are listed in Knowledge Base but still
do not appear in chat sources, add `--refresh-paired-fixtures` to delete and
rebuild only those five sample documents in the vector index.
To refresh a changed sample file, delete its indexed copy from **Knowledge
Base** before uploading it again; the current API does not replace documents
by checksum.

The API stores each original under `KNOWLEDGE_STORAGE_PATH`, saves document
metadata in PostgreSQL, and indexes 1,200-character passages with 200-character
overlap in Chroma. Chat currently retrieves at most five passages. This corpus
tests retrieval breadth and local indexing behavior; it does not by itself
prove production-scale performance or answer quality.

## Generate scale data

Create deterministic, PII-free order rows (10,000 by default) to grow the
indexed corpus without checking a large generated file into source control:

```bash
uv run python sample_data/northstar_outfitters/generate_scale_data.py --orders 10000
uv run python sample_data/northstar_outfitters/upload_sample_data.py
```

The generated CSV is written to `generated/synthetic_orders.csv` and is picked
up by the uploader automatically. Choose from 1 to 50,000 rows. IDs, regions,
dates, channels, SKUs, totals, status, carrier, and customer segment are
synthetic; the file contains no names, addresses, emails, or payment data.
Generation is deterministic for a given `--seed`. If a different row count is
needed after indexing, delete the existing generated document before uploading
again. Its merchandise subtotal is after discount and before tax or shipping;
it is sample transaction/search data, not a financial ledger.

## Run the retrieval benchmark

The draft benchmark contains answerable source-retrieval questions across
finance, policy, competition, products, inventory, marketing, and operations,
plus unanswerable cases reserved for future answer-abstention evaluation. The
reference answers and expected sources are draft labels and have not yet been
human-verified.

```bash
uv run --extra knowledge python sample_data/northstar_outfitters/evaluate_retrieval.py
```

The script reports expected-source hit rate, source recall, MRR, local index
size, and sequential query-embedding-plus-search latency. It does not evaluate
generated answer correctness, concurrency, or production hardware. It uses
the same `all-MiniLM-L6-v2` embedding model as the knowledge service. Pass
`--k 10` or `--index-path` to compare settings/indexes. Question labels are in
`evaluation/retrieval_questions.jsonl`.

## Suggested chatbot questions

- Compare FY2025 revenue and gross margin with FY2024.
- How much FY2026 revenue is closed actual versus forecast?
- Compare Northstar's Mesa daypack with the fictional competitor ranges.
- Does sample order NS-10428 qualify for free standard shipping, and why?
- Which supplier has the longest quoted lead time?
- Which product had the highest sample Q3 return rate?
- What should the assistant say when asked for audited FY2026 revenue?

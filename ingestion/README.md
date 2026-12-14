# Ingestion Pipeline

This module handles the automated ingestion of company documents into a structured format for later vector indexing.

## Supported File Types
- **Structured**: CSV, JSON, TSV, Excel (`.xlsx`)
- **Unstructured**: PDF, DOCX, DOC, TXT, HTML, Markdown (`.md`)

## Directory Layout
```
ingestion/
├── README.md
├── ingest.py          # Main ingestion script
├── test_ingest.py     # Unit tests
└── requirements.txt   # Python dependencies
```

## Getting Started
1. Install dependencies:
   ```bash
   pip install -r ingestion/requirements.txt
   ```
2. Place source documents in a folder, e.g., `source_docs/`.
3. Run the ingestion script:
   ```bash
   python ingestion/ingest.py --src ./source_docs --out ./data/ingested.jsonl
   ```
4. The script will produce a JSONL file where each line represents a document with its metadata and content ready for indexing.

## Security & Privacy
- The script scans files for personally identifiable information (PII) and redacts or skips them before storage.
- No secrets (API keys, passwords) are written to the output file.
- All file operations are confined to the specified source and output directories.

## Extending
- Add new file type handlers by extending the `parse_document` function in `ingest.py`.
- Adjust the PII redaction rules in `redact_pii` as needed for your compliance policy.

## Future Enhancements
- **Support for additional file formats**: e.g., ODT, EPUB, images (OCR), audio transcripts.
- **Incremental indexing**: detect changes in source files and update the vector index without full re‑ingestion.
- **Configuration via environment variables or a YAML manifest**: make the pipeline more configurable for different environments.
- **Integration hooks**: expose events (e.g., after ingestion, after indexing) for downstream services or custom workflows.
- **User interface**: a lightweight web UI or CLI flags for selecting subsets, previewing documents, and triggering re‑runs.
- **Automated testing expansion**: add integration tests with real PDFs, DOCX files, and larger datasets; incorporate performance benchmarks.
- **Security audits**: incorporate automated secrets scanning (e.g., git‑secrets) and periodic PII compliance reviews.
- **CI/CD pipeline**: embed the ingestion tests and linting into a GitHub Actions workflow that runs on each push to the feature branch.
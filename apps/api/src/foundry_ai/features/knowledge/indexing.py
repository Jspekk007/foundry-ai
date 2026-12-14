#!/usr/bin/env python3
"""
Build or update a Chroma vector store from a JSONL file produced by the
ingestion pipeline.

Usage:
    python -m foundry_ai.features.knowledge.indexing --src <path_to_jsonl> \
        --db-path <path_to_persistent_db> [--add-only]

Options:
    --src           Path to the JSONL file containing ingested documents.
    --db-path       Directory where Chroma will store its persistent database.
    --add-only      When the DB already exists, only add new documents
                    (skip full rebuild).
"""

import argparse
import importlib
import json
import sys
from pathlib import Path


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Build or update a Chroma vector store."
    )
    parser.add_argument(
        "--src", required=True, help="Path to JSONL file with ingested documents"
    )
    parser.add_argument(
        "--db-path", required=True, help="Path to persistent Chroma database directory"
    )
    parser.add_argument(
        "--add-only",
        action="store_true",
        help="Only add new documents if DB already exists",
    )
    return parser.parse_args()


def main():
    args = parse_arguments()

    src_path = Path(args.src).resolve()
    db_path = Path(args.db_path).resolve()
    add_only = args.add_only

    if not src_path.is_file():
        print(f"Error: source file {src_path} does not exist.", file=sys.stderr)
        sys.exit(1)

    # Ensure the database directory exists
    db_path.mkdir(parents=True, exist_ok=True)

    try:
        chromadb = importlib.import_module("chromadb")
        chromadb_models = importlib.import_module("chromadb.models")
        sentence_transformers = importlib.import_module("sentence_transformers")
    except ImportError as error:
        raise SystemExit(
            "Knowledge indexing dependencies are missing; install the API "
            "with the 'knowledge' extra."
        ) from error

    # Initialize Chroma client with persistent storage
    client = chromadb.PersistentClient(path=str(db_path))

    # Define embedding function using a lightweight sentence-transformer model
    embedding_model = sentence_transformers.SentenceTransformer("all-MiniLM-L6-v2")

    def embed_function(text):
        return embedding_model.encode([text], convert_to_tensor=False).tolist()[0]

    # Use Chroma's EmbeddingFunction interface
    embedding = chromadb_models.EmbeddingFunction(
        name="sentence-transformer", dimensions=384, embed_function=embed_function
    )

    # Get or create the collection
    collection_name = "company_docs"
    try:
        collection = client.create_collection(
            name=collection_name, embedding_function=embedding
        )
    except ValueError:
        # Collection already exists
        collection = client.get_collection(name=collection_name)

    # Load existing documents if DB already exists and not doing a full rebuild
    if not add_only and collection.count() > 0:
        print(
            f"Collection '{collection_name}' already contains "
            f"{collection.count()} documents. Skipping full rebuild."
        )
        # This prototype does not yet implement document-level deduplication.

    # Read JSONL and add documents
    added = 0
    with src_path.open("r", encoding="utf-8") as f:
        for line in f:
            try:
                doc = json.loads(line)
                # Extract content and metadata
                content = doc.get("content", "")
                metadata = doc.get("metadata", {})

                # Use a stable identifier for the document; fallback to filename+path
                doc_id = (
                    metadata.get("path")
                    or metadata.get("filename")
                    or str(hash(content))
                )
                # Insert or update
                collection.upsert(
                    ids=[doc_id], documents=[content], metadatas=[metadata]
                )
                added += 1
            except json.JSONDecodeError:
                print(
                    f"Warning: Skipping invalid JSON line: {line.strip()}",
                    file=sys.stderr,
                )
                continue

    print(f"Indexing complete. {added} document(s) processed.")
    if collection.count() == 0:
        print("Warning: No documents were added to the vector store.")
    else:
        print(f"Vector store now contains {collection.count()} document(s).")


if __name__ == "__main__":
    main()

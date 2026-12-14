#!/usr/bin/env python3
"""
Retrieval logic for querying the vector store.

This module provides functions to query the Chroma vector store
for relevant document passages based on a search query.
"""

import argparse
import importlib
import sys
from pathlib import Path


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Query the vector store for relevant documents."
    )
    parser.add_argument("--query", required=True, help="Search query string")
    parser.add_argument(
        "--db-path",
        required=True,
        help="Path to the persistent Chroma database directory",
    )
    parser.add_argument("--k", type=int, default=5, help="Number of results to return")
    return parser.parse_args()


def main():
    args = parse_arguments()

    db_path = Path(args.db_path).resolve()
    if not db_path.is_dir():
        print(f"Error: database directory {db_path} does not exist.", file=sys.stderr)
        sys.exit(1)

    try:
        chromadb = importlib.import_module("chromadb")
        sentence_transformers = importlib.import_module("sentence_transformers")
    except ImportError as error:
        raise SystemExit(
            "Knowledge retrieval dependencies are missing; install the API "
            "with the 'knowledge' extra."
        ) from error

    # Load Chroma client
    client = chromadb.PersistentClient(path=str(db_path))

    # Use the same embedding model as the indexer
    embedding_model = sentence_transformers.SentenceTransformer("all-MiniLM-L6-v2")

    def embed_function(text):
        return embedding_model.encode([text], convert_to_tensor=False).tolist()[0]

    # Query the collection
    collection = client.get_collection(name="company_docs")
    results = collection.query(
        query_texts=[args.query],
        n_results=args.k,
    )

    if not results["ids"]:
        print("No results found.")
        return

    print(f"\nTop {args.k} results for query: '{args.query}'\n")
    for i, (doc_id, distance) in enumerate(
        zip(results["ids"], results["distances"], strict=False)
    ):
        meta = results["metadatas"][i]
        doc_path = meta.get("path", "N/A")
        filename = meta.get("filename", "N/A")
        print(f"[{i + 1}] Document ID: {doc_id}")
        print(f"    Path: {doc_path}")
        print(f"    Filename: {filename}")
        print(f"    Score (distance): {distance:.4f}")
        print("-" * 40)


if __name__ == "__main__":
    main()

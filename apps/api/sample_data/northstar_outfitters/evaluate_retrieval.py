#!/usr/bin/env python3
"""Measure local Chroma retrieval against the Northstar draft question set."""

import argparse
import json
import statistics
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DEFAULT_INDEX = (
    Path(__file__).resolve().parents[2] / "var" / "knowledge" / "vector-index"
)
DEFAULT_QUESTIONS = ROOT / "evaluation" / "retrieval_questions.jsonl"
PAIRED_PDF_FIXTURES = {f"0{number}-" for number in range(1, 6)}


def expected_source_names(filenames: list[str]) -> set[str]:
    """Accept PDF or fallback TXT names for the original sample fixtures."""
    expected = set(filenames)
    for filename in filenames:
        path = Path(filename)
        if path.suffix.lower() == ".pdf" and any(
            path.name.startswith(prefix) for prefix in PAIRED_PDF_FIXTURES
        ):
            expected.add(f"{path.stem}.txt")
    return expected


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index-path", type=Path, default=DEFAULT_INDEX)
    parser.add_argument("--questions", type=Path, default=DEFAULT_QUESTIONS)
    parser.add_argument("--k", type=int, default=5)
    return parser


def percentile(values: list[float], fraction: float) -> float:
    if len(values) < 2:
        return values[0] if values else 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round((len(ordered) - 1) * fraction)))
    return ordered[index]


def main() -> None:
    args = build_parser().parse_args()
    if args.k < 1:
        raise SystemExit("--k must be at least 1.")
    if not args.index_path.is_dir():
        raise SystemExit(
            f"Index not found at {args.index_path}. "
            "Upload the Northstar sample data first."
        )

    import chromadb
    from sentence_transformers import SentenceTransformer

    questions = [
        json.loads(line)
        for line in args.questions.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    answerable = [item for item in questions if item.get("answerable", True)]
    if not answerable:
        raise SystemExit("The question set contains no answerable retrieval questions.")

    client = chromadb.PersistentClient(path=str(args.index_path))
    collection = client.get_collection("company_docs")
    model = SentenceTransformer("all-MiniLM-L6-v2")
    passage_count = collection.count()
    query_latencies_ms: list[float] = []
    recalls: list[float] = []
    reciprocal_ranks: list[float] = []
    hits = 0

    for item in answerable:
        expected = expected_source_names(item["expected_sources"])
        started = time.perf_counter()
        embedding = model.encode(
            [item["question"]], convert_to_tensor=False
        )[0].tolist()
        result: dict[str, Any] = collection.query(
            query_embeddings=[embedding],
            n_results=min(args.k, passage_count),
            include=["metadatas"],
        )
        query_latencies_ms.append((time.perf_counter() - started) * 1000)
        metadata = result["metadatas"][0] if result.get("metadatas") else []
        retrieved = [entry.get("filename") for entry in metadata if entry]
        found = [
            index
            for index, filename in enumerate(retrieved, start=1)
            if filename in expected
        ]
        if found:
            hits += 1
            reciprocal_ranks.append(1 / found[0])
        else:
            reciprocal_ranks.append(0.0)
        recalls.append(len(expected.intersection(retrieved)) / max(1, len(expected)))

    index_bytes = sum(
        path.stat().st_size for path in args.index_path.rglob("*") if path.is_file()
    )
    print(f"Corpus passages: {passage_count:,}")
    print(f"Index size: {index_bytes / (1024 * 1024):.1f} MiB")
    unanswerable_count = len(questions) - len(answerable)
    print(
        f"Question set: {len(questions)} total; {len(answerable)} answerable; "
        f"{unanswerable_count} unanswerable excluded"
    )
    print(f"Expected-source hit rate@{args.k}: {hits / len(answerable):.1%}")
    print(f"Expected-source recall@{args.k}: {statistics.mean(recalls):.1%}")
    print(f"MRR@{args.k}: {statistics.mean(reciprocal_ranks):.3f}")
    print(
        "Retrieval latency: "
        f"median {statistics.median(query_latencies_ms):.1f} ms; "
        f"p95 {percentile(query_latencies_ms, 0.95):.1f} ms"
    )
    print(
        "Latency is a local sequential run and includes query embedding; "
        "it is not a production load test."
    )


if __name__ == "__main__":
    main()

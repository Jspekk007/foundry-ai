#!/usr/bin/env python3
"""
Ingestion script for company documents.

Usage:
    python -m foundry_ai.features.knowledge.ingestion --src <source_dir> \
        --out <output_jsonl>

The script walks <source_dir>, parses supported file types,
redacts PII, and writes one JSON line per document to <output_jsonl>.
"""

import argparse
import importlib
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

# ---------- PII Redaction ----------
EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
CREDIT_CARD_REGEX = re.compile(r"\b(?:\d[ -]*?){13,16}\b")


def redact_pii(text: str) -> str:
    """Replace email addresses and credit card numbers with placeholders."""
    text = EMAIL_REGEX.sub("[EMAIL]", text)
    text = CREDIT_CARD_REGEX.sub("[CREDIT_CARD]", text)
    return text


# ---------- Document Parsers ----------
def parse_text(file_path: Path) -> str:
    """Read plain text or markdown files."""
    return file_path.read_text(encoding="utf-8", errors="ignore")


def parse_csv(file_path: Path) -> str:
    """Read CSV rows as self-describing records for retrieval."""
    import csv

    rows: list[str] = []
    with file_path.open(newline="", encoding="utf-8", errors="ignore") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        if headers:
            rows.append("CSV columns: " + "; ".join(headers))
        for row_number, row in enumerate(reader, start=1):
            fields = [
                f"{header}={_normalize_csv_value(row.get(header))}"
                for header in headers
            ]
            extra_fields = row.get(None)
            if isinstance(extra_fields, list) and extra_fields:
                fields.append(
                    "extra_fields="
                    + "; ".join(_normalize_csv_value(value) for value in extra_fields)
                )
            rows.append(f"CSV record {row_number}: " + "; ".join(fields))
    return "\n".join(rows)


def _normalize_csv_value(value: object) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())


def parse_excel(file_path: Path) -> str:
    """Read Excel file using pandas; return stringified sheets."""
    pd = importlib.import_module("pandas")

    try:
        dfs = pd.read_excel(file_path, sheet_name=None)
        parts = []
        for sheet, df in dfs.items():
            # Convert DataFrame to string, replace NaN with empty string
            df_str = (
                df.fillna("")
                .astype(str)
                .apply(lambda col: " ".join(col), axis=1)
                .str.cat(sep=" | ")
            )
            parts.append(f"Sheet: {sheet}\n{df_str}\n")
        return "\n".join(parts)
    except Exception as e:
        return f"[ERROR reading Excel: {e}]"


def parse_json(file_path: Path) -> str:
    """Read JSON file and return pretty‑printed string."""
    import json

    with file_path.open(encoding="utf-8") as f:
        if file_path.suffix.lower() == ".jsonl":
            data = [json.loads(line) for line in f if line.strip()]
        else:
            data = json.load(f)
    return json.dumps(data, indent=2, ensure_ascii=False)


def parse_pdf(file_path: Path) -> str:
    """Simple PDF text extraction using pdfplumber (if installed)."""
    try:
        pdfplumber = importlib.import_module("pdfplumber")

        text = ""
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text += page.extract_text() + "\n"
        return text
    except ImportError:
        return "[PDF parsing not available - install pdfplumber]"
    except Exception as e:
        return f"[ERROR reading PDF: {e}]"


# Mapping of file extensions to parser functions
PARSERS = {
    ".txt": parse_text,
    ".md": parse_text,
    ".html": parse_text,
    ".htm": parse_text,
    ".csv": parse_csv,
    ".json": parse_json,
    ".jsonl": parse_json,
    ".xlsx": parse_excel,
    ".pdf": parse_pdf,
}


def get_parser(ext: str):
    """Return parser function for file extension, or None."""
    return PARSERS.get(ext.lower())


# ---------- Main Ingestion ----------
def ingest_directory(src_dir: Path, out_file: Path):
    if not src_dir.is_dir():
        print(f"Error: source directory {src_dir} does not exist.", file=sys.stderr)
        sys.exit(1)

    with out_file.open("w", encoding="utf-8") as fout:
        for file_path in src_dir.rglob("*"):
            if file_path.is_file():
                ext = file_path.suffix
                parser = get_parser(ext)
                if parser is None:
                    print(f"Skipping unsupported file: {file_path}", file=sys.stderr)
                    continue

                try:
                    raw_content = parser(file_path)
                except Exception as e:
                    print(f"Failed to parse {file_path}: {e}", file=sys.stderr)
                    continue

                # Redact PII
                content = redact_pii(raw_content)

                # Build metadata
                metadata = {
                    "filename": file_path.name,
                    "path": str(file_path),
                    "file_type": ext.lstrip("."),
                    "size_bytes": file_path.stat().st_size,
                    "timestamp_utc": datetime.now(UTC)
                    .isoformat()
                    .replace("+00:00", "Z"),
                }

                # Write JSON line
                line = json.dumps(
                    {
                        "metadata": metadata,
                        "content": content,
                    },
                    ensure_ascii=False,
                )
                fout.write(line + "\n")


def main():
    parser = argparse.ArgumentParser(description="Ingest company documents into JSONL.")
    parser.add_argument(
        "--src", required=True, help="Source directory containing documents"
    )
    parser.add_argument("--out", required=True, help="Output JSONL file")
    args = parser.parse_args()

    src_path = Path(args.src).resolve()
    out_path = Path(args.out).resolve()

    ingest_directory(src_path, out_path)
    print(f"Ingestion complete. Output written to {out_path}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Upload the Northstar sample corpus to a running local Foundry API."""

import argparse
import mimetypes
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent
PAIRED_TEXT_FIXTURES = {f"0{number}-" for number in range(1, 6)}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument(
        "--api-prefix",
        default="/api/v1",
        help="API route prefix; use /api/chat to upload through the web proxy.",
    )
    parser.add_argument(
        "--skip-pdf-fixtures",
        action="store_true",
        help=(
            "Use the paired TXT copies of the five original documents instead "
            "of uploading their PDFs."
        ),
    )
    parser.add_argument(
        "--refresh-paired-fixtures",
        action="store_true",
        help=(
            "Delete and reupload existing 01-05 PDF/TXT fixtures to rebuild "
            "their vector entries."
        ),
    )
    return parser


def sample_files(skip_pdfs: bool) -> list[Path]:
    files = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() not in {".txt", ".csv", ".pdf"}:
            continue
        if skip_pdfs and path.suffix.lower() == ".pdf":
            continue
        is_paired_text = path.suffix.lower() == ".txt" and any(
            path.name.startswith(prefix) for prefix in PAIRED_TEXT_FIXTURES
        )
        if is_paired_text and not skip_pdfs:
            continue
        files.append(path)
    return files


def paired_fixture_name(filename: str) -> str | None:
    path = Path(filename)
    if path.suffix.lower() not in {".pdf", ".txt"} or not any(
        path.name.startswith(prefix) for prefix in PAIRED_TEXT_FIXTURES
    ):
        return None
    counterpart_extension = ".txt" if path.suffix.lower() == ".pdf" else ".pdf"
    return f"{path.stem}{counterpart_extension}"


def request_json(url: str) -> object:
    response = httpx.get(url, timeout=30)
    response.raise_for_status()
    return response.json()


def upload_file(url: str, path: Path) -> dict[str, object]:
    content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    with path.open("rb") as file:
        response = httpx.post(
            url,
            files={"file": (path.name, file, content_type)},
            timeout=300,
        )
    response.raise_for_status()
    result = response.json()
    if not isinstance(result, dict):
        raise SystemExit("The upload endpoint returned an unexpected response.")
    return result


def delete_document(url: str) -> None:
    response = httpx.delete(url, timeout=30)
    response.raise_for_status()


def _http_error_detail(error: httpx.HTTPError) -> str:
    if isinstance(error, httpx.HTTPStatusError):
        return f"HTTP {error.response.status_code}: {error.response.text}"
    return str(error)


def main() -> None:
    args = build_parser().parse_args()
    api_prefix = args.api_prefix.rstrip("/")
    if not api_prefix.startswith("/"):
        raise SystemExit("--api-prefix must begin with '/'.")
    endpoint = f"{args.base_url.rstrip('/')}{api_prefix}/knowledge/documents"
    try:
        existing = request_json(endpoint)
    except httpx.HTTPError as error:
        raise SystemExit(f"Could not reach {endpoint}: {error}") from error

    if not isinstance(existing, list):
        raise SystemExit(
            "The knowledge documents endpoint returned an unexpected response."
        )
    existing_documents = {
        item["filename"]: item["id"]
        for item in existing
        if isinstance(item, dict)
        and isinstance(item.get("filename"), str)
        and isinstance(item.get("id"), str)
    }
    existing_names = set(existing_documents)

    if args.refresh_paired_fixtures:
        fixture_names: set[str] = set()
        for path in sample_files(args.skip_pdf_fixtures):
            counterpart = paired_fixture_name(path.name)
            if counterpart is not None:
                fixture_names.update((path.name, counterpart))
        for filename in sorted(fixture_names.intersection(existing_names)):
            document_id = existing_documents[filename]
            try:
                delete_document(f"{endpoint}/{document_id}")
            except httpx.HTTPError as error:
                detail = _http_error_detail(error)
                raise SystemExit(
                    f"Delete failed for {filename}: {detail}"
                ) from error
            print(f"REFRESH {filename}")
            existing_names.remove(filename)

    uploaded = 0
    skipped = 0
    for path in sample_files(args.skip_pdf_fixtures):
        counterpart = paired_fixture_name(path.name)
        if path.name in existing_names or (
            counterpart is not None and counterpart in existing_names
        ):
            print(
                f"SKIP  {path.name} "
                "(this file or its paired fixture is already indexed)"
            )
            skipped += 1
            continue
        try:
            result = upload_file(endpoint, path)
        except httpx.HTTPError as error:
            detail = _http_error_detail(error)
            raise SystemExit(
                f"Upload failed for {path.name}: {detail}"
            ) from error
        print(
            f"INDEX {path.name} ({result.get('chunk_count', '?')} chunks)"
        )
        uploaded += 1
        existing_names.add(path.name)

    print(f"Done: {uploaded} uploaded, {skipped} skipped.")
    print(
        "To refresh an existing sample file, delete its indexed copy "
        "in Knowledge Base first."
    )


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Upload the Northstar sample corpus to a running local Foundry API."""

import argparse
import json
import mimetypes
import urllib.error
import urllib.request
import uuid
from pathlib import Path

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
        help="Skip the five original PDF documents if they are not already indexed.",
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
        if path.suffix.lower() == ".txt" and any(
            path.name.startswith(prefix) for prefix in PAIRED_TEXT_FIXTURES
        ):
            continue
        files.append(path)
    return files


def request_json(url: str) -> object:
    with urllib.request.urlopen(url, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def upload_file(url: str, path: Path) -> dict[str, object]:
    boundary = f"----foundry-{uuid.uuid4().hex}"
    content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    content = path.read_bytes()
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
        f"Content-Type: {content_type}\r\n\r\n"
    ).encode() + content + f"\r\n--{boundary}--\r\n".encode("ascii")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=300) as response:
        return json.loads(response.read().decode("utf-8"))


def main() -> None:
    args = build_parser().parse_args()
    api_prefix = args.api_prefix.rstrip("/")
    if not api_prefix.startswith("/"):
        raise SystemExit("--api-prefix must begin with '/'.")
    endpoint = f"{args.base_url.rstrip('/')}{api_prefix}/knowledge/documents"
    try:
        existing = request_json(endpoint)
    except urllib.error.URLError as error:
        raise SystemExit(f"Could not reach {endpoint}: {error}") from error

    if not isinstance(existing, list):
        raise SystemExit(
            "The knowledge documents endpoint returned an unexpected response."
        )
    existing_names = {
        item.get("filename")
        for item in existing
        if isinstance(item, dict) and isinstance(item.get("filename"), str)
    }

    uploaded = 0
    skipped = 0
    for path in sample_files(args.skip_pdf_fixtures):
        if path.name in existing_names:
            print(
                f"SKIP  {path.name} "
                "(a document with this filename is already indexed)"
            )
            skipped += 1
            continue
        try:
            result = upload_file(endpoint, path)
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            raise SystemExit(
                f"Upload failed for {path.name} ({error.code}): {detail}"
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

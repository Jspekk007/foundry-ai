#!/usr/bin/env python3

import os
import secrets
import shutil
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / ".config/nvidia/agent.env"
GATEWAY_KEY_FILE = ROOT / ".config/nvidia/claude-gateway.key"
CONFIG_FILE = ROOT / ".claude/litellm.config.yaml"
LITELLM_VERSION = "1.113.3"


def read_nvidia_api_key() -> str:
    try:
        lines = ENV_FILE.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        raise RuntimeError(f"Could not read NVIDIA credentials from {ENV_FILE}.") from error

    for line in lines:
        entry = line.strip()
        if not entry or entry.startswith("#"):
            continue
        if entry.startswith("export "):
            entry = entry[7:].lstrip()

        name, separator, value = entry.partition("=")
        if not separator or name.strip() != "NVIDIA_API_KEY":
            continue

        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if not value:
            raise RuntimeError("NVIDIA_API_KEY is empty in the NVIDIA env file.")
        return value

    raise RuntimeError("NVIDIA_API_KEY was not found in the NVIDIA env file.")


def read_or_create_gateway_key() -> str:
    try:
        GATEWAY_KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
        try:
            file_descriptor = os.open(
                GATEWAY_KEY_FILE,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                0o600,
            )
        except FileExistsError:
            pass
        else:
            with os.fdopen(file_descriptor, "w", encoding="utf-8") as key_file:
                key_file.write(f"sk-{secrets.token_urlsafe(32)}\n")

        key = GATEWAY_KEY_FILE.read_text(encoding="utf-8").strip()
        os.chmod(GATEWAY_KEY_FILE, 0o600)
    except OSError as error:
        raise RuntimeError("Could not read or create the local gateway key.") from error

    if not key.startswith("sk-") or len(key) <= 3:
        raise RuntimeError("The local gateway key file is invalid.")
    return key


def main() -> int:
    if sys.argv[1:] == ["--print-proxy-key"]:
        try:
            print(read_or_create_gateway_key())
        except RuntimeError as error:
            print(error, file=sys.stderr)
            return 1
        return 0
    if sys.argv[1:]:
        print("Usage: run_nvidia_claude_gateway.py [--print-proxy-key]", file=sys.stderr)
        return 2

    uvx = shutil.which("uvx")
    if uvx is None:
        print("uvx is required; install uv and retry.", file=sys.stderr)
        return 1

    try:
        api_key = read_nvidia_api_key()
        gateway_key = read_or_create_gateway_key()
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1

    environment = os.environ.copy()
    environment["NVIDIA_NIM_API_KEY"] = api_key
    environment["LITELLM_MASTER_KEY"] = gateway_key
    command = [
        uvx,
        "--python",
        "3.11",
        "--from",
        f"litellm[proxy]=={LITELLM_VERSION}",
        "litellm",
        "--config",
        str(CONFIG_FILE),
        "--host",
        "127.0.0.1",
        "--port",
        "4000",
    ]
    os.execvpe(command[0], command, environment)


if __name__ == "__main__":
    raise SystemExit(main())

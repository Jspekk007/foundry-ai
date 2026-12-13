#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

COMPOSE_FILE="$ROOT_DIR/infrastructure/docker/docker-compose.yml"
API_DIR="$ROOT_DIR/apps/api"
WEB_DIR="$ROOT_DIR/apps/web"

# Start infrastructure
docker compose -f "$COMPOSE_FILE" up -d postgres

# Start frontend
cd "$WEB_DIR"
pnpm dev &
FRONTEND_PID=$!

# Ensure frontend is stopped when this script exits
cleanup() {
    kill "$FRONTEND_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# Start API with debugger
cd "$API_DIR"

uv run python -m debugpy \
    --listen 127.0.0.1:5678 \
    --wait-for-client \
    -m uvicorn foundry_ai.main:app \
    --host 127.0.0.1 \
    --port 8080
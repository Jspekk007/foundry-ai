
#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE_FILE="$ROOT_DIR/infrastructure/docker/docker-compose.yml"
API_DIR="$ROOT_DIR/apps/api"

# Start infrastructure dependencies
docker compose -f "$COMPOSE_FILE" up -d postgres

# Run FastAPI locally
cd "$API_DIR"
uv run uvicorn foundry_ai.main:app \
    --host 127.0.0.1 \
    --port 8080 \
    --reload

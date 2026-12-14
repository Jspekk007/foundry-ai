#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE_FILE="$ROOT_DIR/infrastructure/docker/docker-compose.yml"
API_DIR="$ROOT_DIR/apps/api"
WEB_DIR="$ROOT_DIR/apps/web"

# Start infrastructure dependencies
echo "Starting PostgreSQL..."
docker compose -f "$COMPOSE_FILE" up -d postgres

# Wait for postgres to be healthy
echo "Waiting for PostgreSQL to be ready..."
until docker compose -f "$COMPOSE_FILE" exec -T postgres pg_isready -U foundry -d foundry > /dev/null 2>&1; do
    sleep 1
done
echo "PostgreSQL is ready!"

# Run FastAPI locally in background
echo "Starting FastAPI on http://localhost:8080..."
cd "$API_DIR"
uv run uvicorn foundry_ai.main:app \
    --host 127.0.0.1 \
    --port 8080 \
    --reload &
API_PID=$!

# Give API a moment to start
sleep 3

# Run Next.js frontend
echo "Starting Next.js on http://localhost:3000..."
cd "$WEB_DIR"
npm run dev &
WEB_PID=$!

# Trap signals to clean up background processes
cleanup() {
    echo "Shutting down..."
    kill $API_PID $WEB_PID 2>/dev/null || true
    docker compose -f "$COMPOSE_FILE" down
    exit 0
}
trap cleanup INT TERM

# Wait for both processes
wait $API_PID $WEB_PID

# Foundry AI

Foundry AI is a learning-oriented enterprise knowledge and operations copilot
for compliance and contract workflows. The selected stack is Next.js,
TypeScript, Python, FastAPI, Pydantic, LangChain, LangGraph, PostgreSQL with
pgvector, Ollama, and AWS Bedrock.

The implementation is being built in small steps. The API has a production
quality service foundation: typed configuration, structured logs, RFC 9457
errors, tests, a non-root container image, and a local Ollama generation
endpoint. Persistence, grounded retrieval, Bedrock, and agent workflows are
future steps.

## Repository layout

~~~text
apps/
  api/              FastAPI backend
  web/              Next.js frontend
  worker/           reserved for future background work
packages/           reserved shared packages
infrastructure/     reserved deployment and infrastructure code
docs/
  architecture/     system and backend architecture
  decisions/        architecture decision records (ADRs)
  learning/         staged project learning path
~~~

## Backend quick start

From the repository root, start the API with one command:

~~~bash
./apps/api/dev
~~~

The launcher requires Python 3.13 and handles the virtual environment,
editable project install, development tools, and local `.env` setup. It leaves
an existing `.env` untouched. If you created one before this setup, copy the
new values from `.env.example`, including `GENERATION_ENABLED=true`. Override
the local bind address or port with HOST and PORT.

Check that startup completed:

~~~bash
curl -i http://127.0.0.1:8000/health/ready
~~~

A ready response has status 200, body {"status":"ready"}, and an X-Request-ID
header. Liveness is available at /health/live. OpenAPI at /openapi.json, Swagger
UI at /docs, and Prometheus metrics at /actuator/prometheus are enabled only
when APP_ENV=local. Health endpoints do not expose dependency details.

The readiness check covers application startup only and does not claim that
Ollama is available. The generation endpoint requires a reachable Ollama
instance and a model installed there. Its response explicitly says
`grounding_status: "not_grounded"`: generated text has no source documents and
must not be treated as a verified compliance answer.

Generate text by sending ordered chat messages:

~~~bash
curl -sS http://127.0.0.1:8000/api/v1/generations \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Explain what a vector database does in two sentences."}]}'
~~~

Configure `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, and `OLLAMA_TIMEOUT_SECONDS` in
`apps/api/.env` for your local Ollama instance. The API does not install or
start Ollama or download a model. Run checks with `cd apps/api &&
.venv/bin/python -m ruff check . && .venv/bin/python -m pytest`.

## Container

Build from the repository root:

~~~bash
docker build -f apps/api/Dockerfile -t foundry-ai-api .
docker run --rm -p 8000:8000 foundry-ai-api
~~~

The image runs as a non-root user, keeps API docs and metrics disabled, uses
one Uvicorn worker, and has a container health check. Set `TRUSTED_HOSTS` to a
JSON array of deployment host names. Set `CORS_ORIGINS` to explicit browser
origins. Do not use wildcard values. Generation stays disabled in production
unless it is explicitly enabled and protected with `GENERATION_API_KEY`.

This is a deployable service foundation, not yet a multi-user production
product. Authentication, authorization, request limits, and deployment
management-network policy must be defined before exposing business endpoints.

## Web quick start

The web app uses pnpm:

~~~bash
cd apps/web
pnpm install
pnpm dev
~~~

The development server runs at http://localhost:3000. See
apps/web/README.md for the frontend setup notes.

## Architecture documentation

- System overview: docs/architecture/system-overview.md
- Backend architecture and module boundaries: docs/architecture/backend.md
- Architecture documentation index: docs/architecture/README.md
- Learning path: docs/learning/learning-path.md
- Decisions: docs/decisions/

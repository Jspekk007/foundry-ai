# Foundry AI

Foundry AI is a learning-oriented enterprise knowledge and operations copilot.
Compliance and contract workflows are the longer-term focus, but the initial
customer domain remains open. The web app uses Next.js and TypeScript; the API
uses Python and FastAPI, with PostgreSQL application persistence and a
persistent Chroma document index. LangGraph, pgvector, and AWS Bedrock remain
selected future directions.

The current product foundation includes a streamed chat, a separate Knowledge
Base page, document-grounded responses with source similarity, and saved
response feedback. The API also has typed configuration, structured logs,
RFC 9457 errors, tests, and Ollama/NVIDIA NIM generation adapters. Authentication
and workspace isolation, a complete upload lifecycle, Bedrock, and agent
workflows remain future work. See the [product roadmap](docs/product-roadmap.md)
for the current page map, limitations, and prioritized backlog.

## Repository layout

~~~text
apps/
  api/              FastAPI backend
  web/              Next.js frontend
  worker/           reserved for future background work
packages/           reserved shared packages
infrastructure/     reserved deployment and infrastructure code
docs/
  product-roadmap.md  page-by-page product direction and selectable backlog
  security/           authentication and tenant-isolation learning plan
  architecture/     system and backend architecture
  decisions/        architecture decision records (ADRs)
  learning/         staged project learning path
~~~

## Backend quick start

From the repository root, start PostgreSQL and then the API:

~~~bash
docker compose -f infrastructure/docker/docker-compose.yml up -d postgres
./apps/api/dev
~~~

The API launcher applies pending local database migrations before starting.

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

The readiness check covers application startup only and does not claim that a
model provider is available. The generation endpoint uses Ollama by default;
set `GENERATION_PROVIDER=nvidia`, `NVIDIA_API_KEY`, and `NVIDIA_MODEL` in
`apps/api/.env` or the API process environment to use NVIDIA NIM. The exact
model ID must be available in your NVIDIA API catalog. Prompts sent to NVIDIA
leave your local environment, so do not use sensitive data unless approved.
The response explicitly says `grounding_status: "not_grounded"`: generated
text has no source documents and must not be treated as a verified compliance
answer.

Generate text by sending ordered chat messages:

~~~bash
curl -sS http://127.0.0.1:8000/api/v1/generations \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Explain what a vector database does in two sentences."}]}'
~~~

Configure `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, and `OLLAMA_TIMEOUT_SECONDS` in
`apps/api/.env` for your local Ollama instance. The API does not install or
start Ollama or download a model. For NVIDIA, configure `NVIDIA_API_KEY`,
`NVIDIA_MODEL`, and optionally `NVIDIA_BASE_URL` and `NVIDIA_TIMEOUT_SECONDS`.
The API does not load `.config/nvidia/agent.env` automatically. Run checks from
`apps/api` with `.venv/bin/python -m ruff check .` and
`.venv/bin/python -m pytest`.

## Developer coding agent

The repository includes an optional [OpenCode](https://opencode.ai/) setup that
uses NVIDIA NIM's [Nemotron 3 Nano 30B A3B](https://build.nvidia.com/nvidia/nemotron-3-nano-30b-a3b)
model for coding tasks. Install OpenCode with
`brew install anomalyco/tap/opencode-v2`, make `NVIDIA_API_KEY` available in
the shell environment, then run `opencode` from the repository root. The
project config asks before shell commands and edits, blocks `git push`, and
prevents reading or editing environment files. Use the `reviewer` subagent for
read-only code reviews.

OpenCode does not load `.config/nvidia/agent.env` automatically. Code and
prompts sent to Nemotron are processed by NVIDIA's hosted service; check your
account's API terms, limits, and billing, and do not send data you are not
approved to share.

### Claude Code VS Code extension

NVIDIA's hosted API exposes this model through OpenAI-compatible chat
completions, not Claude Code's Anthropic Messages protocol. This checkout uses
LiteLLM as a local protocol gateway. Start it from the repository root and keep
the terminal running:

```sh
python3 scripts/run_nvidia_claude_gateway.py
```

The launcher reads only `NVIDIA_API_KEY` from `.config/nvidia/agent.env`
(without sourcing the file), sets it for LiteLLM, and binds the gateway to
`127.0.0.1:4000`. It creates a separate random local gateway key with
owner-only file permissions; Claude Code uses that key, never the NVIDIA key.
On first launch, `uvx` installs the pinned LiteLLM proxy and its Python 3.11
runtime in its cache; this does not add project dependencies. The ignored
`.claude/settings.local.json` points Claude Code to that local gateway and
selects its `nemotron` model alias. The gateway also accepts the prior full
model IDs used by existing Claude Code sessions. Start a new Claude Code
session after the gateway is ready. Stop the gateway with Ctrl-C when finished.

The gateway translates Claude Code messages and tool calls to NVIDIA's chat
completions API. Requests and workspace context still leave your machine for
NVIDIA and may incur API charges; follow your account terms and do not send
data you are not approved to share. The proxy listens only on localhost and
the NVIDIA key is not passed to Claude Code.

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

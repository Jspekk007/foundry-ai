# Foundry AI API

This is the FastAPI backend for Foundry AI. It supports local Ollama and
NVIDIA's OpenAI-compatible cloud API, and is organized by feature under
`src/foundry_ai/features`.

The codebase is a modular monolith: `core/` holds shared runtime
infrastructure, `http/` holds shared HTTP concerns, and each
`features/<feature>/` package owns its API boundary and business behavior.
Keep routers thin, do not import one feature's controller from another, and
add nested packages only when they clarify real responsibilities.

Run the local server from the repository root:

```bash
docker compose -f infrastructure/docker/docker-compose.yml up -d postgres
./apps/api/dev
```

The local launcher creates the virtual environment and `.env` when needed,
applies pending Alembic migrations, and then starts the API. It exits rather
than starting with an unavailable database or failed migration.

Apply pending database migrations to the database configured in `apps/api/.env`:

```bash
./apps/api/migrate
```

In deployments, run `alembic upgrade head` as a one-off job using the API
image before rolling out application replicas. The image includes `alembic.ini`
and the migration files; application startup intentionally does not modify
the database schema.

After changing SQLAlchemy models, generate a migration from `apps/api` and
review the generated file before applying it:

```bash
# From apps/api:
.venv/bin/uv run --locked --group dev --extra knowledge alembic revision --autogenerate -m "describe the schema change"

# From the repository root:
./apps/api/migrate
```

Run quality checks:

```bash
cd apps/api
.venv/bin/python -m ruff check .
.venv/bin/python -m pytest
```

Production dependencies are pinned in `uv.lock`. Regenerate it after changing
runtime dependencies with:

```bash
.venv/bin/uv lock
```

Company documents can be uploaded and managed through the Knowledge Base page
or `/api/v1/knowledge/documents`. The API parses supported documents, stores the
originals under `KNOWLEDGE_STORAGE_PATH`, indexes overlapping passages, and
retrieves up to five candidate passages when answering. Set this variable to a
persistent mounted volume in deployments; the default is
`apps/api/var/knowledge`.
Install the vector and parsing dependencies with `uv sync --extra knowledge`.
The first indexing request downloads the `all-MiniLM-L6-v2` embedding model.
Linux installations use CPU-only PyTorch for embeddings, avoiding unused CUDA
runtime libraries in the API image.
Chat prompts use up to the three highest-ranked passages, the latest eight
conversation messages, and a 512-token answer limit to keep model requests
bounded.

Assistant messages retain their retrieved document names and cosine similarity
scores. Users can submit or revise a helpful/not-helpful rating, which is stored
with the answer for later evaluation and training-data curation. Feedback does
not automatically retrain models. When a remote generation provider would
receive company-document excerpts, chat asks for explicit approval first.
Users can approve once or remember consent for the selected model in that
browser; saved permissions can be revoked from the chat header.
The model selector offers the configured fast NVIDIA model and primary model;
`NVIDIA_FAST_MODEL` defaults to
`nvidia/nemotron-3.5-lightning-30b-a3b`. NVIDIA account access to this model
depends on the enabled models in your API catalog.

The corpus is shared across this deployment. The API does not currently
authenticate users or isolate tenants, so protect both the web application and
API behind your organization’s access controls before uploading confidential
documents or exposing it publicly.
The planned OIDC integration and tenant-isolation work is documented in the
[authentication plan](../../docs/security/authentication-plan.md).

The original ingestion, indexing, and retrieval CLI commands remain available;
see the package [README](src/foundry_ai/features/knowledge/README.md).

The generation endpoint is intentionally local-only until the product has
identity and authorization. It returns generated text marked `not_grounded`;
it is not a document-backed or compliance-safe answer.

Ollama is selected by default. To use NVIDIA NIM, set
`GENERATION_PROVIDER=nvidia`, `NVIDIA_API_KEY`, and `NVIDIA_MODEL` in the API
process environment or `apps/api/.env`. The model value must match an
available ID in your NVIDIA API catalog; `NVIDIA_BASE_URL` defaults to
`https://integrate.api.nvidia.com/v1`. The API reads `apps/api/.env` and
process environment variables; it does not load `.config/nvidia/agent.env`
itself. NVIDIA receives the prompts sent to the generation endpoint, so use
only data approved for that external service.

## Postman

Import both files from `postman/` into Postman, then select the **Foundry AI
Local** environment:

- `postman/foundry-ai-api.postman_collection.json`
- `postman/foundry-ai-local.postman_environment.json`

`base_url` defaults to `http://127.0.0.1:8000`. Keep `generation_api_key`
empty for local development. Set it in Postman without committing the value if
you enable generation in a protected environment.

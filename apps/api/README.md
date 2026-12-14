# Foundry AI API

This is the FastAPI backend for Foundry AI. It supports local Ollama and
NVIDIA's OpenAI-compatible cloud API, and is organized by feature under
`src/foundry_ai/features`.

Run the local server from the repository root:

```bash
./apps/api/dev
```

Apply pending database migrations to the database configured in `apps/api/.env`:

```bash
./apps/api/migrate
```

After changing SQLAlchemy models, generate a migration from `apps/api` and
review the generated file before applying it:

```bash
# From apps/api:
.venv/bin/uv run --locked --group dev alembic revision --autogenerate -m "describe the schema change"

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

The standalone ingestion, indexing, and retrieval prototypes live in
`src/foundry_ai/features/knowledge`. Their optional dependencies can be
installed with `uv sync --extra knowledge`; see the package
[README](src/foundry_ai/features/knowledge/README.md) for CLI usage. These
prototypes are not yet connected to the conversation API.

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

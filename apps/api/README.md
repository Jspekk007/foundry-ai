# Foundry AI API

This is the FastAPI backend for Foundry AI. It runs locally with Ollama and is
organized by feature under `src/foundry_ai/features`.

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

The generation endpoint is intentionally local-only until the product has
identity and authorization. It returns generated text marked `not_grounded`;
it is not a document-backed or compliance-safe answer.

## Postman

Import both files from `postman/` into Postman, then select the **Foundry AI
Local** environment:

- `postman/foundry-ai-api.postman_collection.json`
- `postman/foundry-ai-local.postman_environment.json`

`base_url` defaults to `http://127.0.0.1:8000`. Keep `generation_api_key`
empty for local development. Set it in Postman without committing the value if
you enable generation in a protected environment.

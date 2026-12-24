# Backend architecture

## Current baseline

The API is a FastAPI modular monolith packaged from `src/foundry_ai`. It
provides conversation and knowledge APIs, streamed document-grounded chat,
model-provider adapters, PostgreSQL persistence, a persistent Chroma document
index, and Alembic migrations.

The service is **not ready for confidential multi-user traffic**: it has no
user authentication or tenant isolation, and the knowledge corpus is shared
within a deployment. Keep it behind organizational access controls until
identity and authorization are implemented.

## Source layout

```text
apps/api/
├── pyproject.toml                 # package metadata, runtime/dev dependencies, tooling
├── alembic.ini                    # migration runner configuration
├── migrations/                    # versioned PostgreSQL schema changes
├── src/foundry_ai/
│   ├── core/                      # settings, database engine/session, logging
│   ├── http/                      # shared errors, middleware, health/operations routes
│   ├── features/
│   │   ├── conversation/
│   │   │   ├── controllers/       # chat streaming and conversation HTTP adapters
│   │   │   ├── dependencies.py    # feature dependency composition
│   │   │   ├── exceptions/
│   │   │   ├── models/            # SQLAlchemy entities
│   │   │   ├── repositories/      # database queries
│   │   │   ├── schemas/           # API and feature DTOs
│   │   │   └── services/          # chat and conversation use cases, prompt builder
│   │   ├── auth/                  # structural scaffold only; no auth behavior yet
│   │   │   ├── controllers/
│   │   │   ├── models/
│   │   │   ├── providers/
│   │   │   ├── repositories/
│   │   │   ├── schemas/
│   │   │   └── services/
│   │   ├── generation/            # provider-neutral contracts and model adapters
│   │   └── knowledge/             # document API, services, schemas, retrieval/indexing
│   └── main.py                    # application factory and dependency composition
└── tests/
    ├── features/                  # feature-focused tests
    └── test_*.py                  # shared HTTP, configuration, and provider tests
```

## Package and dependency rules

- `core` contains cross-cutting technical infrastructure, not product use cases.
- `http` owns shared HTTP concerns such as middleware, exception handlers, and
  health routes.
- Each `features/<name>` package owns its API adapter, use cases, schemas, and
  persistence/retrieval code. Add nested packages as a feature grows; do not
  create empty `domain`, `application`, or `infrastructure` layers by template.
- `features/auth/` is a requested scaffold only. It is not imported by the
  application and provides no login, token validation, or authorization.
- Controllers validate HTTP input, invoke a use case, and map results/errors to
  HTTP responses. Chat retrieval, prompt preparation, generation, and message
  persistence live in `conversation/services/chat_service.py`; prompt text and
  context limits live in `conversation/services/chat_prompt.py`. Keep transport
  details in the chat controller and feature dependency wiring in
  `conversation/dependencies.py`.
- A feature must not import another feature's controller/router. Cross-feature
  calls should use a service or an explicit dependency provider, with the
  dependency direction kept visible.
- Repositories own queries and persistence mapping; conversation and chat
  services own commits. Keep multi-step persistence in those services rather
  than committing from controllers or repositories.
- `main.py` is the composition root. Keep provider construction, settings,
  database lifecycle, routers, and middleware wiring here rather than in
  feature modules.

## Request and data flow

```text
Next.js
  ├── /api/v1/conversations → conversation HTTP adapter/service
  │     ├── knowledge service → persisted Chroma retrieval index
  │     └── generation port → Ollama or NVIDIA NIM adapter
  └── /api/v1/knowledge/documents → knowledge HTTP adapter/service
        ├── PostgreSQL metadata
        ├── persistent uploaded originals
        └── Chroma index
```

Use `/api/v1` for business resources; keep health and operational endpoints
outside that namespace. Keep provider-specific SDK types behind adapters and
keep source provenance attached from retrieval through the assistant message.
Remote processing requires the existing explicit approval flow.

## Runtime and deployment

- Settings are typed in `core/config.py`; secrets use `SecretStr`. Local
  defaults belong in `.env.example`, never in committed secret files.
- The database URL is required. The API checks database connectivity during
  startup and disposes its engine during shutdown, including failed startup.
- Alembic migrations are packaged with the API image but are **not** run by
  application startup. Apply migrations as a one-off deployment step before
  deploying code that depends on the new schema.
- `KNOWLEDGE_STORAGE_PATH` must be a persistent mounted volume in deployments.
  The Chroma index and uploaded originals need a deliberate backup/restore and
  multi-instance strategy before scaling API replicas.
- Linux installs use CPU-only PyTorch for document embeddings. Model inference
  remains delegated to Ollama or NVIDIA NIM; introduce a GPU dependency profile
  only if embedding inference moves into the API.
- The container runs as a non-root user and has a readiness health check.
  Production deployment must set trusted hosts, database credentials,
  persistent storage, resource limits, and network/access controls explicitly.
- Structured logs and Problem Details responses must not expose prompts,
  document contents, provider credentials, or raw provider errors.

## Production readiness still required

1. Authentication, authorization, tenant/workspace isolation, and rate limits.
2. Defined database transaction ownership and migrations tested against a
   clean PostgreSQL database.
3. Persistent/replicated document-index operations, backup/restore, and
   per-file processing visibility.
4. A private operational metrics interface, data retention policy, and
   deployment-specific secret management.
5. Retrieval and answer evaluation using reviewed, versioned test data.

## Related decisions

- [0002 Modular monolith](../decisions/0002-modular-monolith.md)
- [0003 Hexagonal boundaries](../decisions/0003-hexagonal-architecture.md)
- [0004 HTTP API and errors](../decisions/0004-http-api-and-errors.md)
- [0005 AI provider abstraction](../decisions/0005-ai-provider-abstraction.md)
- [0006 Configuration and operability](../decisions/0006-configuration-and-operability.md)
- [0007 Project scope and stack](../decisions/0007-project-scope-and-stack.md)

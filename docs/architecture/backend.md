# Backend architecture

## Scope and implementation status

The backend is a FastAPI deployment. This is a modular monolith: the
code is divided by business capability, while deployment, process lifecycle, and
initial operations remain one application. This document describes the intended
boundaries; it does not imply that the listed product capabilities exist yet.

The current API contains the FastAPI entry point, shared HTTP documentation
configuration, validated Ollama configuration, and the provider-neutral AI
contract. It has no chat endpoint, conversation application service,
provider client, persistence, or model calls.

## Feature modules

Use feature-first packages beneath `foundry_ai.api`. The AI module keeps its
public API contract under `foundry_ai.api.ai.api`. Its interface stays in
`api`, request and response values are grouped under `api.model`, and neutral
failures are grouped under `api.exception`. Consumers can depend on those
public API packages without importing AI implementation packages:

```text
foundry_ai.api
├── ai
│   ├── api
│   │   ├── model      # public request, response, and stream values
│   │   └── exception  # public provider-neutral failures
│   └── infrastructure # provider adapters and configuration
├── conversation       # conversation and message lifecycle
├── document           # document identity and ingestion lifecycle
├── knowledge          # RAG: chunking, embeddings, indexing, retrieval
├── agent              # agent definitions and orchestration
├── evaluation         # datasets, evaluation runs, and results
├── shared             # only genuinely cross-cutting technical concerns
└── web                # API-wide HTTP configuration and error representation
```

Each feature owns its public contract and implementation. Within a feature,
introduce `api`, `application`, `domain`, and `infrastructure` packages only
when code for those roles exists. Keep provider-specific code inside the AI
module's infrastructure adapters; avoid a global `integrations` package that
cuts across feature ownership.

### Dependency rules

1. A module may use another module only through its documented public API or an
   explicitly defined event contract.
2. Module dependencies are acyclic. Do not share entity classes, repositories,
   or implementation packages between modules.
3. `domain` has no dependency on FastAPI, HTTP, persistence, model SDKs, or other
   infrastructure. `application` coordinates domain behavior and owns the
  outbound ports it needs.
4. Inbound adapters (for example, REST controllers) call application use cases.
   Infrastructure adapters implement application-owned outbound ports.
5. Keep `shared` small. A concept with business meaning belongs to the module
   that owns that meaning, even if another module consumes its public contract.
6. Use synchronous module APIs for direct work. Introduce domain events for
   meaningful state changes and asynchronous work only when there is a concrete
   reliability or decoupling need; do not use events for streamed model tokens.
7. Conversation and other feature modules may depend on
   `foundry_ai.api.ai.api` and its `model` and `exception` subpackages. The
   AI module does not depend on conversation or other consuming features.

Pydantic and Python's type system are the primary tools for contract enforcement.
ArchUnit-equivalent testing should be achieved through thorough integration testing
and strict adherence to the package boundaries defined here.

## Hexagonal architecture

Inside a feature, dependencies point toward application policy and domain
behavior. The application layer defines ports for external capabilities. HTTP,
database, filesystem, and AI provider adapters sit at the boundary and implement
those ports. Keep the model and use-case contracts small and tied to actual
requirements; do not create a generic plugin framework for one Ollama runtime.

```text
REST adapter ──> application use case ──> domain
                       ▲
                       │ implements port
             infrastructure adapter
```

The arrows show source dependencies: application code owns the port; an
infrastructure adapter depends on that port and implements it.

## HTTP API conventions

- Business REST resources live below `/api/v1`; health and management endpoints
  remain outside that prefix.
- Use resource nouns, stable identifiers, standard HTTP methods/status codes,
  and explicit request/response DTOs. Do not expose persistence or provider
  models directly.
- Publish an OpenAPI document. The API document and Swagger UI are enabled in
  the `local` profile; keep them disabled by default until an environment has
  an intentional documentation access policy.
- Use Pydantic `ValidationError` and `ProblemDetail` (RFC 9457) for errors.
  Centralize application-specific exception mapping when the first endpoint is added.
  Validation failures may add a stable `errors` extension; never return stack
  traces, internal exception text, prompts, or document contents in an error.

## AI provider boundary

The AI API exposes synchronous and streaming text generation through the
provider-neutral `LanguageModel` contract. Requests contain ordered system,
user, and assistant messages; options cover temperature and maximum output
tokens. Responses and stream completion events carry the model identifier and
optional usage. Streaming uses `asyncio.Stream` or `AsyncIterator`, with
provider-neutral errors signaled through `onError` and best-effort cancellation
of provider work. Tool calling is outside the initial contract.

Provider implementations belong in infrastructure adapters. Provider choice is
configuration-driven, with one active provider per application instance; this
does not introduce a runtime registry or model router. Keep Ollama HTTP and
configuration details out of the public API. Preserve AWS Bedrock as a future
adapter, without promising capability parity before its behavior is known.

The public contract is present, but no Ollama client, model-generation
application service, or conversation orchestration is implemented yet. The
current typed settings describe the local Ollama endpoint and `qwen3:8b` model.

## Configuration and operations

- `config.py` (or equivalent) contains safe common defaults. `local_config.py` is
  explicit opt-in via `APP_ENV=local`; no production secrets are
  committed. Production values should come from the deployment environment or
  secret manager, not a copied local profile.
- Bind application-owned settings through Pydantic `BaseSettings` classes.
  Keep framework settings in standard environment variables.
- Actuator health and info are exported via standard endpoints. The local
  profile additionally exposes metrics and Prometheus for development.
  Before production, put scrape endpoints on a private management interface or
  protect them with the deployment's network and authentication controls.
- Actuator supplies Prometheus metrics; the Prometheus registry exports
  metrics in Prometheus format. Add bounded, low-cardinality tags only. Do not
  use user, conversation, prompt, document, or model-generated text as a metric
  tag.
- Console logs use structured logging. Log request metadata and
  operational outcomes, not prompts, document contents, credentials, or full
  model responses.
- Graceful shutdown waits up to 30 seconds for active work. A future deployment
  must set its termination grace period longer than that timeout.

This is an architecture baseline, not a claim that the API is ready for
multi-user production traffic.
Authentication/authorization, request limits,
management-network policy, and data-retention rules must be designed before
exposing product endpoints to users.

## Persistence and integration test choices

There is no database in the current backend. Keep SQLAlchemy and Alembic out
of the initial MVP until a persistence engine and schema are selected. Once
PostgreSQL/pgvector is chosen, use Alembic for versioned schema changes and
Testcontainers with the same PostgreSQL major version for persistence integration
tests. Avoid using an in-memory substitute for behavior that depends on
PostgreSQL or pgvector.

## Related decisions

- [0002 Modular monolith](../decisions/0002-modular-monolith.md)
- [0003 Hexagonal architecture](../decisions/0003-hexagonal-architecture.md)
- [0004 HTTP API and errors](../decisions/0004-http-api-and-errors.md)
- [0005 AI provider abstraction](../decisions/0005-ai-provider-abstraction.md)
- [0006 Project Scope and Stack](../decisions/0006-project-scope-and-stack.md)

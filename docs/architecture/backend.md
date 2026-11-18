# Backend architecture

## Scope and implementation status

The backend is a single Spring Boot deployment. This is a modular monolith: the
code is divided by business capability, while deployment, process lifecycle, and
initial operations remain one application. This document describes the intended
boundaries; it does not imply that the listed product capabilities exist yet.

The current API contains only the Spring Boot entry point, validated Ollama
configuration, and shared HTTP documentation configuration. It has no chat
endpoint, application service, persistence, or model calls.

## Feature modules

Use direct, feature-first packages beneath `dev.foundryai.api`:

```text
dev.foundryai.api
├── ai                 # provider-neutral model capability and provider adapters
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
when code for those roles exists. Keep provider-specific code inside the `ai`
module's infrastructure package; avoid a global `integrations` package that
cuts across feature ownership.

### Dependency rules

1. A module may use another module only through its documented public API or an
   explicitly defined event contract.
2. Module dependencies are acyclic. Do not share entity classes, repositories,
   or implementation packages between modules.
3. `domain` has no dependency on Spring, HTTP, persistence, model SDKs, or other
   infrastructure. `application` coordinates domain behavior and owns the
   outbound ports it needs.
4. Inbound adapters (for example, REST controllers) call application use cases.
   Infrastructure adapters implement application-owned outbound ports.
5. Keep `shared` small. A concept with business meaning belongs to the module
   that owns that meaning, even if another module consumes its public contract.
6. Use synchronous module APIs for direct work. Introduce domain events for
   meaningful state changes and asynchronous work only when there is a concrete
   reliability or decoupling need; do not use events for streamed model tokens.

Spring Modulith is the recommended module-level verification and documentation
tool. Add its verification to the architecture test suite as the first feature
module gains real code. ArchUnit is useful for additional rules within a module,
such as keeping domain packages independent of application and infrastructure;
avoid duplicating Modulith's module-boundary checks with a second rule set.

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
- Use Spring's RFC 9457 `ProblemDetail` support for errors. Centralize
  application-specific exception mapping when the first endpoint is added.
  Validation failures may add a stable `errors` extension; never return stack
  traces, internal exception text, prompts, or document content in an error.

## AI provider boundary

The `ai` module owns the narrow application-facing contract for model
capabilities actually used by a feature. Its Ollama adapter owns Ollama HTTP
details. The current Ollama endpoint, model, and timeouts are configuration,
not business rules. Add a provider-selection setting when a second adapter or
runtime selection use case exists. Preserve a seam for AWS Bedrock, but add a
Bedrock adapter only when that target is being integrated. Do not promise
feature parity across providers before the required capabilities are known.

The current typed settings describe the local Ollama endpoint and `qwen3:8b`
model only. There is no provider client or chat orchestration in this setup.

## Configuration and operations

- `application.yml` contains safe common defaults. `application-local.yml` is
  explicit opt-in via `SPRING_PROFILES_ACTIVE=local`; no production secrets are
  committed. Production values should come from the deployment environment or
  secret manager, not a copied local profile.
- Bind application-owned settings through validated `@ConfigurationProperties`
  classes. Keep framework settings in Spring's own namespaces.
- Actuator health and info are exposed by default, with health details hidden.
  The local profile additionally exposes metrics and Prometheus for development.
  Before production, put scrape endpoints on a private management interface or
  protect them with the deployment's network and authentication controls.
- Actuator supplies Micrometer instrumentation; the Prometheus registry exports
  metrics in Prometheus format. Add bounded, low-cardinality tags only. Do not
  use user, conversation, prompt, document, or model-generated text as a metric
  tag.
- Console logs use Spring Boot's ECS structured format. Log request metadata and
  operational outcomes, not prompts, document contents, credentials, or full
  model responses.
- Graceful shutdown waits up to 30 seconds for active work. A future deployment
  must set its termination grace period longer than that timeout.

This is an architecture baseline, not a claim that the API is ready for
multi-user production traffic. Authentication/authorization, request limits,
management-network policy, and data-retention rules must be designed before
exposing product endpoints to users.

## Persistence and integration test choices

There is no database in the current backend. Keep Flyway and Testcontainers out
until a persistence engine and schema are selected. Once PostgreSQL/pgvector is
chosen, use Flyway for versioned schema changes and Testcontainers with the
same PostgreSQL major version for persistence integration tests. Avoid using an
in-memory substitute for behavior that depends on PostgreSQL or pgvector.

## Related decisions

- [0002 Modular monolith](../decisions/0002-modular-monolith.md)
- [0003 Hexagonal architecture](../decisions/0003-hexagonal-architecture.md)
- [0004 HTTP API and errors](../decisions/0004-http-api-and-errors.md)
- [0005 AI provider abstraction](../decisions/0005-ai-provider-abstraction.md)
- [0006 Configuration and operability](../decisions/0006-configuration-and-operability.md)

# Decision 0006: Configuration and operability baseline

- **Status:** Accepted
- **Date:** 2026-11-18

## Context

The backend needs environment-specific AI settings and basic health and metrics
support before feature code is introduced. Local prompts and documents are
sensitive, and management endpoints must not become public data surfaces.

## Decision

- Keep safe shared defaults in `application.yml` and explicit developer settings
  in `application-local.yml`. Activate `local` deliberately. Supply production
  values through deployment environment variables or a secret manager; do not
  commit secrets or add an empty production profile that suggests readiness.
- Bind application settings through validated `@ConfigurationProperties`.
  Keep Spring-owned keys under Spring namespaces.
- Use Spring Boot Actuator with health and info exposed by default, hidden health
  details, liveness/readiness probes, and Micrometer instrumentation.
- Add the Prometheus registry. Expose scrape and raw metrics endpoints only in
  the local profile for now; production exposure requires a private management
  interface or explicit network/authentication policy.
- Use Boot's ECS structured console logging, application name, bounded metric
  labels, and no logging of prompt/document content or secrets.
- Retain graceful shutdown with a 30-second phase timeout. Deployment
  termination grace must exceed it.
- Defer Flyway and Testcontainers until a database is selected. For PostgreSQL
  persistence, use Flyway migrations and PostgreSQL Testcontainers to verify the
  same database behavior used in production.

## Alternatives considered

- **Expose all Actuator endpoints on the main listener:** Rejected because
  metrics and operational details should have an explicit access boundary.
- **Add a database and migration infrastructure preemptively:** Rejected
  because the backend has no persistence feature or schema yet.
- **Use an in-memory database for future PostgreSQL integration tests:**
  Rejected for SQL, migration, and extension behavior that depends on
  PostgreSQL.
- **Add a third-party JSON logging encoder:** Rejected because Spring Boot has
  a built-in ECS formatter.

## Consequences

- Developers must activate the `local` profile to see OpenAPI UI and Prometheus
  endpoints.
- A future deployment needs a deliberate management-network policy and
  authentication/authorization before production traffic is accepted.
- Database migrations and container-backed tests will be added with the first
  persistence feature, not before it.

## Revisit when

- A production deployment defines its platform, management network, secret
  source, metrics scraper, and retention policy.
- PostgreSQL/pgvector or another persistent data store is selected.
- A deployment needs tracing export or additional observability signals.

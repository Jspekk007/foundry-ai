# Decision 0006: Configuration and operability baseline

- **Status:** Accepted
- **Date:** 2026-11-18

## Context

The backend needs environment-specific AI settings and basic health and metrics
support before feature code is introduced. Local prompts and documents are
sensitive, and management endpoints must not become public data surfaces.

## Decision

- Keep typed settings in `core/config.py` and an explicit `.env.example` for
  local development. Activate `local` deliberately. Supply production values
  through deployment environment variables or a secret manager; do not commit
  secrets.
- Bind application settings through Pydantic `BaseSettings` classes.
  Keep framework settings in environment variables.
- Use standard health and info endpoints, hidden health details, liveness/readiness
  probes, and Prometheus instrumentation.
- Add the Prometheus registry. Expose scrape and raw metrics endpoints only in
  the local profile for now; production exposure requires a private management
  interface or explicit network/authentication policy.
- Use structured logging, application name, bounded metric
  labels, and no logging of prompt/document content or secrets.
- Keep generation disabled by default. If it is explicitly enabled in production,
  require an API key while product authentication is still being designed.
- Retain graceful shutdown with a 30-second phase timeout. Deployment
  termination grace must exceed it.
- The project has selected PostgreSQL/pgvector as its persistence target. Add
  SQLAlchemy and Alembic with the first persistence feature, when its schema and
  data behavior are defined. Use Alembic migrations and Testcontainers with the
  same PostgreSQL behavior used in production.

## Alternatives considered

- **Expose all health and metrics endpoints on the main listener:** Rejected because
  metrics and operational details should have an explicit access boundary.
- **Add a database and migration infrastructure before a persistence feature:**
  Rejected because the backend has no persistence behavior or schema yet.
- **Use an in-memory database for future PostgreSQL integration tests:**
  Rejected for SQL, migration, and extension behavior that depends on
  PostgreSQL.
- **Add a third-party JSON logging encoder:** Rejected because Python logging
  standard libraries and tools provide sufficient structured logging.

## Consequences

- Developers must activate the `local` profile to see OpenAPI UI and Prometheus
  endpoints.
- A future deployment needs a deliberate management-network policy and
  authentication/authorization before production traffic is accepted.
- Database migrations and container-backed tests will be added with the first
  persistence feature, not before it.

## Revisit when

- A production deployment defines its platform, management network, secret
  source, metrics scraper, and retention permissions.
- A persistence feature defines the first PostgreSQL/pgvector schema.
- A deployment needs tracing export or additional observability signals.

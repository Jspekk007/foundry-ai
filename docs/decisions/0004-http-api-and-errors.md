# Decision 0004: Versioned HTTP API, OpenAPI, and Problem Details

- **Status:** Accepted
- **Date:** 2026-11-18

## Context

The web client needs a stable HTTP contract. The backend has no application
endpoints yet, so conventions should be established before feature APIs appear.

## Decision

- Put business resources below `/api/v1`; keep actuator/management endpoints outside the
  versioned resource namespace.
- Use FastAPI, explicit transport DTOs, resource-oriented paths, and standard
  HTTP status and method semantics.
- Publish an OpenAPI document with FastAPI's built-in generation and enable its
  document and UI in the explicit local profile. Keep them disabled by default pending an
  environment access policy.
- Enable FastAPI's RFC 9457 Problem Details support. When endpoints are
  introduced, map application exceptions centrally and return stable problem
  types and safe details. Validation errors may use a documented extension.
- Never serialize persistence models, provider request objects, stack traces,
  prompts, or document content as API errors.

## Alternatives considered

- **No version prefix:** Rejected because changing an API contract later would
  require a coordinated client migration.
- **Version every URL including management endpoints:** Rejected because
  operations endpoints are not product resources.
- **A custom error envelope:** Rejected in favor of the interoperable Problem
  Details format already supported by FastAPI.
- **Expose Swagger UI in every environment by default:** Deferred until an
  intentional access policy exists.

## Consequences

- The prefix is explicit in controller mappings and OpenAPI path selection.
- API contract changes need a versioning policy; do not increment the major
  path for additive, backward-compatible changes.
- Error `type` identifiers must remain stable once clients rely on them.

## Revisit when

- The API requires a streaming protocol, authentication scheme, or generated
  client contract; document those decisions before adding them.
- The public documentation environment has a defined authorization policy.

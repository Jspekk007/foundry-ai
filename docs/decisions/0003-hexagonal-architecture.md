# Decision 0003: Hexagonal boundaries inside feature modules

- **Status:** Accepted
- **Date:** 2026-11-18

## Context

The API will call local and potentially hosted AI runtimes and may later use
databases, object storage, and document parsers. Those systems should not become
dependencies of business rules. At the same time, there is no justification for
building a general-purpose plugin or domain framework before use cases exist.

## Decision

- Apply hexagonal dependency direction within feature modules.
- Keep domain code independent of FastAPI and external systems.
- Let application code coordinate use cases and define only the outbound ports
  required by those use cases.
- Keep inbound adapters (initially REST) and outbound adapters (for example,
  Ollama or persistence) in infrastructure-facing packages.
- Add `api`, `application`, `domain`, and `infrastructure` packages as code
  requires them; do not create empty layer classes or generic abstractions.

## Alternatives considered

- **Controllers calling provider or repository implementations directly:**
  Rejected because transport and infrastructure details would leak into
  application behavior.
- **A full DDD/Clean Architecture framework in every package:** Rejected as
  unnecessary ceremony for the current empty feature modules.

## Consequences

- Provider or storage replacement can happen at an adapter boundary when there
  is a real replacement requirement.
- The application owns port interfaces, which can add a small amount of
  indirection but keeps dependencies pointing inward.
- Do not create one port per external class method; model only capabilities
  needed by a use case.

## Revisit when

- A use case shows that the current layer split adds indirection without
  isolating a changing dependency.
- A provider capability does not fit the existing AI contract and needs an
  explicit capability extension.

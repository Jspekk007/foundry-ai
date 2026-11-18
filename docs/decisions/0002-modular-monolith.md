# Decision 0002: Modular monolith and module boundaries

- **Status:** Accepted
- **Date:** 2026-11-18

## Context

Foundry AI is starting as one Spring Boot API, but its planned capabilities
include AI providers, conversations, documents, RAG, agents, and evaluations.
A single deployment is appropriate now; unrestricted package access would make
later changes harder and could couple business rules to infrastructure.

## Decision

- Keep one deployable Spring Boot application and organize code by feature under
  `dev.foundryai.api`.
- Treat `ai`, `conversation`, `document`, `knowledge`, `agent`, and `evaluation`
  as separate modules with owned contracts and implementation packages.
- Permit module dependencies only through public APIs or explicit event
  contracts. Keep the dependency graph acyclic.
- Use Spring Modulith to discover, verify, and document module boundaries when
  the first feature module has implementation code.
- Use ArchUnit only for additional architectural rules Modulith does not cover,
  such as dependencies between hexagonal layers. Do not duplicate module
  boundary rules.
- Keep `shared` limited to cross-cutting technical code; business concepts stay
  with their owning feature.

## Alternatives considered

- **Package by technical layer:** Rejected because it makes a feature's rules
  and dependencies span many unrelated packages.
- **Separate Maven modules or microservices now:** Rejected because the project
  has no feature code or independent deployment requirement to justify the
  added build and operational complexity.
- **Rely on naming and code review only:** Rejected as the long-term boundary
  mechanism; use structural verification once modules contain code.
- **Use Spring Modulith and ArchUnit for identical checks:** Rejected as
  redundant. Their roles are module boundaries and extra intra-module rules.

## Consequences

- Features remain independently understandable while sharing one process and
  deployment.
- Module APIs and events become deliberate boundaries; cross-module changes may
  require more coordination than direct access to implementation classes.
- Spring Modulith is a framework-specific choice. Its version must match the
  Spring Boot generation; the 2.1 line targets Boot 4.1. Introduce its test
  dependency with architecture verification rather than adding event
  publication infrastructure before there are events.
- No module has its own deployable artifact or database schema by default.

## Revisit when

- A module has a distinct scaling, security, availability, or release need that
  justifies deployment separation.
- The module graph shows a stable boundary that cannot be maintained in the
  monolith.
- A second database or asynchronous event workflow becomes a concrete need.

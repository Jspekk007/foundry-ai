# Decision 0002: Modular monolith and module boundaries

- **Status:** Accepted
- **Date:** 2026-11-18

## Context

Foundry AI is starting as one FastAPI application, but its planned capabilities
include AI providers, conversations, documents, RAG, agents, and evaluations.
A single deployment is appropriate now; unrestricted package access would make
later changes harder and could couple business rules to infrastructure.

## Decision

- Keep one deployable FastAPI application and organize code by feature under
  `foundry_ai.features`.
- Treat `generation`, `conversation`, `document`, `knowledge`, `agent`, and
  `evaluation` as separate modules with owned contracts and implementation
  packages.
- Permit module dependencies only through public APIs or explicit event
  contracts. Keep the dependency class acyclic.
- Use clear-module organization and type-hinting to verify and document module
  boundaries when the first feature module has implementation code.
- Use application-level architecture rules for additional architectural checks,
  such as ensuring dependencies between hexagonal layers. Do not duplicate
  module boundary rules.
- Keep `core` and `http` limited to cross-cutting technical code; business
  concepts stay with their owning feature.

## Alternatives considered

- **Package by technical layer:** Rejected because it makes a feature's rules
  and dependencies span many unrelated packages.
- **Separate Python packages or microservices now:** Rejected because the project
  has no feature code or independent deployment requirement to justify the
  added build and operational complexity.
- **Rely on naming and code review only:** Rejected as the long-term boundary
  mechanism; use structural verification once modules contain code.
- **Use redundant checks:** Rejected as redundant. Their roles are module
  boundaries and extra intra-module rules.

## Consequences

- Features remain independently understandable while sharing one process and
  deployment.
- Module APIs and events become deliberate boundaries; cross-module changes may
  require more coordination than direct access to implementation classes.
- Package organization is a design choice. Its implementation must match
  the project's selected standards; the 1.0 line targets base Python 3.x.
  Introduce verification with architecture tests rather than adding
  event publication infrastructure before there are events.
- No module has its own deployable artifact or database schema by default.

## Revisit when

- A module has a distinct scaling, security, availability, or release need that
  justifies deployment separation.
- The module graph shows a stable boundary that cannot be maintained in the
  monolith.
- A second database or asynchronous event workflow becomes a concrete need.

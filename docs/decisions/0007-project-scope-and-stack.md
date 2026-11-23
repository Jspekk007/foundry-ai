# Decision 0007: Project scope and tech stack

## Status
Accepted

## Context
The project is moving from its earlier Java backend baseline to a Python-first
backend to support the goal of becoming an AI engineer or forward deployed
engineer. This decision records the selected stack and domain focus.

## Decision
Build **Foundry AI**, an enterprise knowledge and operations copilot, using:

- **Frontend:** Next.js (React, TypeScript, SCSS Modules)
- **Backend:** Python (FastAPI, Pydantic, SQLAlchemy)
- **AI Orchestration:** LangChain, LangGraph
- **Data & Models:** PostgreSQL + PgVector, Ollama, AWS Bedrock
- **Infrastructure:** Docker, Terraform, GitHub Actions
- **Quality & Observability:** Pytest, LangSmith, OpenTelemetry, AWS CloudWatch

**Domain focus:** corporate compliance and contract management (Legal/Finance).

This decision selects the target technologies; it does not require every
technology to be installed in the first backend increment. Follow the local-first
and operational decisions when sequencing providers, persistence, and
infrastructure.

## Rationale
### Why Python-first?
To build practical Python backend experience and use the broad Python tooling
around AI applications.

### Why Legal/Compliance?

Legal and finance documents need careful retrieval and evidence handling. This
domain gives the project concrete problems to solve:

- **Context-aware chunking:** Preserve section hierarchy in contracts.
- **Verifiable citations:** Return source passages and locations for claims.
- **Human approval:** Require review before an AI-generated external action,
  such as sending a legal notice.

### Why LangGraph?

Use stateful workflows for multi-step tasks, especially those with wait states
for human approval. Keep those workflows out of the health-only service until a
concrete AI feature is implemented.

## Consequences
- Retrieval needs deliberate embedding and chunking strategies.
- High-precision use cases need human-verified evaluation data.
- Factual responses must be grounded in source evidence, and sensitive actions
  must pass human approval.
- Earlier implementation sequencing remains in effect: add provider clients,
  orchestration libraries, SQLAlchemy, and migrations with the feature that
  needs them. The AI provider contract and configuration decisions continue to
  define those boundaries.

# Architecture

## Purpose

Foundry AI is a learning-oriented enterprise knowledge and operations copilot
for compliance and contract workflows. These documents record the accepted
architecture and the reasons behind it. They distinguish implemented
capabilities from the selected future stack.

## Current baseline

~~~text
User
  │
  ▼
Next.js + React + TypeScript
  │  HTTP
  ▼
FastAPI + Pydantic
  ├── health, info, configuration, request IDs, structured logs
  └── POST /api/v1/generations → Ollama (ungrounded text)
~~~

The FastAPI service exposes a non-streaming text generation endpoint through
Ollama. It does not yet use a database or retrieve grounding sources.

## Selected direction

~~~text
Next.js / TypeScript → FastAPI / Python → LangChain and LangGraph
                                      ├→ Ollama locally
                                      └→ AWS Bedrock in cloud deployments

Documents → extraction → chunking → embeddings → PostgreSQL + pgvector
Question → retrieval → grounded answer with source references
                       └→ LangGraph approval flow before sensitive actions
~~~

PostgreSQL/pgvector, document retrieval, agent workflows, evaluations, and AWS
deployment will be implemented when their application use cases are introduced.
The local Ollama generation integration is implemented. Keep the API as a
modular monolith, and add only boundaries and infrastructure that support a
real feature.

## Documents

- [System overview](./system-overview.md): components, request flow, evolution,
  and quality attributes.
- [Backend architecture](./backend.md): module boundaries, dependency rules,
  HTTP conventions, provider boundaries, and operations.
- [Data schema](./data-schema.md): proposed legal-document and retrieval data
  model; no migrations have been created yet.
- [Decision 0001: local-first baseline](../decisions/0001-local-first-baseline.md)
- [Decision 0002: modular monolith](../decisions/0002-modular-monolith.md)
- [Decision 0003: hexagonal boundaries](../decisions/0003-hexagonal-architecture.md)
- [Decision 0004: versioned HTTP API and errors](../decisions/0004-http-api-and-errors.md)
- [Decision 0005: AI provider abstraction](../decisions/0005-ai-provider-abstraction.md)
- [Decision 0006: configuration and operability](../decisions/0006-configuration-and-operability.md)
- [Decision 0007: project scope and stack](../decisions/0007-project-scope-and-stack.md)
- [Learning path](../learning/learning-path.md): staged implementation and
  questions to answer while building.

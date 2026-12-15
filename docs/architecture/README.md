# Architecture

## Purpose

Foundry AI is a learning-oriented enterprise knowledge and operations copilot.
Compliance and contract workflows are the longer-term focus, while the initial
customer domain remains open. These documents record the accepted architecture
and distinguish implemented capabilities from the selected future stack.

## Current baseline

~~~text
User
  │
  ▼
Next.js + React + TypeScript
  ├── Chat (/)
  └── Knowledge Base (/knowledge)
  │  HTTP
  ▼
FastAPI + Pydantic
  ├── conversation and document APIs
  ├── streamed, document-grounded chat and saved feedback
  └── Ollama / NVIDIA NIM generation providers
       ├── PostgreSQL application persistence
       └── persistent Chroma document index
~~~

The current implementation supports conversation persistence, document upload
and retrieval, source metadata, and response feedback. It does not yet
authenticate users or isolate tenants; see the [product roadmap](../product-roadmap.md)
before using company-confidential material.

## Selected direction

~~~text
Next.js / TypeScript → FastAPI / Python → LangChain and LangGraph
                                      ├→ Ollama locally
                                      └→ AWS Bedrock in cloud deployments

Documents → extraction → chunking → embeddings → PostgreSQL + pgvector
Question → retrieval → grounded answer with source references
                       └→ LangGraph approval flow before sensitive actions
~~~

The long-term architecture includes managed deployment, evaluated retrieval,
tenant-aware access control, and reviewable agent workflows. PostgreSQL/pgvector
remains a selected direction, while the current document index uses Chroma.
LangGraph actions, AWS Bedrock, and external document connectors are not yet
implemented. Keep the API as a modular monolith, and add infrastructure only
when it supports a real feature.

## Documents

- [System overview](./system-overview.md): components, request flow, evolution,
  and quality attributes.
- [Product roadmap](../product-roadmap.md): current product baseline, page
  responsibilities, risks, and selectable feature backlog.
- [Authentication and tenant isolation plan](../security/authentication-plan.md):
  security-first OIDC integration and Python learning path for multi-tenant
  authorization.
- [Backend architecture](./backend.md): module boundaries, dependency rules,
  HTTP conventions, provider boundaries, and operations.
- [Data schema](./data-schema.md): implemented persistence baseline and
  proposed future legal-document/retrieval model.
- [Decision 0001: local-first baseline](../decisions/0001-local-first-baseline.md)
- [Decision 0002: modular monolith](../decisions/0002-modular-monolith.md)
- [Decision 0003: hexagonal boundaries](../decisions/0003-hexagonal-architecture.md)
- [Decision 0004: versioned HTTP API and errors](../decisions/0004-http-api-and-errors.md)
- [Decision 0005: AI provider abstraction](../decisions/0005-ai-provider-abstraction.md)
- [Decision 0006: configuration and operability](../decisions/0006-configuration-and-operability.md)
- [Decision 0007: project scope and stack](../decisions/0007-project-scope-and-stack.md)
- [Learning path](../learning/learning-path.md): staged implementation and
  questions to answer while building.

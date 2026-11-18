# Architecture

## Purpose

This project is a learning-oriented, local-first document assistant. The goal is to
build a useful chatbot that can answer questions about and help analyze many kinds
of documents, while learning how the AI system works—not just wiring together a
model and a UI.

These documents are the current architectural baseline and the reasoning behind
it. They are context for future contributors and agents, not a claim that every
planned component already exists. Update them when implementation or constraints
change.

## Current baseline

```text
User
  │
  ▼
Next.js + React + TypeScript
  │  HTTP; streamed responses where useful
  ▼
Spring Boot API (Java)
  │  provider interface / adapter
  ▼
Ollama on the developer's Mac
  └── locally selected language model
```

The API owns orchestration. The web app owns the user experience. Ollama is the
initial inference runtime; model choice should be configurable so models can be
compared without changing the user interface or core application flow.

## Evolution path (not part of the initial implementation)

```text
Documents → extraction → chunking → embeddings → PostgreSQL + pgvector
                                                     │
Question → retrieval ────────────────────────────────┘
    → context-grounded generation → answer + source references
```

Evaluation and application events should be introduced as the system gains
retrieval and document workflows. AWS is a possible deployment path, not a
current dependency or a reason to build cloud-specific abstractions up front.

## Documents

- [System overview](./system-overview.md): components, request flow, evolution,
  and quality attributes.
- [Backend architecture](./backend.md): module boundaries, dependency rules,
  API conventions, AI seams, and the operations baseline.
- [Decision 0001: local-first application baseline](../decisions/0001-local-first-baseline.md):
  choices, alternatives, consequences, and reconsideration triggers.
- [Decisions 0002–0006](../decisions/0002-modular-monolith.md): backend
  structure, hexagonal boundaries, HTTP conventions, provider abstraction,
  configuration, and operations.
- [Learning path](../learning/learning-path.md): staged implementation and
  questions to answer while building.

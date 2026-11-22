# Decision: Project Scope and Tech Stack Selection

## Status
Accepted

## Context
We are transitioning the project from an enterprise Java backend to a Python-first backend to align with the goals of an Applied AI Engineer. This document captures the core technology stack and the domain focus chosen for the project.

## Decision
We will build **Foundry AI**, an Enterprise Knowledge & Operations Copilot, using the following stack:

- **Frontend:** Next.js (React, TypeScript, SCSS Modules)
- **Backend:** Python (FastAPI, Pydantic, SQLAlchemy)
- **AI Orchestration:** LangChain, LangGraph
- **Data & Models:** PostgreSQL + PgVector, Ollama, AWS Bedrock
- **Infrastructure:** Docker, Terraform, GitHub Actions
- **Quality & Observability:** Pytest, LangSmith, OpenTelemetry, AWS CloudWatch

**Domain Focus:** Corporate Compliance & Contract Management (Legal/Finance).

## Rationale
### Why Python-first?
To align with the current industry standard for AI engineering and access the most mature tooling (LangChain, etc.).

### Why Legal/Compliance?
Unlike a simple product catalog, legal documents are unstructured and require high-precision retrieval. This forces us to solve difficult RAG problems:
- **Semantic Chunking:** Handling hierarchical context in contracts.
- **Verifiable Citations:** Ensuring the AI provides exact source snippets.
- **Human-in-the-Loop:** Managing stateful workflows where a human must approve an AI-generated action (e.g., sending a legal notice).

### Why LangGraph?
We need a stateful orchestration layer to handle complex, multi-step workflows (especially those requiring human approval) that simple linear chains cannot manage effectively.

## Consequences
- **Complexity:** Higher complexity in retrieval (requires better embedding and chunking strategies).
- **Reliability:** High-precision requirements mean we must prioritize "Ground Truth" and evaluation frameworks (like RAGAS).
- **Verification:** Every response must be tied to a source to ensure safety in a legal context.

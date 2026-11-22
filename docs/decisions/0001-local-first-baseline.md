# Decision 0001: Local-first application baseline

- **Status:** Accepted as the starting direction
- **Date:** 2026-11-18

## Context

This is a personal learning project intended to become a document-analysis
chatbot. It should make the mechanics of AI orchestration, model comparison,
retrieval, evaluation, and event-driven workflows understandable. The first
runtime target is one developer's Mac, with a possible AWS path later.

## Decision

- Build the user interface with Next.js, React, and TypeScript.
- Expose a FastAPI in Python as the orchestration and HTTP boundary.
- Use HTTP for client/API communication and stream responses when useful.
- Run initial inference locally through Ollama.
- Make the selected Ollama model configurable.
- Keep provider-specific behavior behind a small adapter boundary in the API.
- Defer PostgreSQL/pgvector, document ingestion, durable event infrastructure,
  and AWS deployment until their use cases are being implemented.

## Why

- The browser client and Python API have clear responsibilities and can be
  developed and understood independently.
- A local model runtime enables hands-on experimentation without making a
  hosted inference service a prerequisite.
- A configurable model makes comparisons practical while preserving the same
  application path.
- Separating provider details from orchestration creates a useful seam for
  learning and future change without committing to a broad framework.
- Deferring persistence and cloud infrastructure keeps the first learning loop
  small; adding them later can be driven by document and deployment needs.

## Alternatives considered

- **Call Ollama directly from the browser:** Rejected because it couples the UI
  to the local inference API and exposes provider-specific behavior at the
  client boundary. The API is the intended orchestration boundary.
- **Start with a hosted model or AWS:** Deferred because local inference is the
  learning goal and cloud introduces cost, credentials, and data-boundary
  decisions before they are needed.
- **Build a fully general multi-provider framework:** Rejected for now. One
  provider is not enough evidence to know which abstractions are genuinely
  shared.
- **Add vector storage and a full RAG pipeline immediately:** Deferred until
  there are document ingestion and question-answering use cases that can guide
  chunking, metadata, retrieval, and evaluation choices.

## Consequences and risks

- Local performance and model quality depend on the Mac and chosen model.
- The API adds a component to develop and run, but makes orchestration explicit.
- Streaming needs careful handling of disconnects, errors, and partial answers.
- Local inference does not by itself solve persistence, privacy, or security
  once documents, logs, backups, or cloud services are introduced.
- A provider adapter can become over-designed; add capabilities only when a real
  provider or model difference requires them.
- Future RAG needs evaluation and source provenance; vector similarity is not
  proof that an answer is correct.

## Revisit when

- A second inference provider or remote inference deployment is needed.
- Users need durable conversations or document libraries.
- The application must process documents in the background or reliably retry
  failed work.
- Local hardware is no longer sufficient or deployment to AWS becomes a
  concrete requirement.
- Evaluations show that the current retrieval, model, or streaming choices are
  inadequate.

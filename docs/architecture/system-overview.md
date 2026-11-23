# System overview

## Scope and current status

Foundry AI is an enterprise knowledge and operations copilot focused on
compliance and contract workflows. The selected stack is a TypeScript Next.js
client and a Python FastAPI backend, with LangChain and LangGraph for AI
workflows, PostgreSQL/pgvector for persistence and retrieval, and Ollama or AWS
Bedrock for model inference.

The current backend slice starts the FastAPI application, validates settings,
emits structured request logs, returns safe health/info responses, and maps
failures to RFC 9457 Problem Details. `POST /api/v1/generations` calls the
configured local Ollama model and returns text clearly marked as ungrounded.
It is disabled by default and requires an explicit API key when enabled in
production. It does not yet connect to a database or external business system.

## Components and responsibilities

| Component | Current responsibility | Planned responsibility |
| --- | --- | --- |
| Next.js, React, TypeScript | Frontend application shell | Chat, document workflows, citations, approval UI |
| FastAPI backend | HTTP boundary, configuration, health checks, generation, request IDs, safe errors | Application orchestration and REST/SSE APIs |
| Generation feature | Provider-neutral text port and Ollama generation | Bedrock adapter and richer model capabilities |
| LangGraph workflows | Not implemented | Stateful retrieval, review, and action flows with explicit human approval |
| PostgreSQL/pgvector | Deferred | Application data, document metadata, chunks, and vector search |
| Ollama | Local inference provider for the generation endpoint | Managed local inference for development |
| AWS Bedrock | Future cloud provider | Hosted inference when deployment and data-boundary decisions are made |

## Request and workflow boundaries

The browser communicates with the backend over HTTP. Business resources belong
under /api/v1; health and operational endpoints remain outside that namespace.
Use REST for business requests and Server-Sent Events (SSE) for streamed
responses. Define SSE event names, error behavior, and cancellation semantics
when streaming is added.

The future document workflow should preserve source provenance from extraction
through retrieval and answer generation. Every answer must cite verifiable
sources; if evidence is missing, the response should say so. Actions that affect
external systems, PII, or sensitive company data must pause for explicit human
approval. LangGraph is the intended stateful workflow engine for these
multi-step and approval flows.

## Document question answering evolution

Treat question answering as observable stages:

1. Accept a document and record its identity and processing status.
2. Extract text using format-appropriate parsers and retain page/section
   provenance.
3. Split extracted content into chunks and attach source metadata.
4. Create embeddings using the selected model provider.
5. Store document metadata, chunks, and vectors in PostgreSQL/pgvector.
6. Retrieve relevant chunks and pass bounded context to the language model.
7. Return the answer with source references and make retrieval/generation
   results available for evaluation.

Parsing, chunking, embedding, retrieval, and generation can each fail or reduce
answer quality. Keep these stages distinguishable so poor answers can be
diagnosed. For legal and financial material, preserve values, units, dates,
tables, and source locations where the task requires them; vector similarity
alone is not proof.

## Safety, evaluation, and traceability

- **Human review:** Require explicit approval before sensitive or external
  actions. Keep the approval request, decision, and resulting action traceable.
- **Grounding:** Return source references for factual answers and state clearly
  when relevant evidence cannot be verified.
- **Auditability:** Record workflow stages and tool calls without logging
  prompts, document contents, credentials, or full model responses.
- **Evaluation:** Use a versioned set of human-verified questions and evidence.
  Assess retrieval and answer quality separately.
- **Observability:** Add LangSmith/OpenTelemetry traces with the AI workflows,
  and keep metric labels bounded and free of user or document content.

## Operations and future deployment

The backend is a single modular monolith. It should remain one deployable
application until a feature has a concrete need for independent scaling,
security, availability, or release. PostgreSQL, AWS infrastructure, background
workers, and event brokers should be added when their use cases are implemented.

Before accepting user traffic, define authentication/authorization, request
limits, data retention, secret handling, and the management-network policy.
Moving inference or documents to AWS changes privacy, cost, availability, and
data residency. Do not expose a developer's local Ollama service publicly.

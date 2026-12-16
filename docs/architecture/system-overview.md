# System overview

## Scope and current status

Foundry AI is an enterprise knowledge and operations copilot. Compliance and
contract workflows are the longer-term focus, while the initial customer
domain remains open. The web app uses a TypeScript Next.js client and a Python
FastAPI backend. It currently provides chat at `/` and document management at
`/knowledge`. The API supports
persisted conversations, document upload and retrieval, streamed grounded
answers with source metadata, and saved response feedback. Documents are
indexed in persistent Chroma; generation providers include Ollama and NVIDIA
NIM.

The service also provides typed configuration, structured request logs, safe
health/info responses, and RFC 9457 Problem Details. It does not yet
authenticate users or isolate tenants. LangGraph action workflows, AWS
Bedrock, and external document connectors remain future work. The product
page map and prioritized work are tracked in the
[product roadmap](../product-roadmap.md).

## Components and responsibilities

| Component | Current responsibility | Planned responsibility |
| --- | --- | --- |
| Next.js, React, TypeScript | Chat and Knowledge Base pages | More complete source inspection, upload lifecycle, and administration UI |
| FastAPI backend | HTTP boundary, configuration, conversations, knowledge APIs, streaming, request IDs, safe errors | Authentication, authorization, tenant boundaries, and broader orchestration |
| Generation providers | Ollama and NVIDIA NIM | Additional providers when deployment and data-boundary decisions are made |
| Knowledge retrieval | Document parsing, embeddings, persistent Chroma index, source metadata | Better provenance, lifecycle visibility, and measured retrieval quality |
| PostgreSQL | Application persistence | Tenant-aware data model and production operations |
| LangGraph workflows | Not implemented | Reviewable multi-step research and action flows with explicit human approval |
| AWS Bedrock | Not implemented | Hosted inference if deployment and data-boundary decisions require it |

## Request and workflow boundaries

The browser communicates with the backend over HTTP. Business resources belong
under `/api/v1`; health and operational endpoints remain outside that
namespace. Chat already streams responses. Preserve explicit event/error
semantics and cancellation behavior as the streaming contract evolves.

Preserve source provenance from extraction through retrieval and answer
generation. Similarity indicates retrieval relevance, not source credibility
or answer confidence. Where evidence is missing, the response should say so.
Actions that affect external systems, PII, or sensitive company data must pause
for explicit human approval. LangGraph is the intended stateful workflow
engine for future multi-step and approval flows.

## Document question answering: current state and evolution

The initial document-grounded chat path is implemented:

1. Accept supported document formats and parse their contents.
2. Split extracted content into chunks, create embeddings, and persist the
   retrieval index in Chroma.
3. Retrieve relevant chunks and pass bounded context to the language model.
4. Return the answer with source names and similarity metadata.
5. Save helpful/not-helpful feedback for later review.

The next gaps are visible per-file processing status and recovery, richer
page/section provenance, document versioning, evidence inspection, and
retrieval/answer evaluation. Keep parsing, chunking, embedding, retrieval, and
generation distinguishable so failures can be diagnosed. For legal and
financial material, preserve values, units, dates, tables, and source
locations where the task requires them; vector similarity alone is not proof.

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
security, availability, or release. Background workers and event brokers
should be added when their use cases are implemented.

Before accepting user traffic, define authentication/authorization, request
limits, data retention, secret handling, and the management-network policy.
Moving inference or documents to AWS changes privacy, cost, availability, and
data residency. Do not expose a developer's local Ollama service publicly.

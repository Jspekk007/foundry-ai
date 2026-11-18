# System overview

## Scope and current status

The intended product is a chatbot for exploring documents: users should be able
to ask questions, analyze content, and eventually work with complex material such
as financial documents. The initial system is deliberately narrower: a web
client, a Java API, and local model inference through Ollama.

This describes the target direction, not a completed product implementation.
The Spring Boot API currently contains only its bootstrap class, typed local AI
configuration, and HTTP documentation configuration; it has no chat endpoint,
application service, persistence, or model call.

## Components and responsibilities

| Component | Initial responsibility | Later responsibilities |
| --- | --- | --- |
| Next.js, React, TypeScript | Chat interface, request submission, rendering streamed answers and errors | Document upload and management, citations, analysis views |
| Spring Boot API | HTTP boundary, request validation, orchestration, provider selection, response streaming | Document workflows, retrieval orchestration, persistence and event handling |
| Model provider adapter | Keep application orchestration separate from Ollama-specific HTTP details | Allow another inference runtime when there is a concrete need |
| Ollama on the Mac | Run local inference and allow switching among locally available models | Remain a local option, or be replaced/coordinated with a deployment inference service |
| PostgreSQL with pgvector (future) | Not required for the initial chat path | Store application/document metadata and vectors when persistence and semantic retrieval are needed |

Keep the provider boundary small and useful: it should isolate provider-specific
request/response behavior, not attempt to support every possible model feature
before there is a second provider to learn from.

## Initial request flow

1. The user submits a prompt in the web client.
2. The client calls the Spring Boot API over HTTP.
3. The API validates the request and orchestrates a model request through its
   provider adapter.
4. The adapter calls the configured Ollama endpoint and model.
5. The API streams response chunks to the client using an HTTP streaming
   mechanism (for example, Server-Sent Events) if streaming is enabled.
6. The client renders the answer and reports failures distinctly from completed
   responses.

Choose and document the exact streaming protocol when implementing the endpoint.
Streaming model tokens to a connected client is not the same thing as publishing
domain events to a message broker.

## Document question-answering evolution

Treat document question answering as a pipeline with observable stages:

1. Accept a document and record its identity and processing status.
2. Extract text using format-appropriate parsers; retain page/section provenance.
3. Split extracted content into chunks and attach source metadata.
4. Create embeddings using a selected embedding model.
5. Store document metadata, chunks, and vectors in PostgreSQL/pgvector.
6. Retrieve relevant chunks for a question and pass bounded context to the
   language model.
7. Return an answer with source references, and make retrieval and generation
   results available for evaluation.

Parsing, chunking, embedding, retrieval, and generation can each fail or degrade
answer quality. Keep these stages distinguishable so a poor answer can be
diagnosed rather than attributed vaguely to “the model.”

Do not assume vector similarity alone is sufficient for financial or other
complex documents. Preserve structured values, units, dates, tables, and source
locations when the document task needs them; test numerical answers against
known examples before treating them as trustworthy.

## Evaluation and events

Evaluation is a feedback loop, not a single model score. Start with a small,
versioned set of representative questions and expected evidence/answers. As RAG
arrives, assess retrieval quality separately from answer quality, then compare
changes to a recorded baseline. Record the model, prompt, embedding model, and
relevant retrieval settings for each comparison.

Use events to make meaningful workflow transitions observable (for example,
document accepted, processing failed, indexing completed). Define what each
event means and who consumes it before introducing a broker. Initially, direct
application code and logs may be enough. Do not treat every streamed token as a
durable business event.

## Operational and quality considerations

- **Privacy:** Local inference keeps prompts on the developer's machine in the
  initial setup, but later persistence, telemetry, backups, and cloud services
  each change the data boundary. Make those boundaries explicit.
- **Model variability:** Model outputs, supported context sizes, latency, and
  resource usage vary. Record model configuration and compare using evaluations.
- **Streaming:** Handle disconnects, timeouts, partial output, cancellation, and
  provider errors. A stream ending is not necessarily a successful answer.
- **Resource limits:** Local model size and concurrent requests are constrained
  by Mac hardware. Measure before adding concurrency or larger models.
- **Grounding:** Once documents are involved, show where claims came from and
  communicate when relevant evidence was not found.
- **Extensibility:** Prefer configuration and narrow interfaces at boundaries.
  Avoid premature distributed services, generic plugin systems, or cloud
  abstractions without a demonstrated need.

## AWS as an option

An eventual AWS deployment could move the API, database, document storage, and
inference to managed or hosted services. This will change cost, privacy,
operations, and model availability. Keep application-level contracts clear,
but defer AWS-specific choices until a real deployment requirement exists.
Revisit data residency, secret handling, access control, backups, scaling, and
inference costs before moving user documents or prompts off the local machine.

### Topology question to resolve before deployment

The local-first flow assumes the API can reach Ollama on the developer's
machine—typically because both run locally. A cloud-hosted API cannot normally
reach an Ollama process bound to a private Mac network. Do not solve this by
exposing the local inference endpoint publicly. Before deployment, decide
whether inference also moves to a cloud service, the API remains local, or a
deliberately secured connectivity design is needed. Each choice changes privacy,
availability, and operating cost.

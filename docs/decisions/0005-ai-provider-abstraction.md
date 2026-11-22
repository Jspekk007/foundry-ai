# Decision 0005: AI provider abstraction

- **Status:** Accepted
- **Date:** 2026-11-18

## Context

The initial runtime is Ollama with Qwen3 8B. AWS Bedrock is a future target,
but provider capabilities and APIs may differ. Conversation and other feature
modules need a stable way to request generation without importing provider or
web-framework types. The initial capability is limited to text generation; tool
calling and conversation orchestration are outside this contract.

## Decision

- Treat AI as an independent capability. Its public Python contract is in
  `foundry_ai.api.ai.api`; feature modules such as conversation may
  depend on that package and its `model` and `exception` subpackages, while the
  AI module must not depend on conversation.
- Keep `LanguageModel` in the API root, public request and response value types
  in `api.model`, and provider-neutral failures in `api.exception`. Do not put
  these cross-module contract types in the internal domain package.
- Expose a small `LanguageModel` API for synchronous generation and streaming.
  Requests contain an ordered list of system, user, and assistant messages.
  Options are limited to temperature and maximum output tokens; provider-specific
  settings stay in adapters.
- Return generated text, the selected model identifier, and optional token usage.
  Streaming uses `AsyncIterator` with text-delta events and one completion
  event on success. It does not expose framework-specific types.
- Use provider-neutral exceptions for provider unavailability, rate limiting,
  invalid or unsupported requests, and unexpected generation failures.
- Place provider implementations in infrastructure adapters. Select the
  provider from application configuration, with exactly one active provider per
  application instance. Do not build a provider registry or runtime router.
- Keep Ollama as the current local runtime and Bedrock as a future adapter.
  Provider clients are added only when their integration is implemented.
- Do not add LangChain or a broad provider plugin framework as a prerequisite;
  reconsider them only if real provider and capability differences justify the
  added abstraction surface.
- Exclude tool calling from this initial contract. Add it only after a concrete
  feature defines the required request, response, and execution semantics.

### Streaming semantics

A successful stream emits zero or more ordered text deltas, exactly one
completion event containing the model identifier and optional usage, then the
iterator's terminal completion signal. A failure is signaled through
`onError` with a provider-neutral model exception; no completion event is
required on failure. Consumers cancel through `AsyncIterator` cancellation.
Adapters should stop provider work and release resources on a best-effort basis,
but cancellation cannot guarantee immediate provider-side termination.

## Alternatives considered

- **Call Ollama directly from a controller or browser:** Rejected because it
  couples the API contract to a vendor protocol and bypasses server-side
  orchestration.
- **Build a generalized provider registry or runtime router now:** Rejected
  because one configured provider is active per instance and there is no routing
  use case.
- **Use framework-specific types in the shared Python contract:** Rejected to keep
  model consumers and provider adapters independent of transport frameworks.
- **Include tool calling now:** Rejected because tool execution and security
  semantics belong to a concrete agent or conversation use case.
- **Adopt LangChain immediately:** Deferred. It may help if multiple model,
  embedding, vector-store, or tool abstractions are needed, but it is not needed
  for the initial text-generation contract.

## Consequences

- The public contract is implemented, but no Ollama client or conversation
  use case is implemented yet.
- Consumer modules can depend on the AI API without depending on provider
  configuration, provider SDKs, or web frameworks.
- Adapters may reject options or message combinations they cannot support by
  raising `InvalidModelRequestException`; the contract does not claim identical
  behavior across providers.
- The 0.0–2.0 temperature range and positive output-token limit are validated at
  the contract boundary. Provider-specific limits remain adapter concerns.
- Streaming consumers must handle asynchronous terminal errors and cancellation.
  Cancellation is best effort because a provider may continue work.
- A later Bedrock integration may expose capability differences that require
  narrower capability contracts rather than pretending all providers are
  interchangeable.
- Embeddings, retries, provider fallback, and tool calls remain outside this
  contract until a concrete use case needs them.

## Revisit when

- AWS Bedrock is being integrated, another provider is adopted, or a required
  capability differs materially between providers.
- Evaluation data demonstrates a need for model routing or provider fallback.
- A feature needs tool calling, embeddings, or another capability outside text
  generation.

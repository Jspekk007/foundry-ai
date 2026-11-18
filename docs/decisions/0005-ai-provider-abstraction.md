# Decision 0005: AI provider abstraction

- **Status:** Accepted
- **Date:** 2026-11-18

## Context

The initial runtime is Ollama with Qwen3 8B. AWS Bedrock is a future target,
but only Ollama is currently required. Model capabilities and provider APIs may
differ, and there is not enough evidence to design a universal model interface.
At this setup stage, only validated Ollama configuration exists; there is no
provider client or application-facing model port yet.

## Decision

- Keep the current Ollama endpoint/model/timeouts in validated configuration.
  Add provider selection only when a second adapter or runtime selection use
  case exists.
- Place Ollama-specific HTTP behavior inside the `ai` module's infrastructure
  adapter.
- Define a narrow application-facing port around capabilities required by an
  actual use case. Keep conversation orchestration outside the provider adapter.
- Preserve a place for a Bedrock adapter, but add it only when Bedrock is
  integrated and its capability differences are understood.
- Do not add Spring AI or a broad provider plugin registry as a prerequisite;
  reconsider Spring AI when multiple model capabilities or provider integrations
  justify its abstraction surface.

## Alternatives considered

- **Call Ollama directly from a controller or browser:** Rejected because it
  couples the API contract to a vendor protocol and bypasses server-side
  orchestration.
- **Build a generalized provider registry now:** Rejected because one provider
  cannot establish which behaviors are truly common.
- **Adopt Spring AI immediately:** Deferred. It may help if multiple model,
  embedding, vector-store, or tool abstractions are needed, but it is not needed
  for the current configuration-only baseline.

## Consequences

- When implemented, the Ollama adapter should remain small and keep Ollama
  request types out of feature-module contracts.
- A later Bedrock integration may require capability-specific interfaces or
  separate ports rather than pretending all providers are interchangeable.
- Streaming, embeddings, tool calls, token accounting, retries, and provider
  fallback remain undecided until a use case needs them.

## Revisit when

- AWS Bedrock is being integrated, another provider is adopted, or a required
  capability differs materially between providers.
- Evaluation data demonstrates a need for model routing or provider fallback.

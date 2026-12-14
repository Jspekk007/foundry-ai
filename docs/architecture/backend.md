# Backend architecture

## Current baseline

The backend is one FastAPI deployment and a modular monolith. It has typed
configuration, request IDs, structured JSON logs, RFC 9457 errors, health
endpoints, a non-root container, and automated lint and HTTP-contract tests.

The current chat capability is non-streaming text generation through local
Ollama or NVIDIA NIM. It is explicitly ungrounded: chat has no retrieval or
citations and must not be used as a compliance answer. Standalone document
ingestion, indexing, and retrieval prototypes exist in the knowledge feature,
but are not exposed through an upload API or connected to chat.

## Source layout

```text
apps/api/
├── pyproject.toml                # dependencies, tooling, packaging
├── src/foundry_ai/
│   ├── core/                     # configuration and logging
│   ├── http/                     # shared HTTP errors, middleware, operations
│   ├── features/
│   │   ├── generation/           # one complete business capability
│   │   │   ├── contracts.py      # provider-neutral values
│   │   │   ├── ports.py          # outbound model port
│   │   │   ├── service.py        # application use case
│   │   │   ├── ollama.py         # LangChain/Ollama adapter
│   │   │   ├── nvidia.py         # LangChain/NVIDIA NIM adapter
│   │   │   └── router.py         # HTTP request and response boundary
│   │   └── knowledge/            # standalone ingestion/index/retrieval prototypes
│   │       ├── ingestion.py
│   │       ├── indexing.py
│   │       └── retrieval.py
│   └── main.py                   # composition root
└── tests/                        # black-box HTTP and feature tests
```

`__init__.py` only identifies a real Python package. It is not used to create
empty architectural layers. A feature starts as a directory with a few focused
files; only split it into nested packages when it has enough code or multiple
adapters to make that easier to understand.

Future capabilities belong beside `generation` under `features`: for example,
`documents`, `conversations`, `actions`, and `evaluation`. Shared technical
concerns stay in `core` or `http`. A feature must not import another feature's
implementation files; it may depend on that feature's documented contracts or
events.

## Request flow

```text
Next.js → POST /api/v1/generations → generation router → GenerateText service
       → LanguageModel port → provider adapter → local Ollama or NVIDIA NIM
```

The HTTP router validates untrusted input and converts it into a feature
command. The service depends on the `LanguageModel` port. Provider adapters
encapsulate LangChain and provider-specific types. The response is converted
back to an HTTP DTO at the router boundary.

## Runtime boundaries

- Business resources use `/api/v1`; health and service metadata remain outside
  it.
- Errors use RFC 9457 Problem Details. Responses and logs never include model
  prompts, provider messages, stack traces, documents, or credentials.
- `X-Request-ID` is accepted when valid or generated and returned on every HTTP
  response. Logs contain only route and request metadata.
- OpenAPI, Swagger UI, and Prometheus metrics exist only in `APP_ENV=local`.
- Generation is disabled by default. Ollama remains the default provider;
  NVIDIA NIM can be selected explicitly. In production, generation requires
  an enablement flag, the selected provider's configuration, and
  `GENERATION_API_KEY`. This is a deployment safeguard, not a substitute for
  product identity and authorization.
- The readiness endpoint confirms application startup only. It does not probe
  the selected model provider, reveal dependency state, or claim that a model
  is available.

## What production-ready means here

This is a production-quality service foundation: reproducible package metadata,
Python 3.13, container hardening, safe defaults, validation, tests, and bounded
observability. It is not ready to accept multi-user legal or compliance traffic.
That requires identity and authorization, rate limits, retention policy, a
private operations interface, deployment configuration, and grounded retrieval
with citations.

## Related decisions

- [0002 Modular monolith](../decisions/0002-modular-monolith.md)
- [0003 Hexagonal boundaries](../decisions/0003-hexagonal-architecture.md)
- [0004 HTTP API and errors](../decisions/0004-http-api-and-errors.md)
- [0005 AI provider abstraction](../decisions/0005-ai-provider-abstraction.md)
- [0006 Configuration and operability](../decisions/0006-configuration-and-operability.md)
- [0007 Project scope and stack](../decisions/0007-project-scope-and-stack.md)

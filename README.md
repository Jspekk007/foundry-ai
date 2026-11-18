# Foundry AI

Foundry AI is a standalone AI platform in development. Its current direction is
local-first: a web client calls a Spring Boot API, which will eventually
orchestrate local or hosted AI providers. The current local runtime is Ollama
with Qwen3 8B; AWS Bedrock is a future integration target.

## Current status

- `apps/api` is a Java 25 / Spring Boot 4.1.2 API baseline. It has configuration,
  API documentation, Actuator, and operational defaults, but no chat endpoint,
  application services, persistence, or Ollama client yet.
- `apps/web` is a Next.js application shell. It is not yet connected to the API.
- The worker, shared packages, and infrastructure directories are reserved for
  later work; they do not currently contain implementations.

## Repository layout

```text
apps/
  api/              Spring Boot backend
  web/              Next.js frontend
  worker/           reserved for future background work
packages/           reserved shared packages
infrastructure/     reserved deployment and infrastructure code
docs/
  architecture/     system and backend architecture
  decisions/        architecture decision records (ADRs)
  learning/         staged project learning path
```

## Backend quick start

Requirements: Java 25. The Maven wrapper is included, so a separate Maven
installation is not required.

From the repository root:

```bash
cd apps/api
./mvnw clean verify
```

Run the API with the local profile:

```bash
cd apps/api
SPRING_PROFILES_ACTIVE=local ./mvnw spring-boot:run
```

The local profile configures Ollama at `http://localhost:11434` with model
`qwen3:8b`. Override these settings with `OLLAMA_BASE_URL`, `OLLAMA_MODEL`,
`OLLAMA_CONNECT_TIMEOUT`, and `OLLAMA_RESPONSE_TIMEOUT`. These values are
validated at startup when the local profile is active. The API currently does
not make requests to Ollama.

With the default profile, Actuator exposes only `/actuator/health` and
`/actuator/info`; OpenAPI and metrics endpoints are disabled. The local profile
enables `/v3/api-docs`, `/swagger-ui/index.html`, `/actuator/metrics`, and
`/actuator/prometheus`. Do not activate the local profile in a production
deployment.

## Web quick start

The web app uses pnpm:

```bash
cd apps/web
pnpm install
pnpm dev
```

The development server runs at `http://localhost:3000`. See
[`apps/web/README.md`](apps/web/README.md) for the frontend's setup notes.

## Architecture documentation

- [System overview](docs/architecture/system-overview.md)
- [Backend architecture and module boundaries](docs/architecture/backend.md)
- [Architecture documentation index](docs/architecture/README.md)
- [Learning path](docs/learning/learning-path.md)
- [ADRs](docs/decisions/)

The architecture docs distinguish current implementation from planned
capabilities. Update them as features or operational requirements are added.

# Authentication feature scaffold

This package is reserved for API-side identity, authentication, and
authorization. It is intentionally not wired into the application yet.

The identity provider and Next.js BFF will own the OIDC login callback and
browser session. FastAPI will independently validate API access tokens, map
trusted identities to internal users, and enforce tenant membership.
Foundry must not store passwords or implement OIDC/JWT cryptography itself.

## Package layout

```text
auth/
├── controllers/    # authenticated API endpoints such as the current principal
├── models/         # tenant, user, external identity, and membership entities
├── providers/      # trusted OIDC issuer metadata and token-verifier adapter
├── repositories/  # identity and membership persistence queries
├── schemas/        # safe API response/request DTOs
├── services/       # identity linking and membership use cases
├── dependencies.py # verified principal and active-tenant dependencies
└── policies.py      # deny-by-default permission decisions
```

Keep HTTP login and callback handling in the Next.js server/BFF. Do not add a
generic or user-configurable issuer discovery endpoint. Each trusted issuer
must be approved and bound to tenant configuration.

Add matching behavioral tests under `apps/api/tests/features/auth/` as each
component is implemented. Until then, these package markers only establish
the intended structure; they provide no authentication or authorization.

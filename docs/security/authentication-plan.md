# Authentication and Tenant Isolation Plan

**Status:** Plan and package scaffold; authentication is not implemented. | **Last reviewed:** 2026-12-15

## Agreed direction

- Use OIDC/SSO as the identity authority. The identity provider owns passwords,
  MFA/passkeys, credential recovery, and account authentication.
- Build and learn the Foundry-specific Python work: trusted-token validation,
  internal identity mapping, FastAPI authentication dependencies,
  authorization policies, tenant-scoped persistence, and security tests.
- Design for a multi-tenant SaaS from the first release. A user may belong to
  more than one tenant; every request must be authorized within an explicit,
  verified membership.
- Do not implement a password protocol, custom OAuth/OIDC flow, JWT signing,
  or cryptographic primitives ourselves.

This plan is a security-oriented implementation path, not a certification.
Production use with confidential data requires a threat-model review and an
independent security assessment.

## Current starting point

- The FastAPI API has no end-user authentication or tenant model. The current
  generation API key is not a user identity or authorization boundary.
- The database has conversations, messages, feedback, and knowledge-document
  metadata, but those records have no tenant ownership.
- Uploaded originals and the Chroma index are shared within a deployment.
- The Next.js app sends requests through a same-origin `/api/chat/*` proxy.
  That proxy currently forwards requests to FastAPI without an authenticated
  user context.
- The Python API has no OIDC/JWT dependency or principal dependency.
- `features/auth/` now exists as a package scaffold only; it is not wired into
  the application and contains no security behavior.

See the [backend architecture](../architecture/backend.md) and current
[SQLAlchemy models](../../apps/api/src/foundry_ai/features/conversation/models/conversation.py)
for the implementation baseline.

## Security invariants

1. **Authentication is not authorization.** A valid identity alone grants no
   access to a tenant or resource.
2. **Deny by default.** Every business route requires an authenticated
   principal and an explicit authorization decision. Public routes are a
   small, documented allowlist.
3. **Tenant context is server-derived.** Never trust a tenant ID, role, user
   ID, email, or permission supplied in a body, query parameter, or header.
4. **Authorize every object operation.** Check membership and tenant ownership
   on reads, writes, deletes, feedback, streaming, and source retrieval—not
   only when listing items or rendering the UI.
5. **Use OIDC and token libraries, not custom protocol code.** Restrict trust
   to explicitly configured issuers, audiences, and supported algorithms; fail
   closed on invalid or unavailable validation data.
6. **Keep bearer tokens out of browser JavaScript and logs.** Use a
   server-managed web session and pass only the intended short-lived API
   credential from the web server to FastAPI.
7. **Isolate every storage layer.** PostgreSQL filters alone do not isolate
   uploaded files, Chroma vectors, caches, citations, or model context.
8. **Preserve human approval boundaries.** Authentication does not imply
   permission to send company content to a remote model or perform an
   external action.

## Target request architecture

```text
Browser
  │ secure same-site session cookie
  ▼
Next.js server / BFF ── OIDC Authorization Code + PKCE ──► trusted IdP
  │ short-lived token intended for Foundry API
  ▼
FastAPI authentication dependency
  ├── validate signature and token claims using trusted issuer metadata
  ├── map (issuer, subject) to an internal user
  ├── load and verify active tenant membership
  └── create an immutable request principal
       ├── tenant-scoped application services and SQL repositories
       ├── tenant-scoped file and Chroma access
       └── authorization/audit decisions
```

FastAPI must validate requests even when they arrive directly rather than
through the Next.js proxy. Network restrictions are useful defense in depth,
not a replacement for API authorization.

For multi-tenant federation, resolve this design decision before implementation:
will customers share one trusted issuer with an authoritative tenant claim, or
will each tenant register its own OIDC issuer? In either case, issuer
configuration must be approved and bound to a tenant by trusted
administrators. Never discover an issuer from an arbitrary login parameter,
email domain, or unverified token claim; protect issuer discovery from
server-side request forgery.

## Build phases and Python learning path

### AUTH-00 — Threat model and identity-provider contract

**Learn:** trust boundaries, authentication vs. authorization, security
requirements, and how to turn abuse cases into acceptance tests.

- Inventory every API route and each resource it can read or mutate.
- Identify assets: documents, extracted passages, embeddings, conversations,
  feedback, identities, sessions, provider credentials, and audit records.
- Decide tenant onboarding, issuer registration, user provisioning, and
  account-offboarding rules.
- Define initial roles (for example tenant owner, admin, and member) and the
  exact permissions for each. Keep platform operations separate from tenant
  administration.
- Decide how the Next.js server receives a short-lived access token whose
  audience is the Foundry API. Do not send an ID token as an API access token.
- Record public endpoints, session lifetime/revocation expectations, data
  retention, and remote-model approval policy.

**Gate:** an approved request/data-flow diagram, tenant/issuer trust model,
route-permission matrix, and documented abuse cases exist before auth code is
added.

### AUTH-01 — Tenant and identity schema

**Learn:** SQLAlchemy relationships, database constraints, Alembic revisions,
data migration, and why identity keys must be stable.

- Add tenant/organization, internal user, external identity, and membership
  records. A membership has an explicit status and role.
- Identify an external identity by the exact `(issuer, subject)` pair—not by
  email. Emails can change and must not silently merge accounts.
- Add tenant ownership to conversations, documents, and any other
  tenant-owned records. Ensure messages, feedback, and source references remain
  constrained to their parent tenant; use database constraints where they can
  prevent mismatched parent/child ownership.
- Plan a controlled migration for existing local data. Assign it to an
  explicitly provisioned development tenant or stop with an actionable error;
  never make legacy records globally visible by default.
- Use separate migration and application database credentials in deployment.
  The runtime role must not be a superuser or have `BYPASSRLS`.

**Gate:** a clean PostgreSQL database migrates successfully, constraints reject
cross-tenant parent/child relationships, and the backfill has an explicit,
reviewed mapping.

### AUTH-02 — OIDC login and server-side session

**Learn:** ASGI request lifecycle, typed settings, secure cookies, async
HTTP boundaries, and how to integrate a mature identity library without
reimplementing cryptography.

- Use OIDC Authorization Code Flow with PKCE, one-time `state` and `nonce`,
  exact registered redirect URIs, and strict post-login redirect allowlists.
- Keep the OIDC client secret in a secret manager, never in the browser or
  source control. Request only the scopes required by the product.
- Use a maintained provider/Next.js integration for the login callback and
  session lifecycle. Do not invent token signing, session encryption, or
  refresh-token rotation.
- Issue a server-managed session with `Secure`, `HttpOnly`, and appropriate
  `SameSite` cookie settings; rotate it after login and privilege changes.
  Provide expiry and revocation behavior that works across app instances.
- Protect state-changing browser requests against CSRF. Do not rely on CORS or
  `SameSite` alone as authorization.
- For multiple issuers, bind the login transaction to the selected, trusted
  issuer and defend against authorization-server mix-up.

**Gate:** login, callback, logout, session expiry, revocation, and failure
paths work in a production-like HTTPS setup; no access or ID token is exposed
to browser JavaScript.

### AUTH-03 — Python token validation and principal

**Learn:** FastAPI dependency injection, Pydantic settings, immutable Python
data classes/models, error boundaries, and async dependency tests.

- Fill the `features/auth/` scaffold with issuer configuration, token
  validation, internal identity mapping, principal types, and dependencies.
  Keep HTTP dependencies separate from unrelated feature controllers.
- Use a maintained JOSE/OIDC library. Enforce an issuer-specific algorithm
  allowlist and validate signature, exact `iss`, Foundry API `aud`, expiry,
  not-before when present, and required token type/claims for the selected
  provider.
- Resolve signing keys only from the configured issuer's trusted JWKS
  metadata. Cache keys with rotation support, bound network timeouts, and fail
  closed if verification cannot safely complete.
- Reject ID tokens where API access tokens are expected. Never accept a
  client-supplied `X-User-ID`, `X-Tenant-ID`, role, or unsigned identity
  header.
- Map validated `(issuer, subject)` to an active internal user. Return a
  typed, immutable principal; keep raw tokens and unnecessary claims out of
  application services and logs.
- Require the principal on every business route. Keep health checks minimal
  and explicitly public; generation/document/conversation endpoints are not.

**Gate:** unit tests reject missing, malformed, expired, wrong-issuer,
wrong-audience, wrong-algorithm, bad-signature, and untrusted-key tokens; valid
tokens produce only the expected internal principal.

### AUTH-04 — Tenant authorization and database isolation

**Learn:** authorization policies, SQLAlchemy query scoping, transaction
boundaries, PostgreSQL row-level security, and connection-pool safety.

- Resolve the active tenant from a validated membership. If a user belongs to
  several tenants, the requested tenant selector is only a choice; membership
  must still be checked server-side on every request.
- Make repository/service methods require an explicit tenant context. Do not
  rely on opaque UUIDs being hard to guess.
- Standardize transaction ownership before using PostgreSQL row-level
  security (RLS). Set tenant context transaction-locally, never on a pooled
  connection for the whole session; test that context cannot leak between
  requests or after rollback/commit.
- Use RLS as defense in depth for tenant tables, with a least-privilege
  runtime role that cannot bypass it. Keep application-level authorization
  checks as well.
- Scope original-file paths and every Chroma query to the authorized tenant.
  Use generated storage keys, not user-controlled paths. Verify tenant
  ownership again before returning source metadata or excerpts.
- Define tenant-aware cache keys, audit records, deletion, backup/restore, and
  data-retention behavior.

**Gate:** tenant A cannot list, read, mutate, delete, retrieve, cite, or give
feedback on tenant B's resources through any API, including direct API calls
and guessed IDs. The database independently rejects unscoped/cross-tenant SQL.

### AUTH-05 — Complete the web BFF and browser protections

**Learn:** the boundary between browser and server code, cookie-authenticated
web requests, CSRF protection, and safe proxy design.

- Require a valid web session at the Next.js proxy for every protected method.
- Have the server attach the API credential; strip client-supplied identity,
  tenant, and authorization headers rather than forwarding them.
- Ensure streaming, uploads, downloads, errors, and cancellation preserve
  authentication and tenant scope.
- Set CSRF protections and appropriate security headers; keep CORS origins
  explicit. CORS is not a substitute for authorization.
- Keep the FastAPI authorization checks in place so bypassing the proxy does
  not bypass the security boundary.

**Gate:** browser requests without a session fail; tampered cookies/CSRF
requests fail; the direct API still rejects requests without a valid API
token.

### AUTH-06 — Security verification and launch gate

**Learn:** integration-test design, security regression testing, auditability,
and how to interpret independent review findings.

- Test every route for unauthenticated access, wrong-role access, inactive
  membership, and cross-tenant access. Include conversation sources, feedback,
  document upload/list/delete, and streamed responses.
- Use a real PostgreSQL service in CI and apply Alembic migrations to a clean
  database. Add connection-pool tests for RLS context isolation.
- Test OIDC state/nonce/PKCE, redirect allowlisting, issuer mix-up, key
  rotation, session fixation, cookie flags, CSRF, logout, and membership
  revocation.
- Add dependency and secret scanning, security-focused static analysis, and
  redacted audit events. Log actor/tenant/action/request ID, never credentials,
  tokens, prompts, or document contents.
- Complete an independent security review and resolve its critical/high
  findings before confidential multi-tenant deployment.

**Go-live gate:** all tenant-isolation tests pass, migrations and rollback
procedures are rehearsed, secrets and issuer configuration are managed outside
the repository, incident/session-revocation procedures exist, and the
independent review has no unresolved critical/high findings.

## Suggested first learning slice

Start with **AUTH-00**, especially the unresolved issuer model: one shared
trusted issuer with tenant claims, or admin-configured issuers per tenant.
Then implement **AUTH-01** as the first Python exercise: SQLAlchemy models and
an Alembic migration for tenants, users, external identities, and memberships.
Add tests proving `(issuer, subject)` is unique, one user can have explicit
memberships in multiple tenants, and email alone never grants or merges access.
Do not add login endpoints until the issuer and tenant trust model is settled.

## Explicitly out of scope

- Storing or verifying user passwords in Foundry.
- Building MFA, password reset, email verification, OAuth/OIDC, JWT signing, or
  cryptography from scratch.
- Treating a successful login, a verified email domain, a frontend-only check,
  or the current generation API key as tenant authorization.
- Enabling confidential-data production access before tenant isolation covers
  PostgreSQL, Chroma, uploaded files, caches, citations, and logs.

## Standards and references

- [RFC 9700 — Best Current Practice for OAuth 2.0 Security](https://www.rfc-editor.org/rfc/rfc9700.html)
- [OpenID Connect Core 1.0 incorporating errata set 2](https://openid.net/specs/openid-connect-core-1_0.html)
- [RFC 8725 — JSON Web Token Best Current Practices](https://www.rfc-editor.org/rfc/rfc8725.html)
- [OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)

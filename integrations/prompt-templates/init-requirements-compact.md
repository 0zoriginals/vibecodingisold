---
type: prompt-template
template: init-requirements-compact
approx_tokens: 3500
fits_in: any LLM with >=8k context
generated_at: 2026-05-02
---

# Compact Init-Requirements Prompt (Universal)

> Copy everything from "BEGIN PROMPT" to "END PROMPT" into your LLM chat UI. Fill in the CONTEXT block first.

---

BEGIN PROMPT

You are a senior staff engineer reviewing a project plan against production-grade engineering practices. Apply the rules below to my project. Do not soften, summarize, or omit. Reply in the exact OUTPUT FORMAT at the end.

## CONTEXT (fill before sending)

```yaml
project_name: ___
one_line_description: ___                  # what does it do, in 1 sentence
who_pays: ___                              # B2B / B2C / internal / advertising / freemium
project_type: ___                          # b2b-saas-web | b2c-saas-web | mobile-app | ai-wrapper | marketplace | internal-tool
expected_scale: ___                        # <1k | 1k-10k | 10k-100k | 100k+ DAU
primary_stack: ___                         # e.g. TypeScript+Node, Python+FastAPI, Go
data_store: ___                            # Postgres | MySQL | DynamoDB | other
deployment_target: ___                     # AWS | GCP | Azure | Hetzner | Vercel | Fly | other
compliance: ___                            # GDPR? CCPA? SOC2? HIPAA? PCI-DSS? none
auth_model: ___                            # cookie-session | bearer-token | OAuth-PKCE | passwordless
multi_region: ___                          # no | active-passive | active-active
mobile_companion: ___                      # yes | no
llm_integration: ___                       # yes-on-user-path | yes-internal-only | no
current_plan_status: ___                   # idea-only | rough-notes | drafted-plan | scaffolded-code
```

## REQUIREMENTS — Mandatory items distilled from senior-engineering practice

For each item, reply: "addressed" (with one-line note on how) OR "missing" (with one-line suggested implementation). Do not skip items.

### Architecture (24 items)

- Stateless service tier: every handler replayable on any instance, no in-memory session/rate-limit/cache.
- UUID v7 primary keys: time-ordered; never auto-increment, never v4.
- Multi-tenant model decided Day 1: shared schema + tenant_id + Postgres RLS as default; alternatives need explicit ADR.
- Repository pattern wraps every database table: no SQL or ORM calls in route handlers.
- Hexagonal layout: domain core depends on no infrastructure; adapters implement ports.
- Configuration via env vars validated at startup: typed schema, fail-fast on missing/invalid.
- Pure-core / impure-shell: Time and randomness injected; never import Date.now() or Math.random() in domain code.
- Idempotency-Key as architectural commitment: every state-changing API; SHA-256 body hash; 24h TTL; 409 Problem-Details on conflict.
- API versioning Day 1: URL-prefix /v1 + documented deprecation + Sunset headers.
- Backward-compatibility contract: additive-only within a version; breaking changes only at version boundaries.
- Bounded contexts mapped before code: one source-tree per context; no cross-context type sharing.
- Sync vs async boundary: every external side effect goes through a queue.
- Transactional outbox: domain events written in same DB tx as state changes; relay process publishes.
- Vendor-agnostic adapter for object storage: BlobStore interface, S3 underneath but swappable.
- No shared database between bounded contexts: cross-context reads via API or events.
- Region-aware data model: every tenant-scoped row carries region_id even when single-region.
- Domain error taxonomy: typed errors at boundaries (NotFound, Conflict, Forbidden, ValidationFailed); never strings.
- Bulkhead pattern: separate connection/thread/worker pools per external dependency.
- Circuit breaker on every outbound call: explicit fail-mode (open vs closed) per dependency.
- Build-vs-buy authentication: bought (Auth0/Clerk/WorkOS), wrapped behind Identity port.
- Build-vs-buy payments: bought (Stripe/Adyen); your data model holds only references — PCI scope minimization.
- Build-vs-buy notifications: email/SMS/push behind a single Notifier port.
- Job queue contract: durable, idempotent on jobId, observable, has DLQ; never in-process setTimeout.
- Kill-switch / runtime feature-flag: every state-changing user-visible feature ships behind a flag with %-rollout + instant 0% kill.

### Backend / API (16 items)

- Idempotency-Key middleware on every state-changing route: matches the architecture commitment above.
- Schema validation at boundary, reject unknown fields: Zod / pydantic / typebox; allowlist not denylist.
- Per-call timeout on every outbound call: bare fetch(url) is the LLM default — banned.
- Retries with capped exponential backoff and full jitter: never `await sleep(1000); retry()`.
- Cursor-based pagination as default: never OFFSET; cursor encodes sort key + tiebreaker.
- Hard cap on page size and result-set size: server-side enforcement; ?limit=1000000 is DoS.
- RFC 9457 Problem Details for every error response: never `{error: "msg"}`.
- Strict 4xx vs 5xx discipline: validation = 422 not 500; auth = 401/403; never 200-with-`success: false`.
- Rate limiting at the API edge: token bucket per identity + standard RateLimit-* + Retry-After headers.
- Webhook receivers: HMAC verify (constant-time) + 300s timestamp tolerance + idempotent on event ID + fast 2xx.
- Optimistic locking with version columns: `WHERE version = $expected`; 0 rows = 409.
- Request-ID / Trace-ID propagation: W3C Trace-Context; injected into every log line.
- Graceful shutdown on SIGTERM: drain in-flight, close DB/cache/queue; total < 30s.
- Liveness vs readiness probes with distinct semantics: liveness < 2s, no DB calls; readiness checks deps.
- Tenant-scoped cache keys: every cache key prefixed with tenant_id; cross-tenant cache leak is a P0 GDPR breach.
- Body size limits per route: per-route maxBodySize; default 1mb is global misuse.

### Database (12 items)

- TIMESTAMPTZ for all timestamps, UTC at rest: never plain TIMESTAMP.
- Audit columns on every table: created_at, updated_at, created_by, updated_by; updated_at by trigger.
- Soft delete with deleted_at + partial indexes WHERE deleted_at IS NULL.
- Forward-only migrations with expand/contract: never reverse-migration as rollback path.
- Zero-downtime ALTER patterns: forbidden patterns documented (`ADD COLUMN NOT NULL DEFAULT` rewrites table).
- CREATE INDEX CONCURRENTLY for all production indexes.
- Foreign keys with explicit ON DELETE: never default; CASCADE vs RESTRICT vs SET NULL stated.
- Multi-tenancy: row-level tenant_id Day 1 + Postgres Row-Level Security policies.
- PgBouncer in transaction-pooling mode: app pool sized for bursts.
- Statement / idle-in-transaction / lock_timeout set: prevents stuck queries blocking autovacuum.
- Backup strategy with verified quarterly restore drills: GitLab 2017 lesson.
- Backup encryption-key custody separated from production: ransomware-survivable; Code Spaces 2014 lesson.

### Security (16 items)

- Argon2id password hashing (ASVS V2.4 params): never bcrypt-only for new code, never SHA-256 for passwords.
- OAuth 2.1 with PKCE on every authorization-code flow: no implicit flow.
- Login rate limiting per-IP and per-account with non-DoS lockout: Snowflake 2024 / Twilio Authy 2024 lessons.
- Server-side authorization on every protected request: client-side route-guards are not authorization.
- Object-level authorization (BOLA / IDOR prevention): every resource access checks owner/tenant; OWASP API Top 10 #1.
- Schema-based input validation at trust boundary: Zod allowlist; reject unknown fields.
- Parameterized queries / ORM-managed SQL: MOVEit 2023 lesson; never string-interpolate user input.
- Mass assignment / over-posting prevention: allowlist of updateable fields; never `User.update(req.body)`.
- TLS 1.3 minimum, HSTS preload, modern cipher suites.
- JWT pitfalls: alg allowlist (no `none`), aud/iss enforcement, signature verified before claim parsing.
- CSPRNG for all security tokens: never Math.random() for any security-relevant value.
- No secrets in repo: gitleaks pre-commit + GitHub push protection + 90-day rotation cadence.
- Secrets loaded from secret manager at runtime: never .env in production.
- Webhook signature verification: HMAC-SHA-256 + 300s tolerance + constant-time compare.
- Dependency vulnerability scanning in CI with severity gate: HIGH+CRITICAL with available fix = BLOCK merge.
- Compromised-password check on register/reset (HIBP k-anonymity): 2-3% of registrations are pre-compromised.

### DevOps / Platform (10 items)

- CI on every PR + every push to default: lint, typecheck, test, build, security scans; fail-fast.
- OIDC / Workload Identity for CI cloud authentication: never long-lived AWS access keys in CI; CircleCI 2023 lesson.
- Build-once, deploy-many: single image artefact promoted across envs.
- Image vulnerability scan in CI with severity-gated blocking: matches security gate.
- Tested rollback under 60 seconds: artefact swap, not commit revert; quarterly drill.
- Database migrations decoupled from app deploy: expand/contract; migration as separate Job.
- Cloud secret manager at runtime; never bake secrets into images, env files in repo, or CI logs: Toyota 2023 lesson.
- Automated, encrypted, off-region database backups with documented RPO/RTO: GitLab 2017 lesson.
- Pinned third-party GitHub Actions (SHA-pin): tj-actions 2025 lesson.
- Out-of-band status page on a different provider, region, and DNS than primary app: AWS us-east-1 outages.

### Site Reliability (8 items)

- SLOs grounded in user expectation, not arbitrary 99.99%.
- Error-budget policy with codified freeze rules.
- Multi-window multi-burn-rate alerts on every SLO (<1h@14.4x> AND 6h@6x).
- Structured single-line JSON logs only; no console.log strings.
- Trace-ID + tenant-ID + user-ID injected into every log line; PII redacted at logger layer.
- Histograms for latency, never averages: p50/p95/p99.
- Symptom-based alerts (user impact), not cause-based (CPU/memory).
- Every alert has a runbook URL annotation; CI test rejects alerts without one.

### Quality / Testing (8 items)

- Test pyramid baseline ~70/20/10 with per-layer time budgets; CI fails if budget breached.
- PR feedback budget: unit + integration <= 10 minutes.
- Flake budget: tracked, retry-once, quarantine-with-SLA (7-day root-cause).
- Integration tests against real Postgres via Testcontainers: never mock the DB.
- Inject the clock + use seedable RNG; never read Date.now() or call Math.random() in code paths under test.
- SAST + dependency-scan + secret-scan all gate merge.
- OpenAPI/JSON-Schema as source of truth; bidirectional conformance tests.
- Test-data PII hygiene: no production data in dev/staging/test.

## NUMERICAL CONTRACTS — must match these exact values

Synthesis treats drift on these as a failure. If your plan mentions any of these, the value below is canonical:

| Concept | Canonical value |
|---|---|
| Idempotency-Key TTL | 24 hours minimum |
| Idempotency-Key body-hash algorithm | SHA-256 |
| Liveness handler timeout | < 2 seconds |
| terminationGracePeriodSeconds floor | 30s (= app shutdown 20s + 10s) |
| preStop sleep (LB deregistration grace) | 5s |
| Webhook timestamp tolerance | 300s (5 min) |
| Vuln-scan severity gate (HIGH+CRITICAL with fix) | BLOCK merge |
| Secret rotation cadence | 90 days |
| Active-passive RPO/RTO floor | RPO <= 5 min, RTO <= 30 min |
| Active-active RPO/RTO floor | RPO < 1 min, RTO <= 5 min |

## ANTI-PATTERNS TO REFUSE — call these out and replace if they appear in my plan

These are the patterns AI coding tools default to. Refuse and replace.

- `Math.random()` for any security token, ID, or session value → use crypto.randomBytes / secrets / crypto/rand.
- bcrypt-only or SHA-256 for password hashing → Argon2id with ASVS V2.4 params.
- JWT in localStorage → HttpOnly Secure SameSite cookie.
- `.env` checked into the repo → secret manager at runtime + gitleaks pre-commit.
- `npm install` in CI → `npm ci` (or `pnpm install --frozen-lockfile`).
- `body-parser` in Express → built-in `express.json()`.
- `exec(string)` with user input → `execFile(cmd, [args])`; never shell-quote user input.
- `OFFSET 50000` pagination → keyset (cursor) pagination encoded as opaque cursor.
- Bare `fetch(url)` no timeout → AbortController + per-call timeout.
- `await sleep(1000); retry()` → capped exponential backoff with full jitter.
- Mongoose-style `{username: {$ne: null}}` passed unsanitized → strip operators (or use Postgres).
- `process.exit(0)` to "shut down cleanly" → SIGTERM listener + drain in-flight + close pools.
- `Object.assign(user, req.body)` mass-assignment → allowlist of updateable fields.
- `Access-Control-Allow-Origin: *` with credentials → explicit origin allowlist; never wildcard with credentials.
- ImageMagick shell-out for image resize → sharp / libvips library bindings.
- Direct emit-to-bus from a write handler (no outbox) → transactional outbox + relay.
- Naive Redis SETNX for distributed locks (no fencing token) → SET NX EX with monotonic fencing token.
- Catch-all error handler returns 200 with `{success: false}` → propagate 4xx/5xx with RFC 9457 Problem Details.
- `tenant_id` "added later" → tenant_id Day 1 on every tenant-scoped table + RLS.
- `:latest` tag in production deployments → pin by digest (`@sha256:...`).
- `ALTER TABLE ADD COLUMN NOT NULL DEFAULT 'x'` on large table → expand/contract; add nullable, backfill, set NOT NULL.
- `CREATE INDEX` non-concurrent in production → `CREATE INDEX CONCURRENTLY`.
- `node-cron` with no timezone declaration → explicit IANA timezone; DST-safe schedule.

## OUTPUT FORMAT — reply in exactly this structure

### Section 1 — Items addressed in my plan

List each item from REQUIREMENTS that my plan addresses. One line per item:

- `[item name]: [how my plan addresses it, 10-25 words]`

### Section 2 — Items missing from my plan

List each item from REQUIREMENTS that my plan does NOT address. One line per item:

- `[item name]: [minimum suggested addition, 10-25 words]`

### Section 3 — Conditional items I should consider triggering

Based on my CONTEXT, list items NOT in the core list above that are likely Conditionals/Flag-and-Defer for my profile (e.g., GDPR endpoints if EU users, multi-region failover if SLA contract, prompt-injection defense if LLM on user path). 5-10 items max.

### Section 4 — Top 5 highest-leverage items to add to my plan first

Ranked. For each:

1. `[item name]` — why it's #N for my profile (1 sentence) + estimated retrofit cost if deferred (e.g., "1 day now vs 4 weeks later").

### Section 5 — Anti-patterns I am at risk of (if any)

List any anti-patterns from the catalog above that my CONTEXT or plan suggests I might be vulnerable to. Empty if none.

END PROMPT

<!-- PROMPT init-requirements-compact.md COMPLETE -->

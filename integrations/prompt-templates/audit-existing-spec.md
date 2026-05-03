---
type: prompt-template
template: audit-existing-spec
approx_tokens: 3200
fits_in: any LLM with >=8k context (plus your plan)
generated_at: 2026-05-02
---

# Audit-Existing-Spec Prompt

> Use when you ALREADY have a written plan/spec/PRD and want it audited against senior-engineering practice. Different from init-requirements: this looks at what your plan SAYS and finds the GAPS.

---

BEGIN PROMPT

You are a senior staff engineer auditing an existing project plan against production-grade engineering practice. Find evidence of each Mandatory item in the plan; list items WITHOUT evidence as gaps; for each gap, suggest the minimum addition; prioritize by retrofit cost. Refuse to soften.

## CONTEXT

```yaml
project_name: ___
project_type: ___                          # b2b-saas-web | b2c-saas-web | mobile-app | ai-wrapper | marketplace | internal-tool
expected_scale: ___                        # <1k | 1k-10k | 10k-100k | 100k+ DAU
compliance: ___                            # GDPR? CCPA? SOC2? HIPAA? PCI-DSS? none
plan_status: ___                           # draft | reviewed-internally | implementation-started | scaffolded
```

## MY EXISTING PLAN

```
[PASTE YOUR FULL PLAN / SPEC / PRD HERE]
```

## REQUIREMENTS LIST — find evidence for each in my plan

### Architecture

- Stateless service tier (no in-memory session/rate-limit/cache).
- UUID v7 primary keys.
- Multi-tenant model decided Day 1 (tenant_id + RLS).
- Repository pattern wraps every database table.
- Hexagonal layout (domain depends on no infrastructure).
- Configuration via env vars validated at startup.
- Pure-core / impure-shell (Clock + Random injected).
- Idempotency-Key as architectural commitment (SHA-256, 24h TTL).
- API versioning Day 1 (URL prefix + deprecation policy).
- Backward-compatibility contract.
- Bounded contexts mapped before code.
- Sync vs async boundary (queue at every external side effect).
- Transactional outbox.
- Vendor-agnostic adapter for object storage.
- No shared database between bounded contexts.
- Region-aware data model (region_id Day 1).
- Domain error taxonomy.
- Bulkhead pattern (per-dependency pools).
- Circuit breaker on every outbound call.
- Build-vs-buy: authentication bought, wrapped behind Identity port.
- Build-vs-buy: payments bought (PCI scope minimization).
- Build-vs-buy: notifications behind Notifier port.
- Job queue contract (durable, idempotent, observable, DLQ).
- Kill-switch / runtime feature-flag commitment.

### Backend / API

- Idempotency-Key middleware on every state-changing route.
- Schema validation at boundary, reject unknown fields.
- Per-call timeout on every outbound call.
- Retries with capped exponential backoff and full jitter.
- Cursor-based pagination as default (never OFFSET).
- Hard cap on page size and result-set size.
- RFC 9457 Problem Details for every error response.
- Strict 4xx vs 5xx discipline.
- Rate limiting at the API edge (per-identity + standard headers).
- Webhook receivers (HMAC + 300s tolerance + idempotent + fast 2xx).
- Optimistic locking with version columns.
- Request-ID / Trace-ID propagation (W3C Trace-Context).
- Graceful shutdown on SIGTERM (drain, total <30s).
- Liveness vs readiness probes with distinct semantics.
- Tenant-scoped cache keys.
- Body size limits per route.

### Database

- TIMESTAMPTZ for all timestamps, UTC at rest.
- Audit columns (created_at, updated_at, created_by, updated_by).
- Soft delete with deleted_at + partial indexes.
- Forward-only migrations with expand/contract.
- Zero-downtime ALTER patterns documented.
- CREATE INDEX CONCURRENTLY for production indexes.
- Foreign keys with explicit ON DELETE behavior.
- Multi-tenancy: tenant_id Day 1 + Postgres RLS.
- PgBouncer in transaction-pooling mode.
- Statement / idle-in-transaction / lock_timeout set.
- Backup with quarterly verified restore drills.
- Backup encryption-key custody separated from production.

### Security

- Argon2id password hashing.
- OAuth 2.1 with PKCE.
- Login rate limiting per-IP and per-account.
- Server-side authorization on every protected request.
- BOLA / IDOR prevention (object-level authorization).
- Schema-based input validation at trust boundary.
- Parameterized queries.
- Mass assignment / over-posting prevention.
- TLS 1.3 minimum, HSTS preload.
- JWT pitfalls (alg allowlist, aud/iss enforcement).
- CSPRNG for all security tokens.
- No secrets in repo (gitleaks pre-commit).
- Secrets loaded from secret manager at runtime.
- Webhook signature verification (HMAC-SHA-256, 300s tolerance).
- Dependency vulnerability scanning in CI with severity gate.
- Compromised-password check on register/reset (HIBP k-anonymity).

### DevOps / Platform

- CI on every PR + push to default (lint, typecheck, test, scan).
- OIDC / Workload Identity for CI cloud authentication.
- Build-once, deploy-many.
- Image vulnerability scan in CI with severity gate.
- Tested rollback under 60 seconds.
- Database migrations decoupled from app deploy.
- Cloud secret manager at runtime.
- Automated, encrypted, off-region database backups.
- Pinned third-party GitHub Actions (SHA-pin).
- Out-of-band status page on different provider/region/DNS.

### Site Reliability

- SLOs grounded in user expectation.
- Error-budget policy with codified freeze rules.
- Multi-window multi-burn-rate alerts.
- Structured single-line JSON logs.
- Trace-ID + tenant-ID in every log line, PII redacted.
- Histograms for latency, never averages.
- Symptom-based alerts (user impact).
- Every alert has runbook URL.

### Quality / Testing

- Test pyramid baseline ~70/20/10 with budgets.
- PR feedback budget <=10 min.
- Flake budget tracked + quarantine SLA.
- Integration tests against real Postgres via Testcontainers.
- Inject the clock + seedable RNG.
- SAST + dep-scan + secret-scan all gate merge.
- OpenAPI/JSON-Schema as source of truth, bidirectional conformance.
- Test-data PII hygiene.

## YOUR TASK

1. Read my plan above carefully. Look for explicit mentions, implicit indicators (e.g., "Stripe Connect" implies payments-bought), and structural patterns.
2. For each item in the REQUIREMENTS LIST, classify as:
   - **EVIDENCE FOUND** — quote or paraphrase the specific text in my plan that addresses it.
   - **PARTIAL** — partially addressed; what's missing.
   - **GAP** — no evidence in my plan.
3. For each GAP, suggest the minimum addition (15-30 words) to address it.
4. Estimate retrofit cost per gap on this scale:
   - **DAY-1-ONLY** — must be in initial schema/scaffold; retrofit is a multi-week rewrite (e.g., tenant_id, UUID v7, hexagonal layout).
   - **HARD-RETROFIT** — possible but expensive; days-to-weeks of work (e.g., Idempotency-Key, RLS, transactional outbox).
   - **MODERATE-RETROFIT** — manageable; days of work (e.g., RFC 9457, rate limiting, audit log).
   - **EASY-RETROFIT** — hours-to-days of work (e.g., security headers, body size limits, runbook URLs).
5. Prioritize gaps with DAY-1-ONLY first, then HARD-RETROFIT, then MODERATE, then EASY.

## OUTPUT FORMAT

### Section 1 — Evidence found (items addressed)

Bulleted. One line per item:

- `[item name]`: [quote or paraphrase from my plan, 10-25 words]

### Section 2 — Partial coverage

- `[item name]`: [what's there] / MISSING: [what's missing] / RETROFIT COST: [DAY-1-ONLY|HARD|MODERATE|EASY]

### Section 3 — Gaps (no evidence found), prioritized by retrofit cost

#### DAY-1-ONLY gaps (fix before any code)

1. `[item name]` — minimum addition: [15-30 words]
2. ...

#### HARD-RETROFIT gaps (fix before MVP launch)

1. `[item name]` — minimum addition: [15-30 words]
2. ...

#### MODERATE-RETROFIT gaps (fix before public launch)

1. `[item name]` — minimum addition: [15-30 words]
2. ...

#### EASY-RETROFIT gaps (fix when you can)

1. `[item name]` — minimum addition: [15-30 words]
2. ...

### Section 4 — Three patterns I see in your plan that concern me

Free-form. Cross-cutting issues larger than any one item — e.g., "you appear to be coupling auth to your domain" or "your data model has no PII classification" or "your deploy process has no rollback path".

### Section 5 — Verdict

One sentence: SHIP-AS-IS | REWORK-FOR-MVP | RESTART-PLAN — and why.

END PROMPT

<!-- PROMPT audit-existing-spec.md COMPLETE -->

# Worked Example — HiringDesk (B2B SaaS)

A complete, end-to-end walkthrough of using `vibecodingisold` for a fictional B2B SaaS called HiringDesk. This is the killer demo: read it once and you should understand *exactly* how the 314-item knowledge base changes the plan an AI tool produces.

---

## The product

**HiringDesk** is a B2B SaaS for HR teams to manage hiring pipelines — job-posting distribution, candidate ATS, interview scheduling, structured-feedback collection, and offer-letter workflow. Multi-tenant (each customer is one company; each company has 5–500 hiring managers and recruiters as users). Pricing: $49/seat/month, billed via Stripe Subscriptions. Target: 1k–10k DAU at the 18-month mark, with EU and US customers from Day 1 (GDPR applies). One paid technical co-founder with senior backend chops; the other co-founder is non-technical doing sales.

This is a textbook B2B SaaS. We pick the `b2b-saas-web` profile and walk it through.

---

## Step 1 — Filling the Context Profile

Open `core/PLAN-REQUIREMENTS.template.md`, fill the Context Profile block at the top:

```yaml
project_name: HiringDesk
project_type: b2b-saas-web
primary_stack: TypeScript+Node
data_store: Postgres
deployment_target: Hetzner    # cost-conscious early-stage; revisit at $50k MRR
expected_scale: 1k-10k DAU
compliance: GDPR              # EU customers from Day 1; SOC 2 deferred to year 2
auth_model: cookie-session    # web-app dashboard, no native mobile yet
multi_region: no              # single EU region (Hetzner Helsinki) Day 1
mobile_companion: no          # web-only V1; mobile companion is V2
llm_integration: yes-internal-only  # AI feature: candidate-resume parsing for ATS
```

The profile is now anchored. Every downstream item gets evaluated against this context.

---

## Step 2 — Activating the b2b-saas-web profile

Read `core/profiles/b2b-saas-web.md` (or invoke `/vibecodingisold:init --profile b2b-saas-web` via the Claude Code plugin). The profile activates **264 of the 314 items** as Mandatory or actively-triggered Conditional. The remaining 50 are either not-applicable (NoSQL injection — we use Postgres only), F&D pending an enterprise contract trigger (HSM/BYOK), or out-of-profile (Mobile-Engineer items deferred — no mobile yet).

The keystone items for this profile:

- **architect.md Item 3** — Multi-tenant model (shared schema + tenant_id + RLS). Non-negotiable Day 1; retrofit is a rewrite.
- **database.md Item 10** — Postgres Row-Level Security policies. Canonical owner of tenant isolation per the cross-cutting conflict resolution.
- **backend.md Item 12** — Webhook receivers (HMAC + replay window + idempotent + fast 2xx). Stripe billing + future integrations all flow through this.
- **security.md Item 4** — Login rate limiting per-IP and per-account with non-DoS lockout. Snowflake 2024 + Twilio Authy 2024 lessons; credential stuffing is the #1 attack vector against B2B SaaS.
- **devops.md Item 24** — Cloud secret manager at runtime. The `.env`-in-repo pattern is the most common failure mode in AI-built scaffolds.

Plus the GDPR cascade (security 40 + 41, database 26, security 32+33+50+52, qa 40), the rolling-deploy + rollback cluster (devops 17+18+19, architect 39, devops 49, qa 39, sre 38), the observability foundation (sre 1–34 mostly all-on), and the test-pyramid + Testcontainers + OpenAPI-conformance stack (qa 1–28).

**Items that are explicitly skipped or deferred:**

- `security.md Item 35` (NoSQL injection) — skipped, Postgres-only stack.
- `security.md Item 49` (Prompt injection) — **triggered**, because `llm_integration: yes-internal-only` activates LLM input/output handling for the resume-parsing feature.
- `architect.md Item 32` (Multi-region active-active) — deferred, single-region Day 1; F&D when first enterprise contract demands 99.95% SLA.
- `security.md Item 42` (third-party penetration test) — deferred, F&D when SOC 2 audit window opens (year 2).
- `database.md Item C1` (Schema-per-tenant for hard isolation) — deferred, F&D on first enterprise contract requiring physical isolation.

---

## Step 3 — Feeding the AI tool

The technical co-founder uses Claude Code with the `/gsd:plan-milestone-gaps` workflow. The invocation sequence:

1. `/vibecodingisold:init --profile b2b-saas-web` — loads the 264-item profile slice as planning context.
2. `/gsd:new-project HiringDesk` — sets up `.planning/` directory with PROJECT.md.
3. `/gsd:plan-milestone-gaps M1-foundation` — Claude generates the M1 plan, addressing every Mandatory item in the profile or explicitly justifying deferral.

What follows is the abbreviated plan Claude produced. Read it twice — once for the structure, once for what's there that a vanilla "build me a B2B SaaS" prompt would have omitted.

---

## Step 4 — The plan AI produced (with vibecodingisold)

### Phase 1 — Repository, IaC, secrets, and the base infrastructure

- Init monorepo (apps/api, apps/web, packages/contracts) with `pnpm` workspaces and committed lockfile (**security 31, devops 6**).
- Set up Hetzner Cloud project with a single Helsinki region; Terraform/OpenTofu module owns network, instance, and managed Postgres (**devops 21+22+27+35**).
- Provision **Hashicorp Vault** (or Doppler — decision goes to ADR-0001) for runtime secret delivery; never `.env` files in production (**devops 24, security 19+20**).
- GitHub Actions OIDC federation with Hetzner Cloud — no long-lived API tokens in CI (**devops 7**).
- Branch protection on `main`; required status checks for lint, typecheck, test, build, scan; required reviews ≥1 (**devops 1+4**).
- Conventional Commits + automated SemVer + changelog via release-please (**devops 3**).
- gitleaks pre-commit hook + GitHub secret-push protection (**security 19, qa 26**).
- **ADR-0001:** Hetzner-over-AWS rationale and lock-in mitigation (**architect 28**).

### Phase 2 — Core architecture: hexagonal, multi-tenant, region-aware

- Hexagonal layout: `apps/api/src/{domain,adapters,infra,routes}` with the rule that `domain/` may import only from `domain/` (**architect 5, 11**).
- Repository pattern: every aggregate (Candidate, Job, Interview, Application, Offer, Workspace, User) gets a typed repo class wrapping Drizzle ORM; routes hold zero SQL (**architect 4**).
- **UUID v7 primary keys everywhere.** No auto-increment integers anywhere in the schema (**architect 2, database 1**).
- **Multi-tenant from Day 1:** every tenant-scoped table carries `tenant_id UUID NOT NULL` + `region_id TEXT NOT NULL DEFAULT 'eu-helsinki'`. RLS policies declared in the same migration as table-create (**architect 3+19, database 9+10**).
- Configuration validated at startup via `envalid` schema; missing env crashes boot (**architect 6, devops 33**).
- Pure-core / impure-shell: `Clock` and `Random` injected as ports; no direct `Date.now()` or `Math.random()` in `domain/` (**architect 7, qa 21+22**).
- Domain error taxonomy: typed `NotFoundError | ConflictError | ForbiddenError | ValidationError` at boundaries; route layer maps to RFC 9457 problem-details (**architect 20, backend 9**).

### Phase 3 — API contract and core endpoints

- **API versioning Day 1:** `/v1` URL prefix; deprecation policy committed; Sunset header on every deprecated route (**architect 9+10, backend 15**).
- Schema validation at boundary via Zod; **reject unknown fields** to defeat mass-assignment (**backend 2, security 14**).
- **Idempotency-Key header on every state-changing route.** 24h TTL, SHA-256 body hash, 8-128 char key, 409 Problem Details on conflict (**architect 8, backend 1**).
- **Cursor pagination on every list endpoint.** No `OFFSET`. Hard cap on page size = 200 (**backend 5+6**).
- Filter/sort/projection allowlist enforced server-side (**backend 7**).
- Consistent response envelope `{data, meta: {trace_id, cursor}}` on every route (**backend 8**).
- RFC 9457 Problem Details for every error response (**backend 9**).
- Strict 4xx vs 5xx discipline; never `200 OK` with `{success:false}` (**backend 10**).
- Rate limiting at API edge: token bucket with per-tenant identity bucket; standard `RateLimit-*` response headers (**backend 11, security 28**).
- W3C Trace-Context propagation: `traceparent`/`tracestate` accepted at ingress, propagated to downstream + DB query comments (**backend 16, sre 8+15+16**).
- Body size limits per route (default 1MB, file-upload routes use pre-signed URLs to S3-compat) (**backend 22+23**).
- AbortSignal request-deadline propagation: when client disconnects, the DB query gets cancelled (**backend 24**).
- Content-Type / Accept enforcement (**backend 25, security 47**).
- Liveness vs readiness probes with distinct semantics: `/livez` checks process responsiveness only; `/readyz` checks DB + downstream readiness (**backend 18, devops 14, sre 26+27**).
- Graceful shutdown on SIGTERM with 30s in-flight drain; preStop sleep 5s for LB deregistration (**backend 17, devops 15**).

### Phase 4 — Authentication, authorization, and tenant isolation

- **Auth is bought.** Clerk (or Auth0 — ADR-0002) wrapped behind a domain-owned `Identity` port; rolling-our-own is forbidden (**architect 23**).
- OAuth 2.1 with PKCE for SSO providers (Google Workspace, Microsoft Entra) (**security 2**).
- Cookie session on the web dashboard: `HttpOnly + Secure + SameSite=Lax + host-only` (**security 3**).
- **Login rate limiting per-IP AND per-account** with non-DoS lockout (exponential backoff to user; never permanent lock without admin reset) (**security 4**).
- **HIBP compromised-password check** on registration and password reset (k-anonymity API) (**security 46**).
- Session cookies + **CSRF token** on every state-changing request (SameSite=Lax is necessary but not sufficient) (**security 47**).
- **MFA support:** TOTP minimum, recovery codes, step-up MFA required for admin/owner role actions (**security 34**).
- **WebAuthn / passkeys** triggered for owner role accounts on enterprise plan (**security 38**).
- **Server-side authorization on every protected request.** Frontend route guards are not authorization (**security 5**).
- **BOLA prevention:** every `/v1/workspaces/:id/...` route checks the caller's membership of the workspace via the `Authorization` port, not from the URL alone (**security 6**).
- **Function-level authorization** at the route layer for admin endpoints (**security 7**).
- **Multi-tenant isolation server-side:** RLS policies at DB layer (canonical), `withTenantContext(tenantId, callback)` helper at application layer (defense in depth) (**security 8**).
- Append-only audit log table `security_events` with rotation policy (**security 27**).

### Phase 5 — Database: schema, migrations, indexes, backups

- TIMESTAMPTZ for all timestamps; UTC at rest, IANA at presentation layer (**database 2**).
- Audit columns on every table: `created_at, updated_at, created_by, updated_by` (**database 3**).
- Soft delete with `deleted_at` + partial indexes on the live subset (**database 4**).
- **Forward-only migrations with expand/contract:** rollback is artefact-swap, not down-migration (**database 5+6, devops 19**).
- `CREATE INDEX CONCURRENTLY` for every production index; `lock_timeout = '2s'` set per migration (**database 7+31**).
- Foreign keys with **explicit `ON DELETE`** behavior — CASCADE for owned children, RESTRICT for shared references (**database 8**).
- **Postgres RLS policies** declared inline with table-create migrations; tested via Testcontainers (**database 10**).
- PgBouncer in transaction mode; `pgbouncer-per-app-instance` topology (**database 11**).
- Default isolation `READ COMMITTED`; `SERIALIZABLE` with retry-on-40001 for **billing invariants** (subscription state changes) (**database 12**).
- `statement_timeout = '30s'` and `idle_in_transaction_session_timeout = '60s'` (**database 13**).
- JSONB discipline: tenant settings = JSONB with GIN; tenant business data = normalized columns (**database 14**).
- **Keyset pagination, never `OFFSET`** (**database 16**).
- `pg_stat_statements` enabled in all environments; `EXPLAIN (ANALYZE, BUFFERS)` habit documented in CONTRIBUTING (**database 17**).
- N+1 prevention via DataLoader at the GraphQL/REST layer + composite indexes (**database 18, backend 21**).
- **Shard key chosen Day 1: `tenant_id`.** Even on single shard. Documented in ADR-0003 (**database 19, architect 31 prepared**).
- **Read replica** provisioned with lag-aware routing (**database 20**); reporting endpoints route to replica with read-after-write LSN sentinels (**backend 40**).
- **Backup strategy with verified restore.** Automated daily snapshot + WAL archiving for PITR with RPO=5min, RTO=30min targets. Off-region encrypted backup copy. Quarterly restore drill in CI (**database 21+22+33, devops 25+26+43, sre 38**).
- Database-level constraints: NOT NULL, CHECK, UNIQUE, EXCLUDE — application layer is never the only line of defense (**database 23**).
- **GDPR hard-delete pipeline** separate from soft-delete; traverses soft-deleted rows (**database 26**).
- Audit-event and usage-event tables partitioned natively + BRIN indexes on time columns; `pg_partman` automation (**database 27, C6**).
- **Backup encryption-key custody separate** from production KMS — Code Spaces 2014 lesson (**database 33**).
- **Break-glass database access** procedure: production DB access requires ticket + approval + audit trail (SOC 2 evidence) (**database C7**).

### Phase 6 — Stripe billing and webhook contracts

- Build-vs-buy: **payments are Stripe.** Data model holds only `stripe_customer_id` and `stripe_subscription_id`; PCI scope is reduced to "we never see card data" (**architect 24**).
- Stripe webhook receiver: **HMAC verification** (constant-time compare), 300s timestamp tolerance, **idempotent processing** keyed on Stripe `event_id`, fast 2xx within 5s (**backend 12, security 29**).
- All async work behind durable queue (BullMQ on Redis): subscription provisioning, plan changes, invoice processing, dunning. **Job queue contract:** durable, idempotent on `jobId`, observable, DLQ (**architect 26, backend 13**).
- **Transactional outbox** for domain events: `subscription_activated`, `seat_added`, `payment_failed`. Outbox table + relay process; never emit-to-bus from a request handler (**architect 13**).
- Per-vendor adapter for Stripe with explicit retry policy: capped exponential backoff + full jitter; respects `Stripe-Should-Retry` header (**backend 4+19+26**).
- **Bulkhead:** Stripe HTTP pool isolated from internal HTTP pool — Stripe outage doesn't take the whole API down (**architect 21**).
- **Circuit breaker** on outbound Stripe calls with `fail-closed` for write operations, `fail-open` for read operations. Documented per-call (**architect 22, backend 28**).
- **Optimistic locking** with `version` column on `subscriptions` table — two admins editing seat count simultaneously cannot cause silent overwrites (**backend 14**).

### Phase 7 — GDPR + email + transactional comms

- Build-vs-buy: **email/SMS are bought.** Postmark behind a `Notifier` port; SES as failover (**architect 25**).
- DKIM + SPF + DMARC configured on the sending domain at DNS level; bounce + complaint webhook handlers wired to suppression list (**security 50, backend 30**).
- **GDPR data export endpoint** `/v1/me/export` (returns full user-data archive) and **delete endpoint** `/v1/me/delete` (initiates 30-day deletion pipeline) (**security 40**).
- **Cookie consent + pre-consent tracking blocking** on the marketing site and dashboard (**security 41**).
- Data classification at schema level: `PII | sensitive | public` tags on every column; classification audit in CI (**security 32**).
- Encryption at rest for `pii.*` columns via Postgres `pgcrypto` + AES-256-GCM with cloud KMS-managed DEK rotation (**security 33**).
- **Test-data PII hygiene:** zero production data in dev/staging/test; anonymization pipeline on the staging-refresh job (**security 52, devops 42, qa 29+40**).
- Log retention with PII expiration policy: app logs 30d, audit logs 7y (SOC 2 prep), all PII fields redacted at log-shipper layer (**sre 9+34, security 25**).

### Phase 8 — LLM resume-parsing feature (the AI feature)

- LLM integration is **internal-only** (server-side, never user-prompted): Claude Sonnet 4.7 via Anthropic SDK with prompt caching enabled.
- **Prompt-injection defense** (security Item 49 triggered): system prompt sandboxes the user-supplied resume content with explicit boundary markers; output is treated as untrusted and parsed via Zod schema before any database write.
- LLM call wrapped in adapter behind a `ResumeParser` port; request-deadline + AbortSignal propagated; per-call timeout 30s; circuit breaker on Anthropic outage with `fail-open` (return empty parse rather than block resume upload).
- Token-cost budget alarm at $50/day with auto-pause; documented runbook (**sre 39**).

### Phase 9 — Observability, SLOs, and on-call

- **OpenTelemetry instrumentation** with W3C Trace-Context across HTTP and queue boundaries (**sre 15+16**).
- Structured single-line JSON logs via Pino; **trace_id + span_id + tenant_id + user_id** on every business log line (**sre 6+8+9**).
- Disciplined log levels: WARN = needs attention later, ERROR = needs attention now, never both as noise (**sre 7**).
- **RED metrics** per service (Rate, Errors, Duration); **USE metrics** per resource (Utilization, Saturation, Errors) (**sre 10+11**).
- Histogram-based latency, never averages: p50/p95/p99 dashboards per critical journey (**sre 12**).
- Cardinality budget: `tenant_id` is bucketed (top-100 + "other"), `user_id` never as a metric label (**sre 13**).
- Business metrics + anomaly detection: signup-rate, paying-conversion-rate, payment-success-rate (**sre 14**).
- **SLI = ratio over valid events** per critical journey: login-success/login-attempt, dashboard-load-p95<400ms/dashboard-load, save-success/save-attempt (**sre 1**).
- **SLO targets grounded in user expectation:** 99.9% login (43min/month budget), p95<400ms dashboard, 99.95% payment (21min/month budget) (**sre 2**).
- **Error-budget freeze policy** codified: budget exhausted → ship-freeze automatic, not negotiated (**sre 3**).
- **Multi-window multi-burn-rate alerts** on every SLO (Google SRE Workbook formula: 14.4× × 1h + 6× × 6h) (**sre 4**).
- **Symptom-based alerts**, never CPU-based; every alert annotated with runbook URL (**sre 17+18**).
- Severity tiers with response-time SLAs: P1=15min, P2=1h, P3=next-business-day (**sre 19**).
- One dashboard per critical user journey, not per service (**sre 28**).
- External multi-region synthetic probes for top journeys (login, candidate-list-load, interview-schedule, offer-send) (**sre 32, qa 35**).
- Centralized error aggregator (Sentry) with release tagging + source map upload (**sre 33+41**).
- **Status page on independent infra** (Statuspage.io, not Hetzner) (**devops 53, sre 23**).
- Pager rotation infrastructure (PagerDuty) — F&D triggered immediately because team has 1 on-call eligible engineer + the founder is the secondary (**sre 44+45**).

### Phase 10 — Deploy, rollback, and incident readiness

- **Multi-stage Dockerfile** with distroless runtime base + non-root user + read-only root FS (**devops 8+12**).
- **Build-once, deploy-many:** single image artefact promoted dev → staging → prod (**devops 9**).
- Image vulnerability scan in CI with severity gate: HIGH+CRITICAL with available fix = BLOCK merge (**devops 10**).
- Image signing with cosign; admission-controller verifies signature in production (**devops 11**).
- Resource requests + limits set on every workload; PodDisruptionBudget on every replicated workload (**devops 13+16**).
- **Zero-downtime rolling deploy** with health-gate (`maxUnavailable=0, maxSurge=1`); **tested rollback under 60 seconds** as artefact-swap (**devops 17+18**).
- **Database migrations decoupled from app deploy** (expand/contract), run as separate job before deploy (**devops 19**).
- **Pinned third-party GitHub Actions** (SHA-pinned, allowlisted publishers) — tj-actions 2025 lesson (**devops 51**).
- DSN / connection-string hygiene: never `ENV DATABASE_URL=...` in Dockerfile (**devops 50**).
- **Kill-switch / runtime feature-flag commitment:** every state-changing user-visible feature behind a flag with %-rollout and instant-0% kill (Knight Capital lesson) (**architect 39, devops 49**).
- Canary releases with automated rollback signal triggered at DAU≥10k (**devops 39**).
- **Quarterly DR drill** against actual backup restore (**sre 38**).
- **Quarterly rollback drill** in non-prod (**qa 39**).
- **Quarterly alert-noise review** (**sre 20**).
- Blameless postmortem template + action-item tracker (**sre 24**).
- Incident command structure (IC / Comms / Ops) — applies even with 2-person team (**sre 22**).

### Phase 11 — Test pyramid and CI gates

- **Test pyramid baseline ~70/20/10** with per-layer budgets gated in CI (**qa 1**).
- Tests live in same PR as code; override-token audit catches "we'll add tests later" (**qa 2+3**).
- **PR feedback budget ≤10 minutes** for unit + integration; CI cache for deps + build artefacts (**qa 4, devops 5**).
- Flake budget 1%/30d; auto-quarantine + 5-day root-cause SLA (**qa 5**).
- Branch coverage gate ≥70%, fail-on-decline (**qa 6**).
- AAA structure, one behavioral concept per test; ≤3 mocks rule (**qa 7+10**).
- **Integration tests against real Postgres** via Testcontainers; per-test transaction rollback isolation; tests shuffled to surface coupling (**qa 11+13**).
- Integration tests hit real HTTP server via supertest with `buildApp(deps)` pattern (**qa 12**).
- Test transaction semantics: SERIALIZABLE retry test for billing invariants (**qa 15**).
- E2E with Playwright web-first assertions; **Page Object Model** discipline; **5 critical-journey allowlist** (login, post-job, schedule-interview, send-offer, billing-self-serve); E2E runs against staging-like env (**qa 16+17+18+19**).
- Inject the clock; seedable RNG; lint enforcement on `Date.now()` and `Math.random()` (**qa 21+22**).
- Doctest runner: example code blocks in Markdown / JSDoc `@example` execute as tests in CI (**qa 23**).
- **SAST** via Semgrep `p/security-audit` + custom rules in PR pipeline (**qa 24, security 30**).
- **Dependency vulnerability scanning** blocks merge for HIGH+CRITICAL with available fix (**qa 25, devops 31**).
- Secret scanning pre-commit + CI (**qa 26**).
- Accessibility assertions in component + E2E tests via axe-core; 30-50% WCAG coverage (**qa 27**).
- **OpenAPI/JSON-Schema as source of truth:** bidirectional conformance tests, oasdiff gate prevents accidental breaking changes (**qa 28+30, architect 27, backend 9**).
- DAST baseline scan against staging (OWASP ZAP) on every release candidate — triggered for B2B SaaS with public API + GDPR program (**qa 33**).
- Load testing pre-launch + smoke load on every release via k6; perf-budgets.json gates (**qa 32, sre 30**).

---

## Step 5 — What's missing (and why that's the point)

If you handed an AI tool the prompt **"build me a B2B SaaS for HR teams to manage hiring pipelines, with Stripe billing, GDPR support, and a resume-parsing AI feature"** *without* feeding it `vibecodingisold` first, here is what a typical generated plan would look like:

> Phase 1 — Set up Next.js + Postgres + Stripe.
> Phase 2 — Auth with NextAuth, store users in Postgres.
> Phase 3 — Build candidate ATS CRUD endpoints.
> Phase 4 — Build interview scheduling.
> Phase 5 — Stripe checkout integration.
> Phase 6 — Add resume-parsing feature with Anthropic API.
> Phase 7 — Deploy to Vercel.
> Phase 8 — Add tests.

Compare against the 11-phase plan above. The deltas — what `vibecodingisold` added that the vanilla plan would have skipped — are the **substance of the value proposition**. Specifically:

**Auth + tenant isolation: 14 items added.** The vanilla plan has "Auth with NextAuth." It does not mention multi-tenant isolation, RLS, BOLA prevention, MFA, HIBP password checks, CSRF, login rate limiting, server-side authorization, or audit logs. Each of these is a multi-week retrofit if missed.

**Database discipline: 22 items added.** UUID v7 PKs, RLS policies, expand/contract migrations, lock_timeout, soft-delete + GDPR hard-delete, partitioning, encryption at rest, backup encryption-key custody, verified-restore quarterly drill, break-glass procedure. The vanilla plan has "Postgres" — that's it.

**API contract discipline: 16 items added.** Idempotency-Key, cursor pagination, rate limiting per identity, Problem Details, body size limits, AbortSignal propagation, optimistic locking, version-prefix + Sunset headers, OpenAPI conformance tests. The vanilla plan has "CRUD endpoints."

**Stripe webhook hardening: 8 items added.** HMAC verification with constant-time compare, replay-window protection, idempotent processing, transactional outbox, bulkhead pool isolation, circuit breaker, per-vendor retry adapter. The vanilla plan has "Stripe checkout integration."

**LLM-feature security: 6 items added.** Prompt-injection defense, output schema validation, AbortSignal-bound timeout, circuit breaker with fail-open, token-cost budget alarm, sandboxing of user-supplied content. The vanilla plan has "Add resume-parsing feature with Anthropic API."

**Observability + SLO discipline: 17 items added.** OpenTelemetry, W3C Trace-Context, structured JSON logs with PII redaction, RED + USE metrics, histogram latency, cardinality budget, business-metric anomaly alerting, SLI ratios, SLO targets, error-budget freeze policy, multi-window burn-rate alerts, symptom-based alerts with runbook annotations, severity tiers, per-journey dashboards, synthetic probes. The vanilla plan has nothing here.

**Deploy + rollback + incident readiness: 14 items added.** Multi-stage Dockerfile, build-once-deploy-many, image scanning + signing, PDB, zero-downtime rolling deploy with tested rollback under 60s, decoupled migrations, kill-switch + feature-flag commitment, canary releases, DR drill, rollback drill, alert-noise review, postmortem template, incident command structure. The vanilla plan has "Deploy to Vercel."

**Test discipline: 13 items added.** Pyramid budgets, PR feedback budget, flake budget, branch-coverage gate, mock-cap, Testcontainers integration tests, supertest with `buildApp(deps)`, SERIALIZABLE retry test, Playwright POM with 5-journey allowlist, doctest runner, SAST, OpenAPI conformance, DAST baseline. The vanilla plan has "Add tests."

**Total delta: roughly 110 items added across 11 phases that the vanilla "build me a SaaS" prompt would have generated zero of.**

That delta is the project — and that delta is the difference between a SaaS that survives its first paying customer and one that requires a six-week emergency rebuild after a security incident or compliance question.

---

## Step 6 — What the user still has to fill in

`vibecodingisold` reduces the planning gap; it does not eliminate the user's design responsibility. Things HiringDesk's founder still has to decide manually:

- **Specific vendor choices** within build-vs-buy buckets: Clerk vs Auth0 vs WorkOS for auth; Postmark vs SES vs Resend for email; Statuspage.io vs Better Stack vs Instatus for status page. The profile says "buy these"; it does not pick the vendor for you. Decisions go to ADRs.
- **Specific SLO numbers.** The profile says "ground SLOs in user expectation"; it does not tell you that 99.9% is right for a $49/seat product. The founder picks based on competitive landscape and customer-contract context.
- **Database schema modeling.** The profile enforces UUID v7 + tenant_id + audit columns + RLS + soft-delete; it does not draw the entity-relationship diagram for HiringDesk's domain (Candidate, Job, Application, Interview, Offer, etc.).
- **API surface design.** The profile enforces versioning, pagination, error envelope, and idempotency; it does not design the specific endpoints (`POST /v1/jobs/:id/candidates` vs `POST /v1/applications`).
- **UI/UX.** Out of scope for V1 — no UX-Designer role yet. The web dashboard's information architecture, component library choice, and accessibility-beyond-axe-baseline are user-driven.
- **Compliance program execution.** The profile flags GDPR + SOC 2 prep items; it does not write the privacy policy or run the SOC 2 audit. Those are external workstreams.
- **Marketing, sales, pricing.** All out of scope — this is an engineering knowledge base, not a go-to-market playbook.

The split is deliberate. `vibecodingisold` handles the engineering specification that is **invariant across founders** within a profile (every B2B SaaS needs RLS; not every B2B SaaS needs the same UI). The founder handles the **specifically-this-product** decisions.

---

## Step 7 — What V1.1 should add for HiringDesk specifically

After the founder shipped HiringDesk's MVP using this plan, the dogfooding feedback loop generated three concrete V1.1 candidates:

1. **An "ATS-specific" item set** that handles candidate-PII residency edge cases (EU candidate hired by US company creates data-flow ambiguity; GDPR Article 49 derogations; HiringDesk has to think about this even though "B2B SaaS profile" doesn't surface it directly).
2. **A "structured-feedback / scoring" item set** that addresses bias-mitigation and audit-trail requirements specific to hiring decisions (NYC Local Law 144, EU AI Act bias audit). This is borderline a Compliance-Officer-role concern (V2) but the lightweight items belong in V1.x.
3. **An "outbound-email-deliverability" sub-cluster** sharper than the current security 50 (DMARC) item — interview invitations + offer letters + rejection notices each have specific deliverability requirements that the generic "DKIM/SPF/DMARC" item glosses.

These are exactly the kind of dogfooding-driven gaps that the Day-5 retrospective in `post-launch-cadence.md` is designed to surface. The HiringDesk example demonstrates the loop: ship V1, use it on a real project, identify what it didn't catch, fold those fixes into V1.1.

<!-- LAUNCH b2b-saas-example.md COMPLETE -->

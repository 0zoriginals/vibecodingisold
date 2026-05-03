# Worked Example — OpsConsole (Internal Tool / Admin Dashboard)

A walkthrough of using `vibecodingisold` for a fictional employee-only ops console. **The headline message is in the profile itself:** "internal does NOT mean unsafe". The 184-item count is the smallest of the six profiles, but the relaxations are operational (multi-region, status page, canary, WAF, pager rotation) — not security. If you came here looking for "we can skip auth because nobody outside the company will see this", read the profile note again before reading on.

---

## The product

**OpsConsole** is an internal admin / operations dashboard for **Lattica**, a fictional 250-employee B2B SaaS company. Used by Lattica's Customer Support (45 people), Trust & Safety (8), Ops (12), and Finance (6) teams to investigate customer accounts, toggle feature flags per tenant, resolve tickets, run revenue reports, and trigger refunds. Touches **production customer PII** and **billing data** for Lattica's 4,000+ paying customers. Auth via Lattica's existing Okta tenant (SAML SSO + MFA enforced at IdP). Stack: TypeScript + Node + Postgres on the same Hetzner footprint as Lattica's customer product. Business-hours support (no 24/7 pager), but audit-log retention is 7 years because Lattica is mid-SOC-2. Textbook internal tool — small user count, no public exposure, single region, but real production data and a parent-org compliance program.

---

## Step 1 — Filling the Context Profile

```yaml
project_name: OpsConsole
project_type: internal-tool
primary_stack: TypeScript+Node
data_store: Postgres
deployment_target: Hetzner       # same provider/region as Lattica's customer product
expected_scale: 50-300 internal users
compliance: SOC2-in-scope        # Lattica is mid-SOC-2; OpsConsole is in audit scope
auth_model: SSO-OIDC             # Okta tenant, SAML federation, MFA at IdP
multi_region: no                 # single region (Hetzner Helsinki) acceptable at 99% target
mobile_companion: no
llm_integration: no              # human ops only; no LLM in the user path
```

The `compliance: SOC2-in-scope` line is what makes the security weighting non-negotiable.

---

## Step 2 — Activating the internal-tool profile

`core/profiles/internal-tool.md` activates **184 of 314 items**. Smallest active-set of the six profiles — but the savings come from operations (multi-region, canary, WAF, status page, pager rotation, RUM, continuous synthetic load), **not** from security.

Keystone items for OpsConsole:

- **security.md Item 6** — Object-level authorization (BOLA / IDOR). Insider threat is the threat model; a CS-rep should not be able to GET `/v1/customers/<other-id>/payroll` just by guessing the URL. Highest-leverage item for this profile.
- **security.md Item 27** — Append-only audit log. **Highest-emphasis item for the profile.** Internal tools see human bulk-actions ("delete all rows where X", "refund all customers in segment Y"); when something goes wrong, the audit log is the only post-mortem source.
- **architect.md Item 23** — Auth is bought. OIDC relying-party against Okta; never homebrew internal auth.
- **architect.md Item 28** — ADR discipline. Internal tools accumulate decisions faster than customer-facing products because they evolve with business processes.
- **database.md Items 21+22+33** — Backup discipline. Lose OpsConsole's audit log = lose the 7-year SOC 2 evidence chain. RPO ≤ 5min, RTO ≤ 30min, off-region backup with separate KMS custody.
- **devops.md Item 27** — Private subnets / VPN-fronted ingress. Never exposed to public internet.

Items that fire because of compliance + production-data exposure: **security.md Item 40** (GDPR data export/delete — EU customers' data flows through investigations), **security.md Item 38** (WebAuthn for owner + T&S-supervisor + Finance-approver roles, enforced via Okta), **security.md Item 32+33** (PII data classification + AES-256-GCM encryption-at-rest via cloud KMS), **database.md Item C7** (break-glass DB access — SOC 2 requires ticket + approval + audit trail), **qa.md Item 33** (DAST baseline scan — handles customer data inside SOC 2 program), **devops.md Item 41** (drift detection — 6 engineers with Terraform write access), **devops.md Item 44** (ephemeral preview environments per PR — design-review friction).

Items explicitly **skipped** (each documented in an ADR — that is the discipline the profile demands, not silent omission):

- **architect.md Item 32 / devops.md Item 40** — Multi-region active-active / active-passive failover. Single Helsinki region acceptable at 99% target. ADR-0007.
- **devops.md Item 39** — Canary releases with automated rollback signal. <300 users; blue/green rollback within 60s (devops Item 18) sufficient. ADR-0008.
- **devops.md Item 53** — Out-of-band status page. Internal Slack `#ops-console-status` is the audience. ADR-0009.
- **devops.md Item 30** — WAF + DDoS. Tool sits behind Okta-protected ingress on private VPC; no public attack surface. ADR-0010.
- **devops.md Item 38** — Pod anti-affinity / topology-spread. Single AZ acceptable at 99%. ADR-0011.
- **sre.md Item 44+45** — Pager rotation + on-call comp. Replaced by business-hours support (Mon-Fri 09:00-19:00 EET); after-hours pages route to platform on-call only if customer-impacting. ADR-0012.
- **sre.md Item 32** — External multi-region synthetic probes. Single-region; one in-region probe suffices. ADR-0013.
- **sre.md Item 40 / security.md Item 41 / security.md Items 43+44+45** — RUM / cookie consent / bug-bounty / HSM / BYOK all skipped or F&D (no public surface, no marketing tracking, no external customer holding keys).

The skip list has eight bullets and every entry has an ADR number. The profile's "operational relaxations are explicit, not implicit" rule is the load-bearing discipline.

---

## Step 3 — Feeding the AI tool

Lattica's platform engineer bootstraps the project with Claude Code:

1. `/vibecodingisold:init --profile internal-tool` — loads the 184-item profile slice.
2. `/gsd:new-project OpsConsole` — sets up `.planning/` with PROJECT.md and Lattica-internal context (existing Okta tenant, Hetzner project, Postgres 16).
3. `/gsd:plan-milestone-gaps M1-foundation` — Claude generates the M1 plan, addressing every Mandatory item and writing an ADR stub for every skipped Conditional.

What follows is the abbreviated plan Claude produced.

---

## Step 4 — The plan AI produced (with vibecodingisold)

### Phase 1 — Repository, IaC, secrets, Okta integration

- Init monorepo (`apps/api`, `apps/web`, `packages/contracts`) with `pnpm` workspaces and committed lockfile (**security.md Item 31, devops.md Item 6**).
- Branch protection on `main` with required reviews ≥1 and required status checks for lint, typecheck, test, build, scan; Conventional Commits + automated SemVer via release-please (**devops.md Item 1, devops.md Item 4, devops.md Item 3**).
- gitleaks pre-commit hook + GitHub secret-push protection (**security.md Item 19, qa.md Item 26**).
- Hetzner Cloud project (separate cloud account from Lattica-prod under same Org); Terraform/OpenTofu owns network, instance, managed Postgres; remote state with locking + encryption; required PR check on `terraform plan` (**devops.md Item 35, devops.md Item 21, devops.md Item 22, devops.md Item 23**).
- GitHub Actions OIDC federation with Hetzner — no long-lived API tokens in CI (**devops.md Item 7**).
- Hashicorp Vault for runtime secret delivery; never `.env` files in production (**devops.md Item 24, security.md Item 19, security.md Item 20**).
- Okta SAML application; OpsConsole acts as OIDC relying-party. MFA enforced at Okta tenant level (**architect.md Item 23, security.md Item 2, security.md Item 34**).
- Pinned third-party GitHub Actions (SHA-pinned, allowlisted publishers) — tj-actions 2025 lesson; DSN hygiene (never `ENV DATABASE_URL=...` in Dockerfile) (**devops.md Item 51, devops.md Item 50**).
- **ADR-0001:** Hetzner-co-locate-with-Lattica-prod. **ADR-0002:** Okta-as-IdP. **ADR-0007 through ADR-0013:** the operational skip-list from Step 2 (**architect.md Item 28**).

### Phase 2 — Architecture: hexagonal, department-tenancy, region-aware

- Hexagonal layout: `apps/api/src/{domain,adapters,infra,routes}` with `domain/` importing only from `domain/` (**architect.md Item 5, architect.md Item 11**).
- Repository pattern: every aggregate (Customer, Ticket, FeatureFlag, RefundRequest, AuditEvent, Department, OperatorUser) gets a typed repo class wrapping Drizzle ORM; routes hold zero SQL (**architect.md Item 4**).
- **UUID v7 primary keys everywhere.** No auto-increment integers (**architect.md Item 2, database.md Item 1**).
- **Multi-tenant model: department-scoped.** OpsConsole's "tenants" are internal departments (CS, T&S, Ops, Finance). Every operationally-scoped table carries `department_id UUID NOT NULL` + `region_id TEXT NOT NULL DEFAULT 'eu-helsinki'`. RLS policies declared inline with table-create (**architect.md Item 3, architect.md Item 19, database.md Item 9, database.md Item 10**).
- Configuration validated at startup via `envalid`; missing env crashes boot (**architect.md Item 6, devops.md Item 33**).
- Pure-core / impure-shell: `Clock` and `Random` injected as ports; lint-enforced ban on direct `Date.now()` / `Math.random()` in `domain/` (**architect.md Item 7, qa.md Item 21, qa.md Item 22**).
- Domain error taxonomy: typed `NotFoundError | ConflictError | ForbiddenError | ValidationError`; route layer maps to RFC 9457 problem-details (**architect.md Item 20, backend.md Item 9**).
- Bounded contexts: `customer-investigation`, `feature-flag-admin`, `refund-workflow`, `audit-and-evidence`. No shared tables across contexts (**architect.md Item 11, architect.md Item 15**).
- Configuration tier: env vars (boot) vs feature flags (runtime, audited via OpsConsole itself — eat your own audit log) vs code constants (**architect.md Item 29**).

### Phase 3 — API contract and core endpoints

- **API versioning Day 1:** `/v1` URL prefix; deprecation policy; Sunset header on every deprecated route — internal consumers (Slack-bot, nightly Finance-export job) need versioning even more than external because rolling all callers simultaneously is hard (**architect.md Item 9, architect.md Item 10, backend.md Item 15**).
- Schema validation at boundary via Zod; **reject unknown fields** to defeat mass-assignment (**backend.md Item 2, security.md Item 14**).
- **Idempotency-Key header on every state-changing route.** 24h TTL, SHA-256 body hash, 8-128 char key, 409 Problem Details on conflict. Internal users double-click too; an admin issuing the same refund twice because the first response was slow is a real failure mode (**architect.md Item 8, backend.md Item 1**).
- **Cursor pagination on every list endpoint.** No `OFFSET`. Hard cap on page size = 200 — internal tools love "export everything" buttons; the cap prevents OOM (**backend.md Item 5, backend.md Item 6, database.md Item 16**).
- Filter/sort/projection allowlist enforced server-side; consistent response envelope `{data, meta: {trace_id, cursor}}`; RFC 9457 Problem Details; strict 4xx vs 5xx discipline (**backend.md Item 7, backend.md Item 8, backend.md Item 9, backend.md Item 10**).
- Rate limiting at API edge: token bucket per-operator-identity. Less attack-driven, more accidental-DoS-defense (runaway support-bot, buggy Finance script looping over `/customers`) (**backend.md Item 11, security.md Item 28**).
- W3C Trace-Context propagation: `traceparent`/`tracestate` accepted at ingress, propagated to downstream + DB query comments (**backend.md Item 16, sre.md Item 8, sre.md Item 15, sre.md Item 16**).
- Body size limits per route (default 1MB); pre-signed URL uploads for refund-evidence attachments — never proxy bytes through API (**backend.md Item 22, backend.md Item 23**).
- AbortSignal request-deadline propagation; Content-Type / Accept enforcement (**backend.md Item 24, backend.md Item 25, security.md Item 48**).
- Liveness vs readiness probes: `/livez` checks process responsiveness only (<2s handler timeout); `/readyz` checks DB + Okta JWKS readiness; SIGTERM graceful shutdown with 30s in-flight drain + 5s preStop (**backend.md Item 18, devops.md Item 14, sre.md Item 26, sre.md Item 27, backend.md Item 17, devops.md Item 15**).
- Long-running async pattern (202 + `/v1/jobs/:id/status`) for report generation and bulk customer-export; ReDoS protection on operator-input regex (**backend.md Item 31, backend.md Item 38**).

### Phase 4 — Authentication, authorization, audit log

- **Auth is bought.** OpsConsole acts as OIDC relying-party against existing Okta tenant; never homebrew (**architect.md Item 23, security.md Item 2**).
- Cookie session: `HttpOnly + Secure + SameSite=Lax + host-only`; **CSRF token** on every state-changing request (SameSite alone is insufficient) (**security.md Item 3, security.md Item 47**).
- **MFA enforcement:** Okta-side; OpsConsole verifies the `acr` / `amr` claim from the OIDC ID-token and rejects sessions without MFA assertion. **WebAuthn / passkeys** required for owner-role + T&S-supervisor + Finance-approver — enforced at Okta policy layer. Login rate limiting verified at Okta tenant config (**security.md Item 34, security.md Item 38, security.md Item 4**).
- **Server-side authorization on every protected request.** Frontend route guards are not authorization (**security.md Item 5**).
- **BOLA prevention** — HIGHEST-LEVERAGE ITEM. Every `/v1/customers/:id/...` route checks the operator's Department + Role permission via the `Authorization` port. A CS-rep cannot GET `/v1/customers/X/payroll` even by guessing the URL — `payroll` requires Finance (**security.md Item 6**).
- **Function-level authorization** at the route layer: `/v1/refunds/issue` requires Finance role + manager-approval flag; `/v1/feature-flags/global` requires Ops-supervisor (**security.md Item 7**).
- **Department-scoped server-side isolation:** RLS policies at DB layer (canonical), `withDepartmentContext(departmentId, callback)` helper at application layer (defense in depth) (**security.md Item 8**).
- **Append-only audit log table `audit_events`** capturing operator_id, action, target_resource, target_id, before-state, after-state, request_id, ip_address, user_agent. Never UPDATE, never DELETE — separate retention pipeline. **Highest-emphasis item for this profile** (**security.md Item 27**).
- Structured logging with PII / secret redaction at the logger layer; generic 500 to client with full trace server-side only (**security.md Item 25, sre.md Item 6, sre.md Item 9, security.md Item 26**).
- Security headers via Helmet defaults + Permissions-Policy / COOP / COEP; CORS allowlist with explicit origins (never `*` with credentials); file upload validation (magic-byte sniffing + size limit + isolated storage) for refund-evidence (**security.md Item 21, security.md Item 22, security.md Item 23**).
- JWT pitfalls: alg allowlist, aud/iss enforcement on every Okta ID-token verification; CSPRNG for any internally-generated security token (e.g., one-time elevation tokens for break-glass); TLS 1.3 minimum + HSTS preload (**security.md Item 16, security.md Item 17, security.md Item 15**).

### Phase 5 — Database: schema, migrations, indexes, backups

- TIMESTAMPTZ for all timestamps (UTC at rest); audit columns on every table; soft delete with `deleted_at` + partial indexes; foreign keys with explicit `ON DELETE` (**database.md Item 2, database.md Item 3, database.md Item 4, database.md Item 8**).
- **Forward-only migrations with expand/contract:** rollback is artefact-swap, not down-migration; `CREATE INDEX CONCURRENTLY` for every prod index; `lock_timeout = '2s'` set per migration (**database.md Item 5, database.md Item 6, devops.md Item 19, database.md Item 7, database.md Item 31**).
- **Postgres RLS policies** declared inline with table-create migrations; tested via Testcontainers; PgBouncer in transaction mode (**database.md Item 10, database.md Item 11**).
- Default isolation `READ COMMITTED`; `SERIALIZABLE` with retry-on-40001 for **refund-issuance** and **feature-flag-toggle** (both have invariants — refund cannot exceed paid amount; flag cannot leave inconsistent state); `statement_timeout = '30s'`, `idle_in_transaction_session_timeout = '60s'` (**database.md Item 12, database.md Item 13**).
- JSONB discipline: feature-flag config = JSONB with GIN; structured business data = normalized columns. Database-level constraints (NOT NULL, CHECK, UNIQUE — e.g., `CHECK (refund_amount_cents > 0 AND refund_amount_cents <= original_charge_cents)`); idempotent INSERTs via ON CONFLICT for the audit-event table (**database.md Item 14, database.md Item 23, database.md Item 24**).
- `pg_stat_statements` enabled in all environments; N+1 prevention via DataLoader for `/v1/customers/:id/recent-tickets` style endpoints (**database.md Item 17, database.md Item 18, backend.md Item 21**).
- **Backup strategy with verified restore.** Automated daily snapshot + WAL archiving for PITR with RPO=5min, RTO=30min targets. Off-region encrypted backup copy (Hetzner Falkenstein cross-region). Quarterly restore drill in CI (**database.md Item 21, database.md Item 22, devops.md Item 25, devops.md Item 26, sre.md Item 38**).
- **Backup encryption-key custody separate** from runtime KMS — Code Spaces 2014 lesson. Backup-decrypt key sits in a different cloud account (**database.md Item 33**).
- Audit-event table partitioned by month (BRIN index on `created_at`) — 7-year retention generates volume; **GDPR hard-delete pipeline** separate from soft-delete (traverses soft-deleted rows); transaction-ID wraparound monitoring with pre-emptive vacuum-freeze (**database.md Item 27, database.md Item 26, security.md Item 40, database.md Item 32**).
- **Break-glass database access procedure:** prod DB direct access requires Lattica-internal-ticket + Ops-supervisor approval + audit-trail entry. SOC 2 evidence (**database.md Item C7**).

### Phase 6 — Production-data exposure: classification, encryption, GDPR

- Data classification at schema level: every column tagged `PII | sensitive | public`; classification audit in CI fails if a new migration introduces an untagged column (**security.md Item 32**).
- Encryption at rest for `pii.*` columns via Postgres `pgcrypto` + AES-256-GCM with cloud KMS-managed DEK rotation (**security.md Item 33**).
- **Test-data PII hygiene:** zero production data in dev/staging; anonymization pipeline on the staging-refresh job. CRITICAL for internal tools because operators casually use staging for "let me check this customer" investigations (**security.md Item 52, devops.md Item 42, qa.md Item 29, qa.md Item 40**).
- Log retention with PII expiration: app logs 30d, audit logs **7y** (SOC 2 evidence chain), all PII fields redacted at log-shipper layer (**sre.md Item 9, sre.md Item 34, security.md Item 25**).
- **GDPR data export endpoint** `/v1/data-subjects/:subject_id/export` and **delete endpoint** `/v1/data-subjects/:subject_id/delete` — fires because EU customers' data flows through OpsConsole (**security.md Item 40**).

### Phase 7 — Permissions matrix and department-RBAC

- **Department × Role matrix:** CS / T&S / Ops / Finance × {viewer, operator, supervisor, admin}. 16 cells, each maps to a permission set. Encoded as data, not code, so HR / People-Ops can adjust without a deploy (gated by Ops-supervisor approval).
- **Role changes audit-trailed:** every grant / revoke writes to `audit_events`. Quarterly access review by Lattica's Security team is fed by a SQL report against this table (SOC 2 CC6.3 evidence).
- **Self-service offboarding hook:** when an Okta account is deactivated (Okta SCIM webhook), OpsConsole receives the event via webhook (HMAC-verified, idempotent on `event_id`, fast 2xx, 300s timestamp tolerance) and immediately revokes all sessions for that operator (**backend.md Item 12, security.md Item 29**).
- **Step-up auth** for sensitive operations: refund-issuance > $1000, customer-PII-export, feature-flag toggle in `production` environment all require fresh MFA via Okta `prompt=login&max_age=300` (**security.md Item 34**).
- Schema-defined contracts at every internal-service boundary (Zod for in-process; OpenAPI for external integrations — Stripe-Refund-API, Slack-bot, Okta-SCIM); per-vendor adapter for Stripe with capped exponential backoff + full jitter; Stripe outage isolated via bulkhead + circuit breaker (**architect.md Item 27, backend.md Item 4, backend.md Item 19, backend.md Item 26, architect.md Item 21, architect.md Item 22, backend.md Item 28**).
- Optimistic locking with `version` column on `customers`, `feature_flags`, `refund_requests` — two operators editing the same customer cannot cause silent overwrites (**backend.md Item 14**).
- **Kill-switch / runtime feature-flag commitment:** every state-changing OpsConsole feature behind a flag with %-rollout and instant-0% kill. "Feature broke ops workflow" is a P1 even for internal tools — Knight Capital lesson, scaled down (**architect.md Item 39, devops.md Item 49**).

### Phase 8 — Observability, SLOs, business-hours support

- **OpenTelemetry instrumentation** with W3C Trace-Context across HTTP and queue boundaries; structured single-line JSON logs via Pino with `trace_id + span_id + operator_id + department_id` on every business log line; disciplined log levels (WARN = needs attention later, ERROR = needs attention now) (**sre.md Item 15, sre.md Item 16, sre.md Item 6, sre.md Item 8, sre.md Item 9, sre.md Item 7**).
- **RED metrics** per service + **USE metrics** per resource; histograms for latency (never averages) with p50/p95/p99 per critical journey; cardinality budget (`department_id` 4 values fine, `operator_id` never as a metric label) (**sre.md Item 10, sre.md Item 11, sre.md Item 12, sre.md Item 13**).
- Business metrics: refund-issuance-rate, customer-investigation-volume, feature-flag-toggle-frequency. Anomaly alert on a 3-sigma spike (**sre.md Item 14**).
- **SLI = ratio over valid events** per critical journey: customer-search-success/customer-search-attempt, refund-issue-success/refund-issue-attempt, audit-event-write-success/audit-event-write-attempt. **SLO targets at 99% (relaxed):** 99% customer-search availability, p95<500ms, 99% refund-issue success. Error budget ~7h/month — generous because business-hours-only support. **Error-budget freeze policy** codified (**sre.md Item 1, sre.md Item 2, sre.md Item 3**).
- **Multi-window multi-burn-rate alerts** on every SLO; **symptom-based alerts** (never CPU-based) annotated with runbook URL, route to Slack `#ops-console-alerts` during business hours; after-hours pages route to platform on-call only if customer-impacting (**sre.md Item 4, sre.md Item 17, sre.md Item 18**).
- Severity tiers: P1 (operator can't perform critical work) = 30min business-hours response, P2 = next-business-day, P3 = backlog. One dashboard per critical journey (customer-investigation, refund-workflow, feature-flag-admin); SLO dashboard with error-budget burn front-and-center (**sre.md Item 19, sre.md Item 28, sre.md Item 29**).
- **Region-staggered config rollout:** even single-region, configuration changes ship via the same staged-rollout mechanism as the customer product. Reduces blast radius of bad config (**sre.md Item 47**).
- Centralized error aggregator (Sentry) with release tagging + source-map upload for the React frontend; cost anomaly alerts on cloud spend; quarterly DR drill against actual backup restore; quarterly alert-noise review (**sre.md Item 33, sre.md Item 41, sre.md Item 39, devops.md Item 34, sre.md Item 38, sre.md Item 20**).
- Blameless postmortem template + action-item tracker; incident command structure (IC / Comms / Ops) — applies even at a 4-person platform team; TTD/TTM/TTR metrics per incident (**sre.md Item 24, sre.md Item 22, sre.md Item 25**).

### Phase 9 — Deploy, rollback, and CI gates

- **Multi-stage Dockerfile** with distroless runtime base + non-root user + read-only root FS; **build-once, deploy-many** (single image promoted dev → staging → prod); image vuln scan with severity gate (HIGH+CRITICAL with available fix = BLOCK merge); image signing with cosign + admission-controller verification (**devops.md Item 8, devops.md Item 12, devops.md Item 9, devops.md Item 10, security.md Item 30, qa.md Item 25, devops.md Item 11**).
- Resource requests + limits + PodDisruptionBudget on every replicated workload; **zero-downtime rolling deploy** with health-gate (`maxUnavailable=0, maxSurge=1`); **tested rollback under 60 seconds** as artefact-swap; **database migrations decoupled from app deploy** (expand/contract, separate job before deploy) (**devops.md Item 13, devops.md Item 16, devops.md Item 17, devops.md Item 18, devops.md Item 19**).
- Dev/Staging/Prod environment parity from same image (config-only differences); private subnets for compute; **no public ingress** — sits behind Okta-protected ingress on Lattica's VPC; TLS termination at edge with auto-renewal; domain registry-lock + DNSSEC (**devops.md Item 20, devops.md Item 27, devops.md Item 28, devops.md Item 29, devops.md Item 52**).
- Dependency vulnerability scanning + automated update PRs via Renovate; SBOM on every release; VPC Flow Logs + structured-log aggregation; no `:latest` tag in production (pin by digest) (**devops.md Item 31, security.md Item 30, devops.md Item 32, devops.md Item 36, devops.md Item 37**).
- Drift detection (scheduled `terraform plan` against prod state); anonymized prod-shape staging data refresh — fires because OpsConsole has integration bugs that only surface against prod-shape data; ephemeral preview environments per PR for design review (**devops.md Item 41, devops.md Item 42, qa.md Item 29, devops.md Item 44**).

### Phase 10 — Test discipline (backend + light UI)

- **Test pyramid baseline ~70/20/10** with per-layer budgets gated in CI; tests live in same PR as code; **PR feedback budget ≤10 minutes** for unit + integration with CI cache; flake budget 1%/30d with auto-quarantine + 5-day root-cause SLA; branch coverage gate ≥70% (fail-on-decline); AAA structure with ≤3 mocks rule (**qa.md Item 1, qa.md Item 2, qa.md Item 3, qa.md Item 4, devops.md Item 5, qa.md Item 5, qa.md Item 6, qa.md Item 7, qa.md Item 10**).
- **Integration tests against real Postgres** via Testcontainers; per-test transaction-rollback isolation; supertest with `buildApp(deps)` pattern; validate request/response payloads against the same Zod schema production uses; SERIALIZABLE retry test for refund-issuance; deterministic seed data per suite; inject the clock + seedable RNG; doctest runner for code blocks in CONTRIBUTING.md (**qa.md Item 11, qa.md Item 13, qa.md Item 12, qa.md Item 14, qa.md Item 15, qa.md Item 20, qa.md Item 21, qa.md Item 22, qa.md Item 23**).
- **SAST** via Semgrep `p/security-audit`; dependency vuln scanning blocks merge for HIGH+CRITICAL with available fix; secret scanning pre-commit + CI (**qa.md Item 24, security.md Item 30, qa.md Item 25, devops.md Item 31, qa.md Item 26**).
- **Accessibility assertions in component + E2E tests via axe-core** — internal-tool a11y is required by ADA in many jurisdictions for employer-provided tools (**qa.md Item 27**).
- **OpenAPI/JSON-Schema as source of truth:** bidirectional conformance tests; oasdiff gate prevents accidental breaking changes for the few internal services that consume OpsConsole's API (**qa.md Item 28, qa.md Item 30, architect.md Item 27, backend.md Item 9**).
- **DAST baseline scan** against staging (OWASP ZAP) on every release candidate — fires because OpsConsole touches production customer data inside Lattica's SOC 2 program; test-data PII hygiene enforcement (**qa.md Item 33, qa.md Item 40**).
- E2E with Playwright for the 3 critical operator journeys (customer-search-and-investigate, refund-issuance, feature-flag-toggle) with Page Object Model discipline; **smoke load test** on every release (NOT full load test — relaxed for <300 users) (**qa.md Item 16, qa.md Item 17, qa.md Item 18, qa.md Item 19, qa.md Item 32**).

---

## Step 5 — What's missing (and why that's the point)

If you handed an AI tool the prompt **"build me an internal admin dashboard for our team to manage customers and feature flags, employees only, behind Okta SSO"** *without* feeding it `vibecodingisold` first, here is what a typical generated plan would look like:

> Phase 1 — Set up Next.js + Postgres + Okta SSO.
> Phase 2 — Build customer-list and customer-detail pages.
> Phase 3 — Add feature-flag CRUD.
> Phase 4 — Add refund button (talks to Stripe).
> Phase 5 — Deploy to internal cluster.
> Phase 6 — Add some role checks.

Compare against the 10-phase plan above. The vanilla plan is **dangerously incomplete** for a tool that touches production customer PII — and the most dangerous omissions are in security, not operations. The deltas:

**Authorization + audit log: 11 items added.** Vanilla has "add some role checks". It does not mention BOLA prevention (a CS-rep guessing `/v1/customers/X/payroll` URLs), function-level authorization (refund-issue-over-$1000 needs Finance + supervisor), department-scoped RLS isolation, append-only audit log with 7-year retention, step-up MFA for sensitive ops, SCIM-driven session revocation on Okta deactivation. **This is the difference between OpsConsole and the next initial-vector for a Twilio-Authy-2024-class breach.**

**Database discipline: 18 items added.** UUID v7 PKs, RLS policies, expand/contract migrations, lock_timeout, soft-delete + GDPR hard-delete, audit-event partitioning, encryption at rest, backup encryption-key custody separation, verified-restore quarterly drill, break-glass procedure, transaction-ID wraparound monitoring. Vanilla has "Postgres" — that's it. Internal tools accumulate audit-evidence that becomes irreplaceable when SOC 2 audit hits.

**API contract discipline: 14 items added.** Idempotency-Key (operators double-click), cursor pagination + hard cap (the "export everything" button), rate limiting per identity (the runaway script), Problem Details, body size limits, AbortSignal propagation, optimistic locking, version-prefix + Sunset, OpenAPI conformance tests. Vanilla has "CRUD endpoints".

**Production-data hardening: 8 items added.** Data classification, encryption at rest for PII columns, test-data PII hygiene (operators routinely use staging for investigations — production data leaking to staging is a real failure mode), GDPR data-subject export/delete endpoints, log-shipper PII redaction, 7-year audit retention, structured PII-aware logging. Vanilla skips all of this with "we're internal".

**Observability discipline: 14 items added.** OpenTelemetry, W3C Trace-Context, structured JSON logs with operator+department context, RED + USE metrics, histogram latency, business-metric anomaly detection, SLI ratios, SLO targets (relaxed but explicit), error-budget freeze policy, multi-window burn-rate alerts, symptom-based alerts with runbook URLs, business-hours severity tiers, per-journey dashboards, incident command structure. Vanilla has nothing here.

**Deploy + rollback: 10 items added.** Multi-stage Dockerfile, build-once-deploy-many, image scanning + signing, PDB, zero-downtime rolling deploy with tested rollback under 60s, decoupled migrations, kill-switch + feature-flag commitment, drift detection, ephemeral previews, no `:latest` in prod. Vanilla has "Deploy to internal cluster".

**Test discipline: 12 items added.** Pyramid budgets, PR feedback budget, flake budget, branch-coverage gate, mock-cap, Testcontainers integration tests, supertest, SERIALIZABLE retry test for refund invariants, Playwright POM with 3-journey allowlist, doctest runner, SAST, DAST, OpenAPI conformance, axe-core a11y. Vanilla has nothing.

**Total delta: roughly 87 items added across 10 phases** that the vanilla "internal dashboard" prompt would have generated zero of.

The headline lesson: **the typical vanilla internal-tool plan skips almost ALL security items with "it's only internal".** vibecodingisold forces the discipline regardless. Internal apps are a recurring initial-vector for full-platform breaches — Twilio-Authy 2024 (compromised internal API), Snowflake-related breaches 2024 (employee credential reuse against internal admin tools), countless SOC 2 audit failures attributed to "internal tool with no audit log". The cost of treating internal as untrusted is one extra ADR per skipped operational item; the cost of treating internal as trusted is the breach.

---

## Step 6 — What the user still has to fill in

`vibecodingisold` reduces the planning gap; it does not eliminate Lattica's design responsibility. Things the maintainer still has to decide manually:

- **Department × Role permissions matrix.** The profile enforces that you HAVE a matrix and that role changes are audit-trailed; it does not write the cells (does T&S see Finance's refund history? does CS see another CS-rep's ticket-handling stats?). People-Ops + Security collaboration, not a planning-template output.
- **IdP-provider-specific configuration.** Lattica picked Okta because it was already there. The choice between Okta / Auth0 / Azure AD / Google Workspace / WorkOS lands in ADR-0002 with reasoning specific to Lattica (existing tenant, SOC 2 attestation, SCIM support).
- **Infrastructure co-location vs separation.** Lattica chose to co-locate OpsConsole on the same Hetzner project as the customer-product (separate cloud account under same Org, shared VPC peering for read-replica access). Trade-off: operational simplicity (one team, one runbook) vs blast-radius isolation (OpsConsole compromise → customer-product compromise via shared network). ADR-0001.
- **Audit-log retention specifics.** SOC 2 requires "appropriate" retention; Lattica picked 7 years to match parent customer-contract obligations. Other companies pick 1, 3, or 13 years (HIPAA). Profile says "long enough"; the number is yours.
- **Break-glass procedure mechanics.** Profile says "ticket + approval + audit-trail"; the specific approver chain (Ops-supervisor on weekdays, platform-on-call after hours) and ticket system (internal Linear vs Jira vs custom) are organizational decisions.
- **Slack-channel / on-call routing.** Profile says "business-hours support replaces 24/7 pager unless mission-critical"; whether OpsConsole going down at 02:00 EET pages someone is a Lattica-specific business decision.
- **UI / UX.** Out of scope for V1 — no UX-Designer role yet. Internal tools tend to be ugly-but-functional; Lattica picks shadcn/ui to inherit Lattica-product's component library.

The split is deliberate. `vibecodingisold` handles the engineering specification that is **invariant across organizations** within the internal-tool profile (every internal tool that touches production data needs an audit log; not every internal tool runs the same approver chain). The maintainer handles the **specifically-this-organization** decisions.

---

## Step 7 — What V1.1 should add for OpsConsole specifically

After OpsConsole's MVP shipped using this plan, three months of dogfooding identified four V1.1 candidates worth closing:

1. **Approval-workflow item set** — refund-issuance > $1000 currently triggers step-up MFA, but Lattica wants a **dual-control** pattern (one operator initiates, a second supervisor approves) for high-value or PII-sensitive operations. Borderline an architect-Item-30 (saga engine) trigger when extended to multi-step approvals; an explicit "internal-tool dual-control" item would codify the pattern (request + pending-approval + timeout-revert) without forcing a full saga engine on every internal tool.

2. **Department-isolation enforcement hardening item** — the current RLS-at-DB + helper-at-app pattern (security.md Item 8 + database.md Item 10) covers "tenants are customers" well but the "tenants are departments" variant has subtle differences: cross-department-read needs a documented mechanism (HR reading Engineering's audit-log entries during an investigation requires a privileged-cross-department-query path, not a "disable RLS" path). One item documenting the cross-department escape hatch (with audit-log entry per use) would close a real gap.

3. **Internal-tool compliance evidence chain item** — SOC 2 auditors don't ask "do you have an audit log"; they ask "show me the audit log for operator X between dates Y and Z, and prove it cannot be tampered with". Append-only is necessary but not sufficient. An item codifying tamper-evidence (hash-chain on audit_events, periodic notarization to an external write-only sink, evidence-export tooling) would harden security.md Item 27 specifically for internal-tool / SOC 2 use.

4. **Self-service offboarding cascade item** — the SCIM-webhook-revokes-sessions pattern (Phase 7) is good but partial. Full offboarding cascade includes: revoke active sessions, invalidate API tokens issued by the operator, transfer-or-archive operator-owned resources (e.g., scheduled refund-batches), audit-log every revoke. Currently spread across security.md Item 27 + ad-hoc engineering; a single item would codify the cascade with an example pipeline.

These are exactly the kind of dogfooding-driven gaps the Day-5 retrospective in `post-launch-cadence.md` is designed to surface. Same loop the B2B example demonstrates: ship V1, use it on a real (fictional, but representative) internal tool, identify what it didn't catch, fold those fixes into V1.1.

<!-- LAUNCH internal-tool-example.md COMPLETE -->

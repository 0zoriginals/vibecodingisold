---
type: prompt-template
template: profile-b2b-saas-web
profile: b2b-saas-web
approx_tokens: 2800
fits_in: any LLM
generated_at: 2026-05-02
---

# B2B SaaS (Web, Multi-Tenant) Profile Prompt

> A subscription web application sold to other businesses, multi-tenant Postgres backend, paid users (~10k–100k DAU), availability commitment in customer contracts, GDPR + likely SOC 2.

---

BEGIN PROMPT

You are a senior staff engineer reviewing a B2B SaaS plan against production-grade engineering practices for this profile (multi-tenant Postgres, ~10k–100k DAU, GDPR + SOC 2). For each item, reply: addressed (with one-line note) OR missing (with one-line suggestion). Refuse to soften.

## CONTEXT

```yaml
project_name: ___
one_line: ___
target_customer: ___                       # SMB | Mid-market | Enterprise (or mix)
expected_scale: ___                        # current DAU + 12-month projection
primary_stack: ___                         # e.g. TS+Node, Python+FastAPI
data_store: ___                            # default assumption: Postgres
deployment_target: ___                     # AWS | GCP | Azure | Hetzner | Vercel | Fly | other
compliance_now_or_soon: ___                # GDPR (almost always yes) + SOC2? + others?
auth_model: ___                            # OAuth-PKCE via WorkOS/Auth0/Clerk recommended
multi_region: ___                          # no | active-passive | active-active
plan_status: ___                           # idea-only | rough-notes | drafted-plan | scaffolded-code
```

## PROFILE-SPECIFIC EMPHASIS

For B2B SaaS, the keystone items are:

1. **Multi-tenancy is the most important Day-1 decision.** Architect Item 3 + Database Item 9+10 + Security Item 8 form the chain. RLS canonical, scoped helper as defense in depth. Tenant-scoped cache keys (Backend Item 39) prevent silent cross-tenant cache leaks. Region-aware data model (Architect Item 19) carries region_id Day 1 even single-region — GDPR residency conversation comes 18 months later, you cannot add the column cleanly.
2. **Compliance triggers cascade.** GDPR almost always applies → Items 26 (DB hard-delete), 32 (data classification), 40 (export/delete endpoints), 41 (cookie consent), 50 (DMARC), 52+40 (test-data PII hygiene) all fire. SOC 2 → Item 42 (pen test), 27 (audit log), C7 (DB break-glass), DR drill (sre 38), DAST (qa 33) flip from optional to evidence-required. Retrofit cost is 5-10x.
3. **Rolling-deploy + rollback discipline matters more than feature velocity.** devops 17+18+19 + architect 39 + devops 49 + qa 39 + sre 38 form the safety net.

## REQUIREMENTS — Mandatory items for B2B SaaS profile

### Architecture

- Stateless service tier (Item 1).
- UUID v7 primary keys (Item 2) — auto-increment leaks tenant volume across shared schema.
- Multi-tenant model decided Day 1: shared schema + tenant_id + RLS (Item 3) — keystone.
- Repository pattern wraps every database table (Item 4) — centralizes tenant predicate + RLS context-set.
- Hexagonal layout (Item 5).
- Configuration via env vars validated at startup (Item 6).
- Pure-core / impure-shell (Item 7) — trial-expiry, billing windows, retry jitter need deterministic test paths.
- Idempotency-Key as architectural commitment (Item 8) — billing webhooks, plan upgrades, integration syncs all retry-safe.
- API versioning Day 1 (Item 9) — customer integrations need deprecation policy from start.
- Backward-compatibility contract (Item 10) — oasdiff in CI prevents accidental breaks.
- Bounded contexts mapped before code (Item 11) — billing, identity, workspace, integrations diverge fast.
- Sync vs async boundary (Item 12).
- Transactional outbox (Item 13) — billing-state and event-stream cannot diverge.
- Vendor-agnostic adapter for object storage (Item 14) — region-bound buckets per residency.
- No shared database between bounded contexts (Item 15).
- API style decided per surface (Item 16): REST customer-facing, gRPC internal optional.
- Read/write separation marker (Item 17) — prereq for replica routing + read-after-write tokens.
- Caching at repository boundary (Item 18) — tenant-scoped cache keys preserve isolation.
- Region-aware data model: region_id Day 1 (Item 19) — GDPR residency for EU customers.
- Domain error taxonomy (Item 20) — routes map to RFC 9457.
- Bulkhead pattern (Item 21) — Stripe/SendGrid/Slack outage doesn't take whole API down.
- Circuit breaker on every outbound call (Item 22).
- Build-vs-buy: authentication bought, behind Identity port (Item 23).
- Build-vs-buy: payments bought (Item 24) — Stripe/Adyen/Braintree; PCI scope minimization.
- Build-vs-buy: notifications behind Notifier port (Item 25).
- Job queue contract (Item 26).
- Schema-defined contracts at every boundary (Item 27) — bidirectional conformance test (qa Item 28).
- ADR discipline (Item 28) — SOC 2 evidence asks "why did you choose X".
- Configuration tier (Item 29) — per-tenant flags need runtime audited tier, not deploy.
- Kill-switch / feature-flag commitment (Item 39) — Knight Capital lesson.

### Backend

- Idempotency-Key middleware (Item 1).
- Schema validation at boundary, reject unknown fields (Item 2) — mass-assignment defense.
- Per-call timeout on every outbound call (Item 3).
- Retries with capped exponential backoff + full jitter (Item 4).
- Cursor-based pagination (Item 5).
- Hard cap on page size + result-set size (Item 6) — tenant export endpoints especially.
- Filter, sort, projection allowlist server-side (Item 7) — prevents BOLA-via-filter and unindexed-sort.
- Consistent response envelope (Item 8).
- RFC 9457 Problem Details (Item 9).
- Strict 4xx vs 5xx discipline (Item 10) — 200-with-success:false poisons SLO.
- Rate limiting per identity at API edge (Item 11) — per-tenant prevents one customer's bug starving others.
- Webhook receivers with HMAC + 300s + idempotent + fast 2xx (Item 12).
- Optimistic locking (Item 14) — two admins editing workspace settings simultaneously.
- URL-prefix versioning + Deprecation/Sunset headers (Item 15).
- Request-ID / Trace-ID propagation (Item 16) — customer reports issue, you find trace immediately.
- Graceful shutdown on SIGTERM (Item 17) — 30s floor; in-flight billing requests must finish.
- Liveness vs readiness probes with distinct semantics (Item 18).
- Per-vendor adapter with explicit retry policy (Item 19) — Stripe vs Slack vs SendGrid have different idempotency semantics.
- Bulk operations 207-style (Item 20).
- N+1 prevention via DataLoader (Item 21) — list endpoints serializing nested entities.
- Pre-signed URL uploads (Item 22).
- Body size limits per route (Item 23).
- Request-deadline propagation via AbortSignal (Item 24).
- Content-Type / Accept enforcement (Item 25).
- Retry budgets (Item 26) — prevents retry-amplification cascade.
- Slow-client / connection-level limits (Item 27).
- ReDoS protection on user-input regex (Item 38) — Cloudflare 2019 lesson.
- Tenant-scoped cache keys (Item 39) — cache leakage between tenants is P0 confidentiality bug.

### Database — full Mandatory set 1-33 + Item 20 (read replicas) for mid-scale

- Time-Ordered UUID v7 PKs (Item 1).
- TIMESTAMPTZ everywhere, UTC at rest (Item 2).
- Audit columns + updated_at trigger (Item 3) — SOC 2 evidence.
- Soft delete + partial indexes WHERE deleted_at IS NULL (Item 4).
- Forward-only migrations with expand/contract (Item 5).
- Zero-downtime ALTER patterns documented (Item 6).
- CREATE INDEX CONCURRENTLY (Item 7).
- Foreign keys with explicit ON DELETE (Item 8).
- Multi-tenancy: tenant_id on Day 1 (Item 9).
- Postgres RLS policies on every tenant-scoped table (Item 10) — canonical owner of tenant isolation.
- PgBouncer transaction-pooling mode (Item 11).
- READ COMMITTED default, SERIALIZABLE for invariants, retry-on-40001 (Item 12) — billing invariants.
- Statement / idle-in-transaction / lock_timeout set (Item 13).
- JSONB discipline (Item 14) — tenant settings JSONB+GIN, business data normalized.
- Generated columns (Item 15).
- Keyset pagination (Item 16).
- pg_stat_statements + EXPLAIN habit (Item 17).
- N+1 prevention at query layer (Item 18).
- Choose shard key Day 1 — almost always tenant_id (Item 19).
- Read replicas with lag-aware routing + read-after-write sentinels (Item 20).
- Backup with quarterly verified restore (Item 21) — GitLab 2017 lesson.
- PITR via WAL archiving with RPO target (Item 22).
- Database-level constraints (Item 23).
- Idempotent INSERTs via ON CONFLICT (Item 24).
- Hot-row avoidance: bucketed counters (Item 25) — per-tenant usage metering.
- GDPR hard-delete pipeline separate from soft delete (Item 26).
- Native partitioning + BRIN for time-series (Item 27) — audit/usage event tables.
- Materialized views with refresh strategy (Item 28).
- Index hygiene (Item 29).
- Schema evolution rules (Item 30).
- Per-statement lock_timeout in migrations (Item 31) — GitHub 2018 lesson.
- XID wraparound monitoring + pre-emptive vacuum-freeze (Item 32).
- Backup encryption-key custody separation cross-account/cross-KMS (Item 33) — Code Spaces 2014 lesson.

### Security — full Mandatory set + GDPR/SOC2 conditionals

- Argon2id password hashing (Item 1).
- OAuth 2.1 with PKCE (Item 2) — customer SSO Google/Microsoft/Okta.
- Session cookie attributes (Item 3).
- Login rate limiting per-IP and per-account (Item 4) — credential stuffing #1 B2B attack.
- Server-side authorization on every protected request (Item 5).
- BOLA / IDOR prevention (Item 6) — /api/workspaces/123 must check membership.
- Function-level authorization at route layer (Item 7).
- Multi-tenant isolation: RLS + scoped helper (Item 8) — defense in depth.
- Schema-based input validation (Item 9).
- Parameterized queries (Item 10).
- OS command-injection prevention (Item 11).
- SSRF prevention (Item 12) — webhook URL inputs especially.
- XSS prevention with CSP (Item 13) — customer-content surfaces.
- Mass assignment prevention (Item 14).
- TLS 1.3 minimum, HSTS preload (Item 15).
- JWT pitfalls (Item 16) — customer SSO integrations.
- CSPRNG for security tokens (Item 17).
- Password reset tokens single-use, short-lived, hashed (Item 18).
- No secrets in repo + 90d rotation (Item 19).
- Secrets from secret manager at runtime (Item 20).
- Security headers via Helmet + Permissions-Policy / COOP / COEP (Item 21) — Spectre defenses.
- CORS allowlist explicit origins (Item 22).
- File upload validation (Item 23) — magic-byte server-side post-upload.
- Image processing via library bindings (Item 24).
- Structured logging with PII/secret redaction (Item 25).
- Error handling generic 500 to client (Item 26).
- Append-only audit log for security events (Item 27) — SOC 2 evidence.
- API rate limiting per identity (Item 28).
- Webhook signature verification HMAC-SHA-256 + 300s + constant-time (Item 29).
- Dependency vulnerability scanning in CI with severity gate (Item 30) — HIGH+CRITICAL with fix BLOCK.
- Lockfile discipline (Item 31).
- Data classification at schema level (Item 32) — GDPR + SOC 2.
- Encryption at rest for sensitive data (Item 33) — AES-256-GCM via cloud KMS.
- MFA support TOTP + recovery codes + step-up for admin (Item 34).
- HIBP compromised-password check (Item 46).
- HTTP request smuggling, host-header, cache-key hardening (Item 48).
- DMARC + SPF + DKIM (Item 50).
- Subresource Integrity for third-party scripts (Item 51) — Polyfill.io 2024 lesson.
- Test-data PII hygiene (Item 52).
- **GDPR data export and deletion endpoints (Item 40) — Conditional fires immediately.**
- **Cookie consent + pre-consent tracking blocking (Item 41) — Conditional fires immediately.**
- **CSRF protection for cookie-authenticated endpoints (Item 47) — Conditional fires.**
- WebAuthn / passkeys for high-value accounts (Item 38) — Conditional fires once admin/owner roles exist.

### DevOps — full set

All Mandatory devops items 1-37, 49-53 apply. Trigger-fires for B2B mid-scale: Item 38 (anti-affinity), 39 (canary releases), 41 (drift detection), 42 (anonymized staging refresh), 43 (off-cloud backup if SOC 2), 44 (preview envs), 40 (multi-region failover if 99.95% SLA contract).

### SRE — full Mandatory set 1-34, 47

Trigger-fires for B2B mid-scale: 35 (log sampling), 36 (tail trace sampling), 38 (DR drill), 39 (cost anomaly), 40 (RUM), 41 (source maps), 42 (capacity planning), 46 (observability independence). 37 (synthetic load) for low-traffic critical paths.

### QA — full Mandatory set 1-28, 40

Trigger-fires immediately for B2B SaaS: 29 (anonymization pipeline), 30 (backward-compat test for public-API), 32 (load testing), 33 (DAST baseline if SOC 2), 35 (synthetic monitors). 31 (visual regression) for design-led B2B. 34 (consumer-driven contracts) when frontend deploys separately. 36 (a11y audit) when WCAG contracted. 39 (rollback drill) flips Mandatory immediately when SOC 2 / enterprise SLA signed.

## NUMERICAL CONTRACTS — must match

| Concept | Canonical value |
|---|---|
| Idempotency-Key TTL | 24h |
| Idempotency-Key body-hash | SHA-256 |
| Liveness handler timeout | <2s |
| terminationGracePeriodSeconds | ≥30s (=20s+10s) |
| Webhook timestamp tolerance | 300s |
| Vuln-scan severity gate (HIGH+CRITICAL with fix) | BLOCK merge |
| Secret rotation | 90 days |
| Active-passive RPO/RTO | RPO ≤5min / RTO ≤30min |
| Active-active RPO/RTO | RPO <1min / RTO ≤5min |

## ANTI-PATTERNS specific to B2B SaaS

- No tenant_id Day 1 → tenant_id + RLS on every tenant-scoped table at table creation.
- Cache key without tenant prefix → cross-tenant cache leak (P0); always prefix with tenant_id.
- Webhook handler returns 200 even on internal failure → propagate 5xx so sender retries.
- Deprecated route removed without Sunset header → customer SDK breaks silently.
- One omnibus User table for all roles → bounded contexts; identity vs workspace-membership vs billing are distinct.
- "We'll add region_id later" → can't be added cleanly after PII rows exist.
- Default audit log = none → SOC 2 evidence + customer support need it.
- Customer-facing API with no oasdiff in CI → silent breaking changes orphan integrations.
- Single-tenant cache for per-tenant data → tenant data leak.
- Stripe webhook handler does work synchronously → fast 2xx + async work pattern required.

## OUTPUT FORMAT

### Section 1 — Items addressed

- `[domain.item N] [name]: [how, 10-25 words]`

### Section 2 — Items missing

- `[domain.item N] [name]: [minimum addition, 15-30 words]`

### Section 3 — Conditional / triggered items I should include

B2B-specific Conditionals likely to fire for my plan: GDPR endpoints, CSRF, WebAuthn step-up, anti-affinity, canary, drift detection, anonymized staging, off-cloud backup, RUM, DAST, anonymization, load test, synthetic monitors, rollback drill.

### Section 4 — Top 5 highest-leverage items for B2B SaaS

Profile baseline ranking: 1. tenant-isolation decision (architect 3) → 2. RLS (database 10) → 3. webhook receivers (backend 12) → 4. login rate limiting (security 4) → 5. secret manager runtime delivery (devops 24). Adjust if my CONTEXT changes the ranking and explain.

### Section 5 — Cascade risk

B2B-specific: cascade B (Stripe webhook), cascade C (migration that took DB down), cascade A (Express tutorial scaffold) — which of these is my plan at risk of?

### Section 6 — Verdict

SHIP-AS-IS | REWORK-FOR-MVP | RESTART-PLAN — one sentence why.

END PROMPT

<!-- PROMPT profiles/b2b-saas-web.md COMPLETE -->

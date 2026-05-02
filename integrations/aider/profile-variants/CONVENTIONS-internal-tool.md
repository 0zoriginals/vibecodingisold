# CONVENTIONS — vibecodingisold for Internal Tool / Admin Dashboard

Apply vibecodingisold senior-engineering Mandatory Items to all code and plans in this repo. This is the internal-tool profile: a web application used only by employees / contractors of the building organization, never exposed to public internet end-users, with relaxed availability targets (99% acceptable, not 99.9%+), authentication via internal SSO/SAML/OIDC, and a smaller user count (typically <500 users). Examples: internal admin dashboards, ops back-office tools, customer-support consoles, internal analytics, internal forms / approval workflows. **Excludes customer-facing portals** (those are b2b-saas-web even when "B2B").

Before drafting any change, list which Mandatory items below apply and confirm each will be honored. If an item does not apply, state explicitly why. Do not silently skip.

**Critical principle: "internal" does NOT mean "unsafe".** Most security items still apply. The relaxations are operational (multi-region, status page, canary releases, WAF) — NOT security. Insider threat and mistake-by-an-employee-with-elevated-rights are the dominant threat models for internal tools.

**Profile keystones:** BOLA (security#6) — insider-threat angle (an analyst clicks `/api/customers/123` for a customer they shouldn't access). Append-only audit log (security#27) for ops compliance and incident reconstruction. Backup discipline (database#21+22+33) is FULL-FORCE — internal tools often hold the most-sensitive ops data. Per-identity rate limiting as runaway-script defense, not attack defense.

**Highest-leverage items:** security#6 (BOLA — insider threat), security#27 (audit log), database#21+22+33 (backup discipline + custody separation), security#8 + database#10 (RLS for departmental tenancy if multi-team), security#28 (rate limiting per identity — runaway script defense).

## Numerical contracts (NEVER drift)

| # | Concept | Canonical value |
|---|---|---|
| 1 | Idempotency-Key TTL | 24 hours minimum |
| 2 | Idempotency-Key body-hash algorithm | SHA-256 |
| 3 | Liveness handler timeout | < 2 seconds |
| 4 | terminationGracePeriodSeconds floor | 30s |
| 5 | preStop sleep | 5s |
| 6 | Webhook timestamp tolerance | 300 seconds |
| 7 | Vuln-scan severity gate (HIGH+CRITICAL with available fix) | BLOCK merge |
| 8 | Secret rotation cadence | 90 days |

## Mandatory items

### Architecture (most patterns apply at lower scale)

- Stateless service tier (architect): even small tools deploy multiple replicas. (src: architect.md#1)
- UUID v7 primary keys (architect). (src: architect.md#2)
- Multi-tenant model decided Day 1 (architect): if departments are tenants. (src: architect.md#3)
- Repository pattern wraps every database table (architect). (src: architect.md#4)
- Hexagonal layout (architect). (src: architect.md#5)
- Configuration via env vars validated at startup (architect). (src: architect.md#6)
- Pure-core / impure-shell with Clock + Random injected (architect). (src: architect.md#7)
- Idempotency-Key as architectural commitment (architect): admin actions on production data must be retry-safe. (src: architect.md#8)
- API versioning Day 1 (architect): if any consumer beyond the UI exists. (src: architect.md#9)
- Sync vs async boundary with queue (architect): bulk admin operations queued. (src: architect.md#12)
- Transactional outbox (architect): admin-action events feed audit log. (src: architect.md#13)
- Job queue contract (architect). (src: architect.md#26)
- Schema-defined contracts at every boundary (architect). (src: architect.md#27)
- Kill-switch / runtime feature-flag commitment (architect): kill a misbehaving admin feature without deploy. (src: architect.md#39)

### Backend (rate-limit as accidental-DoS defense, not attack defense)

- Idempotency-Key middleware on every state-changing route (backend): admin click-twice problem. (src: backend.md#1)
- Schema validation at boundary, reject unknown fields (backend). (src: backend.md#2)
- Per-call timeout on every outbound call (backend). (src: backend.md#3)
- Retries with capped exponential backoff and full jitter (backend). (src: backend.md#4)
- Cursor-based pagination as default (backend): admin tables can be huge. (src: backend.md#5)
- Hard cap on page size and result-set size (backend). (src: backend.md#6)
- Filter, sort, projection allowlist enforced server-side (backend). (src: backend.md#7)
- Consistent response envelope on every route (backend). (src: backend.md#8)
- RFC 9457 Problem Details for every error response (backend). (src: backend.md#9)
- Strict 4xx vs 5xx discipline (backend). (src: backend.md#10)
- Rate limiting at the API edge (backend): runaway-script defense (an admin loops a bulk op accidentally). (src: backend.md#11)
- Webhook receivers (backend): if any external event source feeds the tool. (src: backend.md#12)
- Inline-vs-async work threshold (backend). (src: backend.md#13)
- Optimistic locking with version columns (backend): two admins editing the same row. (src: backend.md#14)
- Request-ID / Trace-ID propagation via W3C Trace-Context (backend). (src: backend.md#16)
- Graceful shutdown on SIGTERM (backend). (src: backend.md#17)
- Liveness vs readiness probes with distinct semantics (backend). (src: backend.md#18)
- Per-vendor adapter with explicit retry policy (backend). (src: backend.md#19)
- Bulk operations: 207-style partial-success (backend): admin bulk-ops common. (src: backend.md#20)
- N+1 prevention via DataLoader batching (backend). (src: backend.md#21)
- Pre-signed URL uploads to object storage (backend). (src: backend.md#22)
- Body size limits per route (backend). (src: backend.md#23)
- Request-deadline propagation via AbortSignal (backend). (src: backend.md#24)
- Content-Type / Accept enforcement (backend). (src: backend.md#25)
- ReDoS / catastrophic-backtracking protection (backend). (src: backend.md#38)
- Tenant-scoped cache keys (backend): if departmental tenancy. (src: backend.md#39)
- Long-running async pattern: 202 + status endpoint (backend, Conditional → fires for export / bulk-update / batch-ops). (src: backend.md#31)

### Database (FULL-FORCE — internal tools hold sensitive ops data)

- Time-Ordered UUID v7 Primary Keys (database). (src: database.md#1)
- TIMESTAMPTZ for all timestamps, UTC at rest (database). (src: database.md#2)
- **Audit columns: created_at, updated_at, created_by, updated_by (database, ELEVATED): who changed what when, internal compliance. (src: database.md#3)**
- Soft Delete with deleted_at and Partial Indexes (database): admin "undo" UX. (src: database.md#4)
- Forward-Only Migrations with Expand/Contract (database). (src: database.md#5)
- Zero-Downtime ALTER discipline (database). (src: database.md#6)
- CREATE INDEX CONCURRENTLY (database). (src: database.md#7)
- Foreign Keys with Explicit ON DELETE Behavior (database). (src: database.md#8)
- Multi-Tenancy: Row-Level tenant_id (database, Conditional → fires if departmental tenancy): RLS for cross-team data isolation. (src: database.md#9+10)
- **Connection Pooling via PgBouncer in Transaction Mode (database, ELEVATED): even small tools — PgBouncer is necessary. (src: database.md#11)**
- READ COMMITTED default, SERIALIZABLE for invariants, deadlock retries (database). (src: database.md#12)
- Statement and Idle-in-Transaction Timeouts (database). (src: database.md#13)
- JSONB Discipline (database). (src: database.md#14)
- Generated Columns for Derived Values (database). (src: database.md#15)
- Keyset (Cursor) Pagination, Never OFFSET (database). (src: database.md#16)
- pg_stat_statements + EXPLAIN habit (database). (src: database.md#17)
- N+1 Prevention at the Query Layer (database). (src: database.md#18)
- **Backup Strategy with verified restore (database, KEYSTONE): internal tools often hold ops-critical data. (src: database.md#21)**
- **Point-in-Time Recovery via WAL Archiving with RPO Targets (database, KEYSTONE): admin "I deleted the wrong row" recovery. (src: database.md#22)**
- Database-Level Constraints over Application Validation (database). (src: database.md#23)
- Idempotent INSERTs via ON CONFLICT (database). (src: database.md#24)
- GDPR Hard-Delete Pipeline (database, Conditional → fires if internal tool processes EU PII). (src: database.md#26)
- Native Partitioning + BRIN Indexes for Time-Series (database, Conditional → fires for audit-event tables). (src: database.md#27)
- Index Hygiene (database). (src: database.md#29)
- Schema Evolution Rules (database). (src: database.md#30)
- Per-Statement lock_timeout (database). (src: database.md#31)
- Transaction-ID Wraparound Monitoring (database). (src: database.md#32)
- **Backup Encryption-Key Custody Separation (database, KEYSTONE): Code Spaces 2014 lesson applies even more strongly to internal tools — insider-with-keys is the threat. (src: database.md#33)**
- Break-Glass Database Access Procedure (database, Conditional → fires for any compliance program): SOC 2 audit evidence. (src: database.md#C7)

### Security (FULL-FORCE — internal != trusted)

- Argon2id password hashing (security): even SSO-fronted, password fallback for break-glass. (src: security.md#1)
- OAuth 2.1 with PKCE (security, RELAXED — internal IdP may use SAML / OIDC; PKCE applies to OIDC code flow). (src: security.md#2)
- Session cookie attributes (security). (src: security.md#3)
- Login rate limiting per-IP and per-account (security): even internal SSO can be brute-forced. (src: security.md#4)
- **Server-side authorization on every protected request (security, ELEVATED): insider threat — frontend route-guards never enough. (src: security.md#5)**
- **Object-level authorization (BOLA / IDOR prevention) (security, KEYSTONE): the dominant insider-threat vector — analyst clicks `/api/customers/123` they shouldn't see. (src: security.md#6)**
- Function-level authorization at the route layer (security): admin vs analyst vs viewer roles. (src: security.md#7)
- Multi-tenant isolation server-side (security, Conditional → fires if departmental tenancy). (src: security.md#8)
- Schema-based input validation at the trust boundary (security). (src: security.md#9)
- Parameterized queries / ORM-managed SQL (security). (src: security.md#10)
- OS command-injection prevention (security): admin "run a script" buttons are RCE waiting to happen. (src: security.md#11)
- SSRF prevention (security): admin URL-input fields. (src: security.md#12)
- XSS prevention with context-aware encoding + CSP (security). (src: security.md#13)
- Mass assignment / over-posting prevention (security). (src: security.md#14)
- TLS 1.3 minimum, HSTS preload (security): even on private network. (src: security.md#15)
- JWT pitfalls (security). (src: security.md#16)
- CSPRNG for all security tokens (security). (src: security.md#17)
- Password reset tokens: single-use, short-lived, hashed at rest (security). (src: security.md#18)
- No secrets in repo + secret manager at runtime (security). (src: security.md#19+20)
- Security headers (security). (src: security.md#21)
- CORS allowlist with explicit origins (security). (src: security.md#22)
- File upload validation: magic-byte, size limit, isolated storage (security). (src: security.md#23)
- Image processing via library bindings (security). (src: security.md#24)
- Structured logging with PII/secret redaction at the logger layer (security). (src: security.md#25)
- Generic 500 to client, full trace server-side (security). (src: security.md#26)
- **Append-only audit log for security events (security, KEYSTONE): admin actions logged immutably for ops + compliance + incident forensics. (src: security.md#27)**
- **API rate limiting per identity (security, ELEVATED): runaway-script defense; an admin loops a bulk op and DoS-es the DB. (src: security.md#28)**
- Webhook signature verification (security, Conditional → fires only if external webhook source). (src: security.md#29)
- Dependency vulnerability scanning in CI (security). (src: security.md#30)
- Lockfile discipline (security). (src: security.md#31)
- Data classification at the schema level (security): internal tools often handle the most sensitive PII / financial data. (src: security.md#32)
- **Encryption at rest for sensitive data (security, ELEVATED): AES-256-GCM via cloud KMS. (src: security.md#33)**
- **MFA support: TOTP minimum + step-up for admin (security, KEYSTONE): often enforced via IdP — confirm IdP enforces, don't assume. (src: security.md#34)**
- HTTP request smuggling, host-header, cache-key hardening (security). (src: security.md#48)
- Test-data PII hygiene (security). (src: security.md#52)
- GDPR data export and deletion endpoints (security, Conditional → fires if internal tool processes EU PII).  (src: security.md#40)

### DevOps / Platform (most items apply; multi-region/canary/status-page/WAF often skipped)

- Branch protection on default branch (devops). (src: devops.md#1)
- Trunk-based development with short-lived branches (devops). (src: devops.md#2)
- CI on every PR + push to default (devops). (src: devops.md#4)
- CI cache (devops). (src: devops.md#5)
- Reproducible builds (devops). (src: devops.md#6)
- OIDC / Workload Identity for CI cloud authentication (devops). (src: devops.md#7)
- Multi-stage Dockerfile with minimal runtime base + non-root (devops). (src: devops.md#8)
- Build-once, deploy-many (devops). (src: devops.md#9)
- Image vulnerability scan in CI (devops). (src: devops.md#10)
- Image signing with Sigstore/cosign (devops). (src: devops.md#11)
- Read-only root FS and dropped Linux capabilities (devops). (src: devops.md#12)
- Resource requests and limits (devops). (src: devops.md#13)
- Distinct liveness, readiness, startup probes (devops). (src: devops.md#14)
- Graceful shutdown manifest tuning (devops). (src: devops.md#15)
- PodDisruptionBudget on every replicated workload (devops). (src: devops.md#16)
- Zero-downtime rolling deploy with health-gate (devops). (src: devops.md#17)
- Tested rollback under 60 seconds (devops). (src: devops.md#18)
- Database migrations decoupled from app deploy (devops). (src: devops.md#19)
- Dev/Staging/Prod environment parity (devops). (src: devops.md#20)
- All infrastructure in Terraform (devops). (src: devops.md#21)
- Remote Terraform state with locking and encryption (devops). (src: devops.md#22)
- Terraform plan as required PR check (devops). (src: devops.md#23)
- **Cloud secret manager at runtime (devops, KEYSTONE): internal-tool secrets are often the keys to the kingdom (DB superuser, support-impersonation tokens). (src: devops.md#24)**
- Automated, encrypted, off-region database backups (devops). (src: devops.md#25)
- Quarterly backup-restore drills (devops). (src: devops.md#26)
- Private subnets for compute, public only for ingress (devops). (src: devops.md#27)
- TLS termination at edge with automated cert renewal (devops). (src: devops.md#28)
- Domain registry-lock, low TTL, MFA on registrar (devops). (src: devops.md#29)
- Dependency vulnerability scanning + automated update PRs (devops). (src: devops.md#31)
- SBOM generated and attached on every release (devops). (src: devops.md#32)
- 12-factor configuration (devops). (src: devops.md#33)
- Cost alerts (devops). (src: devops.md#34)
- Separate cloud accounts per environment (devops). (src: devops.md#35)
- VPC Flow Logs, CloudTrail, structured-log aggregation (devops). (src: devops.md#36)
- No `:latest` tag in production deployments (devops). (src: devops.md#37)
- Feature-flag rollout mechanics (devops). (src: devops.md#49)
- DSN / connection-string hygiene (devops). (src: devops.md#50)
- Pinned third-party GitHub Actions (devops). (src: devops.md#51)

### Site Reliability (relaxed targets, but observability still matters)

- SLIs as ratios over valid events per critical user journey (sre): admin login, search, bulk-op success. (src: sre.md#1)
- SLO targets grounded in user expectation (sre): 99% acceptable for internal tools. (src: sre.md#2)
- Multi-window multi-burn-rate alerts (sre, RELAXED): alert thresholds tuned for "business-hours impact" not "9.9-nines". (src: sre.md#4)
- Structured single-line JSON logs (sre). (src: sre.md#6)
- Log-level policy (sre). (src: sre.md#7)
- Trace-ID and span-ID injected into every log line (sre). (src: sre.md#8)
- User-ID + tenant-id (department) in business logs (sre): admin actions traceable. (src: sre.md#9)
- RED metrics for every service (sre). (src: sre.md#10)
- USE metrics for every resource (sre). (src: sre.md#11)
- Histograms for latency, never averages (sre). (src: sre.md#12)
- Cardinality budget per metric (sre). (src: sre.md#13)
- OpenTelemetry instrumentation (sre). (src: sre.md#15)
- W3C Trace Context propagation (sre). (src: sre.md#16)
- Symptom-based alerts (user impact), not cause-based (sre). (src: sre.md#17)
- Every alert has a runbook URL annotation (sre). (src: sre.md#18)
- Severity tiers with response-time SLAs (sre, RELAXED): business-hours response acceptable. (src: sre.md#19)
- Quarterly alert review (sre). (src: sre.md#20)
- No-action no-alert (sre). (src: sre.md#21)
- Incident command structure (sre, RELAXED): smaller-team variant. (src: sre.md#22)
- Blameless postmortem with action-item tracker (sre). (src: sre.md#24)
- TTD / TTM / TTR metrics per incident (sre). (src: sre.md#25)
- Liveness vs readiness probe separation (sre). (src: sre.md#26)
- Health-check handler timeout strictly less than orchestrator probe (sre). (src: sre.md#27)
- One dashboard per critical user journey (sre). (src: sre.md#28)
- Load test against realistic traffic profile before launch (sre, RELAXED): smaller load envelope acceptable. (src: sre.md#30)
- Centralized error aggregator (sre). (src: sre.md#33)
- Log retention with PII expiration policy (sre). (src: sre.md#34)
- Quarterly DR drill against actual backup restore (sre, Conditional → still applies despite "internal" relaxation): backup that has never been restored is not a backup. (src: sre.md#38)

### Quality / Testing (same backend pyramid; load-test rigor relaxed)

- Test pyramid baseline ~70/20/10 (qa). (src: qa.md#1)
- Tests live in same PR as code (qa). (src: qa.md#2)
- PR feedback budget: unit + integration ≤10 min (qa). (src: qa.md#4)
- Flake budget (qa). (src: qa.md#5)
- Branch coverage gate ≥70% (qa). (src: qa.md#6)
- AAA structure (qa). (src: qa.md#7)
- Test through public API (qa). (src: qa.md#8)
- Test data builders / factories (qa). (src: qa.md#9)
- Mock cascade is a design smell (qa). (src: qa.md#10)
- Integration tests against real Postgres via Testcontainers (qa). (src: qa.md#11)
- Integration tests hit real HTTP server via supertest (qa). (src: qa.md#12)
- Per-test database isolation (qa). (src: qa.md#13)
- Validate request/response payloads against same schema production uses (qa). (src: qa.md#14)
- Inject the clock; never read Date.now() directly (qa). (src: qa.md#21)
- Seedable RNG (qa). (src: qa.md#22)
- SAST runs in PR pipeline (qa). (src: qa.md#24)
- Dependency vulnerability scanning blocks merge (qa). (src: qa.md#25)
- Secret scanning runs pre-commit and in CI (qa). (src: qa.md#26)
- Test-data PII hygiene enforcement (qa). (src: qa.md#40)

## Profile-specific anti-patterns to refuse

- Admin endpoint without server-side BOLA check, even though "only employees use it" — insider threat is the threat model.
- Audit log written via fire-and-forget, not via transactional outbox — admin action observable in DB but missing from log = compliance hole.
- Admin "run script" button without execFile + allowlist — RCE-as-a-feature.
- Backup keys held in same AWS account as the production DB — insider-with-keys is the threat.
- "MFA enforced by IdP" assumed without verification — confirm the SSO config actually requires it.
- Bulk-update endpoint without rate-limit-per-identity — runaway script DoS-es the DB.
- Production data copied to staging without anonymization — internal tool DBs hold the highest-PII customer data.
- Admin password fallback without Argon2id — SSO-fronted tools still need a break-glass discipline.
- Internal tool with no audit log of admin reads — read-access is also auditable for SOC 2 + insider-threat.

## Profile NOT-triggered items (relaxed for internal tools)

Operational relaxations only — security items still apply at full force:

- devops#39 Canary releases — small user count, redeploy is fast.
- devops#40 Multi-region active-passive — single-region acceptable.
- devops#30 WAF + DDoS — internal network typically.
- devops#53 Out-of-band status page — Slack notification + internal status doc usually sufficient.
- sre#37 Continuous synthetic load in production — too few users to make sense.
- sre#39 Cost anomaly alerts — usually not at the spend tier where it matters.
- sre#40 RUM — internal users, not optimization-driven.
- sre#44 Pager rotation — business-hours support typically.
- security#41 Cookie consent — internal users, no marketing-cookie surface.
- security#51 SRI on third-party scripts — typically no third-party widgets on internal tools.
- backend#11 Rate limiting at API edge (RELAXED): per-identity rate limiting still applies, but per-IP is unnecessary on internal network.

<!-- AIDER CONVENTIONS-internal-tool.md COMPLETE -->

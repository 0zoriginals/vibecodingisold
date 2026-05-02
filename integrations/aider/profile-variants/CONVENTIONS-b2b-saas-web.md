# CONVENTIONS — vibecodingisold for B2B SaaS (Web, Multi-Tenant Postgres)

Apply vibecodingisold senior-engineering Mandatory Items to all code and plans in this repo. This is a B2B SaaS profile: a subscription web application sold to other businesses, built on shared-schema multi-tenant Postgres, with paid users (10k–100k DAU), an availability commitment in customer contracts, and at least one compliance vector (GDPR, SOC 2, or both). Examples: Linear, PostHog, Cal.com, Vercel control plane, Notion, Retool.

Before drafting any change, list which Mandatory items below apply and confirm each will be honored. If an item does not apply, state explicitly why. Do not silently skip.

**Profile keystones (non-negotiable Day 1):** Multi-tenant model decided Day 1 (architect#3 → database#9+10 → security#8). RLS as canonical tenant isolation. Region-aware data model with region_id column even on single-region. Idempotency-Key on every state-changing route. Webhook receivers with HMAC + 300s timestamp + idempotent processing. Rolling deploy + 60s rollback + decoupled migrations.

**Highest-leverage items for this profile:** architect#3 (tenant-isolation decision) → database#10 (RLS) → backend#12 (webhook receivers) → security#4 (login rate limiting) → devops#24 (secret manager runtime delivery).

## Numerical contracts (NEVER drift)

| # | Concept | Canonical value |
|---|---|---|
| 1 | Idempotency-Key TTL | 24 hours minimum |
| 2 | Idempotency-Key body-hash algorithm | SHA-256 |
| 3 | Liveness handler timeout | < 2 seconds |
| 4 | terminationGracePeriodSeconds floor | 30s (= app shutdownTimeout 20s + 10s) |
| 5 | preStop sleep (LB deregistration grace) | 5s |
| 6 | Webhook timestamp tolerance | 300 seconds (5 min) |
| 7 | Vuln-scan severity gate (HIGH+CRITICAL with available fix) | BLOCK merge |
| 8 | Secret rotation cadence | 90 days |
| 9 | Active-passive RPO/RTO floor | RPO <= 5 min, RTO <= 30 min |
| 10 | Active-active RPO/RTO floor | RPO < 1 min, RTO <= 5 min |

## Mandatory items

### Architecture (32 active for B2B SaaS)

- Stateless service tier (architect): handlers replayable on any instance; no module-scope state. Sticky sessions are the multi-tenant retrofit trap. (src: architect.md#1)
- UUID v7 primary keys (architect): tenant rows inserted by many concurrent writers; auto-increment leaks tenant volume across a shared schema. (src: architect.md#2)
- **Multi-tenant model decided Day 1 (architect): shared schema + tenant_id + RLS — KEYSTONE for this profile. Retrofit is a rewrite. (src: architect.md#3)**
- Repository pattern wraps every database table (architect): centralizes the tenant predicate and RLS context-set; routes never hold raw SQL. (src: architect.md#4)
- Hexagonal layout (architect): domain core depends on no infrastructure; lets you swap auth/payments/email vendors without touching domain logic. (src: architect.md#5)
- Configuration via env vars validated at startup (architect): per-tenant feature flags compose on top; bad envs must crash boot, not corrupt tenant state. (src: architect.md#6)
- Pure-core / impure-shell with Clock + Random injected (architect): trial-expiry, billing windows, retry jitter — all need deterministic test paths. (src: architect.md#7)
- Idempotency-Key as architectural commitment (architect): billing webhooks, plan upgrades, integration syncs — all retry-safe by contract; 8-128 chars, SHA-256 body-hash, 24h TTL. (src: architect.md#8)
- API versioning Day 1 (architect): customer integrations need a deprecation policy with Sunset headers from the start. (src: architect.md#9)
- Backward-compatibility contract (architect): additive-only within a version; oasdiff in CI prevents accidental breaking changes. (src: architect.md#10)
- Bounded contexts mapped before code (architect): billing, identity, workspace, integrations are distinct contexts that diverge fast. (src: architect.md#11)
- Sync vs async boundary with queue at every external side effect (architect): email sends, webhook deliveries, third-party syncs go through a durable queue. (src: architect.md#12)
- Transactional outbox (architect): domain events written in same DB tx as state changes — billing-state and event-stream cannot diverge. (src: architect.md#13)
- Vendor-agnostic adapter for object storage (architect): region-bound buckets per residency requirement. (src: architect.md#14)
- No shared database between bounded contexts (architect): billing schema isolated from product schema. (src: architect.md#15)
- API style decided per surface (architect): customer-facing API is REST; internal RPC may be gRPC. (src: architect.md#16)
- Read/write separation marker on every repository method (architect): prerequisite for replica routing and read-after-write tokens. (src: architect.md#17)
- Caching at repository boundary with TTL + invalidation per entity (architect): tenant-scoped cache keys preserve isolation. (src: architect.md#18)
- **Region-aware data model: every tenant row carries region_id (architect): GDPR data residency for EU customers; even single-region day-1 needs the column. (src: architect.md#19)**
- Domain error taxonomy: typed errors at boundaries (architect): routes map domain errors to RFC 9457 problem-details. (src: architect.md#20)
- Bulkhead pattern: per-dependency pools (architect): Stripe/SendGrid/Slack outage doesn't take the whole API down. (src: architect.md#21)
- Circuit breaker on every outbound call with explicit fail-mode (architect): per-dependency declaration. (src: architect.md#22)
- Build-vs-buy: authentication is bought (architect): Auth0, Clerk, WorkOS — wrapped behind Identity port. (src: architect.md#23)
- Build-vs-buy: payments are bought (architect): Stripe / Adyen / Braintree — your data model holds only references; PCI scope minimization. (src: architect.md#24)
- Build-vs-buy: email/SMS/push behind a single Notifier port (architect): SendGrid bounce/complaint webhooks plug into the same port. (src: architect.md#25)
- Job queue contract: durable, idempotent, observable, DLQ (architect): all async work uses a uniform contract. (src: architect.md#26)
- Schema-defined contracts at every boundary (architect): Zod / OpenAPI; bidirectional conformance test possible. (src: architect.md#27)
- ADR discipline (architect): SOC 2 evidence asks "why did you choose X" — ADR is the answer. (src: architect.md#28)
- Configuration tier: env vs feature flags vs code (architect): per-tenant flags need a runtime audited tier. (src: architect.md#29)
- Kill-switch / runtime feature-flag commitment (architect): every state-changing user-visible feature ships behind a flag with %-rollout and instant 0% kill. Knight Capital lesson. (src: architect.md#39)
- Workflow / saga engine (architect, Conditional): triggers when subscription provisioning, GDPR delete pipeline, complex onboarding becomes multi-step transactional. (src: architect.md#30)
- Multi-region active-active deployment (architect, Conditional): triggers on enterprise SLA + EU data sovereignty mandate. Active-passive is the cheaper default. (src: architect.md#32)

### Backend (33 active for B2B SaaS)

- Idempotency-Key middleware on every state-changing route (backend): 24h TTL, SHA-256 body hash, 8-128 char key — aligned with architect#8 contract. (src: backend.md#1)
- Schema validation at boundary, reject unknown fields (backend): mass-assignment defense starts here. (src: backend.md#2)
- Per-call timeout on every outbound call (backend): default Node fetch has none; bare fetch is the LLM default. (src: backend.md#3)
- Retries with capped exponential backoff and full jitter (backend): Stripe/SendGrid retries respect this; in-house defaults to await sleep(1000); retry(). (src: backend.md#4)
- Cursor-based pagination as default (backend): OFFSET 50000 is the LLM default; cursor pagination is "Senior Postgres" content. (src: backend.md#5)
- Hard cap on page size and result-set size (backend): tenant export endpoints especially are DoS surface. (src: backend.md#6)
- Filter, sort, projection allowlist enforced server-side (backend): prevents BOLA-via-filter and unindexed sort attacks. (src: backend.md#7)
- Consistent response envelope on every route (backend): stable shape with meta for trace + pagination cursors. (src: backend.md#8)
- RFC 9457 Problem Details for every error response (backend): integrating customers need the standard. (src: backend.md#9)
- Strict 4xx vs 5xx discipline (backend): 200-with-success:false poisons your SLO calculations. (src: backend.md#10)
- Rate limiting at the API edge with token bucket + standard headers (backend): per-tenant limits prevent one customer's bug from starving others. (src: backend.md#11)
- **Webhook receivers: HMAC + 300s replay window + idempotent + fast 2xx (backend): Stripe/Slack/Linear/GitHub all push events. (src: backend.md#12)**
- Inline-vs-async work threshold (backend): anything past the request budget goes to the queue. (src: backend.md#13)
- Optimistic locking with version columns (backend): two admins editing the same workspace settings — last-write-wins corrupts. (src: backend.md#14)
- URL-prefix versioning + Deprecation/Sunset headers (backend): customer SDKs read the headers and warn maintainers. (src: backend.md#15)
- Request-ID / Trace-ID propagation via W3C Trace-Context (backend): customer reports issue, you find the trace immediately. (src: backend.md#16)
- Graceful shutdown on SIGTERM with in-flight drain (backend): 30s terminationGracePeriodSeconds floor — in-flight billing requests must finish. (src: backend.md#17)
- Liveness vs readiness probes with distinct semantics (backend): single /health endpoint cascades into mass restarts on DB blip. (src: backend.md#18)
- Per-vendor adapter with explicit retry policy (backend): Stripe vs Slack vs SendGrid have different idempotency semantics and rate-limit headers. (src: backend.md#19)
- Bulk operations: 207-style partial-success (backend): bulk import / bulk webhook delivery needs per-item status. (src: backend.md#20)
- N+1 prevention via DataLoader batching (backend): list endpoints serializing nested entities are the #1 latency offender. (src: backend.md#21)
- Pre-signed URL uploads to object storage (backend): file uploads never touch the API process. (src: backend.md#22)
- Body size limits per route (backend): default 1mb is treated as adequate; per-route caps prevent DoS. (src: backend.md#23)
- Request-deadline propagation via AbortSignal (backend): when the client disconnects, the DB query stops too. (src: backend.md#24)
- Content-Type / Accept enforcement (backend): CSRF posture and sniffing defenses. (src: backend.md#25)
- Retry budgets: cap concurrent retries per dependency (backend): prevents retry-amplification cascade. (src: backend.md#26)
- Slow-client / connection-level limits (backend): Slowloris defense. (src: backend.md#27)
- ReDoS / catastrophic-backtracking protection on user-input regex (backend): RE2 or equivalent. (src: backend.md#38)
- **Tenant-scoped cache keys (backend): cache leakage between tenants is a P0 data-confidentiality bug. (src: backend.md#39)**
- Circuit breaker on external dependencies (backend, Conditional → always fires): billing, email, OAuth, integrations. (src: backend.md#28)
- Outbound webhook delivery system (backend, Conditional → almost always for B2B): Slack/Linear/Webhook integrations are table stakes; signed deliveries with retries + DLQ. (src: backend.md#30)
- Cache-Control + ETag for read-heavy idempotent endpoints (backend, Conditional): triggers for embed/share links and read-heavy dashboards. (src: backend.md#33)
- Read-after-write consistency token / LSN-pinned reads (backend, Conditional): fires when read replicas in use; prevents "I just saved this and it's gone" reports. (src: backend.md#40)

### Database (37 active for B2B SaaS)

- Time-Ordered UUID v7 Primary Keys (database): aligned with architect#2. (src: database.md#1)
- TIMESTAMPTZ for all timestamps, UTC at rest (database): multi-region tenants in different timezones; UTC at rest, IANA at presentation. (src: database.md#2)
- Audit columns: created_at, updated_at, created_by, updated_by (database): SOC 2 evidence + customer support. (src: database.md#3)
- Soft Delete with deleted_at and Partial Indexes (database): "Restore from trash" UX; partial indexes prevent the soft-delete query bloat trap. (src: database.md#4)
- Forward-Only Migrations with Expand/Contract (database): zero-downtime deploys require this. (src: database.md#5)
- Zero-Downtime ALTER: forbidden patterns and replacements (database): ADD COLUMN NOT NULL DEFAULT rewrites the table on PG <11. (src: database.md#6)
- CREATE INDEX CONCURRENTLY for All Production Indexes (database): standard CREATE INDEX takes ACCESS EXCLUSIVE lock — outage. (src: database.md#7)
- Foreign Keys with Explicit ON DELETE Behavior (database): CASCADE vs RESTRICT vs SET NULL — wrong choice = silent data loss or FK violation cascade. (src: database.md#8)
- **Multi-Tenancy: Row-Level tenant_id on Day 1 (database): the schema half of architect#3 / RLS#10. (src: database.md#9)**
- **Postgres Row-Level Security (RLS) Policies (database): canonical owner of tenant isolation; defense in depth + scoped helper. (src: database.md#10)**
- Connection Pooling via PgBouncer in Transaction Mode (database): Node + Postgres without PgBouncer caps you below 200 connections. (src: database.md#11)
- Default Isolation READ COMMITTED, SERIALIZABLE for Invariants (database): billing invariants need SERIALIZABLE with retry-on-40001. (src: database.md#12)
- Statement and Idle-in-Transaction Timeouts (database): long transactions block autovacuum and trigger XID-wraparound risk. (src: database.md#13)
- JSONB Discipline (database): tenant settings = JSONB with GIN; tenant business data = normalized. (src: database.md#14)
- Generated Columns for Derived Values (database): search columns, denormalized fields — STORED IMMUTABLE expressions. (src: database.md#15)
- Keyset (Cursor) Pagination, Never OFFSET (database): aligned with backend#5. (src: database.md#16)
- pg_stat_statements + EXPLAIN (ANALYZE, BUFFERS) Habit (database): required for finding the next N+1 / sequential-scan offender. (src: database.md#17)
- N+1 Prevention at the Query Layer (database): composite indexes + batch primitives. (src: database.md#18)
- Choose the Shard Key on Day 1, Even on a Single Shard (database): tenant_id is almost always the right key. (src: database.md#19)
- Read Replicas with Lag-Aware Routing + Read-After-Write Sentinels (database): mid-scale 10k–100k DAU needs at least one read replica. (src: database.md#20)
- Backup Strategy with verified restore (database): GitLab 2017 lesson. (src: database.md#21)
- Point-in-Time Recovery via WAL Archiving with RPO Targets (database): customer-data corruption needs PITR. (src: database.md#22)
- Database-Level Constraints over Application Validation (database): schema is the last line of defense. (src: database.md#23)
- Idempotent INSERTs via ON CONFLICT and Unique Constraints (database): webhook receiver writes use ON CONFLICT DO NOTHING. (src: database.md#24)
- Hot-Row Avoidance: Bucketed Counters (database): per-tenant counters become hot rows fast. (src: database.md#25)
- GDPR Hard-Delete Pipeline Separate from Soft Delete (database): GDPR Article 17 — hard delete must traverse soft-deleted rows too. (src: database.md#26)
- Native Partitioning + BRIN Indexes for Time-Series (database): audit-event tables, usage-event tables grow forever — partition Day 1. (src: database.md#27)
- Materialized Views with Explicit Refresh Strategy (database): per-tenant usage, plan-limit dashboards need MVs. (src: database.md#28)
- Index Hygiene: unused, bloat, REINDEX CONCURRENTLY (database): pg_stat_user_indexes audit catches dead indexes. (src: database.md#29)
- Schema Evolution Rules (database): deprecation window, dual-write, versioned compatibility. (src: database.md#30)
- Per-Statement lock_timeout and Migration-Tool Lock Discipline (database): GitHub 2018 lesson. (src: database.md#31)
- Transaction-ID Wraparound Monitoring + Pre-Emptive Vacuum-Freeze (database): Sentry 2015 / Mailchimp 2019 — silent ticking-bomb. (src: database.md#32)
- Backup Encryption-Key Custody Separation (Cross-Account / Cross-KMS) (database): Code Spaces 2014 lesson. (src: database.md#33)
- Autovacuum Tuning (database, Conditional): typically fires for usage-event and audit tables. (src: database.md#C5)
- pg_partman Automation for Time-Range Partitioned Tables (database, Conditional): manual partition management is operational debt. (src: database.md#C6)
- Break-Glass Database Access Procedure (database, Conditional): SOC 2 audit evidence requires approval + audit trail. (src: database.md#C7)

### Security (44 active for B2B SaaS — almost all)

- Argon2id password hashing with ASVS V2.4 parameters (security): bcrypt acceptable but Argon2id is current. (src: security.md#1)
- OAuth 2.1 with PKCE on every authorization-code flow (security): customer SSO (Google, Microsoft, Okta) all flow through this. (src: security.md#2)
- Session cookie attributes: HttpOnly, Secure, SameSite, host-only (security). (src: security.md#3)
- **Login rate limiting per-IP and per-account with non-DoS lockout (security): Snowflake 2024 / Twilio Authy 2024 — credential stuffing #1 B2B attack vector. (src: security.md#4)**
- Server-side authorization on every protected request (security): frontend route-guards are not authorization. (src: security.md#5)
- Object-level authorization (BOLA / IDOR prevention) (security): /api/workspaces/123 must check the caller's membership. (src: security.md#6)
- Function-level authorization at the route layer (security): admin endpoints must check role, not just authentication. (src: security.md#7)
- Multi-tenant isolation server-side: RLS + scoped helper, defense in depth (security). (src: security.md#8)
- Schema-based input validation at the trust boundary (security): aligned with backend#2. (src: security.md#9)
- Parameterized queries / ORM-managed SQL (security): MOVEit 2023 lesson. (src: security.md#10)
- OS command-injection prevention: execFile, never exec (security). (src: security.md#11)
- SSRF prevention: deny private IPs, IMDSv2, allowlist destinations (security): Capital One 2019; webhook URL inputs especially. (src: security.md#12)
- XSS prevention: context-aware encoding + CSP (security): customer-content rendering surfaces. (src: security.md#13)
- Mass assignment / over-posting prevention (security): isAdmin gets escalated. (src: security.md#14)
- TLS 1.3 minimum, HSTS preload, modern cipher suites (security). (src: security.md#15)
- JWT pitfalls: alg allowlist, aud/iss enforcement (security): real CVEs in customer SSO integrations. (src: security.md#16)
- CSPRNG for all security tokens (security). (src: security.md#17)
- Password reset tokens: single-use, short-lived, hashed at rest (security). (src: security.md#18)
- No secrets in repo: gitleaks pre-commit + GitHub push protection (security): 90-day rotation cadence. (src: security.md#19)
- Secrets loaded from secret manager at runtime (security): aligned with devops#24. (src: security.md#20)
- Security headers: Helmet + Permissions-Policy / COOP / COEP (security): Spectre-class side-channel defenses for cross-tenant browser contexts. (src: security.md#21)
- CORS allowlist with explicit origins; never `*` with credentials (security): customer integrations request origin allowlist. (src: security.md#22)
- File upload validation: magic-byte, size limit, isolated storage (security). (src: security.md#23)
- Image processing via library bindings (sharp/libvips); never shell to ImageMagick (security): ImageTragick 2016. (src: security.md#24)
- Structured logging with PII/secret redaction at the logger layer (security). (src: security.md#25)
- Generic 500 to client, full trace server-side (security). (src: security.md#26)
- Append-only audit log for security events (security): SOC 2 evidence + incident forensics. (src: security.md#27)
- API rate limiting per identity (security): per-identity, not just per-IP. (src: security.md#28)
- Webhook signature verification (HMAC-SHA-256, 300s tolerance, constant-time) (security): canonical owner of webhook crypto. (src: security.md#29)
- Dependency vulnerability scanning in CI with severity gate (security): HIGH+CRITICAL with available fix BLOCKS merge. (src: security.md#30)
- Lockfile discipline and reproducible installs (security): SolarWinds 2020 + npm event-stream 2018 lessons. (src: security.md#31)
- Data classification at the schema level: PII / sensitive / public tags (security): GDPR + SOC 2. (src: security.md#32)
- Encryption at rest for sensitive data (AES-256-GCM via cloud KMS) (security): GDPR Article 32. (src: security.md#33)
- MFA support: TOTP minimum, recovery codes, step-up for admin (security): admin step-up auth is enterprise table-stakes. (src: security.md#34)
- Compromised-password check on register/reset (HIBP k-anonymity) (security). (src: security.md#46)
- HTTP request smuggling, host-header, cache-key hardening (security). (src: security.md#48)
- DMARC + SPF + DKIM email authentication (security): transactional email deliverability + spoofing defense. (src: security.md#50)
- Subresource Integrity (SRI) for third-party scripts and stylesheets (security): Polyfill.io 2024 + British Airways 2018. (src: security.md#51)
- Test-data PII hygiene (security): aligned with qa#40 + devops#42. (src: security.md#52)
- WebAuthn / passkeys for high-value accounts (security, Conditional): triggers for admin accounts on enterprise plans. (src: security.md#38)
- GDPR data export and deletion endpoints (security, Conditional → almost always): EU residency or any customer facing GDPR. (src: security.md#40)
- Cookie consent and pre-consent tracking blocking (security, Conditional → fires for any web frontend serving EU). (src: security.md#41)
- CSRF protection for cookie-authenticated endpoints (security, Conditional → fires for dashboard cookie sessions): SameSite necessary but not sufficient. (src: security.md#47)

### DevOps / Platform (49 active for B2B SaaS)

- Branch protection on default branch (devops). (src: devops.md#1)
- Trunk-based development with short-lived branches + merge queue (devops): DORA evidence. (src: devops.md#2)
- Conventional Commits with automated SemVer + changelog (devops): customer-facing deprecation notes need a changelog. (src: devops.md#3)
- CI on every PR + push to default (devops). (src: devops.md#4)
- CI cache: deps, build artefacts, Docker layers (devops): required for the qa#4 ≤10 min PR feedback budget. (src: devops.md#5)
- Reproducible builds (devops): SLSA evidence baseline. (src: devops.md#6)
- OIDC / Workload Identity for CI cloud authentication (devops): CircleCI 2023 lesson. (src: devops.md#7)
- Multi-stage Dockerfile with minimal runtime base + non-root user (devops). (src: devops.md#8)
- Build-once, deploy-many (devops): 12-factor §V; no per-env builds. (src: devops.md#9)
- Image vulnerability scan in CI with severity-gated blocking (devops). (src: devops.md#10)
- Image signing with Sigstore/cosign (devops): SolarWinds 2020. (src: devops.md#11)
- Read-only root filesystem and dropped Linux capabilities at runtime (devops). (src: devops.md#12)
- Resource requests and limits set on every workload (devops): CFS-throttling and OOM-kill are silent killers. (src: devops.md#13)
- Distinct liveness, readiness, startup probes — correctly tuned (devops). (src: devops.md#14)
- Graceful shutdown: terminationGracePeriodSeconds 30s, preStop sleep 5s (devops). (src: devops.md#15)
- PodDisruptionBudget on every replicated workload (devops). (src: devops.md#16)
- Zero-downtime rolling deploy with health-gate (devops). (src: devops.md#17)
- Tested rollback under 60 seconds (devops): quarterly drill. (src: devops.md#18)
- Database migrations decoupled from app deploy (devops): expand/contract; migration as separate Job. (src: devops.md#19)
- Dev/Staging/Prod environment parity from same image (devops): 12-factor §X. (src: devops.md#20)
- All infrastructure in Terraform/OpenTofu/Pulumi (devops): AWS S3 2017 lesson. (src: devops.md#21)
- Remote Terraform state with locking and encryption (devops). (src: devops.md#22)
- Terraform plan as required PR check (devops): apply only via merge from default branch. (src: devops.md#23)
- **Cloud secret manager at runtime; never bake into images, env files, CI logs (devops): 90-day rotation. (src: devops.md#24)**
- Automated, encrypted, off-region database backups with documented RPO/RTO (devops). (src: devops.md#25)
- Quarterly backup-restore drills (devops): backup that has never been restored has unknown RPO. (src: devops.md#26)
- Private subnets for compute, public only for ingress, explicit egress controls (devops). (src: devops.md#27)
- TLS termination at edge with automated certificate renewal (devops). (src: devops.md#28)
- Domain registry-lock, low TTL on changing records, MFA on registrar (devops): Marketo 2017 / HBO Max 2020. (src: devops.md#29)
- WAF + provider-managed DDoS in front of all public endpoints (devops): Cloudflare / AWS Shield / Google Cloud Armor. (src: devops.md#30)
- Dependency vulnerability scanning + automated update PRs (devops). (src: devops.md#31)
- SBOM generated and attached on every release (devops): SLSA + SOC 2 supply-chain control. (src: devops.md#32)
- 12-factor configuration: env vars only, validated at startup (devops). (src: devops.md#33)
- Cost alerts, budget guardrails, resource-tagging policy (devops). (src: devops.md#34)
- Separate cloud accounts per environment (devops): blast radius isolation. (src: devops.md#35)
- VPC Flow Logs, CloudTrail, structured-log aggregation (devops): SOC 2 + incident forensics. (src: devops.md#36)
- No `:latest` tag in production deployments; pin by digest (devops). (src: devops.md#37)
- Feature-flag rollout mechanics: %-bucketing, tenant overrides, instant kill, expiry CI gate (devops): aligned with architect#39. (src: devops.md#49)
- DSN / connection-string hygiene: build-time vs run-time secrets never conflated (devops): Toyota 2023. (src: devops.md#50)
- Pinned third-party GitHub Actions (SHA-pinning, allowlisted publishers) (devops): tj-actions 2025 lesson. (src: devops.md#51)
- Domain registrar lock + auto-renewal + TLS auto-renewal monitoring (devops). (src: devops.md#52)
- Out-of-band status page on a different provider, region, and DNS (devops). (src: devops.md#53)
- Pod anti-affinity / topology-spread for replicated workloads (devops, Conditional → fires for mid-scale B2B). (src: devops.md#38)
- Canary releases with automated rollback signal (devops, Conditional → fires for mid-scale B2B). (src: devops.md#39)
- Multi-region active-passive failover infrastructure (devops, Conditional → fires when 99.95%+ customer SLA signed; RPO ≤ 5min, RTO ≤ 30min). (src: devops.md#40)
- Drift detection: scheduled terraform plan against prod state (devops, Conditional → fires once ≥2 engineers have prod access). (src: devops.md#41)
- Anonymized prod-shape staging data refresh (devops, Conditional → typically fires for B2B with diverse customer schemas). (src: devops.md#42)
- Off-cloud backup copy (devops, Conditional → fires for SOC 2 / enterprise contracts): Code Spaces 2014. (src: devops.md#43)
- Ephemeral preview environments per PR (devops, Conditional → fires for ≥3-engineer teams). (src: devops.md#44)

### Site Reliability (44 active for B2B SaaS)

- SLIs as ratios over valid events per critical user journey (sre): login success, dashboard load, save success — not pod-uptime. (src: sre.md#1)
- SLO targets grounded in user expectation (sre): 99.99% costs 10x more than 99.9% with often no user benefit. (src: sre.md#2)
- Error-budget policy with codified freeze rules (sre). (src: sre.md#3)
- Multi-window multi-burn-rate alerts on every SLO (sre). (src: sre.md#4)
- SLO catalog with named owners and quarterly review cadence (sre). (src: sre.md#5)
- Structured single-line JSON logs (sre). (src: sre.md#6)
- Log-level policy with disciplined semantics (sre). (src: sre.md#7)
- Trace-ID and span-ID injected into every log line (sre). (src: sre.md#8)
- Tenant-ID + user-ID in business logs with codified PII redaction (sre). (src: sre.md#9)
- RED metrics for every service (sre). (src: sre.md#10)
- USE metrics for every resource (sre). (src: sre.md#11)
- Histograms for latency, never averages (sre): users live in the tail. (src: sre.md#12)
- Cardinality budget per metric (sre): tenant_id often blows the budget too — bucket carefully. (src: sre.md#13)
- Business metrics + anomaly detection (sre): sign-up rate / activation rate / payment rate. (src: sre.md#14)
- OpenTelemetry instrumentation (sre). (src: sre.md#15)
- W3C Trace Context propagation across HTTP and queue boundaries (sre). (src: sre.md#16)
- Symptom-based alerts (user impact), not cause-based (CPU/memory) (sre). (src: sre.md#17)
- Every alert has a runbook URL annotation (sre). (src: sre.md#18)
- Severity tiers with response-time SLAs (sre). (src: sre.md#19)
- Quarterly alert review to kill noisy alerts (sre). (src: sre.md#20)
- No-action no-alert: informational signals on dashboards (sre). (src: sre.md#21)
- Incident command structure (IC / Comms / Ops) (sre): Roblox 2021. (src: sre.md#22)
- Status page automation tied to alert state (sre). (src: sre.md#23)
- Blameless postmortem with action-item tracker (sre). (src: sre.md#24)
- TTD / TTM / TTR metrics per incident (sre). (src: sre.md#25)
- Liveness vs readiness probe separation (sre). (src: sre.md#26)
- Health-check handler timeout strictly less than orchestrator probe timeout (sre): liveness <2s, orchestrator timeout ≥3s. (src: sre.md#27)
- One dashboard per critical user journey (sre). (src: sre.md#28)
- SLO dashboard with error-budget burn front-and-center (sre). (src: sre.md#29)
- Load test against realistic traffic profile before launch (sre). (src: sre.md#30)
- Runbook validated by someone other than the author (sre). (src: sre.md#31)
- External multi-region synthetic probes for top user journeys (sre): catches DNS/CDN/edge issues internal monitoring misses. (src: sre.md#32)
- Centralized error aggregator with release + trace context (sre). (src: sre.md#33)
- Log retention with PII expiration policy (sre): GDPR Art. 5 storage limitation. (src: sre.md#34)
- Region-staggered config and control-plane rollout (sre): Datadog 2023. (src: sre.md#47)
- Deterministic log sampling for high-volume paths (sre, Conditional → fires at mid-scale). (src: sre.md#35)
- Tail-based trace sampling with error-priority retention (sre, Conditional → fires at mid-scale). (src: sre.md#36)
- Quarterly DR drill against actual backup restore (sre, Conditional → fires immediately for B2B SaaS with compliance program). (src: sre.md#38)
- Cost anomaly alerts on cloud spend (sre, Conditional → fires for any production B2B SaaS). (src: sre.md#39)
- Real-User Monitoring (RUM) for web frontends (sre, Conditional → fires for B2B SaaS with rich web UI). (src: sre.md#40)
- Source maps uploaded for symbolicated client errors (sre, Conditional → fires once Sentry covers frontend). (src: sre.md#41)
- Quarterly capacity planning beyond reactive autoscaling (sre, Conditional → fires at mid-scale). (src: sre.md#42)
- Observability stack independence from observed system (sre, Conditional → fires when observability uses same dependencies as the app): Roblox 2021. (src: sre.md#46)
- Continuous synthetic load in production (sre, Conditional → fires for low-traffic critical paths like admin/billing). (src: sre.md#37)

### Quality / Testing (37 active for B2B SaaS)

- Test pyramid baseline ~70/20/10 with per-layer budgets (qa). (src: qa.md#1)
- Tests live in same PR as code (qa). (src: qa.md#2)
- Author owns the test failure (qa): no central QA team queue. (src: qa.md#3)
- PR feedback budget: unit + integration ≤10 min (qa). (src: qa.md#4)
- Flake budget: tracked, retry-once, quarantine-with-SLA (qa). (src: qa.md#5)
- Branch coverage gate ≥70%, fail-on-decline (qa). (src: qa.md#6)
- AAA structure with one behavioral concept per test (qa). (src: qa.md#7)
- Test through public API; never test private methods (qa). (src: qa.md#8)
- Test data builders / factories (qa). (src: qa.md#9)
- Mock cascade is a design smell — refactor the system (qa): ≤3 mocks rule. (src: qa.md#10)
- Integration tests against real Postgres via Testcontainers (qa). (src: qa.md#11)
- Integration tests hit real HTTP server via supertest (qa). (src: qa.md#12)
- Per-test database isolation (qa): transaction-rollback or table-truncate; shuffle order. (src: qa.md#13)
- Validate request/response payloads against same schema production uses (qa). (src: qa.md#14)
- Test transaction semantics (isolation level, deadlock retry, idempotency replay) (qa): SERIALIZABLE retry test catches B2B billing-invariant bugs. (src: qa.md#15)
- E2E with Playwright web-first assertions; never sleep (qa). (src: qa.md#16)
- Page Object Model for E2E maintainability (qa). (src: qa.md#17)
- Critical-journey E2E allowlist (qa): 5–15 journeys total. (src: qa.md#18)
- E2E runs against staging-like environment, not localhost (qa). (src: qa.md#19)
- Deterministic seed data per test suite (qa). (src: qa.md#20)
- Inject the clock; never read Date.now() directly (qa). (src: qa.md#21)
- Seedable RNG; never call Math.random() (qa). (src: qa.md#22)
- Documentation and example code blocks must run as tests in CI (qa). (src: qa.md#23)
- SAST runs in PR pipeline (qa): Semgrep p/security-audit + custom rules. (src: qa.md#24)
- Dependency vulnerability scanning blocks merge (qa). (src: qa.md#25)
- Secret scanning runs pre-commit and in CI (qa). (src: qa.md#26)
- Accessibility assertions in component + E2E tests via axe-core (qa). (src: qa.md#27)
- OpenAPI/JSON-Schema as source of truth (bidirectional conformance tests) (qa). (src: qa.md#28)
- Test-data PII hygiene enforcement (qa). (src: qa.md#40)
- Anonymization pipeline before any production data enters non-prod (qa, Conditional → fires for B2B with diverse customer schemas). (src: qa.md#29)
- Backward-compatibility test for every public-API schema change (qa, Conditional → fires immediately for B2B SaaS): oasdiff gate. (src: qa.md#30)
- Visual regression testing for brand-critical UI surfaces (qa, Conditional → fires for design-led B2B SaaS). (src: qa.md#31)
- Load testing pre-launch + smoke load on every release (qa, Conditional → fires immediately for B2B SaaS with mid-scale). (src: qa.md#32)
- DAST baseline scan against staging (OWASP ZAP) on every release candidate (qa, Conditional → fires for SOC 2 B2B SaaS). (src: qa.md#33)
- Consumer-driven contract tests (qa, Conditional → fires when team splits monolith or has separate frontend). (src: qa.md#34)
- Synthetic monitors as continuous test layer in production (qa, Conditional → fires for admin/billing flows). (src: qa.md#35)
- Keyboard navigation and screen-reader audit (qa, Conditional → fires for enterprise contracts requiring WCAG). (src: qa.md#36)

## Profile-specific anti-patterns to refuse

- Adding `tenant_id` "later" — KEYSTONE violation; multi-tenant retrofit is a rewrite.
- Cache key without `tenant_id` prefix — silent cross-tenant data leak (P0 GDPR).
- `region_id` deferred to "when we go international" — backfilling PII rows is a months-long project.
- Stripe webhook handler without HMAC verification or without idempotency on event ID.
- Single `/health` endpoint that hits the DB — cascades into mass restarts on a DB blip.
- `ALTER TABLE ... ADD COLUMN NOT NULL DEFAULT` — rewrites whole table on PG <11; use expand/contract.
- Migration in deploy step instead of decoupled Job before deploy.
- `.env` file in production deployment — secret manager at runtime is the contract.
- Third-party GitHub Actions pinned by tag (`@v3`, `@main`) — must SHA-pin (tj-actions 2025).
- Status page on the same infra as the app — useless during the outage that matters.

## Profile NOT-triggered items (skip — not applicable for standard mid-scale B2B SaaS)

- security#35 NoSQL injection — default Postgres stack does not trigger.
- security#49 Prompt injection / LLM I/O — only fires if product surfaces LLM features (use ai-wrapper profile).
- devops#45 License scanning for proprietary distribution — pure SaaS does not ship binaries.
- security#44 HSM-backed key custody / FIPS 140-3 — only fires for FedRAMP / regulated-industry contracts.
- security#45 BYOK / customer-managed keys — only fires for enterprise contracts requiring it.
- architect#35 Event sourcing — V2 complexity; security#27 audit log covers compliance need.

<!-- AIDER CONVENTIONS-b2b-saas-web.md COMPLETE -->

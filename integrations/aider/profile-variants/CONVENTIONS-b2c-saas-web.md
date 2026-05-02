# CONVENTIONS — vibecodingisold for B2C SaaS (Web, High-DAU Consumer)

Apply vibecodingisold senior-engineering Mandatory Items to all code and plans in this repo. This is a B2C SaaS profile: consumer-facing web application with a large user base (often hundreds of thousands to millions), low ARPU (free tier or $5–$30/month), single-tenant-per-account, marketing-site CDN concerns, and high abuse surface (signup spam, credential stuffing, scraping). Examples: Spotify, Duolingo, Strava (consumer), Headspace, Notion (free tier), Figma (free tier), Substack readers.

Before drafting any change, list which Mandatory items below apply and confirm each will be honored. If an item does not apply, state explicitly why. Do not silently skip.

**Profile keystones:** Pwned-password check (HIBP) is the highest-leverage anti-fraud control for consumer signup. Per-IP and per-account rate limiting on /login. WAF + DDoS in front of signup/login endpoints. RUM is Mandatory because user-perceived latency converts directly to retention. Cost-anomaly alerts catch viral-spike runaway.

**Highest-leverage items:** security#46 (HIBP pwned-password) → security#4 (login rate limiting) → backend#11+28 (rate limiting per identity) → devops#30 (WAF + DDoS) → sre#40 (RUM).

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
| 9 | Active-passive RPO/RTO floor | RPO <= 5 min, RTO <= 30 min |

## Mandatory items

### Architecture (B2C focus — single-tenant identity simpler than B2B)

- Stateless service tier (architect): handlers replayable on any instance. (src: architect.md#1)
- UUID v7 primary keys (architect): high write rate from many users. (src: architect.md#2)
- Repository pattern wraps every database table (architect). (src: architect.md#4)
- Hexagonal layout (architect): domain core depends on no infrastructure. (src: architect.md#5)
- Configuration via env vars validated at startup (architect). (src: architect.md#6)
- Pure-core / impure-shell with Clock + Random injected (architect). (src: architect.md#7)
- Idempotency-Key as architectural commitment (architect): payment retries, signup retries — all retry-safe. (src: architect.md#8)
- API versioning Day 1 (architect): mobile companion clients cannot be force-updated. (src: architect.md#9)
- Sync vs async boundary with queue (architect): email, push notifications, webhook delivery. (src: architect.md#12)
- Transactional outbox (architect): subscription events cannot diverge from billing state. (src: architect.md#13)
- Vendor-agnostic adapter for object storage (architect): user-generated content. (src: architect.md#14)
- Bulkhead + circuit breaker on every outbound call (architect): SendGrid / Stripe / Apple-IAP / Google-Play outage doesn't take the whole API down. (src: architect.md#21+22)
- Build-vs-buy: auth bought (architect): Auth0 / Clerk / Cognito for B2C scale. (src: architect.md#23)
- Build-vs-buy: payments bought (architect): Stripe + Apple/Google billing for mobile companion. (src: architect.md#24)
- Build-vs-buy: notifications bought (architect): SES/Postmark/Twilio behind Notifier port; consumer-scale email needs proper deliverability. (src: architect.md#25)
- Job queue contract: durable, idempotent, observable, DLQ (architect). (src: architect.md#26)
- Schema-defined contracts at every boundary (architect). (src: architect.md#27)
- Kill-switch / runtime feature-flag commitment (architect): A/B tests + viral feature rollouts; Knight Capital lesson. (src: architect.md#39)

### Backend (B2C — abuse defense and bot mitigation higher emphasis)

- Idempotency-Key middleware on every state-changing route (backend). (src: backend.md#1)
- Schema validation at boundary, reject unknown fields (backend). (src: backend.md#2)
- Per-call timeout on every outbound call (backend). (src: backend.md#3)
- Retries with capped exponential backoff and full jitter (backend). (src: backend.md#4)
- Cursor-based pagination as default (backend): consumer feeds especially. (src: backend.md#5)
- **Hard cap on page size and result-set size (backend): scrape-defense surface for B2C. (src: backend.md#6)**
- Filter, sort, projection allowlist enforced server-side (backend): scraping prevention. (src: backend.md#7)
- Consistent response envelope on every route (backend). (src: backend.md#8)
- RFC 9457 Problem Details for every error response (backend). (src: backend.md#9)
- Strict 4xx vs 5xx discipline (backend). (src: backend.md#10)
- **Rate limiting at the API edge: token bucket per identity + per-IP for anonymous (backend): keystone B2C defense. (src: backend.md#11)**
- Webhook receivers: HMAC + 300s + idempotent + fast 2xx (backend): Stripe Connect, Apple receipt validation. (src: backend.md#12)
- Inline-vs-async work threshold (backend). (src: backend.md#13)
- URL-prefix versioning + Deprecation/Sunset headers (backend): if mobile companion exists. (src: backend.md#15)
- Request-ID / Trace-ID propagation via W3C Trace-Context (backend). (src: backend.md#16)
- Graceful shutdown on SIGTERM (backend). (src: backend.md#17)
- Liveness vs readiness probes with distinct semantics (backend). (src: backend.md#18)
- Per-vendor adapter with explicit retry policy (backend). (src: backend.md#19)
- N+1 prevention via DataLoader batching (backend). (src: backend.md#21)
- Pre-signed URL uploads to object storage (backend): user avatars, UGC. (src: backend.md#22)
- Body size limits per route (backend). (src: backend.md#23)
- Request-deadline propagation via AbortSignal (backend). (src: backend.md#24)
- Content-Type / Accept enforcement (backend). (src: backend.md#25)
- Retry budgets (backend). (src: backend.md#26)
- **Slow-client / connection-level limits (backend): Slowloris + abuse defense, higher emphasis for public-facing B2C. (src: backend.md#27)**
- ReDoS / catastrophic-backtracking protection (backend). (src: backend.md#38)
- Tenant-scoped cache keys (backend): even single-tenant-per-account model needs user-scoped cache to prevent cross-account leakage. (src: backend.md#39)
- Circuit breaker on external dependencies (backend). (src: backend.md#28)
- Cache-Control + ETag for read-heavy idempotent endpoints (backend, Conditional → fires for B2C with public/feed endpoints). (src: backend.md#33)
- Long-running async pattern: 202 Accepted + status endpoint (backend, Conditional → fires for export/transcode/AI). (src: backend.md#31)

### Database (B2C — high write rate from many accounts)

- Time-Ordered UUID v7 Primary Keys (database). (src: database.md#1)
- TIMESTAMPTZ for all timestamps, UTC at rest (database). (src: database.md#2)
- Audit columns: created_at, updated_at, created_by, updated_by (database). (src: database.md#3)
- Soft Delete with deleted_at and Partial Indexes (database). (src: database.md#4)
- Forward-Only Migrations with Expand/Contract (database). (src: database.md#5)
- Zero-Downtime ALTER discipline (database). (src: database.md#6)
- CREATE INDEX CONCURRENTLY for all production indexes (database). (src: database.md#7)
- Foreign Keys with Explicit ON DELETE Behavior (database). (src: database.md#8)
- Connection Pooling via PgBouncer in Transaction Mode (database): consumer-scale connection counts make this essential. (src: database.md#11)
- READ COMMITTED default, SERIALIZABLE for invariants, deadlock retries (database). (src: database.md#12)
- Statement and Idle-in-Transaction Timeouts (database). (src: database.md#13)
- JSONB Discipline (database): user preferences. (src: database.md#14)
- Generated Columns for Derived Values (database). (src: database.md#15)
- Keyset (Cursor) Pagination, Never OFFSET (database): user feeds. (src: database.md#16)
- pg_stat_statements + EXPLAIN habit (database). (src: database.md#17)
- N+1 Prevention at the Query Layer (database). (src: database.md#18)
- Read Replicas with Lag-Aware Routing + Read-After-Write Sentinels (database): mid-scale B2C needs read replicas for feeds/dashboards. (src: database.md#20)
- Backup Strategy with verified restore (database). (src: database.md#21)
- Point-in-Time Recovery via WAL Archiving with RPO Targets (database). (src: database.md#22)
- Database-Level Constraints over Application Validation (database). (src: database.md#23)
- Idempotent INSERTs via ON CONFLICT and Unique Constraints (database). (src: database.md#24)
- **Hot-Row Avoidance: Bucketed Counters (database): viral content like-counters / view-counters become hot rows fast. (src: database.md#25)**
- **GDPR Hard-Delete Pipeline Separate from Soft Delete (database): consumer GDPR DSAR volume is non-trivial. (src: database.md#26)**
- **Native Partitioning + BRIN Indexes for Time-Series (database): usage-event tables, audit tables grow fast at consumer scale. (src: database.md#27)**
- Materialized Views with Explicit Refresh Strategy (database): dashboards, leaderboards. (src: database.md#28)
- Index Hygiene (database). (src: database.md#29)
- Schema Evolution Rules (database). (src: database.md#30)
- Per-Statement lock_timeout and Migration-Tool Lock Discipline (database). (src: database.md#31)
- Transaction-ID Wraparound Monitoring + Pre-Emptive Vacuum-Freeze (database). (src: database.md#32)
- Backup Encryption-Key Custody Separation (database). (src: database.md#33)
- pg_partman Automation (database, Conditional → fires once partitioning active for consumer event tables). (src: database.md#C6)
- Autovacuum Tuning (database, Conditional → typically fires for usage-event tables at consumer scale). (src: database.md#C5)

### Security (B2C — anti-fraud + abuse defense + GDPR)

- Argon2id password hashing with ASVS V2.4 parameters (security). (src: security.md#1)
- OAuth 2.1 with PKCE on every authorization-code flow (security): social login (Google, Apple, Facebook). (src: security.md#2)
- Session cookie attributes (security). (src: security.md#3)
- **Login rate limiting per-IP and per-account with non-DoS lockout (security): keystone defense for B2C. (src: security.md#4)**
- Server-side authorization on every protected request (security). (src: security.md#5)
- Object-level authorization (BOLA / IDOR prevention) (security): /api/users/123/posts must check owner. (src: security.md#6)
- Schema-based input validation at the trust boundary (security). (src: security.md#9)
- Parameterized queries / ORM-managed SQL (security). (src: security.md#10)
- OS command-injection prevention (security). (src: security.md#11)
- SSRF prevention (security): user-supplied URLs in profiles, link previews. (src: security.md#12)
- XSS prevention with context-aware encoding + CSP (security): UGC rendering surfaces are extensive. (src: security.md#13)
- Mass assignment / over-posting prevention (security). (src: security.md#14)
- TLS 1.3 minimum, HSTS preload, modern cipher suites (security). (src: security.md#15)
- JWT pitfalls (security). (src: security.md#16)
- CSPRNG for all security tokens (security). (src: security.md#17)
- Password reset tokens: single-use, short-lived, hashed at rest (security). (src: security.md#18)
- No secrets in repo + secret manager at runtime (security). (src: security.md#19+20)
- Security headers (security). (src: security.md#21)
- CORS allowlist with explicit origins (security). (src: security.md#22)
- File upload validation: magic-byte, size limit, isolated storage, AV scan (security): consumer UGC is the highest-risk upload surface. (src: security.md#23)
- Image processing via library bindings (sharp/libvips); never shell to ImageMagick (security). (src: security.md#24)
- Structured logging with PII/secret redaction at the logger layer (security). (src: security.md#25)
- Generic 500 to client, full trace server-side (security). (src: security.md#26)
- Append-only audit log for security events (security). (src: security.md#27)
- API rate limiting per identity (security). (src: security.md#28)
- Webhook signature verification (HMAC-SHA-256, 300s, constant-time) (security): Stripe, Apple receipt webhook. (src: security.md#29)
- Dependency vulnerability scanning in CI with severity gate (security). (src: security.md#30)
- Lockfile discipline and reproducible installs (security). (src: security.md#31)
- Encryption at rest for sensitive data (AES-256-GCM via cloud KMS) (security). (src: security.md#33)
- MFA support: TOTP minimum, recovery codes (security). (src: security.md#34)
- **Compromised-password check on register/reset (HIBP k-anonymity) (security): KEYSTONE for B2C — 2-3% of consumer registrations use pre-compromised passwords. Snowflake 2024 / Twilio Authy 2024. (src: security.md#46)**
- **CSRF protection for cookie-authenticated endpoints (security): consumer dashboard cookie sessions; SameSite necessary but not sufficient. (src: security.md#47)**
- HTTP request smuggling, host-header, cache-key hardening (security). (src: security.md#48)
- DMARC + SPF + DKIM email authentication (security): consumer transactional email volume needs deliverability. (src: security.md#50)
- Subresource Integrity (SRI) for third-party scripts and stylesheets (security): marketing site analytics/widgets. (src: security.md#51)
- Test-data PII hygiene (security). (src: security.md#52)
- GDPR data export and deletion endpoints (security, Conditional → fires for any EU traffic): consumer DSAR volume is non-trivial. (src: security.md#40)
- **Cookie consent and pre-consent tracking blocking (security, Conditional → fires immediately): EU consumer marketing cookies + analytics. (src: security.md#41)**

### DevOps / Platform (B2C focus on CDN / WAF / DDoS)

- Branch protection on default branch (devops). (src: devops.md#1)
- Trunk-based development with short-lived branches (devops). (src: devops.md#2)
- Conventional Commits with automated SemVer + changelog (devops). (src: devops.md#3)
- CI on every PR + push to default (devops). (src: devops.md#4)
- CI cache (devops). (src: devops.md#5)
- Reproducible builds (devops). (src: devops.md#6)
- OIDC / Workload Identity for CI cloud authentication (devops). (src: devops.md#7)
- Multi-stage Dockerfile with minimal runtime base + non-root (devops). (src: devops.md#8)
- Build-once, deploy-many (devops). (src: devops.md#9)
- Image vulnerability scan in CI with severity-gated blocking (devops). (src: devops.md#10)
- Image signing with Sigstore/cosign (devops). (src: devops.md#11)
- Read-only root FS and dropped Linux capabilities (devops). (src: devops.md#12)
- Resource requests and limits set on every workload (devops). (src: devops.md#13)
- Distinct liveness, readiness, startup probes (devops). (src: devops.md#14)
- Graceful shutdown manifest tuning (devops). (src: devops.md#15)
- PodDisruptionBudget on every replicated workload (devops). (src: devops.md#16)
- Zero-downtime rolling deploy with health-gate (devops). (src: devops.md#17)
- Tested rollback under 60 seconds (devops). (src: devops.md#18)
- Database migrations decoupled from app deploy (devops). (src: devops.md#19)
- Dev/Staging/Prod environment parity (devops). (src: devops.md#20)
- All infrastructure in Terraform/OpenTofu/Pulumi (devops). (src: devops.md#21)
- Remote Terraform state with locking and encryption (devops). (src: devops.md#22)
- Terraform plan as required PR check (devops). (src: devops.md#23)
- Cloud secret manager at runtime (devops). (src: devops.md#24)
- Automated, encrypted, off-region database backups (devops). (src: devops.md#25)
- Quarterly backup-restore drills (devops). (src: devops.md#26)
- Private subnets for compute, public only for ingress (devops). (src: devops.md#27)
- TLS termination at edge with automated cert renewal (devops). (src: devops.md#28)
- Domain registry-lock, low TTL, MFA on registrar (devops). (src: devops.md#29)
- **WAF + provider-managed DDoS in front of all public endpoints (devops): KEYSTONE for B2C — every public endpoint absorbs every spray-and-pray scanner; viral spike + DDoS distinguishable only by WAF analytics. (src: devops.md#30)**
- Dependency vulnerability scanning + automated update PRs (devops). (src: devops.md#31)
- SBOM generated and attached on every release (devops). (src: devops.md#32)
- 12-factor configuration (devops). (src: devops.md#33)
- Cost alerts, budget guardrails, resource-tagging policy (devops). (src: devops.md#34)
- Separate cloud accounts per environment (devops). (src: devops.md#35)
- VPC Flow Logs, CloudTrail, structured-log aggregation (devops). (src: devops.md#36)
- No `:latest` tag in production deployments (devops). (src: devops.md#37)
- Pod anti-affinity / topology-spread (devops). (src: devops.md#38)
- Feature-flag rollout mechanics (devops). (src: devops.md#49)
- DSN / connection-string hygiene (devops). (src: devops.md#50)
- Pinned third-party GitHub Actions (devops). (src: devops.md#51)
- Domain registrar lock + auto-renewal + TLS auto-renewal monitoring (devops). (src: devops.md#52)
- Out-of-band status page on a different provider, region, and DNS (devops). (src: devops.md#53)
- Canary releases with automated rollback signal (devops, Conditional → fires for consumer scale, viral-spike risk). (src: devops.md#39)
- Drift detection (devops, Conditional → fires for any team >5 engineers). (src: devops.md#41)
- Off-cloud backup copy (devops, Conditional → fires for ARR >$1M / regulated data). (src: devops.md#43)

### Site Reliability (B2C — RUM and cost-anomaly elevated)

- SLIs as ratios over valid events per critical user journey (sre): signup, login, feed-load, payment-success. (src: sre.md#1)
- SLO targets grounded in user expectation (sre). (src: sre.md#2)
- Error-budget policy with codified freeze rules (sre). (src: sre.md#3)
- Multi-window multi-burn-rate alerts on every SLO (sre). (src: sre.md#4)
- SLO catalog with named owners and quarterly review (sre). (src: sre.md#5)
- Structured single-line JSON logs (sre). (src: sre.md#6)
- Log-level policy with disciplined semantics (sre). (src: sre.md#7)
- Trace-ID and span-ID injected into every log line (sre). (src: sre.md#8)
- User-ID in business logs with codified PII redaction (sre). (src: sre.md#9)
- RED metrics for every service (sre). (src: sre.md#10)
- USE metrics for every resource (sre). (src: sre.md#11)
- Histograms for latency, never averages (sre). (src: sre.md#12)
- Cardinality budget per metric (sre). (src: sre.md#13)
- Business metrics + anomaly detection (sre): conversion, signup rate, payment success — viral-spike vs growth-spike distinguishable. (src: sre.md#14)
- OpenTelemetry instrumentation (sre). (src: sre.md#15)
- W3C Trace Context propagation (sre). (src: sre.md#16)
- Symptom-based alerts (user impact), not cause-based (sre). (src: sre.md#17)
- Every alert has a runbook URL annotation (sre). (src: sre.md#18)
- Severity tiers with response-time SLAs (sre). (src: sre.md#19)
- Quarterly alert review to kill noisy alerts (sre). (src: sre.md#20)
- No-action no-alert (sre). (src: sre.md#21)
- Incident command structure (sre). (src: sre.md#22)
- Status page automation tied to alert state (sre). (src: sre.md#23)
- Blameless postmortem with action-item tracker (sre). (src: sre.md#24)
- TTD / TTM / TTR metrics per incident (sre). (src: sre.md#25)
- Liveness vs readiness probe separation (sre). (src: sre.md#26)
- Health-check handler timeout strictly less than orchestrator probe timeout (sre). (src: sre.md#27)
- One dashboard per critical user journey (sre). (src: sre.md#28)
- SLO dashboard with error-budget burn front-and-center (sre). (src: sre.md#29)
- Load test against realistic traffic profile before launch (sre). (src: sre.md#30)
- Runbook validated by someone other than the author (sre). (src: sre.md#31)
- External multi-region synthetic probes for top user journeys (sre). (src: sre.md#32)
- Centralized error aggregator with release + trace context (sre). (src: sre.md#33)
- Log retention with PII expiration policy (sre). (src: sre.md#34)
- Region-staggered config and control-plane rollout (sre). (src: sre.md#47)
- Deterministic log sampling for high-volume paths (sre, Conditional → fires immediately at consumer scale). (src: sre.md#35)
- Tail-based trace sampling with error-priority retention (sre, Conditional → fires immediately at consumer scale). (src: sre.md#36)
- **Cost anomaly alerts on cloud spend (sre, Conditional → fires for consumer-scale viral-spike risk): a poorly-targeted promotion can rack $50k overnight. (src: sre.md#39)**
- **Real-User Monitoring (RUM) for web frontends (sre, Conditional → KEYSTONE for B2C): user-perceived latency directly converts to retention; Core Web Vitals (p75 LCP / INP / CLS). (src: sre.md#40)**
- Source maps uploaded for symbolicated client errors (sre, Conditional → fires once Sentry covers frontend). (src: sre.md#41)
- Quarterly capacity planning beyond reactive autoscaling (sre, Conditional → fires at consumer scale). (src: sre.md#42)

### Quality / Testing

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
- E2E with Playwright web-first assertions (qa). (src: qa.md#16)
- Page Object Model for E2E maintainability (qa). (src: qa.md#17)
- Critical-journey E2E allowlist (qa). (src: qa.md#18)
- E2E runs against staging-like environment (qa). (src: qa.md#19)
- Deterministic seed data per test suite (qa). (src: qa.md#20)
- Inject the clock; never read Date.now() directly (qa). (src: qa.md#21)
- Seedable RNG (qa). (src: qa.md#22)
- SAST runs in PR pipeline (qa). (src: qa.md#24)
- Dependency vulnerability scanning blocks merge (qa). (src: qa.md#25)
- Secret scanning runs pre-commit and in CI (qa). (src: qa.md#26)
- **Accessibility assertions in component + E2E tests via axe-core (qa): consumer reach + EAA compliance. (src: qa.md#27)**
- Test-data PII hygiene enforcement (qa). (src: qa.md#40)
- Anonymization pipeline before any production data enters non-prod (qa, Conditional → almost always for B2C with rich UGC). (src: qa.md#29)
- **Visual regression testing for brand-critical UI surfaces (qa, Conditional → fires for consumer marketing site + onboarding). (src: qa.md#31)**
- Load testing pre-launch + smoke load on every release (qa, Conditional → fires for B2C public sign-up). (src: qa.md#32)
- DAST baseline scan against staging (qa, Conditional → fires for public consumer auth + UGC + payment). (src: qa.md#33)

## Profile-specific anti-patterns to refuse

- Signup endpoint without per-IP + per-account rate limiting — the #1 B2C abuse vector.
- Signup without HIBP pwned-password check — 2-3% of registrations use compromised passwords.
- Cookie-based session without SameSite + CSRF token — consumer browser sessions.
- Marketing site without WAF / DDoS in front — viral spike indistinguishable from attack.
- File upload accepting executable mime-types or without magic-byte sniffing — UGC RCE vector.
- Like-counter / view-counter as `UPDATE counter SET n = n + 1` on a single row — hot-row contention.
- `Math.random()` for any abuse-relevant token (referral codes, share IDs).
- No cookie consent banner for EU traffic — pre-consent tracking is GDPR violation #1.
- Marketing-page CDN without SRI on third-party widgets — Polyfill.io 2024 lesson.
- Cost-anomaly alerts off — viral spike + bad query can rack $50k overnight.

## Profile NOT-triggered items

- B2B-style tenant isolation patterns (architect#3 RLS-as-keystone) — single-tenant-per-account model is simpler.
- backend#40 read-after-write consistency token — only fires when read replicas are in active use.
- security#42 third-party penetration test — flips Mandatory before SOC 2 / enterprise sales (B2C usually doesn't need until B2B revenue mix grows).
- security#44/45 HSM / BYOK — federal-only.
- backend#34 Saga (Conditional) — most B2C payment flows are simple Stripe → fulfillment.

<!-- AIDER CONVENTIONS-b2c-saas-web.md COMPLETE -->

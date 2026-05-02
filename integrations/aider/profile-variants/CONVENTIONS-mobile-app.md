# CONVENTIONS — vibecodingisold for Mobile App (Backend Portion Only)

Apply vibecodingisold senior-engineering Mandatory Items to all code and plans in this repo. This is the mobile-app profile: a mobile-first product (iOS / Android / cross-platform via React Native or Flutter) backed by a web-callable API. **This profile covers ONLY the backend that serves the mobile clients.** Mobile-platform-specific items (push notifications, in-app purchase receipts, deep links, on-device storage encryption, app-store review hooks) are V1 gaps and must be flagged when planning. Examples: Strava, Headspace, Duolingo, Robinhood mobile, Calm.

Before drafting any change, list which Mandatory items below apply and confirm each will be honored. If an item does not apply, state explicitly why. Do not silently skip.

**Profile keystones:** API versioning is non-negotiable Day 1 — mobile clients cannot be force-updated and the v1/v2 boundary is the contract you live with for years. URL-prefix versioning + Deprecation/Sunset headers from day one. Pre-signed URL uploads because mobile networks are flaky. OAuth 2.1 PKCE for native mobile clients. Idempotency-Key on every state-changing route — mobile networks retry constantly.

**Highest-leverage items:** architect#9 (versioning Day 1) → backend#15 (Sunset headers) → backend#1 (Idempotency-Key) → security#2 (PKCE) → backend#22 (pre-signed URL uploads).

## V1 gaps (NOT covered by this CONVENTIONS — flag when relevant)

These five mobile-platform-specific concerns have NO covering item in V1. Treat as known-unsafe defaults until V2 mobile.md role:

1. **Certificate pinning** for native HTTP clients — manual implementation per platform.
2. **Push notification token lifecycle + APNS/FCM error handling** — backend hooks but no canonical pattern.
3. **In-app purchase receipt validation** (Apple StoreKit, Google Play Billing) — backend webhook receivers cover the shape but not the receipt-replay-attack defense.
4. **App-store review/release hooks** — semver + changelog don't translate to App Store Connect / Play Console.
5. **Mobile RUM** — crash-free-sessions, slow-frames, ANR rate, app-launch-time, network-error rate from real devices.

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

### Architecture

- Stateless service tier (architect): mobile clients reconnect across networks; sticky sessions = broken sessions. (src: architect.md#1)
- UUID v7 primary keys (architect): mobile offline-first sync needs client-generated IDs. (src: architect.md#2)
- Repository pattern wraps every database table (architect). (src: architect.md#4)
- Hexagonal layout (architect). (src: architect.md#5)
- Configuration via env vars validated at startup (architect). (src: architect.md#6)
- Pure-core / impure-shell with Clock + Random injected (architect). (src: architect.md#7)
- **Idempotency-Key as architectural commitment (architect): KEYSTONE for mobile — flaky networks retry constantly; without it every retry double-charges or double-creates. (src: architect.md#8)**
- **API versioning Day 1 with deprecation policy + Sunset headers (architect): KEYSTONE — mobile clients cannot be force-updated; v1/v2 boundary is the contract for years. (src: architect.md#9)**
- Backward-compatibility contract (architect): additive-only within a version; mobile fleet may run v1 for years after v2 ships. (src: architect.md#10)
- Sync vs async boundary with queue (architect): push notifications, photo processing, transcode all queued. (src: architect.md#12)
- Transactional outbox (architect). (src: architect.md#13)
- Bulkhead + circuit breaker on every outbound call (architect): APNS/FCM/Stripe/Apple-IAP outage doesn't take the whole API down. (src: architect.md#21+22)
- Build-vs-buy: auth bought (architect): Auth0 / Clerk / Cognito for native mobile clients. (src: architect.md#23)
- Build-vs-buy: payments bought (architect): Stripe + Apple StoreKit + Google Play Billing. (src: architect.md#24)
- Build-vs-buy: notifications bought (architect): one Notifier port over APNS+FCM+SMS+email. (src: architect.md#25)
- Job queue contract (architect). (src: architect.md#26)
- Schema-defined contracts at every boundary (architect): mobile clients especially need contract stability. (src: architect.md#27)
- Kill-switch / runtime feature-flag commitment (architect): server-side kill is the only way to stop a bad mobile feature without app-store review delay. (src: architect.md#39)

### Backend (mobile-specific elevations)

- Idempotency-Key middleware on every state-changing route (backend): mobile networks retry; without it, every retry creates duplicates. (src: backend.md#1)
- Schema validation at boundary, reject unknown fields (backend). (src: backend.md#2)
- Per-call timeout on every outbound call (backend). (src: backend.md#3)
- Retries with capped exponential backoff and full jitter (backend). (src: backend.md#4)
- Cursor-based pagination as default (backend): mobile feeds especially. (src: backend.md#5)
- Hard cap on page size and result-set size (backend): mobile data plans + battery. (src: backend.md#6)
- Filter, sort, projection allowlist enforced server-side (backend). (src: backend.md#7)
- Consistent response envelope on every route (backend): mobile parsers freeze on shape change. (src: backend.md#8)
- RFC 9457 Problem Details for every error response (backend): native client error handling. (src: backend.md#9)
- Strict 4xx vs 5xx discipline (backend): mobile retry libraries (URLSession / OkHttp / Retrofit) treat 5xx differently. (src: backend.md#10)
- Rate limiting at the API edge (backend): per-device-token + per-user. (src: backend.md#11)
- Webhook receivers: HMAC + 300s + idempotent + fast 2xx (backend): Apple receipt validation, Stripe events. (src: backend.md#12)
- Inline-vs-async work threshold (backend): mobile UI freezes on slow network — anything >1s should return 202. (src: backend.md#13)
- **URL-prefix versioning + Deprecation/Sunset headers (backend): mobile SDK must read Sunset and warn the user / show update prompt. (src: backend.md#15)**
- Request-ID / Trace-ID propagation via W3C Trace-Context (backend): mobile error reports paired with backend trace. (src: backend.md#16)
- Graceful shutdown on SIGTERM (backend). (src: backend.md#17)
- Liveness vs readiness probes with distinct semantics (backend). (src: backend.md#18)
- Per-vendor adapter with explicit retry policy (backend). (src: backend.md#19)
- N+1 prevention via DataLoader batching (backend). (src: backend.md#21)
- **Pre-signed URL uploads to object storage (backend): KEYSTONE for mobile — flaky networks make multi-MB photo/video uploads through API process catastrophic. (src: backend.md#22)**
- Body size limits per route (backend). (src: backend.md#23)
- Request-deadline propagation via AbortSignal (backend). (src: backend.md#24)
- Content-Type / Accept enforcement (backend). (src: backend.md#25)
- Retry budgets (backend): mobile retries multiply faster than web — bound them. (src: backend.md#26)
- Slow-client / connection-level limits (backend). (src: backend.md#27)
- ReDoS / catastrophic-backtracking protection (backend). (src: backend.md#38)
- Tenant-scoped cache keys (backend). (src: backend.md#39)
- Long-running async pattern: 202 + status endpoint (backend, Conditional → fires for upload-process pipelines). (src: backend.md#31)
- Streaming responses (backend, Conditional → fires for chat / live-data mobile features). (src: backend.md#32)
- Cache-Control + ETag for read-heavy idempotent endpoints (backend, Conditional → fires for mobile feed endpoints — saves bandwidth and battery). (src: backend.md#33)

### Database

- Time-Ordered UUID v7 Primary Keys (database): mobile offline-first sync. (src: database.md#1)
- TIMESTAMPTZ for all timestamps, UTC at rest (database): users in many timezones. (src: database.md#2)
- Audit columns (database). (src: database.md#3)
- Soft Delete with deleted_at and Partial Indexes (database). (src: database.md#4)
- Forward-Only Migrations with Expand/Contract (database). (src: database.md#5)
- Zero-Downtime ALTER discipline (database). (src: database.md#6)
- CREATE INDEX CONCURRENTLY (database). (src: database.md#7)
- Foreign Keys with Explicit ON DELETE Behavior (database). (src: database.md#8)
- Connection Pooling via PgBouncer in Transaction Mode (database). (src: database.md#11)
- READ COMMITTED default, SERIALIZABLE for invariants, deadlock retries (database). (src: database.md#12)
- Statement and Idle-in-Transaction Timeouts (database). (src: database.md#13)
- JSONB Discipline (database). (src: database.md#14)
- Generated Columns for Derived Values (database). (src: database.md#15)
- Keyset (Cursor) Pagination, Never OFFSET (database). (src: database.md#16)
- pg_stat_statements + EXPLAIN habit (database). (src: database.md#17)
- N+1 Prevention at the Query Layer (database). (src: database.md#18)
- Backup Strategy with verified restore (database). (src: database.md#21)
- Point-in-Time Recovery via WAL Archiving with RPO Targets (database). (src: database.md#22)
- Database-Level Constraints over Application Validation (database). (src: database.md#23)
- Idempotent INSERTs via ON CONFLICT and Unique Constraints (database): mobile retry-creates need ON CONFLICT. (src: database.md#24)
- Hot-Row Avoidance: Bucketed Counters (database). (src: database.md#25)
- GDPR Hard-Delete Pipeline Separate from Soft Delete (database): app-store review may require demonstrable deletion. (src: database.md#26)
- Native Partitioning + BRIN Indexes for Time-Series (database). (src: database.md#27)
- Index Hygiene (database). (src: database.md#29)
- Schema Evolution Rules (database). (src: database.md#30)
- Per-Statement lock_timeout (database). (src: database.md#31)
- Transaction-ID Wraparound Monitoring (database). (src: database.md#32)
- Backup Encryption-Key Custody Separation (database). (src: database.md#33)

### Security (mobile auth + receipt validation)

- Argon2id password hashing (security). (src: security.md#1)
- **OAuth 2.1 with PKCE on every authorization-code flow (security): KEYSTONE for native mobile — implicit flow on mobile is the classic 2018 mistake. (src: security.md#2)**
- Session cookie attributes (if web companion exists) (security). (src: security.md#3)
- Login rate limiting per-IP and per-account (security). (src: security.md#4)
- Server-side authorization on every protected request (security). (src: security.md#5)
- Object-level authorization (BOLA / IDOR prevention) (security). (src: security.md#6)
- Schema-based input validation at the trust boundary (security). (src: security.md#9)
- Parameterized queries / ORM-managed SQL (security). (src: security.md#10)
- OS command-injection prevention (security). (src: security.md#11)
- SSRF prevention (security). (src: security.md#12)
- Mass assignment / over-posting prevention (security). (src: security.md#14)
- TLS 1.3 minimum, HSTS preload, modern cipher suites (security): mobile pinned-cert workflow depends on stable cipher suite. (src: security.md#15)
- JWT pitfalls (security): mobile bearer-token is JWT-heavy. (src: security.md#16)
- CSPRNG for all security tokens (security). (src: security.md#17)
- Password reset tokens: single-use, short-lived, hashed at rest (security): mobile deep-link delivery surface. (src: security.md#18)
- No secrets in repo + secret manager at runtime (security). (src: security.md#19+20)
- Security headers (web companion) (security). (src: security.md#21)
- CORS allowlist with explicit origins (security): web companion only. (src: security.md#22)
- File upload validation: magic-byte, size limit, isolated storage (security). (src: security.md#23)
- Image processing via library bindings; never shell to ImageMagick (security): photo upload is a primary mobile vector. (src: security.md#24)
- Structured logging with PII/secret redaction (security). (src: security.md#25)
- Generic 500 to client, full trace server-side (security). (src: security.md#26)
- Append-only audit log for security events (security). (src: security.md#27)
- API rate limiting per identity (security). (src: security.md#28)
- Webhook signature verification (HMAC-SHA-256, 300s) (security): Apple receipt webhook + Google Play developer notification. (src: security.md#29)
- Dependency vulnerability scanning in CI (security). (src: security.md#30)
- Lockfile discipline (security). (src: security.md#31)
- Encryption at rest for sensitive data (security). (src: security.md#33)
- MFA support: TOTP minimum + recovery codes (security): mobile authenticator app integration. (src: security.md#34)
- Compromised-password check on register/reset (HIBP) (security). (src: security.md#46)
- HTTP request smuggling, host-header, cache-key hardening (security). (src: security.md#48)
- DMARC + SPF + DKIM email authentication (security). (src: security.md#50)
- Test-data PII hygiene (security). (src: security.md#52)
- GDPR data export and deletion endpoints (security, Conditional → fires for any EU traffic). (src: security.md#40)

### DevOps / Platform (backend deploy discipline; mobile build pipeline is V1 gap)

- Branch protection on default branch (devops). (src: devops.md#1)
- CI on every PR + push to default (devops). (src: devops.md#4)
- CI cache (devops). (src: devops.md#5)
- Reproducible builds (devops). (src: devops.md#6)
- OIDC / Workload Identity for CI cloud authentication (devops). (src: devops.md#7)
- Multi-stage Dockerfile with minimal runtime base + non-root (devops). (src: devops.md#8)
- Build-once, deploy-many (devops). (src: devops.md#9)
- Image vulnerability scan in CI (devops). (src: devops.md#10)
- Image signing with Sigstore/cosign (devops). (src: devops.md#11)
- Resource requests and limits (devops). (src: devops.md#13)
- Distinct liveness, readiness, startup probes (devops). (src: devops.md#14)
- Graceful shutdown manifest tuning (devops). (src: devops.md#15)
- PodDisruptionBudget on every replicated workload (devops). (src: devops.md#16)
- Zero-downtime rolling deploy with health-gate (devops). (src: devops.md#17)
- Tested rollback under 60 seconds (devops). (src: devops.md#18)
- Database migrations decoupled from app deploy (devops). (src: devops.md#19)
- All infrastructure in Terraform/OpenTofu/Pulumi (devops). (src: devops.md#21)
- Cloud secret manager at runtime (devops). (src: devops.md#24)
- Automated, encrypted, off-region database backups (devops). (src: devops.md#25)
- Quarterly backup-restore drills (devops). (src: devops.md#26)
- Private subnets for compute, public only for ingress (devops). (src: devops.md#27)
- TLS termination at edge with automated cert renewal (devops). (src: devops.md#28)
- Domain registry-lock, low TTL, MFA on registrar (devops). (src: devops.md#29)
- WAF + provider-managed DDoS in front of all public endpoints (devops). (src: devops.md#30)
- Dependency vulnerability scanning + automated update PRs (devops). (src: devops.md#31)
- SBOM generated and attached on every release (devops). (src: devops.md#32)
- 12-factor configuration (devops). (src: devops.md#33)
- Cost alerts (devops). (src: devops.md#34)
- Separate cloud accounts per environment (devops). (src: devops.md#35)
- VPC Flow Logs, CloudTrail, structured-log aggregation (devops). (src: devops.md#36)
- No `:latest` tag in production (devops). (src: devops.md#37)
- Feature-flag rollout mechanics (devops): server-side flag is the only way to gate mobile features without app-store review. (src: devops.md#49)
- DSN / connection-string hygiene (devops). (src: devops.md#50)
- Pinned third-party GitHub Actions (devops). (src: devops.md#51)
- Out-of-band status page (devops). (src: devops.md#53)

### Site Reliability (mobile RUM is V1 gap)

- SLIs as ratios over valid events per critical user journey (sre): mobile-API endpoints especially. (src: sre.md#1)
- SLO targets grounded in user expectation (sre). (src: sre.md#2)
- Error-budget policy (sre). (src: sre.md#3)
- Multi-window multi-burn-rate alerts (sre). (src: sre.md#4)
- SLO catalog with named owners (sre). (src: sre.md#5)
- Structured single-line JSON logs (sre). (src: sre.md#6)
- Log-level policy (sre). (src: sre.md#7)
- Trace-ID and span-ID injected into every log line (sre). (src: sre.md#8)
- User-ID + device-token in business logs with PII redaction (sre): mobile crash → backend trace correlation. (src: sre.md#9)
- RED metrics for every service (sre). (src: sre.md#10)
- USE metrics for every resource (sre). (src: sre.md#11)
- Histograms for latency, never averages (sre): mobile p99 latency on flaky networks is reality. (src: sre.md#12)
- Cardinality budget per metric (sre). (src: sre.md#13)
- OpenTelemetry instrumentation (sre). (src: sre.md#15)
- W3C Trace Context propagation (sre). (src: sre.md#16)
- Symptom-based alerts (user impact) (sre). (src: sre.md#17)
- Every alert has a runbook URL annotation (sre). (src: sre.md#18)
- Severity tiers with response-time SLAs (sre). (src: sre.md#19)
- Quarterly alert review to kill noisy alerts (sre). (src: sre.md#20)
- No-action no-alert (sre). (src: sre.md#21)
- Incident command structure (sre). (src: sre.md#22)
- Status page automation (sre). (src: sre.md#23)
- Blameless postmortem (sre). (src: sre.md#24)
- TTD / TTM / TTR metrics per incident (sre). (src: sre.md#25)
- Liveness vs readiness probe separation (sre). (src: sre.md#26)
- Health-check handler timeout strictly less than orchestrator probe (sre). (src: sre.md#27)
- One dashboard per critical user journey (sre). (src: sre.md#28)
- SLO dashboard with error-budget burn front-and-center (sre). (src: sre.md#29)
- Load test against realistic traffic profile before launch (sre). (src: sre.md#30)
- Runbook validated by someone other than the author (sre). (src: sre.md#31)
- External multi-region synthetic probes (sre). (src: sre.md#32)
- Centralized error aggregator with release + trace context (sre). (src: sre.md#33)
- Log retention with PII expiration policy (sre). (src: sre.md#34)
- Region-staggered config and control-plane rollout (sre). (src: sre.md#47)

### Quality / Testing (mobile-specific E2E like Detox / Maestro / Appium is V1 gap)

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
- Validate request/response payloads against same schema production uses (qa): mobile clients break on any drift. (src: qa.md#14)
- Inject the clock; never read Date.now() directly (qa). (src: qa.md#21)
- Seedable RNG (qa). (src: qa.md#22)
- SAST runs in PR pipeline (qa). (src: qa.md#24)
- Dependency vulnerability scanning blocks merge (qa). (src: qa.md#25)
- Secret scanning runs pre-commit and in CI (qa). (src: qa.md#26)
- OpenAPI/JSON-Schema as source of truth (bidirectional conformance tests) (qa): mobile clients live or die by this. (src: qa.md#28)
- Test-data PII hygiene enforcement (qa). (src: qa.md#40)
- Backward-compatibility test for every public-API schema change (qa, Conditional → ALWAYS for mobile): mobile fleet runs old API versions for years. (src: qa.md#30)
- Load testing pre-launch + smoke load on every release (qa, Conditional → fires for mobile-API at scale). (src: qa.md#32)

## Profile-specific anti-patterns to refuse

- Shipping a mobile API without `/v1` prefix and Sunset headers — every breaking change orphans the fleet.
- Removing or narrowing a mobile-API field within a version — additive-only inside a major version.
- POST /charge without Idempotency-Key — mobile retries on flaky network = double-charge customer complaints.
- Multi-MB upload through API process — pre-signed URL to object storage, every time.
- OAuth implicit flow for mobile — must be PKCE.
- Receipt-validation webhook without HMAC + replay defense — IAP fraud vector.
- Bearer JWT in shared preferences / NSUserDefaults without OS-level encryption — keychain only.
- Server-side feature without a runtime kill-switch — app-store review delay = days of bad-feature exposure.
- Backend logs without device-token + user-id pair for crash → trace correlation.

## Profile NOT-triggered items

- Web-frontend-specific: Cookie consent (security#41) only fires if a web companion exists.
- security#51 SRI only fires for web frontend.
- sre#40 RUM web — mobile-RUM equivalent is V1 gap.
- architect#3 multi-tenant RLS — mobile B2C model is per-user, not per-tenant.

<!-- AIDER CONVENTIONS-mobile-app.md COMPLETE -->

# CONVENTIONS — vibecodingisold for Marketplace (Multi-Sided Platform with Payments)

Apply vibecodingisold senior-engineering Mandatory Items to all code and plans in this repo. This is the marketplace profile: a platform connecting two or more user types (buyers and sellers, hosts and guests, riders and drivers, freelancers and clients), with payments flowing between them, often with escrow / split / payout mechanics. Examples: Airbnb, Etsy, Upwork, Fiverr, TaskRabbit, Reverb, Cal.com Booking Marketplace, niche B2B marketplaces. **Excludes single-sided commerce** (regular ecommerce — that's b2c-saas-web with payment focus).

Before drafting any change, list which Mandatory items below apply and confirm each will be honored. If an item does not apply, state explicitly why. Do not silently skip.

**Profile keystones:** BOLA (security#6) is elevated — many entity types, many roles, complex authorization matrix. Saga / workflow engine (architect#30) elevated to Mandatory for booking/escrow/payout. Idempotency on every payment-flow route. Webhook receivers for Stripe Connect events. Bounded contexts important — seller-side and buyer-side diverge fast. PCI scope minimization via Stripe Connect / Adyen MarketPay.

**Highest-leverage items:** security#6 (BOLA) → architect#8 + backend#1 (idempotency) → architect#30 (saga engine) → security#29 (webhook HMAC for payout events) → architect#24 + #25 (build-vs-buy: payments + notifications).

## V1 gaps (NOT covered by this CONVENTIONS — flag when relevant)

These four marketplace-specific concerns have NO covering item in V1. Treat as known-unsafe defaults:

1. **Two-sided fraud detection** — buyer-fraud and seller-fraud have different signals; risk-scoring at signup + at first transaction.
2. **Payout reconciliation** — Stripe Connect transfer-to-balance reconciliation; ledger-style double-entry bookkeeping is implied by architect#13 outbox + database#23 constraints but not explicit.
3. **Dispute / chargeback handling** — Stripe webhook for dispute events triggers internal queue; not in V1 backend webhook items beyond shape.
4. **Search ranking / relevance** — composite indexes (database#7) and N+1 prevention cover the technical surface but not ranking-algorithm hygiene.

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

### Architecture (saga engine elevated for booking/escrow/payout)

- Stateless service tier (architect). (src: architect.md#1)
- UUID v7 primary keys (architect). (src: architect.md#2)
- Multi-tenant model decided Day 1 (architect): if multi-org marketplace, otherwise per-user model. (src: architect.md#3)
- Repository pattern wraps every database table (architect). (src: architect.md#4)
- Hexagonal layout (architect). (src: architect.md#5)
- Configuration via env vars validated at startup (architect). (src: architect.md#6)
- Pure-core / impure-shell with Clock + Random injected (architect). (src: architect.md#7)
- **Idempotency-Key as architectural commitment (architect): KEYSTONE — payment flows must be retry-safe. (src: architect.md#8)**
- API versioning Day 1 (architect). (src: architect.md#9)
- **Bounded contexts mapped before code (architect, ELEVATED): seller-side and buyer-side diverge fast — separate bounded contexts. (src: architect.md#11)**
- Sync vs async boundary with queue (architect): payout, notification, search-index updates queued. (src: architect.md#12)
- Transactional outbox (architect): ledger-style event stream for financial events. (src: architect.md#13)
- Vendor-agnostic adapter for object storage (architect): listing photos, attached documents. (src: architect.md#14)
- No shared database between bounded contexts (architect): seller-side schema isolated from buyer-side schema. (src: architect.md#15)
- API style decided per surface (architect): partner-API may be REST + webhook-out. (src: architect.md#16)
- Bulkhead pattern (architect): Stripe / Adyen / SendGrid outage doesn't take the whole API down. (src: architect.md#21)
- Circuit breaker on every outbound call (architect). (src: architect.md#22)
- Build-vs-buy: auth bought (architect). (src: architect.md#23)
- **Build-vs-buy: payments bought (architect, ELEVATED): Stripe Connect / Adyen MarketPay / Braintree Marketplace handles the regulatory surface; you hold only references. (src: architect.md#24)**
- Build-vs-buy: notifications bought (architect): two-sided transactional email volume. (src: architect.md#25)
- Job queue contract (architect). (src: architect.md#26)
- Schema-defined contracts at every boundary (architect). (src: architect.md#27)
- ADR discipline (architect). (src: architect.md#28)
- Configuration tier (architect). (src: architect.md#29)
- **Workflow / saga engine (architect, Conditional → Mandatory for marketplace): KEYSTONE — booking flows (hold-inventory → charge-buyer → pay-seller → ship), escrow, payout reconciliation are multi-step transactional. Temporal / Inngest / Restate. (src: architect.md#30)**
- Kill-switch / runtime feature-flag commitment (architect): kill a misbehaving payout flow without deploy. (src: architect.md#39)

### Backend (payment-flow idempotency + Stripe Connect webhooks)

- **Idempotency-Key middleware on every state-changing route (backend, ELEVATED): non-negotiable for payment-flow routes. (src: backend.md#1)**
- Schema validation at boundary, reject unknown fields (backend). (src: backend.md#2)
- Per-call timeout on every outbound call (backend). (src: backend.md#3)
- Retries with capped exponential backoff and full jitter (backend): payout retries especially. (src: backend.md#4)
- Cursor-based pagination as default (backend): listings, search results, transaction history. (src: backend.md#5)
- Hard cap on page size and result-set size (backend). (src: backend.md#6)
- Filter, sort, projection allowlist enforced server-side (backend): search/filter is high-traffic surface. (src: backend.md#7)
- Consistent response envelope on every route (backend). (src: backend.md#8)
- RFC 9457 Problem Details for every error response (backend). (src: backend.md#9)
- Strict 4xx vs 5xx discipline (backend). (src: backend.md#10)
- Rate limiting at the API edge (backend): per-buyer + per-seller. (src: backend.md#11)
- **Webhook receivers: HMAC + 300s + idempotent + fast 2xx (backend, ELEVATED): Stripe Connect events (charge.succeeded, transfer.created, payout.paid) drive financial state. (src: backend.md#12)**
- Inline-vs-async work threshold (backend). (src: backend.md#13)
- Optimistic locking with version columns (backend): listings, inventory rows. (src: backend.md#14)
- URL-prefix versioning + Deprecation/Sunset headers (backend). (src: backend.md#15)
- Request-ID / Trace-ID propagation via W3C Trace-Context (backend). (src: backend.md#16)
- Graceful shutdown on SIGTERM with in-flight drain (backend). (src: backend.md#17)
- Liveness vs readiness probes with distinct semantics (backend). (src: backend.md#18)
- Per-vendor adapter with explicit retry policy (backend): Stripe Connect, SendGrid, search vendor (Algolia / Typesense / Meilisearch). (src: backend.md#19)
- **Bulk operations: 207-style partial-success (backend, ELEVATED): seller dashboards (bulk price update, bulk listing status). (src: backend.md#20)**
- N+1 prevention via DataLoader batching (backend): two-sided list endpoints serialize many entities. (src: backend.md#21)
- Pre-signed URL uploads to object storage (backend): listing photo uploads. (src: backend.md#22)
- Body size limits per route (backend). (src: backend.md#23)
- Request-deadline propagation via AbortSignal (backend). (src: backend.md#24)
- Content-Type / Accept enforcement (backend). (src: backend.md#25)
- Retry budgets (backend). (src: backend.md#26)
- Slow-client / connection-level limits (backend). (src: backend.md#27)
- Circuit breaker on external dependencies (backend). (src: backend.md#28)
- ReDoS / catastrophic-backtracking protection (backend): user-input regex in search filters. (src: backend.md#38)
- Tenant-scoped cache keys (backend): seller-id / buyer-id cache keys. (src: backend.md#39)
- Outbound webhook delivery system (backend, Conditional → fires for partner-marketplace integrations): signed deliveries with retries + DLQ. (src: backend.md#30)
- Long-running async pattern: 202 + status endpoint (backend, Conditional → fires for export, batch reconciliation). (src: backend.md#31)
- Cache-Control + ETag for read-heavy idempotent endpoints (backend, Conditional → fires for browse/search pages). (src: backend.md#33)
- Transactional Outbox + Saga (backend, Conditional → MANDATORY for marketplace booking flows). (src: backend.md#34)

### Database (financial-correctness emphasis)

- Time-Ordered UUID v7 Primary Keys (database). (src: database.md#1)
- TIMESTAMPTZ for all timestamps, UTC at rest (database). (src: database.md#2)
- Audit columns (database). (src: database.md#3)
- Soft Delete with deleted_at and Partial Indexes (database). (src: database.md#4)
- Forward-Only Migrations with Expand/Contract (database). (src: database.md#5)
- Zero-Downtime ALTER discipline (database). (src: database.md#6)
- CREATE INDEX CONCURRENTLY (database). (src: database.md#7)
- Foreign Keys with Explicit ON DELETE Behavior (database): financial entity FK behavior — RESTRICT for transactions, never CASCADE. (src: database.md#8)
- Connection Pooling via PgBouncer in Transaction Mode (database). (src: database.md#11)
- **READ COMMITTED default, SERIALIZABLE for invariants, deadlock retries (database, ELEVATED): financial invariants (no double-spend, escrow integrity) need SERIALIZABLE with retry-on-40001. (src: database.md#12)**
- Statement and Idle-in-Transaction Timeouts (database). (src: database.md#13)
- JSONB Discipline (database). (src: database.md#14)
- Generated Columns for Derived Values (database): listing search-text, computed totals. (src: database.md#15)
- Keyset (Cursor) Pagination, Never OFFSET (database): listing browse. (src: database.md#16)
- pg_stat_statements + EXPLAIN habit (database). (src: database.md#17)
- N+1 Prevention at the Query Layer (database). (src: database.md#18)
- Backup Strategy with verified restore (database). (src: database.md#21)
- Point-in-Time Recovery via WAL Archiving (database): financial-data corruption recovery. (src: database.md#22)
- **Database-Level Constraints over Application Validation (database, ELEVATED): financial invariants (CHECK amount > 0, EXCLUDE on overlapping bookings) at the schema level. (src: database.md#23)**
- **Idempotent INSERTs via ON CONFLICT (database): payment-event ingestion uses ON CONFLICT (stripe_event_id) DO NOTHING. (src: database.md#24)**
- Hot-Row Avoidance: Bucketed Counters (database): seller-balance counters, listing view counters. (src: database.md#25)
- GDPR Hard-Delete Pipeline (database). (src: database.md#26)
- Native Partitioning + BRIN Indexes for Time-Series (database): transaction-event tables. (src: database.md#27)
- Materialized Views with Explicit Refresh Strategy (database): seller-dashboard aggregations. (src: database.md#28)
- Index Hygiene (database). (src: database.md#29)
- Schema Evolution Rules (database). (src: database.md#30)
- Per-Statement lock_timeout (database). (src: database.md#31)
- Transaction-ID Wraparound Monitoring (database). (src: database.md#32)
- Backup Encryption-Key Custody Separation (database). (src: database.md#33)

### Security (BOLA matrix complex; payout webhook HMAC critical)

- Argon2id password hashing (security). (src: security.md#1)
- OAuth 2.1 with PKCE on every authorization-code flow (security). (src: security.md#2)
- Session cookie attributes (security). (src: security.md#3)
- Login rate limiting per-IP and per-account (security). (src: security.md#4)
- Server-side authorization on every protected request (security). (src: security.md#5)
- **Object-level authorization (BOLA / IDOR prevention) (security, ELEVATED to KEYSTONE): many entity types (listing, booking, payout, message, dispute, review) and many roles (buyer, seller, admin) — every resource access must check the caller's role on that specific resource. /api/payouts/123 must check the caller is the seller. (src: security.md#6)**
- Function-level authorization at the route layer (security): admin endpoints + dispute-arbitrator endpoints. (src: security.md#7)
- Schema-based input validation at the trust boundary (security). (src: security.md#9)
- Parameterized queries / ORM-managed SQL (security). (src: security.md#10)
- OS command-injection prevention (security). (src: security.md#11)
- SSRF prevention (security): seller-supplied callback URLs, image-import URLs. (src: security.md#12)
- XSS prevention with context-aware encoding + CSP (security): listing descriptions, message content, review content. (src: security.md#13)
- Mass assignment / over-posting prevention (security). (src: security.md#14)
- TLS 1.3 minimum, HSTS preload (security). (src: security.md#15)
- JWT pitfalls (security). (src: security.md#16)
- CSPRNG for all security tokens (security). (src: security.md#17)
- Password reset tokens: single-use, short-lived, hashed at rest (security). (src: security.md#18)
- No secrets in repo + secret manager at runtime (security): Stripe Connect platform key especially. (src: security.md#19+20)
- Security headers (security). (src: security.md#21)
- CORS allowlist with explicit origins (security). (src: security.md#22)
- File upload validation: magic-byte, size limit, isolated storage (security): listing photos. (src: security.md#23)
- Image processing via library bindings; never shell to ImageMagick (security). (src: security.md#24)
- Structured logging with PII/secret redaction (security). (src: security.md#25)
- Generic 500 to client, full trace server-side (security). (src: security.md#26)
- **Append-only audit log for security events (security, ELEVATED): financial-event audit trail; dispute-resolution evidence. (src: security.md#27)**
- API rate limiting per identity (security). (src: security.md#28)
- **Webhook signature verification (HMAC-SHA-256, 300s, constant-time) (security, KEYSTONE): payout webhook events are financial transactions; without HMAC the endpoint is forgeable. (src: security.md#29)**
- Dependency vulnerability scanning in CI (security). (src: security.md#30)
- Lockfile discipline (security). (src: security.md#31)
- Data classification at the schema level (security): PII / sensitive-financial / public tags. (src: security.md#32)
- Encryption at rest for sensitive data (security): seller bank details (if held), buyer payment-method tokens. (src: security.md#33)
- MFA support: TOTP minimum + step-up for admin + step-up for high-value seller actions (security). (src: security.md#34)
- Compromised-password check on register/reset (HIBP) (security). (src: security.md#46)
- HTTP request smuggling, host-header, cache-key hardening (security). (src: security.md#48)
- DMARC + SPF + DKIM email authentication (security). (src: security.md#50)
- Subresource Integrity (SRI) for third-party scripts (security): payment-form and analytics widgets. (src: security.md#51)
- Test-data PII hygiene (security). (src: security.md#52)
- GDPR data export and deletion endpoints (security, Conditional → fires for any EU traffic). (src: security.md#40)
- Cookie consent (security, Conditional → fires for EU web frontend). (src: security.md#41)
- CSRF protection for cookie-authenticated endpoints (security, Conditional → fires for cookie sessions). (src: security.md#47)

### DevOps / Platform (PCI-relevant infrastructure isolation)

- Branch protection on default branch (devops). (src: devops.md#1)
- Trunk-based development with short-lived branches (devops). (src: devops.md#2)
- Conventional Commits with automated SemVer + changelog (devops). (src: devops.md#3)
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
- Cloud secret manager at runtime (devops). (src: devops.md#24)
- Automated, encrypted, off-region database backups (devops). (src: devops.md#25)
- Quarterly backup-restore drills (devops). (src: devops.md#26)
- **Private subnets for compute, public only for ingress (devops, ELEVATED): PCI-relevant infrastructure isolation. (src: devops.md#27)**
- TLS termination at edge with automated cert renewal (devops). (src: devops.md#28)
- Domain registry-lock, low TTL, MFA on registrar (devops). (src: devops.md#29)
- WAF + provider-managed DDoS in front of all public endpoints (devops). (src: devops.md#30)
- Dependency vulnerability scanning + automated update PRs (devops). (src: devops.md#31)
- SBOM generated and attached on every release (devops). (src: devops.md#32)
- 12-factor configuration (devops). (src: devops.md#33)
- Cost alerts (devops). (src: devops.md#34)
- Separate cloud accounts per environment (devops). (src: devops.md#35)
- VPC Flow Logs, CloudTrail, structured-log aggregation (devops). (src: devops.md#36)
- No `:latest` tag in production deployments (devops). (src: devops.md#37)
- Pod anti-affinity / topology-spread (devops). (src: devops.md#38)
- Feature-flag rollout mechanics (devops). (src: devops.md#49)
- DSN / connection-string hygiene (devops). (src: devops.md#50)
- Pinned third-party GitHub Actions (devops). (src: devops.md#51)
- Out-of-band status page (devops). (src: devops.md#53)

### Site Reliability (booking-funnel symptom alerts elevated)

- SLIs as ratios over valid events per critical user journey (sre): search → view-listing → book → pay → confirm. (src: sre.md#1)
- SLO targets grounded in user expectation (sre). (src: sre.md#2)
- Error-budget policy (sre). (src: sre.md#3)
- Multi-window multi-burn-rate alerts (sre). (src: sre.md#4)
- SLO catalog with named owners (sre). (src: sre.md#5)
- Structured single-line JSON logs (sre). (src: sre.md#6)
- Log-level policy (sre). (src: sre.md#7)
- Trace-ID and span-ID injected into every log line (sre). (src: sre.md#8)
- Buyer-id + seller-id in business logs with codified PII redaction (sre). (src: sre.md#9)
- RED metrics for every service (sre). (src: sre.md#10)
- USE metrics for every resource (sre). (src: sre.md#11)
- Histograms for latency, never averages (sre). (src: sre.md#12)
- Cardinality budget per metric (sre). (src: sre.md#13)
- **Business metrics + anomaly detection (sre, ELEVATED): booking conversion rate, payout success rate, dispute rate. (src: sre.md#14)**
- OpenTelemetry instrumentation (sre). (src: sre.md#15)
- W3C Trace Context propagation across HTTP and queue boundaries (sre). (src: sre.md#16)
- **Symptom-based alerts (user impact), not cause-based (sre, ELEVATED): "booking-flow conversion drops >10%" matters more than service uptime. (src: sre.md#17)**
- Every alert has a runbook URL annotation (sre). (src: sre.md#18)
- Severity tiers with response-time SLAs (sre). (src: sre.md#19)
- Quarterly alert review (sre). (src: sre.md#20)
- No-action no-alert (sre). (src: sre.md#21)
- Incident command structure (sre). (src: sre.md#22)
- Status page automation (sre). (src: sre.md#23)
- Blameless postmortem with action-item tracker (sre). (src: sre.md#24)
- TTD / TTM / TTR metrics per incident (sre). (src: sre.md#25)
- Liveness vs readiness probe separation (sre). (src: sre.md#26)
- Health-check handler timeout strictly less than orchestrator probe (sre). (src: sre.md#27)
- One dashboard per critical user journey (sre): booking-funnel dashboard. (src: sre.md#28)
- SLO dashboard with error-budget burn front-and-center (sre). (src: sre.md#29)
- Load test against realistic traffic profile (sre). (src: sre.md#30)
- Runbook validated by someone other than the author (sre). (src: sre.md#31)
- External multi-region synthetic probes for top user journeys (sre). (src: sre.md#32)
- Centralized error aggregator (sre). (src: sre.md#33)
- Log retention with PII expiration policy (sre). (src: sre.md#34)
- Region-staggered config and control-plane rollout (sre). (src: sre.md#47)
- Cost anomaly alerts on cloud spend (sre, Conditional → fires for marketplace at scale). (src: sre.md#39)
- Real-User Monitoring (RUM) for web frontends (sre, Conditional → fires for marketplace web UI). (src: sre.md#40)

### Quality / Testing (payment-flow E2E + two-sided contract tests)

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
- **Test transaction semantics: isolation level, deadlock retry, idempotency replay (qa, ELEVATED): payment SERIALIZABLE retry test catches double-spend. (src: qa.md#15)**
- E2E with Playwright web-first assertions (qa). (src: qa.md#16)
- Page Object Model for E2E maintainability (qa). (src: qa.md#17)
- **Critical-journey E2E allowlist (qa, ELEVATED): payment flow + booking flow E2E are non-negotiable. (src: qa.md#18)**
- E2E runs against staging-like environment (qa). (src: qa.md#19)
- Deterministic seed data per test suite (qa). (src: qa.md#20)
- Inject the clock; never read Date.now() directly (qa). (src: qa.md#21)
- Seedable RNG (qa). (src: qa.md#22)
- SAST runs in PR pipeline (qa). (src: qa.md#24)
- Dependency vulnerability scanning blocks merge (qa). (src: qa.md#25)
- Secret scanning runs pre-commit and in CI (qa). (src: qa.md#26)
- OpenAPI/JSON-Schema as source of truth (bidirectional conformance tests) (qa): partner-API conformance. (src: qa.md#28)
- Test-data PII hygiene enforcement (qa). (src: qa.md#40)
- Backward-compatibility test for every public-API schema change (qa, Conditional → fires for partner-API). (src: qa.md#30)
- Load testing pre-launch + smoke load on every release (qa, Conditional → fires for marketplace at scale). (src: qa.md#32)
- DAST baseline scan against staging (qa, Conditional → fires for marketplace with payment + UGC). (src: qa.md#33)
- Consumer-driven contract tests (qa, Conditional → fires when team splits monolith or has separate frontend per side). (src: qa.md#34)

## Profile-specific anti-patterns to refuse

- Payment route without Idempotency-Key — every retry creates a duplicate charge.
- Payout webhook handler without HMAC verification — financial events are forgeable.
- BOLA-vulnerable resource access — `/api/payouts/:id` without checking the caller is the seller.
- READ COMMITTED on a balance-update transaction — race condition allows double-spend.
- ON DELETE CASCADE on transaction tables — silent destruction of financial audit trail.
- Saga / booking flow as ad-hoc try/catch with manual compensation — use Temporal / Inngest / Restate.
- Single-shared schema for buyer-side + seller-side — diverging contexts, coordination tax grows.
- Listing browse with OFFSET — keyset pagination is mandatory for two-sided list endpoints.
- Search/filter accepting arbitrary fields — allowlist or BOLA-via-filter is trivial.
- No business-metric alert on booking-conversion drop — service-uptime alerts will be green during a payment-provider outage that destroys revenue.

## Profile NOT-triggered items (skip)

- security#44/45 HSM / BYOK — only fires for federal / regulated.
- architect#32 multi-region active-active — most marketplaces are single-region until enterprise tier.
- backend#40 read-after-write consistency token — only when read replicas are in active use.

<!-- AIDER CONVENTIONS-marketplace.md COMPLETE -->

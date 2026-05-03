---
type: project-profile
profile: b2c-saas-web
generated_at: 2026-05-02
mandatory_items_count: 248
approx_input_tokens: 9000
---

# Profile: B2C SaaS (Web, Many Users with Low ARPU)

> A consumer-facing web application with a large user base (often hundreds of thousands to millions), low average revenue per user (free tier or $5–$30/month), single-tenant-per-account or shared-tenant model, marketing-site CDN concerns, and high abuse surface (signup spam, credential stuffing, scraping). Examples: Spotify, Duolingo, Strava (consumer tier), Headspace, Notion (free tier), Figma (free tier), Substack readers.
>
> **Worked example:** [examples/b2c-saas-web-example.md](../../examples/b2c-saas-web-example.md) — PantryPal (fictional consumer recipe organizer with pantry tracking)

## Active roles (with weighting)

- **Architect:** critical — single-tenant identity model is simpler than B2B but stateless service tier, idempotency, build-vs-buy boundaries (auth, payments via Stripe/Apple/Google billing) all matter.
- **Backend:** critical — rate-limiting per identity is the keystone defense; bot-defense, signup-flow security, slow-client limits all higher-emphasis than B2B.
- **Database:** critical — high write rate from many users; soft-delete + GDPR hard-delete pipeline; pg_partman for usage-event tables.
- **Security:** critical — pwned-password (Item 46) is the highest-leverage anti-fraud control; CSRF, XSS, file-upload validation all face the consumer threat model.
- **DevOps:** critical — CDN sitting in front of marketing site; WAF + DDoS for signup endpoint; status page on independent infra.
- **SRE:** critical — RUM (Item 40) becomes Mandatory because user-perceived latency converts directly to retention; cost-anomaly alerts on viral-spike scenarios.
- **QA:** standard — same gates as B2B but lower emphasis on backward-compat customer-API tests; higher emphasis on frontend perf and a11y.

## Mandatory items (filtered)

### Architect (29 items active)

- **architect.md Item 1 — Stateless service tier:** Mandatory
  - Required for autoscaling against viral spikes.
- **architect.md Item 2 — UUID v7 primary keys:** Mandatory
  - Auto-increment leaks user-count to anyone scraping the public API.
- **architect.md Item 3 — Multi-tenant model decided Day 1:** Mandatory
  - Even for B2C, the "tenant" is the user-account; isolation between accounts uses the same patterns.
- **architect.md Item 4 — Repository pattern wraps every database table:** Mandatory
- **architect.md Item 5 — Hexagonal layout:** Mandatory
- **architect.md Item 6 — Configuration via env vars validated at startup:** Mandatory
- **architect.md Item 7 — Pure-core / impure-shell:** Mandatory
- **architect.md Item 8 — Idempotency as architectural commitment:** Mandatory
  - "Pay" / "Subscribe" / "Cancel" actions are double-tap-prone in mobile-web.
- **architect.md Item 9 — API versioning strategy committed Day 1:** Mandatory
  - Public mobile-web app couples to API; deprecation policy still required.
- **architect.md Item 10 — Backward-compatibility contract:** Mandatory
- **architect.md Item 11 — Bounded contexts mapped before code:** Mandatory
- **architect.md Item 12 — Sync vs async boundary:** Mandatory
- **architect.md Item 13 — Transactional outbox:** Mandatory
- **architect.md Item 14 — Vendor-agnostic adapter for object storage:** Mandatory
  - User-generated content uploads.
- **architect.md Item 15 — No shared database between bounded contexts:** Mandatory
- **architect.md Item 16 — API style decided per surface:** Mandatory
- **architect.md Item 17 — Read/write separation marker:** Mandatory
- **architect.md Item 18 — Caching at repository boundary:** Mandatory
  - High read:write ratio on B2C; caching is the leverage point.
- **architect.md Item 19 — Region-aware data model:** Mandatory
  - GDPR residency for EU users.
- **architect.md Item 20 — Domain error taxonomy:** Mandatory
- **architect.md Item 21 — Bulkhead pattern:** Mandatory
- **architect.md Item 22 — Circuit breaker on every outbound call:** Mandatory
- **architect.md Item 23 — Build-vs-buy: authentication is bought:** Mandatory
  - Social login (Google/Apple/Facebook) — vendor-neutral via `Identity` port.
- **architect.md Item 24 — Build-vs-buy: payments are bought:** Mandatory
  - Stripe / Adyen — for App Store / Play Store payments, IAP wraps it.
- **architect.md Item 25 — Build-vs-buy: email/SMS/push:** Mandatory
- **architect.md Item 26 — Job queue contract:** Mandatory
- **architect.md Item 27 — Schema-defined contracts at every boundary:** Mandatory
- **architect.md Item 28 — ADR discipline:** Mandatory
- **architect.md Item 29 — Configuration tier:** Mandatory
- **architect.md Item 39 — Kill-switch / runtime feature-flag commitment:** Mandatory
  - Viral feature can take down infra; %-rollout + instant kill is critical.
- **architect.md Item 30 — Workflow / saga engine:** Conditional-trigger:long-running-multi-step (typically not yet for B2C — fires for complex onboarding flows or refund pipelines)
- **architect.md Item 31 — Sharding strategy committed Day 1:** Conditional-trigger:single-tenant-100M-rows-or-10k-writes/s (fires earlier for high-DAU B2C)
  - The sharding-pre-decision is the trigger; actual shard split comes later.
- **architect.md Item 32 — Multi-region active-active:** Conditional-trigger:global-write-latency (typically fires for global B2C product)
  - Fires when median user is >100ms from primary region.
- **architect.md Item 36 — Service mesh:** F&D — flips at ~30+ services
- **architect.md Item 37 — Per-tenant database isolation:** F&D — typically does NOT fire for B2C (consumer accounts share a tenant)

### Backend (33 items active)

- **backend.md Item 1 — Idempotency-Key header on every state-changing route:** Mandatory
  - Subscribe / Cancel / Purchase actions are double-tap-prone.
- **backend.md Item 2 — Schema validation at boundary:** Mandatory
- **backend.md Item 3 — Per-call timeout:** Mandatory
- **backend.md Item 4 — Retries with capped exponential backoff and full jitter:** Mandatory
- **backend.md Item 5 — Cursor-based pagination as default:** Mandatory
  - Feed/timeline endpoints are cursor-paginated; OFFSET on a feed table = scan disaster.
- **backend.md Item 6 — Hard cap on page size and result-set size:** Mandatory
- **backend.md Item 7 — Filter, sort, projection allowlist enforced server-side:** Mandatory
- **backend.md Item 8 — Consistent response envelope:** Mandatory
- **backend.md Item 9 — RFC 9457 Problem Details for every error response:** Mandatory
- **backend.md Item 10 — Strict 4xx vs 5xx discipline:** Mandatory
- **backend.md Item 11 — Rate limiting at the API edge:** Mandatory
  - Higher emphasis: scrapers, bot signups, comment spam are the consumer threat.
- **backend.md Item 12 — Webhook receivers (Stripe, App Store, Play Store):** Mandatory
- **backend.md Item 13 — Inline-vs-async work threshold:** Mandatory
- **backend.md Item 14 — Optimistic locking with version columns:** Mandatory
- **backend.md Item 15 — URL-prefix versioning:** Mandatory
- **backend.md Item 16 — Request-ID / Trace-ID propagation:** Mandatory
- **backend.md Item 17 — Graceful shutdown on SIGTERM:** Mandatory
- **backend.md Item 18 — Liveness vs readiness probes:** Mandatory
- **backend.md Item 19 — Per-vendor adapter:** Mandatory
- **backend.md Item 20 — Bulk operations:** Mandatory
- **backend.md Item 21 — N+1 prevention via DataLoader:** Mandatory
  - Feed serialization is the worst N+1 offender in B2C.
- **backend.md Item 22 — Pre-signed URL uploads:** Mandatory
  - Avatar / profile picture / user-content uploads.
- **backend.md Item 23 — Body size limits per route:** Mandatory
- **backend.md Item 24 — Request-deadline propagation:** Mandatory
- **backend.md Item 25 — Content-Type / Accept enforcement:** Mandatory
- **backend.md Item 26 — Retry budgets:** Mandatory
- **backend.md Item 27 — Slow-client / connection-level limits:** Mandatory
  - Slowloris from public internet hits B2C harder than B2B.
- **backend.md Item 38 — ReDoS protection:** Mandatory
  - Search inputs from anonymous users; RE2 / equivalent.
- **backend.md Item 39 — Tenant-scoped cache keys (per-account here):** Mandatory
  - "Show me other-user's-private-data" via cache leakage is the worst-case bug.
- **backend.md Item 28 — Circuit breaker on external dependencies:** Conditional-trigger:multiple-external-deps (fires immediately for B2C — auth, payments, CDN, push services, analytics)
- **backend.md Item 33 — Cache-Control + ETag for read-heavy idempotent endpoints:** Conditional-trigger:read-heavy-public-content (fires immediately for B2C public profiles, feeds, marketing pages)
- **backend.md Item 36 — Backpressure / load shedding at admission:** F&D — flips to Mandatory once viral spikes outpace autoscaling
- **backend.md Item 30 — Outbound webhook delivery system:** Conditional-trigger:product-offers-webhooks (typically does NOT fire for B2C — consumers don't consume webhooks)
  - Skip unless creator/developer plan exists.
- **backend.md Item 40 — Read-after-write consistency token:** Conditional-trigger:read-replicas-in-use (fires once Item 20 is on)
- **backend.md Item 31 — Long-running async pattern (202 + status):** Conditional-trigger:expensive-operations (fires for export / batch operations)
- **backend.md Item 37 — Per-tenant bulkhead:** F&D — typically does NOT fire for B2C; per-account concurrency isolation is unusual

### Database (35 items active)

- **database.md Item 1 — UUID v7 PKs:** Mandatory
- **database.md Item 2 — TIMESTAMPTZ:** Mandatory
- **database.md Item 3 — Audit columns:** Mandatory
- **database.md Item 4 — Soft delete with deleted_at and partial indexes:** Mandatory
  - "Restore my deleted account" is consumer table-stakes.
- **database.md Item 5 — Forward-only migrations with expand/contract:** Mandatory
- **database.md Item 6 — Zero-downtime ALTER:** Mandatory
- **database.md Item 7 — CREATE INDEX CONCURRENTLY:** Mandatory
- **database.md Item 8 — Foreign keys with explicit ON DELETE behavior:** Mandatory
- **database.md Item 9 — Multi-tenancy: row-level account_id Day 1:** Mandatory
  - "Tenant" = user account in B2C; same isolation discipline applies.
- **database.md Item 10 — Postgres RLS Policies:** Mandatory
  - Account-scoped RLS prevents the cross-account-leak P0.
- **database.md Item 11 — PgBouncer in transaction mode:** Mandatory
- **database.md Item 12 — READ COMMITTED default, SERIALIZABLE for invariants:** Mandatory
- **database.md Item 13 — Statement and idle-in-transaction timeouts:** Mandatory
- **database.md Item 14 — JSONB discipline:** Mandatory
  - User preferences/settings = JSONB; user-generated structured data = normalized.
- **database.md Item 15 — Generated columns:** Mandatory
- **database.md Item 16 — Keyset (cursor) pagination, never OFFSET:** Mandatory
  - Feed scrolling is the worst OFFSET case in B2C.
- **database.md Item 17 — pg_stat_statements + EXPLAIN habit:** Mandatory
- **database.md Item 18 — N+1 prevention at the query layer:** Mandatory
- **database.md Item 19 — Choose the shard key on Day 1:** Mandatory
  - account_id (or user_id) is almost always the right key.
- **database.md Item 20 — Read replicas with lag-aware routing:** Mandatory
  - High DAU B2C needs replicas for feed/timeline reads.
- **database.md Item 21 — Backup strategy:** Mandatory
- **database.md Item 22 — Point-in-time recovery via WAL archiving:** Mandatory
- **database.md Item 23 — Database-level constraints:** Mandatory
- **database.md Item 24 — Idempotent INSERTs via ON CONFLICT:** Mandatory
- **database.md Item 25 — Hot-row avoidance:** Mandatory
  - Like-counters / view-counters are the canonical hot row in B2C.
- **database.md Item 26 — GDPR hard-delete pipeline separate from soft delete:** Mandatory
  - Consumer "delete my account" requests are frequent.
- **database.md Item 27 — Native partitioning + BRIN indexes for time-series:** Mandatory
  - Activity / event / message tables grow forever.
- **database.md Item 28 — Materialized views:** Mandatory
- **database.md Item 29 — Index hygiene:** Mandatory
- **database.md Item 30 — Schema evolution rules:** Mandatory
- **database.md Item 31 — Per-statement `lock_timeout`:** Mandatory
- **database.md Item 32 — Transaction-ID wraparound monitoring:** Mandatory
- **database.md Item 33 — Backup encryption-key custody separation:** Mandatory
- **database.md Item C2 — Sharding:** Conditional-trigger:single-shard-CPU/IOPS-saturation (fires earlier for high-DAU B2C, often within 12 months)
- **database.md Item C5 — Autovacuum tuning:** Conditional-trigger:per-table-bloat-persists (fires for hot like/event tables)
- **database.md Item C6 — pg_partman automation:** Conditional-trigger:partitioning-active (fires once Item 27 is on)
- **database.md Item C3 — Multi-region replicas with read-after-write routing:** Conditional-trigger:multi-region-active-active (fires when architect Item 32 fires)
- **database.md Item C7 — Break-glass database access procedure:** Conditional-trigger:PII-data-or-compliance (typically fires for B2C with GDPR scope)

### Security (44 items active — security is the densest role for B2C)

- **security.md Item 1 — Argon2id password hashing:** Mandatory
- **security.md Item 2 — OAuth 2.1 with PKCE:** Mandatory
  - Social login Google/Apple/Facebook — must be PKCE.
- **security.md Item 3 — Session cookie attributes:** Mandatory
- **security.md Item 4 — Login rate limiting per-IP and per-account with non-DoS lockout:** Mandatory
  - Highest-emphasis item for B2C: credential stuffing is the #1 consumer-account attack.
- **security.md Item 5 — Server-side authorization on every protected request:** Mandatory
- **security.md Item 6 — Object-level authorization (BOLA / IDOR prevention):** Mandatory
  - `/api/users/123/messages` must check authorship; classic B2C leak.
- **security.md Item 7 — Function-level authorization at the route layer:** Mandatory
- **security.md Item 8 — Multi-tenant isolation server-side:** Mandatory
  - Per-account isolation via RLS + scoped helper.
- **security.md Item 9 — Schema-based input validation at trust boundary:** Mandatory
- **security.md Item 10 — Parameterized queries:** Mandatory
- **security.md Item 11 — OS command-injection prevention:** Mandatory
- **security.md Item 12 — SSRF prevention:** Mandatory
  - User-supplied URLs (avatar URL, link previews) are SSRF vectors.
- **security.md Item 13 — XSS prevention with CSP:** Mandatory
  - User-generated content rendering is the #1 B2C XSS surface.
- **security.md Item 14 — Mass assignment / over-posting prevention:** Mandatory
- **security.md Item 15 — TLS 1.3 minimum, HSTS preload:** Mandatory
- **security.md Item 16 — JWT pitfalls:** Mandatory
- **security.md Item 17 — CSPRNG for all security tokens:** Mandatory
- **security.md Item 18 — Password reset tokens:** Mandatory
- **security.md Item 19 — No secrets in repo:** Mandatory
- **security.md Item 20 — Secrets loaded from secret manager at runtime:** Mandatory
- **security.md Item 21 — Security headers via Helmet:** Mandatory
- **security.md Item 22 — CORS allowlist:** Mandatory
- **security.md Item 23 — File upload validation:** Mandatory
  - Avatar / photo uploads with magic-byte validation, size limit, isolated storage.
- **security.md Item 24 — Image processing via library bindings (sharp/libvips):** Mandatory
  - Avatar resize / thumbnail generation; never shell to ImageMagick (ImageTragick lesson).
- **security.md Item 25 — Structured logging with PII/secret redaction:** Mandatory
- **security.md Item 26 — Error handling (generic 500 to client):** Mandatory
- **security.md Item 27 — Append-only audit log for security events:** Mandatory
- **security.md Item 28 — API rate limiting per identity:** Mandatory
  - Per-account + per-IP token bucket; bot defense.
- **security.md Item 29 — Webhook signature verification:** Mandatory
  - Stripe, App Store, Play Store webhooks all use HMAC.
- **security.md Item 30 — Dependency vulnerability scanning in CI:** Mandatory
- **security.md Item 31 — Lockfile discipline:** Mandatory
- **security.md Item 32 — Data classification at the schema level:** Mandatory
- **security.md Item 33 — Encryption at rest for sensitive data:** Mandatory
- **security.md Item 34 — MFA support (TOTP minimum, recovery codes):** Mandatory
  - Optional for users; required for high-value/admin accounts.
- **security.md Item 46 — Compromised-password check on register/reset (HIBP k-anonymity):** Mandatory
  - Highest-leverage anti-fraud control for B2C: ~2-3% of consumer registrations use pre-compromised passwords. Snowflake 2024 / Twilio Authy 2024 lessons.
- **security.md Item 47 — CSRF protection for cookie-authenticated endpoints:** Mandatory
  - Public-internet origin diversity is high; SameSite alone is insufficient for state-changing endpoints.
- **security.md Item 48 — HTTP request smuggling, host-header, cache-key hardening:** Mandatory
  - CDN-fronted B2C; cache-poisoning is a higher risk than B2B.
- **security.md Item 50 — DMARC + SPF + DKIM:** Mandatory
  - Transactional emails (verify, reset, receipt) all need authentication for deliverability.
- **security.md Item 51 — Subresource Integrity (SRI):** Mandatory
  - Polyfill.io / British Airways lessons; B2C frontends ship lots of third-party scripts.
- **security.md Item 52 — Test-data PII hygiene:** Mandatory
- **security.md Item 38 — WebAuthn / passkeys for high-value accounts:** Conditional-trigger:high-value-accounts (fires for B2C with payment/financial data)
  - Apple/Google passkeys are increasingly default consumer expectation.
- **security.md Item 40 — GDPR data export and deletion endpoints:** Conditional-trigger:EU-customers (fires immediately for global B2C)
  - Article 15+17 endpoints; "delete my account" must be machine-reachable.
- **security.md Item 41 — Cookie consent and pre-consent tracking blocking:** Conditional-trigger:EU-traffic (fires immediately for global B2C)
  - GDPR + ePrivacy; CNIL/Meta 2022 fines.
- **security.md Item 49 — Prompt injection / LLM input-output handling:** Conditional-trigger:LLM-on-user-path (fires only if AI features present)
- **security.md Item 35 — NoSQL injection sanitization:** Conditional-trigger:MongoDB-or-similar (skip if Postgres-only)
- **security.md Item 36 — XML external-entity (XXE) hardening:** Conditional-trigger:XML-parsing (typically not for B2C)
- **security.md Item 37 — mTLS between internal services:** Conditional-trigger:zero-trust-internal-network (typically F&D for B2C — usually emerges later)
- **security.md Item 39 — License scanning (GPL/AGPL contamination):** Conditional-trigger:proprietary-distribution (typically not for SaaS-only B2C)
- **security.md Item 42 — Third-party penetration test:** F&D — flips to Mandatory before SOC 2 or first regulated-industry contract
- **security.md Item 43 — Public bug-bounty program:** F&D — high consumer-attack-surface makes this trigger earlier for B2C (often within 12-18 months)
- **security.md Item 44 — HSM-backed key custody:** F&D — typically does NOT fire for B2C
- **security.md Item 45 — BYOK / customer-managed keys:** F&D — typically does NOT fire for B2C

### DevOps (45 items active)

All Mandatory items 1–37, 49–53 apply (37 + 5 = 42 base Mandatory).

- **devops.md Items 1–9 (CI/CD foundation):** Mandatory
- **devops.md Items 10–11 (image scan + signing):** Mandatory
- **devops.md Items 12–17 (runtime hardening + zero-downtime):** Mandatory
- **devops.md Item 18 — Tested rollback under 60 seconds:** Mandatory
  - Viral feature backfire = need fast rollback.
- **devops.md Item 19 — Database migrations decoupled from app deploy:** Mandatory
- **devops.md Items 20–24 (env parity + IaC + secrets):** Mandatory
- **devops.md Item 25 — Automated, encrypted, off-region database backups:** Mandatory
- **devops.md Item 26 — Quarterly backup-restore drills:** Mandatory
- **devops.md Item 27 — Private subnets for compute:** Mandatory
- **devops.md Item 28 — TLS termination at edge with auto-renewal:** Mandatory
- **devops.md Item 29 — Domain registry-lock:** Mandatory
- **devops.md Item 30 — WAF + provider-managed DDoS:** Mandatory
  - Higher emphasis: B2C signup endpoints get attacked daily.
- **devops.md Item 31 — Dependency vulnerability scanning + automated update PRs:** Mandatory
- **devops.md Item 32 — SBOM:** Mandatory
- **devops.md Item 33 — 12-factor configuration:** Mandatory
- **devops.md Item 34 — Cost alerts + budget guardrails:** Mandatory
  - Viral spike = $50k surprise bill if no guardrails.
- **devops.md Item 35 — Separate cloud accounts per environment:** Mandatory
- **devops.md Item 36 — VPC Flow Logs, CloudTrail:** Mandatory
- **devops.md Item 37 — No `:latest` tag in production:** Mandatory
- **devops.md Item 49 — Feature-flag rollout mechanics:** Mandatory
- **devops.md Item 50 — DSN / connection-string hygiene:** Mandatory
- **devops.md Item 51 — Pinned third-party GitHub Actions:** Mandatory
- **devops.md Item 52 — Domain registrar lock + auto-renewal + TLS auto-renewal monitoring:** Mandatory
- **devops.md Item 53 — Out-of-band status page:** Mandatory
- **devops.md Item 38 — Pod anti-affinity / topology-spread:** Conditional-trigger:multi-AZ (fires for any production B2C)
- **devops.md Item 39 — Canary releases with automated rollback signal:** Conditional-trigger:DAU-≥-10k (fires immediately for any growing B2C)
- **devops.md Item 41 — Drift detection:** Conditional-trigger:multi-engineer-team
- **devops.md Item 42 — Anonymized prod-shape staging data refresh:** Conditional-trigger:integration-bugs (fires when staging data divergence causes issues)
- **devops.md Item 43 — Off-cloud backup copy:** Conditional-trigger:single-cloud-blast-radius-concern (fires for compliance program)
- **devops.md Item 44 — Ephemeral preview environments per PR:** Conditional-trigger:design-review-friction (fires for ≥3-engineer teams)
- **devops.md Item 40 — Multi-region active-passive failover:** Conditional-trigger:99.95%+-customer-SLA OR global user base requires it (typically fires for global B2C product)
- **devops.md Item 45 — License scanning:** Conditional-trigger:proprietary-distribution (skip for SaaS-only)
- **devops.md Item 46 — Service mesh:** F&D
- **devops.md Item 47 — GitOps:** F&D
- **devops.md Item 48 — Progressive delivery platform:** F&D — flips earlier for B2C with viral-feature-rollout cadence

### SRE (43 items active)

All Mandatory items 1–34, 47 apply.

- **sre.md Items 1–34 (SLO/SLI baseline, logging, metrics, tracing, alerting, postmortems, probes, dashboards, capacity, error tracking):** Mandatory
- **sre.md Item 47 — Region-staggered config and control-plane rollout:** Mandatory
- **sre.md Item 35 — Deterministic log sampling:** Conditional-trigger:log-volume-cost-pressure (fires immediately at high DAU)
- **sre.md Item 36 — Tail-based trace sampling:** Conditional-trigger:trace-volume-cost-pressure (fires immediately at high DAU)
- **sre.md Item 38 — Quarterly DR drill against actual backup restore:** Conditional-trigger:enterprise-SLA-or-SOC2 OR consumer-data-loss-would-be-existential (typically fires for B2C)
- **sre.md Item 39 — Cost anomaly alerts on cloud spend:** Conditional-trigger:cloud-spend-≥-$1k/mo (fires immediately)
- **sre.md Item 40 — Real-User Monitoring (RUM) for web frontends:** Conditional-trigger:web-frontend-with-perf-impact-on-retention (fires immediately for B2C — Core Web Vitals matter for both SEO and conversion)
  - Highest-emphasis sre Conditional for B2C.
- **sre.md Item 41 — Source maps uploaded for symbolicated client errors:** Conditional-trigger:Sentry-or-equivalent (fires once Item 33 covers frontend)
- **sre.md Item 42 — Quarterly capacity planning:** Conditional-trigger:autoscaling-saturated (fires for high-DAU B2C with viral peaks)
- **sre.md Item 46 — Observability stack independence:** Conditional-trigger:Roblox-class-cascade-risk (fires once stack scales)
- **sre.md Item 37 — Continuous synthetic load in production:** Conditional-trigger:low-natural-traffic-on-critical-paths (fires for password-reset / payment / refund flows where traffic is low but criticality is high)
- **sre.md Item 43 — Chaos engineering program:** F&D
- **sre.md Item 44 — Pager rotation infrastructure beyond solo founder:** F&D — flips immediately for any B2C with paying users
- **sre.md Item 45 — Documented on-call compensation policy:** F&D — flips with Item 44

### QA (35 items active)

All Mandatory items 1–28, 40 apply.

- **qa.md Items 1–28 (pyramid + flake + coverage + AAA + builders + Testcontainers + E2E + clock + RNG + doctest + SAST + dep-scan + secret-scan + a11y + OpenAPI):** Mandatory
- **qa.md Item 40 — Test-data PII hygiene enforcement:** Mandatory
- **qa.md Item 29 — Anonymization pipeline:** Conditional-trigger:prod-shape-data-needed (fires for B2C with diverse user data)
- **qa.md Item 31 — Visual regression testing:** Conditional-trigger:brand-critical-UI (fires for B2C — design IS the product)
  - Higher emphasis for B2C than B2B.
- **qa.md Item 32 — Load testing pre-launch + smoke load on every release:** Conditional-trigger:performance-SLA-or-viral-spike-history (fires immediately for B2C)
- **qa.md Item 33 — DAST baseline scan:** Conditional-trigger:public-API + compliance-program (fires for B2C with GDPR scope)
- **qa.md Item 35 — Synthetic monitors:** Conditional-trigger:critical-paths-with-low-traffic (fires for password-reset / payment paths)
- **qa.md Item 36 — Keyboard navigation and screen-reader audit:** Conditional-trigger:WCAG-contracted-or-public-sector-customers (sometimes fires for B2C with regulatory exposure)
- **qa.md Item 30 — Backward-compatibility test for every public-API schema change:** Conditional-trigger:public-API-with-third-party-integrations (typically does NOT fire for pure B2C unless creator API exists)
- **qa.md Item 34 — Consumer-driven contract tests:** Conditional-trigger:≥2-independently-deployed-services (fires when frontend deploys separately from backend)
- **qa.md Item 37 — Mutation testing:** F&D
- **qa.md Item 38 — Chaos engineering (cross-reference):** F&D
- **qa.md Item 39 — Quarterly rollback drill (cross-reference):** F&D — flips Mandatory once paying users + revenue exposure exists

## Conditional items NOT triggered for this profile

- **architect.md Item 33 — CQRS:** Read/write divergence usually doesn't reach this in B2C; cache layer (Item 18) suffices.
- **architect.md Item 34 — GraphQL gateway (BFF):** Triggers only with 3+ frontend clients; typically B2C has 2 (web + mobile-web).
- **architect.md Item 35 — Event sourcing:** Hard audit/compliance trigger doesn't fire for typical B2C.
- **backend.md Item 30 — Outbound webhook delivery system:** Consumers don't consume webhooks; skip unless creator/developer plan.
- **backend.md Item 37 — Per-tenant bulkhead:** Per-account concurrency isolation is unusual in B2C.
- **security.md Item 35 — NoSQL injection sanitization:** Default Postgres; trigger only with document store.
- **security.md Item 37 — mTLS between internal services:** Typically F&D for B2C.
- **security.md Item 39 — License scanning:** Skip for SaaS-only.
- **devops.md Item 45 — License scanning:** Same as above.

## Profile-specific emphasis

**Abuse surface dominates the threat model.** Where B2B has authenticated B2B users with contracts, B2C faces public-internet attackers daily: credential stuffing (Item 4 + Item 46 — pwned-password is the highest-leverage anti-fraud control), comment spam (Item 28 rate limiting), scraping (Item 11 + edge WAF), bot signups (Items 4 + 28 + WAF Item 30). Investing in security Items 4 + 28 + 46 + WAF + bot-defense returns 100x in reduced abuse handling cost compared to retrofit.

**Frontend performance is a retention metric.** sre Item 40 (RUM) is Mandatory-by-trigger here, not optional: p75 LCP / INP / CLS directly correlate with consumer retention and SEO ranking. Source-map upload (Item 41), visual regression (qa Item 31), and a11y assertions (qa Item 27 + 36) all see higher emphasis than B2B because the product IS the frontend. The "headless backend with thin frontend" framing of B2B does not apply.

**Cost variance is the operational risk.** Viral spike on a B2C product = $50k surprise bill if cost guardrails (devops Item 34 + sre Item 39) are not in place. High DAU also pushes log/trace volume into multi-thousand-dollar/month territory: sre Items 35 + 36 (sampling) trigger immediately. Cache + ETag + cursor pagination (backend Items 33 + 5 + 6) carry more weight because they buy you 3-10x more headroom per dollar than scaling compute.

**GDPR is universal.** Almost every B2C SaaS has EU users; GDPR endpoints (security Item 40), cookie consent (security Item 41), data classification (security Item 32), hard-delete pipeline (database Item 26), DMARC (security Item 50), test-data PII hygiene (security Item 52 + qa Item 40) all fire immediately. CNIL/Meta 2022 fines are the proof.

**Highest-leverage items for this profile:** security Item 46 (HIBP pwned-password) → security Item 4 (login rate limiting) → backend Item 11+28 (rate limiting per identity) → devops Item 30 (WAF + DDoS) → sre Item 40 (RUM).

## Skip / not-applicable items

- **architect.md Item 35 (Event sourcing)** — V2 complexity; not warranted for typical B2C.
- **security.md Item 44 (HSM-backed key custody)** — only fires for FedRAMP / regulated-industry; B2C rarely.
- **security.md Item 45 (BYOK)** — B2C consumer accounts don't get customer-managed keys.
- **backend.md Item 30 (Outbound webhook delivery)** — consumers don't consume webhooks; skip unless creator/developer plan.
- **devops.md Item 45 (License scanning for proprietary distribution)** — pure SaaS distribution.

<!-- PROFILE COMPLETE -->

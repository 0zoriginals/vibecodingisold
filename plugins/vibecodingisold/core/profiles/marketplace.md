---
type: project-profile
profile: marketplace
generated_at: 2026-05-02
mandatory_items_count: 246
v1_gaps_flagged: 4
approx_input_tokens: 8000
---

# Profile: Marketplace (Multi-Sided Platform with Payments)

> A platform connecting two or more user types (buyers and sellers, hosts and guests, riders and drivers, freelancers and clients), with payments flowing between them, often with escrow / split / payout mechanics. Examples: Airbnb, Etsy, Upwork, Fiverr, TaskRabbit, Reverb, smaller-scale: Cal.com Booking Marketplace, niche B2B marketplaces. Excludes single-sided commerce (regular ecommerce — that's b2c-saas-web with payment focus).
>
> **Worked example:** [examples/marketplace-example.md](../../examples/marketplace-example.md) — BoardSwap (fictional P2P board game rental marketplace, Stripe Connect with escrow). Includes honest treatment of the 4 documented V1 gaps.

## Active roles (with weighting)

- **Architect:** critical — bounded contexts (Item 11) become more important because seller-side and buyer-side diverge fast; saga / workflow engine (Item 30) elevated to Mandatory for booking/escrow/payout flows.
- **Backend:** critical — idempotency (Item 1) is non-negotiable for payment flows; webhook receivers (Item 12) for Stripe Connect events; bulk operations (Item 20) for seller dashboards.
- **Database:** critical — search/filter quality matters (composite indexes for browse pages); two-sided indexing strategy.
- **Security:** critical — authorization matrix is more complex (BOLA / Item 6 elevated — many entity types, many roles); PCI scope minimization via Stripe Connect / Adyen MarketPay; HMAC for payout webhooks.
- **DevOps:** critical — same backend deploy discipline; PCI-relevant infrastructure isolation.
- **SRE:** critical — symptom-based alerts on the booking/conversion funnel matter more than service uptime.
- **QA:** critical — payment-flow E2E tests, two-sided contract tests, schema-conformance for the partner-API surface.

## V1 gaps explicitly flagged

These four marketplace-specific concerns have NO covering item in any V1 role file. Treat as known-unsafe defaults:

1. **Trust & safety items** — fraud detection scoring, account-takeover-via-account-recovery defense beyond MFA, listing moderation queue, transaction dispute / chargeback workflow, sanctions screening (OFAC, EU sanctions list), KYC/KYB beyond what the payment processor provides. NO V1 items.
2. **Escrow / payout / split state machine** — held-funds visibility, dispute holds, partial-refund accounting, multi-currency conversion at payout time, 1099 / tax-form generation. Closest is architect Item 30 (saga engine) but no marketplace-specific guidance.
3. **Two-sided rating + reputation** — bilateral review system with simultaneous-reveal mechanics, fake-review detection, reputation-portability and recovery, reputation-as-collateral economics. NO V1 item.
4. **Search ranking + matching algorithm** — buyer-search relevance, seller-discovery (seller boost, freshness boost), seller-buyer matching for two-sided active matching (Uber-style dispatch). NO V1 item.

## Mandatory items (filtered)

### Architect (30 items active)

- **architect.md Item 1 — Stateless service tier:** Mandatory
- **architect.md Item 2 — UUID v7 primary keys:** Mandatory
  - Auto-increment leaks listing volume / order volume to scrapers — competitive intelligence risk.
- **architect.md Item 3 — Multi-tenant model decided Day 1:** Mandatory
  - Marketplace "tenant" model is unusual: per-seller scoping is partial — buyers are global, sellers are scoped, transactions cross both. Decide explicitly.
- **architect.md Item 4 — Repository pattern:** Mandatory
- **architect.md Item 5 — Hexagonal layout:** Mandatory
- **architect.md Item 6 — Configuration via env vars validated at startup:** Mandatory
- **architect.md Item 7 — Pure-core / impure-shell:** Mandatory
- **architect.md Item 8 — Idempotency as architectural commitment:** Mandatory
  - HIGHEST-EMPHASIS: every payment / booking / payout request must be idempotent. Double-charge a buyer = chargeback + lost trust.
- **architect.md Item 9 — API versioning strategy committed Day 1:** Mandatory
  - Marketplaces typically have a partner / merchant API; versioning is critical.
- **architect.md Item 10 — Backward-compatibility contract:** Mandatory
- **architect.md Item 11 — Bounded contexts mapped before code:** Mandatory
  - HIGHEST-EMPHASIS architect item. Buyer-side, seller-side, payment-side, search/discovery, messaging, dispute-resolution, payout — distinct contexts that diverge fast and need explicit boundaries.
- **architect.md Item 12 — Sync vs async boundary (queue at every external side effect):** Mandatory
  - Payment authorization is sync; payout disbursement is async; booking confirmation email is async.
- **architect.md Item 13 — Transactional outbox:** Mandatory
  - Booking-state and notification-stream cannot diverge — outbox is the only correct pattern.
- **architect.md Item 14 — Vendor-agnostic adapter for object storage:** Mandatory
  - Listing photos / KYC documents.
- **architect.md Item 15 — No shared database between bounded contexts:** Mandatory
  - Buyer-side and seller-side schemas should not be cross-queried directly; cross-context reads via API.
- **architect.md Item 16 — API style decided per surface:** Mandatory
- **architect.md Item 17 — Read/write separation marker:** Mandatory
  - Buyer-side browse traffic dwarfs write traffic; replica routing critical.
- **architect.md Item 18 — Caching at repository boundary:** Mandatory
  - Listing cache, search-result cache; tenant-scoped (per seller for seller-data) keys.
- **architect.md Item 19 — Region-aware data model:** Mandatory
  - International marketplaces have residency requirements + tax jurisdiction.
- **architect.md Item 20 — Domain error taxonomy:** Mandatory
- **architect.md Item 21 — Bulkhead pattern:** Mandatory
- **architect.md Item 22 — Circuit breaker on every outbound call:** Mandatory
- **architect.md Item 23 — Build-vs-buy: authentication is bought:** Mandatory
- **architect.md Item 24 — Build-vs-buy: payments are bought:** Mandatory
  - HIGHEST-EMPHASIS: Stripe Connect, Adyen MarketPay, PayPal Marketplaces — all PCI-scope-minimizing patterns. Your data model holds REFERENCES, never card data.
- **architect.md Item 25 — Build-vs-buy: email/SMS/push behind a single `Notifier` port:** Mandatory
  - Bilateral notifications: booking confirmed (both sides), message received (other side), dispute filed (counterparty + ops).
- **architect.md Item 26 — Job queue contract:** Mandatory
- **architect.md Item 27 — Schema-defined contracts at every boundary:** Mandatory
- **architect.md Item 28 — ADR discipline:** Mandatory
- **architect.md Item 29 — Configuration tier:** Mandatory
- **architect.md Item 39 — Kill-switch / runtime feature-flag commitment:** Mandatory
  - Per-region launch (booking go-live in new market), per-seller-segment kill switch.
- **architect.md Item 30 — Workflow / saga engine for long-running multi-step transactions:** Conditional-trigger:multi-step-financial-transaction (fires immediately for marketplace booking + payment + payout)
  - Effectively-Mandatory for this profile. Booking → payment-authorization → fulfillment-window → completion-confirmed → payout-scheduled → payout-disbursed is a multi-step saga with compensation paths at every step. Temporal / Step Functions / custom outbox-driven saga.
- **architect.md Item 32 — Multi-region active-active deployment:** Conditional-trigger:global-marketplace (typically fires for international marketplaces)
- **architect.md Item 36 — Service mesh:** F&D
- **architect.md Item 37 — Per-tenant database isolation:** F&D — typically does NOT fire (sellers share infra)

### Backend (35 items active)

- **backend.md Item 1 — Idempotency-Key on every state-changing route:** Mandatory
  - HIGHEST-EMPHASIS backend item: payment routes must be idempotent. Stripe's idempotency-key is the de-facto standard; same contract on your side.
- **backend.md Item 2 — Schema validation at boundary:** Mandatory
- **backend.md Item 3 — Per-call timeout on every outbound call:** Mandatory
- **backend.md Item 4 — Retries with capped exponential backoff and full jitter:** Mandatory
- **backend.md Item 5 — Cursor-based pagination as default:** Mandatory
  - Browse / search results are cursor-paginated; OFFSET on a listings table = scan disaster.
- **backend.md Item 6 — Hard cap on page size and result-set size:** Mandatory
- **backend.md Item 7 — Filter, sort, projection allowlist enforced server-side:** Mandatory
  - HIGHER-EMPHASIS: marketplace search has many filters — `?location=&price_min=&price_max=&category=&seller_rating=`. Allowlist + composite indexes prevent unindexed-sort attacks.
- **backend.md Item 8 — Consistent response envelope:** Mandatory
- **backend.md Item 9 — RFC 9457 Problem Details:** Mandatory
- **backend.md Item 10 — Strict 4xx vs 5xx discipline:** Mandatory
- **backend.md Item 11 — Rate limiting at the API edge:** Mandatory
  - Per-IP for browse, per-account for write actions; scraper defense for public listings.
- **backend.md Item 12 — Webhook receivers (Stripe Connect, Adyen, payment-method-update events, dispute events):** Mandatory
  - HIGHER-EMPHASIS: payout-success / payout-failed / dispute-opened webhooks drive booking-state machine.
- **backend.md Item 13 — Inline-vs-async work threshold:** Mandatory
- **backend.md Item 14 — Optimistic locking with version columns:** Mandatory
  - Two buyers booking the same slot simultaneously — collision detection at the row level.
- **backend.md Item 15 — URL-prefix versioning + Deprecation/Sunset headers:** Mandatory
- **backend.md Item 16 — Request-ID / Trace-ID propagation:** Mandatory
- **backend.md Item 17 — Graceful shutdown on SIGTERM:** Mandatory
- **backend.md Item 18 — Liveness vs readiness probes:** Mandatory
- **backend.md Item 19 — Per-vendor adapter:** Mandatory
- **backend.md Item 20 — Bulk operations (207-style partial-success):** Mandatory
  - Seller dashboards: bulk listing edit, bulk price update, bulk inventory update.
- **backend.md Item 21 — N+1 prevention via DataLoader:** Mandatory
  - Search result list with seller info + rating + photos = N+1 disaster without DataLoader.
- **backend.md Item 22 — Pre-signed URL uploads:** Mandatory
  - Listing photos, KYC documents.
- **backend.md Item 23 — Body size limits per route:** Mandatory
- **backend.md Item 24 — Request-deadline propagation:** Mandatory
- **backend.md Item 25 — Content-Type / Accept enforcement:** Mandatory
- **backend.md Item 26 — Retry budgets:** Mandatory
- **backend.md Item 27 — Slow-client / connection-level limits:** Mandatory
- **backend.md Item 38 — ReDoS protection:** Mandatory
- **backend.md Item 39 — Tenant-scoped cache keys:** Mandatory
  - Critical: seller-private data (sales, dashboard) cached per-seller; cross-seller leakage = competitive intelligence breach.
- **backend.md Item 28 — Circuit breaker on external dependencies:** Conditional-trigger:multiple-external-deps (fires immediately — Stripe, Adyen, payment-method-providers, identity-verification, SMS, fraud-scoring)
- **backend.md Item 30 — Outbound webhook delivery system:** Conditional-trigger:product-offers-webhooks (fires for marketplaces with partner integration API)
  - Triggers: large sellers want to receive booking events at their endpoints.
- **backend.md Item 31 — Long-running async pattern (202 + status):** Conditional-trigger:expensive-operations (fires for KYC verification, bulk export, dispute investigation)
- **backend.md Item 33 — Cache-Control + ETag for read-heavy idempotent endpoints:** Conditional-trigger:read-heavy-public-content (fires immediately for listing pages)
- **backend.md Item 36 — Backpressure / load shedding:** F&D — flips to Mandatory once viral spike (e.g., Black Friday for marketplace) exceeds autoscaling
- **backend.md Item 32 — Streaming responses:** Conditional-trigger:realtime-features (fires for chat / live-bid / live-tracking)
- **backend.md Item 40 — Read-after-write consistency token:** Conditional-trigger:read-replicas-in-use
- **backend.md Item 37 — Per-tenant bulkhead:** F&D — flips when one large seller's traffic regularly affects others

### Database (37 items active)

- **database.md Items 1–33 (full Mandatory set):** Mandatory
- **database.md Item 20 — Read replicas with lag-aware routing:** Mandatory
- **database.md Item 14 — JSONB discipline:** Mandatory
  - Listing attributes vary by category (real estate vs furniture vs services) — JSONB with GIN per category, normalize the common fields.
- **database.md Item 23 — Database-level constraints (NOT NULL, CHECK, UNIQUE, EXCLUDE):** Mandatory
  - EXCLUDE constraint for booking time-slot non-overlap (`tstzrange` + `EXCLUDE USING gist`) — only schema-level enforcement is collision-safe.
- **database.md Item 24 — Idempotent INSERTs via ON CONFLICT and unique constraints:** Mandatory
  - Webhook handlers use this for payment-event replay safety.
- **database.md Item 25 — Hot-row avoidance:** Mandatory
  - Listing view-counts / favorite-counts are hot rows.
- **database.md Item 27 — Native partitioning + BRIN indexes for time-series:** Mandatory
  - Transaction history, message history, audit log all grow forever.
- **database.md Item C5 — Autovacuum tuning:** Conditional-trigger:per-table-bloat-persists
- **database.md Item C6 — pg_partman automation:** Conditional-trigger:partitioning-active
- **database.md Item C2 — Sharding:** Conditional-trigger:single-shard-saturation (fires for large marketplaces)
- **database.md Item C7 — Break-glass database access procedure:** Conditional-trigger:PII + financial data (fires immediately for marketplace)
- **database.md Item C3 — Multi-region replicas:** Conditional-trigger:multi-region-active-active

### Security (44 items active)

- **security.md Items 1–34 (full Mandatory set):** Mandatory
- **security.md Item 6 — Object-level authorization (BOLA / IDOR prevention):** Mandatory
  - HIGHEST-EMPHASIS security item. Marketplace has many entity types (Listing, Booking, Message, Review, PayoutAccount, Dispute) and many role contexts (buyer-of-X, seller-of-X, ops-team, partner-API-consumer). Each route's authorization check must handle the matrix correctly. The OWASP API Top 10 #1 vulnerability for marketplaces.
- **security.md Item 7 — Function-level authorization at the route layer:** Mandatory
  - Admin / ops endpoints (refund, ban, override) must check role.
- **security.md Item 24 — Image processing via library bindings (sharp/libvips); never shell to ImageMagick:** Mandatory
  - HIGHER-EMPHASIS: marketplaces process huge volumes of seller-uploaded listing photos. ImageTragick 2016 lesson is acute.
- **security.md Item 27 — Append-only audit log for security events:** Mandatory
  - HIGHER-EMPHASIS: financial transactions need full audit trail; PCI evidence; dispute evidence; chargeback evidence.
- **security.md Item 29 — Webhook signature verification (HMAC-SHA-256, timestamp tolerance 300s, constant-time):** Mandatory
  - HIGHEST-EMPHASIS: Stripe Connect / Adyen MarketPay webhooks drive payment / payout state — forged webhooks = direct financial loss.
- **security.md Item 33 — Encryption at rest for sensitive data (AES-256-GCM via cloud KMS):** Mandatory
  - Bank account numbers (sellers' payout accounts), tax IDs, KYC documents.
- **security.md Item 34 — MFA support (TOTP minimum, recovery codes, step-up for admin):** Mandatory
  - Highest-emphasis: account-takeover of a seller account = direct financial fraud (changing payout bank account). Step-up MFA on payout-bank-account-change is critical.
- **security.md Item 46 — HIBP compromised-password check on register/reset:** Mandatory
  - Same as B2C; consumer + seller account takeover.
- **security.md Item 47 — CSRF protection for cookie-authenticated endpoints:** Mandatory
- **security.md Item 48 — HTTP request smuggling, host-header, cache-key hardening:** Mandatory
- **security.md Item 50 — DMARC + SPF + DKIM:** Mandatory
- **security.md Item 51 — Subresource Integrity:** Mandatory
- **security.md Item 52 — Test-data PII hygiene:** Mandatory
- **security.md Item 38 — WebAuthn / passkeys for high-value accounts:** Conditional-trigger:high-value-accounts (fires for marketplace seller accounts handling significant payouts)
- **security.md Item 40 — GDPR data export and deletion endpoints:** Conditional-trigger:EU-customers (fires immediately)
- **security.md Item 41 — Cookie consent and pre-consent tracking blocking:** Conditional-trigger:EU-traffic
- **security.md Item 35 — NoSQL injection sanitization:** Conditional-trigger:document-store
- **security.md Item 36 — XML external-entity (XXE) hardening:** Conditional-trigger:XML-parsing
- **security.md Item 37 — mTLS between internal services:** Conditional-trigger:zero-trust
- **security.md Item 39 — License scanning:** Conditional-trigger:proprietary-distribution
- **security.md Item 49 — Prompt injection / LLM input-output handling:** Conditional-trigger:LLM-on-user-path
- **security.md Item 42 — Third-party penetration test:** F&D — flips Mandatory before SOC 2 / PCI Level 1 / first enterprise contract
  - Higher-emphasis for marketplace because PCI scope (even when minimized via Connect/MarketPay) and regulatory scrutiny are higher.
- **security.md Item 43 — Public bug-bounty program:** F&D — flips earlier for marketplace given financial-fraud surface
- **security.md Item 44 — HSM-backed key custody:** F&D
- **security.md Item 45 — BYOK:** F&D

### DevOps (45 items active)

- **devops.md Items 1–37 (full Mandatory set):** Mandatory
- **devops.md Item 24 — Cloud secret manager at runtime:** Mandatory
  - Stripe Connect platform key, Adyen API key — 90-day rotation per conflict B6.
- **devops.md Item 27 — Private subnets for compute:** Mandatory
  - PCI scope minimization at network layer.
- **devops.md Item 30 — WAF + provider-managed DDoS:** Mandatory
- **devops.md Item 49 — Feature-flag rollout mechanics:** Mandatory
- **devops.md Item 50 — DSN / connection-string hygiene:** Mandatory
- **devops.md Item 51 — Pinned third-party GitHub Actions:** Mandatory
- **devops.md Item 52 — Domain registrar lock + auto-renewal:** Mandatory
- **devops.md Item 53 — Out-of-band status page:** Mandatory
- **devops.md Item 38 — Pod anti-affinity / topology-spread:** Conditional-trigger:multi-AZ
- **devops.md Item 39 — Canary releases with automated rollback signal:** Conditional-trigger:DAU-≥-10k
- **devops.md Item 40 — Multi-region active-passive failover:** Conditional-trigger:99.95%+-SLA-or-international-marketplace
- **devops.md Item 41 — Drift detection:** Conditional-trigger:multi-engineer-team
- **devops.md Item 42 — Anonymized prod-shape staging data refresh:** Conditional-trigger:integration-bugs (fires for marketplace given complex data shapes)
- **devops.md Item 43 — Off-cloud backup copy:** Conditional-trigger:single-cloud-blast-radius-concern (fires immediately for marketplace given financial data)
- **devops.md Item 44 — Ephemeral preview environments per PR:** Conditional-trigger:design-review-friction
- **devops.md Item 45 — License scanning:** Conditional-trigger:proprietary-distribution
- **devops.md Item 46 — Service mesh:** F&D
- **devops.md Item 47 — GitOps:** F&D
- **devops.md Item 48 — Progressive delivery platform:** F&D

### SRE (44 items active)

- **sre.md Items 1–34 (full Mandatory set):** Mandatory
- **sre.md Item 47 — Region-staggered config and control-plane rollout:** Mandatory
- **sre.md Item 14 — Business metrics + anomaly detection:** Mandatory
  - HIGHER-EMPHASIS: bookings-per-hour, payment-success-rate, payout-success-rate, dispute-rate — anomaly alerts catch outages technical SLOs miss. A drop in payment-success-rate while infra looks healthy = upstream payment provider degradation.
- **sre.md Item 1 — Define SLIs as ratios over valid events per critical user journey:** Mandatory
  - HIGHER-EMPHASIS: marketplace SLIs are journey-based — booking-conversion-rate, search-to-listing-click-rate. Service-uptime SLIs alone miss the funnel.
- **sre.md Item 35 — Deterministic log sampling:** Conditional-trigger:log-volume-cost-pressure
- **sre.md Item 36 — Tail-based trace sampling:** Conditional-trigger:trace-volume-cost-pressure
- **sre.md Item 38 — Quarterly DR drill against actual backup restore:** Conditional-trigger:enterprise-SLA-or-data-loss-existential (fires immediately — financial data)
- **sre.md Item 39 — Cost anomaly alerts:** Conditional-trigger:cloud-spend-≥-$1k/mo
- **sre.md Item 40 — Real-User Monitoring (RUM):** Conditional-trigger:web-frontend-with-perf-impact (fires immediately — perf affects conversion)
- **sre.md Item 41 — Source maps uploaded:** Conditional-trigger:Sentry-or-equivalent
- **sre.md Item 42 — Quarterly capacity planning:** Conditional-trigger:autoscaling-saturated
- **sre.md Item 46 — Observability stack independence:** Conditional-trigger:Roblox-class-cascade-risk
- **sre.md Item 37 — Continuous synthetic load:** Conditional-trigger:low-natural-traffic-on-critical-paths (fires for payout / dispute / KYC paths)
- **sre.md Item 43 — Chaos engineering program:** F&D
- **sre.md Item 44 — Pager rotation infrastructure:** F&D — flips immediately
- **sre.md Item 45 — Documented on-call compensation policy:** F&D

### QA (37 items active)

- **qa.md Items 1–28 (full Mandatory set):** Mandatory
- **qa.md Item 40 — Test-data PII hygiene enforcement:** Mandatory
- **qa.md Item 15 — Test transaction semantics (isolation level, deadlock retry, idempotency replay):** Mandatory
  - HIGHER-EMPHASIS: payment + booking invariants need SERIALIZABLE retry tests; idempotency-replay test for double-booking defense.
- **qa.md Item 30 — Backward-compatibility test for every public-API schema change:** Conditional-trigger:public-API-with-customer-integrations (fires immediately for marketplace partner API)
- **qa.md Item 32 — Load testing pre-launch + smoke load:** Conditional-trigger:performance-SLA (fires immediately)
- **qa.md Item 33 — DAST baseline scan:** Conditional-trigger:public-API + compliance-program
- **qa.md Item 34 — Consumer-driven contract tests:** Conditional-trigger:≥2-independently-deployed-services (fires for marketplace with partner ecosystem + frontend split)
- **qa.md Item 35 — Synthetic monitors as continuous test layer:** Conditional-trigger:critical-paths-with-low-traffic (fires for payout / refund / dispute paths)
- **qa.md Item 29 — Anonymization pipeline:** Conditional-trigger:prod-shape-data-needed (fires immediately for marketplace given complex data)
- **qa.md Item 31 — Visual regression testing:** Conditional-trigger:brand-critical-UI
- **qa.md Item 36 — Keyboard navigation + screen-reader audit:** Conditional-trigger:WCAG-contracted
- **qa.md Item 37 — Mutation testing:** F&D
- **qa.md Item 38 — Chaos engineering (cross-reference):** F&D
- **qa.md Item 39 — Quarterly rollback drill (cross-reference):** F&D — flips Mandatory immediately given financial-state machine

## Conditional items NOT triggered for this profile

- **architect.md Item 33 — CQRS:** Sometimes fires for marketplaces with separate read-model for browse/search; defer until it's clearly needed.
- **architect.md Item 34 — GraphQL gateway (BFF):** Triggers only with 3+ frontend clients.
- **architect.md Item 35 — Event sourcing:** Sometimes fires for marketplaces given audit needs; typically deferred.
- **security.md Item 35 — NoSQL injection sanitization:** Default Postgres.
- **security.md Item 39 — License scanning:** SaaS-only.

## Profile-specific emphasis

**Idempotency + saga + audit trail = the marketplace stack.** architect Item 8 + Item 30 (saga) + backend Item 1 + security Item 27 (append-only audit log) form the core defense against double-charge / lost-payout / accounting-divergence. The Stripe Connect platform model exists precisely because building this from scratch is multi-year work. Use it; build the marketplace logic on top of the saga; never let an LLM-generated direct-DB-write skip the saga — that's how you ship financial bugs.

**The authorization matrix is the multi-headed hydra.** security Item 6 (BOLA / IDOR) is the canonical OWASP API Top 10 #1 for marketplaces because every entity (Listing, Booking, Message, Review, Payout, Dispute) has 3-5 distinct role contexts. `/api/listings/123` looks the same to LLM-generated code regardless of whether the caller is the listing owner, an interested buyer, the platform ops team, or a partner API consumer. Each route needs an explicit, tested authorization path per role. Auto-generated route handlers are the worst-case for this pattern.

**Two-sided notifications are an afterthought trap.** Booking confirmed → email both sides. Message received → notify the other side, not the sender. Dispute filed → notify counterparty AND ops. LLM-generated code typically notifies only one side because the tutorial pattern is single-user. The `Notifier` port (architect Item 25) needs explicit semantic for "who is the recipient set" per event type.

**PCI scope minimization via Connect / MarketPay, not via custom escrow.** The path-of-least-resistance for an LLM-generated marketplace is to build a custom escrow model — receive payments to your account, hold for fulfillment, transfer out. This puts your entire business in PCI scope and creates regulatory exposure. Stripe Connect, Adyen MarketPay, PayPal Marketplaces all exist to handle this; architect Item 24 (build-vs-buy: payments) is non-negotiable for marketplaces.

**Highest-leverage items for this profile:** security Item 6 (BOLA) → architect Item 8 + backend Item 1 (idempotency) → architect Item 30 (saga engine) → security Item 29 (webhook HMAC for payout events) → architect Item 24 + 25 (build-vs-buy: payments + notifications).

## Skip / not-applicable items

- **architect.md Item 35 — Event sourcing** — V2 complexity; saga engine + audit log usually suffices.
- **security.md Item 44 — HSM-backed key custody** — only fires for highly regulated marketplaces (e.g., financial securities).

V1 gaps (re-stated): trust & safety items (fraud detection, listing moderation, sanctions screening, KYC/KYB), escrow / payout state machine guidance, two-sided rating + reputation, search ranking / matching algorithm. All deferred to V2 marketplace.md role.

<!-- PROFILE COMPLETE -->

---
type: prompt-template
template: profile-marketplace
profile: marketplace
approx_tokens: 2200
fits_in: any LLM
v1_gaps_flagged: 4
generated_at: 2026-05-02
---

# Marketplace (Multi-Sided Platform with Payments) Profile Prompt

> Platform connecting two or more user types (buyers/sellers, hosts/guests, riders/drivers) with payments flowing between them, often with escrow/split/payout. Examples: Airbnb, Etsy, Upwork, Fiverr, Reverb. V1 GAPS flagged for marketplace-specific concerns.

---

BEGIN PROMPT

You are a senior staff engineer reviewing a marketplace product plan against production-grade engineering practices for this profile (multi-sided, payments via Stripe Connect / Adyen MarketPay, GDPR + likely PCI-scoped). For each item: addressed (with one-line note) OR missing (with one-line suggestion). Refuse to soften.

## CONTEXT

```yaml
project_name: ___
one_line: ___
sides: ___                                 # buyer/seller | host/guest | rider/driver | freelancer/client | etc.
payment_processor: ___                     # Stripe Connect | Adyen MarketPay | PayPal Marketplaces | custom (NOT recommended)
payment_flows: ___                         # buy-now | escrow | split | scheduled-payout
geographic_reach: ___                      # global = GDPR + multi-currency + tax fires
expected_GMV_12mo: ___
plan_status: ___
```

## V1 GAPS (marketplace-specific) — flag these but accept them in V1

These four concerns have NO covering item in V1. Treat as known-unsafe defaults:

1. **Trust & safety items** — fraud detection scoring, account-takeover-via-account-recovery defense beyond MFA, listing moderation queue, transaction dispute / chargeback workflow, sanctions screening (OFAC, EU sanctions), KYC/KYB beyond payment-processor.
2. **Escrow / payout / split state machine** — held-funds visibility, dispute holds, partial-refund accounting, multi-currency conversion at payout time, 1099 / tax-form generation. Closest is architect 30 (saga engine) but no marketplace-specific guidance.
3. **Two-sided rating + reputation** — bilateral review with simultaneous-reveal mechanics, fake-review detection, reputation portability/recovery, reputation-as-collateral.
4. **Search ranking + matching algorithm** — buyer-search relevance, seller-discovery (boost, freshness), seller-buyer matching for two-sided active matching (Uber-style dispatch).

## PROFILE-SPECIFIC EMPHASIS

For marketplace, the keystone items are:

1. **Idempotency + saga + audit trail = the marketplace stack.** architect 8 + 30 + backend 1 + security 27 form the core defense against double-charge, lost-payout, accounting-divergence. Stripe Connect platform model exists precisely because building this from scratch is multi-year.
2. **Authorization matrix is the multi-headed hydra.** security Item 6 (BOLA / IDOR) is the canonical OWASP API Top 10 #1 for marketplaces because every entity (Listing, Booking, Message, Review, Payout, Dispute) has 3-5 distinct role contexts. Auto-generated route handlers are worst-case for this.
3. **Two-sided notifications are afterthought trap.** Booking confirmed → email both sides. Message received → notify other side, not sender. Dispute filed → notify counterparty AND ops. LLM-generated code typically notifies only one side.
4. **PCI scope minimization via Connect/MarketPay, not custom escrow.** Path-of-least-resistance is custom escrow → entire business in PCI scope. Architect 24 is non-negotiable.
5. **Highest-leverage items:** security 6 (BOLA) → architect 8 + backend 1 (idempotency) → architect 30 (saga engine) → security 29 (webhook HMAC for payout events) → architect 24+25 (build-vs-buy: payments + notifications).

## REQUIREMENTS — Mandatory items for marketplace profile

### Architecture

- Stateless service tier (Item 1).
- UUID v7 PKs (Item 2) — auto-increment leaks listing/order volume to scrapers.
- Multi-tenant model decided Day 1 (Item 3) — marketplace tenancy is unusual: per-seller scoping is partial, buyers are global, transactions cross both. Decide explicitly.
- Repository pattern (Item 4).
- Hexagonal layout (Item 5).
- Configuration via env vars validated at startup (Item 6).
- Pure-core / impure-shell (Item 7).
- **Idempotency-Key as architectural commitment (Item 8) — HIGHEST EMPHASIS:** every payment / booking / payout request idempotent. Double-charge = chargeback + lost trust.
- API versioning Day 1 (Item 9) — partner/merchant API critical.
- Backward-compatibility contract (Item 10).
- **Bounded contexts mapped before code (Item 11) — HIGHEST EMPHASIS Architect:** buyer-side, seller-side, payment-side, search/discovery, messaging, dispute-resolution, payout — distinct contexts diverging fast.
- Sync vs async boundary (Item 12) — payment auth sync; payout disbursement async; booking confirm async.
- Transactional outbox (Item 13) — booking-state and notification-stream cannot diverge.
- Vendor-agnostic object storage adapter (Item 14) — listing photos / KYC documents.
- No shared database between bounded contexts (Item 15) — buyer/seller schemas not cross-queried directly.
- API style decided per surface (Item 16).
- Read/write separation marker (Item 17) — buyer browse traffic dwarfs writes; replica routing critical.
- Caching at repository boundary (Item 18) — listing cache, search-result cache; tenant-scoped per seller for seller-data.
- Region-aware data model (Item 19) — international + tax jurisdiction.
- Domain error taxonomy (Item 20).
- Bulkhead pattern (Item 21).
- Circuit breaker on every outbound call (Item 22).
- Build-vs-buy: auth bought (Item 23).
- **Build-vs-buy: payments bought (Item 24) — HIGHEST EMPHASIS:** Stripe Connect / Adyen MarketPay / PayPal Marketplaces — PCI scope minimization. Data model holds REFERENCES, never card data. Custom escrow puts entire business in PCI scope.
- Build-vs-buy: notifications behind Notifier port (Item 25) — bilateral notifications semantic ("who is the recipient set" per event type).
- Job queue contract (Item 26).
- Schema-defined contracts at every boundary (Item 27).
- ADR discipline (Item 28).
- Configuration tier (Item 29).
- Kill-switch / feature-flag commitment (Item 39) — per-region launch, per-seller-segment kill switch.
- **Workflow / saga engine (Item 30) — effectively-Mandatory.** Booking → payment-auth → fulfillment-window → completion → payout-scheduled → payout-disbursed is multi-step saga with compensation paths. Temporal / Step Functions / outbox-driven saga.

### Backend

- **Idempotency-Key (Item 1) — HIGHEST EMPHASIS Backend:** Stripe's idempotency-key is the de-facto standard; same contract on your side.
- Schema validation at boundary (Item 2).
- Per-call timeout (Item 3).
- Retries with capped backoff + full jitter (Item 4).
- Cursor-based pagination (Item 5) — browse/search results.
- Hard cap on page size (Item 6).
- **Filter, sort, projection allowlist (Item 7) — HIGHER EMPHASIS:** marketplace search has many filters; allowlist + composite indexes prevent unindexed-sort attacks.
- Consistent response envelope (Item 8).
- RFC 9457 Problem Details (Item 9).
- Strict 4xx vs 5xx (Item 10).
- Rate limiting at API edge (Item 11) — per-IP for browse, per-account for write actions; scraper defense for public listings.
- **Webhook receivers (Item 12) — HIGHER EMPHASIS:** Stripe Connect, Adyen, payment-method-update, dispute events drive booking-state machine.
- Inline-vs-async work threshold (Item 13).
- Optimistic locking (Item 14) — two buyers booking same slot simultaneously.
- URL-prefix versioning + Sunset (Item 15).
- Request-ID/Trace-ID propagation (Item 16).
- Graceful shutdown on SIGTERM (Item 17).
- Liveness vs readiness probes (Item 18).
- Per-vendor adapter (Item 19).
- Bulk operations 207-style (Item 20) — seller dashboards: bulk listing edit, bulk price update.
- N+1 prevention via DataLoader (Item 21) — search result list with seller info + rating + photos = N+1 disaster.
- Pre-signed URL uploads (Item 22) — listing photos, KYC documents.
- Body size limits per route (Item 23).
- Request-deadline propagation (Item 24).
- Content-Type / Accept enforcement (Item 25).
- Retry budgets (Item 26).
- Slow-client / connection-level limits (Item 27).
- ReDoS protection (Item 38).
- Tenant-scoped cache keys (Item 39) — seller-private data per-seller cache; cross-seller leak = competitive intelligence breach.
- **Circuit breaker (Item 28) — Conditional fires immediately** (Stripe, Adyen, payment-providers, identity-verification, SMS, fraud-scoring).
- Outbound webhook delivery system (Item 30) — fires for marketplaces with partner integration API.
- Long-running async (Item 31) — KYC verification, bulk export, dispute investigation.
- Cache-Control + ETag (Item 33) — fires immediately for listing pages.

### Database

- Full Mandatory set 1-33 + Item 20 (read replicas).
- Item 14 (JSONB) — listing attributes vary by category.
- **Item 23 (DB constraints) — emphasis on EXCLUDE constraint for booking time-slot non-overlap (`tstzrange + EXCLUDE USING gist`)** — only schema-level enforcement is collision-safe.
- Item 24 (idempotent INSERTs ON CONFLICT) — webhook handlers use this for payment-event replay safety.
- Item 25 (hot-row avoidance) — listing view-counts / favorite-counts.
- Item 27 (partitioning) — transaction history, message history, audit log all grow forever.
- Item C7 (break-glass DB access) — fires immediately given PII + financial data.

### Security — densest role for marketplace

- Full Mandatory set 1-34, 46, 47, 48, 50, 51, 52.
- **Item 6 (BOLA / IDOR) — HIGHEST EMPHASIS:** Listing, Booking, Message, Review, Payout, Dispute each have 3-5 distinct role contexts. Per-route per-role authorization tested explicitly.
- Item 7 (function-level auth) — admin/ops endpoints (refund, ban, override) check role.
- Item 24 (image processing via library bindings) — HIGHER EMPHASIS: huge volumes of seller-uploaded listing photos; ImageTragick lesson acute.
- Item 27 (audit log) — HIGHER EMPHASIS: financial transactions need full trail; PCI evidence; dispute evidence.
- **Item 29 (webhook HMAC verification) — HIGHEST EMPHASIS:** Stripe Connect / Adyen MarketPay webhooks drive payment / payout state — forged webhooks = direct financial loss.
- Item 33 (encryption at rest) — bank account numbers (sellers' payout accounts), tax IDs, KYC documents.
- Item 34 (MFA + step-up for admin) — account-takeover of seller = direct financial fraud (changing payout bank account). Step-up MFA on payout-bank-account-change critical.
- Item 38 (passkeys for high-value seller accounts) — Conditional fires.
- Item 40 (GDPR endpoints) — Conditional fires immediately.
- Item 47 (CSRF) — Mandatory.
- F&D Item 42 (pen test) — flips earlier for marketplace given PCI scope and regulatory scrutiny.

### DevOps

- Full Mandatory items 1-37, 49-53.
- Item 27 (private subnets) — PCI scope minimization at network layer.
- Item 24 (secret manager) — Stripe Connect platform key, Adyen API key; 90-day rotation.
- Item 30 (WAF + DDoS).
- Item 43 (off-cloud backup) — Conditional fires immediately for marketplace given financial data.

### SRE

- Full Mandatory set 1-34, 47.
- **Item 14 (business metrics + anomaly) — HIGHER EMPHASIS:** bookings-per-hour, payment-success-rate, payout-success-rate, dispute-rate. Drop in payment-success while infra healthy = upstream provider degradation.
- Item 1 (SLIs as ratios per critical user journey) — HIGHER EMPHASIS: marketplace SLIs are journey-based (booking-conversion-rate, search-to-listing-click).
- Item 38 (DR drill) — Conditional fires immediately (financial data).
- Item 40 (RUM) — Conditional fires immediately (perf affects conversion).
- Item 37 (continuous synthetic load) — fires for payout / dispute / KYC paths.
- F&D Item 44 (pager rotation) — flips immediately.

### QA

- Full Mandatory set 1-28, 40.
- **Item 15 (test transaction semantics) — HIGHER EMPHASIS:** payment + booking invariants need SERIALIZABLE retry tests; idempotency-replay test for double-booking defense.
- Item 30 (backward-compat for public-API) — Conditional fires immediately for partner API.
- Item 32 (load testing) — Conditional fires immediately.
- Item 33 (DAST baseline) — fires for compliance program.
- Item 34 (consumer-driven contracts) — fires for partner ecosystem + frontend split.
- Item 35 (synthetic monitors) — fires for payout / refund / dispute paths.
- Item 29 (anonymization pipeline) — fires immediately given complex data.
- Item 39 (rollback drill) — flips Mandatory immediately given financial-state machine.

## NUMERICAL CONTRACTS

| Concept | Canonical value |
|---|---|
| Idempotency-Key TTL | 24h |
| Idempotency-Key body-hash | SHA-256 |
| Liveness handler timeout | <2s |
| terminationGracePeriodSeconds | ≥30s |
| Webhook timestamp tolerance | 300s |
| Vuln-scan severity gate | BLOCK on HIGH+CRITICAL with fix |
| Secret rotation (Stripe Connect, Adyen) | 90 days |

## ANTI-PATTERNS specific to marketplace

- Custom escrow holding payments in your account → entire business in PCI scope; use Stripe Connect / Adyen MarketPay.
- No HMAC verification on payout webhook → forged webhook = direct financial loss.
- No EXCLUDE constraint on booking time-slot → two buyers book same slot; race condition.
- No idempotent INSERT for payment events (no ON CONFLICT) → webhook replay creates duplicate payments.
- BOLA on /api/listings/:id (no per-role check for buyer vs seller vs ops vs partner) → competitive intelligence leak.
- One-sided notification on bilateral event → only one party informed of booking-confirmed.
- No optimistic locking on booking row → two buyers' simultaneous booking both succeed.
- No step-up MFA on payout-bank-account-change → account-takeover = direct fraud.
- ImageMagick shell-out for listing photo resize → ImageTragick RCE.
- No audit log for refund/ban/override admin actions → no path to "who did what when".
- Saga as ad-hoc compensation code in handlers → use durable saga engine (Temporal / Step Functions).
- No per-seller cache key prefix → competitive intelligence leak.

## OUTPUT FORMAT

### Section 1 — Items addressed

- `[domain.item N] [name]: [how, 10-25 words]`

### Section 2 — Items missing

- `[domain.item N] [name]: [minimum addition, 15-30 words]`

### Section 3 — V1 gap acknowledgment

List which of the 4 V1 gaps your project will encounter (trust & safety, escrow state machine, two-sided rating, search/matching) and how you plan to address them in absence of a covering V1 item.

### Section 4 — Conditionals fired immediately for marketplace

architect 30 (saga engine), backend 28 (circuit breaker), backend 30 (outbound webhooks if partner API), backend 33 (Cache-Control), security 40 (GDPR), database C7 (break-glass), devops 43 (off-cloud backup), sre 38 (DR drill), sre 40 (RUM), qa 30/32/33/34/35/39.

### Section 5 — Top 5 highest-leverage items for marketplace

Profile baseline ranking: 1. BOLA (security 6) → 2. idempotency (architect 8 + backend 1) → 3. saga engine (architect 30) → 4. webhook HMAC for payout (security 29) → 5. build-vs-buy: payments + notifications (architect 24+25). Adjust if CONTEXT changes the ranking.

### Section 6 — Cascade risk

Particular for marketplace: Cascade B (Stripe webhook integration) is the dominant risk. Cascade A (Express tutorial scaffold) and Cascade C (migration that took DB down) also material.

### Section 7 — Verdict

SHIP-AS-IS | REWORK-FOR-MVP | RESTART-PLAN — one sentence why.

END PROMPT

<!-- PROMPT profiles/marketplace.md COMPLETE -->

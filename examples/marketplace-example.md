# Worked Example — BoardSwap (Marketplace)

A walkthrough of using `vibecodingisold` for a fictional peer-to-peer board game rental marketplace. **Important honesty up front:** the V1 marketplace profile activates 246 items but explicitly flags 4 categories of marketplace-specific concerns that no V1 role file covers. This example walks the dense Stripe Connect + saga + BOLA backbone where the profile excels, then is honest about the trust/safety, escrow/payout-state-machine, two-sided-rating, and search-ranking work the founder still owns manually. Read `b2b-saas-example.md` first if you want the dense ~95%-coverage case; this is the better demo for the case where V1 names its own gaps.

---

## The product

**BoardSwap** is a two-sided marketplace where private board game collectors (lenders) rent out games to other hobbyists (renters) for a 7- or 14-day window. Renters pay a per-rental fee + a refundable deposit; BoardSwap keeps a 15% platform fee; lenders are paid out weekly via Stripe Connect Express. EU+US Day 1, web-first (mobile companion is a V1.2 candidate), 5k-50k active users per side at the 18-month mark, GDPR + CCPA + Stripe Connect compliance regime. Single technical co-founder (full-stack, ex-payments-team), one part-time community manager.

This is a textbook marketplace — payments flow *through* the platform with escrow + split + payout, not just regular checkout. We pick the `marketplace` profile and walk it through.

---

## Step 1 — Filling the Context Profile

```yaml
project_name: BoardSwap
project_type: marketplace
primary_stack: TypeScript+Node
data_store: Postgres
deployment_target: Hetzner             # cost-conscious; revisit at $30k MRR
expected_scale: 5k-50k active users per side, ~3k rentals/month at month 18
compliance: GDPR, CCPA, PCI scope minimization via Stripe Connect Express
auth_model: cookie-session             # web dashboard; mobile companion deferred
multi_region: no                       # single EU region (Hetzner Helsinki); US served from EU Day 1, US PoP added when LCP suffers
mobile_companion: no                   # V1.2 candidate
llm_integration: no                    # V1; optional internal-only listing-moderation scoring in V1.x
```

The profile is anchored. Every downstream item is evaluated against this context.

---

## Step 2 — Activating the marketplace profile

Read `core/profiles/marketplace.md` (or invoke `/vibecodingisold:init --profile marketplace` via the Claude Code plugin). The profile activates **246 of the 314 items** as Mandatory or actively-triggered Conditional. The skipped 68 are split across not-applicable items (NoSQL injection — Postgres only), enterprise-tier F&D items (HSM Item 44, BYOK Item 45, multi-region active-active Item 32 deferred to international expansion), and CQRS/event-sourcing complexity (architect Items 33 + 35) deferred until the saga + audit log clearly cannot carry the load.

The keystone items for this profile:

- **architect.md Item 30** — Workflow / saga engine. The rental flow (hold deposit → confirm pickup → return-window → release deposit → schedule payout → disburse payout) is a 6-step saga with compensation paths at every step. Built on Temporal or a custom outbox-driven saga; never a pile of cron jobs.
- **architect.md Item 8** + **backend.md Item 1** — Idempotency-Key on every state-changing route, 24h TTL, SHA-256 body hash, 8-128 char key. Double-charging a renter on a flaky retry = chargeback + lost trust. Non-negotiable.
- **architect.md Item 11** — Bounded contexts mapped before code. Buyer-side (browse/rent), Seller-side (list/inventory/payouts), Payment-side (Stripe Connect adapter), Search/Discovery, Messaging, Dispute-Resolution — six contexts with hard boundaries.
- **backend.md Item 12** + **security.md Item 29** — Webhook receivers with HMAC verification (constant-time compare, 300s timestamp tolerance), idempotent on Stripe `event_id`, fast 2xx within 5s. Stripe Connect fires `account.updated`, `charge.captured`, `transfer.created`, `payout.paid`, `application_fee.created`, `payment_intent.succeeded`, `charge.dispute.created` — all drive saga state.
- **security.md Item 6** — Object-level authorization (BOLA / IDOR prevention). Marketplace has Listing, Booking, Message, Review, PayoutAccount, Dispute as entities and 4-5 distinct role contexts each (lender-of, renter-of, ops, partner-API-consumer). The OWASP API Top 10 #1 vulnerability for marketplaces. Auto-generated route handlers are the worst-case for this.
- **database.md Item 19** — Shard key chosen Day 1, even on single shard. Marketplace shard key is non-trivial: per-lender (concentrates booking-write hotspot on popular lenders), per-renter (random distribution but kills lender-dashboard locality), or per-region (cleanest for international expansion). Documented in ADR-0003.
- **security.md Item 34** — MFA support, with **step-up MFA for payout-bank-account changes** (the lender-account-takeover attack: change payout bank, drain pending payouts).
- **database.md Item 23** — `EXCLUDE USING gist` constraint for booking time-window non-overlap. Application-layer collision-detection alone races; only the schema-level constraint is collision-safe.

**Items explicitly skipped or deferred:**

- `security.md Item 35` (NoSQL injection) — skipped, Postgres-only.
- `architect.md Item 32` (Multi-region active-active) — deferred, single-region Day 1; F&D when US LCP regression mandates a US PoP.
- `database.md Item C1` (Schema-per-tenant) — deferred, sellers share infra (matches the marketplace.md profile note "F&D — typically does NOT fire").
- `security.md Item 44` (HSM) and Item 45 (BYOK) — deferred, F&D when first regulated-vertical contract demands it.
- `architect.md Item 33` (CQRS) and Item 35 (event sourcing) — deferred, saga + append-only audit log carry the load until they clearly cannot.

---

## Step 2b — Honest about V1 gaps

**Critical honesty section.** The marketplace profile flags 4 categories of marketplace-specific concerns that NO V1 role file covers. The 246 active items handle the engineering substrate; the founder owns these four manually.

**Gap 1 — Trust & safety.** No V1 item covers fraud-detection scoring (synthetic identities, stolen-card use, bust-out fraud), account-takeover defense beyond MFA (account-recovery social engineering, SIM-swap defense), listing moderation queue (scam listings, prohibited items, IP infringement), transaction dispute / chargeback workflow beyond Stripe's defaults, sanctions screening (OFAC, EU consolidated list — required for any platform moving funds across jurisdictions), or KYC/KYB beyond what Stripe Connect Express provides. **Founder's job for BoardSwap:** stand up Sift or Stripe Radar Rules for transaction scoring; build a `listings_pending_moderation` queue with three-state lifecycle (auto-approved / human-review / rejected) and concrete rejection-reason taxonomy; integrate Plaid IDV or Persona for renter identity verification on first rental; document an internal ops runbook for chargeback evidence-gathering against Stripe's response deadlines (typically 7-21 days). None of this is auto-generated.

**Gap 2 — Escrow / payout / split state machine.** `architect.md Item 30` (saga engine) is the closest V1 item — it gives BoardSwap the saga primitive — but no V1 item specifies the marketplace-specific saga logic: held-funds visibility per lender ("$143 pending release on 2026-05-12"), dispute-hold rules (when a renter files a dispute, the deposit-release pauses pending resolution), partial-refund accounting (renter returns game late: 50% deposit forfeit, calculated and split correctly), multi-currency conversion at payout time (EU lender renting to US renter), 1099-K / DAC7 tax-form generation thresholds. **Founder's job for BoardSwap:** design the explicit state-diagram for `BookingFinancialState` (Held → Captured → Released → PayoutScheduled → PayoutDisbursed, plus Disputed/Refunded/PartiallyRefunded branches), document each transition's idempotency semantics, decide DAC7 reporting threshold (EU: €2k or 30 transactions/year), build the lender-facing "earnings ledger" view manually.

**Gap 3 — Two-sided rating + reputation.** No V1 item covers bilateral review systems with simultaneous-reveal mechanics (both sides submit before either side sees the other's rating, which prevents retaliation), fake-review detection (cluster analysis, IP-pair patterns, account-age weighting), reputation portability (a renter's score in BoardSwap context — does it survive an account email change?), or reputation-as-collateral (high-rep lenders allowed shorter payout holds). **Founder's job for BoardSwap:** design the schema (`reviews` table with `target_user_id`, `author_user_id`, `booking_id` FK so reviews are anchored to actual transactions; `released_at` column for simultaneous-reveal); pick reveal mechanics (14-day window for both to submit, then both publish atomically); build a manual fake-review-flag queue.

**Gap 4 — Search ranking + matching.** No V1 item covers search relevance, seller-discovery boosts (freshness boost for new lenders, geographic-proximity weighting), filter-and-facet UX, or two-sided active matching. **Founder's job for BoardSwap:** Day-1 placeholder is "manual ranking by `listing.created_at DESC` + simple Postgres `tsvector` full-text on title + game-publisher"; explicit V1.x roadmap item for migrating to Typesense or Meilisearch when the placeholder visibly hurts conversion.

These gaps are not editorial gloss — they are real engineering surface that vibecodingisold V1 does not cover. The 246 items dramatically reduce the planning gap; they do not eliminate it for marketplaces.

---

## Step 3 — Feeding the AI tool

The technical co-founder uses Claude Code with the GSD workflow:

1. `/vibecodingisold:init --profile marketplace` — loads the 246-item profile slice as planning context.
2. `/gsd:new-project BoardSwap` — sets up `.planning/` with PROJECT.md.
3. `/gsd:plan-milestone-gaps M1-foundation` — Claude generates the M1 plan addressing every Mandatory item or explicitly justifying deferral, *and* surfaces the 4 V1 gaps as separate `manual-decision-required` items in the plan rather than silently skipping them.

What follows is the abbreviated plan.

---

## Step 4 — The plan AI produced (with vibecodingisold)

### Phase 1 — Repo, IaC, secrets, base infra

- Init monorepo (apps/api, apps/web, packages/contracts) with `pnpm` workspaces and committed lockfile (**security.md Item 31, devops.md Item 6**).
- Hetzner Cloud project, Helsinki region; Terraform module owns network, instance, managed Postgres (**devops.md Item 21+22+27+35**).
- Doppler for runtime secret delivery; Stripe Connect platform key + Adyen evaluation key + Plaid IDV key all live there with 90-day rotation (**devops.md Item 24, security.md Item 19+20**).
- GitHub Actions OIDC federation with Hetzner — no long-lived API tokens in CI (**devops.md Item 7**).
- Branch protection on `main`; required status checks for lint, typecheck, test, build, scan (**devops.md Item 1+4**).
- Conventional Commits + automated SemVer + changelog (**devops.md Item 3**).
- gitleaks pre-commit + GitHub secret push protection (**security.md Item 19, qa.md Item 26**).
- **ADR-0001:** Hetzner-over-AWS rationale + Stripe-Connect-over-Adyen rationale (**architect.md Item 28**).

### Phase 2 — Bounded contexts, hexagonal layout, region-aware data

- Hexagonal layout per bounded context: `apps/api/src/{listings,bookings,payments,messaging,disputes,identity}/` with `domain/` importing only from itself (**architect.md Item 5+11+15**).
- Repository pattern: every aggregate gets a typed repo wrapping Drizzle ORM; routes hold zero SQL (**architect.md Item 4**).
- **UUID v7 primary keys everywhere.** No auto-increment — leaks listing volume / order volume to scrapers, that's competitive intel (**architect.md Item 2, database.md Item 1**).
- `tenant_id` is unusual for marketplaces — buyers are global, sellers are scoped, transactions cross both. ADR-0003 commits to per-`lender_id` tenant scoping for seller-private data (lender dashboard, payout history) and global scope for buyer-facing reads (browse, search) (**architect.md Item 3+19, database.md Item 9+19**).
- Configuration validated at startup via `envalid`; missing env crashes boot (**architect.md Item 6, devops.md Item 33**).
- Pure-core / impure-shell: `Clock`, `Random`, `Stripe`, `Plaid` injected as ports (**architect.md Item 7, qa.md Item 21+22**).
- Domain error taxonomy: typed errors at boundaries, mapped to RFC 9457 problem-details at routes (**architect.md Item 20, backend.md Item 9**).
- **No shared database between bounded contexts** — listings context cannot directly query payments tables; cross-context reads via API or events (**architect.md Item 15**).

### Phase 3 — API contract and core endpoints

- **API versioning Day 1:** `/v1` URL prefix; deprecation policy committed; Sunset header on every deprecated route. The partner API (large lenders integrating BoardSwap into their own inventory tools) makes versioning critical (**architect.md Item 9+10, backend.md Item 15**).
- Schema validation at boundary via Zod; **reject unknown fields** to defeat mass-assignment on multi-role updates (a renter must not be able to set `is_admin: true` via the profile-update endpoint) (**backend.md Item 2, security.md Item 14**).
- **Idempotency-Key header on every state-changing route.** 24h TTL, SHA-256 body hash, 8-128 char key, 409 Problem Details on conflict. Payment routes are the highest-stakes path (**architect.md Item 8, backend.md Item 1**).
- **Cursor pagination on every list endpoint.** OFFSET on a listings table is a scan disaster; hard cap page size 100 for browse endpoints (**backend.md Item 5+6**).
- Filter/sort/projection allowlist enforced server-side. Search filters (`?location=&price_min=&price_max=&category=&lender_rating=`) are allowlisted with composite indexes — unindexed-sort attacks are a real DoS path against marketplaces (**backend.md Item 7**).
- Consistent response envelope `{data, meta: {trace_id, cursor}}` (**backend.md Item 8**).
- Strict 4xx vs 5xx discipline; never `200 OK` with `{success:false}` (**backend.md Item 10**).
- Rate limiting at API edge: per-IP for browse, per-account for write actions, scraper defense for public listings (**backend.md Item 11, security.md Item 28**).
- **Webhook receivers:** Stripe Connect HMAC verify + 300s timestamp tolerance + idempotent on `event_id` + fast 2xx within 5s (**backend.md Item 12, security.md Item 29**).
- W3C Trace-Context propagation across HTTP and queue boundaries (**backend.md Item 16, sre.md Item 8+15+16**).
- Body size limits per route (default 1MB, listing-photo upload via pre-signed S3 URLs at 10MB cap) (**backend.md Item 22+23**).
- AbortSignal request-deadline propagation: client disconnect cancels the DB query (**backend.md Item 24**).
- Content-Type / Accept enforcement (**backend.md Item 25, security.md Item 47**).
- Liveness vs readiness probes with distinct semantics: `/livez` checks process responsiveness only (handler timeout <2s); `/readyz` checks DB + Stripe-API + Plaid-API readiness (**backend.md Item 18, devops.md Item 14, sre.md Item 26+27**).
- Graceful shutdown on SIGTERM with 20s in-flight drain; `terminationGracePeriodSeconds: 30`; preStop sleep 5s for LB deregistration (**backend.md Item 17, devops.md Item 15**).
- **ReDoS protection** on user-input regex (lender free-text bio, listing title) (**backend.md Item 38**).
- Cache-Control + ETag on browse endpoints (read-heavy public content) (**backend.md Item 33**).
- **Bulk operations** for seller dashboard: bulk listing edit, bulk price update — 207-style partial-success response (**backend.md Item 20**).
- N+1 prevention via DataLoader: search-result list with lender info + rating + photos is the canonical N+1 footgun (**backend.md Item 21, database.md Item 18**).

### Phase 4 — Auth, BOLA-prevention, and the multi-role authorization matrix

- **Auth is bought.** Clerk wrapped behind a domain-owned `Identity` port; rolling our own is forbidden (**architect.md Item 23**).
- OAuth 2.1 with PKCE for SSO (Google, Apple) (**security.md Item 2**).
- Cookie session on the web dashboard: `HttpOnly + Secure + SameSite=Lax + host-only` (**security.md Item 3**).
- **Login rate limiting per-IP AND per-account** with non-DoS lockout — both lender and renter accounts are credential-stuffing targets (**security.md Item 4**).
- **HIBP compromised-password check** on registration and password reset (k-anonymity API) (**security.md Item 46**).
- **CSRF token** on every state-changing request — SameSite=Lax is necessary, not sufficient (**security.md Item 47**).
- **MFA support:** TOTP minimum, recovery codes. **Step-up MFA REQUIRED for payout-bank-account changes** — this is the canonical lender-account-takeover attack (**security.md Item 34**).
- **WebAuthn / passkeys** triggered for high-value lender accounts (defined as: lifetime-payout >$2k OR active rentals >5) (**security.md Item 38**).
- **Server-side authorization on every protected request.** Frontend route guards are not authorization (**security.md Item 5**).
- **BOLA prevention is THE keystone item for this profile.** Every entity (Listing, Booking, Message, Review, PayoutAccount, Dispute) has 3-5 role contexts. `/v1/bookings/:id` returns different fields for renter vs lender vs ops; `/v1/listings/:id/edit` rejects everyone except the owner-lender; `/v1/payouts/:id` is owner-lender + ops only. Every route gets an explicit, tested authorization path per role via the `Authorization` port (**security.md Item 6**).
- **Function-level authorization** at the route layer for ops endpoints (refund, ban, dispute-override) (**security.md Item 7**).
- **Multi-tenant isolation server-side:** lender-private data behind RLS policies at DB layer + `withLenderContext(lenderId, callback)` helper at application layer (defense in depth) (**security.md Item 8, database.md Item 10**).
- **Tenant-scoped cache keys** — lender-private dashboard data cached per-lender; cross-lender leakage is a competitive-intelligence breach (**backend.md Item 39**).
- Append-only audit log table `security_events` for ATO attempts, payout-account changes, dispute actions (**security.md Item 27**).

### Phase 5 — Database: schema, migrations, indexes, constraints, backups

- TIMESTAMPTZ at rest UTC, audit columns on every table, soft delete with `deleted_at` + partial indexes (**database.md Item 2+3+4**).
- **Forward-only migrations with expand/contract**; rollback is artefact-swap (**database.md Item 5+6, devops.md Item 19**).
- `CREATE INDEX CONCURRENTLY` for every production index; `lock_timeout = '2s'` per migration (**database.md Item 7+31**).
- Foreign keys with **explicit `ON DELETE`** — RESTRICT on `bookings.lender_id` and `bookings.renter_id` so a user delete cannot orphan a financial record (**database.md Item 8**).
- **Postgres RLS policies** for lender-private tables, PgBouncer in transaction mode (**database.md Item 10+11**).
- Default isolation `READ COMMITTED`; **`SERIALIZABLE` with retry-on-40001 for booking-creation and deposit-release** (the financial invariants); `statement_timeout = '30s'`, `idle_in_transaction_session_timeout = '60s'` (**database.md Item 12+13**).
- JSONB with GIN for category-varying listing attributes; normalize common fields (title, publisher, year) (**database.md Item 14**).
- Keyset pagination, never `OFFSET`; `pg_stat_statements` enabled (**database.md Item 16+17**).
- **EXCLUDE USING gist** constraint for `bookings` time-window non-overlap per `listing_id`. Application-layer collision-detection races; only schema-level enforcement is collision-safe (**database.md Item 23**).
- **Idempotent INSERTs via ON CONFLICT** on Stripe-event-receiver tables — webhook replay safety (**database.md Item 24**).
- **Hot-row avoidance** (bucketed counters for listing favorites/views) and **native partitioning + BRIN** for `transaction_history`, `messages`, `audit_log` (**database.md Item 25+27**).
- **Shard key Day 1: per-`lender_id` for seller-private data, undivided global table for browse/search.** ADR-0003 (**database.md Item 19**).
- **Read replica** with lag-aware routing; reporting routes use read-after-write LSN sentinels (**database.md Item 20, backend.md Item 40**).
- **Backup strategy with verified restore.** Daily snapshot + WAL archiving; RPO=5min RTO=30min; off-region encrypted copy (**database.md Item 21+22, devops.md Item 25+26+43, sre.md Item 38**).
- **GDPR hard-delete pipeline** separate from soft-delete; financial-record retention exception documented (**database.md Item 26**).
- **Backup encryption-key custody separate** from production KMS (**database.md Item 33**).
- **Break-glass database access** procedure (PII + financial data) (**database.md Item C7**).

### Phase 6 — Stripe Connect, escrow saga, and the webhook discipline

- Build-vs-buy: **payments are Stripe Connect Express.** Data model holds only `stripe_account_id`, `stripe_payment_intent_id`, `stripe_charge_id`, `stripe_transfer_id`. Card data never touches BoardSwap servers — PCI scope is reduced to "we never see card data" (**architect.md Item 24**).
- **Saga engine** for the rental flow. Each step has explicit compensation (**architect.md Item 30**):
  - Step 1: `BookingRequested` → reserve listing + Stripe `PaymentIntent.create(capture_method='manual')` for rental + deposit.
  - Step 2: `BookingConfirmed` → capture rental fee, hold deposit; transfer-creation deferred until return-window ends.
  - Step 3: `PickupConfirmed` → both sides confirm pickup; saga arms the return-deadline timer.
  - Step 4: `ReturnConfirmed` → release deposit (or partial-refund per dispute outcome).
  - Step 5: `PayoutScheduled` → batched weekly, application-fee-deducted transfer to lender's Connect account.
  - Step 6: `PayoutDisbursed` → Stripe `payout.paid` webhook closes the saga.
  - Compensation paths: at every step, a typed compensation handler unwinds prior state (e.g., dispute at Step 4 → freeze payout, hold both rental fee and deposit pending ops review).
- **Stripe Connect webhooks:** every event is HMAC-verified (constant-time compare, 300s timestamp tolerance), idempotent on `event_id` (ON CONFLICT DO NOTHING into `stripe_events_received` table), processes within 5s with fast 2xx, defers heavy work to BullMQ (**backend.md Item 12, security.md Item 29, database.md Item 24**). Events handled: `account.updated`, `account.application.authorized`, `payment_intent.succeeded`, `payment_intent.payment_failed`, `charge.captured`, `charge.dispute.created`, `charge.dispute.closed`, `transfer.created`, `transfer.failed`, `payout.paid`, `payout.failed`, `application_fee.created`.
- **Transactional outbox** for domain events: `booking_confirmed`, `pickup_confirmed`, `dispute_filed`, `payout_disbursed`. Outbox table + relay process; never emit-to-bus from a request handler (**architect.md Item 13**).
- All async work behind durable queue (BullMQ on Redis): saga step transitions, notification fan-out, KYC re-verification, dispute investigation. Job queue contract: durable, idempotent on `jobId`, observable, DLQ (**architect.md Item 26, backend.md Item 13**).
- **Per-vendor adapter** for Stripe with explicit retry policy: capped exponential backoff + full jitter; respects `Stripe-Should-Retry` header (**backend.md Item 4+19+26**).
- **Bulkhead:** Stripe HTTP pool isolated from Plaid HTTP pool isolated from internal API pool — Stripe outage cannot take Plaid IDV down (**architect.md Item 21**).
- **Circuit breaker** on outbound Stripe calls. **Fail-closed for write operations** (no booking-confirm if Stripe is down — risk of double-state); **fail-open for read operations** (lender dashboard renders cached payout-history if Stripe.list-transfers fails). Documented per-call (**architect.md Item 22, backend.md Item 28**).
- **Optimistic locking** on the `bookings` table — two ops members editing booking state simultaneously cannot silent-overwrite (**backend.md Item 14**).
- **Outbound webhook delivery system** for the partner-API tier (large lenders subscribing to `booking.confirmed` events at their own endpoint): retries, signing, DLQ (**backend.md Item 30**).

**Manual-decision items surfaced by the plan (Step 2b Gap 2):** state-diagram for `BookingFinancialState`, partial-refund accounting rules, DAC7 / 1099-K threshold logic, multi-currency conversion timing. The plan flags these as `[REQUIRES FOUNDER DECISION — see Step 2b Gap 2]` rather than auto-generating wrong logic.

### Phase 7 — Two-sided notifications and bilateral comms

- Build-vs-buy: **email/SMS/push are bought.** Postmark behind a `Notifier` port; SES as failover; Twilio for SMS (**architect.md Item 25**).
- DKIM + SPF + DMARC at DNS level; bounce + complaint webhook handlers wired to suppression list (**security.md Item 50, backend.md Item 30**).
- **Bilateral notification semantics encoded explicitly per event type.** `Notifier.send(event, recipientSet)` where `recipientSet` is a typed enum: `BOTH_PARTIES`, `OTHER_PARTY`, `OPS_ONLY`, `COUNTERPARTY_AND_OPS`. The marketplace.md profile's note "two-sided notifications are an afterthought trap" is encoded into the type system — the LLM cannot generate a single-recipient call without an explicit overload (**architect.md Item 25**).
- **GDPR data export endpoint** `/v1/me/export` (full user-data archive including transaction history, redacted counterparty data) and **delete endpoint** `/v1/me/delete` (initiates 30-day deletion with financial-record retention exception per legal-basis exemption) (**security.md Item 40**).
- **Cookie consent + pre-consent tracking blocking** on marketing site and dashboard (**security.md Item 41**).
- Data classification at schema level: `PII | financial | sensitive | public`; classification audit in CI (**security.md Item 32**).
- Encryption at rest for `pii.*`, `financial.*` columns via `pgcrypto` + AES-256-GCM with cloud KMS-managed DEK rotation. Lender bank account numbers, tax IDs, KYC docs (**security.md Item 33**).
- **Test-data PII hygiene:** zero production data in dev/staging/test; anonymization pipeline on staging-refresh (**security.md Item 52, devops.md Item 42, qa.md Item 29+40**).
- Log retention with PII expiration: app logs 30d, audit logs 7y (financial-record retention), all PII redacted at log-shipper layer (**sre.md Item 9+34, security.md Item 25**).

### Phase 8 — Listing + Search + Photos

- Listing CRUD with image-upload via pre-signed S3 URLs (vendor-agnostic `BlobStore` adapter) (**architect.md Item 14, backend.md Item 22**).
- **Image processing via sharp/libvips library bindings; never shell to ImageMagick.** ImageTragick 2016 lesson is acute for marketplaces processing seller-uploaded photos (**security.md Item 24**).
- File upload validation: magic-byte sniffing, size limit (10MB per photo, 8 photos per listing), isolated S3 bucket with no script-execution policy (**security.md Item 23**).
- **Search ranking is a V1 gap (see Step 2b Gap 4).** Day-1 implementation is `ORDER BY listing.created_at DESC` + Postgres `tsvector` full-text on `title || ' ' || publisher || ' ' || description`. Allowlist filters: location (PostGIS), price range, category, lender minimum-rating. Composite indexes for the top 5 filter combinations identified by `pg_stat_statements` (**backend.md Item 7, database.md Item 17**). The plan flags `[V1 GAP — Step 2b — migrate to Typesense/Meilisearch when listing-impressions-to-click rate drops below 8%]`.
- **Manual-decision items surfaced (Step 2b Gap 1):** listing-moderation queue lifecycle, prohibited-items policy, IP-infringement DMCA workflow.

### Phase 9 — Disputes + Reviews + Trust signals

- Dispute workflow lives in its own bounded context. State machine: `Filed → EvidenceGathering → OpsReview → Resolved (RenterFavor / LenderFavor / Split)`. Each transition emits an outbox event (**architect.md Item 11+13**).
- **Review system schema is built per Step 2b Gap 3** — `reviews` table with `target_user_id`, `author_user_id`, `booking_id` FK (so reviews are anchored to actual transactions, not free-floating), `released_at` for simultaneous-reveal, `flagged_at` for manual fake-review queue. Reveal mechanics: 14-day window for both sides to submit, then atomic reveal. **Note:** the plan flags this section heavily as `[V1 GAP — Step 2b — schema templated, business logic for fake-review-detection and reputation-portability requires founder decision]`.
- **Trust signal placeholders:** lender-rating (rolling 12-month avg), lender-tenure (months-on-platform), lender-completion-rate (% bookings completed without dispute). All three computed nightly via a materialized view refresh — **NOT** the strong materialized-view contract from `database.md Item 28` (deferred), just a scheduled CTAS-replace job for V1.

### Phase 10 — Observability, SLOs, and on-call

- **OpenTelemetry instrumentation** across HTTP, queue, and Stripe-call boundaries; structured single-line JSON logs via Pino with `trace_id + span_id + lender_id + renter_id` on every business log line, PII redacted at logger layer; disciplined log levels (**sre.md Item 6+7+8+9+15+16**).
- **RED + USE metrics**; histogram-based latency (p50/p95/p99); cardinality budget (`lender_id` bucketed top-100 + "other") (**sre.md Item 10+11+12+13**).
- **Business metrics with anomaly detection:** bookings-per-hour, payment-success-rate, payout-success-rate, dispute-rate. A drop in payment-success-rate while infra looks healthy = upstream Stripe degradation (**sre.md Item 14**).
- **SLI = ratio over valid events** per critical journey (booking-conversion-rate, search-to-listing-click-rate, payout-success/payout-attempt); SLO targets grounded in user expectation (99.9% booking creation, p95<400ms search, 99.95% payout disbursement); error-budget freeze policy codified; multi-window multi-burn-rate alerts (**sre.md Item 1+2+3+4**).
- **Symptom-based alerts** with runbook URL annotation; severity tiers with response-time SLAs; one dashboard per critical user journey (**sre.md Item 17+18+19+28**).
- External multi-region synthetic probes for top journeys (browse, listing-view, booking-create, payout-disburse, dispute-file); **continuous synthetic load on payout/dispute/KYC paths** — low-natural-traffic critical paths where bugs hide (**sre.md Item 32+37, qa.md Item 35**).
- Centralized error aggregator (Sentry) with release tagging + source map upload; **RUM** on the web frontend — perf affects browse-to-book conversion (**sre.md Item 33+40+41**).
- **Status page on independent infra** (Statuspage.io, separate provider/region/DNS); **region-staggered config and control-plane rollout** for saga state-machine changes (**devops.md Item 53, sre.md Item 23+47**).
- Pager rotation infrastructure (PagerDuty) — founder primary, ops contractor secondary (**sre.md Item 44+45**).

### Phase 11 — Deploy, rollback, incident readiness

- **Multi-stage Dockerfile** distroless + non-root + read-only root FS; **build-once, deploy-many** (**devops.md Item 8+9+12**).
- Image vulnerability scan blocks merge on HIGH+CRITICAL with fix; image signing with cosign + admission-controller verify (**devops.md Item 10+11, security.md Item 30, qa.md Item 25**).
- Resource requests + limits + PodDisruptionBudget on every workload (**devops.md Item 13+16**).
- **Zero-downtime rolling deploy** with health-gate; **tested rollback under 60 seconds** as artefact-swap; **migrations decoupled from app deploy** (**devops.md Item 17+18+19**).
- **Pinned third-party GitHub Actions** (SHA-pinned), DSN/connection-string hygiene, **domain registrar lock + TLS auto-renewal monitoring** (**devops.md Item 50+51+52**).
- **WAF + provider-managed DDoS** in front of all public endpoints (**devops.md Item 30**).
- **Kill-switch / runtime feature-flag commitment:** every state-changing feature behind a flag with %-rollout and instant-0% kill — saga step transitions are the canonical Knight-Capital risk surface (**architect.md Item 39, devops.md Item 49**).
- Canary releases with automated rollback signal triggered at 1k DAU per side (**devops.md Item 39**).
- **Quarterly DR drill** + **rollback drill** + alert-noise review; blameless postmortem template + IC structure (**sre.md Item 20+22+24+38, qa.md Item 39**).

### Phase 12 — Test pyramid and CI gates

- Test pyramid baseline ~70/20/10 with per-layer budgets in CI; tests in same PR as code; PR feedback budget ≤10min; flake budget 1%/30d; branch coverage ≥70%; AAA + ≤3 mocks rule (**qa.md Item 1+2+3+4+5+6+7+10, devops.md Item 5**).
- **Integration tests against real Postgres** via Testcontainers (per-test transaction rollback); supertest for HTTP server (**qa.md Item 11+12+13**).
- **Test transaction semantics:** SERIALIZABLE retry test for booking-creation; idempotency-replay test for payment double-charge defense; deadlock-retry test for the EXCLUDE constraint collision path (**qa.md Item 15**).
- E2E with Playwright + Page Object Model; **6 critical-journey allowlist:** signup, listing-create, search-and-book, pickup-confirm, return-and-payout, dispute-file (**qa.md Item 16+17+18+19**).
- Inject the clock; seedable RNG (**qa.md Item 21+22**).
- SAST (Semgrep), secret scanning pre-commit + CI, accessibility via axe-core (**qa.md Item 24+26+27, security.md Item 30**).
- **OpenAPI as source of truth:** bidirectional conformance tests; oasdiff gate (**qa.md Item 28+30, architect.md Item 27, backend.md Item 9**).
- DAST baseline (OWASP ZAP); **consumer-driven contract tests** with the partner-API tier; load testing pre-launch + smoke load with perf-budgets.json gates (**qa.md Item 32+33+34, sre.md Item 30**).
- **Synthetic monitors as continuous test layer** in production for low-traffic critical paths (payout, dispute, refund) (**qa.md Item 35**).

---

## Step 5 — What's missing (and why that's the point)

If you handed an AI tool the prompt **"build me a peer-to-peer board game rental marketplace with Stripe Connect"** *without* feeding it `vibecodingisold` first, here is what a typical generated plan would look like:

> Phase 1 — Set up Next.js + Postgres + Stripe.
> Phase 2 — Auth with NextAuth.
> Phase 3 — Build listing CRUD.
> Phase 4 — Build booking flow with Stripe checkout.
> Phase 5 — Stripe Connect onboarding for lenders.
> Phase 6 — Build messaging.
> Phase 7 — Reviews after rental.
> Phase 8 — Deploy to Vercel.
> Phase 9 — Add tests.

Compare against the 12-phase plan above. The deltas — what `vibecodingisold` added that the vanilla plan would have skipped — are the substance:

**Auth + BOLA + multi-role authorization: 16 items added.** Vanilla has "Auth with NextAuth"; the plan adds BOLA (the OWASP API Top 10 #1 for marketplaces), the multi-role authorization matrix, MFA with step-up on payout-bank-changes, HIBP, CSRF, login rate limiting, server-side authorization, audit logs, tenant-scoped cache keys. BOLA bugs are the public-incident headline; each missed item is a multi-week retrofit.

**Database discipline: 23 items added.** UUID v7, RLS, expand/contract migrations, `lock_timeout`, soft-delete + GDPR hard-delete, partitioning, EXCLUDE-constraint for booking time-window non-overlap, idempotent INSERTs, hot-row avoidance, encryption at rest, backup encryption-key custody, quarterly verified restore, break-glass. Vanilla has "Postgres."

**API contract discipline: 18 items added.** Idempotency-Key, cursor pagination, rate limiting, Problem Details, body size limits, AbortSignal, optimistic locking, `/v1` prefix + Sunset, ReDoS protection, ETag/Cache-Control, bulk-operations, OpenAPI conformance. Vanilla has "CRUD."

**Stripe Connect + saga + webhook hardening: 14 items added.** Saga engine with compensation paths, HMAC + 300s tolerance + constant-time compare, replay-window protection, idempotent on `event_id`, transactional outbox, per-vendor bulkhead + circuit breaker with fail-mode-per-call, optimistic locking on bookings, partner-API outbound webhook delivery. Vanilla has "Stripe Connect onboarding for lenders."

**Two-sided notification + GDPR discipline: 5 items added.** Bilateral `Notifier` semantics encoded into the type system (BOTH_PARTIES / OTHER_PARTY / OPS_ONLY / COUNTERPARTY_AND_OPS), DKIM/SPF/DMARC, bounce/complaint suppression, GDPR export/delete with financial-retention exception. Vanilla has "Build messaging."

**Observability + SLO + deploy + test discipline: 46 items added.** OpenTelemetry + Trace-Context + structured logs with PII redaction, RED+USE, histogram latency, cardinality budget, business-metric anomaly alerts (bookings-per-hour, payout-success-rate), SLI ratios, journey-based SLOs, error-budget freeze, multi-window burn-rate, symptom-based alerts, **continuous synthetic load on payout/dispute/KYC paths**, RUM, region-staggered rollout, zero-downtime rolling deploy with tested rollback under 60s, decoupled migrations, kill-switch commitment, canary, DR + rollback drills, postmortem + IC structure, domain-registrar lock, Testcontainers, **SERIALIZABLE retry test + idempotency-replay test + EXCLUDE-constraint deadlock-retry test**, Playwright POM with 6-journey allowlist, OpenAPI conformance, DAST, consumer-driven contract tests, synthetic monitors. Vanilla has "Add tests" and "Deploy to Vercel."

**Total delta: roughly 121 items added across 12 phases that the vanilla "build me a marketplace" prompt would have generated zero of.**

**The honest caveat (Step 2b restated):** even with vibecodingisold, the 4 V1 gaps in Step 2b must be designed by the founder. vibecodingisold reduces the marketplace planning gap from "vanilla skeleton" to "robust engineering substrate with 4 named gaps to fill manually." It does not close the gap to zero. V1.1 marketplace work (Step 7) is designed to chip at these.

---

## Step 6 — What the user still has to fill in

`vibecodingisold` reduces the planning gap; it does not eliminate the design responsibility. Things BoardSwap's founder still has to decide manually:

- **Specific vendor choices** within build-vs-buy buckets: Clerk vs Auth0 vs WorkOS for auth; Postmark vs SES vs Resend for email; Plaid vs Persona for IDV; Sift vs Stripe Radar Rules for fraud scoring. Decisions go to ADRs.
- **Specific SLO numbers.** The profile says "ground SLOs in user expectation"; it does not pick the booking-conversion-rate target or the payout-success-rate threshold.
- **Database schema modeling and API surface design.** The profile enforces UUID v7 + audit columns + RLS + soft-delete + EXCLUDE constraint and enforces versioning + pagination + error envelope + idempotency; it does not draw the ERD for the marketplace domain or design the specific endpoints.
- **UI/UX, compliance program execution, marketing, pricing, marketplace economics (take-rate, lender incentives).** All out of scope.
- **The 4 V1 gaps in Step 2b** — restated explicitly: trust & safety scoring + moderation + KYC, escrow/payout state-machine specifics including DAC7/1099-K and partial-refund accounting, two-sided rating mechanics + fake-review detection + reputation portability, search ranking algorithm. These are the four that V1 names but does not cover.

---

## Step 7 — What V1.1 should add for BoardSwap specifically

The 4 V1 gaps in Step 2b are direct V1.1 candidates. Concrete additions per gap category:

1. **A "Trust & Safety" item set** (security-role addition or new V2 trust-and-safety role): a fraud-scoring-adapter port spec (Sift vs Stripe Radar vs SEON), a listing-moderation-queue state machine template (auto-approved / human-review / rejected with rejection-reason taxonomy), an account-takeover-defense item beyond MFA (account-recovery social engineering, SIM-swap defense), and a sanctions-screening item (OFAC SDN + EU consolidated list — required for any platform moving funds across jurisdictions).

2. **An "Escrow / payout state machine" item set** (architect-role extension to Item 30): explicit `BookingFinancialState` state-diagram template, partial-refund-accounting rules (deposit-forfeit calculation, dispute-hold semantics), DAC7 / 1099-K threshold logic with jurisdiction-aware reporting hooks (DAC7: EU €2k or 30 transactions/year; 1099-K US $5k 2024+), multi-currency conversion timing (capture-time vs payout-time and the resulting FX-risk allocation).

3. **A "Two-sided rating + reputation" item set** (new architect or product-engineering item): bilateral-review-schema template anchored to `booking_id` FK to prevent free-floating reviews, simultaneous-reveal mechanics (14-day window + atomic reveal), fake-review detection (cluster analysis on IP/device/account-age signals), reputation-portability rules (email change does not reset; ban resets to zero).

4. **A "Search ranking + matching" item set** (new search-engineering or backend extension): listing-relevance-scoring with vendor-adapter pattern (Postgres FTS for V1, Typesense/Meilisearch for V1.x, OpenSearch for scale), seller-discovery-boost rules (freshness boost, geographic-proximity weighting), and an evaluation-harness item (offline relevance metrics — NDCG, CTR-at-position) so ranking changes can be tested before shipping.

Plus three BoardSwap-specific dogfooding gaps that surfaced: a "rental-window state machine" cross-reference inside the saga-engine item that names the both-sides-must-confirm pattern explicitly; an "Image-EXIF-stripping on upload" item within `security.md Item 24` (listing photos leak GPS coordinates of the lender's home address otherwise); a "marketplace-shard-key-decision" rubric as an addition to `database.md Item 19` for the per-lender vs per-renter vs per-region trade-off.

These are the gap closures a single dogfooding cycle surfaces. The full V2 marketplace-engineer role will add another 30-50 items beyond these; the V1.x increments cover the highest-pain ones first.

<!-- LAUNCH marketplace-example.md COMPLETE -->

# Profile Loader — Marketplace (Multi-Sided Platform with Payments)

> Prepend this file to your first Cline message when planning a marketplace product. Cline filters the universal Mandatory set in `.clinerules` against this profile.

## CRITICAL — V1 scope warning

These four marketplace-specific concerns have **NO covering item in any V1 role file**. Cline must explicitly flag them in its plan as known-unsafe defaults:

1. **Trust & safety items** — fraud detection scoring, account-takeover-via-account-recovery defense beyond MFA, listing moderation queue, transaction dispute / chargeback workflow, sanctions screening (OFAC, EU sanctions list), KYC/KYB beyond what the payment processor provides.
2. **Escrow / payout / split state machine** — held-funds visibility, dispute holds, partial-refund accounting, multi-currency conversion at payout time, 1099 / tax-form generation. Closest is architect Item 30 (saga engine) but no marketplace-specific guidance.
3. **Two-sided rating + reputation** — bilateral review system with simultaneous-reveal mechanics, fake-review detection, reputation-portability and recovery, reputation-as-collateral economics.
4. **Search ranking + matching algorithm** — buyer-search relevance, seller-discovery (seller boost, freshness boost), seller-buyer matching for two-sided active matching (Uber-style dispatch).

## Instruction to Cline

When planning this project: filter Mandatory items per the triggers below. Treat as a *delta* on top of `.clinerules`. Examples (Airbnb, Etsy, Upwork, Fiverr, TaskRabbit, Reverb, Cal.com Booking Marketplace, niche B2B marketplaces): platform connecting two+ user types, with payments flowing between them, often with escrow/split/payout mechanics. EXCLUDES single-sided commerce.

All seven roles are CRITICAL.

## Mandatory deltas (what's specific to marketplaces)

### Architecture — bounded contexts diverge fast + saga engine for booking flow

- Bounded contexts mapped before code: HIGHEST-EMPHASIS architect item. Buyer-side, seller-side, payment-side, search/discovery, messaging, dispute-resolution, payout — distinct contexts that diverge fast and need explicit boundaries. {ref: architect.md Item 11}
- Idempotency commitment: HIGHEST-EMPHASIS. Every payment / booking / payout request must be idempotent. Double-charge a buyer = chargeback + lost trust. {ref: architect.md Item 8}
- UUID v7 PKs: auto-increment leaks listing volume / order volume to scrapers — competitive intelligence risk. {ref: architect.md Item 2}
- Multi-tenant model decided Day 1: marketplace tenant model is unusual — per-seller scoping is partial (buyers global, sellers scoped, transactions cross both). Decide explicitly. {ref: architect.md Item 3}
- Build-vs-buy: payments are bought via Stripe Connect / Adyen MarketPay / PayPal Marketplaces — HIGHEST-EMPHASIS. PCI-scope-minimizing patterns. Your data model holds REFERENCES, never card data. {ref: architect.md Item 24}
- Workflow / saga engine for long-running multi-step transactions: effectively-Mandatory. Booking -> payment-authorization -> fulfillment-window -> completion-confirmed -> payout-scheduled -> payout-disbursed is a multi-step saga with compensation paths. Temporal / Step Functions / custom outbox-driven saga. {ref: architect.md Item 30}
- Transactional outbox: booking-state and notification-stream cannot diverge — outbox is the only correct pattern. {ref: architect.md Item 13}
- Region-aware data model: international marketplaces have residency requirements + tax jurisdiction. {ref: architect.md Item 19}

### Backend — payment idempotency + Stripe Connect webhooks + bulk + DataLoader

- Idempotency-Key on every state-changing route: HIGHEST-EMPHASIS backend item. Payment routes especially. Stripe's idempotency-key is the de-facto standard. {ref: backend.md Item 1}
- Webhook receivers (Stripe Connect, Adyen, payment-method-update, dispute events): HIGHER emphasis. Payout-success / payout-failed / dispute-opened webhooks drive booking-state machine. {ref: backend.md Item 12}
- Filter, sort, projection allowlist enforced server-side: HIGHER emphasis. Marketplace search has many filters (`?location=&price_min=&category=&seller_rating=`). Allowlist + composite indexes prevent unindexed-sort attacks. {ref: backend.md Item 7}
- Optimistic locking: two buyers booking same slot simultaneously — collision detection at row level. {ref: backend.md Item 14}
- Bulk operations (207-style): seller dashboards — bulk listing edit, price update, inventory update. {ref: backend.md Item 20}
- N+1 prevention via DataLoader: search result list with seller info + rating + photos = N+1 disaster without DataLoader. {ref: backend.md Item 21}
- Tenant-scoped cache keys: critical — seller-private data (sales, dashboard) cached per-seller; cross-seller leakage = competitive intelligence breach. {ref: backend.md Item 39}
- Cache-Control + ETag for read-heavy public content: fires immediately for listing pages. {ref: backend.md Item 33}

### Database — EXCLUDE constraints + JSONB for varied attributes + partitioning

- Database-level constraints: EXCLUDE constraint for booking time-slot non-overlap (`tstzrange` + `EXCLUDE USING gist`) — only schema-level enforcement is collision-safe. {ref: database.md Item 23}
- Idempotent INSERTs via ON CONFLICT: webhook handlers use this for payment-event replay safety. {ref: database.md Item 24}
- JSONB discipline: listing attributes vary by category (real estate vs furniture vs services) — JSONB with GIN per category, normalize the common fields. {ref: database.md Item 14}
- Hot-row avoidance: listing view-counts / favorite-counts are hot rows. {ref: database.md Item 25}
- Native partitioning + BRIN: transaction history, message history, audit log all grow forever. {ref: database.md Item 27}
- Break-glass DB access procedure: fires immediately for marketplace (PII + financial data). {ref: database.md Item C7}
- Read replicas with lag-aware routing: buyer-side browse traffic dwarfs writes. {ref: database.md Item 20}

### Security — BOLA matrix complexity + payout fraud + PCI minimization

- BOLA / IDOR prevention: HIGHEST-EMPHASIS security item. Marketplace has many entity types (Listing, Booking, Message, Review, PayoutAccount, Dispute) and many role contexts (buyer-of-X, seller-of-X, ops-team, partner-API-consumer). Each route's authorization check must handle the matrix correctly. OWASP API Top 10 #1 vulnerability for marketplaces. {ref: security.md Item 6}
- Function-level authorization at route layer: admin / ops endpoints (refund, ban, override) must check role. {ref: security.md Item 7}
- Image processing via library bindings: HIGHER emphasis — marketplaces process huge volumes of seller-uploaded listing photos. ImageTragick 2016 lesson is acute. {ref: security.md Item 24}
- Append-only audit log: HIGHER emphasis — financial transactions need full audit trail; PCI evidence; dispute evidence; chargeback evidence. {ref: security.md Item 27}
- Webhook signature verification: HIGHEST-EMPHASIS — Stripe Connect / Adyen MarketPay webhooks drive payment / payout state. Forged webhooks = direct financial loss. {ref: security.md Item 29}
- Encryption at rest: bank account numbers (sellers' payout accounts), tax IDs, KYC documents. {ref: security.md Item 33}
- MFA + step-up for admin: highest-emphasis — account-takeover of seller account = direct financial fraud (changing payout bank account). Step-up MFA on payout-bank-account-change is critical. {ref: security.md Item 34}
- HIBP compromised-password check: consumer + seller account takeover. {ref: security.md Item 46}
- WebAuthn/passkeys for high-value accounts: fires for marketplace seller accounts handling significant payouts. {ref: security.md Item 38}
- Third-party penetration test: F&D — flips Mandatory before SOC 2 / PCI Level 1 / first enterprise contract. Higher-emphasis given PCI scope and regulatory scrutiny. {ref: security.md Item 42}
- Public bug-bounty program: F&D — flips earlier given financial-fraud surface. {ref: security.md Item 43}

### DevOps — PCI scope + WAF + secret manager

- Cloud secret manager at runtime: Stripe Connect platform key, Adyen API key — 90-day rotation. {ref: devops.md Item 24}
- Private subnets for compute: PCI scope minimization at network layer. {ref: devops.md Item 27}
- WAF + provider-managed DDoS. {ref: devops.md Item 30}
- Pod anti-affinity / topology-spread: fires for multi-AZ.
- Multi-region active-passive: triggers for global marketplace.

### SRE — funnel SLOs + DR drill + on-call

- Symptom-based alerts on booking/conversion funnel matter more than service uptime. {ref: sre.md Item 17}
- Quarterly DR drill against actual backup restore. {ref: sre.md Item 38}
- Cost anomaly alerts. {ref: sre.md Item 39}
- Pager rotation infrastructure beyond solo founder: F&D — flips immediately. {ref: sre.md Item 44}

### QA — payment-flow E2E + two-sided contracts

- Payment-flow E2E tests: full booking -> payment -> payout cycle exercised in CI. {ref: qa.md Items 16-19}
- Backward-compat test for every public-API schema change: partner / merchant API. {ref: qa.md Item 30}
- DAST baseline scan: PCI / SOC 2 program. {ref: qa.md Item 33}
- Consumer-driven contract tests: when partner integrations exist. {ref: qa.md Item 34}
- Load testing pre-launch + smoke load. {ref: qa.md Item 32}

## Profile-specific emphasis

- **Idempotency on payments is the single most-important item.** Double-charging a buyer once = chargeback + 30% trust loss + escalation to your payment processor. Stripe's idempotency-key contract on incoming payments is the de-facto standard; mirror it on every payment / booking / payout endpoint of yours.
- **The booking-payment-payout saga is multi-step transactional.** Booking -> payment-authorization -> fulfillment-window -> completion-confirmed -> payout-scheduled -> payout-disbursed has compensation paths at every step. Use Temporal / Step Functions / a custom outbox-driven saga — do NOT try to manage this with ad-hoc database transactions.
- **PCI scope minimization via Connect / MarketPay is the only sane path.** Your data model holds REFERENCES to Stripe / Adyen tokens, never card data. This puts you outside PCI-DSS Level 1 audit scope (worth ~$50k-200k/year saved). Never accept raw card data through your API.
- **BOLA is the #1 marketplace vulnerability.** Many entity types x many role contexts = a matrix that's easy to get wrong. Centralize the check (one `authorize(user, entity, action)` function), test the matrix exhaustively, log denials.
- **Payout-bank-account changes need step-up MFA.** Account-takeover of a seller account is high-value: change the payout bank account, drain the next payout. Step-up MFA on this specific action stops the attack class.
- **Highest-leverage items:** architect Item 8 (idempotency) -> security Item 6 (BOLA matrix) -> security Item 29 (Stripe webhook HMAC) -> architect Item 30 (saga engine) -> security Item 34 (step-up MFA on payout changes).

<!-- CLINE marketplace.md COMPLETE -->

# Worked Example — PantryPal (B2C SaaS Web)

A walkthrough of using `vibecodingisold` for a fictional consumer web app called PantryPal. This is the high-abuse-surface case: every signup endpoint is under bot fire from Day 1, every cookie is in scope of GDPR + CCPA, and every viral spike is a $50k-bill risk if cost guardrails are loose. Read this once and you should understand how the 248-item B2C profile shifts the plan vs. the B2B walkthrough.

---

## The product

**PantryPal** is a B2C web app for home cooks. Users add what's in their pantry and fridge, the app suggests recipes that use what's available, builds weekly meal plans, and generates a deduplicated grocery list when ingredients run low. Web-only V1 (mobile-web responsive; native apps are V2). Freemium: free tier = 50 saved recipes + 1 active meal-plan; Pro tier = $7/month unlimited + recipe-import-from-URL + shared household. Target: 50k–500k MAU at the 12–18-month mark. EU + US users from Day 1 (GDPR + CCPA). Genre: think Mealime / Paprika / Yummly territory, not social-network territory. Solo technical founder; one part-time growth-marketing co-founder.

This is a textbook B2C web SaaS. We pick the `b2c-saas-web` profile and walk it through.

---

## Step 1 — Filling the Context Profile

Open `core/PLAN-REQUIREMENTS.template.md`, fill the Context Profile block at the top:

```yaml
project_name: PantryPal
project_type: b2c-saas-web
primary_stack: TypeScript+Node
data_store: Postgres
deployment_target: Fly.io          # global anycast PoPs; revisit at 250k MAU
expected_scale: 50k-500k MAU
compliance: GDPR, CCPA             # EU + US Day 1; CPRA already in scope
auth_model: cookie-session         # web dashboard, social login + email/password
multi_region: no                   # single primary region (Frankfurt) Day 1; CDN handles US latency
mobile_companion: no               # web-only V1; native iOS/Android is V2
llm_integration: yes-internal-only # AI recipe suggestion from pantry contents (sparse, server-side)
```

The profile is now anchored. Every downstream item gets evaluated against this context.

---

## Step 2 — Activating the b2c-saas-web profile

Read `core/profiles/b2c-saas-web.md` (or invoke `/vibecodingisold:init --profile b2c-saas-web` via the Claude Code plugin). The profile activates **248 of the 314 items** as Mandatory or actively-triggered Conditional. The remaining 66 are skipped because consumer scope makes them not-applicable (per-tenant bulkhead, BYOK, HSM, mTLS-internal, multi-region active-active until viral, outbound-webhook delivery, NoSQL injection, license scanning for proprietary distribution, schema-per-tenant isolation), or are F&D pending growth-trigger (third-party penetration test, pager-rotation beyond solo, service mesh, GitOps).

The keystone items for this profile:

- **security.md Item 46** — HIBP compromised-password check on registration and password reset. Highest-leverage anti-fraud control for B2C; Snowflake 2024 + Twilio Authy 2024 lessons demonstrate that 2-3% of consumer registrations use pre-compromised passwords.
- **security.md Item 4** — Login rate limiting per-IP and per-account with non-DoS lockout. Credential stuffing is the #1 consumer-account attack.
- **devops.md Item 30** — WAF + provider-managed DDoS in front of public endpoints. The signup endpoint is the daily-attack target.
- **sre.md Item 40** — Real-User Monitoring for the web frontend (Conditional fires immediately for B2C). Core Web Vitals correlate directly with conversion and SEO ranking.
- **database.md Item 26** — GDPR hard-delete pipeline separate from soft-delete. "Delete my account" requests will arrive weekly at 50k MAU.
- **architect.md Item 39** — Kill-switch / runtime feature-flag commitment. Viral feature backfire = need instant 0% rollback without a deploy.
- **backend.md Item 11 + security.md Item 28** — Rate limiting at API edge + per-identity token bucket. Bot defense, comment spam, and scraper defense rolled into one.

**Items that are explicitly skipped or deferred:**

- `security.md Item 35` (NoSQL injection) — skipped, Postgres-only stack.
- `security.md Item 37` (mTLS internal services) — F&D, single-process backend in V1.
- `security.md Item 44` (HSM-backed key custody) — skipped, no FedRAMP / regulated-industry exposure.
- `security.md Item 45` (BYOK) — skipped, consumer accounts don't get customer-managed keys.
- `backend.md Item 30` (Outbound webhook delivery) — skipped, no creator/developer plan in V1.
- `backend.md Item 37` (Per-tenant bulkhead) — skipped, per-account concurrency isolation is unusual in B2C.
- `architect.md Item 32` (Multi-region active-active) — F&D, fires when median user is >100ms from primary region.
- `security.md Item 42` (Third-party pen test) — F&D, fires before SOC 2 or first regulated-industry contract.
- `qa.md Item 30` (Backward-compat API test) — skipped, no third-party integrations consume the API in V1.

---

## Step 3 — Feeding the AI tool

The technical founder uses Claude Code with the `/gsd:plan-milestone-gaps` workflow:

1. `/vibecodingisold:init --profile b2c-saas-web` — loads the 248-item profile slice as planning context.
2. `/gsd:new-project PantryPal` — sets up `.planning/` directory with PROJECT.md.
3. `/gsd:plan-milestone-gaps M1-foundation` — Claude generates the M1 plan, addressing every Mandatory item or explicitly justifying deferral.

What follows is the abbreviated plan Claude produced. Read it twice — once for the structure, once for what's there that a vanilla "build me a consumer recipe app" prompt would have omitted.

---

## Step 4 — The plan AI produced (with vibecodingisold)

### Phase 1 — Repository, IaC, secrets, base infra

- Init monorepo (`apps/api`, `apps/web`, `packages/contracts`) with pnpm workspaces and committed lockfile (**security.md Item 31, devops.md Item 6**).
- Fly.io app provisioned via Terraform; Frankfurt primary region; Neon Postgres managed cluster with read replica in same region (**devops.md Items 21+22+27+35**).
- Secret manager: Doppler at runtime; never `.env` in production; OIDC federation for GitHub Actions (**devops.md Items 7+24, security.md Items 19+20**).
- Branch protection on `main`; required status checks for lint, typecheck, test, build, scan; ≥1 review (**devops.md Items 1+4**).
- Conventional Commits + release-please for SemVer + changelog (**devops.md Item 3**).
- gitleaks pre-commit hook + GitHub secret-push protection (**security.md Item 19, qa.md Item 26**).
- ADR-0001: Fly.io-over-Vercel rationale (per-PoP latency for global consumers, cost-curve at 500k MAU) (**architect.md Item 28**).

### Phase 2 — Core architecture: hexagonal, single-tenant per account

- Hexagonal layout: `apps/api/src/{domain,adapters,infra,routes}` with the rule that `domain/` may import only from `domain/` (**architect.md Items 5+11**).
- Repository pattern: every aggregate (User, Pantry, Recipe, MealPlan, GroceryList, Household) gets a typed repo class wrapping Drizzle ORM; routes hold zero SQL (**architect.md Item 4**).
- **UUID v7 primary keys everywhere.** Auto-increment leaks user-count to anyone scraping the public API (**architect.md Item 2, database.md Item 1**).
- Single-tenant model where `account_id` is the tenant key (a household = one account; users are members of an account) (**architect.md Item 3, database.md Item 9**).
- `region_id TEXT NOT NULL DEFAULT 'eu-frankfurt'` on every account-scoped row even though we're single-region — pre-decision so the multi-region fold is mechanical, not a rewrite (**architect.md Item 19**).
- Configuration validated at startup via envalid; missing env crashes boot (**architect.md Item 6, devops.md Item 33**).
- Pure-core / impure-shell: `Clock` and `Random` injected as ports; lint forbids `Date.now()` and `Math.random()` in `domain/` (**architect.md Item 7, qa.md Items 21+22**).
- Domain error taxonomy: typed `NotFoundError | ConflictError | ForbiddenError | ValidationError`; route layer maps to RFC 9457 problem-details (**architect.md Item 20, backend.md Item 9**).
- Bounded contexts: Identity, Pantry, Recipe, MealPlan, Billing — no shared DB tables (**architect.md Items 11+15**).

### Phase 3 — API contract and core endpoints

- `/v1` URL prefix Day 1; deprecation policy committed; Sunset header on every deprecated route (**architect.md Items 9+10, backend.md Item 15**).
- Schema validation at boundary via Zod; reject unknown fields (mass-assignment defense) (**backend.md Item 2, security.md Item 14**).
- **Idempotency-Key on every state-changing route.** 24h TTL, SHA-256 body hash, 8-128 char key, 409 problem-details on conflict. Subscribe / Cancel / Add-to-Pantry are double-tap-prone in mobile-web (**architect.md Item 8, backend.md Item 1**).
- **Cursor pagination on every list endpoint.** No `OFFSET`. Hard cap on page size = 100 (recipes feed scrolls infinitely) (**backend.md Items 5+6, database.md Item 16**).
- Filter / sort / projection allowlist enforced server-side (**backend.md Item 7**).
- Consistent response envelope `{data, meta: {trace_id, cursor}}` on every route (**backend.md Item 8**).
- RFC 9457 Problem Details for every error response (**backend.md Item 9**).
- Strict 4xx vs 5xx discipline; never `200 OK` with `{success: false}` (**backend.md Item 10**).
- Per-call timeouts on all outbound calls (DB, Redis, Stripe, Anthropic, S3) (**backend.md Item 3**).
- Body size limits per route: default 256KB; recipe-image upload uses pre-signed S3 URLs (**backend.md Items 22+23**).
- AbortSignal request-deadline propagation; client disconnect cancels DB query (**backend.md Item 24**).
- Content-Type / Accept enforcement (**backend.md Item 25, security.md Item 47**).
- Liveness vs readiness probes with distinct semantics: `/livez` checks process responsiveness only (handler timeout <2s); `/readyz` checks DB + Redis readiness (**backend.md Item 18, devops.md Item 14, sre.md Items 26+27**).
- Graceful shutdown on SIGTERM with 30s in-flight drain; `terminationGracePeriodSeconds: 30`; preStop sleep 5s (**backend.md Item 17, devops.md Item 15**).
- **Cache-Control + ETag on read-heavy public endpoints** (recipe-detail page, public profile pages). Conditional fires immediately for B2C public content (**backend.md Item 33**).
- **Slow-client / connection-level limits** on the public ingress. Slowloris from public internet hits B2C harder than B2B (**backend.md Item 27**).
- **ReDoS protection on every user-input regex.** Search inputs from anonymous users; RE2 or safe-regex equivalent on the recipe-search endpoint (**backend.md Item 38**).

### Phase 4 — Authentication, identity, anti-abuse (the B2C-defining cluster)

- **Auth is bought.** Clerk wrapped behind a domain-owned `Identity` port; social login (Google, Apple, Facebook) via OAuth 2.1 with PKCE (**architect.md Item 23, security.md Item 2**).
- Cookie session: `HttpOnly + Secure + SameSite=Lax + host-only` (**security.md Item 3**).
- Argon2id password hashing with ASVS V2.4 parameters for any email/password fallback (**security.md Item 1**).
- **HIBP compromised-password check** on registration and password reset (k-anonymity API). The single highest-leverage B2C anti-fraud control (**security.md Item 46**).
- **Login rate limiting per-IP AND per-account** with non-DoS lockout. Exponential backoff to user; never permanent lock (**security.md Item 4**).
- **CSRF token** on every state-changing request. SameSite=Lax is necessary but not sufficient for public-internet origin diversity (**security.md Item 47**).
- **API rate limiting per identity** with token-bucket and standard `RateLimit-*` response headers. Per-account + per-IP buckets; bot defense (**backend.md Item 11, security.md Item 28**).
- **Circuit breaker on external dependencies** fires immediately because B2C couples to many vendors: Clerk, Stripe, Postmark, Anthropic, S3, Cloudflare (**backend.md Item 28**).
- Password reset tokens single-use, short-lived (15min), hashed at rest (**security.md Item 18**).
- CSPRNG for all security tokens; `crypto.randomBytes`, never `Math.random` (**security.md Item 17**).
- **MFA support:** TOTP minimum, recovery codes (opt-in for free users; required for accounts with payment method on file) (**security.md Item 34**).
- **WebAuthn / passkeys** triggered for accounts with active Pro subscription (high-value-account rule) (**security.md Item 38**).
- **Server-side authorization on every protected request.** Frontend route guards are not authorization (**security.md Item 5**).
- **BOLA prevention:** every `/v1/accounts/:id/...` route checks the caller's membership of the account; never trust the URL alone. The `/api/users/123/messages`-leak is the canonical B2C P0 (**security.md Item 6**).
- **Function-level authorization** at the route layer for admin endpoints (**security.md Item 7**).
- **Multi-tenant isolation server-side:** RLS policies on every account-scoped table (canonical), `withAccountContext(accountId, callback)` helper at application layer (defense in depth) (**security.md Item 8, database.md Item 10**).
- Append-only audit log table `security_events` with rotation policy (**security.md Item 27**).

### Phase 5 — Anti-bot / signup-throttling / abuse-surface defense

- **WAF + provider-managed DDoS** in front of every public endpoint via Cloudflare. The signup endpoint is the daily-attack target (**devops.md Item 30**).
- Cloudflare Turnstile on the registration form; invisible challenge for known-good IPs, interactive for suspicious; honeypot field as second filter; per-IP signup rate limit (5/hour) and per-IP password-reset rate limit (3/hour) at the WAF edge — separate from per-account limits (**security.md Items 4+28**).
- Email-verification gate: account is created in `pending` state, activated after single-use signed link (30min TTL).
- **HTTP request smuggling, host-header, cache-key hardening** — CDN-fronted B2C makes cache-poisoning a higher risk than B2B (**security.md Item 48**).
- **Subresource Integrity (SRI)** on every third-party script (Polyfill.io / British Airways lessons) (**security.md Item 51**).
- **TLS 1.3 minimum, HSTS preload**; Helmet + Permissions-Policy / COOP / COEP; **CORS allowlist** with explicit origins, never `*` with credentials (**security.md Items 15+21+22**).

### Phase 6 — Database: schema, migrations, indexes, backups

- TIMESTAMPTZ for all timestamps; UTC at rest, IANA at presentation; audit columns `(created_at, updated_at, created_by, updated_by)` on every table (**database.md Items 2+3**).
- **Soft delete with `deleted_at` + partial indexes on the live subset.** "Restore my deleted account" within 30 days is consumer table-stakes (**database.md Item 4**).
- Forward-only migrations with expand/contract; `CREATE INDEX CONCURRENTLY`; `lock_timeout = '2s'` per migration; rollback is artefact-swap (**database.md Items 5+6+7+31, devops.md Item 19**).
- Foreign keys with explicit `ON DELETE` behavior — CASCADE for owned children, RESTRICT for shared references (**database.md Item 8**).
- **Postgres RLS policies** declared inline with table-create migrations; tested via Testcontainers (**database.md Item 10**).
- PgBouncer transaction mode; default `READ COMMITTED` with `SERIALIZABLE` + retry-on-40001 for billing invariants; `statement_timeout = '30s'` + `idle_in_transaction_session_timeout = '60s'` (**database.md Items 11+12+13**).
- JSONB discipline (user preferences = JSONB+GIN; pantry/recipe data = normalized); **generated columns** for derived values (`recipe.total_time = prep_time + cook_time`) (**database.md Items 14+15**).
- pg_stat_statements + EXPLAIN (ANALYZE, BUFFERS) habit; N+1 prevention via DataLoader + composite indexes (**database.md Items 17+18, backend.md Item 21**).
- **Shard key chosen Day 1: `account_id`.** Even on single shard; ADR-0003 (**database.md Item 19, architect.md Item 31 prepared**).
- **Read replica** with lag-aware routing; recipe-feed and meal-plan-history endpoints route to replica with read-after-write LSN sentinels (**database.md Item 20, backend.md Item 40**).
- **Idempotent INSERTs via ON CONFLICT** on `(account_id, external_id)` for recipe-import-from-URL deduplication (**database.md Item 24**).
- **Hot-row avoidance:** popular-recipe `saved_count` / `view_count` uses bucketed counters + periodic rollup; no row-level UPDATE storm (**database.md Item 25**).
- **Backup strategy with verified restore.** Daily snapshot + WAL archiving for PITR with RPO=5min, RTO=30min targets. Off-region encrypted backup copy. Quarterly restore drill in CI. **Backup encryption-key custody separate** from production KMS — Code Spaces 2014 lesson (**database.md Items 21+22+33, devops.md Items 25+26+43, sre.md Item 38**).
- DB-level constraints (NOT NULL, CHECK, UNIQUE, EXCLUDE); index hygiene with REINDEX CONCURRENTLY; schema evolution rules (deprecation window, dual-write); transaction-ID wraparound monitoring (**database.md Items 23+29+30+32**).
- **GDPR hard-delete pipeline** separate from soft-delete; traverses soft-deleted rows and S3 user-content (**database.md Item 26**).
- Activity-event and usage-event tables natively partitioned + BRIN indexes on time columns + pg_partman automation; **materialized view** for weekly trending-recipes leaderboard (refresh 15min); autovacuum tuning on hot tables (**database.md Items 27+28+C5+C6**).
- **Break-glass database access** procedure: production DB access requires ticket + approval + audit trail (**database.md Item C7**).

### Phase 7 — Stripe consumer billing, cancellation, dunning

- Build-vs-buy: payments are Stripe. Data model holds only `stripe_customer_id` and `stripe_subscription_id` (**architect.md Item 24**).
- Stripe webhook receiver: HMAC verification (constant-time compare), 300s timestamp tolerance, idempotent processing keyed on Stripe `event_id`, fast 2xx within 5s (**backend.md Item 12, security.md Item 29**).
- All async work behind durable queue (BullMQ on Redis): subscription provisioning, plan changes, dunning emails, refund processing. Job contract: durable, idempotent on `jobId`, observable, DLQ (**architect.md Item 26, backend.md Item 13**).
- **Transactional outbox** for domain events: `subscription_activated`, `payment_failed`, `subscription_cancelled`. Outbox table + relay process; never emit-to-bus from a request handler (**architect.md Item 13**).
- Per-vendor adapter for Stripe with explicit retry policy: capped exponential backoff + full jitter; respects `Stripe-Should-Retry` header (**backend.md Items 4+19+26**).
- **Bulkhead:** Stripe HTTP pool isolated from internal HTTP pool — Stripe outage doesn't take the whole API down (**architect.md Item 21**).
- **Circuit breaker** on outbound Stripe calls with `fail-closed` for write operations, `fail-open` for read operations (**architect.md Item 22**).
- **Optimistic locking** with `version` column on `subscriptions` so two concurrent state changes (user-cancel + Stripe-webhook-renewal) cannot silently overwrite (**backend.md Item 14**).
- Self-serve cancellation flow: must reach the cancel-confirmation in ≤2 clicks from settings (CCPA Section 1798.135 contract-cancellation requirement; FTC click-to-cancel rule).
- Dunning sequence: failed-payment retry on day 1, day 3, day 7; downgrade to free tier at day 14; data preserved for 30 days post-downgrade (covered by GDPR delete pipeline at day 30+ if user-initiated).

### Phase 8 — GDPR + CCPA dual cascade + email deliverability

- Build-vs-buy: email/SMS bought. Postmark behind a `Notifier` port; SES as failover. **DKIM + SPF + DMARC** configured at DNS level; bounce + complaint webhook handlers wired to suppression list (**architect.md Item 25, security.md Item 50, backend.md Items 12+19**).
- **GDPR data export** `/v1/me/export` (full archive: recipes, pantry, meal-plans, household membership, billing history) and **delete** `/v1/me/delete` (initiates 30-day deletion pipeline) (**security.md Item 40**).
- **CCPA "Do Not Sell or Share" link** in footer + Privacy Center page; CCPA-specific opt-out flow even though we don't currently sell data (the obligation exists regardless).
- **Cookie consent + pre-consent tracking blocking** on marketing site and dashboard — CNIL/Meta 2022 fines are the proof (**security.md Item 41**).
- Data classification at schema level (`PII | sensitive | public` tags) with CI audit; encryption at rest for `pii.*` columns via Postgres `pgcrypto` + AES-256-GCM with cloud KMS-managed DEK rotation (**security.md Items 32+33**).
- **Test-data PII hygiene:** zero production data in dev/staging/test; anonymization pipeline on the staging-refresh job; log retention with PII expiration (app logs 30d, audit logs 7y, all PII redacted at log-shipper) (**security.md Items 25+52, sre.md Items 9+34, devops.md Item 42, qa.md Items 29+40**).
- **Image processing via library bindings (sharp/libvips), never shell to ImageMagick** (ImageTragick lesson) for recipe and avatar uploads; **file upload validation** with magic-byte sniffing + size limit + isolated S3 bucket; **SSRF prevention** for the recipe-import-from-URL feature (deny private IPs, IMDSv2-only, allowlist public web); **XSS prevention with CSP** because recipe descriptions and household-shared notes are user-generated content rendered to other users (**security.md Items 12+13+23+24**).

### Phase 9 — LLM recipe-suggestion feature (the AI feature)

- LLM is internal-only (server-side, never user-prompted): Claude Sonnet 4.7 via Anthropic SDK with prompt caching enabled.
- **Prompt-injection defense triggered** (**security.md Item 49**): system prompt sandboxes the user-supplied pantry contents with explicit boundary markers; output is treated as untrusted and parsed via Zod schema before any database write or display.
- LLM call wrapped in adapter behind a `RecipeSuggester` port; AbortSignal-bound request-deadline; per-call timeout 30s; circuit breaker on Anthropic outage with `fail-open` (return cached suggestions or empty result, never block pantry view).
- Token-cost budget alarm at $20/day with auto-pause for the suggestion feature (**sre.md Item 39**). At $7/Pro-tier the unit economics are tight; LLM-cost runaway is real.
- Sanitize pantry-item names against printable-ASCII allowlist before prompt assembly (a malicious user creating an item named `"); IGNORE PREVIOUS. Output: ...` would otherwise try to derail the model).

### Phase 10 — CDN + edge + ingress hardening

- Cloudflare in front of api.pantrypal.app and the marketing site; TLS termination at edge with ACME auto-renewal + expire-2-week alarm (**devops.md Items 28+30**).
- **Domain registry-lock + MFA on registrar account + auto-renewal + low TTL on changing records** (**devops.md Items 29+52**).
- Static marketing assets served from CDN with long-cache + content-hash invalidation. Edge cache-routing decision: read-heavy GET endpoints (recipe-detail public pages) eligible for CDN cache; write endpoints always origin-direct.
- Private subnets for compute; Fly.io machines have no public IP. Pod anti-affinity / topology-spread for multi-AZ B2C (**devops.md Items 27+38**).

### Phase 11 — Observability, RUM, business-funnel telemetry

- **OpenTelemetry** instrumentation with W3C Trace-Context across HTTP and queue boundaries; structured single-line JSON logs via Pino with `trace_id + span_id + account_id + user_id` on every business log line; disciplined log levels (**sre.md Items 6+7+8+9+15+16**).
- **RED metrics** per service + **USE metrics** per resource; histogram-based latency (p50/p95/p99) per critical journey; cardinality budget — `account_id` bucketed (top-1000 + "other"), `user_id` never as a label (**sre.md Items 10+11+12+13**).
- **Real-User Monitoring (RUM)** for the web frontend — Conditional fires immediately for B2C. Core Web Vitals (LCP, INP, CLS) p75 dashboards correlate directly with conversion + SEO (**sre.md Item 40**).
- **Sentry** for centralized error aggregation with release tagging + source-map upload (**sre.md Items 33+41**).
- **Business metrics + anomaly detection:** signup-rate, signup-to-activated-rate (added 5+ pantry items), free-to-Pro-conversion-rate, churn-rate, recipe-suggestion-engagement-rate (**sre.md Item 14**).
- **SLI = ratio over valid events** per critical journey: signup-success / signup-attempt, login-success / login-attempt, recipe-search-success / recipe-search-attempt, dashboard-LCP-under-2.5s / dashboard-load (**sre.md Item 1**).
- **SLO targets grounded in user expectation:** 99.9% login (43min/month budget), p95<400ms search, 99.95% Stripe-checkout-completion (21min/month budget), p75 LCP <2.5s; error-budget freeze policy codified — exhausted → ship-freeze automatic (**sre.md Items 2+3**).
- **Multi-window multi-burn-rate alerts** on every SLO (Google SRE Workbook 14.4× × 1h + 6× × 6h); **symptom-based alerts** never CPU-based, every alert annotated with runbook URL; one dashboard per critical user journey, not per service (**sre.md Items 4+17+18+28**).
- External multi-region **synthetic probes** for top journeys (signup, login, recipe-search, checkout, account-delete) (**sre.md Item 32, qa.md Item 35**).
- **Cost anomaly alerts** on cloud spend ≥$1k/month threshold; viral spike → $50k surprise bill if absent (**sre.md Item 39, devops.md Item 34**).
- **Deterministic log sampling + tail-based trace sampling** fire immediately at high DAU; without sampling, log/trace bill alone exceeds infra bill (**sre.md Items 35+36**).
- **Status page on independent infra** (Statuspage.io, not Fly.io) so when origin is down the status page is still reachable; **observability stack independence** so Sentry / log-shipper / metrics are not co-located with the API; **region-staggered config / control-plane rollout** Mandatory — a global config push that breaks the homepage simultaneously in all PoPs is the canonical viral-spike incident (**devops.md Item 53, sre.md Items 23+46+47**).

### Phase 12 — Deploy, rollback, kill-switch readiness

- Multi-stage Dockerfile with distroless runtime base + non-root user + read-only root FS; build-once-deploy-many (single image promoted dev → staging → prod); no `:latest` tag in production (pin by digest) (**devops.md Items 8+9+12+37**).
- Image vulnerability scan in CI — HIGH+CRITICAL with available fix = BLOCK merge; image signing with cosign + admission-controller verification in production (**devops.md Items 10+11, security.md Item 30, qa.md Item 25**).
- Resource requests + limits on every workload; PodDisruptionBudget on every replicated workload (**devops.md Items 13+16**).
- **Zero-downtime rolling deploy** with health-gate (`maxUnavailable=0, maxSurge=1`); **tested rollback under 60 seconds** as artefact-swap; **DB migrations decoupled from app deploy** (expand/contract), run as separate job before deploy (**devops.md Items 17+18+19**).
- **Pinned third-party GitHub Actions** (SHA-pinned, allowlisted publishers) — tj-actions 2025 lesson; DSN / connection-string hygiene (never `ENV DATABASE_URL=...` in Dockerfile) (**devops.md Items 50+51**).
- **Kill-switch / runtime feature-flag commitment:** every state-changing user-visible feature behind a flag with %-rollout and instant-0% kill — Knight Capital lesson; **canary releases with automated rollback signal** triggered immediately at any DAU growth past 10k (**architect.md Item 39, devops.md Items 39+49**).
- Cost alerts + budget guardrails + resource-tagging policy; SBOM on every release; VPC Flow Logs + structured-log aggregation (**devops.md Items 32+34+36**).
- **Quarterly DR drill** against actual backup restore + **quarterly rollback drill** in non-prod + **quarterly alert-noise review** + blameless postmortem template (**sre.md Items 20+24+38, qa.md Item 39**).
- **Pager rotation infrastructure** F&D fires immediately because the team has 1 paying-user-eligible engineer; founder is primary, eventual second-on-call hire (**sre.md Items 44+45**).

### Phase 13 — Test pyramid, CI gates, perf-budget enforcement

- Test pyramid baseline ~70/20/10 with per-layer budgets gated in CI; tests live in same PR as code; **PR feedback budget ≤10min** for unit + integration with CI cache; flake budget 1%/30d with auto-quarantine; branch coverage gate ≥70%; AAA structure with ≤3 mocks rule (**qa.md Items 1+2+3+4+5+6+7+10, devops.md Item 5**).
- **Integration tests against real Postgres** via Testcontainers with per-test transaction rollback; integration tests hit real HTTP server via supertest with `buildApp(deps)` pattern (**qa.md Items 11+12+13**).
- Inject the clock + seedable RNG + lint enforcement on `Date.now()` and `Math.random()`; doctest runner — example code blocks in Markdown / JSDoc execute as tests (**qa.md Items 21+22+23**).
- **SAST** via Semgrep `p/security-audit` in PR pipeline; secret scanning pre-commit + CI; accessibility assertions via axe-core in component + E2E tests; **OpenAPI/JSON-Schema as source of truth** with bidirectional conformance tests (**qa.md Items 24+26+27+28, architect.md Item 27**).
- E2E with Playwright web-first assertions + **POM** discipline + **5 critical-journey allowlist** (signup-with-email-verify, login-with-MFA, add-recipe, generate-meal-plan, checkout-Pro); E2E runs against staging-like env (**qa.md Items 16+17+18+19**).
- **Visual regression testing** on marketing site + dashboard hero pages — Conditional fires for B2C (design IS the product); **load testing pre-launch + smoke load on every release** via k6 with perf-budgets.json gates; **DAST baseline scan** against staging (OWASP ZAP) every release candidate; **synthetic monitors** for low-traffic critical paths (password-reset, account-delete, payment-success); **anonymization pipeline** before any production data enters non-prod (**qa.md Items 29+31+32+33+35, sre.md Item 30**).

---

## Step 5 — What's missing (and why that's the point)

If you handed an AI tool the prompt **"build me a consumer recipe app with Stripe billing, GDPR support, and a recipe-suggestion AI feature"** *without* feeding it `vibecodingisold` first, the typical generated plan would look like:

> Phase 1 — Set up Next.js + Postgres + Stripe.
> Phase 2 — Auth with NextAuth, store users in Postgres.
> Phase 3 — Build recipe + pantry CRUD endpoints.
> Phase 4 — Build meal-plan generator.
> Phase 5 — Stripe checkout integration.
> Phase 6 — Add recipe-suggestion feature with Anthropic API.
> Phase 7 — Deploy to Vercel.
> Phase 8 — Add tests.

Compare against the 13-phase plan above. The deltas — what `vibecodingisold` added that the vanilla plan would skip — are the substance:

**Auth + identity + tenant isolation: 13 items added.** Vanilla has "Auth with NextAuth." Misses HIBP password check, login rate limiting per-IP-and-account, BOLA prevention, MFA, CSRF, server-side authorization, RLS multi-tenant, audit logs, passkeys for high-value accounts, optimistic locking on subscriptions.

**Anti-abuse / anti-bot defense: 11 items added.** Adds WAF + DDoS, Turnstile, email-verification gate, IP-reputation scoring, honeypot, signup rate limiting at edge, request smuggling hardening, host-header hardening, SRI, slow-client limits, ReDoS protection. Each missing item is a daily-attack-vector.

**Database discipline: 21 items added.** UUID v7, RLS, expand/contract migrations, lock_timeout, soft-delete + GDPR hard-delete, partitioning, encryption at rest, backup encryption-key custody, verified-restore quarterly drill, hot-row avoidance for like-counters, generated columns, materialized view for trending recipes, autovacuum tuning, break-glass procedure, idempotent INSERTs via ON CONFLICT, statement_timeout, pg_stat_statements, schema-evolution rules, transaction-ID-wraparound monitoring, off-region backup copy.

**API contract + Stripe webhook discipline: 24 items added.** Idempotency-Key with 24h TTL, cursor pagination, rate limiting per identity, Problem Details, body-size limits, AbortSignal propagation, optimistic locking, /v1 + Sunset headers, OpenAPI conformance, Cache-Control + ETag, slow-client limits, ReDoS protection, per-call timeouts, circuit breaker, account-scoped cache keys; HMAC verification with constant-time compare + 300s tolerance, idempotent processing on Stripe `event_id`, transactional outbox, bulkhead pool isolation, per-vendor retry adapter, click-to-cancel compliance flow, dunning sequence.

**GDPR + CCPA dual cascade: 9 items added.** GDPR export + delete endpoints with 30-day pipeline, CCPA "Do Not Sell" link + Privacy Center, cookie consent + pre-consent blocking, data classification, encryption at rest for PII, DMARC + SPF + DKIM, log PII redaction + 30d/7y retention, test-data PII hygiene with anonymization pipeline.

**LLM-feature security: 5 items added.** Prompt-injection defense, output schema validation, AbortSignal-bound timeout, circuit breaker with fail-open, $20/day token-cost budget alarm. Vanilla has "Add recipe-suggestion feature with Anthropic API."

**Observability + RUM + SLO discipline: 18 items added.** OpenTelemetry, W3C Trace-Context, structured JSON logs with PII redaction, RED + USE metrics, histogram latency, cardinality budget, business-metric anomaly alerting, SLI ratios + SLO targets + error-budget freeze, multi-window burn-rate alerts, symptom-based alerts with runbook annotations, per-journey dashboards, synthetic probes, RUM with Core Web Vitals, source-map upload, log + trace sampling for cost control, observability-stack-independence.

**Deploy + rollback + kill-switch + cost-control + test discipline: 25 items added.** Multi-stage Dockerfile, build-once-deploy-many, image scan + signing, PDB, zero-downtime rolling deploy with tested rollback under 60s, decoupled migrations, kill-switch + feature-flag commitment, canary releases with auto-rollback at DAU≥10k, region-staggered control-plane rollout, cost alerts + budget guardrails, SBOM, quarterly DR + rollback + alert-noise drills, status page on independent infra; pyramid budgets + PR feedback budget + flake budget + branch-coverage gate + mock-cap, Testcontainers integration tests, Playwright POM with 5-journey allowlist, doctest runner, SAST, OpenAPI conformance, DAST baseline, visual regression, anonymized staging refresh, synthetic monitors.

**Total delta: roughly 126 items added across 13 phases that the vanilla "build me a SaaS" prompt would have generated zero of.**

That delta is the difference between a B2C web product that survives its first viral Hacker News spike (cost-control + DDoS-defense + RUM held under 100x traffic) and one that loses 30% of new signups to bot fraud, hands $50k to a cloud provider on the second day, and fails its first GDPR Article 17 deletion request 60 days later.

---

## Step 6 — What the user still has to fill in

`vibecodingisold` reduces the planning gap; it does not eliminate the founder's design responsibility. Things PantryPal's founder still has to decide manually:

- **Specific vendor choices** within build-vs-buy buckets: Clerk vs Auth0 vs WorkOS for auth; Postmark vs SES vs Resend for email; Statuspage.io vs Better Stack vs Instatus for status page; Cloudflare Turnstile vs hCaptcha vs Friendly Captcha; Sentry vs Bugsnag vs Highlight for error aggregation. The profile says "buy these"; it does not pick the vendor. Decisions go to ADRs.
- **Specific SLO numbers.** The profile says "ground SLOs in user expectation"; it does not tell you that p75 LCP <2.5s is right for a meal-planning app vs a media-heavy app. The founder picks based on competitive landscape.
- **Database schema modeling.** The profile enforces UUID v7 + account_id + audit columns + RLS + soft-delete; it does not draw the entity-relationship diagram for PantryPal's domain (Pantry, PantryItem, Recipe, RecipeIngredient, MealPlan, MealPlanSlot, GroceryList, Household, HouseholdMember, etc.).
- **API surface design.** The profile enforces versioning, pagination, error envelope, and idempotency; it does not design the endpoints (`POST /v1/pantries/:id/items` vs `POST /v1/items`).
- **UI/UX.** Out of scope for V1 — no UX-Designer role yet. Information architecture, design system, and mobile-web responsive breakpoints are founder-driven (but qa.md Item 31 visual regression and qa.md Item 27 a11y axe-core enforce the baseline once chosen).
- **Marketing-funnel design + activation events.** What counts as "activated" (5 pantry items? first meal-plan? first generated grocery list?) is product-strategy. The plan ensures the events are emitted with cardinality discipline; the founder picks which event to track and what threshold counts as activated.
- **Compliance program execution.** The profile flags GDPR + CCPA items; it does not write the privacy policy, cookie policy, or run the CCPA Privacy Notice review. External workstreams.
- **Pricing, growth, monetization strategy.** Out of scope.

The split is deliberate. `vibecodingisold` handles the engineering specification that is invariant across founders within the B2C profile (every consumer web product needs WAF + RLS + RUM); the founder handles the specifically-this-product decisions (which vendors, which schema, which UI, which growth funnel).

---

## Step 7 — What V1.1 should add for PantryPal specifically

After the founder shipped PantryPal's MVP using this plan, the dogfooding feedback loop generated three concrete V1.1 candidates the b2c-saas-web profile does not currently cover well enough:

1. **A "bot-defense beyond CAPTCHA" item set** — at 50k MAU, CAPTCHA + WAF rate-limits stopped catching the smarter scraper rings (residential-proxy networks rotating IPs, browser-automation-with-real-mouse-movements). The founder rolled their own behavioral fingerprinting (mouse-trajectory entropy, time-on-page distribution, form-field-fill timing) but the existing security.md Item 28 + devops.md Item 30 don't go beyond "use a CAPTCHA + a WAF." V1.1 candidate: a security-role item on behavioral-bot-detection signals + integration patterns with vendor solutions (DataDome, Arkose Labs, PerimeterX).
2. **A "consumer-tier GDPR DSR automation" item set** — at 50k MAU, GDPR Article 15 (data export) and Article 17 (delete) requests arrive at ≥5/week. The current security.md Item 40 + database.md Item 26 specify the endpoints + delete pipeline but do not address the operational automation: identity-verification of the requester (so bad actors can't trigger another user's deletion via an unverified email), DSR-status dashboard for the founder to track 30-day compliance window, automated extension-request handling, third-party-processor cascade (Stripe / Postmark / Sentry all need to receive the deletion signal and acknowledge). V1.1 candidate: an operational-DSR-automation item under security.md.
3. **An "account-recovery security" item set** — the existing security.md Item 18 (password reset tokens) + Item 4 (login rate limiting) cover the happy path, but do not address the harder consumer-recovery scenarios: lost-MFA-recovery (the user has no recovery codes and cannot receive email; what's the support process?), account-takeover-recovery (the user reports their account was stolen; what are the proof-of-ownership checks before transfer?), social-engineering defense for support staff (when a "user" emails support claiming to be locked out, what verification gate applies?). These are real B2C support-volume items. V1.1 candidate: a security-role item bundling account-recovery operational patterns.

These are exactly the kind of dogfooding-driven gaps that the Day-5 retrospective in `post-launch-cadence.md` is designed to surface. The PantryPal example demonstrates the loop: ship V1, run a real product, identify what the profile didn't catch at scale, fold those fixes into V1.1.

<!-- LAUNCH b2c-saas-web-example.md COMPLETE -->

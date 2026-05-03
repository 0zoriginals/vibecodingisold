---
type: master-template
version: 1.0
generated_at: 2026-05-02
generated_by: synthesis-subagent (part-2)
items_total: 314
roles: 7
profiles_supported: 6
---

# Plan Requirements — vibecodingisold V1

> **Read this before letting any AI tool plan your build.**
> Insert your project context at the top, then have the AI generate a plan that addresses every Mandatory item below appropriate to your project profile.

## How to use this file

1. Fill in the **Context Profile** block below — this anchors every downstream decision.
2. Identify your **Project Type** and decide whether to keep all 314 items or use a profile-filtered subset (recommended for plain-prompt budgets; full set for skill-based tools that can read on demand).
3. Feed the entire document (or filtered slice) to your AI coding tool *before* asking it to plan or scaffold.
4. For every Mandatory item, the AI must produce a concrete plan step or explicitly justify why the item does not apply to your profile.
5. For every Conditional / Flag-and-Defer item, the AI must check the trigger and either include the item or document the deferral with the trigger condition the team will watch for.

## Context Profile (fill before planning)

```yaml
project_name: ___
project_type: [b2b-saas-web | b2c-saas-web | mobile-app | ai-wrapper | marketplace | internal-tool]
primary_stack: [TypeScript+Node | Python+FastAPI | Go | other]
data_store: [Postgres | MySQL | DynamoDB | other]
deployment_target: [AWS | GCP | Azure | Hetzner | Vercel | Fly | other]
expected_scale: [<1k | 1k-10k | 10k-100k | 100k+ DAU]
compliance: [GDPR? CCPA? SOC2? HIPAA? PCI-DSS? none]
auth_model: [cookie-session | bearer-token | OAuth-PKCE | passwordless]
multi_region: [no | active-passive | active-active]
mobile_companion: [yes | no]
llm_integration: [yes-on-user-path | yes-internal-only | no]
```

## Mandatory Items by Domain

### Architecture (39 items)

#### Item 1 — Stateless service tier (Mandatory)

- **What:** Every request handler is replayable on any instance; no module-scope state, no in-memory session/rate-limit/cache.
- **Why now:** Second instance behind a load balancer diverges immediately — sticky sessions become permanent and block zero-downtime deploys.
- Source: `architect.md` Item 1

#### Item 2 — UUID v7 primary keys (Mandatory)

- **What:** Time-ordered UUID v7 PKs everywhere; not auto-increment integers, not UUID v4.
- **Why now:** Auto-increment kills sharding, multi-region writes, offline-first sync; v4 destroys index locality.
- Source: `architect.md` Item 2

#### Item 3 — Multi-tenant model decided Day 1 (Mandatory)

- **What:** Default = shared schema with `tenant_id` column on every tenant-scoped row + Postgres RLS; alternative paths require explicit decision.
- **Why now:** Multi-tenant retrofit is a rewrite of every query, cache key, index, authorization check, and export.
- Source: `architect.md` Item 3 (canonical owner per conflict B1)

#### Item 4 — Repository pattern wraps every database table (Mandatory)

- **What:** No SQL or ORM calls in route handlers; all data access goes through a typed repository per aggregate.
- **Why now:** ORM/engine swap, query-pattern change, or read/write split is impossible once SQL is welded into controllers.
- Source: `architect.md` Item 4

#### Item 5 — Hexagonal (ports & adapters) layout (Mandatory)

- **What:** Domain core depends on no infrastructure; adapters implement ports for DB, queue, HTTP, vendors.
- **Why now:** Without this boundary, infrastructure decisions infect domain logic and the system cannot be tested or evolved.
- Source: `architect.md` Item 5

#### Item 6 — Configuration via env vars validated at startup (Mandatory)

- **What:** Typed schema (Zod / pydantic / envalid) validates every env var at boot; missing/invalid value = fail-fast.
- **Why now:** Silent missing-config bugs surface in production at the worst moment; 12-factor Factor III.
- Source: `architect.md` Item 6

#### Item 7 — Pure-core / impure-shell (Mandatory)

- **What:** Time, randomness, and side effects are *injected* into the domain core; never imported (`Date.now()`, `Math.random()`, `fetch` direct in domain code is banned).
- **Why now:** Welds non-determinism into business logic — tests are flaky-by-design and replay-debugging is impossible.
- Source: `architect.md` Item 7

#### Item 8 — Idempotency-Key as architectural commitment (Mandatory)

- **What:** Every state-changing API accepts `Idempotency-Key`; key format 8-128 chars `[A-Za-z0-9_-]`, body-hash SHA-256, TTL 24h, 409 Problem-Details on conflict, 60s in-flight reaper.
- **Why now:** Retrofit cost is exponential — every endpoint and every consumer's retry logic must be re-audited.
- Source: `architect.md` Item 8 (canonical owner per conflict B2; matches backend Item 1)

#### Item 9 — API versioning Day 1 (Mandatory)

- **What:** URL-prefix versioning (`/v1`) committed Day 1, with documented deprecation policy and Deprecation/Sunset headers.
- **Why now:** First breaking change without a version contract orphans every existing client; mobile and webhooks cannot be force-updated.
- Source: `architect.md` Item 9

#### Item 10 — Backward-compatibility contract (Mandatory)

- **What:** Only additive changes inside a version; breaking changes only at version boundaries with sunset headers.
- **Why now:** Even one silent breaking change destroys client trust and forces cascading client-side hot-fixes.
- Source: `architect.md` Item 10

#### Item 11 — Bounded contexts mapped before code (Mandatory)

- **What:** One source-tree per context (billing, identity, catalog, etc.); no cross-context type sharing.
- **Why now:** One omnibus model becomes a gravitational well that every later feature must fit into.
- Source: `architect.md` Item 11

#### Item 12 — Sync vs async boundary (Mandatory)

- **What:** Every external side effect (email, webhook, search-index, analytics) goes through a queue, not inline in the request handler.
- **Why now:** Cascading-failure architectures don't degrade gracefully — one slow downstream brings down the request graph.
- Source: `architect.md` Item 12

#### Item 13 — Transactional outbox pattern (Mandatory)

- **What:** Domain events written in the same DB transaction as state changes; relay process publishes from outbox table.
- **Why now:** Direct emit-to-bus from a write handler loses events on crash and creates dual-write inconsistency.
- Source: `architect.md` Item 13

#### Item 14 — Vendor-agnostic object storage adapter (Mandatory)

- **What:** One `BlobStore` interface, S3 underneath but swappable to GCS/Azure/MinIO.
- **Why now:** Vendor SDK leakage into business code locks you to one cloud's pricing and policy.
- Source: `architect.md` Item 14

#### Item 15 — No shared database between bounded contexts (Mandatory)

- **What:** Each context owns its tables; cross-context reads via API or events, even when all contexts run in one Postgres instance.
- **Why now:** Shared tables become the integration mechanism — every schema change becomes a cross-team coordination problem.
- Source: `architect.md` Item 15

#### Item 16 — API style decided per surface (Mandatory)

- **What:** REST as default; gRPC for internal RPC; GraphQL only with explicit trigger (>=3 client shapes).
- **Why now:** Mixing styles within one surface fragments error handling, pagination, auth — and locks tooling choices.
- Source: `architect.md` Item 16

#### Item 17 — Read/write separation marker on every repository method (Mandatory)

- **What:** Every repo method tagged read-only or read-write Day 1, even on a single primary.
- **Why now:** Adding read replicas later requires re-auditing every call site to know if it is safe to route to a replica.
- Source: `architect.md` Item 17

#### Item 18 — Caching at repository boundary (Mandatory)

- **What:** Cache layer placed at repo boundary with explicit TTL + invalidation policy per entity (even if Day-1 implementation is no-op).
- **Why now:** Caching bolted on later creates stampede bugs, stale-data correctness bugs, and cross-tenant leakage.
- Source: `architect.md` Item 18

#### Item 19 — Region-aware data model from Day 1 (Mandatory)

- **What:** Every tenant-scoped row carries `region_id`, even when single-region.
- **Why now:** Adding the column later requires backfilling every PII row and rewriting every query with a region predicate.
- Source: `architect.md` Item 19

#### Item 20 — Domain error taxonomy (Mandatory)

- **What:** Typed errors at boundaries (NotFound, Conflict, Forbidden, ValidationFailed); never strings or HTTP-shaped exceptions in the domain.
- **Why now:** String-shaped errors couple business logic to HTTP semantics and lose discriminability.
- Source: `architect.md` Item 20

#### Item 21 — Bulkhead pattern (Mandatory)

- **What:** Separate connection / thread / worker pools per external dependency.
- **Why now:** A slow Stripe API exhausts the global HTTP pool and takes down unrelated request paths (Roblox 2021 lesson).
- Source: `architect.md` Item 21

#### Item 22 — Circuit breaker on every outbound network call (Mandatory)

- **What:** Circuit breaker with explicit fail-mode (fail-open vs fail-closed declared per dependency).
- **Why now:** Without circuit breakers, every downstream brownout cascades into your error budget.
- Source: `architect.md` Item 22

#### Item 23 — Build-vs-buy: authentication is bought (Mandatory)

- **What:** Auth is bought (Auth0/Clerk/Cognito/WorkOS), wrapped behind a domain-owned `Identity` port.
- **Why now:** Rolling your own auth is the highest-CVSS rewrite class; vendor lock-in is mitigated by the port.
- Source: `architect.md` Item 23

#### Item 24 — Build-vs-buy: payments are bought (Mandatory)

- **What:** Stripe/Adyen/Braintree handle PAN; your data model holds only references (customer ID, payment-method token).
- **Why now:** Holding card data triggers PCI-DSS Level-1 scope — a six-figure compliance cost.
- Source: `architect.md` Item 24

#### Item 25 — Build-vs-buy: notifications are bought (Mandatory)

- **What:** Email/SMS/push delivery bought (SES/Postmark/Twilio/SendGrid), behind a single `Notifier` port.
- **Why now:** DKIM/SPF/DMARC, bounce handling, suppression lists are all reasons not to roll your own.
- Source: `architect.md` Item 25

#### Item 26 — Job queue contract (Mandatory)

- **What:** Every job is durable, idempotent on `jobId`, observable, and has a DLQ; never an in-process `setTimeout`.
- **Why now:** Background work as `async () => {}` is lost on crash, unobservable, untestable — every background task becomes a customer-visible defect.
- Source: `architect.md` Item 26

#### Item 27 — Schema-defined contracts at every boundary (Mandatory)

- **What:** Zod for in-process; OpenAPI/proto for cross-process; never untyped JSON across a trust boundary.
- **Why now:** Contract drift between services causes runtime errors that look like data corruption.
- Source: `architect.md` Item 27

#### Item 28 — ADR discipline (Mandatory)

- **What:** Every architectural decision lives in `/adr/NNNN-title.md` with status, context, decision, consequences, alternatives.
- **Why now:** Without ADRs, the *why* evaporates within 6 months and the next engineer relitigates the decision.
- Source: `architect.md` Item 28

#### Item 29 — Configuration tier (Mandatory)

- **What:** Per-value decision: env (boot-time), feature flag (runtime, audited), constant (in code).
- **Why now:** Mis-classifying a constant as a runtime flag (or vice-versa) creates either ops toil or untestable code paths.
- Source: `architect.md` Item 29

#### Item 30 — Workflow / saga engine (Conditional)

- **What:** Long-running multi-step transactions managed by a saga engine (Temporal, Inngest, Restate) with compensating actions.
- **Why now:** Ad-hoc "if step 3 fails, undo step 1 and 2" code becomes uncontainable correctness debt.
- **Trigger:** >=3 atomic steps across >=2 external systems with compensation requirements; first time ad-hoc compensation appears in >=2 places.
- Source: `architect.md` Item 30

#### Item 31 — Sharding strategy committed (Conditional)

- **What:** Shard key chosen and physical sharding plan documented before the trigger fires.
- **Why now:** Sharding under load is an emergency; pre-committing the key keeps the migration to a controlled cutover.
- **Trigger:** Single tenant >10% of a hot table, OR a hot table >100M rows / 200GB, OR write throughput >10k/s sustained, OR per-tenant SLO isolation needed.
- Source: `architect.md` Item 31

#### Item 32 — Multi-region active-active (Conditional)

- **What:** Active-active deployment with explicit conflict-resolution policy; targets RPO <1min / RTO <=5min.
- **Why now:** Single-region failure modes (network partition, region-wide AWS outage) take you down for hours.
- **Trigger:** Users in regions with >150ms RTT *and* latency is a product feature; OR data-residency regulation; OR availability SLO >99.99%.
- Source: `architect.md` Item 32 (canonical per conflict B8; pairs with devops Item 40 for active-passive default)

#### Item 33 — CQRS (Conditional)

- **What:** Separate read and write models when one schema can't efficiently serve both.
- **Why now:** Forcing one schema to do both burns latency on every read or write past a divergence threshold.
- **Trigger:** >=30% of reads need >=4-table JOINs, OR denormalized read would be >10x faster, OR read/write throughput diverges >100x.
- Source: `architect.md` Item 33

#### Item 34 — GraphQL gateway / BFF (Conditional)

- **What:** GraphQL gateway aggregating a federated set of REST/gRPC services for clients.
- **Why now:** Without a BFF, mobile pays a per-screen latency penalty from N+1 backend round-trips.
- **Trigger:** >=3 distinct frontend clients with divergent data shapes AND mobile latency is measured pain AND >=5 backend services.
- Source: `architect.md` Item 34

#### Item 35 — Event sourcing (Conditional)

- **What:** Domain state derived from an immutable event stream; current state is a projection.
- **Why now:** Mandatory audit / replay / point-in-time queries are otherwise impossible to reconstruct.
- **Trigger:** Regulatory immutable audit trail (SOX, HIPAA, financial) AND UPDATE would destroy historical context.
- Source: `architect.md` Item 35

#### Item 36 — Service mesh (Flag-and-Defer)

- **What:** Istio / Linkerd / Cilium for inter-service mTLS, traffic policies, distributed tracing.
- **Why now:** Without explicit mesh, mTLS-everywhere and SOC 2 traffic-encryption evidence are manual.
- **Trigger:** >=5 internal services AND inter-service mTLS / fine-grained traffic policies are compliance-required.
- Source: `architect.md` Item 36

#### Item 37 — Per-tenant database isolation (Flag-and-Defer)

- **What:** Physical DB per tenant for the highest-isolation tier (HIPAA BAA, FedRAMP, certain financial).
- **Why now:** Some contracts require physical, not logical, separation; retrofit requires per-tenant connection routing.
- **Trigger:** Specific enterprise customer's contract demands physical isolation, OR a tenant exceeds 25% of shared infra load.
- Source: `architect.md` Item 37

#### Item 38 — Microservice extraction beyond bounded contexts (Flag-and-Defer)

- **What:** Splitting a bounded context into multiple deployable services.
- **Why now:** Premature microservices add 10x operational overhead without scaling benefit.
- **Trigger:** Independent scale-out of one context becomes a measurable bottleneck AND team org chart aligns with the split.
- Source: `architect.md` Item 38

#### Item 39 — Kill-switch / runtime feature-flag commitment (Mandatory)

- **What:** Every state-changing user-visible feature ships behind a runtime flag with %-rollout, tenant allowlist, and instant 0% kill — no deploy required.
- **Why now:** Knight Capital 2012 ($440M, 45 min) — without a kill-switch, a bad deploy becomes a customer-bankrupting outage.
- Source: `architect.md` Item 39

### Backend (40 items)

#### Item 1 — Idempotency-Key middleware on every state-changing route (Mandatory)

- **What:** Middleware checks `Idempotency-Key`, stores key + body-hash (SHA-256) + response, TTL 24h, 409 on body-hash conflict, 60s in-flight reaper.
- **Why now:** Without it, every retry double-charges, double-creates, double-emails — and clients always retry.
- Source: `backend.md` Item 1 (matches architect Item 8 contract)

#### Item 2 — Schema validation at the boundary, reject unknown fields (Mandatory)

- **What:** Zod (or pydantic / typebox) validates every request body and rejects unknown keys; never coerce silently.
- **Why now:** Coerced unknown fields enable mass-assignment and silent contract drift.
- Source: `backend.md` Item 2

#### Item 3 — Per-call timeout on every outbound call (Mandatory)

- **What:** Explicit timeout on every HTTP, DB, queue, cache call; no bare `fetch(url)`.
- **Why now:** Default Node `fetch` has no timeout — one slow upstream hangs every request thread.
- Source: `backend.md` Item 3

#### Item 4 — Retries with capped exponential backoff and full jitter (Mandatory)

- **What:** AWS-style `sleep = random(0, base * 2^attempt)`, capped at max-delay and max-attempts; only on retry-safe calls.
- **Why now:** `await sleep(1000); retry()` creates retry storms that DDoS the upstream during recovery.
- Source: `backend.md` Item 4

#### Item 5 — Cursor-based pagination as default (Mandatory)

- **What:** Every list endpoint uses opaque cursor (encodes sort key + tiebreaker); never `OFFSET`.
- **Why now:** OFFSET 50000 scans 50000 rows per page; cursor pagination is O(log n).
- Source: `backend.md` Item 5

#### Item 6 — Hard cap on page size and result-set size (Mandatory)

- **What:** Max page size enforced server-side (e.g., 100); max-result-set ceiling on aggregations.
- **Why now:** A client requesting `?limit=1000000` becomes an unintended DoS.
- Source: `backend.md` Item 6

#### Item 7 — Filter, sort, projection allowlist enforced server-side (Mandatory)

- **What:** Only allowlisted fields can be filtered/sorted/projected; reject anything else.
- **Why now:** Open filter/sort surfaces enable index abuse, BOLA bypass, and PII exfiltration.
- Source: `backend.md` Item 7

#### Item 8 — Consistent response envelope (Mandatory)

- **What:** Every success route returns the same envelope shape: `{ data, meta }` (or RFC 9457 problem on error).
- **Why now:** Inconsistent envelopes force client code to special-case every endpoint.
- Source: `backend.md` Item 8

#### Item 9 — RFC 9457 Problem Details for every error response (Mandatory)

- **What:** Every error returns `application/problem+json` with `type` (URN), `title`, `status`, `detail`, `instance`.
- **Why now:** `{ error: "message" }` is unparseable for clients and forfeits the standard error vocabulary.
- Source: `backend.md` Item 9

#### Item 10 — Strict 4xx vs 5xx discipline (Mandatory)

- **What:** 4xx = client must change the request; 5xx = server failed. Validation errors are 422, not 500. Auth = 401/403.
- **Why now:** Incorrect status codes break load-balancer retries, monitoring SLOs, and client error handling.
- Source: `backend.md` Item 10

#### Item 11 — Rate limiting at the API edge (Mandatory)

- **What:** Token-bucket per identity (and per IP for anonymous); standard headers `RateLimit-*` + `Retry-After`; 429 on exhaustion.
- **Why now:** No rate limit = trivially abusable; non-standard headers break client backoff.
- Source: `backend.md` Item 11

#### Item 12 — Webhook receivers (Mandatory)

- **What:** HMAC verify (constant-time) + timestamp tolerance 300s + idempotent processing keyed on event ID + fast 2xx then async work.
- **Why now:** Without HMAC the endpoint is forgeable; without idempotency the sender's retry creates duplicates; slow 2xx triggers sender-side retry storms.
- Source: `backend.md` Item 12 (paired with security Item 29)

#### Item 13 — Inline-vs-async work threshold (Mandatory)

- **What:** Anything past the request budget (e.g., 200ms p95) is offloaded to a queue with 202 Accepted + status endpoint.
- **Why now:** Inline-everything inflates p99 and burns connection slots.
- Source: `backend.md` Item 13

#### Item 14 — Optimistic locking with version columns (Mandatory)

- **What:** Every mutable row has `version int`; UPDATE includes `WHERE version = $expected`; 0 rows = 409 Conflict.
- **Why now:** Last-write-wins silently destroys concurrent edits; the symptom is "user reports their changes vanished."
- Source: `backend.md` Item 14

#### Item 15 — URL-prefix versioning + Deprecation/Sunset headers (Mandatory)

- **What:** `/v1/*`, `/v2/*`; deprecated routes return `Deprecation: true` + `Sunset: <RFC1123 date>` headers.
- **Why now:** Without sunset signaling, clients can't plan migrations and cutover becomes a hard break.
- Source: `backend.md` Item 15

#### Item 16 — Request-ID / Trace-ID propagation (Mandatory)

- **What:** W3C Trace-Context headers (`traceparent`, `tracestate`); generated at edge if missing; injected into every log line.
- **Why now:** Without trace propagation, "find me all logs for this user request" is grep-the-haystack.
- Source: `backend.md` Item 16

#### Item 17 — Graceful shutdown on SIGTERM (Mandatory)

- **What:** SIGTERM listener stops accepting new connections, drains in-flight (timeout 20s default), closes DB/cache/queue connections; total <30s.
- **Why now:** Without drain, every rolling deploy drops in-flight requests — visible to users as random 502s.
- Source: `backend.md` Item 17 (paired with devops Item 15; canonical 30s `terminationGracePeriodSeconds` floor)

#### Item 18 — Liveness vs readiness probes with distinct semantics (Mandatory)

- **What:** Liveness = process responsive (handler <2s, no DB calls); readiness = ready to serve (checks DB/cache); startup grace for slow boot.
- **Why now:** Conflating the two causes restart-loops during DB blips and serves traffic before warm.
- Source: `backend.md` Item 18 (matches sre Items 26+27, devops Item 14)

#### Item 19 — Per-vendor adapter with explicit retry policy (Mandatory)

- **What:** Each external vendor (Stripe, SendGrid, OpenAI) wrapped in an adapter that normalizes errors and declares retry classes.
- **Why now:** Vendor SDK error shapes leak into business code; without normalization, `catch` becomes vendor-specific.
- Source: `backend.md` Item 19

#### Item 20 — Bulk operations: per-item partial-success response (Mandatory)

- **What:** Bulk endpoints return 207-style per-item status array; never all-or-nothing on partial failure.
- **Why now:** All-or-nothing forces clients to retry the whole batch and creates duplicate-side-effect risk.
- Source: `backend.md` Item 20

#### Item 21 — N+1 prevention via DataLoader batching or explicit eager-loading (Mandatory)

- **What:** Batch loader per entity type; loader-batch-size budget; CI test asserts no N+1 on critical reads.
- **Why now:** N+1 is the #1 cause of database-tier overload in OLTP services.
- Source: `backend.md` Item 21

#### Item 22 — Pre-signed URL uploads to object storage (Mandatory)

- **What:** Client uploads directly to S3/GCS via pre-signed URL; backend never proxies bytes.
- **Why now:** Proxying multi-MB uploads burns request threads and bandwidth — and there is no good reason to do it.
- Source: `backend.md` Item 22

#### Item 23 — Body size limits per route (Mandatory)

- **What:** Per-route `maxBodySize` (1MB default for JSON, 10MB for multipart upload metadata); reject 413.
- **Why now:** Default Express `1mb` is global, often misused; oversized JSON is a memory-DoS vector.
- Source: `backend.md` Item 23

#### Item 24 — Request-deadline propagation via AbortSignal (Mandatory)

- **What:** Inbound request deadline threaded through every downstream call via `AbortSignal`; cancellable end-to-end.
- **Why now:** Without it, a cancelled inbound request continues consuming DB and downstream resources.
- Source: `backend.md` Item 24

#### Item 25 — Content-Type / Accept enforcement, JSON-only by default (Mandatory)

- **What:** Reject unsupported `Content-Type` with 415; reject unsupported `Accept` with 406; JSON is the only default.
- **Why now:** Loose content-negotiation is an injection surface (XML XXE, form-urlencoded smuggling).
- Source: `backend.md` Item 25

#### Item 26 — Retry budgets (Mandatory)

- **What:** Cap concurrent retries per dependency (e.g., 10% of inbound RPS); when budget is spent, fail fast.
- **Why now:** Unbounded retries amplify the duplicate flood that already-broken downstreams cannot absorb.
- Source: `backend.md` Item 26

#### Item 27 — Slow-client / connection-level limits (Mandatory)

- **What:** Header timeout, body-read timeout, max concurrent connections per IP, idle-connection close.
- **Why now:** Slowloris and slow-POST attacks (and broken mobile clients) eat connection slots.
- Source: `backend.md` Item 27

#### Item 28 — Circuit breaker on external dependencies (Conditional)

- **What:** Open after N failures within window; half-open probe before close; declare fail-mode (open vs closed) per dependency.
- **Why now:** Without breaker, every brownout cascades into your error budget for the duration of the upstream incident.
- **Trigger:** A dependency has measurable failure modes (>5% error rate over 1 min under normal load) OR recurring slow-upstream cascades.
- Source: `backend.md` Item 28

#### Item 29 — Distributed locks with fencing tokens (Conditional)

- **What:** Redis SET NX EX with fencing token (monotonic counter); validate token at the protected resource.
- **Why now:** Naive Redis SETNX without fencing is incorrect under GC pause / network delay (Kleppmann 2016).
- **Trigger:** Singleton work (cron, periodic reconciliation, leader-only handler) across multiple processes AND not naturally idempotent at data layer.
- Source: `backend.md` Item 29

#### Item 30 — Outbound webhook delivery system (Conditional)

- **What:** Persistent queue, retries with backoff, signed payloads (HMAC), DLQ, per-subscriber rate limit, replay endpoint.
- **Why now:** Naive `setTimeout`-based outbound webhooks lose events on crash and have no replay path.
- **Trigger:** Product offers webhooks to customers (you SEND notifications outbound).
- Source: `backend.md` Item 30

#### Item 31 — Long-running async pattern (Conditional)

- **What:** 202 Accepted + `Location: /jobs/{id}` + status endpoint; client polls or subscribes (SSE).
- **Why now:** Long-blocking HTTP requests time out at proxies and lose results.
- **Trigger:** Operation expected to exceed 2s at p99 (PDF gen, large export, video transcode, AI inference, multi-step orchestration).
- Source: `backend.md` Item 31

#### Item 32 — Streaming responses (Conditional)

- **What:** SSE for unidirectional server-push; WebSocket for bidirectional; chunked transfer for incremental output.
- **Why now:** LLM token streaming, live dashboards, chat apps require sub-second updates.
- **Trigger:** Clients need sub-second updates AND 202+poll loop is too slow.
- Source: `backend.md` Item 32

#### Item 33 — Cache-Control + ETag for read-heavy idempotent endpoints (Conditional)

- **What:** Strong ETag; `Cache-Control: max-age=...`; 304 Not Modified on `If-None-Match`.
- **Why now:** Cuts origin RPS by 50-90% for cacheable reads — and respects edge/CDN caching contracts.
- **Trigger:** A GET endpoint serves >100 RPS sustained AND stale data within seconds is acceptable.
- Source: `backend.md` Item 33

#### Item 34 — Transactional Outbox + Saga (Conditional)

- **What:** Outbox table + relay process + saga coordinator for cross-service consistency.
- **Why now:** Two-phase commit doesn't scale; without outbox+saga you have dual-write inconsistency.
- **Trigger:** A second service is added that must stay consistent with the first OR events must reach a third party with at-least-once + ordering.
- Source: `backend.md` Item 34

#### Item 35 — Job priority queues (Conditional)

- **What:** Multiple queues with priority routing; latency-sensitive jobs separated from batch.
- **Why now:** A nightly report job starves user-facing email delivery in a single-queue worker pool.
- **Trigger:** Latency-sensitive jobs share workers with batch jobs AND batch starves interactive ones, OR a "VIP customer first" SLA exists.
- Source: `backend.md` Item 35

#### Item 36 — Backpressure / load shedding at admission (Flag-and-Defer)

- **What:** Reject (or queue with bound) at admission when in-flight count or queue depth exceeds threshold; 503 with `Retry-After`.
- **Why now:** Accepting all traffic during overload destroys p99 for every active user.
- **Trigger:** First overload incident OR approaching capacity (CPU >70% sustained, queue depth >N for >M seconds, p99 >SLO).
- Source: `backend.md` Item 36

#### Item 37 — Per-tenant bulkhead (Flag-and-Defer)

- **What:** Concurrency cap per tenant for expensive operations; one tenant's bulk job cannot starve others.
- **Why now:** Multi-tenant noisy-neighbor incidents are predictable and damage trust.
- **Trigger:** First "noisy neighbor" incident in multi-tenant SaaS, OR a single tenant's bulk operation observably degrades others' p99.
- Source: `backend.md` Item 37

#### Item 38 — ReDoS / catastrophic-backtracking protection (Mandatory)

- **What:** Use RE2 (or equivalent linear-time engine), or wrap user-input regex in timeout + length cap; ban catastrophic patterns (`(a+)+$`).
- **Why now:** Cloudflare 2019-07-02 (~30 min global) and StackOverflow 2016-07-20 (35 min) — single regex froze the entire service.
- Source: `backend.md` Item 38

#### Item 39 — Tenant-scoped cache keys (Mandatory)

- **What:** Every cache key prefixed with `tenant_id`; tested with cross-tenant cache-leak fuzz test.
- **Why now:** A single missing prefix leaks one tenant's data into another's response — a GDPR breach.
- Source: `backend.md` Item 39

#### Item 40 — Read-after-write consistency token (Conditional)

- **What:** Write returns LSN/sequence; subsequent read includes token; router waits for replica to catch up or routes to primary.
- **Why now:** Without it, "I just saved this and it's not showing up" bug surfaces every time a user reads after writing.
- **Trigger:** Read replicas are introduced for the primary OLTP database (cross-ref database Item 20).
- Source: `backend.md` Item 40

### Database (43 items)

#### Item 1 — Time-Ordered UUID v7 Primary Keys (Mandatory)

- **What:** UUID v7 PK on every table; no auto-increment integers, no UUID v4.
- **Why now:** Time-ordered keys preserve B-tree locality; v4 destroys insert performance at scale.
- Source: `database.md` Item 1 (matches architect Item 2)

#### Item 2 — TIMESTAMPTZ for All Timestamps, UTC at Rest (Mandatory)

- **What:** `TIMESTAMPTZ` everywhere; never `TIMESTAMP` (without TZ); store UTC; convert at presentation.
- **Why now:** TIMESTAMP-without-TZ silently shifts on server-TZ change and DST transitions.
- Source: `database.md` Item 2

#### Item 3 — Audit Columns: created_at, updated_at, created_by, updated_by (Mandatory)

- **What:** Every table has the four audit columns; updated_at maintained by trigger.
- **Why now:** "When did this row change?" is unanswerable post-hoc without these columns.
- Source: `database.md` Item 3

#### Item 4 — Soft Delete with deleted_at and Partial Indexes (Mandatory)

- **What:** `deleted_at TIMESTAMPTZ NULL`; partial indexes `WHERE deleted_at IS NULL`; default queries scope to live rows.
- **Why now:** Hard DELETE is irreversible; soft delete supports undo, audit, and compliance review.
- Source: `database.md` Item 4

#### Item 5 — Forward-Only Migrations with Expand/Contract (Mandatory)

- **What:** Every migration is forward-only; schema changes follow expand (add new) -> migrate (dual-write) -> contract (drop old).
- **Why now:** Reverse migrations are nearly always destructive; expand/contract enables zero-downtime deploys.
- Source: `database.md` Item 5

#### Item 6 — Zero-Downtime ALTER: Forbidden Patterns and Their Replacements (Mandatory)

- **What:** Catalog of forbidden ALTERs (`ADD COLUMN NOT NULL DEFAULT`, `ALTER TYPE`, `RENAME COLUMN`); each has a documented zero-downtime replacement.
- **Why now:** A naive ALTER on a 100M-row table locks the table for hours.
- Source: `database.md` Item 6

#### Item 7 — CREATE INDEX CONCURRENTLY for All Production Indexes (Mandatory)

- **What:** Every production index built with `CONCURRENTLY`; never the blocking variant.
- **Why now:** `CREATE INDEX` (non-concurrent) takes an `ACCESS EXCLUSIVE` lock — every write blocks until done.
- Source: `database.md` Item 7

#### Item 8 — Foreign Keys with Explicit ON DELETE Behavior (Mandatory)

- **What:** Every FK declares `ON DELETE` (CASCADE | SET NULL | RESTRICT | NO ACTION) explicitly; no defaults.
- **Why now:** Default `NO ACTION` differs subtly from `RESTRICT` and from MySQL InnoDB defaults — silent data corruption risk.
- Source: `database.md` Item 8

#### Item 9 — Multi-Tenancy: Row-Level tenant_id on Day 1 (Mandatory)

- **What:** Every tenant-scoped table has `tenant_id UUID NOT NULL`; FK to tenants; included in every index.
- **Why now:** Adding `tenant_id` later requires backfilling every row and rewriting every query (matches architect Item 3).
- Source: `database.md` Item 9

#### Item 10 — Postgres Row-Level Security (RLS) Policies (Mandatory)

- **What:** RLS enabled on every tenant-scoped table; policies enforce `tenant_id = current_setting('app.tenant_id')`.
- **Why now:** Application-only enforcement misses one query and leaks tenant data; RLS is the database-level guarantee.
- Source: `database.md` Item 10 (canonical owner per conflict B1)

#### Item 11 — Connection Pooling via PgBouncer in Transaction Mode (Mandatory)

- **What:** PgBouncer in transaction-pooling mode; app pool sized to handle bursts; no session-level features (prepared statements need workaround).
- **Why now:** Postgres connections cost ~10MB each — 1000 client connections without pooling = 10GB RAM.
- Source: `database.md` Item 11

#### Item 12 — READ COMMITTED Default, SERIALIZABLE for Invariants, Deadlock Retries (Mandatory)

- **What:** Default isolation READ COMMITTED; explicit SERIALIZABLE for cross-row invariants; SQLSTATE 40001 retry loop.
- **Why now:** Without retries, SERIALIZABLE deadlocks surface as random 500s; without SERIALIZABLE, race conditions corrupt invariants.
- Source: `database.md` Item 12

#### Item 13 — Statement and Idle-in-Transaction Timeouts (Mandatory)

- **What:** `statement_timeout` (e.g., 30s), `idle_in_transaction_session_timeout` (e.g., 60s), `lock_timeout` (e.g., 5s).
- **Why now:** Without timeouts, one stuck query can lock writes indefinitely and prevent autovacuum.
- Source: `database.md` Item 13

#### Item 14 — JSONB Discipline: When to Use, How to Index, When to Normalize (Mandatory)

- **What:** JSONB only for genuinely-schemaless data; GIN index on `jsonb_path_ops`; promote to columns when query patterns stabilize.
- **Why now:** Naive JSONB-as-bucket-of-everything is unindexable, unqueryable, and balloons row size.
- Source: `database.md` Item 14

#### Item 15 — Generated Columns for Derived Values (Mandatory)

- **What:** `GENERATED ALWAYS AS (...) STORED` for any value derived from other columns; never recompute in app.
- **Why now:** App-side recomputation drifts from DB values across replicas, ETL, and direct SQL.
- Source: `database.md` Item 15

#### Item 16 — Keyset (Cursor) Pagination, Never OFFSET (Mandatory)

- **What:** WHERE `(sort_key, id) > (last_sort_key, last_id) ORDER BY sort_key, id LIMIT n`; opaque cursor encodes both.
- **Why now:** OFFSET 100000 reads 100000 rows per page; keyset is O(log n) regardless of position.
- Source: `database.md` Item 16

#### Item 17 — pg_stat_statements + EXPLAIN (ANALYZE, BUFFERS) Habit (Mandatory)

- **What:** `pg_stat_statements` enabled; weekly review of top-N by total_time; EXPLAIN (ANALYZE, BUFFERS) before optimizing.
- **Why now:** Without baseline observability, optimization is guesswork — and bloat/missing indexes are invisible.
- Source: `database.md` Item 17

#### Item 18 — N+1 Prevention at the Query Layer (Mandatory)

- **What:** Use SQL JOIN, `IN (?)` batching, or LATERAL; never one query per parent row.
- **Why now:** N+1 destroys list-endpoint latency and is the #1 cause of OLTP-tier overload.
- Source: `database.md` Item 18

#### Item 19 — Choose the Shard Key on Day 1, Even on a Single Shard (Mandatory)

- **What:** Document chosen shard key (almost always `tenant_id`); enforce co-location of related rows in current single shard.
- **Why now:** Sharding under load is an emergency; pre-committing the key keeps it to a controlled cutover.
- Source: `database.md` Item 19

#### Item 20 — Read Replicas with Lag-Aware Routing and Read-After-Write Sentinels (Mandatory)

- **What:** Replica routing checks current LSN vs replica LSN; read-after-write requests pinned to primary or use LSN sentinel.
- **Why now:** Naive replica routing creates "I just saved this and it disappeared" bugs and fragile UX.
- Source: `database.md` Item 20

#### Item 21 — Backup Strategy: Frequency, Encryption, Verified Restore Drills (Mandatory)

- **What:** Automated daily logical + continuous WAL; encrypted at rest; documented quarterly restore drill.
- **Why now:** GitLab 2017-01-31 (6h data loss): all five backup mechanisms broken at once; only restore drills catch this.
- Source: `database.md` Item 21

#### Item 22 — Point-in-Time Recovery via WAL Archiving with RPO Targets (Mandatory)

- **What:** WAL archived continuously to off-region storage; RPO target documented (e.g., <=5 min); restore-to-timestamp tested.
- **Why now:** Daily backup + no WAL = up to 24h data loss on a corruption event.
- Source: `database.md` Item 22

#### Item 23 — Database-Level Constraints Over Application Validation (Mandatory)

- **What:** NOT NULL, CHECK, UNIQUE, EXCLUDE constraints in the schema; never rely solely on app-side checks.
- **Why now:** Application-only checks miss every direct-SQL ETL, every other service, every manual hot-fix.
- Source: `database.md` Item 23

#### Item 24 — Idempotent INSERTs via ON CONFLICT and Unique Constraints (Mandatory)

- **What:** `INSERT ... ON CONFLICT (idempotency_key) DO NOTHING/UPDATE`; unique constraint on the dedupe key.
- **Why now:** Application-side "check then insert" has a race; ON CONFLICT is atomic.
- Source: `database.md` Item 24

#### Item 25 — Hot-Row Avoidance: Bucketed Counters and Append-Only Accumulators (Mandatory)

- **What:** Replace `UPDATE counters SET n=n+1` with bucketed inserts + periodic aggregation.
- **Why now:** A single hot row serializes every concurrent writer through one row lock.
- Source: `database.md` Item 25

#### Item 26 — GDPR Hard-Delete Pipeline Separate from Soft Delete (Mandatory)

- **What:** Soft-delete pipeline for UX; separate hard-delete pipeline triggered by GDPR DSAR; cascades to backups + replicas + analytics.
- **Why now:** GDPR Article 17 right to erasure requires actual erasure, not just `deleted_at`.
- Source: `database.md` Item 26

#### Item 27 — Native Partitioning + BRIN Indexes for Time-Series / Append-Only (Mandatory)

- **What:** Range-partitioned by month/week; BRIN index on time column; old partitions detached and archived.
- **Why now:** Mono-table append-only growth eventually breaks vacuum, breaks indexes, and breaks query plans.
- Source: `database.md` Item 27

#### Item 28 — Materialized Views with Explicit Refresh Strategy (Mandatory)

- **What:** Materialized view for heavy aggregates; `REFRESH MATERIALIZED VIEW CONCURRENTLY` on a schedule; staleness contract documented.
- **Why now:** Recomputing aggregates per request burns CPU; MV with explicit refresh decouples read latency from compute cost.
- Source: `database.md` Item 28

#### Item 29 — Index Hygiene: Detect Unused, Bloat, REINDEX CONCURRENTLY (Mandatory)

- **What:** `pg_stat_user_indexes` weekly review for unused; `pgstattuple` for bloat; REINDEX CONCURRENTLY when needed.
- **Why now:** Unused indexes slow every write; bloated indexes inflate storage and slow scans.
- Source: `database.md` Item 29

#### Item 30 — Schema Evolution Rules: Deprecation Window, Dual-Write, Versioned Compatibility (Mandatory)

- **What:** Deprecation window before drop (>=1 release); dual-write during transition; versioned schemas for cross-service.
- **Why now:** Without an evolution protocol, every schema change becomes a coordinated outage.
- Source: `database.md` Item 30

#### Item 31 — Per-Statement lock_timeout and Migration-Tool Lock Discipline (Mandatory)

- **What:** Every migration sets `lock_timeout` (e.g., 5s); migration tool fails fast on lock contention.
- **Why now:** GitHub 2018-10-21 (24h+) — long-held lock during migration cascaded into a multi-hour outage.
- Source: `database.md` Item 31

#### Item 32 — Transaction-ID Wraparound Monitoring + Pre-Emptive Vacuum-Freeze (Mandatory)

- **What:** Monitor `age(datfrozenxid)`; alert at 200M; pre-emptive `VACUUM FREEZE` on hot tables.
- **Why now:** Sentry 2015 / Mailchimp 2019 — XID wraparound forces emergency single-user mode and hours of downtime.
- Source: `database.md` Item 32

#### Item 33 — Backup Encryption-Key Custody Separation (Mandatory)

- **What:** Backup encryption keys held in a separate AWS account / KMS / cloud than production; ransomware-survivable.
- **Why now:** Code Spaces 2014 — attacker compromised production AND backups in same blast radius; company shut down.
- Source: `database.md` Item 33

#### Item C1 — Per-Tenant Database Isolation (Conditional)

- **What:** Separate database per tenant for the highest-isolation tier; per-tenant connection routing.
- **Why now:** Some contracts require physical (not logical) isolation.
- **Trigger:** Tenant requires legal/contractual hard isolation (HIPAA-PHI, FedRAMP, EU residency mandate); OR a tenant >15-25% of total data.
- Source: `database.md` (Conditional cluster)

#### Item C2 — Sharding Implementation (Conditional)

- **What:** Horizontal partitioning across multiple Postgres instances using the Day-1 shard key.
- **Why now:** Single-instance vertical scaling caps out (~80k IOPS, ~2-4 TB).
- **Trigger:** Postgres primary CPU >70% peak after vertical scaling; OR DB size >2-4 TB; OR write throughput >10-20k TPS sustained.
- Source: `database.md` (Conditional cluster)

#### Item C3 — Multi-Region Active-Active Database (Conditional)

- **What:** Multi-region writeable Postgres (Citus-Cosmos style) or per-region primaries with conflict resolution.
- **Why now:** Cross-region latency makes single-primary unacceptable for write-heavy global workloads.
- **Trigger:** Customers in multiple regions where >100ms RTT to primary is unacceptable; OR data-residency regulation; OR sub-region failover RTO required.
- Source: `database.md` (Conditional cluster)

#### Item C4 — Logical Replication for Major Upgrade / Migration (Conditional)

- **What:** Logical replication slot for zero-downtime major-version upgrade or migration to a new managed service.
- **Why now:** pg_upgrade is too slow on large DBs; logical replication enables cutover with minimal downtime.
- **Trigger:** Major-version Postgres upgrade required on a 24/7 system with sub-minute RTO budget.
- Source: `database.md` (Conditional cluster)

#### Item C5 — Autovacuum Tuning (Conditional)

- **What:** Per-table `autovacuum_vacuum_scale_factor` and `autovacuum_naptime` tuned for hot tables.
- **Why now:** Default autovacuum can't keep up with high-write tables; bloat accumulates and queries slow.
- **Trigger:** A table consistently shows `dead_tup / live_tup > 30%`; OR autovacuum_workers saturated; OR specific tables outpace default cadence.
- Source: `database.md` (Conditional cluster)

#### Item C6 — Partitioning Automation (Conditional)

- **What:** Automated partition creation/detach via `pg_partman` or equivalent; scheduled job creates next-period partitions.
- **Why now:** Manual partition creation eventually misses, and writes start failing or creating overflow.
- **Trigger:** >=1 table partitioned by time AND in active production for >1 month.
- Source: `database.md` (Conditional cluster)

#### Item C7 — Auditable Elevated Database Access (Conditional)

- **What:** Break-glass access path with session logging, time-bound, requires approval; SOC 2 / ISO 27001 / HIPAA evidence.
- **Why now:** Restricted prod access is correct, but incident response needs an auditable elevation path.
- **Trigger:** Prod DB access restricted to small ops group AND incident response may require ad-hoc query access; OR a compliance control requires it.
- Source: `database.md` (Conditional cluster)

#### Item F1 — Multi-Region Active-Active (Postgres-Native) (Flag-and-Defer)

- **What:** Multi-master Postgres deployment with conflict resolution policy declared per table.
- **Why now:** Some workloads truly need active-active writes; Postgres-native solutions (BDR, etc.) carry operational cost.
- **Trigger:** Single primary cannot serve writes from all regions within latency budget AND read-only replicas insufficient.
- Source: `database.md` (F&D cluster)

#### Item F2 — Temporal / Bitemporal Tables (Flag-and-Defer)

- **What:** SQL:2011 temporal tables (`SYSTEM_VERSIONING`) or per-row history tables for "as-of" queries.
- **Why now:** Audit "what did this row look like on date X?" beyond what *_history tables provide.
- **Trigger:** Regulatory or audit requirement for full point-in-time queries beyond backup-restore granularity.
- Source: `database.md` (F&D cluster)

#### Item F3 — Distributed SQL (CockroachDB / Yugabyte / Citus) (Flag-and-Defer)

- **What:** Migration from single-Postgres to distributed-SQL engine.
- **Why now:** Some scale points genuinely exceed single-Postgres + sharding.
- **Trigger:** Single Postgres demonstrably saturated AND hand-rolled sharding has become a maintenance drag.
- Source: `database.md` (F&D cluster)

### Security (52 items)

#### Item 1 — Argon2id password hashing with ASVS V2.4 parameters (Mandatory)

- **What:** Argon2id (m=19MiB, t=2, p=1 minimum); never bcrypt for new code, never SHA-* for passwords.
- **Why now:** SHA-256(password) is crackable at billions/sec on consumer GPUs.
- Source: `security.md` Item 1

#### Item 2 — OAuth 2.1 with PKCE on every authorization-code flow (Mandatory)

- **What:** OAuth 2.1 + PKCE (S256) on every browser/native client; no implicit flow.
- **Why now:** Implicit flow deprecated by OAuth 2.1; PKCE blocks code-interception attacks.
- Source: `security.md` Item 2

#### Item 3 — Session cookie attributes (HttpOnly, Secure, SameSite, host-only) (Mandatory)

- **What:** `HttpOnly; Secure; SameSite=Strict` (or Lax with CSRF token); host-only (no `Domain=` unless needed); short Max-Age.
- **Why now:** Default cookies are XSS-readable, sniffable, and CSRF-vulnerable.
- Source: `security.md` Item 3

#### Item 4 — Login rate limiting per-IP and per-account with non-DoS lockout (Mandatory)

- **What:** Per-IP burst limit + per-account exponential delay; CAPTCHA escalation; lockout that doesn't enable account-DoS.
- **Why now:** Snowflake 2024 / Twilio Authy 2024 — credential stuffing is the #1 account-takeover vector.
- Source: `security.md` Item 4

#### Item 5 — Server-side authorization on every protected request (Mandatory)

- **What:** Authorization check at every protected handler; no client-side-only checks; no "trusted" header bypass.
- **Why now:** Client-side authorization is trivially bypassed via curl.
- Source: `security.md` Item 5

#### Item 6 — Object-level authorization (BOLA / IDOR prevention) (Mandatory)

- **What:** Every resource access checks `resource.owner == current_user` (or tenant equivalent); never trust route param.
- **Why now:** OWASP API Top 10 #1 (BOLA) — most-exploited vulnerability class in modern APIs.
- Source: `security.md` Item 6

#### Item 7 — Function-level authorization at the route layer (Mandatory)

- **What:** Route-layer middleware checks role/permission before handler runs; no route-by-route ad hoc.
- **Why now:** Easy to forget on a new admin endpoint; route-layer enforcement makes it impossible to forget.
- Source: `security.md` Item 7

#### Item 8 — Multi-tenant isolation enforced server-side (Mandatory)

- **What:** RLS *and* application-scoped query helper as defense in depth (Postgres profile); scoped helper alone (Conditional, non-Postgres datastore).
- **Why now:** Application-only enforcement misses one query and leaks tenant data.
- Source: `security.md` Item 8 (paired with database Item 10)

#### Item 9 — Schema-based input validation at the trust boundary (Mandatory)

- **What:** Zod (or pydantic / typebox) validates every input at the boundary; allowlist, not denylist; reject unknown fields.
- **Why now:** Without schema validation, every handler is its own injection surface.
- Source: `security.md` Item 9

#### Item 10 — Parameterized queries and ORM-managed SQL (Mandatory)

- **What:** Every query uses parameter binding; no string interpolation; no Raw SQL with user input.
- **Why now:** MOVEit 2023 (CVE-2023-34362) — vendor-side string interpolation in SQL caused mass data breach.
- Source: `security.md` Item 10

#### Item 11 — OS command-injection prevention (Mandatory)

- **What:** `execFile(cmd, [args])`, never `exec(string)`; never shell-quote user input; prefer library bindings over shelling out.
- **Why now:** `exec` with user input = trivial RCE.
- Source: `security.md` Item 11

#### Item 12 — SSRF prevention (Mandatory)

- **What:** Deny private IPs (RFC 1918, link-local, loopback); IMDSv2 only; allowlist destinations; re-validate redirects.
- **Why now:** Capital One 2019 (~$190M, 100M records) — SSRF -> IMDS -> privileged role.
- Source: `security.md` Item 12

#### Item 13 — XSS prevention with context-aware encoding and Content-Security-Policy (Mandatory)

- **What:** Context-aware encoding (HTML, attribute, JS, URL); CSP `script-src 'self' 'nonce-...'`; never `dangerouslySetInnerHTML` without sanitization.
- **Why now:** Stored XSS leads directly to account takeover and data exfiltration.
- Source: `security.md` Item 13

#### Item 14 — Mass assignment / over-posting prevention (Mandatory)

- **What:** Allowlist of updateable fields per endpoint; reject unknown fields; never `User.update(req.body)`.
- **Why now:** Mass assignment lets users escalate (e.g., set `role: "admin"`) by adding a field to JSON.
- Source: `security.md` Item 14

#### Item 15 — TLS 1.3 minimum, HSTS preload, modern cipher suites (Mandatory)

- **What:** TLS 1.3 (1.2 only when client compat required); HSTS with `preload`; ECDHE+AES-GCM only.
- **Why now:** TLS 1.0/1.1 deprecated since 2020; weak suites enable downgrade attacks.
- Source: `security.md` Item 15

#### Item 16 — JWT pitfalls (Mandatory)

- **What:** alg allowlist (no `none`, no symmetric/asymmetric confusion), aud/iss enforcement, signature verified before claim parsing, short expiry.
- **Why now:** Every classic JWT attack (alg=none, key confusion) is still in tutorials.
- Source: `security.md` Item 16

#### Item 17 — CSPRNG for all security tokens (Mandatory)

- **What:** `crypto.randomBytes` (Node), `secrets` (Python), `crypto/rand` (Go); never `Math.random()` for any security-relevant value.
- **Why now:** Math.random is predictable; predicting a session token = account takeover.
- Source: `security.md` Item 17

#### Item 18 — Password reset tokens: single-use, short-lived, hashed at rest (Mandatory)

- **What:** Opaque high-entropy token, max 1h TTL, single-use (invalidated after use or new request), stored hashed.
- **Why now:** Plaintext-stored or reusable reset tokens enable mass account takeover from a DB leak.
- Source: `security.md` Item 18

#### Item 19 — No secrets in repo: gitleaks pre-commit + GitHub push protection (Mandatory)

- **What:** gitleaks pre-commit hook; GitHub Advanced Security push protection; CI scan; documented rotation if leak occurs.
- **Why now:** A single leaked AWS key = $50k bill within hours; rotation is non-trivial after the fact.
- Source: `security.md` Item 19 (rotation cadence canonical: 90 days)

#### Item 20 — Secrets loaded from a secret manager at runtime (Mandatory)

- **What:** AWS Secrets Manager / GCP Secret Manager / HashiCorp Vault; loaded at boot via IAM/OIDC; never `.env` in prod.
- **Why now:** `.env` files leak via misconfigured backups, image layers, and CI logs.
- Source: `security.md` Item 20 (paired with devops Item 24)

#### Item 21 — Security headers via Helmet defaults plus Permissions-Policy / COOP / COEP (Mandatory)

- **What:** Helmet (or framework equivalent) with all defaults on; explicit Permissions-Policy, COOP, COEP, CORP.
- **Why now:** Each missing header is a known attack class (clickjacking, MIME-sniff, Spectre).
- Source: `security.md` Item 21

#### Item 22 — CORS allowlist with explicit origins; never `*` with credentials (Mandatory)

- **What:** Explicit origin list; `credentials: true` requires single named origin per request; preflight cache tuned.
- **Why now:** `Access-Control-Allow-Origin: *` with credentials is rejected by browsers — but tutorials still show it and the fix often becomes "echo Origin", which is worse.
- Source: `security.md` Item 22

#### Item 23 — File upload validation (Mandatory)

- **What:** Magic-byte sniffing (not just extension); size limit per type; isolated storage bucket; AV scan if accepting from untrusted users.
- **Why now:** Upload-as-vector-for-RCE has been the dominant exploit class for a decade.
- Source: `security.md` Item 23

#### Item 24 — Image processing via library bindings; never shell to ImageMagick (Mandatory)

- **What:** sharp / libvips bindings (process boundary, capability-restricted); never shell out to `convert`.
- **Why now:** ImageMagick CVE history is enormous; shell-out adds command-injection on top.
- Source: `security.md` Item 24

#### Item 25 — Structured logging with PII/secret redaction at the logger layer (Mandatory)

- **What:** Logger middleware redacts known sensitive keys (`password`, `token`, `authorization`, credit-card, SSN); never log raw req body.
- **Why now:** Once PII hits log storage, GDPR right-to-erasure becomes a compliance nightmare.
- Source: `security.md` Item 25

#### Item 26 — Error handling: generic 500 to client, full trace server-side only (Mandatory)

- **What:** Client gets opaque error ID + generic message; full stack/trace logged server-side keyed by ID.
- **Why now:** Stack traces leak internals (paths, package versions, query shapes) — a recon goldmine.
- Source: `security.md` Item 26

#### Item 27 — Append-only audit log for security events (Mandatory)

- **What:** Auth events, permission changes, admin actions logged to append-only store; tamper-evident hash chain optional.
- **Why now:** Without it, post-incident "who did what when" is unanswerable.
- Source: `security.md` Item 27

#### Item 28 — API rate limiting per identity (Mandatory)

- **What:** Token-bucket per user / API key / tenant + per-endpoint; standard `RateLimit-*` + `Retry-After` headers.
- **Why now:** Per-IP rate limit alone is bypassed by IP rotation; per-identity is the real ceiling.
- Source: `security.md` Item 28

#### Item 29 — Webhook signature verification (Mandatory)

- **What:** HMAC-SHA-256 over body+timestamp; constant-time compare; timestamp tolerance 300s; reject without sig.
- **Why now:** Without HMAC the webhook is forgeable; without timestamp it's replayable.
- Source: `security.md` Item 29 (canonical 300s tolerance; matches backend Item 12)

#### Item 30 — Dependency vulnerability scanning in CI with severity gate (Mandatory)

- **What:** Snyk / Trivy / npm audit on every PR; HIGH+CRITICAL with available fix BLOCK merge; CRITICAL without fix blocks until exception ticket (14-day SLA); MEDIUM auto-PR via Renovate.
- **Why now:** Without a gate, CVE backlog accumulates and the next zero-day is unfindable in the noise.
- Source: `security.md` Item 30 (canonical owner per conflict B5; matches devops Item 10, qa Item 25)

#### Item 31 — Lockfile discipline and reproducible installs (Mandatory)

- **What:** `npm ci` / `pnpm install --frozen-lockfile` / `pip install --require-hashes`; lockfile committed; CI fails if drift.
- **Why now:** `npm install` resolves new versions silently — a transitively-malicious package can land between local and CI.
- Source: `security.md` Item 31

#### Item 32 — Data classification at the schema level (Mandatory)

- **What:** Tag columns: PII / sensitive / public; tagging drives encryption, redaction, retention, GDPR export.
- **Why now:** Without classification, GDPR/CCPA work becomes manual archaeology.
- Source: `security.md` Item 32

#### Item 33 — Encryption at rest for sensitive data (Mandatory)

- **What:** AES-256-GCM via cloud KMS; envelope encryption (DEK + KEK); no app-side raw symmetric keys.
- **Why now:** Storage compromise without encryption = full data leak.
- Source: `security.md` Item 33

#### Item 34 — MFA support with TOTP minimum, recovery codes, step-up for admin (Mandatory)

- **What:** TOTP (RFC 6238) Day 1; recovery codes; step-up MFA for admin actions; WebAuthn optional.
- **Why now:** Snowflake 2024 — non-MFA accounts were the breach vector.
- Source: `security.md` Item 34

#### Item 35 — NoSQL injection sanitization for MongoDB-style operators (Conditional)

- **What:** Strip MongoDB operators (`$ne`, `$gt`) from user input; use schema-level type coercion.
- **Why now:** `{username: {$ne: null}}` bypasses login if input is naively passed to the query.
- **Trigger:** App uses MongoDB, Mongoose, or any document store accepting filter objects derived from request input.
- Source: `security.md` Item 35

#### Item 36 — XML external-entity (XXE) hardening (Conditional)

- **What:** Disable external entity resolution in XML parser; use libxml2 secure mode or equivalent.
- **Why now:** XXE = SSRF + file read; classic OWASP top-10 issue.
- **Trigger:** App parses XML — SOAP, SAML SSO, OOXML (DOCX/XLSX), SVG with embedded XML, RSS.
- Source: `security.md` Item 36

#### Item 37 — mTLS between internal services (Conditional)

- **What:** Mutual TLS for all service-to-service traffic; cert rotation automated; SPIFFE/SPIRE optional.
- **Why now:** Network-level encryption alone is insufficient under HIPAA/PCI; mTLS provides identity.
- **Trigger:** >=2 internal services across networks you don't fully control OR compliance mandate (HIPAA, PCI-DSS).
- Source: `security.md` Item 37

#### Item 38 — WebAuthn / passkeys for high-value accounts (Conditional)

- **What:** WebAuthn for admin / finance / healthcare accounts; resident-key support; recovery via secondary factor.
- **Why now:** TOTP is phishable; WebAuthn is phishing-resistant.
- **Trigger:** Product handles admin / finance / healthcare / customer-support accounts that can act on customer data.
- Source: `security.md` Item 38

#### Item 39 — License scanning to catch GPL/AGPL contamination (Conditional)

- **What:** SPDX scan in CI; gate on AGPL (poisons SaaS) and GPL in shipped binaries.
- **Why now:** Accidental AGPL inclusion in proprietary SaaS code = legal liability.
- **Trigger:** Product is sold as closed-source SaaS or distributed binary.
- Source: `security.md` Item 39 (paired with devops Item 45)

#### Item 40 — GDPR data export and deletion endpoints (Conditional)

- **What:** API + admin UI for DSAR export (machine-readable) and deletion (hard delete cascading); ticketed with SLA.
- **Why now:** GDPR Article 15 (access) and 17 (erasure) require technical implementation, not just policy.
- **Trigger:** App processes EU/EEA/UK personal data (also CCPA/CPRA, LGPD).
- Source: `security.md` Item 40

#### Item 41 — Cookie consent and pre-consent tracking blocking (Conditional)

- **What:** Consent banner; analytics/ad scripts gated until consent; granular categories; documented record of consent.
- **Why now:** Pre-consent tracking is GDPR violation #1 (CNIL fines).
- **Trigger:** App accessible to EU/EEA/UK residents AND drops any cookie/local-storage beyond strictly-necessary.
- Source: `security.md` Item 41

#### Item 42 — Third-party penetration test (Flag-and-Defer)

- **What:** Annual + before SOC 2 audit + before enterprise sales; CREST / OSCP-credentialed firm.
- **Why now:** Internal teams have blind spots; SOC 2 / enterprise buyers require attestation.
- **Trigger:** Pre-SOC 2 Type II window; OR first enterprise contract requesting recent pen-test attestation; OR public availability with paying customers.
- Source: `security.md` Item 42

#### Item 43 — Public bug-bounty program (Flag-and-Defer)

- **What:** HackerOne / Bugcrowd / Intigriti program with payout schedule and triage SLA.
- **Why now:** Crowdsourced security catches what internal teams miss.
- **Trigger:** Post-Series-A OR >=100k users with non-trivial PII OR consumer-trust verticals (financial, health).
- Source: `security.md` Item 43

#### Item 44 — HSM-backed key custody / FIPS 140-3 (Flag-and-Defer)

- **What:** Keys in CloudHSM / dedicated HSM; FIPS 140-2/-3 validated.
- **Why now:** Some compliance regimes (US federal, FedRAMP Moderate+) require validated key custody.
- **Trigger:** Compliance requires FIPS 140-2/-3; OR processing card data at scale (PCI-DSS L1).
- Source: `security.md` Item 44

#### Item 45 — Bring-your-own-key (BYOK) / customer-managed keys (Flag-and-Defer)

- **What:** Per-tenant CMK in customer's KMS; envelope-encrypted DEKs; revocation = data inaccessibility.
- **Why now:** Enterprise procurement increasingly demands customer-controlled keys.
- **Trigger:** Enterprise procurement asks "can we use our own KMS key?"; OR vertical compliance demands separability.
- Source: `security.md` Item 45

#### Item 46 — Compromised-password check on registration and reset (Mandatory)

- **What:** HIBP k-anonymity API check on every register / reset; reject if found in breach corpus.
- **Why now:** Snowflake 2024 / Twilio Authy 2024 — pre-compromised passwords drive credential stuffing.
- Source: `security.md` Item 46

#### Item 47 — CSRF protection for cookie-authenticated endpoints (Conditional)

- **What:** Synchronizer token, double-submit cookie, or origin-check defense; SameSite=Strict alone is insufficient.
- **Why now:** State-changing requests authenticated by cookie are CSRF-vulnerable by default.
- **Trigger:** App uses any browser cookie for state-changing request authorization (pure Bearer-token APIs exempt).
- Source: `security.md` Item 47

#### Item 48 — HTTP request smuggling, host-header, cache-key hardening (Mandatory)

- **What:** Reject conflicting Content-Length / Transfer-Encoding; canonicalize Host header; explicit cache key per route; deny ambiguous URIs at edge.
- **Why now:** HTTP smuggling enables full bypass of security controls and cross-user cache poisoning.
- Source: `security.md` Item 48

#### Item 49 — Prompt injection / LLM input-output handling (Conditional)

- **What:** Treat LLM output as untrusted (validate via Zod before DB writes / tool calls); separate user/system prompts; output filtering for sensitive content; deny tool calls outside allowlist.
- **Why now:** Prompt injection is the OWASP LLM Top 10 #1; "ignore previous instructions" is the new SQL injection.
- **Trigger:** App calls any LLM on a user-facing path, OR user-supplied content (uploads, profile, doc imports, RAG sources) feeds into LLM context.
- Source: `security.md` Item 49

#### Item 50 — DMARC + SPF + DKIM email authentication (Mandatory)

- **What:** SPF, DKIM (rotation 90 days), DMARC `p=reject` after monitoring; subdomain policy; report-uri for failures.
- **Why now:** Without all three, your domain is spoofable for phishing; deliverability tanks.
- Source: `security.md` Item 50

#### Item 51 — Subresource Integrity (SRI) for third-party scripts and stylesheets (Mandatory)

- **What:** `integrity="sha384-..."` and `crossorigin="anonymous"` on every cross-origin `<script>` / `<link rel=stylesheet>`.
- **Why now:** Polyfill.io 2024 — third-party CDN hijacked, served malware to thousands of sites; SRI prevents this.
- Source: `security.md` Item 51

#### Item 52 — Test-data PII hygiene: no production data in dev/staging/test (Mandatory)

- **What:** Anonymization pipeline before prod data enters non-prod; or synthetic test data; documented enforcement.
- **Why now:** Production PII in dev = GDPR breach; common cause of "we exposed customer data via dev env" incidents.
- Source: `security.md` Item 52 (paired with qa Item 40)

### DevOps / Platform (53 items)

#### Item 1 — Branch protection on default branch (Mandatory)

- **What:** Required reviews (>=1), required status checks, no force-push, no direct push, signed commits optional.
- **Why now:** Without it, a single-keystroke `git push --force` destroys history.
- Source: `devops.md` Item 1

#### Item 2 — Trunk-based development with short-lived branches (Mandatory)

- **What:** Branches <48h; merge queue (GitHub merge queue or Mergify); always green main.
- **Why now:** Long-lived branches accumulate merge conflicts and skew reviews.
- Source: `devops.md` Item 2

#### Item 3 — Conventional Commits with automated SemVer + changelog (Mandatory)

- **What:** Commitlint enforces format; semantic-release auto-bumps version + writes CHANGELOG.
- **Why now:** Manual versioning drifts; without changelog, "what changed since v1.4?" requires git archaeology.
- Source: `devops.md` Item 3

#### Item 4 — CI runs on every PR and every push to default (Mandatory)

- **What:** Lint, typecheck, unit + integration tests, build, security scans on every change; fail-fast.
- **Why now:** Without CI on PR, broken main becomes routine and trust in green collapses.
- Source: `devops.md` Item 4

#### Item 5 — CI cache: dependencies, build artefacts, Docker layers (Mandatory)

- **What:** GitHub Actions cache / BuildKit cache; deps cache keyed on lockfile hash; layer cache for Docker.
- **Why now:** Cold cache on every PR doubles or triples CI time and discourages small commits.
- Source: `devops.md` Item 5

#### Item 6 — Reproducible builds (Mandatory)

- **What:** Pinned versions, committed lockfiles, deterministic build commands; same input -> same artifact hash.
- **Why now:** Non-reproducible builds make supply-chain investigation impossible.
- Source: `devops.md` Item 6

#### Item 7 — OIDC / Workload Identity for CI cloud authentication (Mandatory)

- **What:** GitHub OIDC -> AWS / GCP role assumption; no long-lived access keys in CI secrets.
- **Why now:** CircleCI 2023-01 — token theft turned into multi-customer cloud compromise; OIDC tokens are short-lived.
- Source: `devops.md` Item 7

#### Item 8 — Multi-stage Dockerfile with minimal runtime base (Mandatory)

- **What:** Builder stage has toolchain; runtime stage is distroless / slim with non-root user; no shell in final image.
- **Why now:** Bloated images = larger attack surface, slower deploys, higher CVE count.
- Source: `devops.md` Item 8

#### Item 9 — Build-once, deploy-many (Mandatory)

- **What:** Single image artefact built on merge to main; promoted unchanged through staging -> prod via tag/digest.
- **Why now:** Rebuilding per environment introduces drift and breaks the "tested artifact" guarantee.
- Source: `devops.md` Item 9

#### Item 10 — Image vulnerability scan in CI with severity-gated blocking (Mandatory)

- **What:** Trivy / Grype scans every image; HIGH+CRITICAL with available fix BLOCK merge (matches security Item 30 policy).
- **Why now:** Without a gate, vulnerable base images ship to production unnoticed.
- Source: `devops.md` Item 10 (canonical implementation per conflict B5)

#### Item 11 — Image signing with Sigstore/cosign and verification at admission (Mandatory)

- **What:** cosign signs every image; Kubernetes admission controller (Kyverno / Connaisseur) rejects unsigned.
- **Why now:** SolarWinds 2020 — unsigned-image deploys enable supply-chain compromise.
- Source: `devops.md` Item 11

#### Item 12 — Read-only root filesystem and dropped Linux capabilities (Mandatory)

- **What:** `readOnlyRootFilesystem: true`, `capabilities.drop: [ALL]`, `runAsNonRoot: true`, no privileged escalation.
- **Why now:** Container escape exploits often require write to root FS or specific capabilities.
- Source: `devops.md` Item 12

#### Item 13 — Resource requests and limits set on every workload (Mandatory)

- **What:** Both CPU and memory requests + limits on every Pod; HPA targets based on requests.
- **Why now:** Without limits, one runaway pod evicts neighbors; without requests, scheduler can't bin-pack.
- Source: `devops.md` Item 13

#### Item 14 — Distinct liveness, readiness, startup probes — correctly tuned (Mandatory)

- **What:** Liveness: timeoutSeconds>=3, periodSeconds=10, failureThreshold=3; Readiness: timeoutSeconds=2, periodSeconds=5, failureThreshold=2; Startup: failureThreshold * periodSeconds >= 60s for slow boots.
- **Why now:** Mistuned probes cause restart-loops or serve traffic before warm.
- Source: `devops.md` Item 14 (manifest tuning per conflict B3; matches sre Items 26+27, backend Item 18)

#### Item 15 — Graceful shutdown (Mandatory)

- **What:** terminationGracePeriodSeconds >=30s (= app.shutdownTimeout 20s + 10s); preStop sleep 5s for LB deregistration.
- **Why now:** Shorter values truncate in-flight requests; longer wastes deploy time.
- Source: `devops.md` Item 15 (canonical 30s floor; pairs with backend Item 17)

#### Item 16 — PodDisruptionBudget on every replicated workload (Mandatory)

- **What:** PDB with `minAvailable` (or `maxUnavailable`); prevents simultaneous eviction during node maintenance.
- **Why now:** Without PDB, node drain takes the entire deployment offline at once.
- Source: `devops.md` Item 16

#### Item 17 — Zero-downtime rolling deploy with health-gate (Mandatory)

- **What:** maxUnavailable=0 or 1, maxSurge>=1; readiness gate before old pods drain.
- **Why now:** Without health-gated rollout, a bad image replaces healthy pods and serves errors.
- Source: `devops.md` Item 17

#### Item 18 — Tested rollback under 60 seconds (Mandatory)

- **What:** Rollback = artefact-swap (`kubectl rollout undo`), not commit revert; quarterly drill measured.
- **Why now:** Knight Capital 2012 — without fast rollback, every minute compounds the damage.
- Source: `devops.md` Item 18

#### Item 19 — Database migrations decoupled from app deploy (Mandatory)

- **What:** Expand/contract pattern; migration runs as Job, not embedded in app start; never in-deploy.
- **Why now:** Embedded migration ties rollback to schema change — both must reverse together.
- Source: `devops.md` Item 19

#### Item 20 — Dev/Staging/Prod environment parity (Mandatory)

- **What:** Same image, only config differs; staging = scaled-down prod, not toy environment.
- **Why now:** Diverged environments hide bugs that surface only in prod.
- Source: `devops.md` Item 20

#### Item 21 — All infrastructure in Terraform (Mandatory)

- **What:** Every cloud resource defined in Terraform/OpenTofu/Pulumi; no click-ops in console.
- **Why now:** AWS S3 2017-02-28 (4h) — typo in console command with no review took down half the internet.
- Source: `devops.md` Item 21

#### Item 22 — Remote Terraform state with locking and encryption (Mandatory)

- **What:** S3+DynamoDB lock or Terraform Cloud; state encrypted at rest; no state in git.
- **Why now:** Local state = race conditions, lost state, and secrets in git.
- Source: `devops.md` Item 22

#### Item 23 — Terraform plan as required PR check (Mandatory)

- **What:** `terraform plan` runs on every PR, posts diff as comment; apply only on merge to default.
- **Why now:** Without plan-on-PR, infra changes ship un-reviewed.
- Source: `devops.md` Item 23

#### Item 24 — Cloud secret manager at runtime (Mandatory)

- **What:** AWS Secrets Manager / GCP Secret Manager / Vault; loaded via IAM at boot; never baked into images, env files in repo, or CI logs.
- **Why now:** Toyota 2023 (300k credentials) — DSN baked into config leaked publicly.
- Source: `devops.md` Item 24 (delivery mechanism per conflict B6; rotation cadence in security Items 19+20)

#### Item 25 — Automated, encrypted, off-region database backups (Mandatory)

- **What:** Daily backup + continuous WAL; AES-256-GCM via KMS; replicated to a different region; documented RPO/RTO.
- **Why now:** GitLab 2017-01-31 — every backup in same blast radius failed simultaneously.
- Source: `devops.md` Item 25

#### Item 26 — Quarterly backup-restore drills (Mandatory)

- **What:** Documented procedure; quarterly restore to a clean account; success criteria + measured RTO.
- **Why now:** Untested backups are not backups.
- Source: `devops.md` Item 26

#### Item 27 — Private subnets for compute, public subnets only for ingress (Mandatory)

- **What:** Compute in private subnets; only LB/CDN in public; explicit egress controls (NAT + VPC endpoints).
- **Why now:** Default VPC layouts expose RDS / EKS nodes to the public internet.
- Source: `devops.md` Item 27

#### Item 28 — TLS termination at edge with automated certificate renewal (Mandatory)

- **What:** ACM / Let's Encrypt with cert-manager; expiry monitoring; HTTP redirected to HTTPS.
- **Why now:** Manual cert renewal is a top-5 cause of unplanned outages.
- Source: `devops.md` Item 28

#### Item 29 — Domain registry-lock, low TTL on changing records, MFA on registrar account (Mandatory)

- **What:** Registrar lock enabled; MFA on registrar account; low TTL (300s) for records changed during incidents.
- **Why now:** Marketo 2017 / HBO Max 2020 — domain expiration; registrar account hijack is a complete-takeover vector.
- Source: `devops.md` Item 29

#### Item 30 — WAF + provider-managed DDoS in front of all public endpoints (Mandatory)

- **What:** AWS WAF / Cloudflare / Cloud Armor with OWASP rules; DDoS protection; rate-limit rules.
- **Why now:** Without WAF, every public endpoint absorbs every spray-and-pray scanner.
- Source: `devops.md` Item 30

#### Item 31 — Dependency vulnerability scanning + automated update PRs (Mandatory)

- **What:** Renovate / Dependabot opens PRs; auto-merge for patch on green CI; minor/major requires review.
- **Why now:** Manual updates accumulate as debt and the next zero-day finds you unpatched.
- Source: `devops.md` Item 31 (pairs with security Item 30 for severity gate)

#### Item 32 — SBOM generated and attached on every release (Mandatory)

- **What:** CycloneDX or SPDX SBOM generated by Trivy / Syft; attached to release artifact + image.
- **Why now:** When the next Log4j happens, you need to answer "are we affected?" in minutes, not days.
- Source: `devops.md` Item 32

#### Item 33 — 12-factor configuration: env vars only, validated at startup (Mandatory)

- **What:** Config from env; typed schema validates at boot; fail-fast on missing/invalid.
- **Why now:** Mid-runtime config errors surface as random 500s, not startup failures.
- Source: `devops.md` Item 33

#### Item 34 — Cost alerts, budget guardrails, and resource-tagging policy (Mandatory)

- **What:** Per-environment budget alerts (50/75/90%); required tags (env, team, project, cost-center); enforcement via SCP.
- **Why now:** A misconfigured GPU instance can rack $10k overnight.
- Source: `devops.md` Item 34

#### Item 35 — Separate cloud accounts per environment (Mandatory)

- **What:** prod / staging / dev as separate AWS Accounts under an Organization; cross-account roles for CI.
- **Why now:** Single-account = blast radius is the entire company; quota exhaustion in dev blocks prod.
- Source: `devops.md` Item 35

#### Item 36 — VPC Flow Logs, CloudTrail (or equivalent), and structured-log aggregation (Mandatory)

- **What:** VPC Flow Logs to S3 + Athena; CloudTrail to a separate audit account; central log aggregation.
- **Why now:** Without audit logs, post-incident "what changed" is unanswerable.
- Source: `devops.md` Item 36

#### Item 37 — No `:latest` tag in production deployments (Mandatory)

- **What:** Pin by digest (`@sha256:...`); CI fails if `:latest` referenced in prod manifests.
- **Why now:** `:latest` makes deploys non-reproducible and turns image overwrites into silent prod changes.
- Source: `devops.md` Item 37

#### Item 38 — Pod anti-affinity / topology-spread for replicated workloads (Mandatory)

- **What:** topologySpreadConstraints across nodes / zones; podAntiAffinity for HA-critical workloads.
- **Why now:** Without spread, all replicas can land on one node and a node failure = full outage.
- Source: `devops.md` Item 38

#### Item 39 — Canary releases with automated rollback signal (Conditional)

- **What:** Route 1-5% traffic to new version; SLI threshold (error rate, p99 latency); auto-rollback on breach.
- **Why now:** Without canary, a bad rollout damages 100% of users for the rollback duration.
- **Trigger:** DAU >10,000 OR any revenue-impacting code path OR prior incident attributed to a deploy caught >5 min late.
- Source: `devops.md` Item 39

#### Item 40 — Multi-region active-passive (or active-active) failover (Conditional)

- **What:** Standby region with replicated data; documented failover runbook; targets RPO <=5 min / RTO <=30 min (active-passive default).
- **Why now:** Single-region failure (region-wide AWS outage) takes you down for hours.
- **Trigger:** RTO <1 hour for regional outage OR contractually required global availability OR 4-hour-outage revenue impact >6-figure $.
- Source: `devops.md` Item 40 (canonical active-passive default per conflict B8)

#### Item 41 — Drift detection: scheduled `terraform plan` against prod state (Conditional)

- **What:** Nightly plan against prod; alert if non-zero diff; documented "approved drift" log.
- **Why now:** Out-of-band changes erode IaC truthfulness.
- **Trigger:** Team size >5 engineers OR resource count >100 OR any history of "emergency console fix" within 6 months.
- Source: `devops.md` Item 41

#### Item 42 — Anonymized prod-shape staging data refresh (Conditional)

- **What:** Periodic anonymized snapshot from prod into staging; PII scrubbed before transfer.
- **Why now:** Staging with toy data hides shape-dependent bugs.
- **Trigger:** Schema >30 tables OR data volume >100k records OR debugging-data-shape mismatch happened >=1 time in last 6 months.
- Source: `devops.md` Item 42

#### Item 43 — Off-cloud backup copy (Conditional)

- **What:** One backup copy on a different cloud provider OR off-network archive (e.g., Glacier in different account, B2, on-prem).
- **Why now:** Cloud account compromise can delete in-cloud backups; ransomware survival requires off-cloud copy.
- **Trigger:** Regulated data (HIPAA / financial / GDPR with high volume) OR ARR >$1M OR ransomware-resistance is contractually required.
- Source: `devops.md` Item 43

#### Item 44 — Ephemeral preview environments per PR (Conditional)

- **What:** Per-PR namespace / Vercel preview / Render preview; auto-destroyed on merge/close.
- **Why now:** Reviewers need to click through changes; localhost-only review misses real issues.
- **Trigger:** Frontend-heavy product OR PM/designer reviews PRs visually OR engineering team >5 with parallel feature dev.
- Source: `devops.md` Item 44

#### Item 45 — License scanning for proprietary distribution (Conditional)

- **What:** SPDX scan in CI; gate on AGPL (poisons SaaS) and GPL in shipped binaries.
- **Why now:** Accidental copyleft inclusion = legal liability.
- **Trigger:** Software is distributed (on-prem, downloadable, mobile, container image to customers) OR commercial closed-source license.
- Source: `devops.md` Item 45 (paired with security Item 39 for legal framing)

#### Item 46 — Service mesh (Flag-and-Defer)

- **What:** Istio / Linkerd / Cilium for inter-service mTLS, traffic policies, distributed tracing.
- **Why now:** Some scales/compliance regimes truly need it; below the trigger it's pure operational tax.
- **Trigger:** >=20 microservices in prod OR mTLS-everywhere is contractually required OR cross-namespace zero-trust enforcement needed.
- Source: `devops.md` Item 46

#### Item 47 — GitOps via ArgoCD or Flux (Flag-and-Defer)

- **What:** Cluster state declared in git; controller reconciles; PR is the deploy interface.
- **Why now:** At scale, push-based deploys race and drift.
- **Trigger:** >=3 K8s clusters OR >=10 engineers managing deploys OR multi-tenant clusters where namespaces map to tenants.
- Source: `devops.md` Item 47

#### Item 48 — Progressive delivery platform (Flag-and-Defer)

- **What:** Argo Rollouts / Flagger / AWS CodeDeploy hooks for SLI-driven canary analysis across the fleet.
- **Why now:** Per-service ad hoc canary works at low scale; fleet-wide needs a platform.
- **Trigger:** Canary releases routine for >5 services AND SLI-driven analysis desired across the fleet.
- Source: `devops.md` Item 48

#### Item 49 — Feature-flag rollout mechanics (Mandatory)

- **What:** %-bucketing, tenant overrides, instant 0% kill, expiry CI gate (delete dead flags), quarterly drill.
- **Why now:** Without flag hygiene, the flag system itself becomes a liability (Knight Capital pattern).
- Source: `devops.md` Item 49 (paired with architect Item 39)

#### Item 50 — DSN / connection-string hygiene (Mandatory)

- **What:** Never `ENV DATABASE_URL=...` in Dockerfile; build-time vs run-time secrets are never conflated; CI fails if image contains DSN.
- **Why now:** Toyota 2023 — DSN baked into image leaked 300k credentials publicly.
- Source: `devops.md` Item 50

#### Item 51 — Pinned third-party GitHub Actions (Mandatory)

- **What:** SHA-pin every third-party action; allowlist of publishers; Dependabot bumps SHAs.
- **Why now:** tj-actions/changed-files 2025-03 (~23k repos) — supply-chain attack via tag re-pointing.
- Source: `devops.md` Item 51

#### Item 52 — Domain registrar lock + auto-renewal + TLS auto-renewal monitoring (Mandatory)

- **What:** Registrar lock; auto-renewal enabled with payment method monitored; DNSSEC where supported; TLS expiry monitored separately.
- **Why now:** Marketo 2017 / HBO Max 2020 — domain expiration takes services offline for hours-to-days.
- Source: `devops.md` Item 52

#### Item 53 — Out-of-band status page on a different provider (Mandatory)

- **What:** Status page on different cloud provider, region, and DNS than primary app; pre-written incident templates.
- **Why now:** AWS us-east-1 2017/2021/2023 — status page on the same infra that went down is invisible during the outage.
- Source: `devops.md` Item 53

### Site Reliability (47 items)

#### Item 1 — Define SLIs as ratios over valid events per critical user journey (Mandatory)

- **What:** SLI = `good_events / valid_events`; per critical user journey (login, checkout, search), not per service.
- **Why now:** Per-service SLIs miss the user-visible composite; ratio-over-valid-events is the only fair denominator.
- Source: `sre.md` Item 1

#### Item 2 — SLO targets grounded in user expectation (Mandatory)

- **What:** SLO derived from "what users notice"; not arbitrary 99.99%; documented rationale.
- **Why now:** Arbitrary 99.99% over-engineers and burns budget; arbitrary 99% under-delivers and damages trust.
- Source: `sre.md` Item 2

#### Item 3 — Error-budget policy with codified freeze rules (Mandatory)

- **What:** Documented freeze rules: budget exhausted -> feature freeze, only reliability work; restored after burn rate normalizes.
- **Why now:** Without codified policy, every incident becomes a political negotiation about whether to slow down.
- Source: `sre.md` Item 3

#### Item 4 — Multi-window multi-burn-rate alerts on every SLO (Mandatory)

- **What:** Pages on fast-burn (1h window @ 14.4x rate) AND slow-burn (6h @ 6x); reduces false positives + catches slow degradation.
- **Why now:** Single-window alerts either page constantly (sensitive) or miss outages (lax).
- Source: `sre.md` Item 4

#### Item 5 — SLO catalog with named owners and quarterly review cadence (Mandatory)

- **What:** SLO catalog (e.g., Sloth-style YAML); each SLO has named owner; quarterly review of target vs reality.
- **Why now:** Unowned SLOs decay into noise; un-reviewed SLOs misalign from product reality.
- Source: `sre.md` Item 5

#### Item 6 — Structured single-line JSON logs only (Mandatory)

- **What:** One JSON object per line; no `console.log("string interpolation")`; logger lib enforces format.
- **Why now:** Multi-line / unstructured logs are unparseable by aggregators; "find logs for trace X" becomes impossible.
- Source: `sre.md` Item 6

#### Item 7 — Log-level policy with disciplined semantics (Mandatory)

- **What:** ERROR = needs action; WARN = anomaly; INFO = state changes; DEBUG = development; documented.
- **Why now:** Without policy, every dev's INFO becomes another's ERROR and signal-to-noise collapses.
- Source: `sre.md` Item 7

#### Item 8 — Trace-ID and span-ID injected into every log line (Mandatory)

- **What:** Logger middleware reads W3C Trace-Context, injects `trace_id` and `span_id` into every log object.
- **Why now:** Without trace correlation, distributed-system debugging is grep-the-haystack.
- Source: `sre.md` Item 8

#### Item 9 — Tenant-ID + user-ID in business logs with codified PII redaction (Mandatory)

- **What:** Inject tenant_id and user_id (hashed if PII concern); redact known sensitive keys at logger layer.
- **Why now:** Without tenant/user scoping, multi-tenant debugging requires re-running queries; without redaction, GDPR breach.
- Source: `sre.md` Item 9

#### Item 10 — RED metrics for every service (Mandatory)

- **What:** Rate (requests/s), Errors (5xx/s), Duration (latency histogram) per service per endpoint.
- **Why now:** Without RED, "is the service healthy?" requires bespoke dashboards per service.
- Source: `sre.md` Item 10

#### Item 11 — USE metrics for every resource (Mandatory)

- **What:** Utilization (% busy), Saturation (queue depth), Errors per resource (CPU, memory, disk, network, DB connections).
- **Why now:** RED tells you the service is slow; USE tells you why.
- Source: `sre.md` Item 11

#### Item 12 — Histograms for latency, never averages (Mandatory)

- **What:** Latency emitted as histogram (Prometheus / OpenTelemetry); query p50/p95/p99/p999; never report mean.
- **Why now:** Mean latency hides tail; users live in the tail.
- Source: `sre.md` Item 12

#### Item 13 — Cardinality budget per metric (Mandatory)

- **What:** No `user_id` / `request_id` as label; bounded set of label values per metric; budget documented.
- **Why now:** Unbounded cardinality explodes Prometheus / DataDog cost and breaks the TSDB.
- Source: `sre.md` Item 13

#### Item 14 — Business metrics emitted alongside technical metrics (Mandatory)

- **What:** Conversion rate, signup rate, payment success rate as first-class metrics; anomaly detection on each.
- **Why now:** Technical SLO can be 100% green while revenue is dropping due to checkout regression.
- Source: `sre.md` Item 14

#### Item 15 — OpenTelemetry-instrumented services with auto + manual spans (Mandatory)

- **What:** OTel SDK auto-instrumentation for HTTP/DB/queue; manual spans for business operations; OTLP export.
- **Why now:** Custom instrumentation libraries lock you to one vendor; OTel keeps export-target portable.
- Source: `sre.md` Item 15

#### Item 16 — W3C Trace Context propagation across HTTP and queue boundaries (Mandatory)

- **What:** `traceparent` and `tracestate` propagated across every HTTP call AND every queue message.
- **Why now:** Without queue propagation, traces stop at every async boundary.
- Source: `sre.md` Item 16

#### Item 17 — Symptom-based alerts (user impact), not cause-based (Mandatory)

- **What:** Alert on "checkout error rate >1%", not "CPU >80%"; cause-based metrics live on dashboards.
- **Why now:** CPU >80% during traffic spike is not an incident; checkout 5xx is.
- Source: `sre.md` Item 17

#### Item 18 — Every alert has a runbook URL annotation (Mandatory)

- **What:** Alert payload includes `runbook_url`; CI test rejects alerts without one.
- **Why now:** 3am page without a runbook = guessing while production burns.
- Source: `sre.md` Item 18

#### Item 19 — Severity tiers with response-time SLAs (Mandatory)

- **What:** SEV-1 (page immediately, 15min response), SEV-2 (page business hours, 1h), SEV-3 (ticket, 1d); documented.
- **Why now:** Without tiers, every alert is treated equally — burnout for ops, slowness for real incidents.
- Source: `sre.md` Item 19

#### Item 20 — Quarterly alert review to kill noisy alerts (Mandatory)

- **What:** Review alert frequency quarterly; alerts firing >5x/week without action = delete or fix.
- **Why now:** Alert fatigue is the #1 cause of missed incidents.
- Source: `sre.md` Item 20

#### Item 21 — No-action no-alert: informational signals belong on dashboards (Mandatory)

- **What:** If the response is "I look at it", it's a dashboard; if "I do something", it's an alert.
- **Why now:** Mixing informational and actionable destroys the meaning of "alert".
- Source: `sre.md` Item 21

#### Item 22 — Incident command structure with explicit IC / Comms / Ops roles (Mandatory)

- **What:** Documented IC role (decisions), Comms role (status page + customer comm), Ops role (hands-on); rotation.
- **Why now:** Unstructured incident response = single hero burns out, communication drops, customers hear silence.
- Source: `sre.md` Item 22

#### Item 23 — Status page automation tied to alert state (Mandatory)

- **What:** Critical alert -> status page incident auto-created; auto-resolved on alert recovery; manual override available.
- **Why now:** Manual status updates lag; AWS us-east-1 outages — silent status page = customer panic.
- Source: `sre.md` Item 23

#### Item 24 — Blameless postmortem with action-item tracker (Mandatory)

- **What:** Postmortem template (timeline, root causes, contributing factors, action items, owners, dates); tracked to closure.
- **Why now:** Blame culture suppresses incidents; un-tracked actions = same incident next quarter.
- Source: `sre.md` Item 24

#### Item 25 — TTD / TTM / TTR metrics per incident (Mandatory)

- **What:** Time-to-detect, time-to-mitigate, time-to-resolve measured per incident; trended quarterly.
- **Why now:** Without TTD/TTM/TTR you can't measure whether observability and runbooks are improving.
- Source: `sre.md` Item 25

#### Item 26 — Liveness vs readiness probe separation (Mandatory)

- **What:** Liveness = process responsive; readiness = ready to serve (DB/cache reachable); never the same handler.
- **Why now:** Conflating them causes restart loops during DB blips and traffic-before-warm.
- Source: `sre.md` Item 26 (canonical owner per conflict B3)

#### Item 27 — Health-check handler timeout strictly less than orchestrator probe timeout (Mandatory)

- **What:** Handler responds in <2s; orchestrator probe timeoutSeconds >=3s; handler must be cheap (no expensive checks).
- **Why now:** Handler slower than probe causes timeout-misclassification as failure.
- Source: `sre.md` Item 27

#### Item 28 — One dashboard per critical user journey (Mandatory)

- **What:** Per-journey dashboard (login, checkout, search); RED + business metric + dependency chain.
- **Why now:** Per-service dashboards miss the cross-service journey view.
- Source: `sre.md` Item 28

#### Item 29 — SLO dashboard with error-budget burn front-and-center (Mandatory)

- **What:** Top of every SLO dashboard: current burn rate, time to budget exhaustion, freeze status.
- **Why now:** Without burn-front-center, "are we on track?" requires manual math.
- Source: `sre.md` Item 29

#### Item 30 — Load test against realistic traffic profile before launch (Mandatory)

- **What:** k6 / Gatling / Locust against realistic traffic shape (read/write mix, distribution); capacity model documented.
- **Why now:** Linear scaling assumptions break at saturation; pre-launch load test catches it.
- Source: `sre.md` Item 30

#### Item 31 — Runbook validated by someone other than the author (Mandatory)

- **What:** Runbook walked through by non-author at least once before relied upon in incident.
- **Why now:** Author's "obvious" steps are non-obvious to incident responder at 3am.
- Source: `sre.md` Item 31

#### Item 32 — External multi-region synthetic probes for top user journeys (Mandatory)

- **What:** Pingdom / Datadog Synthetics / Checkly probes from multiple regions for top journeys; on-failure paging.
- **Why now:** Internal monitoring misses egress / DNS / CDN failures; external probes catch them.
- Source: `sre.md` Item 32

#### Item 33 — Centralized error aggregator with release + trace context (Mandatory)

- **What:** Sentry / Rollbar / Honeybadger; release tagging, source map upload, trace context attached.
- **Why now:** Without aggregation, "what's the top error this week?" requires log archaeology.
- Source: `sre.md` Item 33

#### Item 34 — Log retention with PII expiration policy (Mandatory)

- **What:** Hot tier 30d, warm 90d, cold 365d max; PII fields auto-redacted/expired earlier per GDPR.
- **Why now:** Indefinite retention = GDPR violation + storage cost explosion.
- Source: `sre.md` Item 34

#### Item 35 — Deterministic log sampling for high-volume paths (Mandatory)

- **What:** Hash-based sampling (same trace -> same sampling decision); rate per endpoint configurable.
- **Why now:** Random sampling loses trace integrity; full logging on hot paths blows budgets.
- Source: `sre.md` Item 35

#### Item 36 — Tail-based trace sampling with error-priority retention (Mandatory)

- **What:** Sample after trace completes; keep all error traces, rate-sample successful ones.
- **Why now:** Head-based sampling loses errors; tail-based keeps the interesting cases.
- Source: `sre.md` Item 36

#### Item 37 — Continuous synthetic load in production (Conditional)

- **What:** Low-rate synthetic traffic in prod 24/7; baseline for burn-rate alerts during off-peak.
- **Why now:** Off-peak traffic dips below detection threshold for SLO burn-rate alerts.
- **Trigger:** Paying customers >100 OR availability SLO >=99.9% OR off-peak traffic regularly drops below alert threshold.
- Source: `sre.md` Item 37

#### Item 38 — Quarterly DR drill against actual backup restore (Conditional)

- **What:** Restore prod backup to clean account; bring up service; measure RTO; document failures.
- **Why now:** Untested backups are not backups; quarterly drill catches drift.
- **Trigger:** Product is paid AND RPO target <24h OR data-loss blast radius covers >100 customers.
- Source: `sre.md` Item 38 (cross-ref qa Item 39)

#### Item 39 — Cost anomaly alerts on cloud spend (Conditional)

- **What:** Per-service spend tagging; daily anomaly detection; alert on >2x baseline.
- **Why now:** Runaway compute / data egress costs accumulate silently before billing.
- **Trigger:** Monthly cloud spend >$1000 OR per-service spend tagging is feasible.
- Source: `sre.md` Item 39

#### Item 40 — Real-User Monitoring (RUM) for web frontends (Conditional)

- **What:** RUM SDK (Datadog / Sentry / Cloudflare); Core Web Vitals; geo + device breakdown.
- **Why now:** Synthetic + server metrics miss real-user device/network conditions.
- **Trigger:** Product has a web frontend that real end-users load in browsers.
- Source: `sre.md` Item 40

#### Item 41 — Source maps uploaded for symbolicated client errors (Conditional)

- **What:** CI uploads source maps to Sentry / Datadog on every release; never serve maps from CDN.
- **Why now:** Without source maps, JS errors are unreadable line/column noise.
- **Trigger:** Minified JavaScript bundle deployed to web.
- Source: `sre.md` Item 41

#### Item 42 — Quarterly capacity planning beyond reactive autoscaling (Conditional)

- **What:** Quarterly review: forecast traffic, model dependency limits, plan vendor / quota / region capacity.
- **Why now:** Autoscaling hits cloud quota walls and DB ceiling; planning catches before the incident.
- **Trigger:** MAU >100k OR cloud spend >$10k/mo OR strong growth trajectory >50% YoY.
- Source: `sre.md` Item 42

#### Item 43 — Chaos engineering program (Flag-and-Defer)

- **What:** Litmus / Chaos Mesh / Gremlin; staging-first, then production with safeguards; documented hypotheses.
- **Why now:** Hidden coupling and timeout assumptions surface only under failure injection.
- **Trigger:** Team size >=3 engineers AND availability SLO >=99.95% AND dedicated reliability budget.
- Source: `sre.md` Item 43

#### Item 44 — Pager rotation infrastructure beyond solo founder (Flag-and-Defer)

- **What:** PagerDuty / Opsgenie / Grafana OnCall; rotation schedule; escalation policy.
- **Why now:** Solo on-call = single point of failure for incident response.
- **Trigger:** Team size >1 engineer with on-call expectation.
- Source: `sre.md` Item 44

#### Item 45 — Documented on-call compensation policy (Flag-and-Defer)

- **What:** Written policy: pay rate, time-in-lieu, sleep recovery; published to all on-call.
- **Why now:** Unstated on-call comp = burnout + churn.
- **Trigger:** Rotation includes >=2 engineers AND incidents page outside business hours regularly.
- Source: `sre.md` Item 45

#### Item 46 — Observability stack independence from observed system (Conditional)

- **What:** Logging / metrics / tracing infra separate from monitored infra (different cloud, region, account).
- **Why now:** Roblox 2021-10 (73h, 50M DAU) — Consul outage took down both production AND telemetry; debugging blind.
- **Trigger:** Production runs on shared platform components (Consul, etcd, control plane) AND availability SLO >=99.95%.
- Source: `sre.md` Item 46

#### Item 47 — Region-staggered config and control-plane rollout (Mandatory)

- **What:** Config / control-plane changes rolled out region-by-region with bake time; never simultaneous to all regions.
- **Why now:** Datadog 2023-03 — systemd update broke 5 regions simultaneously because rolled out in parallel.
- Source: `sre.md` Item 47

### Quality / Testing (40 items)

#### Item 1 — Test pyramid baseline ~70/20/10 (Mandatory)

- **What:** ~70% unit, ~20% integration, ~10% E2E with explicit per-layer time budgets; CI fails if budget breached.
- **Why now:** Inverted pyramids (E2E-heavy) blow CI budget and lose feedback velocity.
- Source: `qa.md` Item 1

#### Item 2 — Tests live in the same PR as the code they cover (Mandatory)

- **What:** No "we'll add tests in a follow-up"; PR template enforces; CI fails if uncovered new branches.
- **Why now:** Follow-up tests never come; coverage decays.
- Source: `qa.md` Item 2

#### Item 3 — Author owns the test failure (Mandatory)

- **What:** No central QA team queue; author fixes their own broken test; failed CI is a blocker.
- **Why now:** Centralized QA introduces handoff latency and dilutes ownership.
- Source: `qa.md` Item 3

#### Item 4 — PR feedback budget: unit + integration <=10 minutes (Mandatory)

- **What:** Combined unit + integration runtime under 10 min per PR; parallelize / split / quarantine to stay under.
- **Why now:** Above 10 min, devs context-switch and lose feedback discipline.
- Source: `qa.md` Item 4

#### Item 5 — Flake budget: tracked, retry-once, quarantine-with-SLA (Mandatory)

- **What:** Flake rate tracked weekly; auto-retry once; flaky test moves to quarantine with 7-day root-cause SLA.
- **Why now:** Tolerated flakes destroy trust in CI ("just rerun it"); unfixed flakes hide real bugs.
- Source: `qa.md` Item 5

#### Item 6 — Branch coverage gate in CI (Mandatory)

- **What:** Branch coverage gate >=70%; fail-on-decline (any PR that lowers coverage blocks).
- **Why now:** Line coverage misses branches; "decline gate" prevents slow erosion.
- Source: `qa.md` Item 6

#### Item 7 — AAA structure with one behavioral concept per test (Mandatory)

- **What:** Arrange / Act / Assert; one concept per test; descriptive test name.
- **Why now:** Multi-concept tests fail ambiguously; AAA makes failure point obvious.
- Source: `qa.md` Item 7

#### Item 8 — Test through the public API; never test private methods (Mandatory)

- **What:** Test via public methods/HTTP routes; never call private fields/methods directly.
- **Why now:** Private-method tests freeze refactoring; test the contract, not the implementation.
- Source: `qa.md` Item 8

#### Item 9 — Test data builders / factories (Mandatory)

- **What:** Factory-bot-style builders per entity; never inline literal fixtures repeated across tests.
- **Why now:** Inline literals duplicate; one schema change breaks 100 tests.
- Source: `qa.md` Item 9

#### Item 10 — Mock cascade is a design smell (Mandatory)

- **What:** If a test needs >3 mocks to set up, refactor the system, not the test; injectable seams over deep mocking.
- **Why now:** Deep mock chains test the mock, not the code.
- Source: `qa.md` Item 10

#### Item 11 — Integration tests run against real Postgres via Testcontainers (Mandatory)

- **What:** Real Postgres in Docker per test suite; never mock the DB; same engine + version as production.
- **Why now:** Mocked DB hides real query bugs; SQLite-as-mock differs from Postgres in subtle ways.
- Source: `qa.md` Item 11

#### Item 12 — Integration tests hit the real HTTP server via supertest (Mandatory)

- **What:** Real Express/Fastify/Hono instance via supertest; never mock the framework.
- **Why now:** Mocked frameworks miss middleware-order bugs and routing issues.
- Source: `qa.md` Item 12

#### Item 13 — Per-test database isolation (Mandatory)

- **What:** Transaction-rollback per test, OR table-truncate between tests; never shared mutable state.
- **Why now:** Shared state = test order dependency = flake.
- Source: `qa.md` Item 13

#### Item 14 — Validate request/response payloads against the same schema production uses (Mandatory)

- **What:** Test reuses production Zod / OpenAPI schema; never duplicate schema in test.
- **Why now:** Duplicated schemas drift; production accepts what tests reject and vice versa.
- Source: `qa.md` Item 14

#### Item 15 — Test transaction semantics (Mandatory)

- **What:** Tests cover isolation level, deadlock retry, idempotency replay; not just happy path.
- **Why now:** Race conditions surface only under concurrency tests.
- Source: `qa.md` Item 15

#### Item 16 — E2E with Playwright web-first assertions (Mandatory)

- **What:** Playwright `expect(locator).toHaveText()` (auto-waits); never `await sleep(N)`; never poll-by-hand.
- **Why now:** Sleeps create flake; web-first assertions wait correctly.
- Source: `qa.md` Item 16

#### Item 17 — Page Object Model for E2E maintainability (Mandatory)

- **What:** Page (or Component) Object encapsulates locators + actions; tests use POs, not raw selectors.
- **Why now:** Without POs, every selector change touches dozens of tests.
- Source: `qa.md` Item 17

#### Item 18 — Critical-journey E2E allowlist (Mandatory)

- **What:** Curated list of critical journeys (~5-15) gets E2E; not "one E2E per feature".
- **Why now:** "E2E per feature" inflates suite to hours and dilutes signal.
- Source: `qa.md` Item 18

#### Item 19 — E2E runs against a staging-like environment (Mandatory)

- **What:** E2E targets staging (real DB, real services); not localhost; not mocked downstreams.
- **Why now:** Localhost E2E misses environment / network / deploy-shape bugs.
- Source: `qa.md` Item 19

#### Item 20 — Deterministic seed data per test suite (Mandatory)

- **What:** Identical seed -> identical state; documented seed; never relies on existing prod-like data.
- **Why now:** Non-deterministic seeds = "works on my machine".
- Source: `qa.md` Item 20

#### Item 21 — Inject the clock; never read `Date.now()` directly (Mandatory)

- **What:** Clock injected into business logic; tests advance synthetic clock; production uses real clock.
- **Why now:** `Date.now()` in tests = flaky around DST, midnight, leap seconds.
- Source: `qa.md` Item 21

#### Item 22 — Seedable RNG; never call `Math.random()` (Mandatory)

- **What:** RNG injected; tests use deterministic seed; production seed from CSPRNG.
- **Why now:** `Math.random()` = test flake; CSPRNG = security correctness.
- Source: `qa.md` Item 22

#### Item 23 — Documentation and example code blocks must run as tests in CI (Mandatory)

- **What:** Doctest / mdsh / extracted-snippet runner in CI; example code never silently rots.
- **Why now:** Stale docs damage trust more than missing docs.
- Source: `qa.md` Item 23

#### Item 24 — SAST runs in the PR pipeline (Mandatory)

- **What:** Semgrep / CodeQL / SonarQube with security-focused ruleset; HIGH/CRITICAL blocks merge.
- **Why now:** SAST catches injection / auth / crypto bugs that humans miss.
- Source: `qa.md` Item 24

#### Item 25 — Dependency vulnerability scanning blocks merge (Mandatory)

- **What:** PR-level enforcement of security Item 30 policy: HIGH+CRITICAL with available fix BLOCK.
- **Why now:** Without merge-gate, fixes ship in follow-up PRs that never come.
- Source: `qa.md` Item 25 (matches security Item 30, devops Item 10 per conflict B5)

#### Item 26 — Secret scanning runs pre-commit and in CI (Mandatory)

- **What:** gitleaks / trufflehog as pre-commit hook AND in CI; CI fails on detection; rotation runbook attached.
- **Why now:** Pre-commit catches before push; CI catches when pre-commit was bypassed.
- Source: `qa.md` Item 26

#### Item 27 — Accessibility assertions in component + E2E tests via axe-core (Mandatory)

- **What:** axe-core runs in component tests AND E2E for critical pages; CI fails on serious/critical violations.
- **Why now:** Axe catches 30-50% of WCAG issues automatically; manual audit catches the rest.
- Source: `qa.md` Item 27

#### Item 28 — OpenAPI/JSON-Schema as source of truth (Mandatory)

- **What:** Spec is canonical; bidirectional conformance tests (handler matches spec; client matches spec).
- **Why now:** Drift between spec and implementation is the #1 source of partner-integration breakage.
- Source: `qa.md` Item 28

#### Item 29 — Anonymization pipeline before any production data enters non-prod (Conditional)

- **What:** PII fields scrubbed (k-anonymity / Faker replacement); pipeline tested; documented.
- **Why now:** "We need real-shape data in staging" is the #1 GDPR breach pattern.
- **Trigger:** Production data is loaded into any non-production environment for any reason.
- Source: `qa.md` Item 29

#### Item 30 — Backward-compatibility test for every public-API schema change (Conditional)

- **What:** OpenAPI diff in CI; breaking changes (removed field, narrowed type, required-now) block merge or require version bump.
- **Why now:** Silent breaking changes orphan clients; mobile and webhooks cannot be force-updated.
- **Trigger:** API has at least one external consumer outside the team.
- Source: `qa.md` Item 30

#### Item 31 — Visual regression testing for brand-critical UI (Conditional)

- **What:** Chromatic / Percy / Playwright snapshots; pixel-diff threshold; explicit baseline approval.
- **Why now:** Brand-page regressions damage trust; manual screenshot review misses pixel drift.
- **Trigger:** UI changes touch marketing site, public homepage, pricing, email templates, OR brand-style guide enforced.
- Source: `qa.md` Item 31

#### Item 32 — Load testing pre-launch + smoke load on every release (Conditional)

- **What:** Pre-launch realistic load test; smoke load (e.g., 1 min @ baseline RPS) on every release; perf budget assertion gates the build.
- **Why now:** Performance regressions ship undetected without per-release smoke load.
- **Trigger:** Product is exposed to internet traffic AND has any of: published SLO/SLA, public sign-up, regulated tier, projected DAU >5k.
- Source: `qa.md` Item 32 (paired with sre Item 30 for capacity model)

#### Item 33 — DAST baseline scan against staging (Conditional)

- **What:** OWASP ZAP baseline on every release candidate against staging; HIGH+ findings block release.
- **Why now:** SAST misses runtime config issues (CORS, headers); DAST catches them.
- **Trigger:** App is exposed to public internet AND has any of: auth, UGC, payment, regulated PII, bug-bounty program.
- Source: `qa.md` Item 33

#### Item 34 — Consumer-driven contract tests (Conditional)

- **What:** Pact / Spring Cloud Contract — consumers publish contracts; providers verify in CI.
- **Why now:** Independent service deploys break consumers without contract verification.
- **Trigger:** System contains >=2 services that deploy independently AND are owned by different teams/repos AND communicate via HTTP/RPC.
- Source: `qa.md` Item 34

#### Item 35 — Synthetic monitors as a continuous test layer in production (Conditional)

- **What:** Checkly / Datadog Synthetics; critical-journey checks every 1-5 min; on-failure paging.
- **Why now:** Real user reports lag; synthetic catches breaks within minutes.
- **Trigger:** A documented SLO/SLA exists OR the product is in a "missing the alert is the bug" tier.
- Source: `qa.md` Item 35

#### Item 36 — Keyboard navigation and screen-reader audit (Conditional)

- **What:** Manual + tool-assisted (NVDA/JAWS/VoiceOver) audit when WCAG conformance is contracted; documented per-page.
- **Why now:** axe-core catches 30-50%; the rest requires manual audit; legal exposure if contracted but missing.
- **Trigger:** WCAG 2.1 Level AA is contracted (B2B agreement, public-sector tender, EAA-regulated EU sale, US Section 508), accessibility-regulated industry, OR published VPAT/ACR.
- Source: `qa.md` Item 36

#### Item 37 — Mutation testing on critical-path modules (Flag-and-Defer)

- **What:** Stryker / PIT mutation testing on payment / auth / billing modules; mutation score gate per module.
- **Why now:** Coverage measures execution, not assertion quality; mutation testing catches "tests that don't actually test".
- **Trigger:** Base test suite is stable (flake <0.5%), branch coverage >80% on critical modules, AND CI has spare capacity for nightly runs >=30 min.
- Source: `qa.md` Item 37

#### Item 38 — Chaos engineering (Flag-and-Defer, cross-reference)

- **What:** See sre.md Item 43; chaos engineering is operational, not pre-merge.
- **Why now:** Cross-reference only — kept here so QA mental model is complete.
- **Trigger:** See sre.md Item 43 trigger.
- Source: `qa.md` Item 38 (cross-reference stub per resolution C2)

#### Item 39 — Quarterly rollback drill (Flag-and-Defer, cross-reference)

- **What:** See devops.md Item 18 (60s rollback) and sre.md Item 38 (DR drill).
- **Why now:** Cross-reference only — operational drill, not pre-merge testing.
- **Trigger:** See devops.md Item 18 and sre.md Item 38.
- Source: `qa.md` Item 39 (cross-reference stub per resolution C3)

#### Item 40 — Test-data PII hygiene enforcement (Mandatory)

- **What:** CI/test scaffolding rejects any test that touches a known-PII column with non-anonymized value; pre-commit hook scans seed files.
- **Why now:** Production PII in dev = GDPR breach; common cause of "we exposed customer data via dev env".
- Source: `qa.md` Item 40 (paired with security Item 52)

## Numerical Contracts (synthesis-enforced)

The following numbers appear in multiple role files and MUST be identical. Synthesis treats any drift as a failure gate.

| # | Concept | Canonical value | Files |
|---|---|---|---|
| 1 | Idempotency-Key TTL | 24 hours minimum | architect.md Item 8, backend.md Item 1 |
| 2 | Idempotency-Key body-hash algorithm | SHA-256 | architect.md Item 8, backend.md Item 1 |
| 3 | Liveness handler timeout | < 2 seconds | backend.md Item 18, devops.md Item 14, sre.md Items 26+27 |
| 4 | terminationGracePeriodSeconds floor | 30s (= app.shutdownTimeout 20s + 10s) | backend.md Item 17, devops.md Item 15 |
| 5 | preStop sleep (load-balancer deregistration grace) | 5s | devops.md Item 15 |
| 6 | Webhook timestamp tolerance | 300 seconds (5 min) | backend.md Item 12, security.md Item 29 |
| 7 | Vuln-scan severity gate (HIGH+CRITICAL with available fix) | BLOCK merge | devops.md Item 10, security.md Item 30, qa.md Item 25 |
| 8 | Secret rotation cadence | 90 days (DB creds, API keys, webhook signing secrets) | security.md Items 19+20, devops.md Item 24 |
| 9 | Active-passive RPO/RTO floor | RPO <= 5 min, RTO <= 30 min | architect.md Item 32, devops.md Item 40 |
| 10 | Active-active RPO/RTO floor | RPO < 1 min, RTO <= 5 min | architect.md Item 32, devops.md Item 40 |

(The `_conflict-resolutions.md` doc collapses some of these into 8 numbered conflicts; this table expands all 10 alignment points. Treat any drift between the numbers above and the values in any cited item as a synthesis failure.)

## Why AI Tools Systematically Miss These Items

AI coding tools — Cursor, Cline, Aider, Claude Code, Copilot, Codex, ChatGPT-as-IDE — produce a remarkably consistent set of defects when scaffolding production systems. The failure is not random; it is structurally driven by training data, prompt budget, and path-of-least-resistance bias. Seven cross-cutting categories explain almost every miss in this catalog. Reading them before prompting an AI tool gives you the negative cases to forbid in your system prompt, which compresses the rework rate dramatically.

**Training-data underrepresentation and tutorial-era preference.** The corpus weights toward 2018-era bootcamp tutorials, vendor "getting started" pages, and the path the StackOverflow top answer took. Patterns like `Idempotency-Key` headers (architect Item 8), keyset cursor pagination (backend Item 5, database Item 16), `lock_timeout` on schema migrations (database Item 31), transactional outbox (architect Item 13, backend Item 34), fencing tokens on distributed locks (backend Item 29), `region_id` on Day 1 (architect Item 19), and SHA-pinned third-party Actions (devops Item 51) are correct, but underrepresented vs the simpler — and broken — alternatives. The same mechanism produces `body-parser` instead of `express.json` (backend Item 23), bcrypt or SHA-256 instead of Argon2id (security Item 1), TLS 1.0/1.1 in cipher configs (security Item 15), and OAuth implicit flow instead of PKCE (security Item 2).

**Path-of-least-resistance and implicit-assumption gap.** When the LLM has a choice between three lines and fifteen, it picks three. No idempotency middleware ("we'll add it later"), no retry-with-jitter (`await sleep(1000); retry()`), no outbound timeout (bare `fetch(url)`), no graceful-shutdown handler, no `npm ci`, no body size limits, no rate limit on `/login`, no PII redaction in logs, no CSRF protection on cookie-auth endpoints, no read-after-write consistency token, no backup-key custody separation — every one of these is one extra discipline the LLM omits unless explicitly asked. The implicit-assumption variant is worse: the LLM assumes the user will add the missing piece "in production" or "when we get serious", and it never gets added because the deferred piece becomes invisible once the happy path works.

**Stack-default mismatch and context-loss.** LLMs apply idioms from the dominant tutorial stack to a different stack: MongoDB-style filter objects passed to SQL (security Item 35 catches one variant), Express middleware patterns applied to Fastify, `Date.now()` instead of injected `Clock` (architect Item 7, qa Item 21), `.env` as the only config source (security Item 20), Postgres-syntax assumed for any "SQL" prompt (database Item 8). Context-loss compounds across multi-turn sessions: `tenant_id` added to schema in turn 3 is omitted from a query in turn 7 (database Items 9+10 catch it via RLS), idempotency middleware mounted in turn 4 is bypassed by a new route in turn 9 (backend Item 1 — middleware should be route-default, not opt-in), CORS allowlist defined for `/api/*` is forgotten when `/v2/*` is added in turn 11 (security Item 22).

**Cascade matters more than any individual miss.** A single AI-generated SaaS scaffold typically chains 4-6 of these patterns into a defect that requires multi-week rewrites to fix — see `core/anti-patterns.md` for three cascades (Express tutorial scaffold, Stripe webhook integration, migration-that-took-down-the-database). The 7 role files exist precisely because no single role catches all cascades; they reinforce each other in defense-in-depth, and the canonical owner / cross-reference pattern (see `core/_cross-references.md`) ensures every cascade is intercepted at multiple layers.

## How to use this with your AI coding tool

**Cursor.** Drop the *Mandatory Items by Domain* section into `.cursor/rules/plan-requirements.mdc`; set `alwaysApply: true` for project-wide rules. For profile-specific rules (e.g., "this is a B2B SaaS, skip mobile-only items"), use a separate `.mdc` with `globs: ['**/*']` and a profile note at the top. Cursor will apply the rules to every chat and inline edit.

**Claude Code.** Install the `vibecodingisold` skill (when published). Run `/vibecodingisold init <profile>` to scaffold `.claude/PLAN-REQUIREMENTS.md` populated with the filtered Mandatory list for your profile. The skill reads `core/PLAN-REQUIREMENTS.template.md`, applies the profile filter, and inserts the Context Profile block populated from `git config user.email` + `package.json`. Until the skill is published, paste this file into `CLAUDE.md` at repo root.

**Cline.** Open Cline settings -> Custom Instructions; paste the Context Profile block + the Mandatory Items by Domain section. For long lists, point Cline at `core/PLAN-REQUIREMENTS.template.md` via "Add file to context" and instruct Cline to read it before planning.

**Aider.** Add this file (or a profile-filtered subset) as `CONVENTIONS.md` in repo root. Aider auto-loads `CONVENTIONS.md` into every session. Reference it in your initial prompt: "follow CONVENTIONS.md for all planning and code".

**Plain prompt (any LLM — ChatGPT, Gemini, local model).** Copy the Context Profile + the Mandatory items relevant to your profile into the context window before asking for a plan. Token budget will not allow the full 314 items in plain-prompt mode for most chat UIs; use a profile-filtered subset (see `_shared/profile-filters.md` once published, or hand-filter using the trigger lines in this document).

<!-- MASTER TEMPLATE COMPLETE -->

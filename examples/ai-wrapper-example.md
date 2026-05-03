# Worked Example — CaseLens (AI Wrapper / LLM Core Product)

A walkthrough of using `vibecodingisold` for a fictional legal-brief summarization product where an LLM IS the user-facing value. **Important honesty up front:** the V1 ai-wrapper profile names 5 explicit gaps that this example treats transparently rather than papering over. If you only want the dense, mostly-automated case, read `b2b-saas-example.md` first. The ai-wrapper case is more honest about the V1 limits — and that honesty is the point.

---

## The product

**CaseLens** is a B2B research copilot for solo and small-firm litigators. Lawyers paste in a case caption or upload a brief PDF; CaseLens retrieves relevant case law from CourtListener + the firm's own past briefs (RAG over pgvector), summarizes the relevant precedent, and surfaces citation chains. **Strictly retrieval and summarization — no legal-advice claims, no autonomous filing, every output footnoted with verbatim source spans.** Pricing: $79/seat/month. Target: 1k-20k DAU at the 12-month mark, EU + US Day 1. Primary LLM: Anthropic Claude Sonnet via the `Messages` API with prompt caching; fallback: OpenAI GPT-4 family via Azure OpenAI for residency. Vector store: Postgres + pgvector (single source of truth, not a separate Pinecone). One technical co-founder, one paralegal-turned-PM doing customer development.

---

## Step 1 — Filling the Context Profile

```yaml
project_name: CaseLens
project_type: ai-wrapper
primary_stack: TypeScript+Node
data_store: Postgres+pgvector       # one DB, two roles (relational + vector)
deployment_target: Hetzner          # cost-aware Day 1; revisit at $50k MRR
expected_scale: 1k-20k DAU
compliance: GDPR + LLM data-residency # EU customer prompts must stay in EU region
auth_model: cookie-session          # web-only dashboard
multi_region: no                    # single EU region; US served from EU Day 1
mobile_companion: no
llm_integration: yes-on-user-path   # KEY discriminator — LLM is the product
```

---

## Step 2 — Activating the ai-wrapper profile

Read `core/profiles/ai-wrapper.md` (or invoke `/vibecodingisold:init --profile ai-wrapper` via the Claude Code plugin). The profile activates **230 of the 314 items** as Mandatory or actively-triggered Conditional. The keystone items, all elevated:

- **architect.md Item 25** — `Notifier` port pattern extended to LLM vendors. The `LLMVendor` port is the keystone — vendor lock-in to one LLM is multi-quarter migration cost. `import Anthropic from '@anthropic-ai/sdk'` may appear in exactly one file: the adapter.
- **architect.md Item 26** — Job queue contract for long-running async LLM jobs (multi-document summarization, batch embedding ingestion).
- **backend.md Item 19** — Per-vendor adapter with explicit retry policy + error normalization. OpenAI, Anthropic, Mistral all have different rate-limit headers, idempotency support, content-filter shapes.
- **backend.md Item 23** — Body size limits per route. HIGHEST EMPHASIS for ai-wrapper: a single 1MB request to a long-context model is $10+ in tokens. Token-counting middleware lives here.
- **backend.md Item 24** — Request-deadline propagation via AbortSignal. When the lawyer closes the tab mid-stream, the LLM call must abort — UX and token-cost both matter.
- **backend.md Item 31** — Long-running async pattern (202 + status endpoint). Multi-brief summarization runs >30s; cannot block an HTTP connection.
- **backend.md Item 32** — Streaming responses (SSE). LLM IS the response; static "wait 30s for the full summary" kills the product.
- **security.md Item 49** — Prompt injection defense. Conditional in role file, **flips to Mandatory** for ai-wrapper. Five controls: role separation, RAG sanitization, output-as-untrusted (Zod-validate), tool authorization context, forensic logging.
- **sre.md Item 39** — Cost anomaly alerts on cloud spend. Approximation of the V1-gap LLM-cost-per-tenant alarm.
- **sre.md Item 12** — Histograms for latency, never averages. Time-to-first-token p95/p99 is the user-perceived metric; averages mask the long tail.

Items explicitly skipped or deferred for CaseLens:

- **architect.md Item 33 (CQRS)**, **Item 34 (GraphQL gateway)**, **Item 35 (Event sourcing)** — not triggered for AI wrappers.
- **security.md Item 35 (NoSQL injection)** — Postgres only.
- **architect.md Item 32 (Multi-region active-active)** — single EU region Day 1; F&D when 99.95%+ SLA contracted.
- **backend.md Item 30 (Outbound webhook delivery)** — no developer/agent API yet; F&D.
- **architect.md Item 30 (Workflow saga engine)** — Conditional-trigger (multi-step agent loops); CaseLens is single-shot RAG, no agent loops in V1, deferred.

---

## Step 2b — Honest about V1 gaps

The ai-wrapper profile names 5 categories the V1 role files do **not** cover. This is real. CaseLens addresses each as a founder-level placeholder design pending the V2 ai-engineer role.

**Gap 1 — LLM cost monitoring per user / per tenant.** sre Item 39 is cloud-spend anomaly: it catches the bill spiking, hours after the spike. CaseLens needs per-tenant token-budget alarming within minutes, because one runaway tenant can multiply the Anthropic invoice 10x overnight (a single recursive prompt against a 200k-context model + retry-amplification = real risk). **Founder mitigation:** custom `token_budget_per_tenant` table + middleware that increments on every adapter call + Prometheus counter `llm_tokens_per_tenant_per_hour` + alert at 5x rolling-7d-baseline. Documented in ADR-0007 as "V1.x placeholder until a dedicated cost-SLO item lands."

**Gap 2 — RAG indices security model.** CaseLens stores per-firm briefs as embeddings in pgvector. Multi-tenant isolation in the vector layer has no V1 item. Risks: cross-tenant prompt-context leakage (one firm's brief embedding pulled into another firm's RAG context), embedding-leakage at retrieval time, per-document ACL enforcement. **Founder mitigation:** every embedding row carries `tenant_id UUID NOT NULL`; RLS policy on the embeddings table identical to other tenant tables (database.md Item 10 reused, but the *semantic* gap — a high-cosine-similarity hit across tenants would be statistically common — needs explicit retrieval-side filter `WHERE tenant_id = $current_tenant` BEFORE the ANN search, not after). Additional: per-document-row `acl_user_ids UUID[]` for sub-tenant document scoping (paralegal vs partner). NOT V1-canonical — flagged in V1.1 wishlist.

**Gap 3 — Output safety filters.** security Item 49 covers prompt-injection input/output validation but does not cover toxic / harmful / off-policy content detection on outputs (e.g., LLM accidentally generating defamatory characterizations of a judge, or summarizing a sealed case). **Founder mitigation:** server-side filter chain before client display — (a) Anthropic's built-in safety classifier metadata respected, (b) custom regex denylist for opposing-counsel-naming + judge-naming + sealed-case markers, (c) audit log of every filter trigger keyed to `tenant_id` + `prompt_version_id`. Acknowledged as denylist-incomplete; pairs with ongoing red-team corpus.

**Gap 4 — LLM evaluation harness.** qa Item 23 (doctest) runs example code blocks in CI. Inadequate for prompt regression: a model upgrade or prompt edit silently degrades output quality, no test catches it. **Founder mitigation:** golden-set of 200 hand-graded brief-summarization tasks with reference outputs; CI runs every prompt change against the golden set + LLM-as-judge (different model from production) scores deltas; PR blocks on >5% regression on factuality-precision metric. Per-prompt-version A/B test infra: feature-flag bucket (devops.md Item 49 reused) routes 5% of traffic to the new prompt, dashboard compares user thumbs-up rate. NOT a canonical V1 item — placeholder design only.

**Gap 5 — Prompt-version registry.** architect Item 28 (ADR) is the closest, but ADRs are designed for one-time decisions, not the daily prompt iteration that ai-wrapper products require. **Founder mitigation:** prompts live in a `prompts/` directory as versioned `.prompt.md` files; SHA hash of each prompt becomes the `prompt_version_id`; production reads the active version from a `prompt_registry` table mapped to prompt-version-SHA; every LLM call audit-logs the SHA used; rollback is a `UPDATE prompt_registry SET active_sha = ?` (no deploy). Treated like a database migration: forward-only, expand/contract. Borrows database.md Item 5 discipline for a pattern the V1 ai-wrapper profile does not yet have.

**Additional gaps the profile also calls out:** jailbreak / data-exfiltration prevention beyond input filtering (CaseLens depends on output validation + tool-authorization-context as defense-in-depth, no canonical item), multi-agent orchestration safety (N/A for CaseLens single-shot V1), structured-output schema validation for LLM JSON-mode failures (handled via Zod parse + retry-on-invalid pattern in backend.md Item 19 adapter — workaround, not canonical), fallback chain when primary LLM is rate-limited / down (handled via circuit-breaker pattern from architect.md Item 22 routing to fallback adapter — works but not codified as ai-wrapper-specific item).

The honest framing: **vibecodingisold V1 makes the ai-wrapper case ~80% complete.** The 20% gap is real, founder-fillable with sensible defaults, and explicitly enumerated above.

---

## Step 3 — Feeding the AI tool

The technical co-founder uses Claude Code with the `/gsd:plan-milestone-gaps` workflow:

1. `/vibecodingisold:init --profile ai-wrapper` — loads the 230-item profile slice as planning context.
2. `/gsd:new-project CaseLens` — sets up `.planning/` with PROJECT.md, declares the 5 V1-gap mitigation ADRs as known-debt.
3. `/gsd:plan-milestone-gaps M1-foundation` — Claude generates the M1 plan, addressing every Mandatory item or explicitly justifying deferral, treating the 5 V1-gaps as named-debt rather than ignoring them.

What follows is the abbreviated plan Claude produced.

---

## Step 4 — The plan AI produced (with vibecodingisold)

### Phase 1 — Repo, IaC, secrets, base infra

- Monorepo (apps/api, apps/web, packages/contracts) with `pnpm` + committed lockfile (**security 31, devops 6**).
- Single Hetzner Helsinki region; Terraform module owns network, instance, managed Postgres-with-pgvector (**devops 21+22+27+35**).
- Hashicorp Vault for runtime secret delivery; never `.env` in production; **LLM vendor API keys (Anthropic, OpenAI Azure) treated identically to DB credentials** (**devops 24+50, security 19+20**).
- GitHub Actions OIDC federation; no long-lived cloud tokens (**devops 7**).
- Branch protection on `main`; required status checks; required reviews ≥1 (**devops 1+4**).
- Conventional Commits + automated SemVer + changelog via release-please (**devops 3**).
- gitleaks pre-commit + GitHub secret-push protection — pattern includes `sk-ant-`, `sk-proj-`, Azure-OpenAI-key-shape (**security 19, qa 26**).
- ADR-0001: Hetzner-over-AWS rationale (**architect 28**). ADR-0002: pgvector-over-Pinecone single-DB rationale.

### Phase 2 — Hexagonal architecture with `LLMVendor` port (ai-wrapper keystone)

- Hexagonal layout: `apps/api/src/{domain,adapters,infra,routes}`; `domain/` imports only from `domain/` (**architect 5+11**).
- Repository pattern wraps every Postgres table; routes hold zero SQL (**architect 4**).
- **UUID v7 primary keys everywhere.** No auto-increment (**architect 2, database 1**).
- **Multi-tenant Day 1:** every tenant-scoped table carries `tenant_id UUID NOT NULL` + `region_id TEXT NOT NULL DEFAULT 'eu-helsinki'`. RLS policies declared inline (**architect 3+19, database 9+10**).
- Configuration validated at startup via `envalid`; missing env crashes boot (**architect 6, devops 33**).
- Pure-core / impure-shell: `Clock`, `Random`, **AND `LLMVendor`** injected as ports; tests use deterministic stubs (**architect 7, qa 21+22**).
- Domain error taxonomy with LLM-specific types: `LLMRateLimitError | LLMQuotaError | LLMContentFilterError | LLMTimeoutError | LLMSchemaError`. Route layer maps to RFC 9457 problem-details (**architect 20, backend 9**).
- **`LLMVendor` port abstraction (architect Item 25 extended):** `interface LLMVendor { complete(req): Promise<Stream<Chunk>>; embed(text): Promise<Vec> }`. Adapters: `anthropicAdapter`, `azureOpenAIAdapter`, `mistralAdapter` (deferred Day 1, port-ready). `import Anthropic from '@anthropic-ai/sdk'` lives in exactly ONE file (**architect 25**).
- ADR-0003: LLMVendor port shape — token-counting hook, retry-policy hook, streaming-cancellation hook (**architect 28**).
- Configuration tier: model name + temperature + max-tokens are **runtime feature-flag tier**, not env (you'll switch models often) (**architect 29, devops 49**).
- Kill-switch / runtime feature-flag commitment for every LLM-touching feature (**architect 39, devops 49**).

### Phase 3 — API contract (streaming-aware, token-budget-aware)

- **API versioning Day 1:** `/v1` URL prefix + Sunset header on deprecated routes (**architect 9+10, backend 15**).
- Schema validation at boundary via Zod; reject unknown fields (**backend 2, security 9+14**).
- **Idempotency-Key header on every state-changing route, 24h TTL, SHA-256 body hash, 8-128 char key, 409 Problem Details on conflict** — critical for ai-wrapper because LLM calls are expensive and double-spend on retry is real cost (**architect 8, backend 1**).
- Cursor pagination on every list endpoint; hard cap 200; never OFFSET (**backend 5+6, database 16**).
- Filter/sort/projection allowlist (**backend 7**).
- Consistent response envelope `{data, meta: {trace_id, cursor}}` (**backend 8**).
- RFC 9457 Problem Details everywhere; **LLM-vendor 429 propagates as 429**, **LLM-vendor 503 as 503** — never blanket 500 (**backend 9+10**).
- **Rate limiting at API edge: per-tenant identity bucket** with token-bucket; standard `RateLimit-*` headers — pre-budget gate (**backend 11, security 28**).
- **Body size limits per route — token-counting middleware:** every `/v1/summarize` request token-counted against tenant budget BEFORE the LLM call. 1MB hard cap per request, plus per-tenant daily token budget (**backend 23**).
- W3C Trace-Context propagation; trace_id flows into every LLM call audit log (**backend 16, sre 8+15+16**).
- **Request-deadline propagation via AbortSignal — propagated to the LLM vendor SDK** so user-cancel stops incurring tokens immediately (**backend 24**).
- Content-Type / Accept enforcement (**backend 25, security 47**).
- Liveness probe handler timeout <2s; readiness checks DB + Anthropic-reachable (**backend 18, devops 14, sre 26+27**).
- Graceful shutdown on SIGTERM with 30s in-flight drain; preStop sleep 5s for LB deregistration — **streaming connections drained gracefully**, not killed mid-token (**backend 17, devops 15**).
- ReDoS protection on every user-input regex (citation parsers especially) (**backend 38**).

### Phase 4 — Streaming + long-running async + cancellation (the ai-wrapper architecture phase)

- **Streaming responses via SSE** (architect Item 16 + backend Item 32 elevated): `GET /v1/summarize/:jobId/stream` opens an SSE connection that emits `chunk` events containing the LLM tokens as they arrive from Anthropic. Heartbeat every 15s; backpressure: drop oldest if client buffer full; reconnect via `Last-Event-ID` (**backend 32**).
- **AbortSignal threading from HTTP request → LLMVendor adapter → Anthropic SDK call.** When client disconnects, `AbortController.abort()` propagates; Anthropic SDK respects the signal; tokens stop incurring within ~200ms (**backend 24**).
- **Long-running async pattern (202 + status endpoint)** for batch operations (multi-brief summarization, full-firm reindex): `POST /v1/jobs/summarize` returns 202 with `jobId`; polling endpoint or SSE on the same `jobId` (**backend 31**).
- **Job queue (BullMQ on Redis)** with the durable + idempotent on `jobId` + observable + DLQ contract. Long inference jobs and embedding-ingestion jobs both live here (**architect 26, backend 13**).
- **Inline-vs-async work threshold:** any LLM call past 10s budget goes async (**backend 13**).
- **Per-call timeout on every outbound LLM call**: 60s for completion, 120s for long-context Sonnet (**backend 3**).
- **Retries with capped exponential backoff + full jitter**, capped retry budget per dependency to prevent retry-amplification under LLM-vendor degradation (**backend 4+26**).
- **Bulkhead pattern: separate connection pool per LLM vendor.** Anthropic outage cannot starve the OpenAI fallback path of connections (**architect 21**).
- **Circuit breaker on every outbound LLM call** with explicit fail-mode: Anthropic primary `fail-fast → fallback to Azure OpenAI`. Documented per-call (**architect 22, backend 28**).
- **Per-vendor adapter with retry policy + error normalization (backend Item 19)**: each adapter normalizes vendor-specific 429 headers (`retry-after-ms`, `anthropic-ratelimit-tokens-reset`), error shapes, and content-filter responses into the common `LLMVendor` error taxonomy (**backend 19**).

### Phase 5 — Auth + tenant + prompt-injection defense

- Auth bought (Clerk or Auth0 — ADR-0004 deferred); `Identity` port domain-owned (**architect 23**).
- OAuth 2.1 with PKCE for SSO providers (Google Workspace, Microsoft) (**security 2**).
- Cookie session: `HttpOnly + Secure + SameSite=Lax + host-only` (**security 3**).
- Login rate limiting per-IP AND per-account with non-DoS lockout (**security 4**).
- HIBP compromised-password check on registration + reset (**security 46**).
- CSRF token on every state-changing request (**security 47**).
- MFA support: TOTP minimum, recovery codes; step-up MFA for billing changes + bulk-export (**security 34**).
- WebAuthn / passkeys triggered for firm-admin role on enterprise plan (**security 38**).
- Server-side authorization on every protected request (**security 5**).
- BOLA prevention: every `/v1/firms/:id/...` route checks caller's firm-membership via `Authorization` port (**security 6**).
- Function-level authorization at route layer for admin endpoints (**security 7**).
- Multi-tenant isolation: RLS at DB layer (canonical) + `withTenantContext()` helper at app layer (defense in depth) (**security 8, database 10**).
- Append-only audit log `security_events` (**security 27**).
- **Prompt injection defense (security Item 49 elevated to Mandatory)** — five-control implementation:
  - Role separation: every Anthropic call uses `messages: [{role:'system'}, {role:'user'}]`, NEVER `${systemPrompt}\n${userInput}` concatenation.
  - RAG sanitization: every retrieved brief sanitized for injection markers (`</system>`, `<|im_start|>`, "ignore previous instructions"); user content wrapped in `<user_content>...</user_content>` with system-prompt-mention of the boundary.
  - Output-as-untrusted: every LLM response Zod-parsed against `SummarySchema`; non-conforming output triggers single retry with stricter system prompt, then fails the request (no eval, no SQL inject, no auto-execute).
  - Tool-use sandboxing: **CaseLens does not expose tool-use to the LLM in V1** — eliminates this attack surface. V1.1 may add citation-lookup tool, then per-user authorization-context propagation becomes mandatory.
  - Forensic logging: full prompt + RAG-doc-IDs + response logged 30d with PII redaction (**security 25, security 49**).
- Cluster also handles the V1-gap **output safety filter chain** described in Step 2b (denylist regex + Anthropic safety-classifier-respect + audit-log on trigger).

### Phase 6 — Database + pgvector + RAG (with V1-gap honesty)

- TIMESTAMPTZ for all timestamps; UTC at rest (**database 2**).
- Audit columns on every table: `created_at, updated_at, created_by, updated_by` (**database 3**).
- Soft delete with `deleted_at` + partial indexes (**database 4**).
- Forward-only migrations with expand/contract (**database 5+6, devops 19**).
- `CREATE INDEX CONCURRENTLY` + `lock_timeout = '2s'` per migration (**database 7+31**).
- Foreign keys with explicit `ON DELETE` (**database 8**).
- **RLS policies declared inline with table-create migrations**, including the embeddings table (**database 9+10**).
- PgBouncer transaction mode (**database 11**).
- Default isolation `READ COMMITTED`; `SERIALIZABLE` with retry-on-40001 for billing invariants (**database 12**).
- `statement_timeout = '30s'` and `idle_in_transaction_session_timeout = '60s'` (**database 13**).
- Hot-row avoidance (bucketed counters) for `tenant_token_usage_today` (**database 25**).
- `pg_stat_statements` enabled everywhere (**database 17**).
- N+1 prevention via DataLoader (**database 18, backend 21**).
- **Shard key chosen Day 1: `tenant_id`** even on single shard (ADR-0005) (**database 19, architect 31 prepared**).
- Read replica provisioned with lag-aware routing; reporting-style endpoints route to replica with read-after-write LSN sentinels (**database 20, backend 40**).
- **Backup strategy with verified restore:** automated daily snapshot + WAL archiving, RPO=5min/RTO=30min targets, off-region encrypted backup copy, **backup encryption key custody separate from production KMS** (Code Spaces 2014 lesson), quarterly restore drill in CI (**database 21+22+33, devops 25+26+43, sre 38**).
- Database-level constraints: NOT NULL, CHECK, UNIQUE, EXCLUDE (**database 23**).
- **GDPR hard-delete pipeline** separate from soft-delete; traverses soft-deleted rows; **also issues vendor-side prompt-deletion to Anthropic** via their data-deletion API (**database 26, security 40**).
- **Native partitioning + BRIN indexes** on `llm_call_log` and `chat_message` tables (grow forever) — `pg_partman` automation (**database 27, C6**).
- **Break-glass database access procedure** with ticket + approval + audit trail (**database C7**).
- **pgvector RAG layer (V1-gap-2 placeholder design):** `brief_embeddings(id, tenant_id, brief_id, embedding vector(1536), created_at)` with HNSW index `WHERE tenant_id IS NOT NULL`. **Tenant filter applied BEFORE the ANN search via partial index per tenant for top-N firms; ANN-then-filter approach explicitly rejected** because it leaks high-cosine cross-tenant matches. Per-document `acl_user_ids UUID[]` for sub-firm scoping. Acknowledged as ADR-0006 placeholder pending V2 ai-engineer-role guidance (**database 9+10**, V1-gap-2).

### Phase 7 — Cost-monitoring placeholder + business-metric anomaly (V1-gap-1)

- **`sre.md Item 39` baseline:** Hetzner cost anomaly alerts at 1.5x rolling-30d-avg (table-stakes).
- **Per-tenant token-budget middleware (V1-gap-1 placeholder design):** every LLMVendor adapter call increments `tenant_token_usage` table; Prometheus counter `llm_tokens_per_tenant_per_hour{tenant_id, vendor, model}` exported with cardinality budget (**sre 13** — `tenant_id` bucketed top-100 + "other"); alert at 5x rolling-7d-baseline per tenant (**sre 14**).
- Hard daily token budget per tenant; budget exhausted = 429 with Problem Details `urn:problem:tenant-token-budget-exceeded`. Documented in customer-facing pricing page.
- Token-cost dashboard per tenant on internal admin tool — supports manual investigation when alarm fires.
- Acknowledged as ADR-0007: V1.x placeholder until canonical LLM-cost-SLO item.

### Phase 8 — Stripe billing (same pattern as B2B SaaS, slim)

- Payments bought (**architect 24**); data model holds only `stripe_customer_id` + `stripe_subscription_id`. Stripe webhook receiver: HMAC verification (constant-time), 300s timestamp tolerance, idempotent on Stripe `event_id`, fast 2xx within 5s (**backend 12, security 29**). Async work behind durable queue (**architect 26, backend 13**). Transactional outbox for domain events; never emit-to-bus from request handler (**architect 13**). Per-vendor adapter with explicit retry policy (**backend 4+19+26**). Bulkhead: Stripe HTTP pool isolated from LLM-vendor pools (**architect 21**). Circuit breaker; fail-closed for write, fail-open for read (**architect 22, backend 28**). Optimistic locking with `version` column on `subscriptions` (**backend 14**).

### Phase 9 — GDPR + email + LLM-vendor data residency

- Email/SMS bought; Postmark behind `Notifier` port; SES failover (**architect 25**). DKIM + SPF + DMARC on sending domain (**security 50**).
- **GDPR data export endpoint** `/v1/me/export` and **delete endpoint** `/v1/me/delete` (30-day deletion pipeline + Anthropic prompt-deletion API call) (**security 40**). Cookie consent + pre-consent tracking blocking (**security 41**).
- Data classification at schema level: `PII | sensitive | public` tags; classification audit in CI (**security 32**). Encryption at rest for `pii.*` + `brief_content` columns via pgcrypto + AES-256-GCM, cloud KMS-managed DEK rotation (**security 33**).
- **Test-data PII hygiene:** zero production data in dev/staging/test — **doubly important: Anthropic TOS forbids production PII to non-prod inference** (**security 52, devops 42, qa 29+40**).
- LLM-vendor data residency: EU-customer prompts route to Anthropic EU region (or Azure OpenAI EU region for fallback) via vendor-routing in adapter (**architect 19**).
- Log retention with PII expiration: app logs 30d, audit logs 7y, all PII redacted at log-shipper (**sre 9+34, security 25**).

### Phase 10 — Observability, SLOs, on-call

- **OpenTelemetry** with W3C Trace-Context across HTTP + queue + LLMVendor adapter (**sre 15+16**). Structured single-line JSON logs via Pino; trace_id + span_id + tenant_id + user_id + **prompt_version_sha** + **llm_vendor + llm_model** on every LLM-related log line (**sre 6+8+9**). Log-level discipline: WARN = later, ERROR = now (**sre 7**).
- **RED metrics per service**, **USE metrics per resource** (**sre 10+11**). **Histograms for latency, never averages: time-to-first-token p50/p95/p99 dashboards** — the user-perceived metric (**sre 12**). Cardinality budget: `tenant_id` bucketed top-100, `user_id` never as label, `prompt_version_sha` allowed (**sre 13**). **Business metrics + anomaly alerting:** `llm_tokens_per_dau`, `llm_success_rate_per_vendor`, `summary_thumbs_up_rate`, `paying_conversion_rate` (**sre 14**).
- SLI = ratio over valid events: `summary_success / summary_attempt`, `time_to_first_token_p95 < 1.5s / total_summary_calls`, `llm_call_success / llm_call_attempt` per vendor (**sre 1**). SLO targets: 99.5% summary-success, p95 time-to-first-token < 1.5s, 99% Anthropic-reachable (with auto-fallback), 99.9% billing (**sre 2**). Error-budget freeze policy codified (**sre 3**). Multi-window multi-burn-rate alerts (**sre 4**). Symptom-based alerts + runbook URL (**sre 17+18**). Severity tiers P1=15min, P2=1h, P3=next-business-day (**sre 19**).
- One dashboard per critical user journey (signup, first-summary, brief-upload, billing, export) (**sre 28**). **External multi-region synthetic probes for the LLM call itself** — synthetic summary every 5 min catches Anthropic regional degradation before users (**sre 32+37, qa 35**). Centralized error aggregator (Sentry) with release tagging + source map upload (**sre 33+41**).
- **Status page on independent infra** (Statuspage.io, not Hetzner) — **must communicate Anthropic / Azure-OpenAI degradation** as user-visible status (**devops 53, sre 23**). Pager rotation infra (PagerDuty) — F&D triggered immediately (**sre 44+45**). **Deterministic log sampling** for high-volume LLM paths (**sre 35**).

### Phase 11 — Deploy + rollback + incident readiness

- Multi-stage Dockerfile with distroless runtime + non-root + read-only root FS (**devops 8+12**). Build-once, deploy-many: single image promoted dev → staging → prod (**devops 9**).
- Image vulnerability scan in CI (HIGH+CRITICAL with available fix = BLOCK merge) (**devops 10**); image signing with cosign + admission verification (**devops 11**).
- Resource requests + limits + PodDisruptionBudget on every workload (**devops 13+16**). Zero-downtime rolling deploy with health-gate; tested rollback under 60s as artefact-swap (**devops 17+18**). DB migrations decoupled from app deploy (expand/contract) (**devops 19**).
- Pinned third-party GitHub Actions, SHA-pinned, allowlisted publishers — tj-actions 2025 lesson (**devops 51**). DSN hygiene: never `ENV ANTHROPIC_API_KEY=...` in Dockerfile (**devops 50**).
- **Kill-switch / runtime feature-flag commitment:** every LLM-touching feature behind flag with %-rollout and instant-0% kill — **plus per-prompt-version rollout via feature-flag bucketing (V1-gap-5 placeholder)** (**architect 39, devops 49**). Region-staggered config rollout (**sre 47**). Canary releases with automated rollback signal at DAU≥10k (**devops 39**).
- Quarterly DR drill (**sre 38**), rollback drill (**qa 39**), alert-noise review (**sre 20**). Blameless postmortem + action-item tracker (**sre 24**). Incident command structure IC / Comms / Ops (**sre 22**). Domain registrar lock + auto-renewal + TLS auto-renewal monitoring (**devops 52**).

### Phase 12 — Test pyramid + LLM evaluation harness placeholder (V1-gap-4)

- Test pyramid ~70/20/10 with per-layer budgets gated in CI (**qa 1**); tests live in same PR as code (**qa 2+3**); PR feedback budget ≤10min (**qa 4, devops 5**); flake budget 1%/30d with auto-quarantine + 5-day root-cause SLA (**qa 5**); branch coverage gate ≥70%, fail-on-decline (**qa 6**); AAA structure, ≤3 mocks rule (**qa 7+10**).
- Integration tests against real Postgres via Testcontainers; per-test transaction rollback isolation (**qa 11+13**). Real HTTP server via supertest (**qa 12**). Validate payloads against same Zod schema production uses (**qa 14**).
- E2E with Playwright web-first assertions; POM discipline; **5-journey allowlist** (login, upload-brief, generate-summary, export, billing-self-serve); against staging-like env (**qa 16+17+18+19**). Inject clock; seedable RNG; lint enforcement on `Date.now()` / `Math.random()` (**qa 21+22**).
- **Doctest runner** — example code blocks in Markdown / JSDoc `@example` execute as tests in CI; doubly important for AI products: prompt examples in docs MUST run in CI (**qa 23**).
- SAST via Semgrep + custom rules (**qa 24, security 30**); dependency vuln scanning blocks merge for HIGH+CRITICAL with available fix (**qa 25, devops 31**); secret scanning pre-commit + CI (**qa 26**).
- OpenAPI/JSON-Schema as source of truth, bidirectional conformance tests, oasdiff gate (**qa 28+30, architect 27, backend 9**). DAST baseline against staging per release candidate (**qa 33**). Load testing + smoke load with **synthetic LLM-call probe** (**qa 32, sre 30**).
- **LLM evaluation harness (V1-gap-4 placeholder design):** golden-set of 200 hand-graded summarization tasks; CI runs every prompt change against golden set + LLM-as-judge (different model) scores deltas; **PR blocks on >5% regression on factuality-precision metric**; per-prompt-version A/B test infra via `devops 49` feature-flag bucketing routes 5% to new prompt. Acknowledged as ADR-0008: not canonical V1.
- **Test-data PII hygiene enforcement** — production data NEVER in dev/staging because Anthropic TOS forbids production PII to non-prod inference (**qa 40, security 52**).

---

## Step 5 — What's missing (and why that's the point)

If you handed an AI tool the prompt **"build me a legal-research copilot with RAG over case law and an LLM that summarizes briefs, with Stripe billing and GDPR support"** *without* feeding it `vibecodingisold` first, here is what a typical generated plan would look like:

> Phase 1 — Set up Next.js + Postgres + pgvector + Anthropic SDK.
> Phase 2 — Auth with NextAuth, store users in Postgres.
> Phase 3 — Build brief-upload endpoint and pgvector embedding ingestion.
> Phase 4 — Build summarize endpoint that calls Anthropic with the retrieved chunks.
> Phase 5 — Stripe checkout integration.
> Phase 6 — Deploy to Vercel.
> Phase 7 — Add tests.

Compare against the 12-phase plan above. The deltas:

**LLM-vendor architecture: 11 items added.** `LLMVendor` port abstraction (`import Anthropic from '@anthropic-ai/sdk'` only in adapter), per-vendor adapter with retry policy + error normalization, bulkhead per vendor, circuit breaker with explicit fail-mode + fallback adapter, per-call timeout, retry budgets, AbortSignal threading to vendor SDK, streaming-response architecture (SSE), long-running async pattern with job queue, body-size + token-budget middleware, request-deadline propagation. The vanilla plan has "call Anthropic SDK."

**Prompt-injection defense: 7 items added.** Five-control implementation per security Item 49 (role separation, RAG sanitization, output-as-untrusted Zod-validation, tool authorization context, forensic logging) + structured-output schema retry + denylist output safety filter chain. The vanilla plan has nothing.

**Auth + tenant isolation: 12 items added.** Multi-tenant from Day 1, RLS with embeddings-table coverage, BOLA prevention, MFA + step-up MFA, HIBP, CSRF, login rate limiting, server-side authorization, audit logs. The vanilla plan has "Auth with NextAuth."

**Database + RAG discipline: 18 items added.** UUID v7, RLS, expand/contract migrations, `lock_timeout`, soft-delete + GDPR hard-delete, partitioning for `llm_call_log` + `chat_message` tables, encryption at rest for `brief_content`, backup encryption-key custody separation, verified-restore drill, break-glass procedure, pgvector tenant-filter-before-ANN design (V1-gap-2 placeholder).

**API contract discipline: 14 items added.** Idempotency-Key (24h TTL), cursor pagination, rate limiting per tenant identity, Problem Details with LLM-error taxonomy, body size limits with token-counting, AbortSignal propagation, optimistic locking, version-prefix + Sunset headers, OpenAPI conformance tests, ReDoS protection.

**Cost monitoring: 4 items added.** sre Item 39 baseline + per-tenant token-budget middleware + budget-exceeded 429 contract + LLM-cost dashboard (V1-gap-1 placeholder). The vanilla plan has nothing.

**Observability + SLO discipline: 17 items added.** OpenTelemetry, W3C Trace-Context, structured JSON logs with PII redaction + LLM-call metadata (vendor, model, prompt_version_sha), RED + USE metrics, histogram time-to-first-token, cardinality budget, business-metric anomaly alerting, SLI ratios, SLO targets, error-budget freeze policy, multi-window burn-rate alerts, symptom-based alerts with runbooks, severity tiers, per-journey dashboards, synthetic LLM-call probes, status page communicating vendor degradation, deterministic log sampling. The vanilla plan has nothing.

**Deploy + rollback + incident readiness: 13 items added.** Multi-stage Dockerfile, build-once-deploy-many, image scanning + signing, PDB, zero-downtime rolling deploy with tested rollback <60s, decoupled migrations, kill-switch + per-prompt-version flag rollout, region-staggered control-plane rollout, canary releases, DR drill, rollback drill, alert-noise review, postmortem template, incident command, registrar lock + TLS-renewal-monitor.

**Test discipline + LLM eval: 16 items added.** Pyramid budgets, PR feedback budget, flake budget, branch-coverage gate, mock-cap, Testcontainers integration, supertest, Playwright POM with 5-journey allowlist, doctest runner, SAST, OpenAPI conformance, DAST baseline, load testing with synthetic LLM probe, golden-set evaluation harness with PR-block gate (V1-gap-4 placeholder), per-prompt-version A/B infra, test-data PII hygiene enforcement.

**Total delta: roughly 112 items added across 12 phases that the vanilla "build me an LLM wrapper" prompt would have generated zero of.**

**Honest delta on top of the delta:** even with vibecodingisold V1, **5 V1-gap categories required founder-level architectural decisions** (Step 2b). Cost monitoring per tenant, RAG indices security model, output safety filters, LLM evaluation harness, prompt-version registry — all five are placeholder designs that future V1.1 (or V2 ai-engineer role) should canonicalize. The product ships safe with the placeholders; canonicalization removes the per-founder reinvention cost.

---

## Step 6 — What the user still has to fill in

`vibecodingisold` reduces the planning gap; it does not eliminate the founder's design responsibility. For CaseLens specifically:

- **Specific vendor choices** within build-vs-buy buckets: Clerk vs Auth0 vs WorkOS for auth; Postmark vs SES vs Resend for email; Anthropic vs Azure OpenAI vs Mistral as **primary** LLM (the profile says "abstract via port"; it does not pick the vendor for you). All decisions go to ADRs.
- **Specific SLO numbers.** The profile says "ground SLOs in user expectation"; it does not tell you that p95 time-to-first-token <1.5s is right for legal-research workflows.
- **Database schema modeling.** The profile enforces UUID v7 + tenant_id + audit columns + RLS + soft-delete; it does not draw the entity-relationship diagram for CaseLens (Firm, Lawyer, Brief, Citation, Summary, RetrievalSession, etc.).
- **The 5 V1-gap placeholder designs** (Step 2b). Cost monitoring middleware shape, RAG tenant-filter strategy (partial-index-per-tenant vs WHERE-then-ANN), output-safety-filter denylist content, golden-set construction methodology, prompt-version registry table shape — all founder-decided pending V1.1 canonical items.
- **Prompt content.** vibecodingisold tells you to version prompts and validate outputs; it does not write the system prompt for legal-brief summarization. Domain expertise lives with the founder.
- **Compliance program execution.** The profile flags GDPR + LLM data-residency items; it does not write the privacy policy, the AI-disclosure language ("CaseLens uses LLMs to summarize; outputs are not legal advice"), or the customer-facing AI-transparency notice.
- **UI/UX.** Out of scope for V1.

---

## Step 7 — What V1.1 should add for CaseLens specifically

After CaseLens shipped MVP using this plan, the dogfooding feedback loop generated seven V1.1 candidates — **the first five are direct V1-gap closures**, the last two are product-specific:

1. **Canonical "LLM cost monitoring per user/tenant" item (V1-gap-1)** — token-budget primitives, per-tenant SLI/SLO, vendor-cost-per-tenant alarm contract, model-routing-by-cost pattern. Belongs in future ai-engineer role or architect/sre cross-cutting. Closes ADR-0007.
2. **Canonical "RAG indices security model" item (V1-gap-2)** — multi-tenant vector-DB isolation (tenant-filter-before-ANN canonical, partial-index-per-tenant trade-off), per-document ACL on retrieval, cross-tenant prompt-context-leakage defense. Closes ADR-0006.
3. **Canonical "Output safety filters" item (V1-gap-3)** — toxic / harmful / off-policy detection, server-side filter chain shape, audit-log-on-trigger contract. Sharpens security Item 49 with output-side controls.
4. **Canonical "LLM evaluation harness" item (V1-gap-4)** — golden-set construction, LLM-as-judge protocol, per-prompt-version A/B infra, hallucination-rate metric, prompt-injection regression corpus. Belongs in qa or ai-engineer role. Closes ADR-0008.
5. **Canonical "Prompt-version registry" item (V1-gap-5)** — prompts-as-versioned-artifacts (SHA-keyed), expand/contract for prompt rollout, change tracking beyond ADR-per-edit, instant rollback. Belongs in architect role.
6. **"Citation-fidelity" item (CaseLens-specific, jailbreak/data-exfil related)** — every LLM-summary output footnotes verbatim source spans; CI test that LLM-claimed citations resolve against the actual RAG corpus; protects against model-hallucinated citations passed to lawyers as fact.
7. **"LLM-vendor data-residency adapter" item (CaseLens-specific)** — extends architect Item 19 with LLM-vendor-region routing patterns; codifies the EU-prompt-stays-EU contract that matters for legal customers and GDPR.

The CaseLens example demonstrates the loop: ship V1 with placeholder designs for the 5 named V1-gaps, use it on a real product, fold the fixes into V1.1. The honesty in Step 2b is what makes the V1.1 wishlist concrete rather than aspirational.

<!-- LAUNCH ai-wrapper-example.md COMPLETE -->

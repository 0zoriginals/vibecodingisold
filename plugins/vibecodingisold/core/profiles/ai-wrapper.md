---
type: project-profile
profile: ai-wrapper
generated_at: 2026-05-02
mandatory_items_count: 230
v1_gaps_flagged: 5
approx_input_tokens: 7900
---

# Profile: AI Wrapper (LLM as Core Product or Central Feature)

> A web/mobile product where one or more LLMs (OpenAI, Anthropic, Mistral, open-weights) are the core value proposition or a central feature on the user path. Examples: Cursor, Perplexity, Notion AI, Granola, Glean (enterprise search wrapper), Cal.com Assistant, custom-GPT-style products, retrieval-augmented question-answering products. Excludes products where LLM is a side feature only used internally.
>
> **Worked example:** [examples/ai-wrapper-example.md](../../examples/ai-wrapper-example.md) — CaseLens (fictional legal-brief summarization copilot, RAG over CourtListener + pgvector). Includes honest treatment of the 5 documented V1 gaps.

## Active roles (with weighting)

- **Architect:** critical — `Notifier` / `LLMVendor` port abstraction (Item 25 extended) is the keystone — vendor lock-in to a single LLM is multi-quarter cost.
- **Backend:** critical — streaming responses (Item 32) elevated to Mandatory; per-vendor adapter (Item 19) with explicit retry policy is the LLM-vendor pattern; long-running async (Item 31) is Mandatory for expensive inference; body size limits (Item 23) bound LLM-context inputs.
- **Database:** standard — same as B2B/B2C; vector / RAG indexing is V1 gap.
- **Security:** critical — prompt injection (Item 49) flips to Mandatory; LLM output validation (Zod-validate before any DB write or downstream tool call) elevated to crisis-priority.
- **DevOps:** standard — same backend deploy discipline; LLM-cost monitoring is V1 gap.
- **SRE:** critical — RED metrics on LLM endpoints + cost-anomaly alerts (Item 39) elevated; token-budget per user / rate limiting more important.
- **QA:** standard — backend QA applies; LLM-output evaluation harness is V1 gap.

## V1 gaps explicitly flagged

These five LLM-product-specific concerns have NO covering item in any V1 role file. Treat as known-unsafe defaults until V2 ai-wrapper.md role:

1. **LLM cost monitoring per user / per tenant** — token budgets, per-user spend caps, model-routing-by-cost, alert when cost-per-DAU exceeds business unit-economics. Currently approximated by sre Item 39 (cloud cost anomaly) but inadequate granularity.
2. **RAG indices security model** — embedding store access control, multi-tenant isolation in vector DB (Pinecone / Qdrant / pgvector), per-document ACL on retrieval, embedding-leakage from one tenant's documents into another tenant's prompt context. NO V1 item.
3. **Output safety filters** — toxic / harmful / off-policy output detection, server-side filtering before client-side display, audit log of filter triggers. Touched by security Item 49 but no dedicated item.
4. **LLM evaluation harness** — golden-set regression tests, LLM-as-judge for output quality, per-prompt-version A/B test infrastructure. Closest is qa Item 23 (doctest) but inadequate.
5. **Prompt-version registry** — prompts as versioned artifacts, ADR-style change tracking for prompt changes, ability to roll back a prompt change like code. Touched by architect Item 28 (ADR) but no dedicated item.

Additional LLM-specific gaps in V1: jailbreak / data-exfiltration prevention beyond input filtering, multi-agent orchestration safety, structured-output schema validation patterns specific to LLM JSON mode failures, fallback chain when primary LLM is rate-limited / down.

## Mandatory items (filtered)

### Architect (29 items active)

- **architect.md Item 1 — Stateless service tier:** Mandatory
  - LLM workloads scale horizontally; one chat session does not pin to one process.
- **architect.md Item 2 — UUID v7 primary keys:** Mandatory
- **architect.md Item 3 — Multi-tenant model decided Day 1:** Mandatory
  - User/tenant isolation also covers prompt-context isolation; cross-tenant prompt leakage is the #1 RAG failure mode.
- **architect.md Item 4 — Repository pattern:** Mandatory
- **architect.md Item 5 — Hexagonal layout:** Mandatory
- **architect.md Item 6 — Configuration via env vars validated at startup:** Mandatory
- **architect.md Item 7 — Pure-core / impure-shell:** Mandatory
  - LLM call goes through an injected `LLMVendor` port; tests use a deterministic stub.
- **architect.md Item 8 — Idempotency as architectural commitment:** Mandatory
  - LLM calls are expensive; double-spend on retry is a real cost.
- **architect.md Item 9 — API versioning strategy committed Day 1:** Mandatory
- **architect.md Item 10 — Backward-compatibility contract:** Mandatory
- **architect.md Item 11 — Bounded contexts mapped before code:** Mandatory
- **architect.md Item 12 — Sync vs async boundary (queue at every external side effect):** Mandatory
  - Long-running LLM inference (>5s) goes through the queue.
- **architect.md Item 13 — Transactional outbox:** Mandatory
- **architect.md Item 14 — Vendor-agnostic adapter for object storage:** Mandatory
- **architect.md Item 15 — No shared database between bounded contexts:** Mandatory
- **architect.md Item 16 — API style decided per surface (REST default):** Mandatory
  - Streaming endpoints (SSE / WebSocket) sit alongside REST.
- **architect.md Item 17 — Read/write separation marker:** Mandatory
- **architect.md Item 18 — Caching at repository boundary:** Mandatory
  - LLM-prompt cache (semantic-similar prompt → cached response) is a core optimization; tenant-scoped cache keys (backend Item 39) prevent cross-tenant leakage.
- **architect.md Item 19 — Region-aware data model:** Mandatory
  - GDPR + LLM-vendor data residency (e.g., OpenAI EU region routing).
- **architect.md Item 20 — Domain error taxonomy:** Mandatory
  - LLM failures are diverse: rate-limit, quota, content-filter, token-overflow, timeout — typed errors.
- **architect.md Item 21 — Bulkhead pattern:** Mandatory
  - One LLM vendor degraded must not take down the whole API; bulkhead per vendor.
- **architect.md Item 22 — Circuit breaker on every outbound call:** Mandatory
  - LLM vendor outages are common; explicit fail-mode (fall back to alternative model vs return 503).
- **architect.md Item 23 — Build-vs-buy: authentication is bought:** Mandatory
- **architect.md Item 24 — Build-vs-buy: payments are bought:** Mandatory
- **architect.md Item 25 — Build-vs-buy: email/SMS/push behind a single `Notifier` port (extended for LLM vendors):** Mandatory
  - HIGHEST-EMPHASIS architect item. Same pattern applied to LLM vendors: `LLMVendor` port → OpenAI / Anthropic / Mistral / local-Ollama adapters. Vendor lock-in to a single LLM is a multi-quarter migration cost; abstract Day 1.
- **architect.md Item 26 — Job queue contract:** Mandatory
  - Long-running inference jobs (image gen, multi-step agent loops) live here.
- **architect.md Item 27 — Schema-defined contracts at every boundary:** Mandatory
  - LLM output validated via Zod before any downstream use — prevents prompt-injection-induced JSON malformation.
- **architect.md Item 28 — ADR discipline:** Mandatory
- **architect.md Item 29 — Configuration tier (env vs feature flags vs code):** Mandatory
  - LLM model name, temperature, max-tokens — runtime feature flag tier (you'll switch models often).
- **architect.md Item 39 — Kill-switch / runtime feature-flag commitment:** Mandatory
  - Per-tenant LLM feature kill switch; per-prompt-version rollout.
- **architect.md Item 30 — Workflow / saga engine:** Conditional-trigger:multi-step-agent-loops (fires for agent products with >2 LLM-call steps)
  - Triggers immediately for agent products; multi-step LLM orchestration with retry/compensation.
- **architect.md Item 32 — Multi-region active-active deployment:** Conditional-trigger:global-low-latency-LLM (fires for global LLM products needing <500ms first-token-latency)
- **architect.md Item 36 — Service mesh:** F&D
- **architect.md Item 37 — Per-tenant database isolation:** F&D — flips to Mandatory when enterprise tenant requires physical isolation of prompt + RAG data

### Backend (35 items active)

- **backend.md Item 1 — Idempotency-Key header:** Mandatory
- **backend.md Item 2 — Schema validation at boundary:** Mandatory
- **backend.md Item 3 — Per-call timeout on every outbound call:** Mandatory
  - LLM calls need explicit timeouts (typically 60s for completion, 120s for long-context); default Node fetch has none.
- **backend.md Item 4 — Retries with capped exponential backoff and full jitter:** Mandatory
- **backend.md Item 5 — Cursor-based pagination:** Mandatory
- **backend.md Item 6 — Hard cap on page size and result-set size:** Mandatory
- **backend.md Item 7 — Filter, sort, projection allowlist:** Mandatory
- **backend.md Item 8 — Consistent response envelope:** Mandatory
- **backend.md Item 9 — RFC 9457 Problem Details:** Mandatory
- **backend.md Item 10 — Strict 4xx vs 5xx discipline:** Mandatory
  - LLM-vendor 429 should propagate as 429 to client; LLM-vendor 503 as 503; not blanket 500.
- **backend.md Item 11 — Rate limiting at the API edge:** Mandatory
  - Per-tenant token-budget enforcement starts here; cost-control critical.
- **backend.md Item 12 — Webhook receivers:** Mandatory
- **backend.md Item 13 — Inline-vs-async work threshold:** Mandatory
  - LLM calls past ~10s budget go async (cross-ref Item 31).
- **backend.md Item 14 — Optimistic locking with version columns:** Mandatory
- **backend.md Item 15 — URL-prefix versioning + Deprecation/Sunset headers:** Mandatory
- **backend.md Item 16 — Request-ID / Trace-ID propagation:** Mandatory
- **backend.md Item 17 — Graceful shutdown on SIGTERM:** Mandatory
  - Long-running LLM streams must gracefully drain; SIGTERM mid-stream truncates user-visible output.
- **backend.md Item 18 — Liveness vs readiness probes:** Mandatory
- **backend.md Item 19 — Per-vendor adapter with explicit retry policy and error normalization:** Mandatory
  - HIGHEST-EMPHASIS backend item. OpenAI / Anthropic / Mistral / Cohere / local-Ollama all have different rate-limit headers, idempotency support, error shapes, content-filter responses. The adapter normalizes them.
- **backend.md Item 20 — Bulk operations:** Mandatory
- **backend.md Item 21 — N+1 prevention via DataLoader:** Mandatory
- **backend.md Item 22 — Pre-signed URL uploads to object storage:** Mandatory
  - Image / audio / file inputs to LLM bypass the API process via signed URLs; LLM vendor receives the URL or pre-fetched bytes.
- **backend.md Item 23 — Body size limits per route:** Mandatory
  - HIGHEST-EMPHASIS for LLM: prompt-context can be 200k tokens, megabytes of data. Without hard caps, single request can OOM the worker. Token-counting middleware lives here.
- **backend.md Item 24 — Request-deadline propagation via AbortSignal:** Mandatory
  - Client cancels (user closes browser) must propagate to LLM vendor — both for user UX and to stop incurring tokens.
- **backend.md Item 25 — Content-Type / Accept enforcement:** Mandatory
- **backend.md Item 26 — Retry budgets:** Mandatory
  - LLM rate-limit retries can amplify catastrophically; budget caps the amplification.
- **backend.md Item 27 — Slow-client / connection-level limits:** Mandatory
- **backend.md Item 38 — ReDoS protection:** Mandatory
- **backend.md Item 39 — Tenant-scoped cache keys:** Mandatory
  - Critical: prompt-cache keyed by tenant prevents one tenant's prompt response from leaking to another.
- **backend.md Item 28 — Circuit breaker on external dependencies:** Conditional-trigger:multiple-LLM-vendors-or-RAG-vendors (fires immediately for AI wrapper)
- **backend.md Item 31 — Long-running async pattern (202 + status endpoint):** Conditional-trigger:expensive-operations-past-request-budget (fires immediately — image gen, video gen, multi-step agent)
  - Becomes effectively-Mandatory: LLM inference past 30s should not block an HTTP connection.
- **backend.md Item 32 — Streaming responses (SSE / WebSocket):** Conditional-trigger:LLM-token-streaming (fires immediately for any chat / completion product)
  - HIGHEST-EMPHASIS: LLM IS the response. SSE for unidirectional, WebSocket for bidirectional agent loops. Heartbeat + backpressure handling.
- **backend.md Item 33 — Cache-Control + ETag for read-heavy idempotent endpoints:** Conditional-trigger:read-heavy-cached-LLM-responses (fires for FAQ-style products)
- **backend.md Item 36 — Backpressure / load shedding:** F&D — flips to Mandatory once viral spike + LLM-cost-runaway risk emerges
- **backend.md Item 30 — Outbound webhook delivery system:** Conditional-trigger:product-offers-webhooks (typically does NOT fire for AI wrapper)
- **backend.md Item 40 — Read-after-write consistency token:** Conditional-trigger:read-replicas-in-use
- **backend.md Item 37 — Per-tenant bulkhead:** F&D

### Database (33 items active)

- **database.md Items 1–33 (full Mandatory set):** Mandatory
  - LLM-product datastores still need every Postgres discipline: PgBouncer, RLS, partitioning for chat-message tables, hot-row avoidance for usage counters.
- **database.md Item 27 — Native partitioning + BRIN indexes for time-series:** Mandatory
  - Chat message / completion-history tables grow forever; partition Day 1.
- **database.md Item C5 — Autovacuum tuning:** Conditional-trigger:per-table-bloat-persists
- **database.md Item C6 — pg_partman automation:** Conditional-trigger:partitioning-active
- **database.md Item C2 — Sharding:** Conditional-trigger:single-shard-saturation
- **database.md Item C7 — Break-glass database access procedure:** Conditional-trigger:PII-or-compliance

V1 gap (database side): vector store discipline (pgvector index strategy, IVF vs HNSW selection, recall tuning, dimension drift handling, multi-tenant isolation in vector DB).

### Security (43 items active — Item 49 elevated to Mandatory)

- **security.md Items 1–34 (full Mandatory set):** Mandatory
- **security.md Item 49 — Prompt injection / LLM input-output handling:** Mandatory
  - HIGHEST-EMPHASIS security item. Conditional in template; flips to Mandatory immediately for this profile. Trigger fires unconditionally: any LLM on user input path. Includes:
    - Input filtering (no jailbreak prompts in user-supplied context that lands in system prompt)
    - Output validation (Zod-parse LLM output before any DB write or downstream tool call)
    - Tool-use sandboxing (LLM-generated function calls run in restricted scope)
    - Indirect prompt injection defense (untrusted documents in RAG context cannot override system prompt)
    - Audit log of filter triggers
- **security.md Item 9 — Schema-based input validation at trust boundary:** Mandatory
  - Doubly-important: also Zod-validate LLM-generated JSON before any consumption.
- **security.md Item 46 — HIBP compromised-password check:** Mandatory
- **security.md Item 47 — CSRF protection for cookie-authenticated endpoints:** Mandatory (when cookie auth is used)
- **security.md Item 48 — HTTP request smuggling, host-header, cache-key hardening:** Mandatory
- **security.md Item 50 — DMARC + SPF + DKIM:** Mandatory
- **security.md Item 51 — Subresource Integrity:** Mandatory
- **security.md Item 52 — Test-data PII hygiene:** Mandatory
  - Doubly-important: production data must NEVER be in dev/staging because LLM vendor terms-of-service typically prohibit sending production PII to non-prod inference endpoints.
- **security.md Item 38 — WebAuthn / passkeys for high-value accounts:** Conditional-trigger:enterprise-or-admin-roles
- **security.md Item 40 — GDPR data export and deletion endpoints:** Conditional-trigger:EU-customers (fires immediately)
  - Includes deletion of user prompts from training-eligible logs at LLM vendor — coordinate with vendor's data-deletion API.
- **security.md Item 41 — Cookie consent and pre-consent tracking blocking:** Conditional-trigger:EU-traffic
- **security.md Item 35 — NoSQL injection sanitization:** Conditional-trigger:document-store-in-stack
- **security.md Item 36 — XML external-entity (XXE) hardening:** Conditional-trigger:XML-parsing
- **security.md Item 37 — mTLS between internal services:** Conditional-trigger:zero-trust
- **security.md Item 39 — License scanning:** Conditional-trigger:proprietary-distribution
- **security.md Item 42 — Third-party penetration test:** F&D — flips Mandatory before SOC 2 / enterprise contract
- **security.md Item 43 — Public bug-bounty program:** F&D
  - LLM-products especially benefit: prompt-injection / jailbreak findings need a disclosure path.
- **security.md Item 44 — HSM-backed key custody:** F&D
- **security.md Item 45 — BYOK:** F&D — flips Mandatory for enterprise tenants requiring guarantees that prompts/context are encrypted with their key

### DevOps (45 items active)

- **devops.md Items 1–37 (full Mandatory set):** Mandatory
- **devops.md Item 49 — Feature-flag rollout mechanics:** Mandatory
  - Per-prompt-version rollout, per-model rollout, per-tenant kill switch.
- **devops.md Item 50 — DSN / connection-string hygiene:** Mandatory
  - Same risk for LLM vendor API keys (OpenAI, Anthropic) — never bake into image.
- **devops.md Item 51 — Pinned third-party GitHub Actions:** Mandatory
- **devops.md Item 52 — Domain registrar lock + auto-renewal:** Mandatory
- **devops.md Item 53 — Out-of-band status page:** Mandatory
  - Doubly-important because LLM vendor outage = your product outage; status page must communicate vendor degradation.
- **devops.md Item 38 — Pod anti-affinity / topology-spread:** Conditional-trigger:multi-AZ
- **devops.md Item 39 — Canary releases with automated rollback signal:** Conditional-trigger:DAU-≥-10k
- **devops.md Item 40 — Multi-region active-passive failover:** Conditional-trigger:99.95%+-SLA
- **devops.md Item 41 — Drift detection:** Conditional-trigger:multi-engineer-team
- **devops.md Item 42 — Anonymized prod-shape staging data refresh:** Conditional-trigger:integration-bugs
- **devops.md Item 43 — Off-cloud backup copy:** Conditional-trigger:single-cloud-blast-radius-concern
- **devops.md Item 44 — Ephemeral preview environments per PR:** Conditional-trigger:design-review-friction
- **devops.md Item 45 — License scanning:** Conditional-trigger:proprietary-distribution
- **devops.md Item 46 — Service mesh:** F&D
- **devops.md Item 47 — GitOps:** F&D
- **devops.md Item 48 — Progressive delivery platform:** F&D

### SRE (44 items active — cost-anomaly elevated)

- **sre.md Items 1–34 (full Mandatory set):** Mandatory
- **sre.md Item 47 — Region-staggered config and control-plane rollout:** Mandatory
- **sre.md Item 12 — Histograms for latency, never averages:** Mandatory
  - HIGHEST-EMPHASIS for LLM: time-to-first-token p95/p99 is the user-perceived metric. Average masks the long-tail.
- **sre.md Item 14 — Business metrics + anomaly detection:** Mandatory
  - LLM-cost-per-DAU, LLM-tokens-per-request, LLM-success-rate per vendor — business metrics that catch outages technical SLOs miss.
- **sre.md Item 35 — Deterministic log sampling:** Conditional-trigger:log-volume-cost-pressure (fires immediately — LLM products generate huge logs)
- **sre.md Item 36 — Tail-based trace sampling:** Conditional-trigger:trace-volume-cost-pressure
- **sre.md Item 38 — Quarterly DR drill against actual backup restore:** Conditional-trigger:enterprise-SLA-or-data-loss-existential
- **sre.md Item 39 — Cost anomaly alerts on cloud spend:** Conditional-trigger:cloud-spend-≥-$1k/mo (fires immediately)
  - HIGHEST-EMPHASIS: LLM cost can spike 10x overnight from a viral feature or a runaway loop. Cloud-cost anomaly alone is insufficient — need LLM-vendor-cost-per-tenant alarm. V1 gap, currently approximated.
- **sre.md Item 40 — Real-User Monitoring (RUM):** Conditional-trigger:web-frontend-with-perf-impact
- **sre.md Item 41 — Source maps uploaded:** Conditional-trigger:Sentry-or-equivalent
- **sre.md Item 42 — Quarterly capacity planning:** Conditional-trigger:autoscaling-saturated
- **sre.md Item 46 — Observability stack independence:** Conditional-trigger:Roblox-class-cascade-risk
- **sre.md Item 37 — Continuous synthetic load:** Conditional-trigger:low-natural-traffic-on-critical-paths
  - Doubly important: a synthetic LLM-call probe catches LLM-vendor degradation before users notice.
- **sre.md Item 43 — Chaos engineering program:** F&D
- **sre.md Item 44 — Pager rotation infrastructure beyond solo founder:** F&D — flips immediately
- **sre.md Item 45 — Documented on-call compensation policy:** F&D — flips with 44

V1 gap (SRE side): per-tenant LLM-cost SLO + budget burn alarm, per-vendor success-rate SLI, per-prompt-version drift detection, hallucination-rate metric (requires evaluation harness — qa V1 gap above).

### QA (33 items active)

- **qa.md Items 1–28 (full Mandatory set):** Mandatory
- **qa.md Item 40 — Test-data PII hygiene enforcement:** Mandatory
  - Doubly-important: LLM vendor TOS forbids production data in non-prod inference; this gate prevents accidental exfiltration.
- **qa.md Item 23 — Documentation and example code blocks must run as tests in CI:** Mandatory
  - Doubly important for AI products: prompt examples in docs MUST be executed as part of CI to catch regression.
- **qa.md Item 30 — Backward-compatibility test for every public-API schema change:** Conditional-trigger:public-API-with-customer-integrations (fires for AI products with API offering)
- **qa.md Item 32 — Load testing pre-launch + smoke load:** Conditional-trigger:performance-SLA
- **qa.md Item 33 — DAST baseline scan:** Conditional-trigger:public-API + compliance-program
- **qa.md Item 34 — Consumer-driven contract tests:** Conditional-trigger:≥2-independently-deployed-services
- **qa.md Item 35 — Synthetic monitors as continuous test layer in production:** Conditional-trigger:critical-paths-with-low-traffic
  - Doubly important: synthetic LLM-call probe in production detects vendor degradation.
- **qa.md Item 29 — Anonymization pipeline:** Conditional-trigger:prod-shape-data-needed
- **qa.md Item 31 — Visual regression testing:** Conditional-trigger:brand-critical-UI
- **qa.md Item 36 — Keyboard navigation + screen-reader audit:** Conditional-trigger:WCAG-contracted
- **qa.md Item 37 — Mutation testing:** F&D
- **qa.md Item 38 — Chaos engineering (cross-reference):** F&D
- **qa.md Item 39 — Quarterly rollback drill (cross-reference):** F&D — flips Mandatory immediately for paying-user AI products

V1 gap (QA side): LLM evaluation harness (golden-set regression tests, LLM-as-judge for output quality, per-prompt-version A/B test infrastructure, hallucination detection tests, prompt-injection test suite).

## Conditional items NOT triggered for this profile

- **architect.md Item 33 — CQRS:** Read/write divergence rare in AI products.
- **architect.md Item 34 — GraphQL gateway:** AI products typically REST + streaming, not GraphQL.
- **architect.md Item 35 — Event sourcing:** Audit trigger may fire for enterprise AI but typically deferred.
- **backend.md Item 30 — Outbound webhook delivery system:** Typically not for consumer AI; trigger if you offer a developer/agent API.
- **backend.md Item 37 — Per-tenant bulkhead:** F&D
- **security.md Item 35 — NoSQL injection sanitization:** Default Postgres.
- **security.md Item 39 — License scanning:** SaaS-only.

## Profile-specific emphasis

**Prompt injection is the new SQL injection.** security Item 49 is Conditional in the role file but flips to Mandatory immediately for this profile. It's not a single technique; it's a defense posture covering input filtering, output validation (Zod-parse LLM output before any DB write or tool call), indirect injection defense (untrusted RAG documents cannot override system prompt), tool-use sandboxing, and audit logging. Get this wrong and a malicious user pivots from "make the chatbot say something funny" to "exfiltrate other users' conversation history" or "execute arbitrary database queries via the LLM-generated SQL tool".

**LLM vendor abstraction Day 1, not Day 200.** architect Item 25 + backend Item 19 (extended to LLM vendors) is a 2-day investment that prevents a multi-quarter migration when you discover OpenAI doesn't support your latency budget, or Anthropic prices change, or you need on-prem inference for an enterprise customer. Bake the `LLMVendor` port Day 1; never let `import OpenAI from 'openai'` appear outside the adapter.

**Streaming + cancellation are non-negotiable UX.** backend Item 32 (streaming responses) flips to Mandatory because LLM IS the response. Users see tokens stream in real-time; static "wait 30 seconds for the full response" is a non-starter for chat. Pair with backend Item 24 (AbortSignal): when the user cancels, the LLM vendor call must abort too — both for UX and to stop incurring tokens you'll never use.

**Cost is an existential variable.** A runaway agent loop, a viral feature, or a single malicious user with a self-recursive prompt can multiply your LLM bill by 10x overnight. sre Item 39 (cloud cost anomaly) is the table-stakes alarm; the V1 gap is per-tenant LLM-cost SLO + budget burn — once you have it, you can detect within minutes that tenant X is consuming 100x normal tokens. Without it, you find out from your monthly invoice.

**Body size limits become token-budget enforcement.** backend Item 23 (body size limits per route) is the keystone for cost containment. A single 1MB request to a long-context LLM = $10+ in tokens. Token-counting middleware lives here; reject early.

**Highest-leverage items for this profile:** security Item 49 (prompt injection — input + output validation) → backend Item 32 (streaming) → architect Item 25 (LLMVendor port) → backend Item 19 (per-vendor adapter) → backend Item 23 (body size + token-budget) → sre Item 39 + LLM-cost gap (cost runaway alarm).

## Skip / not-applicable items

- **architect.md Item 35 — Event sourcing** — V2 complexity.
- **security.md Item 44 — HSM-backed key custody** — only for FedRAMP / regulated.

V1 gaps (re-stated): LLM cost monitoring per user/tenant, RAG indices security model, output safety filters, LLM evaluation harness, prompt-version registry. All deferred to V2 ai-wrapper.md role.

<!-- PROFILE COMPLETE -->

---
type: prompt-template
template: profile-ai-wrapper
profile: ai-wrapper
approx_tokens: 2000
fits_in: any LLM
v1_gaps_flagged: 5
generated_at: 2026-05-02
---

# AI Wrapper (LLM as Core Product) Profile Prompt

> A web/mobile product where one or more LLMs (OpenAI, Anthropic, Mistral, open-weights) are the core value proposition or central feature on the user path. Examples: Cursor, Perplexity, Notion AI, Granola, Glean. V1 GAPS flagged for LLM-specific concerns.

---

BEGIN PROMPT

You are a senior staff engineer reviewing an AI-wrapper product plan against production-grade engineering practices for this profile. The LLM-product portion of V1 has known gaps — flag them but do not block on them. For each item: addressed (with one-line note) OR missing (with one-line suggestion). Refuse to soften.

## CONTEXT

```yaml
project_name: ___
one_line: ___
llm_role: ___                              # core-product | central-feature | side-feature
llm_vendors: ___                           # OpenAI | Anthropic | Mistral | local | mix
streaming_required: ___                    # yes (chat/completion) | no (FAQ/batch)
agent_loops: ___                           # single-shot | multi-step agent | tool-use
expected_DAU_12mo: ___
geographic_reach: ___                      # global = GDPR fires
plan_status: ___
```

## V1 GAPS (LLM-specific) — flag these but accept them in V1

These five concerns have NO covering item in V1. Treat as known-unsafe defaults:

1. **LLM cost monitoring per user/per tenant** — token budgets, per-user spend caps, model-routing-by-cost, alert when cost-per-DAU exceeds business unit-economics. Currently approximated by sre Item 39 (cloud cost anomaly) but inadequate granularity.
2. **RAG indices security model** — embedding store access control, multi-tenant isolation in vector DB, per-document ACL on retrieval, embedding-leakage from one tenant's documents into another tenant's prompt context.
3. **Output safety filters** — toxic/harmful/off-policy output detection, server-side filtering before client display, audit log of filter triggers. Touched by security 49.
4. **LLM evaluation harness** — golden-set regression tests, LLM-as-judge for output quality, per-prompt-version A/B test infrastructure. Closest is qa 23 (doctest) but inadequate.
5. **Prompt-version registry** — prompts as versioned artifacts, ADR-style change tracking, rollback like code. Touched by architect 28.

Additional V1 gaps: jailbreak prevention beyond input filtering, multi-agent orchestration safety, structured-output schema validation patterns specific to LLM JSON mode failures, fallback chain when primary LLM is rate-limited/down.

## PROFILE-SPECIFIC EMPHASIS

For AI wrapper, the keystone items are:

1. **Prompt injection is the new SQL injection.** security Item 49 is Conditional in template; flips to Mandatory immediately. Defense posture: input filtering, output validation (Zod-parse before any DB write or tool call), indirect injection defense (untrusted RAG documents cannot override system prompt), tool-use sandboxing, audit logging.
2. **LLM vendor abstraction Day 1, not Day 200.** architect Item 25 + backend Item 19 extended to LLM vendors. 2-day investment prevents multi-quarter migration when OpenAI doesn't fit your latency, or Anthropic prices change, or you need on-prem inference for enterprise. Bake `LLMVendor` port Day 1; never let `import OpenAI from 'openai'` appear outside the adapter.
3. **Streaming + cancellation are non-negotiable UX.** backend Item 32 flips to Mandatory. LLM IS the response. Pair with Item 24 (AbortSignal): user cancel must abort LLM call too — for UX AND to stop incurring tokens.
4. **Cost is an existential variable.** Runaway agent loop / viral feature / malicious user with self-recursive prompt = 10x bill overnight. sre 39 is table-stakes; per-tenant LLM-cost SLO + budget burn is the V1 GAP.
5. **Body size limits become token-budget enforcement.** backend Item 23 is keystone for cost containment. Single 1MB request to long-context LLM = $10+. Token-counting middleware lives here.
6. **Highest-leverage items:** security 49 (prompt injection) → backend 32 (streaming) → architect 25 (LLMVendor port) → backend 19 (per-vendor adapter) → backend 23 (body size + token budget) → sre 39 + LLM-cost gap (cost runaway alarm).

## REQUIREMENTS — Mandatory items for AI wrapper profile

### Architecture

- Stateless service tier (Item 1).
- UUID v7 PKs (Item 2).
- Multi-tenant model decided Day 1 (Item 3) — also covers prompt-context isolation; cross-tenant prompt leakage is #1 RAG failure mode.
- Repository pattern (Item 4).
- Hexagonal layout (Item 5).
- Configuration via env vars validated at startup (Item 6).
- Pure-core / impure-shell (Item 7) — LLM call goes through injected `LLMVendor` port; tests use deterministic stub.
- Idempotency-Key as architectural commitment (Item 8) — LLM calls expensive; double-spend on retry is real cost.
- API versioning Day 1 (Item 9).
- Backward-compatibility contract (Item 10).
- Bounded contexts (Item 11).
- Sync vs async boundary (Item 12) — long-running LLM inference (>5s) goes through queue.
- Transactional outbox (Item 13).
- Vendor-agnostic object storage adapter (Item 14).
- No shared database between bounded contexts (Item 15).
- API style decided per surface (Item 16) — streaming endpoints (SSE/WebSocket) sit alongside REST.
- Read/write separation marker (Item 17).
- Caching at repository boundary (Item 18) — LLM-prompt cache (semantic-similar → cached response); tenant-scoped keys prevent cross-tenant leakage.
- Region-aware data model (Item 19) — GDPR + LLM-vendor data residency (e.g., OpenAI EU routing).
- Domain error taxonomy (Item 20) — LLM failures diverse: rate-limit, quota, content-filter, token-overflow, timeout — typed errors.
- Bulkhead pattern (Item 21) — one LLM vendor degraded must not take whole API down.
- Circuit breaker on every outbound call (Item 22) — explicit fail-mode (fallback model vs return 503).
- Build-vs-buy: auth bought (Item 23).
- Build-vs-buy: payments bought (Item 24).
- **Build-vs-buy: Notifier port extended to LLM vendors (Item 25) — HIGHEST EMPHASIS Architect.** `LLMVendor` port → OpenAI/Anthropic/Mistral/local-Ollama adapters. Vendor lock-in is multi-quarter migration cost; abstract Day 1.
- Job queue contract (Item 26) — long-running inference jobs (image gen, multi-step agent loops).
- Schema-defined contracts at every boundary (Item 27) — LLM output validated via Zod before any downstream use.
- ADR discipline (Item 28).
- Configuration tier (Item 29) — LLM model name, temperature, max-tokens are runtime feature flags.
- Kill-switch / feature-flag commitment (Item 39) — per-tenant LLM feature kill switch; per-prompt-version rollout.
- **Workflow / saga engine (Item 30) — Conditional fires immediately for agent products with >2 LLM-call steps.**

### Backend

- Idempotency-Key (Item 1).
- Schema validation at boundary (Item 2).
- Per-call timeout on every outbound call (Item 3) — LLM calls need explicit timeouts (60s completion, 120s long-context).
- Retries with capped backoff + full jitter (Item 4).
- Cursor-based pagination (Item 5).
- Hard cap on page size + result-set size (Item 6).
- Filter, sort, projection allowlist (Item 7).
- Consistent response envelope (Item 8).
- RFC 9457 Problem Details (Item 9).
- Strict 4xx vs 5xx (Item 10) — LLM-vendor 429 propagates as 429; 503 as 503; not blanket 500.
- Rate limiting at API edge (Item 11) — per-tenant token-budget enforcement starts here; cost-control critical.
- Webhook receivers (Item 12).
- Inline-vs-async work threshold (Item 13) — LLM past ~10s budget goes async.
- Optimistic locking (Item 14).
- URL-prefix versioning + Sunset (Item 15).
- Request-ID/Trace-ID propagation (Item 16).
- Graceful shutdown on SIGTERM (Item 17) — long-running LLM streams must drain gracefully; SIGTERM mid-stream truncates user output.
- Liveness vs readiness probes (Item 18).
- **Per-vendor adapter with explicit retry policy (Item 19) — HIGHEST EMPHASIS Backend.** OpenAI/Anthropic/Mistral/Cohere/local-Ollama have different rate-limit headers, idempotency support, error shapes, content-filter responses.
- Bulk operations (Item 20).
- N+1 prevention via DataLoader (Item 21).
- Pre-signed URL uploads (Item 22) — image/audio/file inputs to LLM bypass API process via signed URLs.
- **Body size limits per route (Item 23) — HIGHEST EMPHASIS for LLM:** prompt-context can be 200k tokens; without hard caps, single request OOMs the worker. Token-counting middleware lives here.
- Request-deadline propagation via AbortSignal (Item 24) — client cancels (browser close) must propagate to LLM vendor; both for UX and to stop incurring tokens.
- Content-Type / Accept enforcement (Item 25).
- Retry budgets (Item 26) — LLM rate-limit retries can amplify catastrophically.
- Slow-client / connection-level limits (Item 27).
- ReDoS protection (Item 38).
- Tenant-scoped cache keys (Item 39) — Critical: prompt-cache keyed by tenant prevents cross-tenant response leak.
- **Circuit breaker (Item 28) — Conditional fires immediately for AI wrapper.**
- **Long-running async pattern 202+status (Item 31) — effectively-Mandatory: LLM inference past 30s should not block HTTP connection.**
- **Streaming responses SSE/WebSocket (Item 32) — HIGHEST EMPHASIS, fires immediately for any chat/completion product.** LLM IS the response. Heartbeat + backpressure handling.

### Database

- Full Mandatory set 1-33.
- Item 27 (partitioning + BRIN) — chat message / completion-history tables grow forever; partition Day 1.
- V1 GAP (database-side): vector store discipline (pgvector index strategy, IVF vs HNSW selection, recall tuning, dimension drift, multi-tenant isolation in vector DB).

### Security — Item 49 elevated to Mandatory

- Full Mandatory set 1-34, 46, 48, 50, 51, 52.
- **security Item 49 — Prompt injection / LLM input-output handling: Mandatory, HIGHEST EMPHASIS.** Includes:
  - Input filtering (no jailbreak prompts in user-supplied context that lands in system prompt)
  - Output validation (Zod-parse LLM output before any DB write or downstream tool call)
  - Tool-use sandboxing (LLM-generated function calls run in restricted scope)
  - Indirect prompt injection defense (untrusted RAG documents cannot override system prompt)
  - Audit log of filter triggers
- security Item 9 (schema validation) — DOUBLY IMPORTANT: also Zod-validate LLM-generated JSON before consumption.
- security Item 47 (CSRF) — Mandatory when cookie auth used.
- security Item 52 (test-data PII hygiene) — DOUBLY IMPORTANT: LLM vendor TOS prohibits production PII to non-prod inference.
- **Conditionals fire:** Item 40 (GDPR endpoints — also coordinate with vendor's data-deletion API to delete prompts from training-eligible logs); Item 41 (cookie consent); Item 38 (passkeys for enterprise/admin).

### DevOps

- Full Mandatory items 1-37, 49-53.
- Item 53 (out-of-band status page) — DOUBLY IMPORTANT: LLM vendor outage = your product outage; status page must communicate vendor degradation.

### SRE — cost-anomaly elevated

- Full Mandatory set 1-34, 47.
- **Item 12 (histograms for latency) — HIGHEST EMPHASIS for LLM:** time-to-first-token p95/p99 is the user-perceived metric; average masks long-tail.
- **Item 14 (business metrics + anomaly) — Mandatory:** LLM-cost-per-DAU, LLM-tokens-per-request, LLM-success-rate per vendor.
- **Item 39 (cost anomaly) — HIGHEST EMPHASIS, fires immediately:** LLM cost can spike 10x overnight. Cloud-cost anomaly insufficient; per-tenant LLM-vendor-cost alarm needed (V1 GAP).
- Item 35 (log sampling) — fires immediately: LLM products generate huge logs.
- Item 37 (continuous synthetic load) — DOUBLY IMPORTANT: synthetic LLM-call probe catches vendor degradation before users notice.
- V1 GAP (SRE-side): per-tenant LLM-cost SLO + budget burn alarm, per-vendor success-rate SLI, per-prompt-version drift detection, hallucination-rate metric.

### QA

- Full Mandatory set 1-28, 40.
- Item 23 (doc/example code blocks must run as tests) — DOUBLY IMPORTANT for AI: prompt examples in docs MUST run in CI to catch regression.
- Item 35 (synthetic monitors in production) — DOUBLY IMPORTANT: synthetic LLM-call probe detects vendor degradation.
- V1 GAP (QA-side): LLM evaluation harness (golden-set regression, LLM-as-judge, per-prompt-version A/B, hallucination detection, prompt-injection test suite).

## NUMERICAL CONTRACTS

| Concept | Canonical value |
|---|---|
| Idempotency-Key TTL | 24h |
| Idempotency-Key body-hash | SHA-256 |
| Liveness handler timeout | <2s |
| terminationGracePeriodSeconds | ≥30s |
| Webhook timestamp tolerance | 300s |
| Vuln-scan severity gate | BLOCK on HIGH+CRITICAL with fix |
| Secret rotation | 90 days (also LLM vendor API keys) |
| LLM call timeout (completion) | ~60s |
| LLM call timeout (long-context) | ~120s |

## ANTI-PATTERNS specific to AI wrapper

- `import OpenAI from 'openai'` outside the adapter → vendor lock-in; route everything through `LLMVendor` port.
- LLM JSON output consumed without Zod parse → prompt-injection-induced JSON malformation crashes downstream.
- LLM-generated SQL executed directly → "DROP TABLE users; --" via prompt injection.
- No body size limit on /chat → 1MB request × long-context model = $10+ per request.
- No AbortSignal propagation to LLM vendor → user closes tab, you keep paying for tokens.
- Per-IP rate limit only → one user with multiple IPs runs up your bill.
- No tenant isolation in RAG vector DB → user A's documents leak into user B's retrieved context.
- System prompt in same channel as user input → indirect prompt injection from RAG document overrides system prompt.
- `setTimeout` for retry on LLM 429 → use vendor's retry-after header + capped jitter.
- Synchronous LLM call inside HTTP request → 30s timeout at proxy; use 202 + status endpoint.
- No prompt-version registry → can't roll back a bad prompt change like code.
- No streaming → user waits 30s staring at spinner; UX is non-starter.
- Cloud-cost anomaly alone for LLM cost → vendor cost not in cloud bill; need per-vendor per-tenant tracking.
- Production PII in non-prod for LLM inference → vendor TOS violation + GDPR breach.

## OUTPUT FORMAT

### Section 1 — Items addressed

- `[domain.item N] [name]: [how, 10-25 words]`

### Section 2 — Items missing

- `[domain.item N] [name]: [minimum addition, 15-30 words]`

### Section 3 — V1 gap acknowledgment

List which of the 5 V1 gaps your project will encounter (LLM cost per tenant, RAG security, output safety filters, eval harness, prompt-version registry) and how you plan to address them in absence of a covering V1 item.

### Section 4 — Conditionals fired immediately for AI wrapper

security 49 (prompt injection — Mandatory not Conditional here), backend 32 (streaming Mandatory), backend 31 (long-running async), architect 30 (saga for agents), backend 28 (circuit breaker), sre 39 (cost anomaly).

### Section 5 — Top 5 highest-leverage items for AI wrapper

Profile baseline ranking: 1. prompt injection defense (security 49) → 2. streaming responses (backend 32) → 3. LLMVendor port (architect 25) → 4. per-vendor adapter (backend 19) → 5. body size + token budget (backend 23). Adjust if CONTEXT changes the ranking.

### Section 6 — Verdict

SHIP-AS-IS | REWORK-FOR-MVP | RESTART-PLAN — one sentence why.

END PROMPT

<!-- PROMPT profiles/ai-wrapper.md COMPLETE -->

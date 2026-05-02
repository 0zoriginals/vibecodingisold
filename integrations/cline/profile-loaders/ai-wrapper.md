# Profile Loader — AI Wrapper (LLM as Core Product or Central Feature)

> Prepend this file to your first Cline message when planning a product where one or more LLMs are the core value proposition. Cline filters the universal Mandatory set in `.clinerules` against this profile.

## CRITICAL — V1 scope warning

These five LLM-product-specific concerns have **NO covering item in any V1 role file**. Cline must explicitly flag them in its plan as known-unsafe defaults until V2 ai-wrapper.md role:

1. **LLM cost monitoring per user / per tenant** — token budgets, per-user spend caps, model-routing-by-cost, alert when cost-per-DAU exceeds business unit-economics. Currently approximated by sre Item 39 (cloud cost anomaly) but inadequate granularity.
2. **RAG indices security model** — embedding store access control, multi-tenant isolation in vector DB (Pinecone / Qdrant / pgvector), per-document ACL on retrieval, embedding-leakage from one tenant's documents into another tenant's prompt context.
3. **Output safety filters** — toxic / harmful / off-policy output detection, server-side filtering before client-side display, audit log of filter triggers.
4. **LLM evaluation harness** — golden-set regression tests, LLM-as-judge for output quality, per-prompt-version A/B test infrastructure.
5. **Prompt-version registry** — prompts as versioned artifacts, ADR-style change tracking for prompt changes, ability to roll back a prompt change like code.

Additional gaps: jailbreak / data-exfiltration prevention beyond input filtering, multi-agent orchestration safety, structured-output schema validation patterns specific to LLM JSON mode failures, fallback chain when primary LLM is rate-limited / down.

## Instruction to Cline

When planning this project: filter Mandatory items per the triggers below. Treat as a *delta* on top of `.clinerules`. Examples (Cursor, Perplexity, Notion AI, Granola, Glean, Cal.com Assistant, custom-GPT-style products, RAG QA products): web/mobile product where LLM is core value prop or central feature on user path.

Active roles: Architect/Backend/Security/SRE critical (especially around prompt injection, streaming, cost). Database/DevOps/QA standard.

## Mandatory deltas (what's specific to AI wrappers)

### Architecture — `LLMVendor` port + idempotency on expensive calls

- Vendor-agnostic adapter for LLM (extend Item 25 `Notifier` pattern to `LLMVendor`): KEYSTONE. Vendor lock-in to a single LLM is multi-quarter cost. {ref: architect.md Item 25 (extended)}
- Pure-core / impure-shell: LLM call goes through an injected `LLMVendor` port; tests use a deterministic stub. {ref: architect.md Item 7}
- Idempotency commitment: LLM calls are expensive; double-spend on retry is a real cost. {ref: architect.md Item 8}
- Multi-tenant model decided Day 1: user/tenant isolation also covers prompt-context isolation; cross-tenant prompt leakage is the #1 RAG failure mode. {ref: architect.md Item 3}
- Kill-switch / feature-flag commitment: per-prompt-version rollout, per-model rollout, per-tenant kill switch. {ref: architect.md Item 39}

### Backend — streaming + long-running async + token budgets

- Streaming responses (SSE / WebSocket): HIGHEST-EMPHASIS. LLM IS the response. SSE for unidirectional, WebSocket for bidirectional agent loops. Heartbeat + backpressure handling. {ref: backend.md Item 32}
- Long-running async pattern (202 + status endpoint): effectively-Mandatory. LLM inference past 30s should not block an HTTP connection. Image gen, video gen, multi-step agent flows. {ref: backend.md Item 31}
- Per-call timeout on every LLM/RAG outbound call: bare `fetch(url)` is forbidden. {ref: backend.md Item 3}
- Per-vendor adapter with explicit retry policy: OpenAI vs Anthropic vs Mistral have different rate-limit headers and retry semantics. {ref: backend.md Item 19}
- Body size limits per route: bound LLM-context inputs to prevent runaway-cost requests. {ref: backend.md Item 23}
- Circuit breaker on external dependencies: fires immediately for AI wrapper (multiple LLM vendors / RAG vendors). {ref: backend.md Item 28}
- Tenant-scoped cache keys: prompt-cache keyed by tenant prevents one tenant's prompt response from leaking to another. {ref: backend.md Item 39}
- Backpressure / load shedding: F&D — flips Mandatory once viral spike + LLM-cost-runaway risk emerges. {ref: backend.md Item 36}

### Database — same Postgres discipline (vector store = V1 gap)

- All Mandatory items 1-33 apply. LLM-product datastores still need every Postgres discipline: PgBouncer, RLS, partitioning for chat-message tables, hot-row avoidance for usage counters.
- Native partitioning + BRIN: chat message / completion-history tables grow forever; partition Day 1. {ref: database.md Item 27}
- V1 gap: vector store discipline (pgvector index strategy, IVF vs HNSW, recall tuning, dimension drift, multi-tenant isolation in vector DB). Flag explicitly.

### Security — prompt injection elevated to Mandatory

- Prompt injection / LLM input-output handling: HIGHEST-EMPHASIS security item. Conditional in template; flips to Mandatory immediately for this profile. Trigger fires unconditionally: any LLM on user input path. Includes:
  - Input filtering (no jailbreak prompts in user-supplied context that lands in system prompt)
  - Output validation (Zod-parse LLM output before any DB write or downstream tool call)
  - Tool-use sandboxing (LLM-generated function calls run in restricted scope)
  - Indirect prompt injection defense (untrusted documents in RAG context cannot override system prompt)
  - Audit log of filter triggers
  - {ref: security.md Item 49}
- Schema-based input validation: doubly-important — also Zod-validate LLM-generated JSON before any consumption. {ref: security.md Item 9}
- Test-data PII hygiene: doubly-important — production data must NEVER be in dev/staging because LLM vendor TOS typically prohibits sending production PII to non-prod inference endpoints. {ref: security.md Item 52}
- GDPR data export + deletion: includes deletion of user prompts from training-eligible logs at LLM vendor — coordinate with vendor's data-deletion API. {ref: security.md Item 40}
- BYOK (F&D): flips Mandatory for enterprise tenants requiring guarantees that prompts/context are encrypted with their key. {ref: security.md Item 45}

### DevOps — feature flags for prompt versions + secret manager for vendor keys

- Feature-flag rollout mechanics: per-prompt-version rollout, per-model rollout, per-tenant kill switch. {ref: devops.md Item 49}
- DSN / connection-string hygiene: same risk for LLM vendor API keys (OpenAI, Anthropic) — never bake into image. {ref: devops.md Item 50}
- Out-of-band status page: doubly-important because LLM vendor outage = your product outage; status page must communicate vendor degradation. {ref: devops.md Item 53}

### SRE — histograms + cost anomaly + business metrics

- Histograms for latency, never averages: HIGHEST-EMPHASIS for LLM. Time-to-first-token p95/p99 is the user-perceived metric. Average masks the long tail. {ref: sre.md Item 12}
- Business metrics + anomaly detection: LLM-cost-per-DAU, LLM-tokens-per-request, LLM-success-rate per vendor — business metrics that catch outages technical SLOs miss. {ref: sre.md Item 14}
- Cost anomaly alerts on cloud spend: HIGHEST-EMPHASIS. LLM cost can spike 10x overnight from a viral feature or runaway loop. Cloud-cost anomaly alone is insufficient — need LLM-vendor-cost-per-tenant alarm. V1 gap, currently approximated. {ref: sre.md Item 39}
- Deterministic log sampling + tail-based trace sampling: fires immediately (LLM products generate huge logs). {ref: sre.md Items 35, 36}
- Continuous synthetic load on critical paths: doubly important — synthetic LLM-call probe catches LLM-vendor degradation before users notice. {ref: sre.md Item 37}
- V1 gap (SRE side): per-tenant LLM-cost SLO + budget burn alarm, per-vendor success-rate SLI, per-prompt-version drift detection, hallucination-rate metric (requires evaluation harness — qa V1 gap above). Flag explicitly.

### QA — doctest for prompt examples + PII hygiene

- Documentation and example code blocks must run as tests in CI: doubly important for AI products — prompt examples in docs MUST execute as part of CI to catch regression. {ref: qa.md Item 23}
- Test-data PII hygiene enforcement: doubly important — LLM vendor TOS forbids production data in non-prod inference; this gate prevents accidental exfiltration. {ref: qa.md Item 40}
- Backward-compat test for every public-API schema change: fires for AI products with API offering. {ref: qa.md Item 30}
- V1 gap: LLM-output evaluation harness (golden-set regression, LLM-as-judge, per-prompt-version A/B). Flag explicitly.

## Conditional items NOT triggered for this profile

- backend.md Item 30 (outbound webhooks) — typically does NOT fire for AI wrapper.
- security.md Item 35 (NoSQL injection) — only if document-store in stack.
- security.md Item 39 (license scanning) — only for proprietary distribution.

## Profile-specific emphasis

- **Prompt injection is the new SQL injection.** Untrusted user input (and untrusted RAG documents) flowing into a system-prompt context can override instructions. Defense in depth: input filtering + output validation (Zod-parse before any tool call) + tool-use sandboxing + indirect-prompt-injection defense + audit log of triggers. Treat any LLM call where user input lands in the prompt as a SQL-injection-class vulnerability.
- **Vendor lock-in is multi-quarter pain.** OpenAI / Anthropic / Mistral / open-weights all have different APIs, rate limits, pricing, and prompt formats. The `LLMVendor` port abstraction (architect Item 25 extended) lets you swap or fall back. Without it, every vendor change is a partial rewrite.
- **Cost is the operational killer.** A runaway loop, a viral feature, or an attack that triggers expensive completions can 10x your bill overnight. Per-tenant token budgets, per-user spend caps, per-model routing-by-cost — all V1 gaps that you must implement explicitly. Cloud-cost anomaly alerts (sre Item 39) catch the symptom but not in time.
- **Streaming is the response.** SSE for unidirectional chat, WebSocket for bidirectional agent loops. The 30-second hold time of a non-streaming LLM call is a worse user experience than a 5-second streamed response with progress.
- **PII at rest in the LLM vendor logs is a GDPR risk.** OpenAI / Anthropic / etc. retain prompts for limited time; coordinate deletion endpoints with vendor's data-deletion API. Never send production PII to non-prod inference (TOS violation in most cases).
- **Highest-leverage items:** security Item 49 (prompt injection) -> backend Item 32 (streaming) -> sre Item 39 (cost anomaly with LLM-specific gap flagged) -> architect Item 25 extended (LLMVendor port) -> sre Item 12 (histograms for time-to-first-token).

<!-- CLINE ai-wrapper.md COMPLETE -->

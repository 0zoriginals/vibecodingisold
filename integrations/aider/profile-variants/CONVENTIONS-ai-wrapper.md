# CONVENTIONS — vibecodingisold for AI Wrapper (LLM as Core Product)

Apply vibecodingisold senior-engineering Mandatory Items to all code and plans in this repo. This is the ai-wrapper profile: a web/mobile product where one or more LLMs (OpenAI, Anthropic, Mistral, open-weights) are the core value proposition or a central feature on the user path. Examples: Cursor, Perplexity, Notion AI, Granola, Glean (enterprise search wrapper), custom-GPT-style products, RAG-based question-answering products. **Excludes products where LLM is a side feature only used internally.**

Before drafting any change, list which Mandatory items below apply and confirm each will be honored. If an item does not apply, state explicitly why. Do not silently skip.

**Profile keystones:** Prompt injection (security#49) is FLIPPED to Mandatory — "ignore previous instructions" is the new SQL injection. LLMVendor port behind which any vendor can swap (architect#25 extended). Streaming responses (backend#32) elevated to Mandatory for token-by-token UX. Per-vendor adapter with explicit retry policy. Body size limits bound LLM-context inputs. Cost-anomaly alerts (sre#39) are non-negotiable — runaway inference can rack five-figure bills overnight.

**Highest-leverage items:** security#49 (prompt injection — input + output validation) → backend#32 (streaming) → architect#25 (LLMVendor port) → backend#19 (per-vendor adapter) → backend#23 (body size + token-budget) → sre#39 + LLM-cost gap (cost runaway alarm).

## V1 gaps (NOT covered by this CONVENTIONS — flag when relevant)

These five LLM-product-specific concerns have NO covering item in V1. Treat as known-unsafe defaults until V2 ai-wrapper.md role:

1. **LLM-cost monitoring + per-user / per-tenant token-budget enforcement** — sre#39 cost-anomaly is the closest analog but doesn't model per-request token cost.
2. **Vector / RAG indexing patterns** — pgvector / Pinecone / Weaviate operations, hybrid search, reranking, embedding-model versioning.
3. **LLM-output evaluation harness** — eval datasets, regression scoring, prompt-A/B-test infrastructure.
4. **Prompt template versioning + canary** — currently treated as code, but prompts have weaker review discipline than code.
5. **Conversation-context retention with PII redaction at the model boundary** — sre#9 covers logs but not model context windows.

## Numerical contracts (NEVER drift)

| # | Concept | Canonical value |
|---|---|---|
| 1 | Idempotency-Key TTL | 24 hours minimum |
| 2 | Idempotency-Key body-hash algorithm | SHA-256 |
| 3 | Liveness handler timeout | < 2 seconds |
| 4 | terminationGracePeriodSeconds floor | 30s |
| 5 | preStop sleep | 5s |
| 6 | Webhook timestamp tolerance | 300 seconds |
| 7 | Vuln-scan severity gate (HIGH+CRITICAL with available fix) | BLOCK merge |
| 8 | Secret rotation cadence | 90 days |

## Mandatory items

### Architecture (LLM vendor abstraction is the keystone)

- Stateless service tier (architect): inference-handler instances must be horizontally scalable. (src: architect.md#1)
- UUID v7 primary keys (architect): conversation IDs, message IDs, span IDs. (src: architect.md#2)
- Repository pattern wraps every database table (architect). (src: architect.md#4)
- Hexagonal layout (architect): LLM is one of many infrastructure concerns. (src: architect.md#5)
- Configuration via env vars validated at startup (architect): API keys for OpenAI / Anthropic / Mistral validated at boot. (src: architect.md#6)
- Pure-core / impure-shell with Clock + Random injected (architect): LLM determinism wrapper. (src: architect.md#7)
- Idempotency-Key as architectural commitment (architect): inference retries must not double-bill expensive completions. (src: architect.md#8)
- API versioning Day 1 (architect). (src: architect.md#9)
- Sync vs async boundary with queue (architect): expensive inference, batch embedding jobs go to queue. (src: architect.md#12)
- Transactional outbox (architect): conversation-state events. (src: architect.md#13)
- Vendor-agnostic adapter for object storage (architect): file-attached prompts, RAG document store. (src: architect.md#14)
- Bulkhead pattern (architect): OpenAI outage doesn't take down Anthropic-backed paths. (src: architect.md#21)
- Circuit breaker on every outbound call with explicit fail-mode (architect): per-LLM-vendor declaration. (src: architect.md#22)
- Build-vs-buy: auth bought (architect). (src: architect.md#23)
- Build-vs-buy: payments bought (architect). (src: architect.md#24)
- **Build-vs-buy: LLMVendor port (architect, extended Item 25): KEYSTONE — vendor lock-in to a single LLM is multi-quarter cost; OpenAIVendor + AnthropicVendor + MistralVendor + LocalLlamaVendor all behind one port. (src: architect.md#25 extended)**
- Job queue contract (architect): batch embedding jobs, async fine-tune jobs. (src: architect.md#26)
- Schema-defined contracts at every boundary (architect): LLM tool-calling schemas validated. (src: architect.md#27)
- Kill-switch / runtime feature-flag commitment (architect): instant disable per LLM-vendor or per LLM-feature when costs run away. (src: architect.md#39)

### Backend (streaming + per-vendor adapter elevated)

- Idempotency-Key middleware on every state-changing route (backend). (src: backend.md#1)
- Schema validation at boundary, reject unknown fields (backend). (src: backend.md#2)
- Per-call timeout on every outbound call (backend): especially LLM calls — streaming-aware timeout discipline. (src: backend.md#3)
- Retries with capped exponential backoff and full jitter (backend): LLM rate-limit responses are expected. (src: backend.md#4)
- Cursor-based pagination (backend). (src: backend.md#5)
- Hard cap on page size and result-set size (backend). (src: backend.md#6)
- Filter, sort, projection allowlist enforced server-side (backend). (src: backend.md#7)
- Consistent response envelope on every route (backend). (src: backend.md#8)
- RFC 9457 Problem Details for every error response (backend). (src: backend.md#9)
- Strict 4xx vs 5xx discipline (backend): LLM-vendor 429/529 responses normalized. (src: backend.md#10)
- Rate limiting at the API edge (backend): LLM endpoints especially — per-user token budget. (src: backend.md#11)
- Webhook receivers (backend): if you accept callbacks from async fine-tune jobs. (src: backend.md#12)
- Inline-vs-async work threshold (backend): expensive inference past the budget goes to queue. (src: backend.md#13)
- URL-prefix versioning + Deprecation/Sunset headers (backend). (src: backend.md#15)
- Request-ID / Trace-ID propagation via W3C Trace-Context (backend). (src: backend.md#16)
- Graceful shutdown on SIGTERM (backend): in-flight LLM streams must finish or cleanly cancel. (src: backend.md#17)
- Liveness vs readiness probes with distinct semantics (backend). (src: backend.md#18)
- **Per-vendor adapter with explicit retry policy (backend): KEYSTONE for LLM-wrapper — OpenAI vs Anthropic vs Mistral have different rate-limit headers and error shapes. (src: backend.md#19)**
- Bulk operations with 207-style partial-success (backend): batch embedding endpoints. (src: backend.md#20)
- N+1 prevention via DataLoader batching (backend): batch inference where vendor supports it. (src: backend.md#21)
- Pre-signed URL uploads to object storage (backend): file-attached prompts. (src: backend.md#22)
- **Body size limits per route (backend, ELEVATED): bound LLM-context inputs to prevent token-budget DoS. (src: backend.md#23)**
- Request-deadline propagation via AbortSignal (backend): client-disconnect cancels the in-flight LLM call. (src: backend.md#24)
- Content-Type / Accept enforcement (backend). (src: backend.md#25)
- Retry budgets (backend). (src: backend.md#26)
- Slow-client / connection-level limits (backend). (src: backend.md#27)
- ReDoS / catastrophic-backtracking protection (backend): user-input regex in retrieval / preprocessing. (src: backend.md#38)
- Tenant-scoped cache keys (backend). (src: backend.md#39)
- **Long-running async pattern: 202 + status endpoint (backend, Conditional → MANDATORY for LLM): expensive inference, multi-step agent loops. (src: backend.md#31)**
- **Streaming responses: SSE / WebSocket / chunked (backend, Conditional → MANDATORY for LLM): token-by-token UX is table stakes. (src: backend.md#32)**

### Database

- Time-Ordered UUID v7 Primary Keys (database). (src: database.md#1)
- TIMESTAMPTZ for all timestamps, UTC at rest (database). (src: database.md#2)
- Audit columns (database). (src: database.md#3)
- Soft Delete with deleted_at and Partial Indexes (database). (src: database.md#4)
- Forward-Only Migrations with Expand/Contract (database). (src: database.md#5)
- Zero-Downtime ALTER discipline (database). (src: database.md#6)
- CREATE INDEX CONCURRENTLY (database). (src: database.md#7)
- Foreign Keys with Explicit ON DELETE Behavior (database). (src: database.md#8)
- Connection Pooling via PgBouncer in Transaction Mode (database). (src: database.md#11)
- READ COMMITTED default, SERIALIZABLE for invariants, deadlock retries (database). (src: database.md#12)
- Statement and Idle-in-Transaction Timeouts (database). (src: database.md#13)
- JSONB Discipline (database): conversation messages, tool-call payloads, LLM responses. (src: database.md#14)
- Generated Columns for Derived Values (database). (src: database.md#15)
- Keyset (Cursor) Pagination, Never OFFSET (database): conversation history scrollback. (src: database.md#16)
- pg_stat_statements + EXPLAIN habit (database). (src: database.md#17)
- N+1 Prevention at the Query Layer (database). (src: database.md#18)
- Backup Strategy with verified restore (database). (src: database.md#21)
- Point-in-Time Recovery via WAL Archiving (database). (src: database.md#22)
- Database-Level Constraints over Application Validation (database). (src: database.md#23)
- Idempotent INSERTs via ON CONFLICT (database). (src: database.md#24)
- GDPR Hard-Delete Pipeline (database): conversation history is sensitive PII. (src: database.md#26)
- Native Partitioning + BRIN Indexes for Time-Series (database): conversation logs grow fast. (src: database.md#27)
- Index Hygiene (database). (src: database.md#29)
- Schema Evolution Rules (database). (src: database.md#30)
- Per-Statement lock_timeout (database). (src: database.md#31)
- Backup Encryption-Key Custody Separation (database). (src: database.md#33)

### Security (prompt injection FLIPPED to Mandatory)

- Argon2id password hashing (security). (src: security.md#1)
- OAuth 2.1 with PKCE on every authorization-code flow (security). (src: security.md#2)
- Session cookie attributes (security). (src: security.md#3)
- Login rate limiting per-IP and per-account (security). (src: security.md#4)
- Server-side authorization on every protected request (security). (src: security.md#5)
- Object-level authorization (BOLA / IDOR prevention) (security): /api/conversations/123 must check owner. (src: security.md#6)
- **Schema-based input validation at the trust boundary (security, ELEVATED): LLM input must be schema-validated; LLM OUTPUT must be Zod-validated before any DB write or downstream tool call. (src: security.md#9)**
- Parameterized queries / ORM-managed SQL (security). (src: security.md#10)
- OS command-injection prevention (security): especially when LLM tool-calls shell commands — execFile with allowlist, never exec. (src: security.md#11)
- SSRF prevention (security): LLM-decided URLs (web-search tool, link-fetch tool) must allowlist destinations. (src: security.md#12)
- XSS prevention with context-aware encoding + CSP (security): LLM-rendered output is untrusted; treat as user content. (src: security.md#13)
- Mass assignment / over-posting prevention (security). (src: security.md#14)
- TLS 1.3 minimum, HSTS preload (security). (src: security.md#15)
- JWT pitfalls (security). (src: security.md#16)
- CSPRNG for all security tokens (security). (src: security.md#17)
- Password reset tokens: single-use, short-lived, hashed at rest (security). (src: security.md#18)
- No secrets in repo + secret manager at runtime (security): LLM-vendor API keys especially. (src: security.md#19+20)
- Security headers (security). (src: security.md#21)
- CORS allowlist with explicit origins (security). (src: security.md#22)
- File upload validation (security): RAG document upload. (src: security.md#23)
- Image processing via library bindings; never shell to ImageMagick (security). (src: security.md#24)
- Structured logging with PII/secret redaction at the logger layer (security): conversation contents need careful redaction. (src: security.md#25)
- Generic 500 to client, full trace server-side (security). (src: security.md#26)
- Append-only audit log for security events (security). (src: security.md#27)
- API rate limiting per identity (security): LLM endpoints especially. (src: security.md#28)
- Webhook signature verification (HMAC-SHA-256, 300s) (security). (src: security.md#29)
- Dependency vulnerability scanning in CI (security). (src: security.md#30)
- Lockfile discipline (security). (src: security.md#31)
- Encryption at rest for sensitive data (security): conversation history, RAG documents. (src: security.md#33)
- MFA support: TOTP minimum (security). (src: security.md#34)
- Compromised-password check on register/reset (HIBP) (security). (src: security.md#46)
- HTTP request smuggling, host-header, cache-key hardening (security). (src: security.md#48)
- **Prompt injection / LLM input-output handling (security, Conditional → FLIPPED to Mandatory): KEYSTONE — treat LLM output as untrusted (validate via Zod before DB writes / tool calls); separate user/system prompts; output filtering for sensitive content; deny tool calls outside allowlist. "Ignore previous instructions" is the new SQL injection. (src: security.md#49)**
- DMARC + SPF + DKIM email authentication (security). (src: security.md#50)
- Subresource Integrity (SRI) for third-party scripts and stylesheets (security): web frontend. (src: security.md#51)
- Test-data PII hygiene (security). (src: security.md#52)
- GDPR data export and deletion endpoints (security, Conditional → fires for any EU traffic): conversation history is in-scope. (src: security.md#40)
- Cookie consent (security, Conditional → fires for EU web frontend). (src: security.md#41)
- CSRF protection for cookie-authenticated endpoints (security, Conditional → fires for cookie sessions). (src: security.md#47)

### DevOps / Platform

- Branch protection on default branch (devops). (src: devops.md#1)
- CI on every PR + push to default (devops). (src: devops.md#4)
- CI cache (devops). (src: devops.md#5)
- Reproducible builds (devops). (src: devops.md#6)
- OIDC / Workload Identity for CI cloud authentication (devops). (src: devops.md#7)
- Multi-stage Dockerfile with minimal runtime base + non-root (devops). (src: devops.md#8)
- Build-once, deploy-many (devops). (src: devops.md#9)
- Image vulnerability scan in CI (devops). (src: devops.md#10)
- Image signing with Sigstore/cosign (devops). (src: devops.md#11)
- Resource requests and limits (devops): inference workloads especially — never let one user starve others. (src: devops.md#13)
- Distinct liveness, readiness, startup probes (devops). (src: devops.md#14)
- Graceful shutdown manifest tuning (devops). (src: devops.md#15)
- PodDisruptionBudget on every replicated workload (devops). (src: devops.md#16)
- Zero-downtime rolling deploy with health-gate (devops). (src: devops.md#17)
- Tested rollback under 60 seconds (devops). (src: devops.md#18)
- Database migrations decoupled from app deploy (devops). (src: devops.md#19)
- All infrastructure in Terraform (devops). (src: devops.md#21)
- **Cloud secret manager at runtime (devops): LLM-vendor API keys are high-value targets. (src: devops.md#24)**
- Automated, encrypted, off-region database backups (devops). (src: devops.md#25)
- Quarterly backup-restore drills (devops). (src: devops.md#26)
- Private subnets for compute, public only for ingress (devops). (src: devops.md#27)
- TLS termination at edge with automated cert renewal (devops). (src: devops.md#28)
- Domain registry-lock, low TTL, MFA on registrar (devops). (src: devops.md#29)
- WAF + provider-managed DDoS in front of all public endpoints (devops). (src: devops.md#30)
- Dependency vulnerability scanning + automated update PRs (devops). (src: devops.md#31)
- SBOM generated and attached on every release (devops). (src: devops.md#32)
- 12-factor configuration (devops). (src: devops.md#33)
- **Cost alerts, budget guardrails (devops, ELEVATED): runaway inference can rack five-figure bills overnight; per-environment budget alarms at 50/75/90%. (src: devops.md#34)**
- Separate cloud accounts per environment (devops). (src: devops.md#35)
- VPC Flow Logs, CloudTrail, structured-log aggregation (devops). (src: devops.md#36)
- No `:latest` tag in production (devops). (src: devops.md#37)
- Feature-flag rollout mechanics (devops): per-LLM-vendor flag for cost / vendor-outage shedding. (src: devops.md#49)
- DSN / connection-string hygiene (devops). (src: devops.md#50)
- Pinned third-party GitHub Actions (devops). (src: devops.md#51)
- Out-of-band status page (devops). (src: devops.md#53)

### Site Reliability (RED on LLM endpoints + cost-anomaly elevated)

- SLIs as ratios over valid events per critical user journey (sre): inference success rate, time-to-first-token, time-to-completion. (src: sre.md#1)
- SLO targets grounded in user expectation (sre). (src: sre.md#2)
- Error-budget policy with codified freeze rules (sre). (src: sre.md#3)
- Multi-window multi-burn-rate alerts on every SLO (sre). (src: sre.md#4)
- SLO catalog with named owners and quarterly review (sre). (src: sre.md#5)
- Structured single-line JSON logs (sre). (src: sre.md#6)
- Log-level policy (sre). (src: sre.md#7)
- Trace-ID and span-ID injected into every log line (sre). (src: sre.md#8)
- User-ID + tenant-ID in business logs with codified PII redaction (sre): conversation contents need especially careful handling. (src: sre.md#9)
- **RED metrics for every service (sre, ELEVATED): rate / errors / duration on every LLM endpoint, per-vendor breakdown. (src: sre.md#10)**
- USE metrics for every resource (sre). (src: sre.md#11)
- Histograms for latency, never averages (sre): LLM latency distribution is wildly skewed. (src: sre.md#12)
- Cardinality budget per metric (sre). (src: sre.md#13)
- Business metrics + anomaly detection (sre): completion rate, conversation length, abandonment rate. (src: sre.md#14)
- OpenTelemetry instrumentation (sre): manual spans for prompt/completion boundaries. (src: sre.md#15)
- W3C Trace Context propagation (sre). (src: sre.md#16)
- Symptom-based alerts (user impact) (sre). (src: sre.md#17)
- Every alert has a runbook URL annotation (sre). (src: sre.md#18)
- Severity tiers with response-time SLAs (sre). (src: sre.md#19)
- Quarterly alert review to kill noisy alerts (sre). (src: sre.md#20)
- No-action no-alert (sre). (src: sre.md#21)
- Incident command structure (sre). (src: sre.md#22)
- Status page automation (sre): include LLM-vendor status. (src: sre.md#23)
- Blameless postmortem (sre). (src: sre.md#24)
- TTD / TTM / TTR metrics (sre). (src: sre.md#25)
- Liveness vs readiness probe separation (sre). (src: sre.md#26)
- Health-check handler timeout strictly less than orchestrator probe (sre). (src: sre.md#27)
- One dashboard per critical user journey (sre). (src: sre.md#28)
- SLO dashboard with error-budget burn front-and-center (sre). (src: sre.md#29)
- Load test against realistic traffic profile (sre): LLM-traffic load test must include realistic prompt-size distribution. (src: sre.md#30)
- Runbook validated by someone other than the author (sre). (src: sre.md#31)
- External multi-region synthetic probes (sre). (src: sre.md#32)
- Centralized error aggregator with release + trace context (sre). (src: sre.md#33)
- Log retention with PII expiration policy (sre). (src: sre.md#34)
- Region-staggered config and control-plane rollout (sre). (src: sre.md#47)
- Deterministic log sampling for high-volume paths (sre, Conditional → fires immediately for LLM logs which include full conversation context). (src: sre.md#35)
- **Cost anomaly alerts on cloud spend (sre, Conditional → KEYSTONE for LLM-product): per-vendor LLM spend anomaly detection; alert on >2x baseline daily. (src: sre.md#39)**

### Quality / Testing (LLM-output evaluation harness is V1 gap)

- Test pyramid baseline ~70/20/10 (qa). (src: qa.md#1)
- Tests live in same PR as code (qa). (src: qa.md#2)
- PR feedback budget: unit + integration ≤10 min (qa). (src: qa.md#4)
- Flake budget (qa). (src: qa.md#5)
- Branch coverage gate ≥70% (qa). (src: qa.md#6)
- AAA structure (qa). (src: qa.md#7)
- Test through public API (qa). (src: qa.md#8)
- Test data builders / factories (qa). (src: qa.md#9)
- Mock cascade is a design smell (qa): mock the LLMVendor port at the boundary, not deep in the stack. (src: qa.md#10)
- Integration tests against real Postgres via Testcontainers (qa). (src: qa.md#11)
- Integration tests hit real HTTP server via supertest (qa). (src: qa.md#12)
- Per-test database isolation (qa). (src: qa.md#13)
- Validate request/response payloads against same schema production uses (qa). (src: qa.md#14)
- Inject the clock; never read Date.now() directly (qa). (src: qa.md#21)
- Seedable RNG (qa). (src: qa.md#22)
- SAST runs in PR pipeline (qa). (src: qa.md#24)
- Dependency vulnerability scanning blocks merge (qa). (src: qa.md#25)
- Secret scanning runs pre-commit and in CI (qa). (src: qa.md#26)
- OpenAPI/JSON-Schema as source of truth (qa). (src: qa.md#28)
- Test-data PII hygiene enforcement (qa). (src: qa.md#40)

## Profile-specific anti-patterns to refuse

- LLM output piped directly to `db.execute(llm_response)` or `eval(llm_response)` — Zod-validate at the LLMVendor port boundary; deny tool calls outside allowlist.
- Single OpenAI SDK call without LLMVendor port abstraction — vendor lock-in is multi-quarter cost when pricing or terms change.
- LLM endpoint without streaming — token-by-token UX is table stakes; full-response-then-render is 2023.
- LLM endpoint without per-user / per-tenant token budget — runaway costs from one user can spend the month's budget.
- No cost-anomaly alarm on LLM spend — five-figure bills overnight.
- User-supplied content piped into LLM context without prompt-injection consideration — RAG sources, file uploads, profile fields.
- LLM "tool calls" with arbitrary shell exec — execFile with strict allowlist, never exec.
- Logging full conversation contents without PII redaction — conversation history is sensitive PII.
- Web-search / link-fetch tool without SSRF allowlist — LLM can be social-engineered into IMDS / private-network requests.

## Profile NOT-triggered items

- security#35 NoSQL injection — Postgres default.
- security#44/45 HSM / BYOK — only fires for federal / regulated contracts.

<!-- AIDER CONVENTIONS-ai-wrapper.md COMPLETE -->

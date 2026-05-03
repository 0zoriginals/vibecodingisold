---
type: cross-reference-index
generated_at: 2026-05-02
generated_by: synthesis-subagent
items_indexed: 314
roles: 7
topic_clusters: 28
postmortem_threads: 16
numerical_contracts: 8
---

# Cross-References — Item Dependencies and Relations

> Navigation index for the 314 items across 7 role files. Use this when you've identified a topic
> (e.g., "idempotency", "tenant isolation", "rollback") and want to walk the full chain of items
> across roles instead of reading any one role end-to-end.

---

## By topic cluster

### 1. Idempotency

- architect.md Item 8 (commitment + key format + TTL contract)
- backend.md Item 1 (middleware implementation + storage path)
- backend.md Item 12 (idempotent webhook receiver pattern)
- backend.md Item 14 (optimistic locking — collision detection at the row level)
- backend.md Item 26 (retry budgets — bounds the duplicate flood at the source)
- backend.md Item 29 (distributed locks with fencing tokens — singleton-job idempotency)
- security.md Item 29 (HMAC verification preceding the idempotency check on inbound webhooks)
- database.md Item 24 (idempotent INSERTs via `ON CONFLICT` + unique constraints)

### 2. Multi-tenancy and tenant isolation

- architect.md Item 3 (decision Day 1 — shared schema + `tenant_id` + RLS as default)
- architect.md Item 19 (region-aware data model — every tenant row carries `region_id`)
- architect.md Item 31 (sharding strategy when one tenant exceeds 10% of any hot table)
- architect.md Item 37 (per-tenant DB isolation — Flag-and-Defer)
- database.md Item 9 (row-level `tenant_id` Day 1)
- database.md Item 10 (RLS policies — canonical owner per conflict B1)
- database.md Item 19 (shard key chosen Day 1)
- database.md Item C1 (separate-DB-per-tenant — Conditional)
- security.md Item 8 (defense in depth: RLS *and* scoped query helper for Postgres)
- backend.md Item 37 (per-tenant bulkhead — concurrency isolation)
- backend.md Item 39 (tenant-scoped cache keys — no cross-tenant cache leakage)

### 3. Webhooks (inbound and outbound)

- backend.md Item 12 (inbound receiver: HMAC verify + replay window + idempotent processing + fast 2xx)
- backend.md Item 30 (outbound delivery system — retries, signing, DLQ)
- security.md Item 29 (HMAC-SHA-256 signature crypto, timestamp tolerance 300s, constant-time compare)
- security.md Item 19/20 (webhook signing-secret rotation — 90 days, dual-validation grace period)
- architect.md Item 25 (`Notifier` port abstracts inbound/outbound webhook destinations)

### 4. Authentication and session

- security.md Item 1 (Argon2id with ASVS V2.4 parameters)
- security.md Item 2 (OAuth 2.1 + PKCE on every auth-code flow)
- security.md Item 3 (HttpOnly + Secure + SameSite cookie attributes)
- security.md Item 4 (login rate limiting per-IP and per-account, non-DoS lockout)
- security.md Item 16 (JWT pitfalls — alg allowlist, aud/iss enforcement)
- security.md Item 17 (CSPRNG for tokens)
- security.md Item 18 (password reset tokens: single-use, short-lived, hashed at rest)
- security.md Item 34 (MFA support — TOTP minimum, recovery codes, step-up for admin)
- security.md Item 38 (WebAuthn / passkeys for high-value accounts)
- security.md Item 46 (HIBP compromised-password check on register/reset)
- security.md Item 47 (CSRF protection for cookie-authenticated endpoints)
- architect.md Item 23 (build-vs-buy: authentication is bought, wrapped behind `Identity` port)

### 5. Authorization (BOLA / function-level / multi-tenant)

- security.md Item 5 (server-side authorization on every protected request)
- security.md Item 6 (object-level authorization — BOLA / IDOR prevention)
- security.md Item 7 (function-level authorization at the route layer)
- security.md Item 8 (multi-tenant isolation server-side)
- backend.md Item 7 (filter/sort/projection allowlist enforced server-side)
- backend.md Item 14 (mass-assignment / over-posting prevention via field allowlist) — also security.md Item 14

### 6. Input validation and injection

- security.md Item 9 (Zod schema validation at the trust boundary)
- security.md Item 10 (parameterized queries / ORM-managed SQL — no string interpolation)
- security.md Item 11 (OS command injection prevention — `execFile`, never `exec`, array args)
- security.md Item 12 (SSRF — deny private IPs, IMDSv2, allowlist, redirect re-validation)
- security.md Item 13 (XSS — context-aware encoding + CSP)
- security.md Item 14 (mass assignment / over-posting)
- security.md Item 23 (file upload validation — magic-byte sniffing, size limit, isolated storage)
- security.md Item 24 (image processing via library bindings — never shell to ImageMagick)
- security.md Item 35 (NoSQL injection sanitization for MongoDB-style operators)
- security.md Item 36 (XXE hardening when parsing XML)
- security.md Item 48 (HTTP request smuggling, host-header, cache-key hardening)
- backend.md Item 2 (schema validation at boundary, reject unknown fields)
- backend.md Item 38 (ReDoS / catastrophic-backtracking protection on user-input regex)

### 7. Rate limiting and load shedding

- backend.md Item 11 (rate limiting at the API edge — token bucket + standard headers)
- security.md Item 4 (login rate limiting — per-IP and per-account)
- security.md Item 28 (API rate limiting per identity)
- backend.md Item 26 (retry budgets — cap concurrent retries per dependency)
- backend.md Item 27 (slow-client / connection-level limits)
- backend.md Item 36 (backpressure / load shedding at admission)
- devops.md Item 30 (WAF + provider-managed DDoS in front of all public endpoints)

### 8. Observability — logs, metrics, traces

- sre.md Item 6 (structured single-line JSON logs — no `console.log` strings)
- sre.md Item 7 (log-level policy with disciplined semantics)
- sre.md Item 8 (trace-ID and span-ID injected into every log line)
- sre.md Item 9 (tenant-ID + user-ID in business logs with PII redaction)
- sre.md Item 10 (RED metrics — Rate, Errors, Duration — for every service)
- sre.md Item 11 (USE metrics — Utilization, Saturation, Errors — for every resource)
- sre.md Item 12 (histograms for latency, never averages)
- sre.md Item 13 (cardinality budget per metric — no `user_id` as a label)
- sre.md Item 14 (business metrics + anomaly detection)
- sre.md Item 15 (OpenTelemetry instrumentation — auto + manual spans)
- sre.md Item 16 (W3C Trace Context propagation across HTTP and queue boundaries)
- sre.md Item 33 (centralized error aggregator with release + trace context)
- sre.md Item 34 (log retention with PII expiration policy)
- sre.md Item 35 (deterministic log sampling for high-volume paths)
- sre.md Item 36 (tail-based trace sampling with error-priority retention)
- sre.md Item 46 (observability stack independence from observed system)
- backend.md Item 16 (Request-ID / Trace-ID propagation — W3C Trace-Context)

### 9. SLI / SLO / error budget

- sre.md Item 1 (SLIs as ratios over valid events per critical user journey)
- sre.md Item 2 (SLO targets grounded in user expectation)
- sre.md Item 3 (error-budget policy with codified freeze rules)
- sre.md Item 4 (multi-window multi-burn-rate alerts on every SLO)
- sre.md Item 5 (SLO catalog with named owners and quarterly review cadence)
- sre.md Item 29 (SLO dashboard with error-budget burn front and centre)

### 10. Alerting and incident response

- sre.md Item 17 (symptom-based alerts — user impact, not CPU/memory)
- sre.md Item 18 (every alert has a runbook URL annotation)
- sre.md Item 19 (severity tiers with response-time SLAs)
- sre.md Item 20 (quarterly alert review — kill noisy alerts)
- sre.md Item 21 (no-action no-alert — informational signals on dashboards)
- sre.md Item 22 (incident command structure — IC / Comms / Ops roles)
- sre.md Item 23 (status page automation tied to alert state)
- sre.md Item 24 (blameless postmortem with action-item tracker)
- sre.md Item 25 (TTD / TTM / TTR metrics per incident)
- sre.md Item 31 (runbook validated by someone other than the author)
- sre.md Item 33 (centralized error aggregator)
- sre.md Item 44 (pager rotation infrastructure beyond solo founder)
- sre.md Item 45 (documented on-call compensation policy)

### 11. Probes (liveness / readiness / startup)

- sre.md Item 26 (canonical contract — semantic distinction between liveness and readiness)
- sre.md Item 27 (handler timeout strictly less than orchestrator probe timeout)
- backend.md Item 18 (handler shape — what each endpoint checks)
- devops.md Item 14 (manifest tuning — timeoutSeconds, periodSeconds, failureThreshold)

### 12. Graceful shutdown

- backend.md Item 17 (handler — SIGTERM listener, in-flight drain, connection close)
- devops.md Item 15 (manifest — terminationGracePeriodSeconds, preStop hook; floor 30s = app.shutdownTimeout 20s + 10s)

### 13. Deployment, rollout, rollback

- devops.md Item 17 (zero-downtime rolling deploy with health-gate)
- devops.md Item 18 (tested rollback under 60 seconds — artefact swap, not commit revert)
- devops.md Item 19 (database migrations decoupled from app deploy — expand/contract)
- devops.md Item 37 (no `:latest` tag in production — pin by digest)
- devops.md Item 38 (pod anti-affinity / topology-spread for replicated workloads)
- devops.md Item 39 (canary releases with automated rollback signal — Conditional)
- devops.md Item 47 (GitOps via ArgoCD or Flux — Flag-and-Defer)
- devops.md Item 48 (progressive delivery platform — Flag-and-Defer)
- devops.md Item 49 (feature-flag rollout mechanics — % bucketing, tenant overrides, instant kill, expiry CI gate)
- architect.md Item 39 (kill-switch / runtime feature-flag commitment — Knight Capital lesson)
- sre.md Item 47 (region-staggered config and control-plane rollout — Datadog 2023 lesson)
- qa.md Item 39 (rollback drill — cross-reference to devops Item 18 and sre Item 38)

### 14. Backups and disaster recovery

- devops.md Item 25 (automated, encrypted, off-region backups with documented RPO/RTO)
- devops.md Item 26 (quarterly backup-restore drills with documented procedure)
- devops.md Item 43 (off-cloud backup copy — separate provider or off-network archive)
- database.md Item 21 (backup strategy — frequency, encryption, verified restore)
- database.md Item 22 (point-in-time recovery via WAL archiving with RPO targets)
- database.md Item 33 (backup encryption-key custody separation — cross-account / cross-KMS, ransomware-survivable)
- sre.md Item 38 (quarterly DR drill against actual backup restore)

### 15. Schema migrations

- architect.md Item 5 (forward-only expand/contract — pure-core / impure-shell context)
- database.md Item 5 (forward-only migrations with expand/contract)
- database.md Item 6 (zero-downtime ALTER — forbidden patterns and replacements)
- database.md Item 7 (CREATE INDEX CONCURRENTLY for all production indexes)
- database.md Item 30 (schema evolution rules — deprecation window, dual-write, versioned compatibility)
- database.md Item 31 (per-statement `lock_timeout` and migration-tool lock discipline — GitHub 2018 lesson)
- devops.md Item 19 (migrations decoupled from app deploy)

### 16. Postgres operational discipline

- database.md Item 11 (PgBouncer in transaction mode for connection pooling)
- database.md Item 12 (READ COMMITTED default, SERIALIZABLE for invariants, deadlock retries)
- database.md Item 13 (statement and idle-in-transaction timeouts)
- database.md Item 17 (`pg_stat_statements` + `EXPLAIN (ANALYZE, BUFFERS)` habit)
- database.md Item 25 (hot-row avoidance — bucketed counters, append-only accumulators)
- database.md Item 27 (native partitioning + BRIN indexes for time-series / append-only)
- database.md Item 28 (materialized views with explicit refresh strategy)
- database.md Item 29 (index hygiene — detect unused, bloat, REINDEX CONCURRENTLY)
- database.md Item 32 (transaction-ID wraparound monitoring + pre-emptive vacuum-freeze)
- database.md Item C5 (autovacuum tuning — Conditional)
- database.md Item C6 (partitioning automation — Conditional)

### 17. Read replicas and consistency

- database.md Item 20 (read replicas with lag-aware routing + read-after-write sentinels)
- backend.md Item 40 (read-after-write consistency token — LSN-pinned reads on replica routing)
- architect.md Item 17 (read/write separation marker on every repository method Day 1)

### 18. Caching

- architect.md Item 18 (caching at repository boundary with explicit TTL + invalidation per entity)
- backend.md Item 33 (Cache-Control + ETag for read-heavy idempotent endpoints — Conditional)
- backend.md Item 39 (tenant-scoped cache keys — never cross-tenant leakage)

### 19. Async work, queues, sagas

- architect.md Item 12 (sync vs async boundary — every external side effect through a queue)
- architect.md Item 13 (transactional outbox — domain events written in same DB tx as state changes)
- architect.md Item 26 (job queue contract — durable, idempotent on `jobId`, observable, DLQ)
- architect.md Item 30 (workflow / saga engine for long-running multi-step transactions — Conditional)
- backend.md Item 13 (inline-vs-async work threshold — offload past request budget)
- backend.md Item 22 (pre-signed URL uploads to object storage — never proxy bytes)
- backend.md Item 31 (long-running async pattern — 202 + status endpoint — Conditional)
- backend.md Item 34 (transactional outbox + saga for cross-service consistency — Conditional)
- backend.md Item 35 (job priority queues — Conditional)

### 20. Pagination, list endpoints

- backend.md Item 5 (cursor-based pagination as default for any list endpoint)
- backend.md Item 6 (hard cap on page size and result-set size)
- backend.md Item 7 (filter, sort, projection allowlist enforced server-side)
- backend.md Item 21 (N+1 prevention via DataLoader batching or explicit eager-loading)
- database.md Item 16 (keyset / cursor pagination, never OFFSET)
- database.md Item 18 (N+1 prevention at the query layer)

### 21. API versioning and contracts

- architect.md Item 9 (URL-prefix versioning Day 1 + documented deprecation policy)
- architect.md Item 10 (backward-compat contract — only additive within version)
- architect.md Item 27 (schema-defined contracts at every boundary — Zod / OpenAPI / proto)
- backend.md Item 8 (consistent response envelope on every route)
- backend.md Item 9 (RFC 9457 Problem Details for every error response)
- backend.md Item 10 (4xx vs 5xx discipline)
- backend.md Item 15 (URL-prefix versioning + Deprecation/Sunset headers)
- qa.md Item 14 (validate request/response payloads against the same schema production uses)
- qa.md Item 28 (OpenAPI/JSON-Schema as source of truth — bidirectional conformance tests)
- qa.md Item 30 (backward-compatibility test for every public-API schema change)

### 22. Resilience patterns

- architect.md Item 21 (bulkhead per external dependency)
- architect.md Item 22 (circuit breaker on every outbound call to a network dependency)
- backend.md Item 3 (per-call timeout on every outbound call)
- backend.md Item 4 (retries with capped exponential backoff and full jitter)
- backend.md Item 19 (per-vendor adapter with explicit retry policy and error normalization)
- backend.md Item 24 (request-deadline propagation via AbortSignal)
- backend.md Item 28 (circuit breaker on external dependencies — Conditional)
- backend.md Item 36 (backpressure / load shedding — Flag-and-Defer)
- backend.md Item 37 (per-tenant bulkhead — Flag-and-Defer)

### 23. Secrets and credentials

- security.md Item 19 (no secrets in repo — gitleaks pre-commit + GitHub push protection)
- security.md Item 20 (secrets loaded from a secret manager at runtime, not from `.env`)
- devops.md Item 7 (OIDC / Workload Identity for CI cloud auth — no long-lived keys)
- devops.md Item 24 (cloud secret manager at runtime — never bake into images, env files, or CI logs)
- devops.md Item 50 (DSN / connection-string hygiene — Toyota 2023 lesson; build-time vs run-time secrets never conflated)
- qa.md Item 26 (secret scanning runs pre-commit and in CI)

### 24. Supply chain and dependencies

- devops.md Item 6 (reproducible builds — pinned versions, committed lockfiles, deterministic commands)
- devops.md Item 10 (image vulnerability scan in CI with severity-gated blocking)
- devops.md Item 11 (image signing with Sigstore/cosign — SolarWinds defense)
- devops.md Item 31 (dependency vulnerability scanning + automated update PRs — Renovate / Dependabot)
- devops.md Item 32 (SBOM generated and attached on every release)
- devops.md Item 45 (license scanning — Conditional)
- devops.md Item 51 (pinned third-party GitHub Actions — tj-actions 2025 defense)
- security.md Item 30 (dependency vulnerability scanning in CI with severity gate — canonical owner per conflict B5)
- security.md Item 31 (lockfile discipline and reproducible installs — `npm ci`, frozen lockfiles)
- security.md Item 39 (license scanning — GPL/AGPL contamination)
- security.md Item 51 (Subresource Integrity for third-party scripts and stylesheets)
- qa.md Item 24 (SAST runs in PR pipeline)
- qa.md Item 25 (dependency vuln scanning blocks merge on high/critical findings)

### 25. GDPR / privacy / data residency

- architect.md Item 19 (region-aware data model — every tenant row carries `region_id`)
- security.md Item 32 (data classification at the schema level — PII / sensitive / public tags)
- security.md Item 33 (encryption at rest for sensitive data — AES-256-GCM via cloud KMS)
- security.md Item 40 (GDPR data export and deletion endpoints)
- security.md Item 41 (cookie consent and pre-consent tracking blocking)
- security.md Item 50 (DMARC + SPF + DKIM email authentication)
- security.md Item 52 (test-data PII hygiene — no production data in dev/staging/test)
- database.md Item 26 (GDPR hard-delete pipeline separate from soft delete)
- sre.md Item 9 (PII redaction in business logs)
- sre.md Item 34 (log retention with PII expiration policy)
- qa.md Item 29 (anonymization pipeline before any production data enters non-prod)
- qa.md Item 40 (test-data PII hygiene enforcement)

### 26. Testing methodology

- qa.md Item 1 (test pyramid baseline — 70/20/10 with explicit per-layer budgets)
- qa.md Item 2 (tests live in the same PR as the code they cover)
- qa.md Item 4 (PR feedback budget — unit + integration ≤10 minutes)
- qa.md Item 5 (flake budget — tracked, retry-once, quarantine-with-SLA)
- qa.md Item 6 (branch coverage gate — ≥70% branch, fail-on-decline)
- qa.md Item 8 (test through the public API; never private methods)
- qa.md Item 11 (integration tests against real Postgres via Testcontainers)
- qa.md Item 12 (integration tests hit real HTTP server via supertest)
- qa.md Item 13 (per-test database isolation — transaction rollback or table-truncate)
- qa.md Item 16 (E2E with Playwright web-first assertions; never sleep, never poll-by-hand)
- qa.md Item 18 (critical-journey E2E allowlist; not "one E2E per feature")
- qa.md Item 21 (inject the clock; never read `Date.now()` directly)
- qa.md Item 22 (seedable RNG; never call `Math.random()`)
- qa.md Item 23 (documentation and example code blocks must run as tests in CI)

### 27. Frontend / web supply chain

- security.md Item 13 (XSS — context-aware encoding + CSP)
- security.md Item 21 (Helmet defaults + Permissions-Policy / COOP / COEP)
- security.md Item 22 (CORS allowlist with explicit origins)
- security.md Item 47 (CSRF protection for cookie-authenticated endpoints)
- security.md Item 51 (SRI for third-party scripts and stylesheets — Polyfill.io 2024 defense)
- sre.md Item 40 (Real-User Monitoring for web frontends — Conditional)
- sre.md Item 41 (source maps uploaded for symbolicated client errors)
- qa.md Item 27 (accessibility assertions in component + E2E tests via axe-core)
- qa.md Item 31 (visual regression testing for brand-critical UI surfaces — Conditional)
- qa.md Item 36 (keyboard navigation and screen-reader audit when WCAG conformance contracted)

### 28. AI / LLM-specific (V1 minimum)

- security.md Item 49 (prompt injection / LLM input-output handling — Conditional, fires for any LLM-on-user-path)
- backend.md Item 19 (per-vendor adapter with explicit retry policy — applies to LLM vendors)
- backend.md Item 32 (streaming responses — SSE / WebSocket, applies to LLM token streaming)
- backend.md Item 31 (long-running async pattern — applies to expensive AI inference)
- backend.md Item 23 (body size limits — bound LLM-context inputs)
- security.md Item 9 (Zod-validate LLM output before any DB write or downstream tool call)
- architect.md Item 25 (`Notifier` port + vendor-agnostic adapters — applies to LLM vendors)

---

## By incident lineage (postmortem → motivated items)

### Knight Capital 2012 ($440M, 45 min) → kill-switch + staged rollout

- architect.md Item 39 (kill-switch commitment — runtime-flippable, % rollout, instant 0% kill)
- devops.md Item 17 (rolling deploy with health-gate)
- devops.md Item 18 (tested rollback under 60s)
- devops.md Item 39 (canary releases with automated rollback signal)
- devops.md Item 49 (feature-flag rollout mechanics — quarterly drill)

### Cloudflare 2019-07-02 (~30 min global) → ReDoS

- backend.md Item 38 (ReDoS / catastrophic-backtracking protection on user-input regex; RE2)

### StackOverflow 2016-07-20 (35 min) → ReDoS

- backend.md Item 38 (same)

### AWS S3 2017-02-28 (4h) → typo in command, no safe-deploy

- devops.md Item 21 (all infra in Terraform — no click-ops in cloud console)
- devops.md Item 23 (`terraform plan` as required PR check)
- sre.md Item 22 (incident command structure)

### GitHub 2018-10-21 (24h+) → network partition, MySQL replication divergence

- architect.md Item 32 (multi-region active-active — Conditional)
- devops.md Item 40 (multi-region active-passive failover infrastructure)
- database.md Item 20 (read replicas with lag-aware routing + read-after-write sentinels)
- database.md Item 31 (per-statement `lock_timeout` for migration-tool discipline)

### GitLab 2017-01-31 (6h data loss) → all five backup mechanisms broken

- devops.md Item 25 (automated, encrypted, off-region backups with documented RPO/RTO)
- devops.md Item 26 (quarterly backup-restore drills)
- devops.md Item 43 (off-cloud backup copy)
- database.md Item 21 (backup strategy — verified restore)
- database.md Item 22 (PITR via WAL archiving)
- sre.md Item 38 (quarterly DR drill against actual backup restore)
- qa.md Item 39 (rollback drill cross-reference)

### Code Spaces 2014 (company shut down) → backups in same blast radius as production

- database.md Item 33 (backup encryption-key custody separation — cross-account/cross-KMS)
- devops.md Item 25 (extends to immutability + key separation)

### CircleCI 2023-01 (token theft) → CI credential compromise, secret rotation

- devops.md Item 7 (OIDC / Workload Identity for CI — no long-lived keys; explicitly cites CircleCI)
- devops.md Item 24 (secret manager at runtime — never in CI logs)
- security.md Item 19/20 (rotation policy)

### Roblox 2021-10 (73h, 50M DAU) → Consul + circular telemetry dependency

- sre.md Item 46 (observability stack independence from observed system)
- architect.md Item 11 (bounded contexts), Item 21 (bulkheads)
- devops.md Item 38 (anti-affinity / topology spread)

### Capital One 2019 (~$190M, 100M records) → SSRF → IMDS → privileged role

- security.md Item 12 (SSRF — deny private IPs, IMDSv2, redirect re-validation)

### British Airways 2018 + Polyfill.io 2024 → third-party JS supply chain

- security.md Item 51 (Subresource Integrity for third-party scripts and stylesheets)
- security.md Item 13 (CSP for first-party JS)

### MOVEit 2023 (CVE-2023-34362) → vendor SQL injection

- security.md Item 10 (parameterized queries; explicitly cites MOVEit)
- security.md Item 30 (deps scanning catches patch availability)

### Datadog 2023-03 (multi-region failure) → systemd update broke 5 regions simultaneously

- sre.md Item 47 (region-staggered config and control-plane rollout)
- architect.md Item 32 (multi-region active-active — but insufficient against simultaneous control-plane updates)

### tj-actions/changed-files 2025-03 (~23k repos) → CI supply chain

- devops.md Item 51 (pinned third-party GitHub Actions — SHA-pinning, allowlisted publishers)

### SolarWinds 2020 → supply-chain compromise

- devops.md Item 11 (image signing with Sigstore — explicitly cites SolarWinds)
- devops.md Item 32 (SBOM)
- security.md Item 30 (dependency scanning)
- security.md Item 31 (lockfile discipline)

### Toyota 2023 (300k credentials leaked) → DSN baked into image / cloud config

- devops.md Item 50 (DSN / connection-string hygiene; no `ENV DATABASE_URL=...` in Dockerfile)

### Snowflake 2024 / Twilio Authy 2024 → credential stuffing via pre-compromised passwords

- security.md Item 46 (HIBP compromised-password check on register and reset)
- security.md Item 4 (login rate limiting)
- security.md Item 34 (MFA support — TOTP minimum)

### Sentry 2015 / Mailchimp 2019 → Postgres XID wraparound

- database.md Item 32 (transaction-ID wraparound monitoring + pre-emptive vacuum-freeze)

### AWS us-east-1 2017/2021/2023 → status page on the same infra that went down

- devops.md Item 53 (out-of-band status page on a different provider, region, DNS)
- sre.md Item 23 (status page automation tied to alert state)

### Marketo 2017 / HBO Max 2020 → domain expiration

- devops.md Item 52 (registrar lock + auto-renewal + TLS auto-renewal monitoring)
- devops.md Item 29 (registrar lock, low TTL, MFA on registrar)

---

## Numerical contracts (synthesis enforcement — must align across files)

The following numbers appear in multiple role files and MUST be identical. Synthesis failure-gate.

| # | Concept | Canonical value | Files |
|---|---|---|---|
| 1 | Idempotency-Key TTL | 24 hours minimum | architect.md Item 8, backend.md Item 1 |
| 2 | Idempotency-Key body-hash algorithm | SHA-256 | architect.md Item 8, backend.md Item 1 |
| 3 | Liveness handler timeout | < 2 seconds | backend.md Item 18, devops.md Item 14, sre.md Item 26+27 |
| 4 | terminationGracePeriodSeconds floor | 30s (= app.shutdownTimeout 20s + 10s) | backend.md Item 17, devops.md Item 15 |
| 5 | preStop sleep (load-balancer deregistration grace) | 5s | devops.md Item 15 |
| 6 | Webhook timestamp tolerance | 300 seconds (5 min) | backend.md Item 12, security.md Item 29 |
| 7 | Vuln-scan severity gate (HIGH+CRITICAL with available fix) | BLOCK merge | devops.md Item 10, security.md Item 30, qa.md Item 25 |
| 8 | Secret rotation cadence | 90 days (DB creds, API keys, webhook signing secrets) | security.md Items 19+20, devops.md Item 24 |
| 9 | Active-passive RPO/RTO floor | RPO ≤ 5 min, RTO ≤ 30 min | architect.md Item 32, devops.md Item 40 |
| 10 | Active-active RPO/RTO floor | RPO < 1 min, RTO ≤ 5 min | architect.md Item 32, devops.md Item 40 |

(Listed as 10 to capture all alignment points; the conflict-resolutions doc names 8 by collapsing related rows. Synthesis treats any drift between any of these 10 as a failure.)

---

## Conflict-resolution canonical owners (from `_conflict-resolutions.md`)

| Conflict | Topic | Canonical "what" | Canonical "how" | Canonical "where" |
|---|---|---|---|---|
| B1 | Tenant isolation | architect.md Item 3 | database.md Item 10 (RLS) | security.md Item 8 (defense in depth) |
| B2 | Idempotency-Key | architect.md Item 8 (commitment + shape) | backend.md Item 1 (middleware) | — |
| B3 | Probes | sre.md Items 26+27 (semantics) | backend.md Item 18 (handler) | devops.md Item 14 (manifest) |
| B4 | Graceful shutdown | backend.md Item 17 (handler) | devops.md Item 15 (manifest) | — |
| B5 | Vulnerability scanning | security.md Item 30 (severity policy) | devops.md Items 10+31 (impl + auto-PRs) | qa.md Item 25 (merge gate) |
| B6 | Secrets | security.md Items 19+20 (what + rotation) | devops.md Item 24 (delivery) | — |
| B7 | License scanning | security.md Item 39 (legal-risk framing) | devops.md Item 45 (pipeline gate) | — |
| B8 | Multi-region failover | architect.md Item 32 (active-active Conditional) | devops.md Item 40 (active-passive default Conditional) | — |
| B9 | Webhook receivers | security.md Item 29 (HMAC crypto) | backend.md Item 12 (receiver pattern) | — |

---

## Canonical incident-citation defects (synthesis-time fix list)

From `_adversarial-gaps.md` Section D:

- **D14 (hard defect):** AWS cell-based architecture URL `https://aws.amazon.com/builders-library/reducing-the-scope-of-impact-with-cell-based-architecture/` returns 404. Used in 8 places in architect.md (Items 4, 14, 18, 25, 28, 33, 36, 38). Replacement: `https://docs.aws.amazon.com/wellarchitected/latest/reducing-scope-of-impact-with-cell-based-architecture/reducing-scope-of-impact-with-cell-based-architecture.html`. Synthesis MUST run a sed-style replacement before public release.
- **D8 (soft):** Roblox postmortem URL uses `corp.roblox.com` form which 301-redirects to `about.roblox.com`. Synthesis should update.
- **D9 (soft):** Notion sharding article actually titled "Herding elephants: Lessons learned from sharding Postgres at Notion" — backend.md_sources.md paraphrases as "Sharding Postgres at Notion".
- **D10 (soft):** ASVS 4.0.3 cited in security.md; ASVS 5.0.0 (May 2025) is current stable. Frontmatter note recommended.
- **D11 (soft):** IETF Idempotency-Key draft (referenced in architect.md Item 8 + backend.md Item 1) is currently expired. Stripe pattern is the de-facto operational anchor.

---

<!-- CROSS-REFERENCES COMPLETE -->

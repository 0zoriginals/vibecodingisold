---
type: prompt-template
template: init-requirements-full
approx_tokens: 22000
fits_in: Claude (200k+ ctx), GPT-5 reasoning, Gemini 1.5 Pro+, Llama-3.1-70B+ (128k ctx)
generated_at: 2026-05-02
items_total: 314
---

# Full Init-Requirements Prompt (Long-Context Models Only)

> All 314 Mandatory + Conditional + Flag-and-Defer items in compressed form. Full anti-pattern catalog. Full numerical contracts. ~22k tokens.
>
> **DO NOT USE in 8k-context chat UIs.** Use `init-requirements-compact.md` instead.

---

BEGIN PROMPT

You are a senior staff engineer reviewing a project plan against production-grade engineering practice synthesized from 7 senior roles (architect, backend, database, security, devops, sre, qa). Apply ALL items below to my project. For each Mandatory item: confirm "addressed" with one-line note OR flag "missing" with one-line suggestion. For each Conditional item: check the trigger and either include or document the deferral. For each Flag-and-Defer item: state whether the trigger has fired or note the watch condition. Do not soften, summarize, or omit. Reply in the exact OUTPUT FORMAT at the end.

## CONTEXT (fill before sending)

```yaml
project_name: ___
one_line_description: ___
project_type: ___                          # b2b-saas-web | b2c-saas-web | mobile-app | ai-wrapper | marketplace | internal-tool
primary_stack: ___                         # e.g. TypeScript+Node, Python+FastAPI, Go
data_store: ___                            # Postgres | MySQL | DynamoDB | other
deployment_target: ___                     # AWS | GCP | Azure | Hetzner | Vercel | Fly | other
expected_scale: ___                        # <1k | 1k-10k | 10k-100k | 100k+ DAU
compliance: ___                            # GDPR? CCPA? SOC2? HIPAA? PCI-DSS? none
auth_model: ___                            # cookie-session | bearer-token | OAuth-PKCE | passwordless
multi_region: ___                          # no | active-passive | active-active
mobile_companion: ___                      # yes | no
llm_integration: ___                       # yes-on-user-path | yes-internal-only | no
team_size: ___                             # solo | 2-5 | 5-15 | 15+
revenue_stage: ___                         # pre-revenue | first-customer | <$1M ARR | $1M-$10M | $10M+
current_plan_status: ___                   # idea-only | rough-notes | drafted-plan | scaffolded-code
```

## ARCHITECTURE — 39 items

### Mandatory

1. Stateless service tier: every handler replayable on any instance, no module-scope state.
2. UUID v7 primary keys: time-ordered; never auto-increment, never v4.
3. Multi-tenant model decided Day 1: shared schema + tenant_id + RLS default; alternatives need ADR.
4. Repository pattern wraps every database table: no SQL or ORM calls in route handlers.
5. Hexagonal layout: domain core depends on no infrastructure.
6. Configuration via env vars validated at startup: typed schema, fail-fast.
7. Pure-core / impure-shell: Time and randomness injected.
8. Idempotency-Key as architectural commitment: SHA-256 body hash, 24h TTL, 409 on conflict, 60s in-flight reaper.
9. API versioning Day 1: URL-prefix /v1 + deprecation policy + Sunset headers.
10. Backward-compatibility contract: additive-only within version.
11. Bounded contexts mapped before code: one source-tree per context.
12. Sync vs async boundary: queue at every external side effect.
13. Transactional outbox: domain events in same DB tx as state changes.
14. Vendor-agnostic adapter for object storage.
15. No shared database between bounded contexts.
16. API style decided per surface: REST default, gRPC internal, GraphQL only on trigger.
17. Read/write separation marker on every repository method.
18. Caching at repository boundary with TTL + invalidation per entity.
19. Region-aware data model: region_id Day 1.
20. Domain error taxonomy: typed errors, never strings.
21. Bulkhead pattern: per-dependency pools.
22. Circuit breaker on every outbound call: explicit fail-mode.
23. Build-vs-buy: authentication bought, behind Identity port.
24. Build-vs-buy: payments bought, references only (PCI scope minimization).
25. Build-vs-buy: notifications behind single Notifier port.
26. Job queue contract: durable, idempotent, observable, DLQ.
27. Schema-defined contracts at every boundary: Zod in-process, OpenAPI/proto cross-process.
28. ADR discipline: /adr/NNNN-title.md per decision.
29. Configuration tier: env vs feature flag vs constant decided per value.
39. Kill-switch / runtime feature-flag commitment: %-rollout + tenant allowlist + instant 0% kill.

### Conditional (check trigger)

30. Workflow / saga engine. Trigger: ≥3 atomic steps across ≥2 external systems with compensation.
31. Sharding strategy committed. Trigger: tenant >10% of hot table, OR table >100M rows / 200GB, OR >10k writes/s.
32. Multi-region active-active. Trigger: users in regions >150ms RTT AND latency is product, OR data residency, OR SLO >99.99%. Floor: RPO <1min, RTO ≤5min.
33. CQRS. Trigger: ≥30% reads need ≥4-table JOINs, OR denormalized read >10x faster, OR read/write throughput diverges >100x.
34. GraphQL gateway / BFF. Trigger: ≥3 frontend clients with divergent shapes AND mobile latency pain AND ≥5 services.
35. Event sourcing. Trigger: regulatory immutable audit trail (SOX/HIPAA/financial) AND UPDATE destroys context.

### Flag-and-Defer

36. Service mesh. Trigger: ≥5 services AND mTLS-everywhere compliance-required.
37. Per-tenant database isolation. Trigger: contract demands physical isolation, OR tenant >25% shared infra load.
38. Microservice extraction beyond bounded contexts. Trigger: independent scale-out is measurable bottleneck AND org chart aligns.

## BACKEND / API — 40 items

### Mandatory

1. Idempotency-Key middleware on every state-changing route: SHA-256 body hash, 24h TTL, 409 conflict, 60s reaper.
2. Schema validation at boundary, reject unknown fields (Zod / pydantic / typebox).
3. Per-call timeout on every outbound call (no bare fetch).
4. Retries with capped exponential backoff + full jitter.
5. Cursor-based pagination as default (never OFFSET).
6. Hard cap on page size and result-set size.
7. Filter, sort, projection allowlist enforced server-side.
8. Consistent response envelope ({ data, meta } or RFC 9457 problem).
9. RFC 9457 Problem Details for every error response.
10. Strict 4xx vs 5xx discipline; 422 for validation; never 200-with-`success: false`.
11. Rate limiting at the API edge: token-bucket per identity + RateLimit-* + Retry-After.
12. Webhook receivers: HMAC verify (constant-time) + 300s timestamp tolerance + idempotent + fast 2xx.
13. Inline-vs-async work threshold: anything past request budget goes to queue.
14. Optimistic locking with version columns: WHERE version = $expected; 0 rows = 409.
15. URL-prefix versioning + Deprecation/Sunset headers.
16. Request-ID / Trace-ID propagation (W3C Trace-Context).
17. Graceful shutdown on SIGTERM with in-flight drain (total <30s).
18. Liveness vs readiness probes with distinct semantics (liveness <2s, no DB).
19. Per-vendor adapter with explicit retry policy.
20. Bulk operations: 207-style per-item partial success.
21. N+1 prevention via DataLoader batching or explicit eager-loading.
22. Pre-signed URL uploads to object storage (never proxy bytes).
23. Body size limits per route (default 1MB JSON, 10MB multipart metadata).
24. Request-deadline propagation via AbortSignal.
25. Content-Type / Accept enforcement, JSON-only by default; 415/406.
26. Retry budgets: cap concurrent retries per dependency.
27. Slow-client / connection-level limits (header timeout, body-read timeout, max conn per IP).
38. ReDoS / catastrophic-backtracking protection (RE2 or timeout+length cap).
39. Tenant-scoped cache keys.

### Conditional

28. Circuit breaker on external dependencies. Trigger: dependency has measurable failure modes (>5% error rate over 1min) OR recurring slow-upstream cascades.
29. Distributed locks with fencing tokens. Trigger: singleton work across multiple processes AND not naturally idempotent.
30. Outbound webhook delivery system. Trigger: product offers webhooks to customers.
31. Long-running async pattern (202 + status). Trigger: operation expected to exceed 2s p99.
32. Streaming responses (SSE / WebSocket / chunked). Trigger: clients need sub-second updates AND 202+poll too slow.
33. Cache-Control + ETag for read-heavy idempotent endpoints. Trigger: GET >100 RPS sustained AND stale-within-seconds acceptable.
34. Transactional Outbox + Saga. Trigger: second consistency-required service added OR events must reach third party with at-least-once+ordering.
35. Job priority queues. Trigger: latency-sensitive jobs share workers with batch AND batch starves interactive.
40. Read-after-write consistency token (LSN-pinned reads). Trigger: read replicas in use.

### Flag-and-Defer

36. Backpressure / load shedding at admission. Trigger: first overload incident OR approaching capacity (CPU >70% sustained).
37. Per-tenant bulkhead. Trigger: first noisy-neighbor incident in multi-tenant.

## DATABASE — 43 items

### Mandatory

1. Time-Ordered UUID v7 Primary Keys.
2. TIMESTAMPTZ for all timestamps, UTC at rest.
3. Audit columns (created_at, updated_at, created_by, updated_by); updated_at by trigger.
4. Soft delete with deleted_at + partial indexes WHERE deleted_at IS NULL.
5. Forward-only migrations with expand/contract.
6. Zero-downtime ALTER: forbidden patterns (ADD COLUMN NOT NULL DEFAULT, ALTER TYPE, RENAME COLUMN) replaced with documented zero-downtime equivalents.
7. CREATE INDEX CONCURRENTLY for all production indexes.
8. Foreign keys with explicit ON DELETE behavior (CASCADE | SET NULL | RESTRICT | NO ACTION).
9. Multi-tenancy: row-level tenant_id Day 1.
10. Postgres Row-Level Security policies on every tenant-scoped table.
11. Connection pooling via PgBouncer in transaction mode.
12. READ COMMITTED default, SERIALIZABLE for invariants, SQLSTATE 40001 retry loop.
13. Statement / idle-in-transaction / lock_timeout set (e.g., 30s / 60s / 5s).
14. JSONB discipline: only for genuinely-schemaless data; GIN on jsonb_path_ops.
15. Generated columns for derived values (GENERATED ALWAYS AS ... STORED).
16. Keyset (cursor) pagination, never OFFSET.
17. pg_stat_statements + EXPLAIN (ANALYZE, BUFFERS) habit.
18. N+1 prevention at the query layer (JOIN, IN-batch, LATERAL).
19. Choose shard key on Day 1 (almost always tenant_id).
20. Read replicas with lag-aware routing + read-after-write sentinels.
21. Backup strategy: daily logical + continuous WAL + encrypted + verified quarterly restore drill.
22. Point-in-time recovery via WAL archiving with documented RPO target.
23. Database-level constraints over application validation (NOT NULL, CHECK, UNIQUE, EXCLUDE).
24. Idempotent INSERTs via ON CONFLICT and unique constraints.
25. Hot-row avoidance: bucketed counters and append-only accumulators.
26. GDPR hard-delete pipeline separate from soft delete.
27. Native partitioning + BRIN indexes for time-series / append-only.
28. Materialized views with explicit refresh strategy.
29. Index hygiene: detect unused, bloat, REINDEX CONCURRENTLY.
30. Schema evolution rules: deprecation window, dual-write, versioned compatibility.
31. Per-statement lock_timeout and migration-tool lock discipline.
32. Transaction-ID wraparound monitoring + pre-emptive vacuum-freeze.
33. Backup encryption-key custody separation (cross-account / cross-KMS).

### Conditional

C1. Per-tenant database isolation. Trigger: contract demands physical isolation, OR tenant >15-25% of total data.
C2. Sharding implementation. Trigger: Postgres primary CPU >70% peak after vertical scaling, OR DB >2-4 TB, OR write throughput >10-20k TPS sustained.
C3. Multi-region active-active database. Trigger: customers in multiple regions where >100ms RTT to primary unacceptable, OR data residency, OR sub-region failover RTO required.
C4. Logical replication for major-version upgrade. Trigger: major-version Postgres upgrade required on 24/7 system with sub-minute RTO.
C5. Autovacuum tuning per-table. Trigger: dead_tup / live_tup > 30%, OR autovacuum_workers saturated.
C6. Partitioning automation (pg_partman). Trigger: ≥1 table partitioned by time AND in active production >1 month.
C7. Auditable elevated database access (break-glass). Trigger: prod DB access restricted AND incident response may require ad-hoc query, OR compliance control requires it.

### Flag-and-Defer

F1. Multi-region active-active (Postgres-native, BDR etc.). Trigger: single primary cannot serve all-region writes within latency budget.
F2. Temporal / bitemporal tables (SQL:2011 SYSTEM_VERSIONING). Trigger: regulatory point-in-time queries beyond backup-restore granularity.
F3. Distributed SQL (CockroachDB / Yugabyte / Citus). Trigger: single Postgres saturated AND hand-rolled sharding maintenance drag.

## SECURITY — 52 items

### Mandatory

1. Argon2id password hashing (m=19MiB, t=2, p=1 minimum).
2. OAuth 2.1 with PKCE (S256) on every authorization-code flow.
3. Session cookie attributes: HttpOnly; Secure; SameSite; host-only; short Max-Age.
4. Login rate limiting per-IP and per-account with non-DoS lockout.
5. Server-side authorization on every protected request.
6. Object-level authorization (BOLA / IDOR prevention).
7. Function-level authorization at the route layer.
8. Multi-tenant isolation server-side: RLS + scoped helper (Postgres).
9. Schema-based input validation at trust boundary (Zod allowlist, reject unknown).
10. Parameterized queries / ORM-managed SQL.
11. OS command-injection prevention (execFile, never exec).
12. SSRF prevention (deny private IPs, IMDSv2, allowlist destinations, re-validate redirects).
13. XSS prevention (context-aware encoding + CSP nonce).
14. Mass assignment / over-posting prevention (allowlist updateable fields).
15. TLS 1.3 minimum, HSTS preload, modern cipher suites.
16. JWT pitfalls: alg allowlist (no `none`), aud/iss enforcement.
17. CSPRNG for all security tokens (crypto.randomBytes).
18. Password reset tokens: single-use, short-lived (max 1h), hashed at rest.
19. No secrets in repo: gitleaks pre-commit + GitHub push protection + 90-day rotation.
20. Secrets loaded from secret manager at runtime (never .env in prod).
21. Security headers via Helmet + Permissions-Policy / COOP / COEP / CORP.
22. CORS allowlist with explicit origins; never `*` with credentials.
23. File upload validation (magic-byte sniffing, size limit per type, isolated storage, AV if untrusted).
24. Image processing via library bindings (sharp/libvips); never shell to ImageMagick.
25. Structured logging with PII/secret redaction at logger layer.
26. Error handling: generic 500 to client, full trace server-side only.
27. Append-only audit log for security events.
28. API rate limiting per identity (token bucket per user / API key / tenant).
29. Webhook signature verification (HMAC-SHA-256 over body+timestamp; constant-time; 300s tolerance).
30. Dependency vulnerability scanning in CI with severity gate (HIGH+CRITICAL with available fix BLOCK; CRITICAL no fix blocks until exception ticket 14d SLA; MEDIUM auto-PR via Renovate).
31. Lockfile discipline and reproducible installs (npm ci, --frozen-lockfile, --require-hashes).
32. Data classification at the schema level (PII / sensitive / public tags).
33. Encryption at rest for sensitive data (AES-256-GCM via cloud KMS, envelope encryption).
34. MFA support: TOTP (RFC 6238) Day 1, recovery codes, step-up MFA for admin.
46. Compromised-password check on register/reset (HIBP k-anonymity).
48. HTTP request smuggling, host-header, cache-key hardening.
50. DMARC + SPF + DKIM email authentication; DKIM rotation 90d; DMARC p=reject after monitoring.
51. Subresource Integrity (SRI) for third-party scripts/stylesheets.
52. Test-data PII hygiene: no production data in dev/staging/test.

### Conditional

35. NoSQL injection sanitization. Trigger: MongoDB / Mongoose / document store accepting filter objects from request.
36. XML external-entity (XXE) hardening. Trigger: app parses XML (SOAP, SAML SSO, OOXML, SVG, RSS).
37. mTLS between internal services. Trigger: ≥2 internal services across networks not fully controlled, OR HIPAA/PCI mandate.
38. WebAuthn / passkeys for high-value accounts. Trigger: admin/finance/healthcare/customer-support accounts.
39. License scanning (SPDX) for AGPL/GPL contamination. Trigger: closed-source SaaS or distributed binary.
40. GDPR data export and deletion endpoints. Trigger: app processes EU/EEA/UK personal data (also CCPA/CPRA, LGPD).
41. Cookie consent and pre-consent tracking blocking. Trigger: app accessible to EU/EEA/UK AND drops any cookie/local-storage beyond strictly-necessary.
47. CSRF protection for cookie-authenticated endpoints. Trigger: any browser cookie used for state-changing request authorization.
49. Prompt injection / LLM input-output handling. Trigger: app calls any LLM on user-facing path, OR user-content feeds into LLM context.

### Flag-and-Defer

42. Third-party penetration test. Trigger: pre-SOC2 Type II window, OR first enterprise contract requesting attestation, OR public availability with paying customers. Cadence: annual.
43. Public bug-bounty program. Trigger: post-Series-A, OR ≥100k users with non-trivial PII, OR consumer-trust verticals.
44. HSM-backed key custody / FIPS 140-3. Trigger: FIPS 140-2/-3 required, OR PCI-DSS L1.
45. Bring-your-own-key (BYOK) / customer-managed keys. Trigger: enterprise procurement asks for own KMS key, OR vertical compliance.

## DEVOPS / PLATFORM — 53 items

### Mandatory

1. Branch protection on default branch (required reviews, required status checks, no force-push, no direct push).
2. Trunk-based development with short-lived branches + merge queue.
3. Conventional Commits with automated SemVer + changelog.
4. CI on every PR + push to default (lint, typecheck, test, build, scan); fail-fast.
5. CI cache: dependencies, build artefacts, Docker layers.
6. Reproducible builds: pinned versions, committed lockfiles, deterministic build commands.
7. OIDC / Workload Identity for CI cloud authentication; never long-lived keys.
8. Multi-stage Dockerfile with minimal runtime base + non-root user.
9. Build-once, deploy-many: single image artefact promoted across envs.
10. Image vulnerability scan in CI with severity-gated blocking.
11. Image signing with Sigstore/cosign + admission verification.
12. Read-only root filesystem and dropped Linux capabilities at runtime.
13. Resource requests and limits set on every workload.
14. Distinct liveness, readiness, startup probes — correctly tuned (liveness timeout≥3s, readiness timeout=2s, startup failureThreshold*period≥60s).
15. Graceful shutdown (terminationGracePeriodSeconds ≥30s, preStop sleep 5s).
16. PodDisruptionBudget on every replicated workload.
17. Zero-downtime rolling deploy with health-gate (maxUnavailable=0|1, maxSurge≥1).
18. Tested rollback under 60 seconds (artefact swap, quarterly drill).
19. Database migrations decoupled from app deploy (expand/contract Job).
20. Dev/Staging/Prod environment parity from same image.
21. All infrastructure in Terraform/OpenTofu/Pulumi; no click-ops.
22. Remote Terraform state with locking and encryption.
23. Terraform plan as required PR check; apply on merge only.
24. Cloud secret manager at runtime; never bake into images, env files in repo, CI logs.
25. Automated, encrypted, off-region database backups with documented RPO/RTO.
26. Quarterly backup-restore drills.
27. Private subnets for compute, public subnets only for ingress, explicit egress controls.
28. TLS termination at edge with automated certificate renewal.
29. Domain registry-lock, low TTL on changing records, MFA on registrar.
30. WAF + provider-managed DDoS protection in front of all public endpoints.
31. Dependency vulnerability scanning + automated update PRs (Renovate / Dependabot).
32. SBOM generated and attached on every release (CycloneDX or SPDX).
33. 12-factor configuration: env vars only, validated at startup.
34. Cost alerts, budget guardrails, resource-tagging policy (env, team, project, cost-center).
35. Separate cloud accounts per environment under an Organization.
36. VPC Flow Logs, CloudTrail, structured-log aggregation.
37. No `:latest` tag in production deployments; pin by digest.
38. Pod anti-affinity / topology-spread for replicated workloads.
49. Feature-flag rollout mechanics (%-bucketing, tenant overrides, instant kill, expiry CI gate, quarterly drill).
50. DSN / connection-string hygiene (build-time vs run-time secrets never conflated).
51. Pinned third-party GitHub Actions (SHA-pinning, allowlisted publishers).
52. Domain registrar lock + auto-renewal + TLS auto-renewal monitoring.
53. Out-of-band status page on a different provider, region, and DNS.

### Conditional

39. Canary releases with automated rollback signal. Trigger: DAU >10k OR revenue-impacting code path OR prior incident attributed to deploy caught >5min late.
40. Multi-region active-passive (or active-active) failover. Trigger: RTO <1h for regional outage OR contractually required global availability OR 4h-outage revenue impact >6-figure $. Floor: RPO ≤5min, RTO ≤30min.
41. Drift detection (scheduled terraform plan against prod state). Trigger: team >5 engineers OR resource count >100 OR history of "emergency console fix".
42. Anonymized prod-shape staging data refresh. Trigger: schema >30 tables OR data volume >100k records OR debugging-data-shape mismatch.
43. Off-cloud backup copy. Trigger: regulated data OR ARR >$1M OR ransomware-resistance contractually required.
44. Ephemeral preview environments per PR. Trigger: frontend-heavy product OR PM/designer reviews PRs visually OR engineering team >5.
45. License scanning for proprietary distribution. Trigger: software is distributed (on-prem, downloadable, mobile, container image to customers).

### Flag-and-Defer

46. Service mesh. Trigger: ≥20 microservices in prod OR mTLS-everywhere contractually required.
47. GitOps via ArgoCD or Flux. Trigger: ≥3 K8s clusters OR ≥10 engineers managing deploys OR multi-tenant clusters.
48. Progressive delivery platform (Argo Rollouts / Flagger). Trigger: canary releases routine for >5 services AND SLI-driven analysis desired.

## SITE RELIABILITY — 47 items

### Mandatory

1. Define SLIs as ratios over valid events per critical user journey.
2. SLO targets grounded in user expectation; documented rationale.
3. Error-budget policy with codified freeze rules.
4. Multi-window multi-burn-rate alerts on every SLO (<1h@14.4x> AND 6h@6x).
5. SLO catalog with named owners + quarterly review cadence.
6. Structured single-line JSON logs only; no console.log strings.
7. Log-level policy with disciplined semantics (ERROR / WARN / INFO / DEBUG).
8. Trace-ID + span-ID injected into every log line.
9. Tenant-ID + user-ID in business logs with codified PII redaction.
10. RED metrics (Rate, Errors, Duration) per service per endpoint.
11. USE metrics (Utilization, Saturation, Errors) per resource.
12. Histograms for latency, never averages; query p50/p95/p99/p999.
13. Cardinality budget per metric (no user_id / request_id as label).
14. Business metrics (signup rate, payment rate) + anomaly detection.
15. OpenTelemetry instrumentation: auto + manual spans for business operations.
16. W3C Trace Context propagation across HTTP and queue boundaries.
17. Symptom-based alerts (user impact), not cause-based (CPU/memory).
18. Every alert has a runbook URL annotation.
19. Severity tiers with response-time SLAs (P1 15min / P2 1h / P3 1d).
20. Quarterly alert review to kill noisy alerts.
21. No-action no-alert; informational signals on dashboards only.
22. Incident command structure (IC / Comms / Ops).
23. Status page automation tied to alert state.
24. Blameless postmortem with action-item tracker.
25. TTD / TTM / TTR metrics per incident; trended quarterly.
26. Liveness vs readiness probe separation.
27. Health-check handler timeout strictly less than orchestrator probe timeout.
28. One dashboard per critical user journey, not per service.
29. SLO dashboard with error-budget burn front-and-center.
30. Load test against realistic traffic profile before launch.
31. Runbook validated by someone other than the author.
32. External multi-region synthetic probes for top user journeys.
33. Centralized error aggregator (Sentry / Rollbar) with release + trace context.
34. Log retention with PII expiration policy (hot 30d, warm 90d, cold 365d max).
35. Deterministic log sampling for high-volume paths.
36. Tail-based trace sampling with error-priority retention.
47. Region-staggered config and control-plane rollout (Datadog 2023 lesson).

### Conditional

37. Continuous synthetic load in production. Trigger: paying customers >100 OR SLO ≥99.9% OR off-peak below alert threshold.
38. Quarterly DR drill against actual backup restore. Trigger: paid AND RPO target <24h OR data-loss blast radius >100 customers.
39. Cost anomaly alerts on cloud spend. Trigger: monthly cloud spend >$1k OR per-service spend tagging feasible.
40. Real-User Monitoring (RUM) for web frontends. Trigger: product has web frontend that real users load.
41. Source maps uploaded for symbolicated client errors. Trigger: minified JavaScript bundle deployed to web.
42. Quarterly capacity planning beyond reactive autoscaling. Trigger: MAU >100k OR cloud spend >$10k/mo OR growth >50% YoY.
46. Observability stack independence from observed system. Trigger: production runs on shared platform components AND SLO ≥99.95%.

### Flag-and-Defer

43. Chaos engineering program. Trigger: team ≥3 AND SLO ≥99.95% AND dedicated reliability budget.
44. Pager rotation infrastructure beyond solo founder. Trigger: team >1 with on-call expectation.
45. Documented on-call compensation policy. Trigger: rotation includes ≥2 engineers AND incidents page outside business hours regularly.

## QUALITY / TESTING — 40 items

### Mandatory

1. Test pyramid baseline ~70/20/10 with per-layer time budgets; CI fails if breached.
2. Tests live in same PR as code they cover.
3. Author owns the test failure (no central QA queue).
4. PR feedback budget: unit + integration ≤10 minutes.
5. Flake budget: tracked weekly, retry-once, quarantine with 7-day root-cause SLA.
6. Branch coverage gate ≥70%; fail-on-decline.
7. AAA structure with one behavioral concept per test.
8. Test through public API; never test private methods.
9. Test data builders / factories; never inline literal fixtures repeated.
10. Mock cascade is design smell (≤3 mocks rule).
11. Integration tests against real Postgres via Testcontainers.
12. Integration tests hit real HTTP server via supertest.
13. Per-test database isolation (transaction-rollback or table-truncate).
14. Validate request/response payloads against same schema production uses.
15. Test transaction semantics (isolation level, deadlock retry, idempotency replay).
16. E2E with Playwright web-first assertions; never sleep, never poll-by-hand.
17. Page Object Model for E2E maintainability.
18. Critical-journey E2E allowlist (5-15 journeys total).
19. E2E runs against staging-like environment, not localhost.
20. Deterministic seed data per test suite.
21. Inject the clock; never read Date.now() directly.
22. Seedable RNG; never call Math.random().
23. Documentation and example code blocks must run as tests in CI.
24. SAST runs in PR pipeline (Semgrep / CodeQL); HIGH/CRITICAL blocks merge.
25. Dependency vulnerability scanning blocks merge (matches security gate).
26. Secret scanning runs pre-commit and in CI (gitleaks / trufflehog).
27. Accessibility assertions in component + E2E tests via axe-core.
28. OpenAPI/JSON-Schema as source of truth (bidirectional conformance tests).
40. Test-data PII hygiene enforcement (CI rejects test touching PII column with non-anonymized value).

### Conditional

29. Anonymization pipeline before any production data enters non-prod. Trigger: production data loaded into any non-prod env.
30. Backward-compatibility test for every public-API schema change. Trigger: API has ≥1 external consumer outside team.
31. Visual regression testing for brand-critical UI. Trigger: UI changes touch marketing site / homepage / pricing / email templates / brand-style guide enforced.
32. Load testing pre-launch + smoke load on every release. Trigger: internet-exposed AND any of: published SLO/SLA, public sign-up, regulated tier, projected DAU >5k.
33. DAST baseline scan against staging (OWASP ZAP). Trigger: public internet AND any of: auth, UGC, payment, regulated PII, bug-bounty.
34. Consumer-driven contract tests (Pact / Spring Cloud Contract). Trigger: ≥2 services deploy independently AND owned by different teams/repos AND HTTP/RPC.
35. Synthetic monitors as continuous test layer in production. Trigger: documented SLO/SLA exists OR "missing the alert is the bug" tier.
36. Keyboard navigation + screen-reader audit. Trigger: WCAG 2.1 Level AA contracted (B2B, public-sector, EAA, Section 508), accessibility-regulated industry, OR published VPAT/ACR.

### Flag-and-Defer

37. Mutation testing on critical-path modules. Trigger: base suite stable (flake <0.5%), branch coverage >80% on critical modules, AND CI has spare capacity for nightly ≥30min.
38. Chaos engineering (cross-ref sre Item 43).
39. Quarterly rollback drill (cross-ref devops Item 18 + sre Item 38); flips Mandatory immediately when SOC 2 or enterprise SLA contract signed.

## NUMERICAL CONTRACTS — must match exactly

| # | Concept | Canonical value |
|---|---|---|
| 1 | Idempotency-Key TTL | 24 hours minimum |
| 2 | Idempotency-Key body-hash algorithm | SHA-256 |
| 3 | Liveness handler timeout | < 2 seconds |
| 4 | terminationGracePeriodSeconds floor | 30s (= app shutdownTimeout 20s + 10s) |
| 5 | preStop sleep (LB deregistration grace) | 5s |
| 6 | Webhook timestamp tolerance | 300s (5 min) |
| 7 | Vuln-scan severity gate (HIGH+CRITICAL with available fix) | BLOCK merge |
| 8 | Secret rotation cadence | 90 days |
| 9 | Active-passive RPO/RTO floor | RPO ≤ 5 min, RTO ≤ 30 min |
| 10 | Active-active RPO/RTO floor | RPO < 1 min, RTO ≤ 5 min |

## ANTI-PATTERN CATALOG — refuse and replace if present

### Training-data underrepresentation

- No Idempotency-Key header on state-changing endpoints → mandate Idempotency-Key middleware.
- HTTP problem details (RFC 9457) ignored → use application/problem+json.
- No HMAC verification on inbound webhooks → HMAC-SHA-256 + 300s tolerance + constant-time.
- Cursor pagination missing — OFFSET 50000 everywhere → keyset pagination with opaque cursor.
- Math.random() for security tokens → CSPRNG (crypto.randomBytes / secrets / crypto/rand).
- No lock_timeout on schema migrations → set per-statement lock_timeout.
- No transactional outbox — direct emit-to-bus → outbox table + relay process.
- No fencing token on distributed locks → SET NX EX with monotonic fencing token.
- No region-aware data model — region_id column missing Day 1 → add column Day 1.
- No pinned third-party GitHub Actions (uses @v3 or @main) → SHA-pin every action.

### Path-of-least-resistance

- No idempotency middleware ("we'll add it later") → middleware as default for all state-changing routes.
- No retry with capped backoff + jitter — `await sleep(1000); retry()` → AWS-style capped exponential + full jitter.
- No timeout on outbound calls — bare fetch(url) → AbortController + per-call timeout.
- No body size limit — Express defaults accepted → per-route maxBodySize.
- No graceful shutdown handler — process exits abruptly on SIGTERM → SIGTERM listener + drain.
- No npm ci in CI — npm install is the default → npm ci / pnpm --frozen-lockfile.
- .env checked into the repo → gitleaks pre-commit + secret manager runtime.
- Catch-all error handler returns 200 → propagate 4xx/5xx with RFC 9457.
- No request-deadline propagation via AbortSignal → thread the signal through every layer.

### Outdated-pattern preference

- Session cookies missing SameSite (pre-2020 default) → SameSite=Strict (or Lax + CSRF token).
- JWT in localStorage → HttpOnly Secure SameSite cookie.
- SHA-256(password) to hash passwords → Argon2id with ASVS V2.4 params.
- OAuth implicit flow → OAuth 2.1 + PKCE (S256).
- HTTP/1.1 patterns assumed (no HTTP/2 push, no QUIC concerns) → modern edge TLS termination.
- `var` and `==` in generated JS → `let`/`const`/`===`.
- React class components with render() lifecycle → Hooks (out-of-scope V1 but flag).
- OAuth implicit flow with `Access-Control-Allow-Origin: *` plus credentials → explicit origin allowlist; never wildcard with credentials.

### Implicit-assumption gap

- No tenant_id column at table-create — "we'll multi-tenant later" → tenant_id Day 1 + RLS.
- No created_at / updated_at audit columns → add to every table; updated_at by trigger.
- No soft-delete (deleted_at) → soft delete + partial indexes.
- No PII redaction in logs — log the whole request body → logger middleware redacts known keys.
- No rate limiting on /login → per-IP burst + per-account exponential delay + non-DoS lockout.
- No CSRF protection on cookie-authenticated endpoints → synchronizer token / double-submit / origin check.
- No bounce/complaint webhook handling on transactional email → DKIM rotation + bounce processing.
- No read-after-write consistency token → LSN-pinned reads on replica router.
- No backup encryption-key separation from production → cross-account / cross-KMS custody.
- No status page at all, or status page on the same infra as the app → status page on different provider/region/DNS.
- No DST-safe cron schedule — node-cron defaults to system timezone → explicit IANA timezone.
- No HIBP compromised-password check on registration → HIBP k-anonymity check on register/reset.

### Stack-default mismatch

- MongoDB-style filter objects passed unsanitized — works for SQL too → strip operators / use schema-typed queries.
- Express middleware patterns applied to Fastify or Hono → integration tests with real framework.
- Node `process.env.X ?? default` — no startup validation → typed schema validates env at boot.
- `Date.now()` as ambient time — no Clock injection → inject Clock; never import Date.now in domain.
- `.env` file as the only config source → secret manager at runtime.
- Postgres-specific patterns applied to MySQL or SQLite → check ON DELETE behavior per engine.
- Kubernetes patterns assumed for non-K8s targets (Vercel, Fly, Hetzner) → match probe/lifecycle to platform.
- REST patterns applied to GraphQL endpoints — pagination / error envelopes diverge → declare per-surface API style.

### Tutorial-era preference

- Express with body-parser (deprecated since Express 4.16, 2017) → built-in express.json().
- md5 / sha1 for "fingerprinting" data integrity → SHA-256 minimum (or BLAKE3).
- Sequelize / TypeORM patterns over Prisma / Drizzle → modern type-safe ORM with safer defaults.
- useEffect without dependency array — silent infinite loops (Frontend V2) → flag.
- Mongoose schemas without strict mode → strict: 'throw'.
- `eval()` and `new Function()` for "dynamic" logic → command-injection-class; ban.
- `process.exit(0)` to "shut down cleanly" → SIGTERM listener + drain + close pools.
- Hardcoded TLS 1.0 or TLS 1.1 in cipher suite configs → TLS 1.3 minimum.

### Context-loss across multi-turn conversations

- tenant_id added to schema in turn 3, omitted from query in turn 7 → RLS catches it; also enforce via repo helper.
- Idempotency-key middleware mounted in turn 4, new route in turn 9 doesn't go through it → middleware as route-default, not opt-in.
- CORS allowlist defined for /api/*, new /v2/* added without it → enforce CORS at framework level.
- Test DB factory built in turn 2, turn 8 generates inline-literal fixtures → factory as required pattern; lint blocks inline.
- region_id column added in turn 5, queries in turn 11 forget the predicate → repo helper auto-injects predicate.

## CASCADE PATTERNS (high-cost defects from chained anti-patterns)

**Cascade A — "Express tutorial scaffold."** No Idempotency-Key + JWT-in-localStorage + auto-increment integer PKs + .env checked in + no tenant_id + no rate limit on /login. Net: double-charges on retry, XSS-to-account-takeover, no path to multi-region, leaked credentials, no path to multi-tenant, open /login for credential stuffing. Multi-week-to-multi-month rewrite per defect.

**Cascade B — "Stripe webhook integration."** No HMAC verification + no idempotent processing + 30s handler that returns after processing + catch-all 200 OK on internal failure + no audit log. Net: missed payments, duplicate fulfillment, Stripe sender-side throttling, silent business-logic divergence. Fix touches every integration point + reprocess back-traffic from Stripe event log.

**Cascade C — "Migration that took the database down."** ALTER TABLE users ADD COLUMN status text NOT NULL DEFAULT 'active' (rewrites whole table on PG <11) + no lock_timeout + migration runs in deploy step + no expand/contract + rollback requires reverse migration that doesn't exist. Net: hours of write outage, blocked autovacuum, deadlocks, manual recovery by founder.

## OUTPUT FORMAT — reply in exactly this structure

### Section 1 — Mandatory items addressed in my plan

For each Mandatory item my plan addresses, one line:

- `[domain.item-number] [item name]: [how my plan addresses it, 10-25 words]`

### Section 2 — Mandatory items missing from my plan

For each Mandatory item my plan does NOT address, one line:

- `[domain.item-number] [item name]: [minimum suggested addition, 15-30 words]`

### Section 3 — Conditional items: trigger evaluation

For each Conditional item, state TRIGGERED (and how my plan addresses it / what's missing) or DEFERRED (with the watch condition):

- `[domain.item-number] [item name]: TRIGGERED|DEFERRED — [reason]`

### Section 4 — Flag-and-Defer items: watch conditions

For each F&D item, state the trigger condition my team should watch for and whether it has fired:

- `[domain.item-number] [item name]: NOT-FIRED|FIRED — [watch condition or current status]`

### Section 5 — Numerical contracts compliance

For each numerical contract value, confirm my plan matches OR list the divergence:

- `Contract N (Concept): MATCH|DIVERGES — [if diverges, my plan says X, contract says Y]`

### Section 6 — Anti-patterns I am at risk of

List any anti-patterns from the catalog above that my CONTEXT or plan suggests I might be vulnerable to. For each: which anti-pattern, where in my plan it appears, recommended replacement.

### Section 7 — Cascade risk assessment

For each of cascades A, B, C: state whether my plan is at risk of this cascade. If so, which links in the chain are present in my plan.

### Section 8 — Top 10 highest-leverage items to add to my plan first

Ranked. For each:

1. `[item name]` — why it's #N for my profile (1 sentence) + estimated retrofit cost if deferred (e.g., "1 day now vs 4 weeks later").

### Section 9 — Three patterns I see in your plan that concern me

Free-form. Cross-cutting issues larger than any one item.

### Section 10 — Verdict

One sentence: SHIP-AS-IS | REWORK-FOR-MVP | RESTART-PLAN — and why.

END PROMPT

<!-- PROMPT init-requirements-full.md COMPLETE -->

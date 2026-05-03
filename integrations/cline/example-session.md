# Example Session — vibecodingisold + Cline

> A worked example of how a Cline session unfolds when `.clinerules` and the b2b-saas-web profile-loader are in place. This is documentation, not a runnable script. Read once to internalize the workflow.

## Setup

The user has:

- Copied `integrations/cline/.clinerules` into the new project's repo root.
- Pasted `integrations/cline/custom-instructions.md` into Cline's global Custom Instructions.
- Opened the empty repo in their IDE with Cline active.

## Turn 1 — User prompt

```
build me a B2B SaaS for HR teams to track employee onboarding compliance.
deploy on Hetzner. about 50 paying customers Year 1. EU-based.
use the b2b-saas-web profile.
```

## Turn 2 — Cline detects profile + asks clarifying questions

Cline's response:

```
Loaded `.clinerules` (vibecodingisold project rules) and global custom instructions.
Loading profile-loaders/b2b-saas-web.md per your request.

I have these from your prompt:
- project_type: b2b-saas-web
- compliance: GDPR (EU-based)
- expected_scale: <1k DAU (50 customers Year 1, ~10-50 users each = 500-2500 total users)
- deployment_target: Hetzner

I need 5 more Context Profile fields before planning. Maximum one round of questions:

1. **primary_stack** — TypeScript/Node, Python/FastAPI, Go, or other? (vibecodingisold default examples are TS+Node + Postgres but your stack picks the libraries.)

2. **data_store** — Postgres (recommended; matches the b2b-saas-web profile RLS strategy), or something else? If something else, RLS-based multi-tenant isolation does not apply and we need an alternative.

3. **auth_model** — bought (Auth0/Clerk/WorkOS — recommended per architect Item 23) or homebrew? If homebrew, security Items 1, 2, 4, 34, 46 are all your responsibility.

4. **multi_region** — single region (eu-central) acceptable for 99% target, or do customer contracts already require 99.95%+ which would trigger active-passive failover (devops Item 40)?

5. **SOC 2 in pipeline** — Yes / No / Not yet but probable in 12 months. If yes/probable, F&D items (security 42 pen test, sre 38 DR drill, qa 33 DAST, database C7 break-glass) all flip to Mandatory now rather than retrofit later.

Until I have answers I will not start scaffolding. Reply inline and I'll produce the plan.
```

## Turn 3 — User answers

```
1. TypeScript + Node (Fastify, not Express)
2. Postgres
3. Bought — Clerk for auth
4. Single region eu-central, 99% target is fine for now
5. Probable in 12 months, plan as if yes
```

## Turn 4 — Cline produces the plan

Cline's response (compressed for example; real output would be longer):

```
## Plan: HR Compliance Onboarding SaaS — B2B SaaS Web profile

### Context Profile (locked)
- project_type: b2b-saas-web
- primary_stack: TypeScript + Node + Fastify
- data_store: Postgres (with RLS)
- deployment_target: Hetzner (Hetzner Cloud or dedicated)
- expected_scale: <1k DAU
- compliance: GDPR + SOC 2 (probable, planning as if Mandatory)
- auth_model: Clerk (bought)
- multi_region: no (single region, 99% target)
- mobile_companion: no
- llm_integration: no

### Mandatory items addressed (b2b-saas-web filter)

**Architecture (32 items active)**
1. Stateless Fastify app behind Hetzner LB. No module-scope state. {architect.md Item 1}
2. UUID v7 PKs everywhere via `uuid-v7` package. {Item 2}
3. Multi-tenant: shared schema + `tenant_id` (= organization_id) on every tenant-scoped row + Postgres RLS policies. RLS canonical, scoped helper as second layer. {Item 3 + database 9+10 + security 8}
4. Repository pattern per aggregate (`repositories/employees.ts`, `repositories/onboarding.ts`); no SQL in routes. {Item 4}
5. Hexagonal layout: `src/domain/` depends on no infrastructure; `src/adapters/` implements ports. {Item 5}
6. Env validation with Zod at boot; missing/invalid = process.exit(1) before listen(). {Item 6}
7. Pure-core / impure-shell: `Clock` and `Random` injected via DI container. Domain tests use `ManualClock`. {Item 7}
8. Idempotency-Key header on every state-changing route (24h TTL, SHA-256 body hash, 409 problem-details on conflict). Fastify plugin scoped at app level so all new routes inherit. {Item 8 + backend 1}
9. `/v1` URL prefix Day 1 + Sunset header support + deprecation policy in API docs. {Item 9}
10. Region-aware data model: `region_id` column on every tenant row even though we're single-region today. EU residency conversation in 18mo when first multi-region customer signs. {Item 19}
11. Transactional outbox table + relay job emitting to BullMQ. {Item 13}
12. ADR/0001-multi-tenant-rls.md, ADR/0002-clerk-as-identity-port.md, ADR/0003-bullmq-outbox-relay.md, ADR/0004-fastify-over-express.md, ADR/0005-skip-multi-region-document-trigger.md. {Item 28}
13. Kill-switch via Unleash / GrowthBook for every state-changing user-visible feature. {Item 39}

**Backend (33 items active)**
14. Schema validation at boundary via Zod schemas, reject unknown fields. {backend Item 2}
15. AbortController + 5s timeout on every outbound call (Clerk, Stripe, future SendGrid). {Item 3}
16. Retry policy: 3 attempts, exponential backoff base=200ms, full jitter. {Item 4}
17. Cursor pagination on every list endpoint. Hard cap page_size=100 enforced server-side. {Items 5, 6}
18. Filter/sort/projection allowlist per endpoint. {Item 7}
19. Response envelope `{data, meta:{trace_id, cursor}}`; RFC 9457 problem-details for errors. {Items 8, 9, 10}
20. Rate limit per-tenant (1000 req/min) and per-identity (100 req/min) at Fastify rate-limit plugin. {Items 11, 28}
21. Webhook receivers (Stripe, Clerk): HMAC verify + 300s replay window + idempotent insert via `ON CONFLICT DO NOTHING` + fast 2xx. {Item 12}
22. Optimistic locking with `version` column on `Employee`, `OnboardingTask`, `OrgSettings`. {Item 14}
23. SIGTERM handler with 20s in-flight drain (terminationGracePeriodSeconds=30s in deployment). {Item 17}
24. Distinct `/health/live` (< 2s, no DB) and `/health/ready` (DB ping + queue ping). {Item 18}
25. Pre-signed S3-compatible URL uploads (Hetzner Object Storage) for compliance documents. Body cap 1mb on JSON routes. {Items 22, 23}
26. AbortSignal threaded through pg query layer. {Item 24}
27. ReDoS protection: re2 wrapper for any user-input regex. {Item 38}
28. Tenant-scoped cache keys: `cache:org:${tenant_id}:employees:${employee_id}`. {Item 39}

**Database (37 items active)**
29. UUID v7 PKs. TIMESTAMPTZ everywhere, UTC at rest. {Items 1, 2}
30. Audit columns on every table. Soft-delete with `deleted_at` + partial indexes (`WHERE deleted_at IS NULL`). {Items 3, 4}
31. Forward-only migrations with expand/contract via Atlas. CREATE INDEX CONCURRENTLY in production. Per-statement `lock_timeout = 5s`. {Items 5, 7, 31}
32. RLS policies on all tenant-scoped tables; `set_config('app.tenant_id', $1)` in connection bootstrap. {Item 10}
33. PgBouncer in transaction mode in front of Postgres. {Item 11}
34. SERIALIZABLE for billing invariants with retry-on-40001. {Item 12}
35. statement_timeout=10s, idle_in_transaction_session_timeout=10s. {Item 13}
36. GDPR hard-delete pipeline separate from soft-delete (Article 17). Traverses soft-deleted rows. {Item 26}
37. Backup: Hetzner Storage Box with PITR via WAL-G; encryption keys in Hetzner-separate account. RPO 5min, RTO 30min. Verified restore drill scheduled quarterly. {Items 21, 22, 33 + sre 38}
38. Native partitioning + BRIN on audit_events table from Day 1; pg_partman automation. {Items 27, C6}
39. Break-glass DB access procedure documented (SOC 2 evidence). {Item C7}

**Security (44 items active)**
40. Auth fully delegated to Clerk (Items 1, 2, 4, 34, 46 satisfied via Clerk's HIBP-checked Argon2id + PKCE OAuth + rate limiting + MFA). Verify Clerk implementation matches.
41. Server-side authz on every protected route. BOLA check per route: `assertCanAccess(user, entity)`. {Items 5, 6, 7}
42. RLS + scoped helper as defense in depth. {Item 8}
43. Zod schema validation at trust boundary, allowlist update fields. {Items 9, 14}
44. Parameterized queries via Drizzle ORM only — no template literals into pg. {Item 10}
45. SSRF: deny private IPs in any user-supplied URL (webhook destinations, document URLs). {Item 12}
46. CSP with nonce per-request; sharp/libvips for any image processing. {Items 13, 24}
47. CSPRNG (`crypto.randomBytes`) for all tokens. Password reset tokens hashed at rest. {Items 17, 18}
48. gitleaks pre-commit + GitHub push protection. Secrets via Doppler at runtime; 90d rotation calendar. {Items 19, 20 + devops 24}
49. Helmet + Permissions-Policy + COOP/COEP. CORS allowlist `https://app.hrcompliance.example`. {Items 21, 22}
50. File upload: magic-byte verify, 10MB limit per file, isolated S3 bucket, AV scan via ClamAV. {Item 23}
51. Pino with PII redactor middleware (regex paths). Generic 500 to client. {Items 25, 26}
52. Append-only `audit_events` table for security events. {Item 27}
53. Webhook HMAC-SHA-256 + 300s tolerance + constant-time compare. {Item 29}
54. Snyk in CI: HIGH+CRITICAL with available fix = BLOCK merge. {Item 30}
55. `npm ci` in CI; lockfile committed. {Item 31}
56. Data classification at schema level: column comments tag PII / sensitive. {Item 32}
57. Encryption at rest via Hetzner Storage Box server-side encryption. {Item 33}
58. GDPR Article 15 (export) + Article 17 (delete) endpoints. {Item 40}
59. Cookie consent + pre-consent tracking blocking via Klaro. {Item 41}
60. CSRF tokens for cookie-authenticated state-changing endpoints. {Item 47}
61. DMARC/SPF/DKIM on transactional email (SendGrid + cert verify). {Item 50}
62. SRI on third-party scripts. {Item 51}
63. Test-data PII hygiene gate in CI. {Item 52}
64. **F&D flips Mandatory now (SOC 2 probable):** Pen test scheduled Q4 (security Item 42); DR drill scheduled quarterly (sre Item 38); DAST baseline scan in CI (qa Item 33); break-glass procedure (database C7).

**DevOps (49 items active — see compressed list)**
65. Branch protection + trunk + merge queue + CI on every PR. {1-4}
66. CI cache for deps + build artefacts. {5}
67. Lockfile-frozen reproducible builds. SBOM via syft on each release. {6, 32}
68. OIDC for Hetzner Cloud API auth (no long-lived tokens). {7}
69. Multi-stage Dockerfile, distroless runtime, non-root, read-only root FS. {8, 12}
70. Build-once deploy-many; image signing via cosign + admission verify. {9, 11}
71. Trivy vuln scan in CI; HIGH+CRITICAL = BLOCK. {10}
72. Resource requests/limits on every workload. {13}
73. Distinct probes: liveness < 2s no-DB, readiness DB+queue, startup 60s budget. {14}
74. terminationGracePeriodSeconds: 30, preStop sleep 5s. {15}
75. PodDisruptionBudget minAvailable=1. Rolling deploy maxUnavailable=0 maxSurge=1. {16, 17}
76. Tested rollback < 60s via image-tag swap. Migrations decoupled from app deploy via separate Atlas job. {18, 19}
77. Dev/staging/prod parity from same image; OpenTofu for all infra; remote tfstate with locking + encryption. {20-23}
78. Hetzner Object Storage for off-region encrypted backups. Cross-account key custody. Quarterly restore drill. {25, 26}
79. Private subnets; egress allowlist via Hetzner firewall. {27}
80. TLS termination at Hetzner LB with auto-renewal via cert-manager. {28}
81. Domain registry-lock + low TTL on changing records + MFA on registrar. {29, 52}
82. Cloudflare WAF + DDoS in front of public endpoints. {30}
83. Renovate weekly. {31}
84. Cost alerts: Hetzner cost API + Slack webhook at 80% / 100% / 150% of budget. {34}
85. Separate Hetzner projects per env. CloudTrail-equivalent: Hetzner audit log + structured logs to Better Stack. {35, 36}
86. Pin images by digest, never `:latest`. {37}
87. **Triggered Conditionals:** drift detection (devops 41) for >=2 engineer team; ephemeral preview env per PR (44) for >=3 engineer team. **Skip with ADR:** active-passive failover (40 — single region 99%); pod anti-affinity multi-AZ (38 — Hetzner single-AZ acceptable for 99%); canary releases (39 — small user base, blue/green sufficient).
88. DSN hygiene: build-time vs run-time secrets never conflated. {50}
89. SHA-pinned third-party GitHub Actions. {51}
90. Out-of-band status page on Better Stack (different provider, region, DNS). {53}
91. Feature flag mechanics via Unleash. {49}

**SRE (44 items active — see compressed list)**
92-110. SLIs as ratios per critical user journey (login, dashboard load, save, document upload). SLO 99%, error budget 1%/month, freeze policy codified. Multi-window burn-rate alerts (14.4× × 1h, 6× × 6h). Pino JSON logs with trace-ID + tenant-ID + redacted PII. RED + USE metrics. Histograms (p50/p95/p99). Cardinality budget. OpenTelemetry instrumentation. Symptom-based alerts with runbook URL annotation. Severity tiers P1/P2/P3 codified. Incident command (IC/Comms/Ops). Status page automation tied to alert state. Blameless postmortems with action-item tracker. Liveness < 2s, orchestrator timeout >= 3s. One dashboard per critical user journey. Sentry for centralized errors. Log retention with 90d PII expiration. Region-staggered config rollout. **Triggered Conditionals:** cost anomaly alerts (39); RUM via Sentry Performance (40); source-map upload (41); pager rotation (44); on-call comp policy (45). DR drill scheduled quarterly per F&D flip.

**QA (37 items active — see compressed list)**
111-130. Test pyramid 70/20/10. Tests in same PR as code. PR feedback budget <=10min. Flake budget 1%/30d with 5-day root-cause SLA. >=70% branch coverage gate. AAA structure. Test through public API. Test data builders, never inline literals. <=3 mocks rule. Testcontainers Postgres for integration tests. supertest with `buildApp(deps)`. Per-test DB isolation via transaction-rollback. Schema validation in tests. ManualClock + seedable RNG (mulberry32) with lint enforcement. Doctest runner for examples in docs. Semgrep p/security-audit + custom rules. Snyk + gitleaks gates. axe-core in component + E2E tests. OpenAPI bidirectional conformance tests. **Triggered Conditionals:** anonymization pipeline (29); backward-compat oasdiff gate (30); load testing pre-launch + smoke load (32); DAST baseline scan (33 — F&D flip); synthetic monitors for password-reset/billing (35); WCAG audit (36 if EU public-sector customer signs).

### Items deliberately skipped (with justification)
- architect Item 32 (multi-region active-active): single region eu-central, 99% target. Documented in ADR/0005.
- architect Items 33-35 (CQRS, GraphQL gateway, event sourcing): triggers don't fire at this scale.
- backend Item 32 (streaming responses): no realtime features in scope.
- security Item 35 (NoSQL injection): Postgres-only stack.
- security Item 49 (LLM prompt injection): no AI features in scope.
- devops Items 40, 38, 39 (multi-region failover, pod anti-affinity, canary): documented in ADR/0005.
- devops Item 53 NOT skipped — out-of-band status page on Better Stack still applies for B2B customer audience.

### Cascade risks named (per anti-patterns.md)
- Cascade A (Express tutorial scaffold): mitigated by Fastify + plugin-based middleware + repo-pattern + no `.env` in repo + tenant_id Day 1 + login rate limit (Clerk).
- Cascade B (Stripe webhook integration): mitigated by HMAC verify + idempotent ON CONFLICT + 300s tolerance + audit log.
- Cascade C (migration that took down the database): mitigated by Atlas expand/contract + lock_timeout + CONCURRENTLY indexes + separate migration job + tested rollback.

### Numerical contracts confirmed
Idempotency-Key TTL = 24h. Body hash = SHA-256. Webhook timestamp tolerance = 300s. Liveness < 2s. terminationGracePeriodSeconds = 30s (app shutdown 20s + 10s buffer). preStop sleep = 5s. Secret rotation = 90d. Vuln-scan HIGH+CRITICAL with fix = BLOCK merge.

### Pre-launch self-check
1. ✓ Asked Context Profile clarifying questions (Turn 2).
2. ✓ Justified every skipped Mandatory item (above).
3. ✓ Numerical contracts checked (above).
4. ✓ Anti-pattern screen complete (Cascade A/B/C named).
5. ✓ V1 gaps for this profile: none (b2b-saas-web is the densest profile, no flagged gaps).

Confirm to proceed with scaffolding? Reply `proceed` or call out items to revise.
```

## Turn 5 — User reviews + confirms

```
proceed. before scaffolding: I noticed you assumed Fastify rate-limit plugin
covers per-tenant + per-identity. Confirm the plugin actually supports compound
keys before building.
```

## Turn 6 — Cline validates assumption + executes

Cline:

1. Reads `@fastify/rate-limit` docs (or via the project's context7 MCP if available).
2. Confirms plugin supports `keyGenerator` for compound keys; documents in plan.
3. Begins scaffolding in dependency order: `package.json` → tsconfig → Fastify app skeleton → DI container → repositories → Clerk adapter → first route with idempotency middleware + rate limit + validation + audit log integrated.
4. Stops after each milestone (e.g. "auth integrated", "first CRUD route", "outbox + relay") for user review.

## What this example demonstrates

1. **Profile detection:** Cline picks up `b2b-saas-web` from the user's prompt, loads the profile-loader.
2. **Clarifying questions:** 5 Context Profile fields asked in one round, no iteration. Each question explains *why it matters* (which Mandatory items depend on it).
3. **Plan covers all applicable Mandatory items:** explicit address or explicit skip with justification.
4. **F&D items flip Mandatory now (SOC 2 probable):** instead of retrofitting later when contracts demand it.
5. **Numerical contracts confirmed:** the 8 universal numbers all match the canonical values.
6. **Anti-pattern cascades named:** plan demonstrates which mitigation prevents which cascade.
7. **Pre-launch self-check passed:** Cline checked its own work against the rule's checklist before sending the plan.
8. **User review before code:** scaffolding starts only after explicit confirmation.
9. **Assumption verification:** when user flags an unverified assumption (rate-limit plugin's compound keys), Cline checks docs before building, not after.

## Anti-patterns this prevents

Without `.clinerules` + profile-loader, the same prompt would typically produce:

- Express scaffold (not Fastify) with body-parser
- No idempotency middleware ("we'll add it later")
- No tenant_id column ("we'll multi-tenant later")
- `.env` checked in
- `Math.random()` for tokens
- JWT in localStorage
- No rate limit on /login
- No Idempotency-Key on state-changing routes
- No webhook HMAC verification
- Auto-increment PKs
- `await sleep(1000); retry()` for any retry
- No graceful shutdown
- `npm install` in CI
- No backup encryption-key custody separation
- No CSRF on cookie-auth
- No GDPR delete pipeline despite EU-based prompt

Each of these would be a multi-day-to-multi-week retrofit later. Catching them in the plan, before scaffolding starts, is the entire point of vibecodingisold.

<!-- CLINE example-session.md COMPLETE -->

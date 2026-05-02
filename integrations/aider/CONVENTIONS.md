# CONVENTIONS — vibecodingisold senior-engineering Mandatory Items

Apply vibecodingisold senior-engineering Mandatory Items to all code and plans in this repo. Before drafting any change, list which Mandatory items below apply and confirm each will be honored. If an item does not apply, state explicitly why. Do not silently skip.

These items capture defects that AI coding tools (you) systematically produce by default — the categories are training-data underrepresentation, path-of-least-resistance bias, outdated tutorial preference, implicit-assumption gaps, stack-default mismatch, tutorial-era preference, and context-loss across multi-turn sessions. Treat the list as the negative cases to forbid.

## Numerical contracts (NEVER drift from these values)

| # | Concept | Canonical value |
|---|---|---|
| 1 | Idempotency-Key TTL | 24 hours minimum |
| 2 | Idempotency-Key body-hash algorithm | SHA-256 |
| 3 | Liveness handler timeout | < 2 seconds |
| 4 | terminationGracePeriodSeconds floor | 30s (= app shutdownTimeout 20s + 10s) |
| 5 | preStop sleep (LB deregistration grace) | 5s |
| 6 | Webhook timestamp tolerance | 300 seconds (5 min) |
| 7 | Vuln-scan severity gate (HIGH+CRITICAL with available fix) | BLOCK merge |
| 8 | Secret rotation cadence | 90 days |
| 9 | Active-passive RPO/RTO floor | RPO <= 5 min, RTO <= 30 min |
| 10 | Active-active RPO/RTO floor | RPO < 1 min, RTO <= 5 min |

## Mandatory items (universal — apply to almost any production system)

### Architecture

- Stateless service tier (architect): every request handler replayable on any instance, no module-scope state. Sticky sessions block zero-downtime deploys. (src: architect.md#1)
- UUID v7 primary keys (architect): time-ordered UUID v7, never auto-increment integers, never UUID v4. Auto-increment kills sharding and multi-region writes; v4 destroys index locality. (src: architect.md#2)
- Multi-tenant model decided Day 1 (architect): shared schema + tenant_id column + Postgres RLS unless explicitly justified. Retrofit is a rewrite of every query, cache key, index, and authorization check. (src: architect.md#3)
- Repository pattern wraps every database table (architect): no SQL or ORM calls in route handlers. Read/write split and engine swap are impossible once SQL is welded into controllers. (src: architect.md#4)
- Hexagonal layout (architect): domain core depends on no infrastructure; adapters implement ports for DB, queue, vendors. Without this boundary, tests are impossible and infra decisions infect domain logic. (src: architect.md#5)
- Configuration via env vars validated at startup (architect): typed schema (Zod / pydantic / envalid); missing or invalid value fails boot. Silent missing-config surfaces in production at the worst moment. (src: architect.md#6)
- Pure-core / impure-shell (architect): inject Clock and Random into the domain core, never import Date.now() or Math.random() in business logic. Welds non-determinism into business logic and makes tests flaky-by-design. (src: architect.md#7)
- Idempotency-Key as architectural commitment (architect): every state-changing API accepts Idempotency-Key, key 8-128 chars, body-hash SHA-256, TTL 24h, 409 Problem-Details on conflict. Retrofit cost is exponential — every endpoint and every consumer's retry logic must be re-audited. (src: architect.md#8)
- API versioning Day 1 (architect): URL-prefix /v1 plus deprecation policy with Sunset headers from the start. First breaking change without a version contract orphans every existing client. (src: architect.md#9)
- Sync vs async boundary (architect): every external side effect (email, webhook, search-index, analytics) goes through a queue, never inline in the request handler. One slow downstream brings down the request graph otherwise. (src: architect.md#12)
- Transactional outbox (architect): domain events written in same DB tx as state changes; relay process publishes from outbox table. Direct emit-to-bus loses events on crash and creates dual-write inconsistency. (src: architect.md#13)
- Region-aware data model from Day 1 (architect): every tenant-scoped row carries region_id even on single-region. Adding the column later requires backfilling every PII row. (src: architect.md#19)
- Bulkhead + circuit breaker on every outbound call (architect): separate connection pools per dependency; circuit breaker with explicit fail-mode declared. Without these, a slow Stripe API exhausts the global pool and one downstream brownout cascades into your error budget. (src: architect.md#21+22)
- Build-vs-buy: auth, payments, notifications are bought (architect): wrap each behind a domain-owned port. Rolling your own auth is the highest-CVSS rewrite class; holding card data triggers PCI-DSS Level-1 scope. (src: architect.md#23+24+25)
- Job queue contract (architect): every job durable, idempotent on jobId, observable, with DLQ. Background work as setTimeout is lost on crash and unobservable. (src: architect.md#26)
- Schema-defined contracts at every boundary (architect): Zod in-process, OpenAPI/proto cross-process; never untyped JSON across a trust boundary. Contract drift causes runtime errors that look like data corruption. (src: architect.md#27)
- Kill-switch / runtime feature flag for every state-changing user-visible feature (architect): %-rollout, tenant allowlist, instant 0% kill — no deploy required. Knight Capital 2012 ($440M, 45 min) — without a kill-switch, a bad deploy becomes a customer-bankrupting outage. (src: architect.md#39)

### Backend

- Idempotency-Key middleware on every state-changing route (backend): stores key + SHA-256 body-hash + response, TTL 24h, 409 on body-hash conflict, 60s in-flight reaper. Without it, every retry double-charges, double-creates, double-emails. (src: backend.md#1)
- Schema validation at the boundary, reject unknown fields (backend): Zod / pydantic / typebox; never coerce silently. Coerced unknown fields enable mass-assignment and silent contract drift. (src: backend.md#2)
- Per-call timeout on every outbound call (backend): explicit timeout on every HTTP, DB, queue, cache call. Default Node fetch has no timeout — one slow upstream hangs every request thread. (src: backend.md#3)
- Retries with capped exponential backoff and full jitter (backend): AWS-style sleep = random(0, base * 2^attempt), capped at max-delay and max-attempts. await sleep(1000); retry() creates retry storms that DDoS the upstream during recovery. (src: backend.md#4)
- Cursor-based pagination as default (backend): every list endpoint uses opaque cursor; never OFFSET. OFFSET 50000 scans 50000 rows per page. (src: backend.md#5)
- Hard cap on page size and result-set size (backend): max page size enforced server-side. ?limit=1000000 becomes an unintended DoS otherwise. (src: backend.md#6)
- Filter, sort, projection allowlist enforced server-side (backend): only allowlisted fields. Open filter surfaces enable index abuse, BOLA bypass, PII exfiltration. (src: backend.md#7)
- RFC 9457 Problem Details for every error response (backend): application/problem+json with type, title, status, detail, instance. {error: "msg"} is unparseable for clients. (src: backend.md#9)
- Strict 4xx vs 5xx discipline (backend): validation = 422; auth = 401/403; never 200-with-success-false. Incorrect codes break load-balancer retries and SLO calculations. (src: backend.md#10)
- Rate limiting at the API edge (backend): token-bucket per identity (and per IP for anonymous); RateLimit-* + Retry-After headers; 429 on exhaustion. No rate limit = trivially abusable. (src: backend.md#11)
- Webhook receivers (backend): HMAC verify constant-time + 300s timestamp tolerance + idempotent on event ID + fast 2xx then async work. Without HMAC the endpoint is forgeable; without idempotency the sender's retry creates duplicates. (src: backend.md#12)
- Optimistic locking with version columns (backend): every mutable row has version int; UPDATE includes WHERE version = $expected; 0 rows = 409. Last-write-wins silently destroys concurrent edits. (src: backend.md#14)
- Trace-ID propagation via W3C Trace-Context (backend): traceparent + tracestate; generated at edge if missing; injected into every log. Without it, "find logs for this user request" is grep-the-haystack. (src: backend.md#16)
- Graceful shutdown on SIGTERM (backend): stop accepting new connections, drain in-flight (timeout 20s), close DB/cache/queue; total <30s. Without drain, every rolling deploy drops in-flight requests. (src: backend.md#17)
- Liveness vs readiness probes with distinct semantics (backend): liveness = process responsive (handler <2s, no DB); readiness = ready to serve (checks DB/cache). Conflating causes restart-loops on DB blips. (src: backend.md#18)
- Pre-signed URL uploads to object storage (backend): client uploads directly to S3/GCS; backend never proxies bytes. Proxying multi-MB burns request threads and bandwidth. (src: backend.md#22)
- Body size limits per route (backend): per-route maxBodySize (1MB JSON default, 10MB multipart); reject 413. Default Express 1mb is global and often misused; oversized JSON is a memory-DoS vector. (src: backend.md#23)
- Request-deadline propagation via AbortSignal (backend): inbound deadline threaded through every downstream call; cancellable end-to-end. Cancelled inbound continues consuming DB and downstream resources otherwise. (src: backend.md#24)
- N+1 prevention via DataLoader batching (backend): batch loader per entity type; CI test asserts no N+1 on critical reads. N+1 is the #1 cause of database-tier overload. (src: backend.md#21)
- ReDoS / catastrophic-backtracking protection (backend): RE2 or equivalent linear-time engine; ban (a+)+$ patterns. Cloudflare 2019-07-02 (~30 min global) — single regex froze the entire service. (src: backend.md#38)
- Tenant-scoped cache keys (backend): every cache key prefixed with tenant_id; cross-tenant cache-leak fuzz test. A single missing prefix leaks one tenant's data into another's response — GDPR breach. (src: backend.md#39)

### Database

- Time-ordered UUID v7 primary keys (database): no auto-increment integers, no UUID v4. v4 destroys insert performance at scale. (src: database.md#1)
- TIMESTAMPTZ for all timestamps, UTC at rest (database): never TIMESTAMP without TZ. TIMESTAMP-without-TZ silently shifts on server-TZ change and DST. (src: database.md#2)
- Audit columns on every table (database): created_at, updated_at, created_by, updated_by; updated_at maintained by trigger. "When did this row change?" is unanswerable post-hoc otherwise. (src: database.md#3)
- Soft delete with deleted_at and partial indexes (database): deleted_at TIMESTAMPTZ NULL; partial indexes WHERE deleted_at IS NULL. Hard DELETE is irreversible; soft delete supports undo, audit, compliance review. (src: database.md#4)
- Forward-only migrations with expand/contract (database): every migration forward-only; expand → migrate (dual-write) → contract. Reverse migrations are nearly always destructive. (src: database.md#5)
- Zero-downtime ALTER discipline (database): forbid ADD COLUMN NOT NULL DEFAULT (rewrites whole table on PG <11), ALTER TYPE, RENAME COLUMN; each has a documented zero-downtime replacement. Naive ALTER on a 100M-row table locks for hours. (src: database.md#6)
- CREATE INDEX CONCURRENTLY for all production indexes (database): never the blocking variant. CREATE INDEX takes ACCESS EXCLUSIVE lock — every write blocks. (src: database.md#7)
- Foreign keys with explicit ON DELETE behavior (database): CASCADE / SET NULL / RESTRICT / NO ACTION declared, no defaults. Defaults differ subtly between Postgres and MySQL InnoDB. (src: database.md#8)
- Multi-tenancy: tenant_id on Day 1 + Postgres RLS (database): RLS enabled on every tenant-scoped table; policies enforce tenant_id = current_setting('app.tenant_id'). Application-only enforcement misses one query and leaks tenant data. (src: database.md#9+10)
- Connection pooling via PgBouncer in transaction mode (database): app pool sized to handle bursts; no session-level features. Postgres connections cost ~10MB each; 1000 client conns without pooling = 10GB RAM. (src: database.md#11)
- READ COMMITTED default, SERIALIZABLE for invariants, deadlock retries (database): SQLSTATE 40001 retry loop. Without retries, SERIALIZABLE deadlocks surface as random 500s; without SERIALIZABLE, race conditions corrupt invariants. (src: database.md#12)
- Statement and idle-in-transaction timeouts (database): statement_timeout 30s, idle_in_transaction_session_timeout 60s, lock_timeout 5s. Without timeouts, one stuck query locks writes indefinitely and prevents autovacuum. (src: database.md#13)
- Keyset (cursor) pagination, never OFFSET (database): WHERE (sort_key, id) > (last_sort_key, last_id) ORDER BY sort_key, id LIMIT n. OFFSET 100000 reads 100000 rows per page. (src: database.md#16)
- Database-level constraints over application validation (database): NOT NULL, CHECK, UNIQUE, EXCLUDE in schema. Application-only checks miss every direct-SQL ETL and every other service. (src: database.md#23)
- Idempotent INSERTs via ON CONFLICT and unique constraints (database): INSERT ... ON CONFLICT (idempotency_key) DO NOTHING/UPDATE. Application-side check-then-insert has a race; ON CONFLICT is atomic. (src: database.md#24)
- Backup strategy with verified restore (database): daily logical + continuous WAL; encrypted at rest; quarterly restore drill. GitLab 2017-01-31 (6h data loss): all five backup mechanisms broken at once; only restore drills catch this. (src: database.md#21)
- Point-in-time recovery via WAL archiving with RPO target (database): RPO documented (e.g., <=5 min); restore-to-timestamp tested. Daily backup + no WAL = up to 24h data loss on corruption. (src: database.md#22)
- Per-statement lock_timeout and migration-tool lock discipline (database): every migration sets lock_timeout (e.g., 5s); migration tool fails fast. GitHub 2018-10-21 (24h+) — long-held lock during migration cascaded into multi-hour outage. (src: database.md#31)
- Backup encryption-key custody separation (database): backup keys held in separate AWS account / KMS / cloud than production; ransomware-survivable. Code Spaces 2014 — attacker compromised production AND backups in same blast radius; company shut down. (src: database.md#33)

### Security

- Argon2id password hashing with ASVS V2.4 parameters (security): m=19MiB, t=2, p=1 minimum; never bcrypt for new code, never SHA-* for passwords. SHA-256(password) is crackable at billions/sec on consumer GPUs. (src: security.md#1)
- OAuth 2.1 with PKCE on every authorization-code flow (security): no implicit flow. Implicit deprecated by OAuth 2.1; PKCE blocks code-interception attacks. (src: security.md#2)
- Session cookie attributes (security): HttpOnly + Secure + SameSite=Strict (or Lax + CSRF token) + host-only + short Max-Age. Default cookies are XSS-readable, sniffable, CSRF-vulnerable. (src: security.md#3)
- Login rate limiting per-IP and per-account (security): per-IP burst + per-account exponential delay; CAPTCHA escalation; lockout that doesn't enable account-DoS. Snowflake 2024 / Twilio Authy 2024 — credential stuffing is the #1 ATO vector. (src: security.md#4)
- Server-side authorization on every protected request (security): no client-side-only checks; no "trusted" header bypass. Client-side authorization is trivially bypassed via curl. (src: security.md#5)
- Object-level authorization / BOLA prevention (security): every resource access checks resource.owner == current_user (or tenant equivalent); never trust route param. OWASP API Top 10 #1 — most-exploited modern API vulnerability. (src: security.md#6)
- Schema-based input validation at trust boundary (security): allowlist not denylist; reject unknown fields. Without it, every handler is its own injection surface. (src: security.md#9)
- Parameterized queries / ORM-managed SQL (security): every query uses parameter binding; no string interpolation. MOVEit 2023 (CVE-2023-34362) — vendor-side string interpolation in SQL caused mass data breach. (src: security.md#10)
- OS command-injection prevention (security): execFile(cmd, [args]); never exec(string); never shell-quote user input. exec with user input = trivial RCE. (src: security.md#11)
- SSRF prevention (security): deny private IPs (RFC 1918, link-local, loopback); IMDSv2 only; allowlist destinations; re-validate redirects. Capital One 2019 (~$190M, 100M records) — SSRF → IMDS → privileged role. (src: security.md#12)
- XSS prevention with context-aware encoding + CSP (security): script-src 'self' 'nonce-...'; never dangerouslySetInnerHTML without sanitization. Stored XSS leads directly to ATO and data exfiltration. (src: security.md#13)
- Mass assignment / over-posting prevention (security): allowlist updateable fields per endpoint; never User.update(req.body). Mass assignment lets users escalate role: "admin" by adding a field. (src: security.md#14)
- TLS 1.3 minimum, HSTS preload, modern ciphers (security): TLS 1.0/1.1 deprecated since 2020; weak suites enable downgrade. (src: security.md#15)
- JWT pitfalls (security): alg allowlist (no none, no symmetric/asymmetric confusion), aud/iss enforcement, signature verified before claim parsing, short expiry. Every classic JWT attack is still in tutorials. (src: security.md#16)
- CSPRNG for all security tokens (security): crypto.randomBytes (Node), secrets (Python), crypto/rand (Go); never Math.random(). Math.random is predictable; predicting a session token = ATO. (src: security.md#17)
- No secrets in repo + secret manager at runtime (security): gitleaks pre-commit + GitHub push protection; AWS Secrets Manager / GCP Secret Manager / Vault loaded via IAM at boot; never .env in prod. 90-day rotation cadence. Toyota 2023 (300k credentials) — DSN baked into config leaked publicly. (src: security.md#19+20)
- Security headers (security): Helmet defaults + Permissions-Policy + COOP + COEP + CORP. Each missing header is a known attack class (clickjacking, MIME-sniff, Spectre). (src: security.md#21)
- CORS allowlist with explicit origins; never `*` with credentials (security): credentials: true requires single named origin per request. Browsers reject `*` + credentials but tutorials still show it. (src: security.md#22)
- File upload validation (security): magic-byte sniffing not just extension; size limit per type; isolated bucket; AV scan if untrusted source. Upload-as-vector-for-RCE has been the dominant exploit class for a decade. (src: security.md#23)
- Image processing via library bindings, never shell to ImageMagick (security): sharp / libvips. ImageTragick 2016 + ImageMagick CVE history is enormous. (src: security.md#24)
- Structured logging with PII/secret redaction at logger layer (security): redact known sensitive keys (password, token, authorization, credit-card, SSN); never log raw req body. Once PII hits log storage, GDPR right-to-erasure is a compliance nightmare. (src: security.md#25)
- Generic 500 to client, full trace server-side only (security): client gets opaque error ID + generic message; full stack logged server-side keyed by ID. Stack traces leak paths, package versions, query shapes. (src: security.md#26)
- Append-only audit log for security events (security): auth events, permission changes, admin actions; tamper-evident hash chain optional. Without it, post-incident "who did what when" is unanswerable. (src: security.md#27)
- Webhook signature verification (security): HMAC-SHA-256 over body+timestamp; constant-time compare; 300s tolerance; reject without sig. Without HMAC the webhook is forgeable; without timestamp it's replayable. (src: security.md#29)
- Dependency vulnerability scanning in CI with severity gate (security): Snyk / Trivy / npm audit on every PR; HIGH+CRITICAL with available fix BLOCKS merge; CRITICAL without fix blocks until exception ticket (14-day SLA); MEDIUM auto-PR via Renovate. (src: security.md#30)
- Lockfile discipline and reproducible installs (security): npm ci / pnpm install --frozen-lockfile / pip install --require-hashes. npm install resolves new versions silently — transitively-malicious packages can land between local and CI. (src: security.md#31)
- Encryption at rest for sensitive data (security): AES-256-GCM via cloud KMS; envelope encryption (DEK + KEK). Storage compromise without encryption = full data leak. (src: security.md#33)
- MFA support: TOTP minimum, recovery codes, step-up for admin (security): TOTP (RFC 6238) Day 1; recovery codes; step-up MFA for admin actions. Snowflake 2024 — non-MFA accounts were the breach vector. (src: security.md#34)
- Compromised-password check on register/reset (security): HIBP k-anonymity API; reject if found. Snowflake 2024 / Twilio Authy 2024 — pre-compromised passwords drive credential stuffing. (src: security.md#46)
- HTTP request smuggling, host-header, cache-key hardening (security): reject conflicting Content-Length / Transfer-Encoding; canonicalize Host; explicit cache key per route. HTTP smuggling enables full bypass of security controls. (src: security.md#48)
- DMARC + SPF + DKIM email authentication (security): DMARC p=reject after monitoring; subdomain policy; report-uri. Without all three, your domain is spoofable for phishing; deliverability tanks. (src: security.md#50)
- Subresource Integrity (SRI) for third-party scripts/stylesheets (security): integrity="sha384-..." + crossorigin="anonymous". Polyfill.io 2024 — third-party CDN hijacked, served malware to thousands of sites. (src: security.md#51)
- Test-data PII hygiene (security): no production data in dev/staging/test; anonymization pipeline or synthetic data. Production PII in dev = GDPR breach. (src: security.md#52)

### DevOps / Platform

- Branch protection on default branch (devops): required reviews, required status checks, no force-push, no direct push. Without it, a single git push --force destroys history. (src: devops.md#1)
- CI on every PR + push to default (devops): lint, typecheck, unit + integration, build, security scans; fail-fast. Without CI on PR, broken main becomes routine. (src: devops.md#4)
- OIDC / Workload Identity for CI cloud auth (devops): no long-lived access keys in CI secrets. CircleCI 2023-01 — token theft turned into multi-customer cloud compromise. (src: devops.md#7)
- Multi-stage Dockerfile with minimal runtime base + non-root (devops): distroless / slim; readOnlyRootFilesystem: true; capabilities.drop: [ALL]; runAsNonRoot: true. Bloated images = larger attack surface; container escape often requires write to root FS. (src: devops.md#8+12)
- Build-once, deploy-many (devops): single image artefact promoted unchanged through staging → prod via tag/digest. Rebuilding per environment introduces drift. (src: devops.md#9)
- Image vulnerability scan in CI with severity-gated blocking (devops): Trivy / Grype; HIGH+CRITICAL with available fix BLOCKS merge. (src: devops.md#10)
- Image signing with Sigstore/cosign + admission verification (devops): Kyverno / Connaisseur rejects unsigned. SolarWinds 2020 — unsigned-image deploys enable supply-chain compromise. (src: devops.md#11)
- Resource requests and limits set on every workload (devops): both CPU and memory; HPA targets based on requests. Without limits, one runaway pod evicts neighbors. (src: devops.md#13)
- Distinct liveness, readiness, startup probes — correctly tuned (devops): Liveness timeoutSeconds>=3, Readiness timeoutSeconds=2, Startup failureThreshold * periodSeconds >= 60s. Mistuned probes cause restart-loops or traffic-before-warm. (src: devops.md#14)
- Graceful shutdown manifest tuning (devops): terminationGracePeriodSeconds >=30s; preStop sleep 5s for LB deregistration. (src: devops.md#15)
- PodDisruptionBudget on every replicated workload (devops): minAvailable / maxUnavailable. Without PDB, node drain takes the entire deployment offline at once. (src: devops.md#16)
- Zero-downtime rolling deploy with health-gate (devops): maxUnavailable=0 or 1, maxSurge>=1; readiness gate before old pods drain. Without health-gated rollout, a bad image replaces healthy pods and serves errors. (src: devops.md#17)
- Tested rollback under 60 seconds (devops): rollback = artefact-swap (kubectl rollout undo), not commit revert; quarterly drill. Knight Capital 2012 — without fast rollback, every minute compounds damage. (src: devops.md#18)
- Database migrations decoupled from app deploy (devops): expand/contract; migration runs as Job before deploy, not in-deploy. Embedded migration ties rollback to schema change — both must reverse together. (src: devops.md#19)
- All infrastructure in Terraform/OpenTofu/Pulumi (devops): no click-ops in console. AWS S3 2017-02-28 (4h) — typo in console command with no review took down half the internet. (src: devops.md#21)
- Cloud secret manager at runtime (devops): loaded via IAM at boot; never baked into images, env files in repo, or CI logs. Toyota 2023 — DSN baked into image leaked publicly. (src: devops.md#24)
- Encrypted off-region database backups (devops): daily backup + continuous WAL; AES-256-GCM via KMS; replicated to different region; documented RPO/RTO; quarterly restore drill. GitLab 2017-01-31. (src: devops.md#25+26)
- Private subnets for compute, public only for ingress (devops): explicit egress controls (NAT + VPC endpoints). Default VPC layouts expose RDS / EKS to the public internet. (src: devops.md#27)
- TLS termination at edge with automated cert renewal (devops): ACM / Let's Encrypt with cert-manager; expiry monitoring. Manual cert renewal is a top-5 cause of unplanned outages. (src: devops.md#28)
- WAF + provider-managed DDoS in front of all public endpoints (devops): AWS WAF / Cloudflare / Cloud Armor with OWASP rules. Without WAF, every public endpoint absorbs every spray-and-pray scanner. (src: devops.md#30)
- Separate cloud accounts per environment (devops): prod / staging / dev as separate AWS Accounts under an Organization. Single-account = blast radius is the entire company. (src: devops.md#35)
- No `:latest` tag in production (devops): pin by digest @sha256:...; CI fails if `:latest` referenced. Makes deploys non-reproducible. (src: devops.md#37)
- Pinned third-party GitHub Actions (devops): SHA-pin every third-party action; allowlist of publishers. tj-actions/changed-files 2025-03 (~23k repos) — supply-chain via tag re-pointing. (src: devops.md#51)
- Out-of-band status page on different provider/region/DNS (devops): pre-written incident templates. AWS us-east-1 outages — status page on the same infra is invisible during the outage. (src: devops.md#53)

### Site Reliability

- SLIs as ratios over valid events per critical user journey (sre): SLI = good_events / valid_events; per journey not per service. Per-service SLIs miss the user-visible composite. (src: sre.md#1)
- SLO targets grounded in user expectation (sre): documented rationale; not arbitrary 99.99%. 99.99% costs 10x more than 99.9% with often no user benefit. (src: sre.md#2)
- Multi-window multi-burn-rate alerts on every SLO (sre): fast-burn (1h @ 14.4x) AND slow-burn (6h @ 6x). Single-window alerts either page constantly or miss outages. (src: sre.md#4)
- Structured single-line JSON logs only (sre): logger lib enforces; no console.log strings. Multi-line/unstructured logs are unparseable by aggregators. (src: sre.md#6)
- Trace-ID and span-ID in every log line (sre): logger middleware reads W3C Trace-Context, injects trace_id and span_id. Without correlation, distributed-system debugging is grep-the-haystack. (src: sre.md#8)
- Tenant-ID + user-ID in business logs with codified PII redaction (sre): hashed if PII concern; redact known sensitive keys at logger layer. (src: sre.md#9)
- RED metrics + USE metrics + histograms for latency (sre): rate/errors/duration per service per endpoint; util/sat/errors per resource; p50/p95/p99 not means. Mean latency hides the tail. (src: sre.md#10+11+12)
- Cardinality budget per metric (sre): no user_id/request_id as label; bounded label values; budget documented. Unbounded cardinality explodes Prometheus / DataDog cost. (src: sre.md#13)
- Symptom-based alerts (user impact), not cause-based (sre): "checkout error rate >1%" not "CPU >80%". CPU >80% during traffic spike is not an incident. (src: sre.md#17)
- Every alert has a runbook URL annotation (sre): CI test rejects alerts without one. 3am page without a runbook = MTTR hours. (src: sre.md#18)
- Quarterly alert review to kill noisy alerts (sre): firing >5x/week without action = delete or fix. Alert fatigue is the #1 cause of missed incidents. (src: sre.md#20)
- Incident command structure with explicit IC / Comms / Ops roles (sre): documented; rotation. Unstructured response = single hero burns out, communication drops, customers hear silence. (src: sre.md#22)
- Blameless postmortem with action-item tracker (sre): tracked to closure. Un-tracked actions = same incident next quarter. (src: sre.md#24)
- Centralized error aggregator with release + trace context (sre): Sentry / Rollbar; release tagging, source map upload. Without aggregation, "top error this week" requires log archaeology. (src: sre.md#33)
- Region-staggered config and control-plane rollout (sre): never simultaneous to all regions. Datadog 2023-03 — systemd update broke 5 regions simultaneously because rolled out in parallel. (src: sre.md#47)

### Quality / Testing

- Test pyramid baseline ~70/20/10 with per-layer time budgets (qa): CI fails if budget breached. Inverted pyramids blow CI budget. (src: qa.md#1)
- Tests live in same PR as the code they cover (qa): no follow-up; CI fails if uncovered new branches. Follow-up tests never come. (src: qa.md#2)
- PR feedback budget: unit + integration <= 10 min (qa): parallelize / split / quarantine. Above 10 min, devs context-switch and lose feedback discipline. (src: qa.md#4)
- Flake budget: tracked, retry-once, quarantine-with-SLA (qa): auto-retry once; flaky test moves to quarantine with 7-day root-cause SLA. Tolerated flakes destroy trust ("just rerun it"). (src: qa.md#5)
- Branch coverage gate >=70% with fail-on-decline (qa): any PR that lowers coverage blocks. Line coverage misses branches; decline gate prevents slow erosion. (src: qa.md#6)
- Integration tests against real Postgres via Testcontainers (qa): same engine + version as production; never mock the DB; never SQLite-as-mock. Mocked DB hides real query bugs. (src: qa.md#11)
- Per-test database isolation (qa): transaction-rollback or table-truncate; never shared mutable state. Shared state = test order dependency = flake. (src: qa.md#13)
- Inject the clock; never read Date.now() directly (qa): tests advance synthetic clock; production uses real clock. Date.now() in tests = flaky around DST, midnight, leap seconds. (src: qa.md#21)
- Seedable RNG; never call Math.random() (qa): tests use deterministic seed; production seed from CSPRNG. (src: qa.md#22)
- SAST runs in PR pipeline (qa): Semgrep / CodeQL; HIGH/CRITICAL blocks merge. SAST catches injection / auth / crypto bugs that humans miss. (src: qa.md#24)
- Secret scanning runs pre-commit and in CI (qa): gitleaks / trufflehog; rotation runbook attached. Pre-commit catches before push; CI catches when pre-commit was bypassed. (src: qa.md#26)
- OpenAPI/JSON-Schema as source of truth, bidirectional conformance tests (qa): handler matches spec; client matches spec. Drift between spec and implementation is the #1 source of partner-integration breakage. (src: qa.md#28)

## Anti-patterns to refuse explicitly

The following are LLM-default outputs that violate one or more items above. Refuse to emit them; if asked, explain which item forbids the pattern.

- `Math.random()` for any security-relevant value — use CSPRNG (security#17).
- `await sleep(1000); retry()` — use capped exponential backoff with full jitter (backend#4).
- Bare `fetch(url)` without timeout — wrap in AbortController with explicit timeout (backend#3).
- `OFFSET 50000` for pagination — use keyset/cursor pagination (backend#5, database#16).
- `.env` checked into the repo — use cloud secret manager at runtime (security#19+20, devops#24).
- JWT in localStorage — HttpOnly Secure SameSite cookie for session tokens (security#3+19).
- `SHA-256(password)` — Argon2id with ASVS V2.4 parameters (security#1).
- `Object.assign(user, req.body)` — allowlist updateable fields (security#14).
- `db.query("SELECT ... " + userInput)` — parameterized queries (security#10).
- `exec(cmd_with_user_input)` — execFile with array args (security#11).
- `Access-Control-Allow-Origin: *` with credentials — explicit origin allowlist (security#22).
- `dangerouslySetInnerHTML` without sanitization — context-aware encoding + CSP (security#13).
- `body-parser` (deprecated since Express 4.16, 2017) — use built-in `express.json()` (backend#23).
- `process.exit(0)` to "shut down cleanly" — graceful shutdown with drain (backend#17).
- `npm install` in CI — `npm ci` for reproducible installs (security#31).
- `:latest` Docker tag in production — pin by digest @sha256:... (devops#37).
- ALTER TABLE ... ADD COLUMN NOT NULL DEFAULT — rewrites whole table on PG <11; use expand/contract (database#5+6).
- CREATE INDEX (non-concurrent) on production — ACCESS EXCLUSIVE lock; use CONCURRENTLY (database#7).
- Catch-all error handler returning 200 with `{success: false}` — strict 4xx/5xx discipline (backend#10).
- Single `/health` endpoint that checks DB — separate liveness (cheap) from readiness (DB-aware) (backend#18, sre#26+27).
- `Date.now()` directly in business logic — inject Clock (architect#7, qa#21).
- Missing `tenant_id` predicate on a query in a multi-tenant table — RLS catches it but the query itself is wrong (database#9+10, backend#39).
- Bare `0 2 * * *` cron in local time — use UTC-fixed schedule, account for DST.
- `console.log("user", user)` — structured logger with PII redaction (sre#6, security#25).
- HTTP webhook handler that processes synchronously and may take >5s — fast 2xx then async (backend#12).
- Cookie-authenticated state-changing endpoint without CSRF token — SameSite alone insufficient (security#47).

## Reference

For profile-specific filtering — which Conditional items always trigger for B2B SaaS vs B2C vs mobile vs AI-wrapper vs marketplace vs internal-tool — see `vibecodingisold-profile-<type>.md` in this repo, or fetch from `core/profiles/<type>.md` in the vibecodingisold repo. The profile variants in `integrations/aider/profile-variants/` are pre-filtered Aider-ready CONVENTIONS files — pick one matching your project type and use it instead of this universal file.

For the full long-form item list (314 items across 7 roles, with Tier-1 source citations), see `core/PLAN-REQUIREMENTS.template.md` in the vibecodingisold repo. For 58 cross-cutting AI-default anti-patterns and the three failure cascades they chain into, see `core/anti-patterns.md`.

<!-- AIDER CONVENTIONS.md COMPLETE -->

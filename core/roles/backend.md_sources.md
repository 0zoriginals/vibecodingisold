# Sources cited — backend.md

## Tier 1

### AWS Builders Library

- <https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/> — "Timeouts, retries, and backoff with jitter" (Marc Brooker) — used in items: 3, 4, 24, 26
- <https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/> — AWS Architecture Blog: "Exponential Backoff and Jitter" (Marc Brooker) — used in items: 4
- <https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/> — "Making retries safe with idempotent APIs" (Malcolm Featonby) — used in items: 1
- <https://aws.amazon.com/builders-library/avoiding-fallback-in-distributed-systems/> — "Avoiding fallback in distributed systems" — used in items: 14, 19, 26, 28, 34
- <https://aws.amazon.com/builders-library/challenges-with-distributed-systems/> — "Challenges with distributed systems" (Jacob Gabrielson) — used in items: 19
- <https://aws.amazon.com/builders-library/implementing-health-checks/> — "Implementing health checks" (David Yanacek) — used in items: 18
- <https://aws.amazon.com/builders-library/going-faster-with-continuous-delivery/> — "Going faster with continuous delivery" — used in items: 17
- <https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/> — "Avoiding insurmountable queue backlogs" — used in items: 13, 30, 35, 37
- <https://aws.amazon.com/builders-library/using-load-shedding-to-avoid-overload/> — "Using load shedding to avoid overload" — used in items: 11, 27, 36
- <https://aws.amazon.com/builders-library/reliability-and-constant-work/> — "Reliability, constant work, and a good cup of coffee" — used in items: 13, 34
- <https://aws.amazon.com/builders-library/caching-challenges-and-strategies/> — "Caching challenges and strategies" (Yan Cui) — used in items: 21, 33, 39
- <https://aws.amazon.com/builders-library/workload-isolation-using-shuffle-sharding/> — "Workload isolation using shuffle-sharding" (Colm MacCárthaigh) — used in items: 37, 39

### Google SRE Library

- <https://sre.google/sre-book/addressing-cascading-failures/> — Site Reliability Engineering Ch. 22 — used in items: 3, 4, 10, 18, 24, 26, 28, 37
- <https://sre.google/sre-book/handling-overload/> — Site Reliability Engineering Ch. 21 — used in items: 13, 35, 36
- <https://sre.google/workbook/canarying-releases/> — SRE Workbook Ch. 16 — used in items: 16

### Stripe Engineering & Docs

- <https://stripe.com/blog/idempotency> — Stripe Engineering: "Designing robust and predictable APIs with idempotency" — used in items: 1
- <https://stripe.com/blog/rate-limiters> — Stripe Engineering: "Scaling your API with rate limiters" — used in items: 11
- <https://docs.stripe.com/api/idempotent_requests> — Stripe API: "Idempotent requests" / "Network retries and idempotency" — used in items: 19
- <https://docs.stripe.com/api/versioning> — Stripe API: "Versioning" — used in items: 15
- <https://docs.stripe.com/api/pagination> — Stripe API: "Pagination" — used in items: 5, 6
- <https://docs.stripe.com/webhooks> — Stripe: "Webhooks" / "Verify webhook signatures" — used in items: 12, 30
- <https://docs.stripe.com/api> — Stripe API Reference (response shape conventions) — used in items: 8

### GitHub Docs

- <https://docs.github.com/en/rest/guides/using-pagination-in-the-rest-api> — "Using pagination in the REST API" — used in items: 5, 6
- <https://docs.github.com/en/rest> — GitHub REST API documentation (envelope conventions) — used in items: 8
- <https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries> — "Validating webhook deliveries" — used in items: 12
- <https://docs.github.com/en/webhooks/about-webhooks> — "About webhooks" — used in items: 30

### Shopify

- <https://shopify.dev/docs/api/usage/bulk-operations/queries> — Shopify: "Bulk operations" — used in items: 20
- <https://shopify.dev/docs/apps/build/webhooks/subscribe/https> — Shopify: webhook subscription docs — used in items: 12

### Cloudflare

- <https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/> — Cloudflare blog: "Details of the Cloudflare outage on July 2, 2019" (John Graham-Cumming) — used in items: 38
- <https://blog.cloudflare.com/counting-things-a-lot-of-different-things/> — Cloudflare blog: rate limiting fundamentals — used in items: 11
- <https://blog.cloudflare.com/preventing-malicious-request-loops/> — Cloudflare blog: defense-in-depth body size limits — used in items: 23
- <https://blog.cloudflare.com/slow-loris-attack/> — Cloudflare blog: Slowloris-class mitigation — used in items: 27
- <https://blog.cloudflare.com/how-to-stop-running-out-of-ephemeral-ports-and-start-to-love-long-lived-connections/> — Cloudflare blog: connection management — used in items: 27
- <https://developers.cloudflare.com/r2/api/s3/presigned-urls/> — Cloudflare R2: presigned URLs (S3-compatible) — used in items: 22
- <https://developers.cloudflare.com/network/websockets/> — Cloudflare: WebSocket / SSE behind Cloudflare — used in items: 32

### Notion / Netflix / Discord

- <https://www.notion.com/blog/sharding-postgres-at-notion> — Notion Engineering: "Sharding Postgres at Notion" — used in items: 21
- <https://www.notion.com/blog/topic/tech> — Notion Engineering blog (multi-tenant cache discipline reference) — used in items: 39
- <https://stackstatus.tumblr.com/post/147710624694/outage-postmortem-july-20-2016> — StackOverflow Engineering: "Outage Postmortem - July 20, 2016" (ReDoS) — used in items: 38
- <https://netflixtechblog.com/making-the-netflix-api-more-resilient-a8ec62159c2d> — Netflix TechBlog: "Making the Netflix API more resilient" (Hystrix) — used in items: 28
- <https://netflixtechblog.medium.com/performance-under-load-3e6fa9a60581> — Netflix TechBlog: "Performance Under Load" — used in items: 36

### RFCs and IETF drafts

- <https://www.rfc-editor.org/rfc/rfc9110.html> — RFC 9110: HTTP Semantics — used in items: 10, 25
- <https://www.rfc-editor.org/rfc/rfc9110.html#name-status-codes> — RFC 9110 §15 (status codes) — used in items: 10
- <https://www.rfc-editor.org/rfc/rfc9110.html#status.202> — RFC 9110 §15.3.3 (202 Accepted) — used in items: 31
- <https://www.rfc-editor.org/rfc/rfc9110.html#name-representation-data> — RFC 9110 §8 (Representation Data) — used in items: 25
- <https://www.rfc-editor.org/rfc/rfc9111.html> — RFC 9111: HTTP Caching — used in items: 33
- <https://www.rfc-editor.org/rfc/rfc5861.html> — RFC 5861: Cache-Control extensions for stale content — used in items: 33
- <https://www.rfc-editor.org/rfc/rfc9457.html> — RFC 9457: Problem Details for HTTP APIs — used in items: 2, 9
- <https://www.rfc-editor.org/rfc/rfc4918.html> — RFC 4918: WebDAV (§13 207 Multi-Status) — used in items: 20
- <https://www.rfc-editor.org/rfc/rfc7644.html#section-3.7> — RFC 7644: SCIM 2.0 Bulk Operations — used in items: 20
- <https://www.rfc-editor.org/rfc/rfc8288.html> — RFC 8288: Web Linking — used in items: 15
- <https://www.rfc-editor.org/rfc/rfc8594.html> — RFC 8594: The Sunset HTTP Header Field — used in items: 15
- <https://www.rfc-editor.org/rfc/rfc9745.html> — RFC 9745: The Deprecation HTTP Response Header Field — used in items: 15
- <https://www.rfc-editor.org/rfc/rfc6455.html> — RFC 6455: The WebSocket Protocol — used in items: 32
- <https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/> — IETF draft: "The Idempotency-Key HTTP Header Field" — used in items: 1
- <https://datatracker.ietf.org/doc/draft-ietf-httpapi-ratelimit-headers/> — IETF draft: "RateLimit header fields for HTTP" — used in items: 11

### Standards bodies (W3C, WHATWG, OpenTelemetry)

- <https://www.w3.org/TR/trace-context/> — W3C Recommendation: Trace Context — used in items: 16
- <https://opentelemetry.io/docs/specs/otel/context/> — OpenTelemetry specification: Context Propagation — used in items: 16
- <https://html.spec.whatwg.org/multipage/server-sent-events.html> — WHATWG: Server-Sent Events — used in items: 32

### OWASP

- <https://owasp.org/API-Security/editions/2023/en/0x11-t10/> — OWASP API Security Top 10 (2023) — used in items: 2, 9
- <https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/> — API1: Broken Object Level Authorization — used in items: 7
- <https://owasp.org/API-Security/editions/2023/en/0xa3-broken-object-property-level-authorization/> — API3: Broken Object Property Level Authorization — used in items: 7
- <https://owasp.org/API-Security/editions/2023/en/0xa4-unrestricted-resource-consumption/> — API4: Unrestricted Resource Consumption — used in items: 6, 23
- <https://owasp.org/API-Security/editions/2023/en/0xa8-security-misconfiguration/> — API8: Security Misconfiguration — used in items: 9
- <https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html> — OWASP REST Security Cheat Sheet — used in items: 2, 25
- <https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html> — OWASP HTTP Headers Cheat Sheet — used in items: 25
- <https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html> — OWASP SSRF Prevention Cheat Sheet — used in items: 30
- <https://owasp.org/www-community/attacks/Regular_expression_Denial_of_Service_-_ReDoS> — OWASP: "Regular expression Denial of Service (ReDoS)" — used in items: 38

### DDIA & 12-Factor

- DDIA Ch. 5: Replication / consistency — used in items: 5, 39, 40
- DDIA Ch. 7: Transactions (Lost-update prevention via Compare-and-set) — used in items: 14
- DDIA Ch. 8: The Trouble with Distributed Systems (locks, leases, fencing tokens) — used in items: 29
- DDIA Ch. 11: Stream Processing (exactly-once, log-based brokers, outbox) — used in items: 34
- <https://12factor.net/disposability> — The Twelve-Factor App: IX. Disposability — used in items: 17

### Vendor / Platform Documentation

- <https://www.postgresql.org/docs/current/runtime-config-client.html> — PostgreSQL: Statement Behavior (`statement_timeout`) — used in items: 3
- <https://www.postgresql.org/docs/current/functions-admin.html#FUNCTIONS-ADMIN-BACKUP> — PostgreSQL: System Administration Functions (`pg_current_wal_lsn`, `pg_last_wal_replay_lsn`) — used in items: 40
- <https://www.postgresql.org/docs/current/hot-standby.html> — PostgreSQL: Hot Standby (replica replay semantics) — used in items: 40
- <https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_ReadRepl.html> — AWS RDS User Guide: "Working with read replicas" (replica lag) — used in items: 40
- <https://github.com/google/re2/wiki/Syntax> — Google RE2: syntax + linear-time guarantee — used in items: 38
- <https://www.postgresql.org/docs/current/explicit-locking.html> — PostgreSQL: Explicit Locking (advisory locks, FOR UPDATE) — used in items: 14
- <https://www.postgresql.org/docs/current/libpq-exec.html> — PostgreSQL: parameterized queries — used in items: 7
- <https://nodejs.org/api/globals.html#class-abortsignal> — Node.js: AbortSignal — used in items: 24
- <https://nodejs.org/api/http.html#serverkeepalivetimeout> — Node.js: HTTP Server timeouts — used in items: 27
- <https://expressjs.com/en/api.html#express.json> — Express.js: `express.json()` options — used in items: 23
- <https://redis.io/commands/set/> — Redis: SET command — used in items: 29
- <https://redis.io/docs/latest/develop/use/patterns/distributed-locks/> — Redis: Distributed locks pattern — used in items: 29
- <https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/cluster/v3/circuit_breaker.proto> — Envoy: Retry Budgets — used in items: 26
- <https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-termination> — Kubernetes: Pod Termination — used in items: 17
- <https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/> — Kubernetes: Liveness/Readiness/Startup probes — used in items: 18
- <https://docs.aws.amazon.com/AmazonS3/latest/userguide/PresignedUrlUploadObject.html> — AWS S3: presigned URL uploads — used in items: 22
- <https://docs.aws.amazon.com/apigateway/latest/developerguide/limits.html> — AWS API Gateway: payload size limit — used in items: 22
- <https://docs.aws.amazon.com/athena/latest/APIReference/API_StartQueryExecution.html> — AWS Athena: long-running operations API — used in items: 31
- <https://google.aip.dev/151> — Google AIP-151: Long-running operations — used in items: 31
- <https://github.com/graphql/dataloader> — Facebook DataLoader (graphql/dataloader) — used in items: 21
- <https://developer.mozilla.org/en-US/docs/Web/HTTP/Status> — MDN: HTTP response status codes — used in items: 10

## Tier 2

(Not used as primary citations — every item meets the ≥2 Tier-1 requirement from Tier-1 sources alone.)

## Tier 3 / 4

(None cited.)

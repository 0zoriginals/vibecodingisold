# Sources cited — architect.md

## Tier 1

### Standards & specifications (RFCs, OWASP, NIST, vendor specs)

- <https://12factor.net/processes> — The Twelve-Factor App: VI. Processes — used in items: 1
- <https://12factor.net/backing-services> — The Twelve-Factor App: IV. Backing services — used in items: 5, 14, 25
- <https://12factor.net/config> — The Twelve-Factor App: III. Config — used in items: 6, 29
- <https://12factor.net/> — The Twelve-Factor App (root) — used in items: 28
- <https://www.rfc-editor.org/rfc/rfc9562> — IETF RFC 9562: UUIDs — used in items: 2
- <https://www.rfc-editor.org/rfc/rfc8594> — IETF RFC 8594: Sunset HTTP Header — used in items: 9
- <https://www.rfc-editor.org/rfc/rfc9745> — IETF RFC 9745: Deprecation HTTP Header — used in items: 9
- <https://www.rfc-editor.org/rfc/rfc9110> — IETF RFC 9110: HTTP Semantics — used in items: 16, 27
- <https://www.rfc-editor.org/rfc/rfc7231> — IETF RFC 7231: HTTP/1.1 Semantics & Content — used in items: 10
- <https://www.rfc-editor.org/rfc/rfc9457> — IETF RFC 9457: Problem Details for HTTP APIs — used in items: 20
- <https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/> — IETF draft: Idempotency-Key Header — used in items: 8
- <https://datatracker.ietf.org/doc/html/draft-ietf-oauth-v2-1> — IETF draft: OAuth 2.1 — used in items: 23
- <https://owasp.org/www-project-application-security-verification-standard/> — OWASP ASVS — used in items: 23
- <https://pages.nist.gov/800-63-3/sp800-63b.html> — NIST 800-63B — used in items: 23
- <https://www.pcisecuritystandards.org/document_library/> — PCI-DSS v4.0 — used in items: 24
- <https://google.aip.dev/180> — Google API Improvement Proposals: AIP-180 — used in items: 10
- <https://spec.openapis.org/oas/v3.1.0> — OpenAPI Specification 3.1 — used in items: 27
- <https://spec.graphql.org/> — GraphQL Specification — used in items: 34
- <https://grpc.io/docs/what-is-grpc/core-concepts/> — gRPC core concepts — used in items: 16
- <https://openfeature.dev/specification/> — OpenFeature spec — used in items: 29, 39
- <https://www.sec.gov/litigation/admin/2013/34-70694.pdf> — SEC Release 34-70694: In the Matter of Knight Capital Americas LLC (16 Oct 2013) — used in items: 39

### Postgres / data systems

- <https://www.postgresql.org/docs/current/datatype-uuid.html> — PostgreSQL UUID Type — used in items: 2
- <https://www.postgresql.org/docs/current/ddl-rowsecurity.html> — PostgreSQL Row Security Policies — used in items: 3
- <https://www.postgresql.org/docs/current/high-availability.html> — PostgreSQL High Availability — used in items: 17
- <https://www.postgresql.org/docs/current/logical-replication.html> — PostgreSQL Logical Replication — used in items: 37

### Engineering blogs / Builders Library

- <https://aws.amazon.com/builders-library/avoiding-fallback-in-distributed-systems/> — AWS Builders: Avoiding fallback — used in items: 1, 20, 21, 22
- <https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/> — AWS Builders: Timeouts, retries, backoff — used in items: 22
- <https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/> — AWS Builders: Queue backlogs — used in items: 12, 26
- <https://aws.amazon.com/builders-library/using-load-shedding-to-avoid-overload/> — AWS Builders: Load shedding — used in items: 12, 21
- <https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/> — AWS Builders: Idempotent retries — used in items: 8
- <https://aws.amazon.com/builders-library/caching-challenges-and-strategies/> — AWS Builders: Caching — used in items: 18
- <https://docs.aws.amazon.com/wellarchitected/latest/reducing-scope-of-impact-with-cell-based-architecture/reducing-scope-of-impact-with-cell-based-architecture.html> — AWS Builders: Cell-based architecture — used in items: 4, 14, 18, 25, 28, 33, 36, 38
- <https://aws.amazon.com/builders-library/workload-isolation-using-shuffle-sharding/> — AWS Builders: Shuffle-sharding — used in items: 6, 15, 37
- <https://aws.amazon.com/builders-library/static-stability-using-availability-zones/> — AWS Builders: Static stability — used in items: 19, 32
- <https://aws.amazon.com/builders-library/leader-election-in-distributed-systems/> — AWS Builders: Leader election — used in items: 7
- <https://aws.amazon.com/builders-library/implementing-health-checks/> — AWS Builders: Health checks — used in items: 26
- <https://aws.amazon.com/builders-library/challenges-with-distributed-systems/> — AWS Builders: Distributed systems challenges — used in items: 13
- <https://aws.amazon.com/builders-library/reliability-and-constant-work/> — AWS Builders: Reliability and constant work — used in items: 13, 35
- <https://aws.amazon.com/builders-library/going-faster-with-continuous-delivery/> — AWS Builders: Continuous delivery — used in items: 29, 39
- <https://aws.amazon.com/builders-library/> — AWS Builders Library (parent) — used in items: 3, 5, 16, 28, 37
- <https://stripe.com/blog/idempotency> — Stripe Engineering: Designing robust APIs (idempotency) — used in items: 8, 24
- <https://stripe.com/blog/online-migrations> — Stripe Engineering: Online migrations — used in items: 4
- <https://stripe.com/blog/api-versioning> — Stripe Engineering: API versioning — used in items: 10
- <https://docs.stripe.com/api/versioning> — Stripe API versioning docs — used in items: 9
- <https://docs.stripe.com/error-codes> — Stripe API error codes — used in items: 20
- <https://docs.stripe.com/webhooks> — Stripe Webhooks best practices — used in items: 24
- <https://discord.com/blog/how-discord-stores-trillions-of-messages> — Discord Engineering — used in items: 2, 18, 31
- <https://github.blog/engineering/infrastructure/mitigating-replication-lag-and-reducing-read-load-with-freno/> — GitHub Engineering: Replication lag (freno) — used in items: 17
- <https://github.blog/developers/the-github-graphql-api/> — GitHub Engineering: GraphQL API — used in items: 34
- <https://github.blog/category/engineering/> — GitHub Engineering blog (parent) — used in items: 38
- <https://shopify.engineering/a-pods-architecture-to-allow-shopify-to-scale> — Shopify Engineering: Pods architecture — used in items: 3, 15
- <https://shopify.engineering/deconstructing-monolith-designing-software-maximizes-developer-productivity> — Shopify Engineering: Deconstructing the monolith — used in items: 11, 38
- <https://shopify.engineering/> — Shopify Engineering (parent) — used in items: 34
- <https://engineering.atspotify.com/> — Spotify Engineering — used in items: 11
- <https://www.notion.so/blog/sharding-postgres-at-notion> — Notion Engineering: Sharding Postgres — used in items: 31
- <https://www.notion.so/blog> — Notion Engineering blog (parent) — used in items: 33
- <https://www.figma.com/blog/how-figmas-databases-team-lived-to-tell-the-scale/> — Figma Engineering: Databases scale — used in items: 31
- <https://www.uber.com/blog/cadence-microservice-architecture/> — Uber Engineering: Cadence — used in items: 30
- <https://blog.cloudflare.com/r2-open-beta/> — Cloudflare Blog: R2 — used in items: 14
- <https://blog.cloudflare.com/introducing-regional-services/> — Cloudflare Blog: Regional services — used in items: 19, 32
- <https://netflixtechblog.com/performance-under-load-3e6fa9a60581> — Netflix TechBlog: Performance Under Load — used in items: 21, 22
- <https://docs.aws.amazon.com/ses/latest/APIReference-V2/Welcome.html> — AWS SES v2 API — used in items: 25
- <https://linkerd.io/2/reference/architecture/> — Linkerd architecture — used in items: 36
- <https://istio.io/latest/docs/ops/best-practices/> — Istio production best practices — used in items: 36
- <https://sre.google/workbook/implementing-slos/> — Google SRE Workbook Ch. 4 — used in items: 7

### Senior-engineer reference texts

- DDIA Ch. 1 (Reliable, Scalable, Maintainable Applications) — used in items: 4, 11, 14, 15, 18
- DDIA Ch. 4 (Encoding and Evolution) — used in items: 27
- DDIA Ch. 5 (Replication) — used in items: 17, 32
- DDIA Ch. 8 (Trouble with Distributed Systems / Unreliable Clocks) — used in items: 1, 7
- DDIA Ch. 9 (Consistency and Consensus) — used in items: 30, 32
- DDIA Ch. 11 (Stream Processing) — used in items: 12, 13, 15, 26, 33, 35

## Tier 2

- <https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker> — Azure Architecture: Circuit Breaker pattern — used in items: 22
- <https://learn.microsoft.com/en-us/azure/architecture/patterns/cqrs> — Azure Architecture: CQRS pattern — used in items: 33
- <https://www.confluent.io/blog/event-sourcing-cqrs-stream-processing-apache-kafka-whats-connection/> — Confluent: Event sourcing & CQRS with Kafka — used in items: 35
- <https://martinfowler.com/eaaDev/EventSourcing.html> — Martin Fowler: Event Sourcing — used in items: 35
- ThoughtWorks ADR pattern (Michael Nygard, github.com/joelparkerhenderson/architecture-decision-record) — used in items: 28

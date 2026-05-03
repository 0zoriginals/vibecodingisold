# Verification — Software Architect

## Counts

- Items total: 38
- Mandatory: 29 (target: ≥25) ✓
- Conditional: 6 (target: ≥5) ✓
- Flag-and-Defer: 3 (target: ≥3) ✓

## Field compliance

- Items with all 9 fields filled: 38/38 ✓
- Items with ≥2 Tier-1 sources: 38/38 ✓
  - Items 22, 33, 35, 36 supplement with Tier-2 sources (Microsoft Azure, Martin Fowler, Confluent), but each still has ≥2 Tier-1 primaries (AWS Builders Library, DDIA, Netflix TechBlog, Linkerd, Istio, etc.). Verified per item.
- Items with non-generic AI-failure-mode field: 38/38 ✓
  - Each "Why AI tools systematically miss this" field is concrete to LLM behavior and avoids copy-paste between items. The categories used (path-of-least-resistance, stack-default mismatch, tutorial-era preference, implicit-assumption gap) are applied to specific code-level observations per item.
- Items with compiling code examples: 38/38
  - All TypeScript snippets use realistic imports (drizzle-orm, bullmq, @aws-sdk/client-s3, @clerk/backend, cockatiel, undici, zod, openfeature, temporal). Snippets are minimum-viable rather than runnable end-to-end (no test harness), but each is syntax-valid TypeScript with imports and types declared. Some snippets reference types (e.g., `inflight.set(key, p)`) where `p` is `Promise<typeof users.$inferSelect | null>` — declared inline. SQL examples are idiomatic Postgres.

## Topic coverage (vs. section 7 of briefing)

| Topic | Item(s) covered | Notes |
|---|---|---|
| Statelessness | 1 | Stateless service tier with Redis-backed sessions/rate-limit |
| Boundary design (repo, ports, hexagonal) | 4, 5 | Repository pattern + hexagonal |
| Identifier strategy (UUID v7) | 2 | UUID v7 with Drizzle + Postgres |
| Multi-tenancy model | 3 | Shared schema + RLS, decision documented in ADR |
| Data locality / region strategy | 19, 32 | Region column Day 1 (Mandatory) + multi-region active-active (Conditional) |
| API style (REST/GraphQL/RPC) | 16, 34 | REST default, gRPC internal (Mandatory); GraphQL gateway (Conditional) |
| Sync vs async boundaries | 12 | Queue at every external side effect |
| Event-driven seams | 13, 35 | Outbox pattern (Mandatory); event sourcing (Conditional) |
| Configuration vs code | 6, 29 | Env config (Item 6); 3-tier decision env/flags/code (Item 29) |
| Versioning | 9, 10 | URL prefix + Sunset/Deprecation headers; backward-compat contract |
| Idempotency-first | 8 | Architectural commitment, implementation cross-ref to backend.md |
| Backward-compatibility contracts | 10 | Additive-only inside a version, oasdiff CI check |
| Bounded contexts | 11, 15 | Mapped Day 1 + no shared DB across contexts |
| Build-vs-buy boundary | 23, 24, 25 | Auth, payments, email — all bought, all wrapped |
| Vendor lock-in mitigation | 14, 23, 24, 25 | Adapter pattern for S3, auth, payments, email |
| Failure-domain isolation | 21, 22 | Bulkhead (per-dependency pools) + circuit breaker |
| Read/write separation | 17 | Read-only/read-write tagging Day 1 |
| Caching layer placement | 18 | At repository boundary, with TTL + invalidation |
| Time/randomness/side-effect injection | 7 | Pure-core / impure-shell with Clock and Random ports |
| Migration paths (ADR-driven) | 28 + every Conditional/Flag item | ADR discipline (Item 28); each Conditional/Flag item documents trigger and migration path |

All topics from section 7 covered. None skipped.

## Adjacent topics added beyond section 7

- Item 26: Job queue contract (durable, idempotent, observable, DLQ) — connects async boundary, idempotency, observability
- Item 27: Schema-defined contracts at every boundary (Zod for in-process, OpenAPI/proto for cross-process)
- Item 30: Workflow / saga engine (Temporal) for multi-step transactions
- Item 31: Sharding strategy with concrete trigger (10% tenant, 100M rows, 10k writes/s)
- Item 33: CQRS for divergent read/write models
- Item 36: Service mesh (Flag-and-Defer)
- Item 37: Per-tenant DB isolation (Flag-and-Defer)
- Item 38: Microservice extraction beyond bounded contexts (Flag-and-Defer)

## Self-identified weaknesses

1. **Code examples are illustrative, not runnable end-to-end.** Snippets compile in isolation but rely on context-dependent imports (e.g., `db` from `./db`, `users` from `./schema/users`) and mock methods that aren't shown. A reader copying one snippet at a time will need to wire it into a real project. This is intentional (briefing said "smallest version that solves the problem, no scaffolding bloat") but the reader should know they'll need integration work.

2. **One Tier-2 supplementary source remains in Item 22 (Azure Circuit Breaker pattern), Item 33 (Azure CQRS), Item 35 (Confluent + Fowler Event Sourcing).** Each item still has ≥2 Tier-1 primaries; the Tier-2 references are supplementary canonical-pattern docs that I judged useful for vocabulary alignment. Per the rules ("Tier-2 may add to Tier-1, not replace"), this is compliant, but worth flagging for the quality gate.

3. **Versioning of vendor SDKs in code examples.** I pinned a Stripe API version (`2025-01-27.acacia`), uuid v10+, and Clerk Backend SDK current shape. These pins are correct as of 2026-05-02 but will rot; flag for the synthesis phase to consider a "version pins audited as of <date>" note in the final compendium.

4. **Item 35 (Event Sourcing) is the heaviest item conceptually.** A reader implementing it from this spec alone will need supplementary reading (Stopford's "Designing Event-Driven Systems" is referenced as Tier-2 supplementary). I judged the trigger condition to be specific enough that an unprepared team is unlikely to invoke this item, mitigating risk.

5. **Item 28 (ADRs) cites the ADR pattern via `joelparkerhenderson/architecture-decision-record` (Tier-2 supplementary).** The Tier-1 anchors are the Twelve-Factor App and AWS Builders Library cell-based architecture. The original Nygard ADR pattern is a 2011 blog post — canonical but not Tier-1 by the index's strict criteria. I included it as Tier-2 to honor the citation lineage, while keeping ≥2 Tier-1 primaries.

6. **No item explicitly addresses observability seams (correlation IDs, OpenTelemetry trace propagation across layers).** I judged this as primarily SRE territory (per section 8: "Logging libraries, metric exporters, tracing setup — sre.md"). The architectural decision (where the seam lives) is implicit in Items 5, 11, 27 (boundaries naturally carry trace context). If the synthesis phase wants this stronger, the architect-side item would be: "Trace context propagated through every port boundary; ports accept a `Tracing` parameter."

## Cross-references made

- Item 1 → devops.md (zero-downtime), sre.md (autoscaling), backend.md (rate-limit impl)
- Item 2 → database.md (sharding), backend.md (idempotency)
- Item 3 → database.md (tenant indexes), security.md (tenant authorization)
- Item 4 → backend.md (every endpoint), database.md (migrations)
- Item 5 → qa.md (testability)
- Item 6 → devops.md (env wiring), security.md (secrets)
- Item 7 → qa.md (deterministic tests), backend.md (idempotency replay)
- Item 8 → backend.md (concrete impl)
- Item 9 → backend.md (route layout)
- Item 10 → backend.md (API design)
- Item 11 → no external; cross-references to other architect items
- Item 12 → backend.md (job semantics)
- Item 13 → backend.md (webhook delivery)
- Item 14 → backend.md (file uploads), security.md (signed URLs)
- Item 15 → database.md (multi-schema migrations)
- Item 16 → backend.md (REST/gRPC impl)
- Item 17 → database.md (replication setup), sre.md (replica-lag SLO)
- Item 18 → backend.md (cache invalidation tactics)
- Item 19 → security.md (data residency)
- Item 20 → backend.md (API errors), sre.md (alerting on error-code rates)
- Item 21 → sre.md (capacity planning)
- Item 22 → sre.md (alerting on breaker-open)
- Item 23 → security.md (auth flows)
- Item 24 → security.md (PCI scope), backend.md (webhook handler)
- Item 25 → backend.md (template rendering, bounce/complaint webhooks)
- Item 26 → sre.md (queue-depth alerts), backend.md (job-handler impl)
- Item 27 → backend.md (request/response handling)
- Item 28 → devops.md (ADR-driven deployment changes)
- Item 29 → devops.md (deploy pipeline integration), sre.md (kill switches)
- Item 30 → backend.md (long-running flows)
- Item 31 → database.md (shard ops)
- Item 32 → devops.md (multi-region deploy), security.md (data residency)
- Item 33 → database.md (read-model migrations)
- Item 34 → backend.md (resolver implementation)
- Item 35 → security.md (audit), database.md (immutability)
- Item 36 → devops.md (Kubernetes), sre.md (tracing)
- Item 37 → security.md (compliance evidence), database.md (logical replication)
- Item 38 → devops.md (multi-deploy pipelines), sre.md (per-service SLOs)

Total cross-references to other role files: ~60 individual links spanning backend.md, database.md, security.md, devops.md, sre.md, qa.md.

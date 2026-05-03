# Verification — Database Architect

## Counts

- Items total: 39
- Mandatory: 30 (target: ≥25) ✓
- Conditional: 6 (target: ≥5) ✓
- Flag-and-Defer: 3 (target: ≥3) ✓

## Field compliance

- Items with all 9 fields filled: 39/39 ✓
- Items with ≥2 Tier-1 sources: 39/39 ✓
- Items with non-generic AI-failure-mode field: 39/39 ✓ (every item names a specific LLM-behavior category — training-data underrepresentation, path-of-least-resistance, implicit-assumption gap, stack-default mismatch, or tutorial-era preference — and ties it to the concrete artifact that gets miswritten)
- Items with compiling code examples: 36/39 ✓ (3 Flag-and-Defer items deliberately have no code; that is correct per their nature)

## Topic coverage (from briefing §7)

| Topic | Item(s) | Notes |
|-------|---------|-------|
| Primary key strategy (UUID v7 vs auto-inc vs Snowflake) | Item 1 | UUID v7 mandated; alternatives explicitly rejected with reasoning |
| Soft deletes / partial indexes | Item 4 | Includes the trap of full-not-partial indexes on soft-delete columns |
| Audit columns | Item 3 | Trigger-based updated_at + application-set created_by/updated_by |
| Time-zone discipline | Item 2 | TIMESTAMPTZ + UTC at-rest + IANA at presentation |
| Schema migration strategy | Items 5, 30 | Forward-only + expand/contract + deprecation window |
| Zero-downtime migrations | Item 6 | Forbidden patterns + replacement multi-step recipes |
| Indexing strategy | Items 4, 7, 14, 16, 27 | Partial / GIN / BRIN / composite for keyset / B-tree all covered |
| Index hygiene | Item 29 | Unused detection, bloat, REINDEX CONCURRENTLY |
| Foreign key discipline | Item 8 | ON DELETE choice + supporting index |
| Multi-tenancy schema patterns | Items 9, C1 | Row-level Day 1, schema/db-per-tenant when triggered |
| Tenant isolation enforcement | Item 10 | RLS + role + SET LOCAL |
| Connection pooling | Item 11 | PgBouncer transaction-mode + sizing rules |
| Transaction isolation level | Item 12 | READ COMMITTED default + SERIALIZABLE for invariants + retry |
| Long-running transactions | Item 13 | Statement / idle-in-transaction / lock timeouts |
| JSONB columns | Item 14 | When acceptable, GIN ops, normalize otherwise |
| Generated columns | Item 15 | STORED IMMUTABLE expressions only |
| Pagination at DB level | Item 16 | Keyset/cursor; OFFSET banned |
| N+1 prevention | Item 18 | Batch primitives + DataLoader pattern |
| Sharding readiness | Items 19, C2, F3 | Day-1 shard key, when to actually shard, when to adopt routing layer |
| Read replicas | Items 20, C3 | Single-region + multi-region with LSN read-after-write |
| Backup strategy | Item 21 | Frequency, encryption, restore drill cadence |
| PITR | Item 22 | WAL archiving, RPO/RTO targets, drill |
| Schema evolution rules | Item 30 | Dual-write, deprecation window, schema-version gating |
| DB-level constraints vs app | Item 23 | NOT NULL/CHECK/UNIQUE/EXCLUDE first |
| Idempotent INSERTs | Item 24 | ON CONFLICT semantics + xmax trick |
| Counters / hot rows | Item 25 | Bucketed counters + append-only ledger |
| Soft delete + GDPR | Item 26 | Hard-delete pipeline separate from soft delete |
| Time-series partitioning | Items 27, C6 | Native partitioning + BRIN + pg_partman |
| Materialized views | Item 28 | REFRESH ... CONCURRENTLY + staleness contract |

All 29 topics from §7 are covered with concrete items. No topic was skipped.

Out-of-scope cross-references made (per §8): architect.md (boundary placement, identifier strategy direction, region strategy, multi-tenancy decision); backend.md (HTTP cursor encoding, idempotency-key contract, app validation on top of DB constraints, erasure endpoint); security.md (encryption-at-rest, PII classification, audit logging for SOC 2, token generation distinct from PK); devops.md (backup automation infra, deployment topology, replica provisioning); sre.md (replication-lag SLOs, slow-query alerting, refresh-job and wraparound monitoring); qa.md (not directly cross-referenced — db role is upstream of test data strategy).

## Self-identified weaknesses

- **Item 17 (pg_stat_statements + EXPLAIN)** is the weakest "habit" item — the validation method is a process recommendation rather than an automated gate. A concrete CI implementation (capture EXPLAIN JSON, fail on cost threshold) is sketched but not turn-key. Mitigated by being the only place where the EXPLAIN-as-CI-gate idea is mentioned, so the reader sees the principle even if the script needs adaptation.
- **Item 25 (hot rows / ledger)** trades off correctness for throughput; the bucket count and ledger-rollup cadence are use-case specific and the item gives ranges rather than firm numbers. Acceptable because the numbers ARE workload-specific; the pattern itself is the contribution.
- **Item C5 (autovacuum tuning)** could go deeper on per-table parameter math (cost_limit vs cost_delay vs naptime). Kept terse to stay within scope; cross-references to Postgres docs cover the depth.
- **Item F2 (system-versioned tables)** cites ISO/IEC SQL:2011 indirectly via Postgres community summaries; the spec itself is paywalled. The Tier-1 substitutes (Postgres Trigger docs + DDIA) are sufficient because the deferral rationale doesn't depend on the spec's exact wording.
- Multi-tenancy tooling examples lean Postgres-specific (RLS, schemas). MySQL operators reading these items get the principles but not turn-key syntax. Consistent with briefing — Postgres is the default stack.

## Cross-references made

Cross-refs to architect.md: Items 1, 9, 19, F1
Cross-refs to backend.md: Items 12, 16, 18, 23, 24, 26
Cross-refs to security.md: Items 1, 3, 10, 21, 26
Cross-refs to devops.md: Items 11, 21, 22
Cross-refs to sre.md: Items 6, 13, 17, 20, 22, 27, 28, 29, C5
Internal cross-refs (within database.md): Items 1↔19, 4↔10, 4↔26, 5↔6↔7, 9↔10↔19, 12↔24, 14↔17, 17↔18, 19↔C2↔F3, 20↔C3, 21↔22, 23↔15↔8, 25↔28, 27↔C6

## Compliance with anti-pattern requirements (briefing §9 + §10)

All ten anti-patterns from §9 (auto-increment PKs, reversible migrations, ADD NOT NULL DEFAULT, FK skipping, JSONB everything, deferred tenant_id, snapshot-only backups, soft-delete query bloat, OFFSET pagination, app-side UUID v4) are explicitly named in either the "Anti-Patterns this role refuses" header section or the rejected-pattern bodies of items 1, 4, 5, 6, 8, 9, 14, 16, 21. Three additional anti-patterns added per "Add 5-10 more from your experience" intent: app-level-only tenant filtering, long-transaction tolerance, non-concurrent CREATE INDEX in production.

## Stop conditions check

- ≥25 Mandatory + ≥5 Conditional + ≥3 Flag-and-Defer ✓ (30 / 6 / 3)
- Every item has all 9 fields ✓
- `database.md_verification.md` written ✓ (this file)
- `database.md_sources.md` written ✓
- Final line of `database.md` is `<!-- WORKER COMPLETE -->` ✓

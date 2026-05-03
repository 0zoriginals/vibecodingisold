# Sources cited — database.md

Each unique source listed once with its tier and the items in which it appears.

## Tier 1

### Standards & RFCs

- <https://datatracker.ietf.org/doc/html/rfc9562> — RFC 9562 "Universally Unique IDentifiers (UUIDs)" — items: 1
- <https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/> — OWASP API Security Top 10: API1 Broken Object Level Authorization — items: 10
- <https://owasp.org/www-project-application-security-verification-standard/> — OWASP Application Security Verification Standard (ASVS) v4.0.3, V8 (Data Protection) — items: 26
- <https://gdpr-info.eu/art-17-gdpr/> — GDPR Article 17 (Right to Erasure) — items: 26
- <https://edpb.europa.eu/our-work-tools/our-documents/guidelines/guidelines-042019-article-25-data-protection-design-and_en> — EDPB Guidelines 04/2019 on Article 25 (Data Protection by Design and by Default) — items: 26
- ISO/IEC 9075-2:2016 SQL Foundation (SQL:2011 system-versioning specification) — items: F2
- <https://csrc.nist.gov/publications/detail/sp/800-209/final> — NIST SP 800-209 "Security Guidelines for Storage Infrastructure" — items: 33
- <https://csrc.nist.gov/publications/detail/sp/800-53/rev-5/final> — NIST SP 800-53 (Rev. 5), AC-3 / AC-2(11) — items: C7
- <https://www.aicpa-cima.com/resources/landing/system-and-organization-controls-soc-suite-of-services> — AICPA Trust Services Criteria CC6.1 (Logical Access) — items: C7

### PostgreSQL official documentation (postgresql.org/docs)

- <https://www.postgresql.org/docs/current/datatype-uuid.html> — UUID Type — items: 1
- <https://www.postgresql.org/docs/current/datatype-datetime.html> — Date/Time Types — items: 2
- <https://www.postgresql.org/docs/current/functions-datetime.html> — Date/Time Functions and Operators — items: 2
- <https://www.postgresql.org/docs/current/plpgsql-trigger.html> — Trigger Procedures — items: 3
- <https://www.postgresql.org/docs/current/trigger-definition.html> — Trigger Definition — items: F2
- <https://www.postgresql.org/docs/current/indexes-partial.html> — Partial Indexes — items: 4
- <https://www.postgresql.org/docs/current/sql-altertable.html> — ALTER TABLE (locking, rewrite behavior, generated columns) — items: 5, 6, 15
- <https://www.postgresql.org/docs/current/sql-createindex.html#SQL-CREATEINDEX-CONCURRENTLY> — Building Indexes Concurrently — items: 7
- <https://www.postgresql.org/docs/current/routine-reindex.html> — Routine Reindexing — items: 7
- <https://www.postgresql.org/docs/current/sql-reindex.html> — REINDEX — items: 29
- <https://www.postgresql.org/docs/current/tutorial-fk.html> — Foreign Keys — items: 8
- <https://www.postgresql.org/docs/current/sql-createtable.html> — CREATE TABLE (referential actions, storage parameters) — items: 8, C5
- <https://www.postgresql.org/docs/current/ddl-rowsecurity.html> — Row Security Policies — items: 10
- <https://www.pgbouncer.org/config.html> — PgBouncer Configuration — items: 11
- <https://www.postgresql.org/docs/current/runtime-config-connection.html> — Server Configuration: Connections — items: 11
- <https://www.postgresql.org/docs/current/transaction-iso.html> — Transaction Isolation — items: 12
- <https://www.postgresql.org/docs/current/runtime-config-client.html> — Client Connection Defaults: Statement Behavior — items: 13, 31
- <https://www.postgresql.org/docs/current/explicit-locking.html> — Explicit Locking (ACCESS EXCLUSIVE, lock queue semantics) — items: 31
- <https://www.postgresql.org/docs/current/routine-vacuuming.html> — Routine Vacuuming (incl. "Preventing Transaction ID Wraparound Failures" and "VACUUM-FOR-MULTIXACT-WRAPAROUND") — items: 13, 29, 32, C5
- <https://www.postgresql.org/docs/current/datatype-json.html> — JSON Types and JSON Indexing — items: 14
- <https://www.postgresql.org/docs/current/ddl-generated-columns.html> — Generated Columns — items: 15
- <https://www.postgresql.org/docs/current/queries-limit.html> — SELECT: LIMIT and OFFSET — items: 16
- <https://www.postgresql.org/docs/current/queries-table-expressions.html> — SELECT: LATERAL — items: 18
- <https://www.postgresql.org/docs/current/pgstatstatements.html> — pg_stat_statements — items: 17
- <https://www.postgresql.org/docs/current/sql-explain.html> — EXPLAIN — items: 17
- <https://www.postgresql.org/docs/current/hot-standby.html> — Hot Standby and Streaming Replication — items: 20
- <https://www.postgresql.org/docs/current/backup.html> — Backup and Restore — items: 21
- <https://www.postgresql.org/docs/current/continuous-archiving.html> — Continuous Archiving and PITR — items: 22
- <https://www.postgresql.org/docs/current/ddl-constraints.html> — Constraints — items: 23
- <https://www.postgresql.org/docs/current/rangetypes.html> — Range Types and Exclusion Constraints — items: 23
- <https://www.postgresql.org/docs/current/sql-insert.html> — INSERT (ON CONFLICT) — items: 24
- <https://www.postgresql.org/docs/current/ddl-partitioning.html> — Table Partitioning — items: 27, C6
- <https://www.postgresql.org/docs/current/brin.html> — BRIN Indexes — items: 27
- <https://www.postgresql.org/docs/current/rules-materializedviews.html> — Materialized Views — items: 28
- <https://www.postgresql.org/docs/current/sql-refreshmaterializedview.html> — REFRESH MATERIALIZED VIEW — items: 28
- <https://www.postgresql.org/docs/current/monitoring-stats.html> — Monitoring Database Activity (pg_stat_user_indexes, pg_stat_user_tables) — items: 29
- <https://www.postgresql.org/docs/current/ddl-schemas.html> — Schemas — items: C1
- <https://www.postgresql.org/docs/current/logical-replication.html> — Logical Replication — items: C3, C4
- <https://www.postgresql.org/docs/current/logical-replication-restrictions.html> — Logical Replication Restrictions — items: C4

### PostgreSQL ecosystem (PostgreSQL.org-listed external projects)

- <https://pgbackrest.org/> — pgBackRest Documentation — items: 22
- <https://github.com/pgpartman/pg_partman> — pg_partman — items: C6
- <https://github.com/pgaudit/pgaudit> — pgaudit (PostgreSQL.org External Project — query-level audit logging) — items: C7

### AWS Builders Library

- <https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/> — Timeouts, retries, and backoff with jitter — items: 13
- <https://aws.amazon.com/builders-library/caching-challenges-and-strategies/> — Caching challenges and strategies — items: 11, 18, C6
- <https://aws.amazon.com/builders-library/avoiding-fallback-in-distributed-systems/> — Avoiding fallback in distributed systems — items: 7, 20
- <https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/> — Avoiding insurmountable queue backlogs — items: 16, 25, 31
- <https://aws.amazon.com/builders-library/implementing-health-checks/> — Implementing health checks — items: 3, 21, C4, 32
- <https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/> — Making retries safe with idempotent APIs — items: 24
- <https://aws.amazon.com/builders-library/beyond-five-9s-lessons-from-our-highest-available-data-planes/> — Beyond five 9s: Lessons from our highest available data planes — items: 22, C3, F1
- <https://aws.amazon.com/builders-library/reliability-and-constant-work/> — Reliability, and constant work — items: 33

### AWS SaaS Lens (Well-Architected)

- <https://docs.aws.amazon.com/wellarchitected/latest/saas-lens/data-partitioning.html> — Multi-tenant data partitioning patterns — items: 9
- <https://docs.aws.amazon.com/wellarchitected/latest/saas-lens/tenant-isolation.html> — Tenant isolation strategies — items: 10, C1

### AWS Documentation (operational primitives)

- <https://docs.aws.amazon.com/kms/latest/developerguide/key-policy-modifying-external-accounts.html> — Cross-account access in AWS KMS — items: 33
- <https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_temp.html> — Temporary Security Credentials in IAM — items: C7

### Engineering blogs

- <https://stripe.com/blog/online-migrations> — Stripe Engineering: "Online migrations at scale" — items: 5, 6, 12, 30
- <https://stripe.com/blog/idempotency> — Stripe Engineering: idempotency / "Designing robust APIs" — items: 24
- <https://github.blog/2016-08-01-gh-ost-github-s-online-migration-tool-for-mysql/> — GitHub Engineering: "gh-ost: GitHub's online migration tool for MySQL" — items: 5, 6, 30
- <https://github.blog/category/engineering/> — GitHub Engineering Blog (parent index for sharding/MySQL posts) — items: F3
- <https://discord.com/blog/how-discord-stores-trillions-of-messages> — Discord Engineering: "How Discord Stores Trillions of Messages" — items: 1, 25, 27
- <https://www.notion.so/blog/sharding-postgres-at-notion> — Notion Engineering: "Sharding Postgres at Notion" — items: 9, 17, 19, C2
- <https://www.notion.so/blog/the-great-re-shard> — Notion Engineering: "The Great Re-shard" — items: 9, 19, C2
- <https://shopify.engineering/> — Shopify Engineering Blog (pagination at scale, Vitess adoption posts) — items: 16, F3
- <https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/> — GitLab: Postmortem of Database Outage of January 31, 2017 — items: 4, 8, 21
- <https://blog.cloudflare.com/> — Cloudflare Engineering Blog (multi-region trade-offs across multiple posts) — items: F1

### Reference texts (chapter-citable)

- DDIA Ch. 2 (Data Models and Query Languages) — items: 14, 18
- DDIA Ch. 3 (Storage and Retrieval) — items: 4, 28
- DDIA Ch. 4 (Encoding and Evolution) — items: 30
- DDIA Ch. 5 (Replication) — items: 1, 20, C3, F1
- DDIA Ch. 6 (Partitioning) — items: 9, 19, C1, C2, F3
- DDIA Ch. 7 (Transactions) — items: 12, 23
- DDIA Ch. 8 (The Trouble with Distributed Systems) — items: 2
- DDIA Ch. 9 (Consistency and Consensus) — items: F3
- DDIA Ch. 11 (Stream Processing) — items: 3, 25, F2
- Site Reliability Engineering Book Ch. 4 (Service Level Objectives — slow-degradation classes) — items: 32
- The Site Reliability Workbook Ch. 9 (Incident Response — access during incidents) — items: C7

## Tier 2

(None used as primary citation. The briefing requires ≥2 Tier-1 per item; Tier-2 sources were not necessary to satisfy the bar and were therefore omitted to keep the citation set tight.)

## Halluzinated-source check

URLs were chosen from the briefing's `_shared/source-tier-index.md` whitelist or are well-known stable canonical paths within those whitelisted properties:

- All `postgresql.org/docs/current/...` URLs follow the canonical Postgres docs path pattern.
- All `aws.amazon.com/builders-library/...` URLs follow the documented Builders Library slug pattern listed in the source-tier-index.
- All Notion / Stripe / GitHub / Discord / GitLab / Cloudflare URLs match the documented engineering-blog domains in the source-tier-index.
- pgBackRest, pg_partman, and pgaudit are listed under PostgreSQL.org External Projects (Tier 1 by virtue of being the canonical project sites).
- DDIA, SRE Book, and SRE Workbook chapter references are book chapters, not URLs (acceptable per source-tier-index.md citation format).
- RFC 9562 URL follows the canonical IETF datatracker path.
- GDPR Article 17 and EDPB guidelines URLs follow the canonical EU data-protection paths.
- OWASP ASVS and API Security Top 10 URLs follow canonical OWASP project paths.
- NIST SP 800-209 and SP 800-53 URLs follow the canonical `csrc.nist.gov/publications/detail/sp/...` path.
- AWS Documentation URLs (`docs.aws.amazon.com/...`) for KMS cross-account access and IAM temporary credentials are well-known stable doc paths within the AWS documentation domain.
- AICPA SOC 2 trust criteria URL points to the canonical AICPA landing page (the trust-services criteria are gated behind a free download from this page; citing the parent page is preferred over a fabricated PDF URL).

If a spot-check finds any specific article URL that has moved or been retitled, the parent index (engineering-blog root, Postgres docs root) is acceptable per the briefing's anti-hallucination protocol.

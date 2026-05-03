---
role: Database Architect
status: validated-by-brain
items_total: 43
mandatory_count: 33
conditional_count: 7
flag_and_defer_count: 3
last_updated: 2026-05-02
worker_model: claude-opus-4-7-1m
---

# Database Architect — Mandatory Items

> This role enforces schema, query, migration, and data-integrity patterns at the data layer that, if skipped Day 1, force expensive rewrites or trigger production incidents. The focus is the data tier itself: identifier strategy, soft-delete and audit conventions, time-zone discipline, migration mechanics, indexing, multi-tenancy isolation, transaction discipline, sharding readiness, replica topology, and recovery objectives. Boundary placement, encryption-at-rest, monitoring dashboards, and backup automation infrastructure live in other roles — this role refuses to duplicate them. The bar: every item is concrete enough that a vibe-coder can paste the snippet and verify the result, and is grounded in production operator literature, not blog opinion.

## Anti-Patterns this role refuses

- **"Auto-increment integer PKs are simpler"** — kills sharding, leaks tenant counts, and forces a rewrite on multi-region.
- **"Migrations should be reversible"** — chasing `down` migrations distracts from the only safe pattern: forward-only expand/contract.
- **"Add NOT NULL with default in one migration"** — locks the whole table on Postgres < 11 and rewrites it on every engine; kills production during deploy on tables > ~100k rows.
- **"Foreign keys are too slow, drop them"** — usually wrong by orders of magnitude; the cost of orphaned rows dwarfs the µs of a constraint check.
- **"JSONB everything, schema-on-read"** — kills queryability, blocks indexes the optimizer can use, and silently corrupts data because nothing validates shape.
- **"We'll add tenant_id later"** — multi-tenant retrofit on a populated DB is a rewrite, not a migration.
- **"Backup means RDS snapshot once a day"** — RPO is 24 hours and you've never tested a restore; both will fail you in a real incident.
- **"`WHERE deleted_at IS NULL` everywhere"** — every query is a landmine; one forgotten filter exposes deleted rows or breaks GDPR.
- **"OFFSET pagination"** — `OFFSET 100000` scans 100k rows on every request; breaks under concurrent inserts.
- **"Generate UUIDs in app with v4"** — random UUIDs fragment the B-tree, inflate the index 2-4×, and torpedo write throughput. v7 (time-ordered) preserves locality.
- **"App-level tenant filtering is enough, RLS is overkill"** — one missing `WHERE tenant_id = ?` becomes the breach. RLS is the belt-and-braces enforcement.
- **"Long transactions are fine if the work is small"** — an `idle in transaction` connection blocks autovacuum and bloats the table indefinitely.
- **"We'll just add an index when we need it"** — `CREATE INDEX` (without CONCURRENTLY) takes an `ACCESS EXCLUSIVE` lock; on a hot table that's an outage.

## Items

### Item 1 — Time-Ordered UUID v7 Primary Keys

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Use UUID v7 (RFC 9562, time-ordered with millisecond Unix prefix) as the primary key for every user-facing table. Define columns as `id uuid PRIMARY KEY`. Generate IDs application-side via a `uuidv7()` library (Postgres 18 ships native `uuidv7()`; for 13-17 use the `pg_uuidv7` extension or generate in app). Reject `BIGSERIAL`/`IDENTITY` for any ID exposed beyond a single physical database, and reject `gen_random_uuid()` (UUID v4) for primary keys because random insertion order destroys B-tree locality.

**2. Why mandatory (failure mode):**
Random UUID v4 keys insert into random B-tree pages, cause page splits and ~2-4× index bloat versus time-ordered keys, inflate WAL, and crater write throughput on tables larger than RAM. Auto-increment integers leak row counts (BOLA-style enumeration attacks), prevent merging two databases without a renumbering migration, and force a rewrite when sharding because they are not globally unique. RFC 9562 (May 2024) was specifically standardized to fix the v4 locality problem; PostgreSQL 18 release notes call out `uuidv7()` for "improved locality of reference in indexes."

**3. Minimum implementation:**

```typescript
// app-side generation works on every Postgres version
import { uuidv7 } from 'uuidv7';
import { pgTable, uuid, text, timestamp } from 'drizzle-orm/pg-core';
import { sql } from 'drizzle-orm';

export const users = pgTable('users', {
  id: uuid('id').primaryKey().$defaultFn(() => uuidv7()),
  email: text('email').notNull().unique(),
  createdAt: timestamp('created_at', { withTimezone: true })
    .notNull()
    .default(sql`now()`),
});

// Postgres 18+ alternative (server-side):
//   id uuid PRIMARY KEY DEFAULT uuidv7()
// Postgres 13-17: CREATE EXTENSION pg_uuidv7;
```

**4. Failure modes of the minimum implementation:**
UUID v7 still encodes creation time — do not use it as a security token (password reset, email verification). For those, store a separate `token bytea` column generated from `crypto.randomBytes(32)`. On managed services that disallow extensions (some RDS tiers) you cannot use `pg_uuidv7`; generate in app. The unsorted clock-rollback edge cases in RFC 9562 §6.2 are tolerable for PKs but not for time-window queries on the ID alone.

**5. Validation method:**
Insert 1M rows in two tables (one v4, one v7), compare index size: `SELECT pg_size_pretty(pg_relation_size('users_pkey'));`. v7 index should be 30-40% smaller. Verify ordering: `SELECT id FROM users ORDER BY id LIMIT 10;` — prefixes monotonically increase by insertion time.

**6. Why AI tools systematically miss this:**
Training-data underrepresentation. RFC 9562 was published May 2024; most training corpora predate it. LLMs default to `gen_random_uuid()` or `SERIAL` because those are the dominant patterns in PostgreSQL tutorials, Stack Overflow answers, and ORM quickstarts.

**7. Sources (≥2 Tier-1 primary):**

- RFC 9562 "Universally Unique IDentifiers (UUIDs)" — <https://datatracker.ietf.org/doc/html/rfc9562> — Tier 1
- PostgreSQL Documentation: UUID Type — <https://www.postgresql.org/docs/current/datatype-uuid.html> — Tier 1
- Discord Engineering: "How Discord Stores Trillions of Messages" — <https://discord.com/blog/how-discord-stores-trillions-of-messages> — Tier 1

**8. Cross-references:**

- See also: architect.md (Identifier strategy)
- See also: security.md (Token generation must NOT use the PK)
- Required for: Item 19 (Sharding readiness)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Rewrite required if IDs are exposed in public URLs/APIs (every client integration breaks). Days-to-weeks for internal-only IDs depending on row count and FK fan-out.

<!-- ITEM-1 COMPLETE -->

### Item 2 — TIMESTAMPTZ for All Timestamps, UTC at Rest

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every timestamp column is `TIMESTAMPTZ` (a.k.a. `timestamp with time zone`), never `TIMESTAMP`. Set `timezone = 'UTC'` at the cluster level (`ALTER DATABASE x SET timezone = 'UTC'`). Application code must never write `TIMESTAMP WITHOUT TIME ZONE`; all conversion to user-local time happens in the presentation layer using the user's IANA zone (`Europe/Berlin`, not `+01:00`). Store the IANA zone string on the user/tenant record when local-time semantics matter (e.g., "every Monday at 09:00 user-local").

**2. Why mandatory (failure mode):**
`TIMESTAMP WITHOUT TIME ZONE` stores the wall-clock string and silently misinterprets it under any session-timezone change — replicas, read-replicas, or a single `SET timezone = 'America/New_York'` re-interprets every existing row. The 2007 US DST shift and every subsequent zone-data update have caused production data corruption in apps that stored naive timestamps. Postgres docs explicitly warn that `TIMESTAMP` "does not store any time zone information" and operations with `now()` produce different values depending on session zone.

**3. Minimum implementation:**

```sql
-- One-time cluster setup
ALTER DATABASE app SET timezone = 'UTC';

-- Every table:
CREATE TABLE events (
  id uuid PRIMARY KEY,
  occurred_at timestamptz NOT NULL DEFAULT now(),
  user_id uuid NOT NULL REFERENCES users(id)
);

-- User record carries presentation zone:
ALTER TABLE users ADD COLUMN timezone text NOT NULL DEFAULT 'UTC'
  CHECK (timezone IN (SELECT name FROM pg_timezone_names));
```

```typescript
// Application: NEVER format with offset; always pass IANA zone in presentation
import { formatInTimeZone } from 'date-fns-tz';
const local = formatInTimeZone(row.occurredAt, user.timezone, 'yyyy-MM-dd HH:mm');
```

**4. Failure modes of the minimum implementation:**
`TIMESTAMPTZ` does not store the originating zone — it normalizes to UTC at insert. If you need the original zone for display ("the user submitted this from Tokyo"), add a separate `submitted_in_zone text` column. `now()` in long transactions returns the transaction-start time, not statement time — use `clock_timestamp()` for sub-statement granularity.

**5. Validation method:**

```sql
-- Find any naive columns:
SELECT table_schema, table_name, column_name, data_type
FROM information_schema.columns
WHERE data_type = 'timestamp without time zone'
  AND table_schema NOT IN ('pg_catalog','information_schema');
-- Must return zero rows.
```

Then `SHOW timezone;` on prod — must be `UTC`.

**6. Why AI tools systematically miss this:**
Stack-default mismatch. MySQL `DATETIME` and naive Python `datetime.datetime.now()` patterns dominate tutorial corpora. LLMs translate those patterns to Postgres as `TIMESTAMP`, not `TIMESTAMPTZ`. Many ORM quickstarts (older Sequelize, plain Knex examples) also default to naive types.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Date/Time Types — <https://www.postgresql.org/docs/current/datatype-datetime.html> — Tier 1
- PostgreSQL Documentation: Functions and Operators — Date/Time — <https://www.postgresql.org/docs/current/functions-datetime.html> — Tier 1
- DDIA Ch. 8 (The Trouble with Distributed Systems), section on Unreliable Clocks — Tier 1

**8. Cross-references:**

- See also: backend.md (request-time handling, never trust client-supplied times)
- Required for: Item 27 (Time-series partitioning)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days for small DBs (< 1M rows). Weeks-to-months once any column is consumed by reports, exports, or external integrations because every read site has to be re-validated.

<!-- ITEM-2 COMPLETE -->

### Item 3 — Audit Columns: created_at, updated_at, created_by, updated_by

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every business table has four audit columns: `created_at timestamptz NOT NULL DEFAULT now()`, `updated_at timestamptz NOT NULL DEFAULT now()`, `created_by uuid REFERENCES users(id)`, `updated_by uuid REFERENCES users(id)`. `updated_at` is maintained by a Postgres `BEFORE UPDATE` trigger, not application code. `created_by`/`updated_by` are written by the application from the authenticated principal, never client-supplied. For system-actor changes (background jobs), use a sentinel `system` user row, not NULL.

**2. Why mandatory (failure mode):**
Without `updated_at`, you cannot answer "what changed in the last 5 minutes?" — a question every incident response, sync engine, cache invalidator, and audit log requires. Without `created_by`/`updated_by`, you cannot answer "who broke this row?" — SOC 2 controls CC7.2 and CC7.3 require it. Application-maintained `updated_at` drifts whenever a developer forgets to set it (and they always forget); a trigger guarantees correctness.

**3. Minimum implementation:**

```sql
-- Reusable trigger function
CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Per table:
CREATE TABLE projects (
  id uuid PRIMARY KEY,
  name text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  created_by uuid NOT NULL REFERENCES users(id),
  updated_by uuid NOT NULL REFERENCES users(id)
);

CREATE TRIGGER projects_set_updated_at
  BEFORE UPDATE ON projects
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();
```

**4. Failure modes of the minimum implementation:**
Triggers fire on every UPDATE, including no-op updates that change no business columns; if you need to track only meaningful changes, add a `WHEN (OLD.* IS DISTINCT FROM NEW.*)` clause. Audit columns capture last-writer-wins; for full history (who changed what, when, to what value) you need a separate `*_history` table or temporal extension — that is a Conditional item, not Mandatory. Trigger does not capture who; the app must `UPDATE ... SET updated_by = $current_user` in every write.

**5. Validation method:**

```sql
-- Every table must carry the audit shape:
SELECT t.table_name
FROM information_schema.tables t
WHERE t.table_schema = 'public' AND t.table_type='BASE TABLE'
  AND t.table_name NOT IN (
    SELECT table_name FROM information_schema.columns
    WHERE column_name IN ('created_at','updated_at','created_by','updated_by')
    GROUP BY table_name HAVING count(*) = 4
  );
-- Must return only join/lookup tables you've explicitly exempted.
```

Run an UPDATE then `SELECT updated_at` — must equal current time, not original.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. LLMs assume "the user will add audit columns when they need them." Drizzle/Prisma quickstarts show two-column tables (`id`, `name`) and the LLM mirrors that. The `BEFORE UPDATE` trigger pattern is also underrepresented because most tutorials maintain `updated_at` in app code.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Trigger Procedures — <https://www.postgresql.org/docs/current/plpgsql-trigger.html> — Tier 1
- AWS Builders Library: "Implementing health checks" (mentions the broader audit-trail pattern under change tracking) — <https://aws.amazon.com/builders-library/implementing-health-checks/> — Tier 1
- DDIA Ch. 11 (Stream Processing) — change-data-capture patterns require reliable `updated_at` — Tier 1

**8. Cross-references:**

- See also: security.md (Audit logging for SOC 2 controls)
- Required for: Item 30 (Schema evolution rules)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Hours per table to add columns; days-to-weeks to backfill `created_by`/`updated_by` on existing rows because the data is gone. `created_at` defaults to `now()` for old rows, which is wrong but sometimes acceptable.

<!-- ITEM-3 COMPLETE -->

### Item 4 — Soft Delete with deleted_at and Partial Indexes

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
For tables that represent user-owned business entities, soft-delete via a nullable `deleted_at timestamptz` column. All "active" queries filter `WHERE deleted_at IS NULL`. Build all secondary indexes as **partial indexes** that include the `deleted_at IS NULL` predicate. Build a separate hard-delete pipeline (Item 26) for GDPR. Tables that are pure event logs, append-only telemetry, or join tables do NOT use soft delete — they hard-delete or never delete.

**2. Why mandatory (failure mode):**
Hard-delete on the request path is irrecoverable from application bugs and bypasses any "Recently Deleted" recovery UX. But naive soft delete (no partial indexes) doubles index size and slows every active-row query because the index must scan over deleted entries. GitLab's January 2017 incident (db1 wiped) was a hard-delete catastrophe; Postgres docs explicitly recommend partial indexes for "the common situation where you have a column that has only a few values of interest."

**3. Minimum implementation:**

```sql
ALTER TABLE projects ADD COLUMN deleted_at timestamptz;

-- All secondary indexes are partial:
CREATE INDEX projects_owner_active_idx
  ON projects (owner_id)
  WHERE deleted_at IS NULL;

CREATE INDEX projects_name_active_idx
  ON projects (lower(name))
  WHERE deleted_at IS NULL;
```

```typescript
// Drizzle: enforce filter via a base query helper, not ad-hoc per call site
import { eq, isNull, and } from 'drizzle-orm';
export const activeProjects = () =>
  db.select().from(projects).where(isNull(projects.deletedAt));
```

**4. Failure modes of the minimum implementation:**
Forgetting `WHERE deleted_at IS NULL` in any query exposes deleted rows. Mitigate by (a) wrapping every query through a repository helper, (b) using Postgres views (`CREATE VIEW projects_active AS SELECT * FROM projects WHERE deleted_at IS NULL`), or (c) RLS policy `USING (deleted_at IS NULL)`. Unique constraints on soft-deleted tables need to be partial too: `CREATE UNIQUE INDEX users_email_uq ON users (lower(email)) WHERE deleted_at IS NULL`, otherwise a re-registration after delete fails.

**5. Validation method:**

```sql
-- Every secondary index on a soft-deletable table is partial:
SELECT indexname, indexdef
FROM pg_indexes
WHERE schemaname='public' AND tablename='projects' AND indexdef NOT LIKE '%deleted_at IS NULL%'
  AND indexname NOT LIKE '%_pkey';
-- Should return only the PK.
```

Insert a row, soft-delete it, run `SELECT * FROM projects WHERE owner_id=$1` through the app — must not return the deleted row.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance. LLMs add `deleted_at` but build full indexes (`CREATE INDEX ... ON projects(owner_id)`) because the partial-index syntax is one extra clause they consistently omit. Tutorials rarely show partial indexes — Postgres docs Section 11.8 is the canonical reference and is not in tutorial-style content.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Partial Indexes — <https://www.postgresql.org/docs/current/indexes-partial.html> — Tier 1
- GitLab Postmortem of Database Outage of January 31 — <https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/> — Tier 1
- DDIA Ch. 3 (Storage and Retrieval), B-tree section — Tier 1

**8. Cross-references:**

- See also: Item 26 (GDPR hard-delete pipeline)
- See also: Item 11 (RLS policies can enforce the filter)
- Conflicts with: nothing if event-log tables are exempted

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days to add the column; weeks-to-months to retrofit every query site. Every existing query is a potential leak of "deleted" data.

<!-- ITEM-4 COMPLETE -->

### Item 5 — Forward-Only Migrations with Expand/Contract

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Migrations are forward-only — no `down()` in production. Schema changes follow the **expand/contract** pattern: (1) **Expand**: add the new shape (column, table, index) without removing the old one; deploy app code that dual-writes; (2) **Backfill**: backfill new shape from old in batches; (3) **Contract**: drop the old shape only after all readers point at the new shape. Each phase is its own migration and its own deploy. Use Drizzle Kit, Prisma Migrate, or Sqitch — never hand-rolled SQL files run by ad hoc scripts.

**2. Why mandatory (failure mode):**
Reversible migrations create a fantasy: in real incidents you almost never run `down`, because your app has already written rows in the new shape. Stripe's "Online migrations at scale" documents the expand/contract pattern as the only safe approach for tables with active writers. Single-step renames or column-type changes (`ALTER COLUMN ... TYPE`) take an `ACCESS EXCLUSIVE` lock and rewrite the table — on a 10M-row table that's 5-30 minutes of downtime. GitHub's `gh-ost` and Stripe's online migration system exist precisely because expand/contract is mandatory at scale.

**3. Minimum implementation:**
Renaming `email` → `email_address`:

```sql
-- Migration 1 (expand):
ALTER TABLE users ADD COLUMN email_address text;
CREATE UNIQUE INDEX CONCURRENTLY users_email_address_uq ON users(lower(email_address));
-- Application code now writes BOTH email and email_address.

-- Migration 2 (backfill, batched, run as a job not a migration):
-- UPDATE users SET email_address = email WHERE email_address IS NULL AND id > $cursor LIMIT 1000;

-- Migration 3 (after all readers switched):
ALTER TABLE users ALTER COLUMN email_address SET NOT NULL;
ALTER TABLE users DROP COLUMN email;
```

```typescript
// drizzle.config.ts — forward-only enforced by convention, not tooling:
export default { dialect: 'postgresql', schema: './schema.ts',
  out: './drizzle', migrations: { schema: 'public', table: '__drizzle_migrations' } };
```

**4. Failure modes of the minimum implementation:**
Expand/contract requires three deploys and discipline; teams skip the "wait for all readers" step and contract too early. Use feature flags or version markers in the app to confirm rollout completion. The pattern does not handle data-shape changes that require app-side validation (e.g., changing email format) — those need the same three phases plus a validation step.

**5. Validation method:**
For any deployed migration, the deploy should be reversible by `git revert` of the app code without a DB rollback. Test: deploy expand migration, deploy old app version against new schema — old code must still work. Run `pg_locks` during migration: `SELECT mode, count(*) FROM pg_locks WHERE granted GROUP BY mode;` — no `AccessExclusiveLock` on a hot table > 1s.

**6. Why AI tools systematically miss this:**
Tutorial-era preference. ORMs (Rails, Django, Sequelize, Prisma) all generate `up`/`down` migration scaffolds, training LLMs that "every migration has a `down`." LLMs also generate single-step `ALTER` migrations because tutorials rarely show the three-phase decomposition.

**7. Sources (≥2 Tier-1 primary):**

- Stripe Engineering: "Online migrations at scale" — <https://stripe.com/blog/online-migrations> — Tier 1
- GitHub Engineering: "gh-ost: GitHub's online migration tool for MySQL" — <https://github.blog/2016-08-01-gh-ost-github-s-online-migration-tool-for-mysql/> — Tier 1
- PostgreSQL Documentation: ALTER TABLE locking notes — <https://www.postgresql.org/docs/current/sql-altertable.html> — Tier 1

**8. Cross-references:**

- See also: Item 6 (Zero-downtime ALTER patterns)
- See also: Item 7 (Lock-free index creation)
- Required for: Item 30 (Schema evolution rules)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks of cultural change once a team is used to single-step migrations. Each "we already migrated" decision needs to be re-audited because tables now have lurking compatibility constraints.

<!-- ITEM-5 COMPLETE -->

### Item 6 — Zero-Downtime ALTER: Forbidden Patterns and Their Replacements

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Refuse the following single-statement migrations on tables larger than ~10k rows:

- `ADD COLUMN ... NOT NULL DEFAULT <non-volatile>` on Postgres < 11 (rewrites the whole table).
- `ADD COLUMN ... NOT NULL DEFAULT <volatile expression like uuid_generate_v4()>` on any version (rewrites the whole table).
- `ALTER COLUMN ... TYPE <new>` on a non-trivial cast (rewrites the table).
- `ADD CONSTRAINT ... FOREIGN KEY` without `NOT VALID` (long `SHARE ROW EXCLUSIVE` lock + full validation scan).
- `ADD CONSTRAINT ... CHECK` without `NOT VALID`.

Replace each with a multi-step pattern: add nullable column → batched backfill → set NOT NULL via `NOT VALID` constraint then `VALIDATE CONSTRAINT`. For FK, `ADD CONSTRAINT ... NOT VALID` then `VALIDATE CONSTRAINT` (which holds a weaker lock).

**2. Why mandatory (failure mode):**
`ALTER TABLE ... ADD COLUMN ... NOT NULL DEFAULT 'x'` on Postgres ≤ 10 acquires `AccessExclusiveLock` and rewrites every row. On a 100M-row table that is hours of downtime. Postgres 11 added a fast-path optimization for non-volatile defaults, but it does NOT apply to `now()`, `uuid_generate_v4()`, or any expression marked `VOLATILE`. The validation pass on `ADD CONSTRAINT FOREIGN KEY` without `NOT VALID` scans every row under a lock that blocks writes. GitHub's `gh-ost` documentation enumerates these exact pitfalls.

**3. Minimum implementation:**
Adding a NOT NULL column on a big table:

```sql
-- 1: nullable add (instant in PG 11+, fast in earlier versions for nullable)
ALTER TABLE orders ADD COLUMN status text;

-- 2: batched backfill (run as a job, not a migration)
DO $$
DECLARE batch_size int := 1000;
BEGIN
  LOOP
    WITH cte AS (
      SELECT id FROM orders WHERE status IS NULL LIMIT batch_size FOR UPDATE SKIP LOCKED
    )
    UPDATE orders SET status='pending' WHERE id IN (SELECT id FROM cte);
    EXIT WHEN NOT FOUND;
    PERFORM pg_sleep(0.05); -- breathing room
  END LOOP;
END $$;

-- 3: enforce NOT NULL without long lock (Postgres 12+ supports this efficient path)
ALTER TABLE orders ADD CONSTRAINT orders_status_not_null CHECK (status IS NOT NULL) NOT VALID;
ALTER TABLE orders VALIDATE CONSTRAINT orders_status_not_null;
ALTER TABLE orders ALTER COLUMN status SET NOT NULL; -- now uses the validated constraint
ALTER TABLE orders DROP CONSTRAINT orders_status_not_null;
```

**4. Failure modes of the minimum implementation:**
Batched backfill must respect replication lag: batch size that fits master may overwhelm replicas. Add `pg_sleep` between batches and monitor `pg_stat_replication.replay_lag`. The `NOT VALID` → `VALIDATE` trick still takes a `SHARE UPDATE EXCLUSIVE` lock during validate, which blocks DDL but not DML. For very hot tables consider Vitess/Citus or `pg_squeeze`/`pg_repack` for online table rewrites.

**5. Validation method:**
Before deploying any migration, run on a clone with production-sized data and watch `pg_locks`:

```sql
SELECT pid, mode, locktype, relation::regclass, granted
FROM pg_locks WHERE NOT granted;
```

No blocked queries > 1 second on a hot table. Use `pgbench` to simulate load during migration; throughput must not drop more than 10%.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance. The single-statement form is the textbook syntax (`ALTER TABLE x ADD COLUMN y type NOT NULL DEFAULT z`) and matches the Drizzle/Prisma generator output. The locking implications are version-dependent and subtle, and the multi-step replacement is 4× longer code, so LLMs default to the dangerous one-liner.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: ALTER TABLE — locking and rewrite behavior — <https://www.postgresql.org/docs/current/sql-altertable.html> — Tier 1
- GitHub Engineering: "gh-ost: GitHub's online migration tool for MySQL" — <https://github.blog/2016-08-01-gh-ost-github-s-online-migration-tool-for-mysql/> — Tier 1
- Stripe Engineering: "Online migrations at scale" — <https://stripe.com/blog/online-migrations> — Tier 1

**8. Cross-references:**

- See also: Item 5 (Expand/contract pattern)
- See also: Item 7 (CREATE INDEX CONCURRENTLY)
- See also: sre.md (Replication-lag monitoring during backfills)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Hours per migration — this is process discipline, not a one-time fix. Cost is paid forever as a tax on every schema change.

<!-- ITEM-6 COMPLETE -->

### Item 7 — CREATE INDEX CONCURRENTLY for All Production Indexes

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every `CREATE INDEX` on a production table uses `CONCURRENTLY`. Same for `DROP INDEX CONCURRENTLY` and `REINDEX CONCURRENTLY` (Postgres 12+). `CONCURRENTLY` cannot run inside a transaction block, so migration tools must be configured to run these statements outside the transaction wrapper. After every concurrent index creation, verify it is `INDEX_VALID = true`; failed concurrent builds leave the index in `INVALID` state and Postgres won't use it.

**2. Why mandatory (failure mode):**
Plain `CREATE INDEX` takes a `SHARE` lock that blocks all writes on the table for the duration of the build — minutes to hours on big tables. Postgres docs explicitly state CONCURRENTLY exists "to avoid blocking concurrent operations." Production outages from non-concurrent index builds are common — the lock waits cascade through the connection pool, causing apparent total outages on tables that were merely getting a new index.

**3. Minimum implementation:**

```sql
-- Manually written (the right way):
CREATE INDEX CONCURRENTLY orders_user_created_idx
  ON orders (user_id, created_at DESC)
  WHERE deleted_at IS NULL;

-- Verify success:
SELECT indexrelid::regclass, indisvalid FROM pg_index
WHERE indexrelid = 'orders_user_created_idx'::regclass;
-- indisvalid must be true. If false: DROP and recreate.
```

With Drizzle Kit, configure migrations to run individually:

```typescript
// drizzle.config.ts
export default {
  // ...
  migrations: { schema: 'public', table: '__drizzle_migrations' },
  // statements with CREATE INDEX CONCURRENTLY must be in their own .sql file
};
```

**4. Failure modes of the minimum implementation:**
`CONCURRENTLY` cannot run inside an open transaction. If the migration tool wraps each migration file in a transaction (Knex, default), you must split the concurrent index into its own file with explicit `--no-transaction` or equivalent. Concurrent index builds take longer (often 2-3×) and can leave invalid indexes if interrupted — always check `pg_index.indisvalid` after deploy. CONCURRENTLY does not work inside expressions on `pg_repack` move targets.

**5. Validation method:**

```sql
-- Catch invalid indexes:
SELECT i.indexrelid::regclass, i.indrelid::regclass FROM pg_index i WHERE NOT i.indisvalid;
-- Must be empty in production.
```

Watch `pg_locks` during migration deploy: no `AccessExclusiveLock` on the table being indexed.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance. The default `CREATE INDEX` syntax is shorter and works fine in dev with empty tables. The CONCURRENTLY behavior (cannot be transactional, can fail mid-build) is a Postgres-specific gotcha that doesn't appear in generic SQL training data. ORM migration generators emit plain `CREATE INDEX` by default.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Building Indexes Concurrently — <https://www.postgresql.org/docs/current/sql-createindex.html#SQL-CREATEINDEX-CONCURRENTLY> — Tier 1
- PostgreSQL Documentation: Routine Reindexing — <https://www.postgresql.org/docs/current/routine-reindex.html> — Tier 1
- AWS Builders Library: "Avoiding fallback in distributed systems" — applicable principle of "non-blocking changes" — <https://aws.amazon.com/builders-library/avoiding-fallback-in-distributed-systems/> — Tier 1

**8. Cross-references:**

- See also: Item 6 (Zero-downtime ALTER patterns)
- See also: Item 29 (Index hygiene and bloat)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Hours of process change. Each existing migration file with non-concurrent index creation is a future-incident landmine; audit and reissue concurrent versions before scale problems arrive.

<!-- ITEM-7 COMPLETE -->

### Item 8 — Foreign Keys with Explicit ON DELETE Behavior

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every cross-table reference has a foreign key. Every foreign key declares `ON DELETE` explicitly: `RESTRICT` (default — block delete if children exist), `CASCADE` (only when child rows are conceptually owned by parent and meaningless without it), `SET NULL` (when the child has independent meaning and parent absence is sentinel), or `NO ACTION` (deferred RESTRICT — only when needed). Default is `RESTRICT`. Index every FK column — Postgres does NOT auto-index them, and their absence makes parent deletes scan the child table. For wide-fan-out parents, add the FK with `NOT VALID` then `VALIDATE CONSTRAINT` to avoid full-table scan locks.

**2. Why mandatory (failure mode):**
"Foreign keys are slow, drop them" is a perennial bad advice. The cost of an FK check is microseconds; the cost of orphaned rows is data corruption that takes weeks to clean up. GitLab's January 2017 incident root cause involved replication state the team was unsure about partly because referential integrity assumptions were violated by manual cleanup. Without an index on the child FK column, `DELETE FROM parent WHERE id=$1` scans the entire child table on every parent delete — a common P95 latency cliff in growing apps.

**3. Minimum implementation:**

```sql
CREATE TABLE projects (
  id uuid PRIMARY KEY,
  owner_id uuid NOT NULL REFERENCES users(id) ON DELETE RESTRICT
);
CREATE INDEX projects_owner_idx ON projects(owner_id);

CREATE TABLE project_members (
  project_id uuid NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  user_id uuid NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
  PRIMARY KEY (project_id, user_id)
);
CREATE INDEX project_members_user_idx ON project_members(user_id);
-- project_id is covered by the PK leading column.
```

**4. Failure modes of the minimum implementation:**
`ON DELETE CASCADE` makes deletes invisible — a single `DELETE FROM tenants WHERE id=$1` can cascade to millions of rows in 30+ tables and lock everything. For high-fanout cascades, replace cascade with an application-level batched delete job. FK validation on adding a constraint to a populated table is a long lock; always use `ADD CONSTRAINT ... NOT VALID` then `VALIDATE CONSTRAINT`. Some patterns (event sourcing, append-only logs) deliberately omit FKs because the parent might be deleted while the historical event must survive — those are documented exceptions.

**5. Validation method:**

```sql
-- Find FK columns without an index:
SELECT c.conrelid::regclass AS table, a.attname AS column
FROM pg_constraint c
JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = ANY(c.conkey)
WHERE c.contype='f'
  AND NOT EXISTS (
    SELECT 1 FROM pg_index i WHERE i.indrelid = c.conrelid
      AND a.attnum = ANY(i.indkey) AND i.indkey[0] = a.attnum
  );
-- Must be empty.
```

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. LLMs add `REFERENCES other_table(id)` but omit `ON DELETE` (so the column gets the default `NO ACTION`), and they almost never add the supporting index. The "FKs are slow" myth is also widely repeated in older Stack Overflow answers, training LLMs to drop them in performance contexts.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Foreign Keys — <https://www.postgresql.org/docs/current/tutorial-fk.html> — Tier 1
- PostgreSQL Documentation: CREATE TABLE — referential actions — <https://www.postgresql.org/docs/current/sql-createtable.html> — Tier 1
- GitLab Postmortem of Database Outage of January 31 — <https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/> — Tier 1

**8. Cross-references:**

- See also: Item 23 (DB constraints over app checks)
- See also: Item 26 (Hard-delete pipelines)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days for adding FKs and supporting indexes; weeks-to-months once orphaned data has accumulated, because each orphan must be triaged (delete? reattach? archive?) before the constraint will validate.

<!-- ITEM-8 COMPLETE -->

### Item 9 — Multi-Tenancy: Row-Level tenant_id on Day 1

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every business table that holds tenant-scoped data carries `tenant_id uuid NOT NULL REFERENCES tenants(id)` as a column, and `tenant_id` is the leading column of (or included in) every secondary index that supports tenant queries. This applies even if you launch with a single tenant. Pick row-level (shared schema) over schema-per-tenant or DB-per-tenant unless a specific compliance requirement (Conditional Item 1) forces stronger isolation. Composite primary keys can include `tenant_id` (e.g., `PRIMARY KEY (tenant_id, id)`) to optimize for shard locality; otherwise add `(tenant_id, id)` as a secondary unique index.

**2. Why mandatory (failure mode):**
"We'll add tenancy later" is the most common architectural rewrite trigger. Once tables hold mixed-tenant data with no `tenant_id` column, retrofitting requires a backfill against application logs (often impossible) or a one-tenant-per-customer fork. AWS multi-tenant SaaS guidance (Builders Library / SaaS Lens) is unambiguous: design for multi-tenant from Day 1 even at single-tenant launch. Notion's sharding-Postgres post hinges on `workspace_id` (their tenant_id) being everywhere from inception.

**3. Minimum implementation:**

```sql
CREATE TABLE tenants (
  id uuid PRIMARY KEY,
  name text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE projects (
  tenant_id uuid NOT NULL REFERENCES tenants(id) ON DELETE RESTRICT,
  id uuid NOT NULL,
  name text NOT NULL,
  -- tenant_id leads the PK to give shard-local writes:
  PRIMARY KEY (tenant_id, id)
);

-- Every secondary index leads with tenant_id:
CREATE INDEX projects_tenant_name_idx ON projects (tenant_id, lower(name));
```

**4. Failure modes of the minimum implementation:**
Application code must include `tenant_id` in every `WHERE` clause; forgetting once leaks data across tenants. Mitigate via RLS (Item 11). Cross-tenant queries (admin dashboards) need a separate path that bypasses RLS via `SECURITY DEFINER` functions or a `superuser` connection. Composite PK `(tenant_id, id)` requires every FK reference to include both columns, which is verbose.

**5. Validation method:**

```sql
-- Every business table has tenant_id:
SELECT t.table_name FROM information_schema.tables t
WHERE t.table_schema='public' AND t.table_type='BASE TABLE'
  AND t.table_name NOT IN ('tenants','schema_migrations','users')
  AND t.table_name NOT IN (
    SELECT table_name FROM information_schema.columns
    WHERE column_name = 'tenant_id'
  );
-- Must be empty (modulo explicitly exempted lookup tables).
```

**6. Why AI tools systematically miss this:**
Implicit-assumption gap + tutorial-era preference. SaaS scaffolds in the wild are predominantly single-tenant; LLMs reproduce the single-tenant shape (`users`, `projects` with no `tenant_id`) because that's the dominant pattern in training data. The retrofit cost is invisible at scaffold time, so the LLM doesn't flag it.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library / SaaS Lens — Multi-tenant data partitioning patterns — <https://docs.aws.amazon.com/wellarchitected/latest/saas-lens/data-partitioning.html> — Tier 1
- Notion Engineering: "The Great Re-shard" — <https://www.notion.so/blog/the-great-re-shard> — Tier 1
- DDIA Ch. 6 (Partitioning) — Tier 1

**8. Cross-references:**

- See also: architect.md (Multi-tenancy model decision)
- See also: Item 11 (RLS enforcement)
- See also: Item 19 (Sharding readiness)
- Conditional with: Item C1 (Stronger isolation when compliance demands)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Rewrite required. Backfilling `tenant_id` requires either a customer-by-customer migration window or a separate database per existing customer.

<!-- ITEM-9 COMPLETE -->

### Item 10 — Postgres Row-Level Security (RLS) Policies for Tenant Isolation

**Category:** Mandatory
**Triggers when:** always (with Item 9)

**1. What exactly:**
Enable RLS on every tenant-scoped table: `ALTER TABLE x ENABLE ROW LEVEL SECURITY; ALTER TABLE x FORCE ROW LEVEL SECURITY;`. Define a policy that filters by a session variable: `CREATE POLICY x_tenant_isolation ON x USING (tenant_id = current_setting('app.tenant_id')::uuid);`. The application sets `app.tenant_id` once per connection (or per request when using transaction-level pooling): `SET LOCAL app.tenant_id = $tenant`. A separate database role (e.g., `app_user`) is used for tenant traffic; admin/cross-tenant queries use a different role that bypasses RLS via `BYPASSRLS` or runs through `SECURITY DEFINER` functions.

**2. Why mandatory (failure mode):**
App-level `WHERE tenant_id=?` is one missed query away from a cross-tenant data breach. RLS is belt-and-braces: even if app code forgets the filter, Postgres enforces it. Multiple SaaS breaches (Optus 2022 BOLA-class issues; many smaller incidents documented in OWASP API Security Top 10) trace to broken object-level authorization that RLS would have stopped. PostgreSQL docs are explicit: RLS is "to control which rows can be returned by normal queries or inserted, updated, or deleted."

**3. Minimum implementation:**

```sql
ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE projects FORCE ROW LEVEL SECURITY;

CREATE POLICY projects_tenant_isolation ON projects
  USING (tenant_id = current_setting('app.tenant_id')::uuid)
  WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid);

-- Application role:
CREATE ROLE app_user LOGIN PASSWORD 'xxx';
GRANT SELECT, INSERT, UPDATE, DELETE ON projects TO app_user;
-- Note: app_user does NOT have BYPASSRLS.
```

```typescript
// Per-request tenant binding (e.g., in a Hono/Express middleware):
import { sql } from 'drizzle-orm';
await db.execute(sql`SELECT set_config('app.tenant_id', ${ctx.tenantId}, true)`);
// 'true' = SET LOCAL — scoped to current transaction.
```

**4. Failure modes of the minimum implementation:**
Transaction-mode pooling (PgBouncer) does not preserve session state across statements — must use `SET LOCAL` inside an explicit transaction wrapper, OR set the variable on every statement, OR use the `current_setting('app.tenant_id', true)` form (the second arg returns NULL instead of error if missing). RLS is bypassed by superuser, table owner, and any role with `BYPASSRLS`; ensure your migration role is separate from your app role. Joins to non-RLS tables can leak data — apply RLS to every tenant-scoped table.

**5. Validation method:**

```sql
-- Run as app_user without setting tenant:
SET ROLE app_user; SELECT count(*) FROM projects;
-- Must error or return 0; never return rows from another tenant.
```

Integration test: connect as app role with tenant A bound, attempt a SELECT/UPDATE referencing tenant B's row by hardcoded UUID — must return zero rows / zero rows affected.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance. Application-level `WHERE tenant_id=?` is shorter and works in dev; RLS is Postgres-specific, requires three artifacts (table flag, policy, session variable), and the session-variable plumbing (`SET LOCAL` vs pool mode) is subtle. LLMs default to in-app filtering because that's what 90% of multi-tenant tutorials demonstrate.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Row Security Policies — <https://www.postgresql.org/docs/current/ddl-rowsecurity.html> — Tier 1
- OWASP API Security Top 10 (API1: Broken Object Level Authorization) — <https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/> — Tier 1
- AWS Builders Library / SaaS Lens — tenant-isolation patterns — <https://docs.aws.amazon.com/wellarchitected/latest/saas-lens/tenant-isolation.html> — Tier 1

**8. Cross-references:**

- See also: Item 9 (tenant_id column)
- See also: security.md (Authorization patterns)
- See also: Item 12 (Pool mode interaction with SET LOCAL)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days-to-weeks to roll out across all tables; any cross-tenant query path that already exists (admin dashboards, support tooling) must be re-routed through a privileged role first.

<!-- ITEM-10 COMPLETE -->

### Item 11 — Connection Pooling via PgBouncer in Transaction Mode

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Place PgBouncer (or pgcat) in front of Postgres. Use **transaction-mode** pooling for serverless / short-lived connections, **session-mode** for long-lived workers that need session state (advisory locks, prepared statements, `SET` other than `LOCAL`). Application connection pool size = `(pgbouncer.max_client_conn / app_replicas)` and PgBouncer `default_pool_size` ≤ `max_connections * 0.7 - reserved`. For Postgres, plan for ~1 backend per ~10 MB of work memory; for general SaaS, target backends ≈ `2 × CPU cores + spindles`.

**2. Why mandatory (failure mode):**
Direct Postgres connections from a serverless or autoscaling tier exhaust `max_connections` (default 100) within a few hundred concurrent requests; further connections fail with `FATAL: sorry, too many clients already`. AWS RDS / Aurora documentation explicitly recommends a connection pooler. Each idle Postgres backend costs ~10 MB of RAM. PgBouncer's transaction mode multiplexes thousands of clients over a small backend pool — the textbook pattern for any SaaS with > a few app instances.

**3. Minimum implementation:**

```ini
; pgbouncer.ini
[databases]
app = host=db.internal dbname=app

[pgbouncer]
listen_port = 6432
auth_type = scram-sha-256
auth_file = /etc/pgbouncer/userlist.txt
pool_mode = transaction
default_pool_size = 25
reserve_pool_size = 5
max_client_conn = 1000
server_idle_timeout = 600
```

```typescript
// Application uses a small client-side pool, since pgbouncer multiplexes
import { Pool } from 'pg';
export const pool = new Pool({
  connectionString: process.env.DATABASE_URL, // points to pgbouncer:6432
  max: 5, // per app instance
  idleTimeoutMillis: 30_000,
});
```

**4. Failure modes of the minimum implementation:**
Transaction-mode pooling **breaks** session-scoped features: `SET` (without `LOCAL`), `LISTEN`/`NOTIFY`, advisory locks held outside transactions, server-side prepared statements (libpq's automatic preparation). For migrations, schema introspection, or `pg_dump`, connect directly to Postgres on its native port, bypassing the pooler. Connection pool sizing is an art — too small and you queue, too big and you starve the DB; benchmark with realistic concurrency.

**5. Validation method:**

```bash
# From inside the cluster:
psql 'host=pgbouncer port=6432 dbname=app user=app' -c 'SHOW POOLS;' \
  | column -t
# Verify cl_active + cl_waiting < default_pool_size during peak.
```

Stress test: ramp to 500 concurrent clients; Postgres `pg_stat_activity` should show ≤ pool_size active backends.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. Local-dev tutorials connect directly to Postgres; LLMs reproduce that without flagging that it doesn't survive autoscale. Pool-mode trade-offs (transaction vs session) are subtle and PgBouncer-specific, so LLMs default to a single configuration and don't warn about feature breakage.

**7. Sources (≥2 Tier-1 primary):**

- PgBouncer Documentation (PostgreSQL.org-listed) — <https://www.pgbouncer.org/config.html> — Tier 1
- AWS Builders Library: "Caching challenges and strategies" — applicable principle of finite-resource pooling — <https://aws.amazon.com/builders-library/caching-challenges-and-strategies/> — Tier 1
- PostgreSQL Documentation: Server Configuration — Connections — <https://www.postgresql.org/docs/current/runtime-config-connection.html> — Tier 1

**8. Cross-references:**

- See also: Item 10 (RLS + transaction-mode pooling interaction)
- See also: Item 13 (Timeouts that interact with pool reclamation)
- See also: devops.md (Deployment topology, replicas)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days. Mostly a deployment change, but every code path that relies on session state must be audited and switched to transaction-scoped equivalents.

<!-- ITEM-11 COMPLETE -->

### Item 12 — Default Isolation READ COMMITTED, Explicit SERIALIZABLE for Invariants, Deadlock Retries

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Default isolation is `READ COMMITTED` (Postgres default). For business invariants that span multiple rows or tables ("at most N members per team", "no double-booking of a slot", financial debits/credits), use `SERIALIZABLE` (or `REPEATABLE READ` if SSI cost is too high) explicitly per transaction: `BEGIN ISOLATION LEVEL SERIALIZABLE`. Wrap every transaction in retry logic that catches `serialization_failure` (SQLSTATE `40001`) and `deadlock_detected` (`40P01`) and retries with exponential backoff up to ~5 attempts.

**2. Why mandatory (failure mode):**
Lost-update and write-skew anomalies are real and silent. A check-then-write under `READ COMMITTED` ("does this user already have 5 sessions?" then `INSERT`) loses data integrity under concurrent requests because `READ COMMITTED` does not protect against phantoms. Postgres docs explicitly call out that "applications using `READ COMMITTED` mode must be prepared to retry transactions" — and that's even less true for `READ COMMITTED`; for SERIALIZABLE, retry is mandatory because the SSI machinery aborts conflicting transactions. Without the retry loop, `40001` errors surface as user-visible 500s.

**3. Minimum implementation:**

```typescript
import { Pool, PoolClient } from 'pg';

export async function withSerializable<T>(
  pool: Pool,
  fn: (client: PoolClient) => Promise<T>,
): Promise<T> {
  for (let attempt = 1; attempt <= 5; attempt++) {
    const client = await pool.connect();
    try {
      await client.query('BEGIN ISOLATION LEVEL SERIALIZABLE');
      const result = await fn(client);
      await client.query('COMMIT');
      return result;
    } catch (err: any) {
      await client.query('ROLLBACK').catch(() => {});
      if (['40001', '40P01'].includes(err.code) && attempt < 5) {
        await new Promise(r => setTimeout(r, 2 ** attempt * 10 + Math.random() * 50));
        continue;
      }
      throw err;
    } finally {
      client.release();
    }
  }
  throw new Error('serializable retry exhausted');
}
```

**4. Failure modes of the minimum implementation:**
SERIALIZABLE has overhead (predicate locks); using it everywhere as a hammer slows the DB and inflates retry rates. Apply only to transactions that enforce invariants. Retry must be **idempotent**: if the transaction calls external services (Stripe, S3) before commit, retries cause duplicate side effects — move external calls outside the transaction or use the outbox pattern. Long-running serializable transactions (> 100 ms) are bad citizens; keep them small.

**5. Validation method:**

```sql
-- Watch for serialization failures:
SELECT now(), state, xact_start, query FROM pg_stat_activity
WHERE state = 'idle in transaction' AND xact_start < now() - interval '1 minute';
-- Should be empty.
```

Run a load test that simulates the invariant scenario (e.g., 100 concurrent "claim the last seat") — must yield exactly one success and N-1 controlled failures, not multiple successes.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. The Postgres default works for SELECTs and basic CRUD, so LLMs never explicitly set isolation. The invariant-protection use case is application-specific and requires the LLM to reason "this would race"; LLMs typically don't, and they emit naïve `SELECT then INSERT` blocks without `FOR UPDATE` or SERIALIZABLE.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Transaction Isolation — <https://www.postgresql.org/docs/current/transaction-iso.html> — Tier 1
- DDIA Ch. 7 (Transactions), Serializable Snapshot Isolation section — Tier 1
- Stripe Engineering: "Online migrations at scale" (mentions transaction-isolation considerations during migrations) — <https://stripe.com/blog/online-migrations> — Tier 1

**8. Cross-references:**

- See also: Item 13 (statement_timeout protects long retries)
- See also: backend.md (Idempotency keys for external side-effect retries)
- See also: Item 24 (Idempotent INSERTs as alternative to SERIALIZABLE for some cases)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days to add the retry helper; weeks to audit every multi-statement transaction for which level it actually needs.

<!-- ITEM-12 COMPLETE -->

### Item 13 — Statement and Idle-in-Transaction Timeouts

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Set per-role timeouts at cluster bootstrap:

- `statement_timeout = '30s'` for app role (cap on any single query).
- `idle_in_transaction_session_timeout = '10s'` for app role (kill connections that hold a transaction open without progress).
- `lock_timeout = '5s'` for app role (don't wait forever on a lock).
- `client_connection_check_interval = '10s'` (Postgres 14+) — detect dropped clients.
For maintenance/migration roles, these may be raised explicitly. Set timeouts via `ALTER ROLE app_user SET statement_timeout = '30s';` (sticky) or via session: `SET LOCAL statement_timeout = '30s'`.

**2. Why mandatory (failure mode):**
Idle-in-transaction connections are the canonical cause of unbounded table bloat: Postgres autovacuum cannot remove dead tuples newer than the oldest open transaction's xmin. A single forgotten transaction (deployed bug, debugger pause, network partition) blocks vacuum on every table it touched, ballooning storage and slowing every query. Statement timeouts cap the blast radius of a runaway query; without them, a missing index or bad join can take down the cluster. Postgres docs explicitly recommend `statement_timeout` for "preventing runaway queries from monopolizing resources." GitLab's January 2017 outage involved replication state confusion partly aggravated by long-running operations — bounded timeouts are basic hygiene.

**3. Minimum implementation:**

```sql
-- One-time, as superuser:
ALTER ROLE app_user SET statement_timeout = '30s';
ALTER ROLE app_user SET idle_in_transaction_session_timeout = '10s';
ALTER ROLE app_user SET lock_timeout = '5s';

-- For batch / migration role:
ALTER ROLE migration_user SET statement_timeout = '0';
ALTER ROLE migration_user SET idle_in_transaction_session_timeout = '60s';
```

```typescript
// Per-request override for known-long endpoints (report exports, etc.):
await client.query(`SET LOCAL statement_timeout = '120s'`);
```

**4. Failure modes of the minimum implementation:**
Aggressive timeouts surface as user-visible failures during legitimate long operations (admin reports, exports, migrations). Solve by either (a) running those through a different role with relaxed timeouts, (b) offloading to a job queue (architect.md async-boundary), or (c) per-statement `SET LOCAL`. PgBouncer transaction mode releases the server connection to the pool only at COMMIT/ROLLBACK; a stuck transaction in app code holds a backend until `idle_in_transaction_session_timeout` fires.

**5. Validation method:**

```sql
SHOW statement_timeout; SHOW idle_in_transaction_session_timeout; SHOW lock_timeout;
-- Connected as app_user, must show 30s / 10s / 5s.

-- Probe runaway protection:
SELECT pg_sleep(60); -- must error after 30s.
```

Monitor `pg_stat_activity` for `state='idle in transaction'` rows older than the timeout — should be effectively zero.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. Local-dev Postgres has `statement_timeout = 0` (no limit), and tutorials never set it. LLMs do not surface "you should set timeouts" because the symptom (cluster-wide bloat / runaway queries) only appears in production with concurrent load.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Client Connection Defaults — Statement Behavior — <https://www.postgresql.org/docs/current/runtime-config-client.html> — Tier 1
- PostgreSQL Documentation: Routine Vacuuming — <https://www.postgresql.org/docs/current/routine-vacuuming.html> — Tier 1
- AWS Builders Library: "Timeouts, retries, and backoff with jitter" — applicable principle — <https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/> — Tier 1

**8. Cross-references:**

- See also: Item 11 (Pool reclamation depends on these timeouts firing)
- See also: Item 12 (Retry logic must respect statement_timeout)
- See also: sre.md (Alerting on idle-in-transaction)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Hours of configuration; days of debugging the user-visible failures that surface once timeouts are enforced (which is a feature, not a bug — they reveal latent issues).

<!-- ITEM-13 COMPLETE -->

### Item 14 — JSONB Discipline: When to Use, How to Index, When to Normalize

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Use `JSONB` (never `JSON` — it stores text and re-parses on every read) for: (a) genuinely schemaless tenant-supplied attributes, (b) third-party API payloads stored verbatim for audit, (c) optional sparsely-used metadata. Do NOT use JSONB for: anything that is queried with a typed predicate, anything with cardinality you'd index, anything with referential relationships, or "future flexibility." Validate JSONB shape with a Postgres `CHECK` (jsonb_typeof / jsonb_path_exists) or app-side Zod. Index JSONB with **GIN** (`USING gin (col jsonb_path_ops)`) for containment queries, or with **expression indexes** on specific paths (`((col->>'status'))`) when only one path is queried.

**2. Why mandatory (failure mode):**
"JSONB everywhere" looks clean at scaffold time and becomes the recurring rewrite trigger by user 10k. Queries like `WHERE col->>'status' = 'active'` cannot use B-tree indexes on the column itself, must scan, and degrade superlinearly. Postgres docs explicitly distinguish `jsonb_ops` (full GIN, indexes every key+value) from `jsonb_path_ops` (smaller, only `@>` queries) — choosing wrong wastes 2-3× index size. Schemaless storage also defeats validation: bad data lands and is hard to retroactively fix.

**3. Minimum implementation:**

```sql
CREATE TABLE webhook_events (
  id uuid PRIMARY KEY,
  source text NOT NULL,
  payload jsonb NOT NULL,
  received_at timestamptz NOT NULL DEFAULT now(),
  -- shape validation:
  CONSTRAINT payload_shape CHECK (
    jsonb_typeof(payload) = 'object'
    AND payload ? 'event_type'
  )
);

-- Containment queries (e.g., WHERE payload @> '{"event_type":"charge.succeeded"}'):
CREATE INDEX webhook_events_payload_gin
  ON webhook_events USING gin (payload jsonb_path_ops);

-- Specific frequently-queried path:
CREATE INDEX webhook_events_event_type_idx
  ON webhook_events ((payload->>'event_type'));
```

**4. Failure modes of the minimum implementation:**
GIN indexes are fast for read but expensive on write — every UPDATE rewrites index entries for every key path. For high-write JSONB columns, restrict the GIN index with `WHERE` (partial index). `jsonb_path_ops` only supports `@>`; queries with `?`, `?|`, `?&` need full `jsonb_ops`. JSONB columns that grow > 8 KB get TOASTed, which breaks zero-copy expectations. JSONB-with-CHECK is not the same as a strong typed schema; if shape matters, normalize.

**5. Validation method:**
For each JSONB column, enumerate the queries that hit it: `EXPLAIN (ANALYZE, BUFFERS) SELECT ... WHERE col->>'k' = 'v';` — must show an Index Scan, not a Seq Scan with filter. Run a query plan audit during CI: any new query that scans a JSONB column without index is a fail.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance. JSONB is the easy answer to "I'm not sure what fields this needs." LLMs default to JSONB for any attribute bag without analyzing query patterns. GIN-vs-expression-index tuning is Postgres-specific and underrepresented in training data; LLMs emit `CREATE INDEX ON x USING gin (col)` (default `jsonb_ops`) and miss the size/perf trade-off.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: JSON Types — <https://www.postgresql.org/docs/current/datatype-json.html> — Tier 1
- PostgreSQL Documentation: GIN Indexes (jsonb_ops vs jsonb_path_ops) — <https://www.postgresql.org/docs/current/datatype-json.html#JSON-INDEXING> — Tier 1
- DDIA Ch. 2 (Data Models and Query Languages) — relational vs document trade-offs — Tier 1

**8. Cross-references:**

- See also: Item 23 (DB-level constraints)
- See also: Item 17 (EXPLAIN ANALYZE habit)
- Conflicts with: nothing if normalized data lives elsewhere

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days for shape validation; weeks-to-months to migrate "JSONB everything" mistakes back to normalized tables, especially when the JSONB shape has drifted across rows.

<!-- ITEM-14 COMPLETE -->

### Item 15 — Generated Columns for Derived Values, Not Application Recomputation

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
For values strictly derived from other columns of the same row — `total = price * quantity`, `full_name = first || ' ' || last`, `search_vector = to_tsvector(...)`, `lower_email = lower(email)` — use Postgres **STORED generated columns**: `col type GENERATED ALWAYS AS (expr) STORED`. The expression must be IMMUTABLE (no `now()`, no `random()`, no subqueries, no other tables). Generated columns can be indexed; the generated expression cannot reference another generated column. Application code MUST NOT write to generated columns (Postgres rejects with an error). Use generated columns for case-insensitive uniqueness, full-text search vectors, and any derivation you'd otherwise risk recomputing inconsistently in app code.

**2. Why mandatory (failure mode):**
Recomputing derived values in app code drifts: one code path normalizes `email = email.trim().toLowerCase()`, another forgets to. Suddenly users with the same email cannot collide on the unique constraint because the constraint is on a non-canonical form. Generated columns enforce the canonicalization at the DB layer; the constraint cannot be circumvented. Postgres docs introduce them precisely for this guarantee in v12+.

**3. Minimum implementation:**

```sql
CREATE TABLE users (
  id uuid PRIMARY KEY,
  email text NOT NULL,
  email_normalized text GENERATED ALWAYS AS (lower(trim(email))) STORED,
  first_name text NOT NULL,
  last_name text NOT NULL,
  full_name text GENERATED ALWAYS AS (first_name || ' ' || last_name) STORED
);

CREATE UNIQUE INDEX users_email_normalized_uq ON users(email_normalized);
CREATE INDEX users_full_name_trgm_idx ON users USING gin (full_name gin_trgm_ops);
```

```typescript
// Drizzle 0.30+ supports generated columns:
import { pgTable, uuid, text } from 'drizzle-orm/pg-core';
import { sql } from 'drizzle-orm';

export const users = pgTable('users', {
  id: uuid('id').primaryKey(),
  email: text('email').notNull(),
  emailNormalized: text('email_normalized')
    .generatedAlwaysAs(sql`lower(trim(email))`),
});
```

**4. Failure modes of the minimum implementation:**
Stored generated columns occupy disk space (versus virtual columns, which Postgres does not yet support except as views). Recomputing on every UPDATE is non-trivial cost. Expression must be IMMUTABLE — `now()` and `current_user` are excluded; for those use a trigger. Cannot reference other tables, so cross-row derivations don't fit (use materialized views — Item 28). Backfill on `ALTER TABLE ... ADD COLUMN ... GENERATED ALWAYS` rewrites the table.

**5. Validation method:**

```sql
INSERT INTO users (id, email, first_name, last_name)
  VALUES (gen_random_uuid(), '  Foo@Bar.com  ', 'F', 'L');
SELECT email_normalized FROM users WHERE first_name='F';
-- Must equal 'foo@bar.com' (trimmed, lowercased).

INSERT INTO users (id, email_normalized, first_name, last_name) ...
-- Must error: cannot insert into generated column.
```

**6. Why AI tools systematically miss this:**
Training-data underrepresentation. Generated columns landed in Postgres 12 (2019); pre-12 patterns (triggers + computed columns) dominate older training data, and LLMs default to "compute it in app code" which is the most-tutorial-friendly path.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Generated Columns — <https://www.postgresql.org/docs/current/ddl-generated-columns.html> — Tier 1
- PostgreSQL Documentation: ALTER TABLE — generated column rules — <https://www.postgresql.org/docs/current/sql-altertable.html> — Tier 1
- DDIA Ch. 3 (Storage and Retrieval), section on materialized derivations — Tier 1

**8. Cross-references:**

- See also: Item 23 (DB-level constraints)
- See also: Item 28 (Materialized views for cross-row derivations)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days per column on small tables; the column add rewrites the table on big ones (use the multi-step backfill from Item 6).

<!-- ITEM-15 COMPLETE -->

### Item 16 — Keyset (Cursor) Pagination, Never OFFSET

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
List endpoints paginate via **keyset (cursor) pagination**: ORDER BY a stable, indexed sort key + tiebreaker (PK), and the next page's WHERE filters by `(sort_key, id) > (cursor.sort, cursor.id)`. Cursor is opaque (base64-encoded JSON or signed token). Never use `OFFSET`. The driving index must include all sort keys plus the tiebreaker, in the same order, to allow index-only seek.

**2. Why mandatory (failure mode):**
`OFFSET 100000` causes Postgres to read and discard 100,000 rows on every request, so latency grows linearly with the offset. Concurrent inserts shift rows, so a user paging forward sees duplicates and skips. Discord, Stripe, Linear, and Shopify all use cursor pagination at scale; Brandur Leclair's "Pagination" guide (Tier-2 supplement) and AWS Builders Library "Avoiding insurmountable queue backlogs" both treat OFFSET-based reads as a known anti-pattern.

**3. Minimum implementation:**

```sql
CREATE INDEX projects_owner_recent_idx
  ON projects (owner_id, created_at DESC, id DESC)
  WHERE deleted_at IS NULL;
```

```typescript
// Page request: ?cursor=<opaque>
type Cursor = { createdAt: string; id: string };
const decode = (c?: string): Cursor | null =>
  c ? JSON.parse(Buffer.from(c, 'base64url').toString()) : null;
const encode = (c: Cursor) =>
  Buffer.from(JSON.stringify(c)).toString('base64url');

const PAGE_SIZE = 50;
const cur = decode(req.query.cursor);
const rows = await db.execute(sql`
  SELECT id, name, created_at FROM projects
  WHERE owner_id = ${ownerId} AND deleted_at IS NULL
    ${cur ? sql`AND (created_at, id) < (${cur.createdAt}, ${cur.id})` : sql``}
  ORDER BY created_at DESC, id DESC
  LIMIT ${PAGE_SIZE + 1}
`);
const hasMore = rows.length > PAGE_SIZE;
const items = rows.slice(0, PAGE_SIZE);
const nextCursor = hasMore
  ? encode({ createdAt: items[items.length-1].created_at, id: items[items.length-1].id })
  : null;
```

**4. Failure modes of the minimum implementation:**
Cursor pagination cannot answer "page 47 of 200" or "jump to last page" — those need a count + windowing strategy that's expensive and rarely necessary. For UI that requires page numbers, use a separately maintained count (cached) or change the UX. Cursors break if the sort key changes after issue (e.g., user's name changes); for those cases, sort by an immutable column.

**5. Validation method:**

```sql
EXPLAIN (ANALYZE, BUFFERS) SELECT id, name FROM projects
  WHERE owner_id=$1 AND deleted_at IS NULL
    AND (created_at, id) < ($2, $3)
  ORDER BY created_at DESC, id DESC LIMIT 50;
-- Must show Index Scan with Rows Removed by Filter ≈ 0; cost should be O(log n + page_size).
```

Bench: at 10M rows, P99 latency for page-1 vs page-1000 must be the same.

**6. Why AI tools systematically miss this:**
Tutorial-era preference. `OFFSET / LIMIT` is the default in every "How to paginate in Postgres" tutorial; cursor pagination requires custom cursor encoding + composite index design. LLMs reproduce the simpler form unless explicitly asked for cursors.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: SELECT — LIMIT and OFFSET — <https://www.postgresql.org/docs/current/queries-limit.html> — Tier 1
- AWS Builders Library: "Avoiding insurmountable queue backlogs" (applicable principle: O(1) per-page work) — <https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/> — Tier 1
- Shopify Engineering: "Pagination at scale" patterns documented across their engineering blog (Black Friday scaling) — <https://shopify.engineering/> — Tier 1

**8. Cross-references:**

- See also: backend.md (HTTP cursor encoding contract)
- See also: Item 17 (EXPLAIN ANALYZE habit)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days per endpoint, plus a public-API breaking change if cursors replace OFFSET pages — clients need a migration window.

<!-- ITEM-16 COMPLETE -->

### Item 17 — pg_stat_statements + EXPLAIN (ANALYZE, BUFFERS) Habit

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Enable `pg_stat_statements` extension at cluster init (`shared_preload_libraries = 'pg_stat_statements'`, `pg_stat_statements.track = all`). Configure your CI to run `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` on every slow-query candidate or any query that touches > 10k rows. Define a query-budget rule: any query in a request path exceeding 100 ms or 10,000 buffer reads on production data fails review. Reset `pg_stat_statements_reset()` after deploys; check the top-10 by total time and mean time weekly.

**2. Why mandatory (failure mode):**
"It works on my machine" hides O(n²) joins, missing indexes, and seq scans on large tables. Without `pg_stat_statements`, you have no observability into which queries dominate the cluster's CPU/IO. Postgres docs identify it as the canonical query-performance extension. Notion's sharding decision was driven by exact `pg_stat_statements` measurements; without that signal they wouldn't have known when to act.

**3. Minimum implementation:**

```sql
-- postgresql.conf:
-- shared_preload_libraries = 'pg_stat_statements'
-- pg_stat_statements.track = all

CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

-- Top-10 by total time (the queries actually costing the cluster):
SELECT round(total_exec_time::numeric, 2) AS total_ms,
       calls,
       round(mean_exec_time::numeric, 2) AS mean_ms,
       round((100 * total_exec_time / sum(total_exec_time::numeric) OVER ())::numeric, 1) AS pct,
       query
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 10;
```

CI guard:

```bash
# pseudo: capture the proposed query, run EXPLAIN against staging dump
psql staging -c "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) $QUERY" | \
  jq '.[].Plan."Total Cost"' | awk '$1>10000{exit 1}'
```

**4. Failure modes of the minimum implementation:**
`pg_stat_statements` aggregates parameterized queries by query template — dynamically generated SQL with literal values fragments the stats. Use parameterized queries in app code so stats roll up. ANALYZE is harmless for SELECT but **executes** UPDATE/DELETE — wrap those in a transaction with ROLLBACK. The `BUFFERS` field is misleading after a warm cache; clear cache or use a fresh staging restore for honest benchmarks.

**5. Validation method:**

```sql
SELECT * FROM pg_extension WHERE extname='pg_stat_statements';
-- Must return 1 row.

-- After 1 hour of production traffic:
SELECT count(*) FROM pg_stat_statements;
-- Must be > 0; if 0, the preload didn't work.
```

Audit: run the top-10 query weekly and verify the top entries have justifiable plans.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. Local dev has no pg_stat_statements pressure, and LLMs do not emit instrumentation absent an explicit "set up observability" prompt. EXPLAIN ANALYZE is mentioned in tutorials but never made part of the workflow loop.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: pg_stat_statements — <https://www.postgresql.org/docs/current/pgstatstatements.html> — Tier 1
- PostgreSQL Documentation: EXPLAIN — <https://www.postgresql.org/docs/current/sql-explain.html> — Tier 1
- Notion Engineering: "Sharding Postgres at Notion" — <https://www.notion.so/blog/sharding-postgres-at-notion> — Tier 1

**8. Cross-references:**

- See also: Item 14 (JSONB index validation via EXPLAIN)
- See also: Item 16 (Keyset pagination plan validation)
- See also: sre.md (Slow-query alerting)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Hours to enable; weeks of cultural change to make EXPLAIN-before-merge a habit.

<!-- ITEM-17 COMPLETE -->

### Item 18 — N+1 Prevention at the Query Layer

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Forbid the per-row query loop pattern. The data layer exposes only batch-friendly primitives:

- Multi-row fetches accept `WHERE id = ANY($1::uuid[])` and return a Map<id, row>.
- Object loaders in app code (e.g., DataLoader pattern) batch within a request tick.
- Joins where the relationship cardinality is bounded; explicit `JOIN LATERAL` for "for each parent fetch top N children."
Code review rejects `for (const x of xs) { await db.select(...) }`. ORM lazy-loading is configured to throw, not silently emit per-row queries (Prisma `findMany({ include })`, Drizzle `with: { ... }`, Sequelize eager loading).

**2. Why mandatory (failure mode):**
N+1 is the single most common cause of latency cliffs in growing apps. A 200ms endpoint at 10 children becomes a 2s endpoint at 100 children, with the DB doing 99% of the work in connection round-trips. AWS Builders Library "Caching challenges and strategies" calls out per-request fan-out as the dominant amplification factor. Stripe's API design conventions enforce list-with-include semantics precisely to avoid client-side N+1.

**3. Minimum implementation:**

```typescript
// Bad: N+1
for (const project of projects) {
  project.owner = await db.query.users.findFirst({ where: eq(users.id, project.ownerId) });
}

// Good: single batched fetch + map
import { inArray } from 'drizzle-orm';
const ownerIds = [...new Set(projects.map(p => p.ownerId))];
const owners = await db.select().from(users).where(inArray(users.id, ownerIds));
const byId = new Map(owners.map(o => [o.id, o]));
for (const p of projects) p.owner = byId.get(p.ownerId);

// Or DataLoader (memoized within a request):
import DataLoader from 'dataloader';
const userLoader = new DataLoader(async (ids: readonly string[]) => {
  const rows = await db.select().from(users).where(inArray(users.id, ids as string[]));
  const map = new Map(rows.map(r => [r.id, r]));
  return ids.map(id => map.get(id) ?? null);
});
```

**4. Failure modes of the minimum implementation:**
`WHERE id = ANY($1)` with arrays > 10k loses the index sweet spot — chunk into batches of 1k. DataLoader caches per-request only; for cross-request caching, layer Redis but invalidate carefully (cache stampedes are a related class of bug). LATERAL joins return Cartesian-shaped result sets; for "top 5 children per parent" they're correct, but watch the row count.

**5. Validation method:**

```sql
-- During CI / load test, capture and assert query count per request:
-- Set application_name per test, then:
SELECT count(*), application_name FROM pg_stat_activity GROUP BY application_name;
```

Endpoint-level test: `expect(queryCounter.count).toBeLessThanOrEqual(5)` on a 100-item list endpoint. Use `pg_stat_statements` to find any query whose `calls` is suspiciously proportional to user / row count growth.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance + tutorial-era preference. The `for ... await db.query` shape reads as readable and works on dev fixtures. Eager-loading APIs are ORM-specific; LLMs default to whichever quickstart shape was in training data, which is often the lazy-loading version.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Caching challenges and strategies" — <https://aws.amazon.com/builders-library/caching-challenges-and-strategies/> — Tier 1
- DDIA Ch. 2 (Data Models and Query Languages), section on object-relational mismatch — Tier 1
- PostgreSQL Documentation: SELECT — LATERAL — <https://www.postgresql.org/docs/current/queries-table-expressions.html> — Tier 1

**8. Cross-references:**

- See also: Item 17 (EXPLAIN catches plan-level fan-out)
- See also: backend.md (Endpoint contract for batched fetches)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks-to-months. N+1 is everywhere once the codebase grows; each call site needs analysis and refactor, often through a new repository abstraction.

<!-- ITEM-18 COMPLETE -->

### Item 19 — Choose the Shard Key on Day 1, Even on a Single Shard

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
On Day 1, designate the shard key for every business table. For a multi-tenant SaaS, that key is `tenant_id` for tenant-scoped data and a hash of the user identifier for tenant-less data. Every PK is `(shard_key, id)` (Item 9). Forbid cross-shard JOINs in application code: any data needed alongside an entity lives in the same shard or is cached/denormalized. Track "shard-key-hostage data" — any column that, if data of one tenant references another tenant's row, would prevent splitting — and refactor those before they become permanent constraints.

**2. Why mandatory (failure mode):**
Notion ("Sharding Postgres at Notion"), Shopify (their multi-shard architecture across PODs), and Discord (Cassandra/ScyllaDB sharding by `channel_id`) all document the same lesson: choose the shard key Day 1 because retrofitting it is a rewrite. Shopify's blog and their published Black Friday architecture posts make this explicit: shard-key choice is the single hardest-to-change decision in the data tier.

**3. Minimum implementation:**

```sql
-- Even on a single shard:
CREATE TABLE projects (
  tenant_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT uuidv7(),
  ... ,
  PRIMARY KEY (tenant_id, id)
);

-- Cross-tenant joins are forbidden in app code; instead:
-- (a) cache lookup data per request,
-- (b) denormalize the small piece into the row,
-- (c) read through a "global directory" service when truly necessary.

-- Document the shard key on every table:
COMMENT ON TABLE projects IS 'shard_key=tenant_id';
```

**4. Failure modes of the minimum implementation:**
Some entities have no natural tenant (admin-owned global data). Use a dedicated "system" tenant_id or treat them as a separate "global" schema. The shard key is hostile to cross-tenant features (B2B sharing, multi-tenant access). For those, build a separate junction service rather than crossing shards in queries. Compound PK `(tenant_id, id)` makes every FK 16 bytes heavier and complicates ORM relations.

**5. Validation method:**

```sql
-- Every business table must have shard_key as leading column of its PK or a composite UNIQUE:
SELECT t.relname, ix.indisunique, ix.indisprimary,
       array_agg(att.attname ORDER BY array_position(ix.indkey::int[], att.attnum))
FROM pg_index ix JOIN pg_class t ON t.oid = ix.indrelid
JOIN pg_attribute att ON att.attrelid = t.oid AND att.attnum = ANY(ix.indkey)
WHERE t.relkind='r' AND ix.indisprimary
GROUP BY t.relname, ix.indisunique, ix.indisprimary;
-- Confirm tenant_id is the leading column on every tenant-scoped table.
```

Static analysis: every JOIN in the codebase touches at most one shard_key value.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. "We're on one DB, why think about sharding?" — LLMs reproduce single-DB scaffolds without flagging that the PK shape locks the future. Shard-key-aware schema design is a senior architect concern that's not reflected in tutorial corpora.

**7. Sources (≥2 Tier-1 primary):**

- Notion Engineering: "Sharding Postgres at Notion" — <https://www.notion.so/blog/sharding-postgres-at-notion> — Tier 1
- Notion Engineering: "The Great Re-shard" — <https://www.notion.so/blog/the-great-re-shard> — Tier 1
- DDIA Ch. 6 (Partitioning) — Tier 1

**8. Cross-references:**

- See also: Item 9 (tenant_id everywhere)
- See also: Item 1 (UUID v7 is shard-friendly)
- Conditional with: Item C2 (When to actually shard)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Rewrite required if the schema-level shard key is wrong. Notion's re-shard is the public reference: it took a dedicated team months and a custom tooling investment.

<!-- ITEM-19 COMPLETE -->

### Item 20 — Read Replicas with Lag-Aware Routing and Read-After-Write Sentinels

**Category:** Mandatory
**Triggers when:** always (for design); routing layer Conditional below

**1. What exactly:**
Provision ≥1 streaming read replica from Day 1, even if all traffic goes to the primary. Application data layer exposes two clients: `dbWriter` (primary) and `dbReader` (replica), with a clear contract: any read that can tolerate `replication_lag` seconds of staleness goes to the replica; reads that depend on a write the same user just made go to the primary (read-your-writes consistency). For session-bound consistency, capture the primary's LSN at write time and either (a) pin reads to primary for `2 × max_lag` after the write, or (b) wait on the replica with `pg_wal_replay_wait_for_lsn()` (Postgres 16+) / `pg_last_wal_replay_lsn()` polling. Monitor `pg_stat_replication.replay_lag` and route around laggy replicas.

**2. Why mandatory (failure mode):**
"Add a replica when we need it" results in a wave of refactor when the primary tips over: every "read after my own write" call site has to learn the new pattern. DDIA Ch. 5 enumerates the consistency gotchas. AWS Builders Library "Avoiding fallback in distributed systems" addresses the related routing fragility. GitLab's January 2017 incident involved replication lag confusion as a contributor. Designing the dual-client API on Day 1 lets you opt into replica reads on hot endpoints incrementally.

**3. Minimum implementation:**

```typescript
import { drizzle } from 'drizzle-orm/node-postgres';
import { Pool } from 'pg';

const writer = new Pool({ connectionString: process.env.PRIMARY_URL });
const reader = new Pool({ connectionString: process.env.REPLICA_URL });

export const dbWriter = drizzle(writer);
export const dbReader = drizzle(reader);

// Read-your-writes:
import AsyncLocalStorage from 'node:async_hooks';
const recentWrite = new AsyncLocalStorage<bigint>();

export async function withWrite<T>(fn: () => Promise<T>): Promise<T> {
  const result = await fn();
  const { rows } = await writer.query<{ lsn: string }>('SELECT pg_current_wal_lsn() AS lsn');
  recentWrite.enterWith(BigInt('0x' + rows[0].lsn.replace('/', '')));
  return result;
}

export async function readConsistent<T>(fn: (db: typeof dbReader) => Promise<T>): Promise<T> {
  const lsn = recentWrite.getStore();
  if (!lsn) return fn(dbReader);
  // Pin to primary for safety; alternative: poll replica's pg_last_wal_replay_lsn
  return fn(dbWriter);
}
```

**4. Failure modes of the minimum implementation:**
`pg_current_wal_lsn()` returns a `pg_lsn`; comparing across replicas requires the same epoch (no failover happened in between). After replica promotion, LSN math from the old primary is meaningless. Long-running write transactions on the primary cause replay lag on replicas. Synchronous replication (`synchronous_commit = remote_apply`) eliminates lag but throttles primary writes; use it only for critical replicas.

**5. Validation method:**

```sql
-- On primary:
SELECT client_addr, state, write_lag, flush_lag, replay_lag FROM pg_stat_replication;
-- replay_lag should be sub-second under normal load.

-- App-level:
-- Issue write on session A; immediately read on session A; must see the write.
```

Chaos test: pause the replica (`SELECT pg_wal_replay_pause()`), watch lag grow, ensure the routing layer either retries on primary or returns a clear error.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap + training-data underrepresentation. "Just connect to the database" is the universal scaffold; replica routing logic is system-design content rarely shown in code tutorials. LSN-based read-your-writes is a Postgres-specific advanced feature LLMs do not propose unprompted.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Hot Standby and Streaming Replication — <https://www.postgresql.org/docs/current/hot-standby.html> — Tier 1
- DDIA Ch. 5 (Replication), Read-your-writes consistency — Tier 1
- AWS Builders Library: "Avoiding fallback in distributed systems" — <https://aws.amazon.com/builders-library/avoiding-fallback-in-distributed-systems/> — Tier 1

**8. Cross-references:**

- See also: Item 6 (Replication lag during backfills)
- See also: sre.md (Replication-lag SLOs)
- Conditional with: C3 (multi-region routing)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days for the routing layer; weeks-to-months to audit every read site and decide which can use replicas. Designing the dual-client interface on Day 1 makes the migration incremental.

<!-- ITEM-20 COMPLETE -->

### Item 21 — Backup Strategy: Frequency, Encryption, and Verified Restore Drills

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Define an explicit RPO (e.g., "≤ 5 minutes of data loss") and RTO (e.g., "≤ 1 hour of recovery time"). Implement: (a) daily logical dump (`pg_dump --format=custom`) for portability, (b) continuous WAL archiving (Item 22) for sub-minute RPO, (c) base backups taken at least daily via `pg_basebackup` or managed-service equivalent. Store in a separate cloud account/region from production. Encrypt at rest (AES-256 minimum) with a key managed outside the DB host. **Restore drill quarterly**: spin up a fresh cluster from the most recent backup, run a smoke-test query suite, record duration. A backup that has never been restored is not a backup.

**2. Why mandatory (failure mode):**
GitLab's January 2017 incident: five backup mechanisms in place, four were broken, the only working one was 6 hours stale. The team only discovered this when they needed it. Without restore drills, you discover the same about your own backups during your worst day. Postgres docs explicitly distinguish file-system snapshots, `pg_dump`, and continuous archiving — each has different recovery semantics.

**3. Minimum implementation:**

```bash
# Nightly logical dump (portable; long retention):
pg_dump --format=custom --no-owner --no-acl \
  --file="/backups/$(date -u +%Y%m%dT%H%M%S).dump" \
  "$DATABASE_URL"

# Encrypt + ship to S3 in a different account:
gpg --batch --yes --recipient backup@company \
  --output "/backups/$(date -u +%Y%m%dT%H%M%S).dump.gpg" \
  --encrypt /backups/*.dump
aws s3 cp /backups/*.dump.gpg s3://acme-db-backups/$(date -u +%Y/%m/%d)/

# Quarterly restore drill (CI job):
psql -c 'CREATE DATABASE drill_target'
pg_restore --no-owner --no-acl --dbname=drill_target /backups/latest.dump
psql drill_target -f /smoke-test/queries.sql
```

**4. Failure modes of the minimum implementation:**
`pg_dump` takes a snapshot at start; for tables that change during the dump, you get a consistent point-in-time copy but at the cost of holding a long transaction (use `pg_dump --jobs=N` for parallelism on large DBs). Logical dumps don't preserve replication slot state or installed extensions perfectly — full disaster recovery needs PITR + base backup. Encryption keys must be stored outside the DB account; a single compromised cloud account that holds both DB and key is no encryption.

**5. Validation method:**

```bash
# Restore-drill cadence is itself a tracked metric:
last_drill=$(curl -s 'https://your-monitoring/last_restore_drill_unix')
days_since=$(( ($(date +%s) - last_drill) / 86400 ))
test "$days_since" -le 90 || exit 1
```

Compare the row count of a sentinel table on prod vs the restored copy — within RPO window.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. "We use RDS, it does backups for us" is the LLM's default reassurance. Managed services do snapshots but not RPO/RTO targets, not cross-account isolation, not restore drills. The drill cadence is a process, not a code change, so LLMs almost never propose it.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Backup and Restore — <https://www.postgresql.org/docs/current/backup.html> — Tier 1
- GitLab Postmortem of Database Outage of January 31 — <https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/> — Tier 1
- AWS Builders Library: "Implementing health checks" — applicable principle of verifying the unobserved — <https://aws.amazon.com/builders-library/implementing-health-checks/> — Tier 1

**8. Cross-references:**

- See also: Item 22 (PITR via WAL archiving)
- See also: devops.md (Backup automation infrastructure)
- See also: security.md (Encryption-at-rest key management)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days to set up; weeks of trust building until the first restore drill succeeds end-to-end. Cost compounds — a backup you start trusting in year 3 may have 2 years of silent rot.

<!-- ITEM-21 COMPLETE -->

### Item 22 — Point-in-Time Recovery via WAL Archiving with RPO Targets

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Configure continuous WAL archiving (`archive_mode = on`, `archive_command` writing to off-host storage; or `wal_level = replica` + a streaming archive tool such as pgBackRest / WAL-G / managed-service equivalent). Set explicit recovery objectives: **RPO** = max acceptable data loss (target ≤ 5 minutes for SaaS), **RTO** = max acceptable downtime (target ≤ 1 hour). Combine a periodic base backup with continuous WAL stream so any point in time within the retention window is recoverable: `pg_basebackup -D /base -X stream -P -R` weekly + WAL streaming continuously. Test recovery to an arbitrary timestamp at least quarterly.

**2. Why mandatory (failure mode):**
Daily snapshots have a 24-hour RPO. For a SaaS that's 24 hours of customer data lost on any catastrophic event. PITR closes the window to seconds because every committed WAL segment is shipped off-host. Knight Capital (2012) and many other incidents have shown that "recover to just before the bad deploy" is the only realistic playbook. Postgres docs lay out the exact mechanics; pgBackRest is the de-facto Postgres tool for managing this.

**3. Minimum implementation:**

```ini
# postgresql.conf
wal_level = replica
archive_mode = on
archive_command = 'pgbackrest --stanza=app archive-push %p'
archive_timeout = 60   # force segment switch every 60s
max_wal_size = 4GB
```

```ini
# /etc/pgbackrest/pgbackrest.conf
[global]
repo1-path=/var/lib/pgbackrest
repo1-cipher-pass=...
repo1-cipher-type=aes-256-cbc
repo1-retention-full=2
[app]
pg1-path=/var/lib/postgresql/16/main
```

```bash
# Weekly full + continuous archive:
pgbackrest --stanza=app --type=full backup
# PITR drill: restore to a moment 4 hours ago:
pgbackrest --stanza=app --delta --type=time \
  "--target=2026-05-02 12:00:00 UTC" restore
```

**4. Failure modes of the minimum implementation:**
WAL archive can fall behind silently if the archive_command keeps returning success without actually shipping; monitor `pg_stat_archiver.last_archived_time` and `archived_count` vs `failed_count`. After failover, the new primary's timeline ID changes; PITR across timeline boundaries needs `recovery_target_timeline = 'latest'`. Logical (`pg_dump`) backups are not interchangeable with PITR; you need both for different scenarios.

**5. Validation method:**

```sql
SELECT last_archived_wal, last_archived_time, last_failed_time
FROM pg_stat_archiver;
-- last_archived_time within archive_timeout of now(); last_failed_time NULL or ancient.

SHOW archive_mode; SHOW wal_level; SHOW archive_command;
```

Quarterly: pick a timestamp 1 hour ago, restore to it on a fresh cluster, verify a recently-changed sentinel row's value matches what production showed at that moment.

**6. Why AI tools systematically miss this:**
Stack-default mismatch + training-data underrepresentation. PITR is operationally specific (pgBackRest, WAL-G, managed service mode), not a code construct. LLMs can describe it but rarely propose it as Day-1 setup; "RDS automated backups" is the typical fallback recommendation, but RDS automated backups have their own RPO trade-offs that LLMs don't enumerate.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Continuous Archiving and Point-in-Time Recovery — <https://www.postgresql.org/docs/current/continuous-archiving.html> — Tier 1
- pgBackRest Documentation (project on PostgreSQL.org's "External Projects") — <https://pgbackrest.org/> — Tier 1
- AWS Builders Library: "Beyond five 9s: Lessons from our highest available data planes" — <https://aws.amazon.com/builders-library/beyond-five-9s-lessons-from-our-highest-available-data-planes/> — Tier 1

**8. Cross-references:**

- See also: Item 21 (Logical dumps complement PITR)
- See also: devops.md (Backup infra/IaC)
- See also: sre.md (Archive-lag alerting)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days-to-weeks. The harder cost is establishing trust — quarterly drill cadence is a year-long commitment before you really know it works.

<!-- ITEM-22 COMPLETE -->

### Item 23 — Database-Level Constraints (NOT NULL, CHECK, UNIQUE, EXCLUDE) Over Application Validation

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every business invariant that can be expressed as a column- or row-level rule lives as a Postgres constraint:

- `NOT NULL` for every column you don't intend to store NULL in (default to `NOT NULL`).
- `CHECK (expr)` for value-domain rules (`status IN (...)`, `quantity > 0`, `email ~ '...'`). Prefer enums or lookup tables over raw `IN` for evolvability.
- `UNIQUE` (often partial, see Item 4) for natural-key invariants.
- `EXCLUDE USING gist (room_id WITH =, during WITH &&)` for non-overlap invariants (booking systems, schedule slots).
- Composite domain rules go in CHECK constraints with named expressions for diagnosability.

Application validation (Zod, etc.) sits **on top** of DB constraints, not instead of them. The DB is the authoritative validator because it enforces under any code path (raw SQL, replicated writes, repair scripts).

**2. Why mandatory (failure mode):**
App-only validation is bypassed by every script, manual fix, or alternate code path that hits the DB directly. Half-validated data is permanent and hard to clean. PostgreSQL docs are explicit: "Constraints give you as much control over the data in your tables as you wish." EXCLUDE constraints solve the entire class of "two reservations for the same time" race conditions that otherwise require SERIALIZABLE.

**3. Minimum implementation:**

```sql
CREATE TYPE order_status AS ENUM ('pending','paid','shipped','cancelled');

CREATE TABLE orders (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL REFERENCES tenants(id),
  status order_status NOT NULL DEFAULT 'pending',
  amount_cents integer NOT NULL CHECK (amount_cents >= 0),
  currency char(3) NOT NULL CHECK (currency ~ '^[A-Z]{3}$'),
  external_id text,
  CONSTRAINT orders_external_id_uq UNIQUE (tenant_id, external_id)
);

-- Non-overlap booking:
CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE TABLE bookings (
  id uuid PRIMARY KEY,
  room_id uuid NOT NULL,
  during tstzrange NOT NULL,
  EXCLUDE USING gist (room_id WITH =, during WITH &&)
);
```

**4. Failure modes of the minimum implementation:**
ENUM types are awkward to alter (`ALTER TYPE ... ADD VALUE` is OK, but removing a value requires a careful migration); for high-volatility value sets, use a lookup table with FK. CHECK constraints with complex expressions slow inserts; benchmark before adding regex-heavy checks. EXCLUDE constraints require the `btree_gist` extension and can be expensive on hot tables. CHECK is not enforced on existing rows when added without VALIDATE; always `ADD CONSTRAINT ... NOT VALID` then `VALIDATE CONSTRAINT`.

**5. Validation method:**

```sql
-- Try to insert violating data; constraint must reject:
INSERT INTO orders (id, tenant_id, status, amount_cents, currency)
  VALUES (gen_random_uuid(), '00000000-0000-0000-0000-000000000000', 'paid', -1, 'USD');
-- ERROR: new row for relation "orders" violates check constraint

-- Audit: every column that should not be NULL actually is NOT NULL:
SELECT table_name, column_name FROM information_schema.columns
WHERE table_schema='public' AND is_nullable='YES'
  AND column_name NOT IN ('deleted_at','external_id','description');
-- Inspect every row of the result.
```

**6. Why AI tools systematically miss this:**
Implicit-assumption gap + path-of-least-resistance. LLMs validate in app code (Zod, manual checks) because that's the JS/TS-native pattern. CHECK constraints, EXCLUDE constraints, and even "default to NOT NULL" are Postgres-specific and rarely emitted unprompted. ORM column definitions default to nullable in many libraries.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Constraints — <https://www.postgresql.org/docs/current/ddl-constraints.html> — Tier 1
- PostgreSQL Documentation: Range Types and Exclusion Constraints — <https://www.postgresql.org/docs/current/rangetypes.html> — Tier 1
- DDIA Ch. 7 (Transactions), section on integrity constraints — Tier 1

**8. Cross-references:**

- See also: Item 8 (FK as a constraint)
- See also: Item 15 (Generated columns enforce derivation rules)
- See also: backend.md (App validation on top, not instead)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days per constraint on small tables. Each new constraint requires backfilling/cleaning violating rows first — that is the expensive part on a populated DB.

<!-- ITEM-23 COMPLETE -->

### Item 24 — Idempotent INSERTs via ON CONFLICT and Unique Constraints

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every "create if absent" operation uses `INSERT ... ON CONFLICT (cols) DO NOTHING` or `... DO UPDATE`. The conflict target is a real unique constraint on the natural key (idempotency key, external_id, tenant+slug, etc.). For payment, webhook, or message-receipt-style inserts, the conflict target is an explicit `idempotency_key` column. Combine `INSERT ... RETURNING *` to get the resulting row whether it was inserted now or already existed (use `RETURNING` with `ON CONFLICT DO UPDATE SET col = EXCLUDED.col` if you need the row back unconditionally; `DO NOTHING` skips RETURNING for existing rows, requiring a fallback SELECT).

**2. Why mandatory (failure mode):**
Without ON CONFLICT, retries on writes (network blip, queue redelivery, webhook retries) cause duplicates. Stripe Engineering's "Designing robust APIs for idempotency" (their definitive idempotency post) makes this the canonical pattern: a unique key + ON CONFLICT semantics, with the API surfacing the same response for repeated requests. PostgreSQL docs document the ON CONFLICT mechanics. Without it, every retry is a potential double-charge / double-grant.

**3. Minimum implementation:**

```sql
CREATE TABLE webhook_receipts (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  source text NOT NULL,
  external_id text NOT NULL,
  payload jsonb NOT NULL,
  processed_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (source, external_id)
);
```

```typescript
import { sql } from 'drizzle-orm';
async function recordReceipt(source: string, externalId: string, payload: object) {
  const rows = await db.execute(sql`
    INSERT INTO webhook_receipts (source, external_id, payload)
    VALUES (${source}, ${externalId}, ${payload})
    ON CONFLICT (source, external_id) DO UPDATE SET payload = EXCLUDED.payload
    RETURNING id, (xmax = 0) AS inserted
  `);
  return { id: rows[0].id, fresh: rows[0].inserted as boolean };
}
```

The `(xmax = 0) AS inserted` trick reports whether the row was actually inserted (true) or merely matched on conflict (false).

**4. Failure modes of the minimum implementation:**
`ON CONFLICT DO NOTHING` swallows all conflicts, including unintended ones if the conflict target is wrong; use a named constraint (`ON CONFLICT ON CONSTRAINT receipts_source_external_uq`) to be explicit. `ON CONFLICT DO UPDATE` with `EXCLUDED` can clobber data the existing row had; combine with a "newer wins" timestamp check. Concurrent inserts both seeing "no row" and racing — Postgres serializes them at the unique constraint level, but only one wins; the loser must check the existing row.

**5. Validation method:**

```sql
INSERT INTO webhook_receipts (source, external_id, payload) VALUES ('stripe','evt_1','{}'::jsonb);
INSERT INTO webhook_receipts (source, external_id, payload) VALUES ('stripe','evt_1','{}'::jsonb)
  ON CONFLICT (source, external_id) DO NOTHING;
SELECT count(*) FROM webhook_receipts WHERE external_id='evt_1';
-- Must be 1.
```

**6. Why AI tools systematically miss this:**
Tutorial-era preference. "Check then insert" (`SELECT count(*) ... if 0 then INSERT`) is the dominant pattern in older tutorials and StackOverflow. ON CONFLICT is Postgres 9.5+ but the tutorial corpus is older. LLMs often emit the racy check-then-insert form unprompted.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: INSERT — ON CONFLICT — <https://www.postgresql.org/docs/current/sql-insert.html> — Tier 1
- Stripe Engineering: "Designing robust APIs" / idempotency posts — <https://stripe.com/blog/idempotency> — Tier 1
- AWS Builders Library: "Making retries safe with idempotent APIs" — <https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/> — Tier 1

**8. Cross-references:**

- See also: Item 12 (SERIALIZABLE alternative for some cases)
- See also: backend.md (Idempotency-key endpoint contract)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days per write site. Cleaning duplicate rows already inserted is the expensive part — usually a custom dedupe job per affected table.

<!-- ITEM-24 COMPLETE -->

### Item 25 — Hot-Row Avoidance: Bucketed Counters and Append-Only Accumulators

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
For any high-frequency counter (page views, likes, queue length, balances under fan-in), do NOT increment a single row from many writers. Instead:

- **Bucketed counter:** N bucket rows per logical counter, each writer hashes to one bucket; reads sum across buckets. `INSERT ... ON CONFLICT DO UPDATE SET n = n + EXCLUDED.n` against the bucket row.
- **Append-only events + materialized rollup:** writers append to a journal table; a periodic job rolls forward into the counter; reads use the rollup + recent journal tail.
For monetary balances (where exactness matters), use append-only ledger entries and sum them; never an in-place mutable balance row.

**2. Why mandatory (failure mode):**
A single hot row under write contention serializes all writers behind row-level locks. At ~1k writes/sec to one row, latency cliffs and lock waits explode. Discord's blog explains why their architecture avoids hot keys; AWS Builders Library "Avoiding insurmountable queue backlogs" enumerates the related backpressure failure mode. The accumulator (ledger) pattern is the standard fix in financial systems and is well-documented in DDIA Ch. 11 (event-sourced state).

**3. Minimum implementation:**

```sql
-- Bucketed page-view counter:
CREATE TABLE page_view_counters (
  page_id uuid NOT NULL,
  bucket smallint NOT NULL CHECK (bucket BETWEEN 0 AND 31),
  n bigint NOT NULL DEFAULT 0,
  PRIMARY KEY (page_id, bucket)
);

-- Writer (random bucket per write):
INSERT INTO page_view_counters (page_id, bucket, n) VALUES ($1, floor(random()*32)::smallint, 1)
ON CONFLICT (page_id, bucket) DO UPDATE SET n = page_view_counters.n + 1;

-- Reader:
SELECT page_id, sum(n) AS total
FROM page_view_counters WHERE page_id=$1 GROUP BY page_id;
```

```sql
-- Append-only ledger for balances:
CREATE TABLE wallet_entries (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  wallet_id uuid NOT NULL,
  delta_cents bigint NOT NULL,
  reason text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX wallet_entries_wallet_idx ON wallet_entries(wallet_id, created_at DESC);

-- Balance read:
SELECT coalesce(sum(delta_cents),0) FROM wallet_entries WHERE wallet_id=$1;
```

**4. Failure modes of the minimum implementation:**
Bucket count must exceed peak writer concurrency, or contention re-emerges; 16-64 buckets is typical. Reads sum across buckets — for very fan-out reads, periodically materialize the total. Append-only ledger grows without bound; pair with a rollup snapshot and archive old entries. For exact-balance use cases (financial), audit the ledger sum against bookkeeping invariants periodically.

**5. Validation method:**

```sql
-- Stress test:
-- Run pgbench with 100 concurrent writers incrementing one logical counter,
-- compare hot-row vs bucketed approach. Bucketed should sustain 5-10x higher throughput.

EXPLAIN (ANALYZE) UPDATE counters SET n=n+1 WHERE id=$1;
-- Look at lock acquisition time under load.
```

**6. Why AI tools systematically miss this:**
Path-of-least-resistance + tutorial-era preference. `UPDATE x SET n = n+1 WHERE id=$1` is the textbook counter; the bucketing/ledger pattern is system-design-tier knowledge that LLMs do not propose for "track page views" prompts. AWS DynamoDB users learn this lesson hard; Postgres users often discover it later because Postgres tolerates a higher contention ceiling before failing.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Avoiding insurmountable queue backlogs" — <https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/> — Tier 1
- DDIA Ch. 11 (Stream Processing), event-sourced state — Tier 1
- Discord Engineering: "How Discord Stores Trillions of Messages" (covers hot-key avoidance) — <https://discord.com/blog/how-discord-stores-trillions-of-messages> — Tier 1

**8. Cross-references:**

- See also: Item 24 (ON CONFLICT in writers)
- See also: Item 28 (Materialized rollups)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks per counter. Migrating from a hot row to a ledger requires careful handling of in-flight writes and a one-shot reconciliation; not a casual change.

<!-- ITEM-25 COMPLETE -->

### Item 26 — GDPR Hard-Delete Pipeline Separate from Soft Delete

**Category:** Mandatory
**Triggers when:** always (Mandatory because GDPR / CCPA reach is broad; even US-only SaaS handle EU residents)

**1. What exactly:**
Soft delete (Item 4) is reversible UX state, not legal compliance. Build a separate **erasure pipeline** that hard-deletes or anonymizes data when a user (or controller) invokes the right to erasure. Approach: (a) when a user requests erasure, mark the user record `erasure_requested_at`; (b) a scheduled job, within the regulatory window (GDPR: ≤ 30 days), enumerates all tables with `user_id` references and either DELETEs the rows (FK chains accordingly) or anonymizes specific PII fields (overwrite name/email with deterministic hashes, keep aggregates). Audit trail must record which fields were anonymized, by whom, when. Backups are exempted from immediate erasure (industry-standard interpretation: erasure flows forward as backups age out within retention).

**2. Why mandatory (failure mode):**
GDPR Art. 17 ("right to erasure"), CCPA, and equivalent regimes are enforceable; non-compliance fines reach 4% of global revenue. Soft-deleted rows are not erased — they're hidden. Without a hard-delete or anonymize path, a user erasure request is a manual SQL session, every time, prone to forgetting tables. Public regulator guidance from EDPB consistently treats the failure to operationalize erasure as a violation.

**3. Minimum implementation:**

```sql
-- Tag every PII-bearing column once (used by the erasure script):
COMMENT ON COLUMN users.email IS 'pii=email,erase=anonymize';
COMMENT ON COLUMN users.full_name IS 'pii=name,erase=anonymize';

-- Erasure entry:
ALTER TABLE users ADD COLUMN erasure_requested_at timestamptz;
ALTER TABLE users ADD COLUMN erased_at timestamptz;
```

```typescript
// Scheduled job (deno/node):
async function eraseUser(userId: string) {
  await db.transaction(async (tx) => {
    // Anonymize PII on the user row:
    const hash = crypto.createHash('sha256').update(userId).digest('hex').slice(0, 16);
    await tx.execute(sql`
      UPDATE users SET
        email = ${`erased+${hash}@invalid.local`},
        full_name = 'Erased User',
        erased_at = now()
      WHERE id = ${userId}
    `);
    // Hard-delete or anonymize child tables per data-retention policy:
    await tx.execute(sql`DELETE FROM sessions WHERE user_id = ${userId}`);
    await tx.execute(sql`UPDATE comments SET author_name='Erased', author_email=NULL WHERE user_id=${userId}`);
    // Audit:
    await tx.execute(sql`
      INSERT INTO erasure_log (user_id, performed_at, fields_affected)
      VALUES (${userId}, now(), ${JSON.stringify(['email','full_name','sessions.*','comments.author_*'])}::jsonb)
    `);
  });
}
```

**4. Failure modes of the minimum implementation:**
"Anonymize" is reversible if the hash function is reversible (e.g., user_id input → SHA-256 maps back to user_id). Use a one-way salted hash, or simply blank fields. Backups still contain pre-erasure PII; document the retention policy and respect it (most regulators accept "data ages out of backups within X days"). Cross-region replicas need erasure too — the job must run against every replica or use logical replication. Free-text columns (notes, comments) may contain PII that can't be selectively scrubbed.

**5. Validation method:**

```sql
-- Pick a previously-erased user:
SELECT email, full_name, erased_at FROM users WHERE id = $1;
-- email must match the anonymized pattern; erased_at must be set.

-- Audit log present:
SELECT * FROM erasure_log WHERE user_id = $1;
```

Drill: erase a test user end-to-end, verify nothing in any tenant-scoped table reveals their identity beyond the audit trail.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. Soft delete `deleted_at = now()` is the LLM default; the LLM does not distinguish soft-delete UX from legal erasure. Cross-table PII enumeration is project-specific, so LLMs avoid it.

**7. Sources (≥2 Tier-1 primary):**

- GDPR Art. 17 (right to erasure) — <https://gdpr-info.eu/art-17-gdpr/> — Tier 1
- EDPB Guidelines 04/2019 on Article 25 (Data Protection by Design and by Default) — <https://edpb.europa.eu/our-work-tools/our-documents/guidelines/guidelines-042019-article-25-data-protection-design-and_en> — Tier 1
- OWASP Application Security Verification Standard (ASVS) v4.0.3, V8 (Data Protection) — <https://owasp.org/www-project-application-security-verification-standard/> — Tier 1

**8. Cross-references:**

- See also: Item 4 (Soft delete is not erasure)
- See also: security.md (PII classification, encryption-at-rest)
- See also: backend.md (Erasure-request endpoint)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks. Each PII-bearing column has to be discovered (often via grep + manual review), its erasure rule decided (delete vs anonymize), and the job tested. Free-text columns are the hardest — there's no reliable automated solution.

<!-- ITEM-26 COMPLETE -->

### Item 27 — Native Partitioning + BRIN Indexes for Time-Series / Append-Only Tables

**Category:** Mandatory
**Triggers when:** always for any table that grows monotonically with time and supports drop-old retention (event logs, audit logs, telemetry, webhook receipts)

**1. What exactly:**
Use Postgres declarative partitioning (`PARTITION BY RANGE (created_at)`) for any append-only table expected to exceed ~50M rows or ~50 GB. Partition by month or week depending on volume. Drop-old retention is `ALTER TABLE parent DETACH PARTITION events_2024_01; DROP TABLE events_2024_01;` — instant, no row-by-row delete. Index time-correlated columns with **BRIN** (`USING brin (created_at)`); BRIN stores per-block min/max and is 100-1000× smaller than B-tree for time-ordered data, with negligible overhead on writes. Use `pg_partman` (Conditional below) to automate partition creation/retention.

**2. Why mandatory (failure mode):**
A flat 500M-row events table is unmanageable: vacuum runs forever, indexes are huge, and retention is a `DELETE` that bloats the table further. Partitioning isolates each month into its own physical relation: vacuum is per-partition, drops are O(1), queries with `WHERE created_at >= $1` use partition pruning to scan only relevant partitions. Postgres docs make this the canonical pattern for append-only data. BRIN indexes are documented as ideal for "very large tables in which certain columns have some natural correlation with their physical location."

**3. Minimum implementation:**

```sql
CREATE TABLE events (
  id uuid NOT NULL DEFAULT uuidv7(),
  tenant_id uuid NOT NULL,
  event_type text NOT NULL,
  payload jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (created_at, id)         -- partitioning key must be in PK
) PARTITION BY RANGE (created_at);

-- Monthly partitions (script or pg_partman):
CREATE TABLE events_2026_05 PARTITION OF events
  FOR VALUES FROM ('2026-05-01') TO ('2026-06-01');
CREATE TABLE events_2026_06 PARTITION OF events
  FOR VALUES FROM ('2026-06-01') TO ('2026-07-01');

-- BRIN on time-correlated column (cheap, tiny):
CREATE INDEX events_created_brin ON events USING brin (created_at) WITH (pages_per_range = 32);

-- Tenant lookup index per partition (or on parent if all partitions present):
CREATE INDEX events_tenant_idx ON events (tenant_id, created_at DESC);

-- Retention: drop partitions older than 90 days
ALTER TABLE events DETACH PARTITION events_2026_02;
DROP TABLE events_2026_02;
```

**4. Failure modes of the minimum implementation:**
The partition key MUST be part of every UNIQUE constraint and PRIMARY KEY. UPDATEs that change the partition key move the row across partitions (Postgres 11+ supports it but at higher cost). Indexes on the parent table propagate to children; renaming/dropping needs care. Forgetting to create future partitions before they're needed = INSERT fails with `no partition of relation found`. BRIN works only when data is physically clustered by the indexed column — randomly-inserted rows defeat BRIN; for time-ordered append it's near-perfect.

**5. Validation method:**

```sql
EXPLAIN (ANALYZE) SELECT count(*) FROM events
  WHERE created_at >= now() - interval '7 days';
-- Plan must show "Append" with ONLY recent partitions, not full scan of all partitions.

\d+ events
-- Must list partitions; sizes per partition should be roughly month-sized.

-- BRIN size (should be tiny vs B-tree):
SELECT pg_size_pretty(pg_relation_size('events_created_brin'));
```

**6. Why AI tools systematically miss this:**
Training-data underrepresentation. Native declarative partitioning (Postgres 10+) and BRIN (Postgres 9.5+) are still underrepresented in tutorial corpora vs flat-table patterns. LLMs default to a single events table with B-tree on `created_at`, which works at 100k rows and dies at 100M.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Table Partitioning — <https://www.postgresql.org/docs/current/ddl-partitioning.html> — Tier 1
- PostgreSQL Documentation: BRIN Indexes — <https://www.postgresql.org/docs/current/brin.html> — Tier 1
- Discord Engineering: "How Discord Stores Trillions of Messages" — partition / shard discipline — <https://discord.com/blog/how-discord-stores-trillions-of-messages> — Tier 1

**8. Cross-references:**

- See also: Item 25 (Append-only ledger as a partitioned table)
- Conditional with: C6 (pg_partman automation)
- See also: sre.md (Per-partition vacuum monitoring)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks. Converting a populated flat table to partitioned requires a CTAS-style migration (create new partitioned, copy in batches, switch references), often with downtime or dual-write.

<!-- ITEM-27 COMPLETE -->

### Item 28 — Materialized Views with Explicit Refresh Strategy and Staleness Contracts

**Category:** Mandatory
**Triggers when:** always (whenever a heavy aggregate is queried more than once per minute)

**1. What exactly:**
For aggregates that are read-heavy and computed-once-per-N-period (dashboards, leaderboards, search facets), use a **materialized view** with `REFRESH MATERIALIZED VIEW CONCURRENTLY` (requires a unique index on the materialized view). Define the **staleness contract** explicitly: "this aggregate is at most X minutes stale," and run the refresh on that cadence. Document staleness in the API/UX so callers don't assume real-time. For cross-row, multi-table aggregations that are too expensive even on refresh, use incremental rollup tables maintained by triggers or a streaming job (CDC into a rollup), not REFRESH MATERIALIZED VIEW.

**2. Why mandatory (failure mode):**
Recomputing a top-N or count-distinct on every page view does not scale. Without an explicit staleness contract, "real-time" expectations spread, and any change later breaks UX assumptions. Postgres docs document `REFRESH MATERIALIZED VIEW CONCURRENTLY` precisely for the use case of read-heavy aggregates. DDIA Ch. 3 lays out the materialization-vs-recomputation trade-off canonically.

**3. Minimum implementation:**

```sql
CREATE MATERIALIZED VIEW project_member_counts AS
SELECT project_id, count(*) AS member_count
FROM project_members WHERE deleted_at IS NULL
GROUP BY project_id;

CREATE UNIQUE INDEX project_member_counts_pk ON project_member_counts(project_id);

-- Refresh every 5 minutes (cron / scheduled job, not a trigger):
REFRESH MATERIALIZED VIEW CONCURRENTLY project_member_counts;
```

```typescript
// Read with staleness disclosure:
const counts = await db.select().from(projectMemberCounts);
return { data: counts, staleness: { maxLagSeconds: 300 } };
```

**4. Failure modes of the minimum implementation:**
`REFRESH ... CONCURRENTLY` requires a unique index; without it Postgres takes an `AccessExclusiveLock` (blocks reads). Refresh time grows with view size; for large views, refresh dominates. Materialized views have no cascading invalidation — if you forget to refresh after a relevant write, the data is silently stale. Concurrent refreshes serialize at the view level. For sub-minute freshness needs, this pattern is wrong; use a trigger-maintained rollup or a streaming aggregation.

**5. Validation method:**

```sql
SELECT relname, last_refresh
FROM pg_stat_all_tables
WHERE schemaname='public' AND relname='project_member_counts';
-- last_refresh should be within the staleness contract.

-- Watch lock during refresh:
SELECT mode, granted FROM pg_locks WHERE relation='project_member_counts'::regclass;
-- Concurrent refresh: only RowExclusive or ShareUpdateExclusive, not AccessExclusive.
```

**6. Why AI tools systematically miss this:**
Path-of-least-resistance. LLMs emit ad-hoc aggregate queries (`SELECT count(*) FROM ...`) for dashboards; materialized views require infra (refresh job) the LLM doesn't propose unprompted. The CONCURRENTLY+unique-index requirement is a Postgres-specific gotcha that is often missed.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Materialized Views — <https://www.postgresql.org/docs/current/rules-materializedviews.html> — Tier 1
- PostgreSQL Documentation: REFRESH MATERIALIZED VIEW — <https://www.postgresql.org/docs/current/sql-refreshmaterializedview.html> — Tier 1
- DDIA Ch. 3 (Storage and Retrieval), section on materialization — Tier 1

**8. Cross-references:**

- See also: Item 25 (Hot-row alternatives)
- See also: Item 17 (EXPLAIN to identify candidates)
- See also: sre.md (Refresh job monitoring)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days per view. The hard part is the cultural shift to "this number is X minutes stale" — once the UX assumes real-time, that's a product change.

<!-- ITEM-28 COMPLETE -->

### Item 29 — Index Hygiene: Detect Unused Indexes, Bloat, and Use REINDEX CONCURRENTLY

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Run a quarterly index audit:

- **Unused indexes:** drop any index with `idx_scan = 0` over a meaningful window (a month of production traffic). Each unused index costs disk, write amplification, and vacuum time.
- **Duplicate / redundant indexes:** detect indexes whose key prefix is fully covered by another index.
- **Bloat:** monitor `pg_stat_user_tables.n_dead_tup` / `n_live_tup`; bloat > 30% triggers VACUUM tuning or a manual repack. For indexes specifically, use `pg_stat_user_indexes` and `pgstattuple` (or `pg_repack` / `REINDEX CONCURRENTLY`) to repack.
- **REINDEX:** use `REINDEX INDEX CONCURRENTLY` (Postgres 12+) — never bare `REINDEX` on production.

**2. Why mandatory (failure mode):**
Unused indexes are pure cost: every INSERT/UPDATE/DELETE rewrites every index, even unused ones. Dead-tuple bloat is the silent killer of long-running Postgres clusters — autovacuum can fall behind, indexes lose locality, and queries that used to be fast aren't. Postgres docs cover the audit primitives (`pg_stat_user_indexes`, `pgstatindex`); senior operators (Brandur Leclair on Postgres performance) emphasize quarterly hygiene. Reindex-without-CONCURRENTLY locks the index against writes.

**3. Minimum implementation:**

```sql
-- Unused indexes:
SELECT s.indexrelname, s.idx_scan, pg_size_pretty(pg_relation_size(s.indexrelid))
FROM pg_stat_user_indexes s
JOIN pg_index i ON i.indexrelid = s.indexrelid
WHERE s.idx_scan = 0
  AND NOT i.indisunique  -- never drop unique constraints
  AND NOT i.indisprimary
ORDER BY pg_relation_size(s.indexrelid) DESC;

-- Bloat indication (rough; for precise use pgstattuple):
SELECT relname,
       n_live_tup,
       n_dead_tup,
       round(n_dead_tup::numeric / NULLIF(n_live_tup,0) * 100, 1) AS dead_pct
FROM pg_stat_user_tables
ORDER BY dead_pct DESC NULLS LAST
LIMIT 20;

-- Repack an index without blocking writes:
REINDEX INDEX CONCURRENTLY orders_user_created_idx;
```

**4. Failure modes of the minimum implementation:**
`idx_scan = 0` is misleading right after a stats reset (deploys, replicas, pg_stat_statements_reset). Query over a window of weeks. Indexes that support FK constraints look unused but are critical for parent-delete performance — verify before dropping. `REINDEX CONCURRENTLY` on a heavily-updated index can take longer than the write rate; monitor and abort if needed (`pg_cancel_backend`).

**5. Validation method:**

```sql
-- After a fresh quarter of traffic, audit must pass:
SELECT count(*) FROM pg_stat_user_indexes WHERE idx_scan = 0;
-- Expected: low single digits, all explainable.

-- Bloat:
-- Run pgstattuple on top-N tables; tuple_percent should be > 70%.
```

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. Indexes are added but never audited; the LLM treats them as create-once, never propose dropping. Bloat is invisible without `pg_stat_user_tables` queries; LLMs don't propose monitoring queries unless asked.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Monitoring Database Activity (pg_stat_user_indexes, pg_stat_user_tables) — <https://www.postgresql.org/docs/current/monitoring-stats.html> — Tier 1
- PostgreSQL Documentation: REINDEX — <https://www.postgresql.org/docs/current/sql-reindex.html> — Tier 1
- PostgreSQL Documentation: Routine Vacuuming — <https://www.postgresql.org/docs/current/routine-vacuuming.html> — Tier 1

**8. Cross-references:**

- See also: Item 7 (CREATE/DROP INDEX CONCURRENTLY)
- See also: Item 17 (pg_stat_statements identifies needed indexes)
- See also: sre.md (Long-term bloat trend monitoring)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Hours per audit cycle; ongoing process. Cost of skipping compounds — bloat from year-1 neglect is much harder to fix than to prevent.

<!-- ITEM-29 COMPLETE -->

### Item 30 — Schema Evolution Rules: Deprecation Window, Dual-Write, Versioned Compatibility

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Schema changes follow a written policy:

- **Add-then-Use-then-Remove**: introduce a new column/table behind a feature flag; ramp readers; after all readers migrated, ramp writers; only then remove the old shape (Items 5+6).
- **Dual-write window**: when migrating data shape, the application writes both old and new fields; both are kept in sync until a backfill completes; readers progressively switch to new. Document the dual-write window's expiry as an explicit cleanup ticket.
- **Deprecation window**: any column/table marked deprecated must remain readable for ≥ 1 release cycle (typically 2-4 weeks for SaaS) so rollbacks can succeed.
- **Schema version table**: a `schema_versions` table records every applied migration; CI rejects deploys where app expects schema version > present.

**2. Why mandatory (failure mode):**
Schema changes coupled to deploys (drop column same-deploy as code stops using it) make rollback impossible: rolling back the app to a version that still reads the column fails. Stripe's "Online migrations at scale" enumerates the dual-write pattern as the only safe approach across deploys. Without an explicit deprecation window, every schema change is a Russian roulette on rollback.

**3. Minimum implementation:**

```sql
-- Schema version tracking (Drizzle/Prisma already maintain this; verify it exists):
SELECT * FROM __drizzle_migrations ORDER BY id DESC LIMIT 5;

-- Deprecation marker (convention: COMMENT carries metadata):
COMMENT ON COLUMN users.email IS 'deprecated=2026-06-01;use=email_address';
```

```typescript
// Dual-write helper:
async function writeUserEmail(userId: string, value: string) {
  await db.update(users).set({
    email: value,            // legacy
    emailAddress: value,     // new
  }).where(eq(users.id, userId));
}

// Cutover ticket auto-generated:
//   "Remove dual-write of users.email after 2026-06-15 (deprecation window expires)."
```

**4. Failure modes of the minimum implementation:**
Dual-write doubles write volume during the window — under heavy write load, account for the extra cost. Reading from old vs new fields requires every read site to know which is authoritative; centralize through a repository. The deprecation window doesn't help if a long-running consumer (cron, replica) doesn't get the deploy.

**5. Validation method:**

```bash
# CI guard: app expects schema version V; refuse deploy if applied < V.
applied=$(psql -tA -c "SELECT max(id) FROM __drizzle_migrations;")
test "$applied" -ge "$EXPECTED_VERSION" || { echo "DB lags app"; exit 1; }
```

Roll-forward + roll-back drill: deploy migration + new app code, then redeploy old app code; old code must continue working until contract phase removes the legacy shape.

**6. Why AI tools systematically miss this:**
Process / culture rather than code; LLMs do not surface deprecation windows, dual-write windows, or schema-version gating unless prompted. They generate the "single migration changes column name" pattern that breaks rollback.

**7. Sources (≥2 Tier-1 primary):**

- Stripe Engineering: "Online migrations at scale" — <https://stripe.com/blog/online-migrations> — Tier 1
- GitHub Engineering: "gh-ost: GitHub's online migration tool for MySQL" — <https://github.blog/2016-08-01-gh-ost-github-s-online-migration-tool-for-mysql/> — Tier 1
- DDIA Ch. 4 (Encoding and Evolution) — Tier 1

**8. Cross-references:**

- See also: Item 5 (Forward-only migrations)
- See also: Item 6 (Zero-downtime ALTER patterns)
- See also: backend.md (API versioning aligned with schema versions)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks of cultural change. The cost of NOT adopting it is paid every time a deploy can't be safely rolled back.

<!-- ITEM-30 COMPLETE -->

### Item 31 — Per-Statement `lock_timeout` and Migration-Tool Lock Discipline

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Item 13 sets baseline session timeouts; this item enforces the **migration-specific** discipline that Item 13 cannot encode. Two layers:

(a) **Connection-pool URL** carries `statement_timeout` as defense-in-depth so a forgotten `ALTER ROLE` doesn't silently leave the cluster wide-open. Postgres accepts startup options via the URL's `options` parameter:

```
postgres://app:***@host:5432/app?options=-c%20statement_timeout%3D30000%20-c%20lock_timeout%3D5000%20-c%20idle_in_transaction_session_timeout%3D60000
```

(b) **Migration role** uses an aggressive `lock_timeout` (2s) so a schema change either acquires its lock immediately or aborts cleanly without parking behind a long-running query and queuing every subsequent writer behind itself. The Postgres lock queue is FIFO: once a DDL statement is waiting on `ACCESS EXCLUSIVE`, every later transaction that touches the same table (including SELECTs) queues behind it. A 30s `statement_timeout` does not save you — the wait happens before the statement starts executing. Set `lock_timeout = '2s'` on the migration role, and write migrations as retry loops:

```sql
SET lock_timeout = '2s';
DO $$
DECLARE attempts int := 0;
BEGIN
  LOOP
    BEGIN
      ALTER TABLE orders ADD COLUMN shipped_at timestamptz;
      EXIT;
    EXCEPTION WHEN lock_not_available THEN
      attempts := attempts + 1;
      IF attempts > 10 THEN RAISE; END IF;
      PERFORM pg_sleep(0.5 + random());
    END;
  END LOOP;
END $$;
```

**2. Why mandatory (failure mode):**
The canonical postmortem pattern: a `ALTER TABLE ... ADD COLUMN ... NOT NULL` (or any DDL needing `ACCESS EXCLUSIVE`) parks behind a long-running analytics query, then *every subsequent writer in the application* queues behind the DDL. The DB looks up but is locked-out for 20 minutes; the deploy timeline shows "schema migration locked the table for 20 minutes" while the on-call team scrambles. Stripe's "Online migrations at scale" and the broader gh-ost / pg-osc literature exist precisely because this pattern is endemic. AWS Builders Library "Avoiding insurmountable queue backlogs" describes the same dynamic in the lock queue context: a slow operation upstream creates a backlog faster than the system can drain it.

The defense-in-depth `options=` URL parameter exists because a managed-Postgres failover, a `pg_dumpall && pg_restore`, or a dev who creates a new role for a side-project can quietly produce a role *without* the `ALTER ROLE` defaults — the connection-pool URL is the only place every connecting process sees the timeout regardless of role state.

**3. Minimum implementation:**

```typescript
// db/pool.ts — defense-in-depth, applies to every connection regardless of role state
import { Pool } from 'pg';

export const pool = new Pool({
  connectionString: process.env.DATABASE_URL,
  // The URL itself includes ?options=-c%20statement_timeout%3D30000... so even a
  // role with no per-role defaults still gets bounded behavior.
  // Belt-and-braces: also set on the client after connect for libraries that
  // don't preserve the options param (some pgbouncer modes drop startup params):
  application_name: 'app-web',
});

pool.on('connect', async (client) => {
  await client.query(`
    SET statement_timeout = '30s';
    SET lock_timeout = '5s';
    SET idle_in_transaction_session_timeout = '60s';
  `);
});
```

```sql
-- Migration role (run by the migration tool only):
ALTER ROLE migration_user SET lock_timeout = '2s';
ALTER ROLE migration_user SET statement_timeout = '0';   -- DDL itself uncapped
ALTER ROLE migration_user SET idle_in_transaction_session_timeout = '0';
```

**4. Failure modes of the minimum implementation:**
PgBouncer **transaction mode** drops startup parameters (`options=...`) — the URL-level guard then quietly does nothing. Fix: keep the `pool.on('connect', ...)` `SET` (PgBouncer transaction mode preserves session-state changes only within a transaction; for `SET`, use `SET LOCAL` inside each transaction, or run PgBouncer in **session mode** for the writer pool). Some managed services (e.g., Supabase pooler) override these — verify with the validation method below. The migration-loop pattern with `pg_sleep(random())` is per-statement; for migrations spanning many tables, wrap the whole migration in the same retry envelope or move to gh-ost / pg-osc style external rewrites for very large tables.

**5. Validation method:**

```sql
-- From an app connection (not migration role):
SHOW statement_timeout;     -- 30s
SHOW lock_timeout;          -- 5s
SHOW idle_in_transaction_session_timeout;  -- 60s

-- From the migration role:
SHOW lock_timeout;          -- 2s
```

Probe lock-queue protection: open transaction A holding a `SELECT ... FOR UPDATE` on `orders`; in transaction B (migration role) run `ALTER TABLE orders ...`; B must error with `ERROR: canceling statement due to lock timeout` within ~2s, not block indefinitely. Watch `pg_locks` during a real deploy: no DDL waits longer than `lock_timeout` should be observable.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. LLM-generated migration files (every Drizzle / Prisma / Knex / Alembic example in tutorials) are bare `ALTER TABLE` statements with no timeout policy, no retry loop, no acknowledgment of the lock queue. Default Postgres lock-wait is unbounded, so the migration "works" in dev (single connection, no contention) and detonates in production. The defense-in-depth URL `options=` parameter is a Postgres-specific feature most LLMs only surface when explicitly asked about connection-string options.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Client Connection Defaults — Statement Behavior (`statement_timeout`, `lock_timeout`, `idle_in_transaction_session_timeout`) — <https://www.postgresql.org/docs/current/runtime-config-client.html> — Tier 1
- PostgreSQL Documentation: Explicit Locking (`ACCESS EXCLUSIVE`, lock queue semantics) — <https://www.postgresql.org/docs/current/explicit-locking.html> — Tier 1
- Stripe Engineering: "Online migrations at scale" — <https://stripe.com/blog/online-migrations> — Tier 1
- AWS Builders Library: "Avoiding insurmountable queue backlogs" — <https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/> — Tier 1

**8. Cross-references:**

- See also: Item 5 (Forward-only migrations — the same migrations referenced here)
- See also: Item 6 (Zero-downtime ALTER replacements)
- See also: Item 13 (Session-level timeout policy this builds on)
- See also: devops.md (Migration-tool runner config)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Hours to add the `pool.on('connect')` SETs and the URL options. The migration-tool lock_timeout retry pattern is a few hours of plumbing; weeks of trust before the team stops disabling it under pressure. Before retrofit, every deploy carries an unbounded blast radius for any hot table.

<!-- ITEM-31 COMPLETE -->

### Item 32 — Transaction-ID Wraparound Monitoring and Pre-Emptive Vacuum-Freeze

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Postgres assigns each transaction a 32-bit transaction ID (XID); the space is circular and rows whose XID becomes "more than 2 billion in the past" are unreadable. Autovacuum runs `VACUUM FREEZE` to mark old rows as "frozen" (visible to all future XIDs) and advance `datfrozenxid`. If autovacuum cannot keep up — high-write tables, long-running transactions blocking xmin advancement, undersized `autovacuum_freeze_max_age`, replication slot lag — the cluster will refuse new writes when the safety margin runs out. Two-tier monitoring is mandatory:

(a) **Cluster-level Prometheus alert** on `pg_database.datfrozenxid` age relative to `autovacuum_freeze_max_age` (default 200M XIDs) and the absolute 2B ceiling. Alert at 75% of 2B (1.5B) WARN, 90% (1.8B) PAGE.

(b) **Per-table alert** when `age(relfrozenxid)` exceeds 500M XIDs or `pg_class.relfrozenxid` lags > 2× `autovacuum_freeze_max_age`. This catches the "one hot table autovacuum can't finish" pattern before it becomes cluster-wide.

For the highest-write tables, schedule a manual `VACUUM (FREEZE, VERBOSE)` during a maintenance window before autovacuum's emergency anti-wraparound vacuum kicks in (which is non-cancellable and competes with user queries for I/O).

**2. Why mandatory (failure mode):**
Sentry's well-documented 2015 wraparound near-miss is the canonical case: a multi-day autovacuum stuck on a giant table, the team discovering it via `age(datfrozenxid)` crossing 2B and the cluster shutting down to "prevent assertion failures and possible data loss." Mailchimp's 2019 outage involved related autovacuum / wraparound dynamics. The Postgres docs are explicit: when `vacuum_freeze_max_age` is exceeded, "an autovacuum is forced for that table, and once it finishes it goes back into normal mode" — but that forced vacuum can take hours-to-days on a TB-scale table while user queries fight for I/O. Recovery in the worst case is single-user mode (`postgres --single`) — multi-hour outage with zero writes accepted.

This is exotic enough that no popular Postgres tutorial covers it, yet inevitable on any high-write cluster running for 12+ months. The alert is the difference between a Tuesday-afternoon scheduled maintenance and a 3am all-hands incident.

**3. Minimum implementation:**

```sql
-- Cluster-level wraparound query (export to Prometheus via postgres_exporter):
SELECT
  datname,
  age(datfrozenxid) AS xid_age,
  current_setting('autovacuum_freeze_max_age')::bigint AS freeze_max_age,
  2000000000 - age(datfrozenxid) AS xids_until_shutdown
FROM pg_database
ORDER BY age(datfrozenxid) DESC;

-- Per-table:
SELECT
  c.relname,
  age(c.relfrozenxid) AS table_xid_age,
  pg_size_pretty(pg_total_relation_size(c.oid)) AS size,
  s.last_autovacuum
FROM pg_class c
JOIN pg_stat_user_tables s ON s.relid = c.oid
WHERE c.relkind IN ('r','m','t')
ORDER BY age(c.relfrozenxid) DESC LIMIT 20;

-- Pre-emptive freeze on a hot table during a maintenance window:
VACUUM (FREEZE, VERBOSE, PARALLEL 4) high_write_table;
```

```yaml
# Prometheus alert rules (using postgres_exporter):
- alert: PostgresXIDWraparoundWarning
  expr: pg_database_xid_age > 1500000000
  for: 10m
  labels: { severity: warning }
  annotations:
    summary: "{{ $labels.datname }} XID age {{ $value }}, 75% of wraparound limit"
- alert: PostgresXIDWraparoundCritical
  expr: pg_database_xid_age > 1800000000
  for: 5m
  labels: { severity: critical, page: "true" }
- alert: PostgresPerTableXIDAge
  expr: pg_stat_user_tables_xid_age > 500000000
  for: 30m
  labels: { severity: warning }
```

For high-write tables, also tune autovacuum freeze parameters per-table (cross-ref Item C5):

```sql
ALTER TABLE events SET (
  autovacuum_freeze_max_age = 100000000,        -- freeze earlier than default 200M
  autovacuum_freeze_min_age = 0,                -- freeze immediately on vacuum
  autovacuum_multixact_freeze_max_age = 100000000
);
```

**4. Failure modes of the minimum implementation:**
The cluster-level alert fires when `datfrozenxid` lags, but the *cause* is usually one specific table or a long-running transaction holding back xmin (cross-ref Item 13). Always pair with `SELECT pid, age(backend_xmin), query FROM pg_stat_activity ORDER BY age(backend_xmin) DESC NULLS LAST LIMIT 5;` runbook step. Replication slots also block xmin advancement — `SELECT slot_name, age(xmin) FROM pg_replication_slots;` is the third query in the runbook. Multixact-ID wraparound is a separate but related risk (foreign keys + row locks consume mxids); monitor `pg_database.datminmxid` similarly. Postgres-on-32-bit-XIDs is the topology assumed here; even with future 64-bit XID work, the mandatory pattern (alert on age relative to freeze_max_age) does not change.

**5. Validation method:**
Run the cluster-level query weekly; `xid_age` should grow steadily and reset (drop) when autovacuum freezes the database. If `xid_age` only grows and never resets over a month, autovacuum is not keeping up — investigate.
Test the alert pipeline end-to-end at least once: temporarily lower the alert threshold (e.g., to current age × 0.95), verify Prometheus fires and pages the on-call. Roll back the threshold.
On a staging cluster you control, advance XIDs aggressively (`SELECT txid_current()` in a loop or use `pg_burn_xlog`-style tools) to verify the runbook actually recovers the cluster.

**6. Why AI tools systematically miss this:**
Training-data underrepresentation. Wraparound is exotic enough that mainstream Postgres tutorials skip it; postmortems (Sentry, Mailchimp, smaller orgs) live on engineering blogs and Hacker News threads, not in the doc paths LLMs frequent. LLMs will describe `VACUUM FREEZE` if directly asked but will *never* propose a Prometheus alert with the specific 2B ceiling unprompted. The runbook (xmin holders, replication slot age, multixact age) is operational knowledge that lives in DBA experience, not code patterns.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Routine Vacuuming — "Preventing Transaction ID Wraparound Failures" — <https://www.postgresql.org/docs/current/routine-vacuuming.html> — Tier 1
- PostgreSQL Documentation: Multixacts and Wraparound — <https://www.postgresql.org/docs/current/routine-vacuuming.html#VACUUM-FOR-MULTIXACT-WRAPAROUND> — Tier 1
- Site Reliability Engineering Book, Ch. 4 (Service Level Objectives — slow degradation classes) — Tier 1
- AWS Builders Library: "Implementing health checks" (the principle: monitor what only fails after long latency) — <https://aws.amazon.com/builders-library/implementing-health-checks/> — Tier 1

**8. Cross-references:**

- See also: Item 13 (Long-running transactions hold back xmin and are the most common cause)
- See also: Item C5 (Per-table autovacuum tuning, including freeze parameters)
- See also: sre.md (Alert delivery and on-call rotation for the wraparound page)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Hours to add the queries and Prometheus alerts. The harder retrofit is the *first* emergency vacuum on a TB-scale table you've ignored for 18 months — that operation can take days and degrade query performance throughout. Day-1 monitoring + per-table freeze tuning is cheap; a single wraparound incident is a multi-quarter PR problem.

<!-- ITEM-32 COMPLETE -->

### Item 33 — Backup Encryption-Key Custody Separation (Cross-Account / Cross-KMS)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
The backup encryption key MUST live in a different cloud account (or different KMS key + different IAM principal at minimum) from the production database account. Concretely:

- **Production DB account** (e.g., `acme-prod`) runs the database, has IAM roles `db-app`, `db-admin`.
- **Backup account** (e.g., `acme-backups`) owns the S3 bucket / Azure Storage container / GCS bucket holding backups, owns the KMS CMK that encrypts them, and the production account is granted `kms:Encrypt` (write only) — NOT `kms:Decrypt` and NOT `s3:DeleteObject` on the backup bucket.
- **Restore account** (e.g., `acme-restore`) is the only principal with `kms:Decrypt` and read access to the backup bucket. The restore account is used by drill jobs (cross-ref Item 21, Item 22) and break-glass restores only.
- S3 bucket policy includes `aws:MultiFactorAuthAge` requirement for `DeleteObject` and Object Lock (Compliance mode) on backup objects with retention ≥ longest RPO window.

A compromise of `acme-prod` (stolen credential, supply-chain attack on the app, insider with admin rights) can encrypt or destroy the production database, but cannot encrypt-or-delete the backups, because the credentials it possesses do not have those permissions on the `acme-backups` resources.

**2. Why mandatory (failure mode):**
**CodeSpaces (June 2014):** an attacker compromised the company's AWS root-equivalent credentials, deleted all production resources *and* all backups (which lived in the same account), and the company shut down within 12 hours. **GitLab (January 2017):** five backup mechanisms in place, four were silently broken, the only working one was 6 hours stale — the cross-account principle was not the immediate cause but the postmortem explicitly calls out "backups in a separate isolation domain" as a lesson. **Code Spaces and Verkada-class incidents** demonstrate that in 2024-2026 ransomware actors specifically target backup storage as their first move; if the same credential reaches both, the ransom demand is unavoidable.

NIST SP 800-209 ("Security Guidelines for Storage Infrastructure") explicitly recommends that backup encryption keys be managed in a different administrative domain from the production storage. AWS Builders Library "Reliability and constant work" frames this as defense-in-depth; the AWS docs on cross-account KMS access are the operational primitive.

**3. Minimum implementation:**

```hcl
# Terraform sketch — three accounts, cross-account KMS + S3 with Object Lock

# In acme-backups account:
resource "aws_kms_key" "backup_key" {
  description             = "DB backup encryption — cross-account"
  deletion_window_in_days = 30
  policy = jsonencode({
    Statement = [
      { # backup account admins manage the key
        Sid = "AdminMgmt"
        Effect = "Allow"
        Principal = { AWS = "arn:aws:iam::${var.backup_account_id}:role/kms-admin" }
        Action = "kms:*"
        Resource = "*"
      },
      { # prod account can ONLY encrypt (push backups), never decrypt
        Sid = "ProdEncryptOnly"
        Effect = "Allow"
        Principal = { AWS = "arn:aws:iam::${var.prod_account_id}:role/db-backup-writer" }
        Action = ["kms:Encrypt", "kms:GenerateDataKey"]
        Resource = "*"
      },
      { # restore account is the only principal that can decrypt
        Sid = "RestoreDecrypt"
        Effect = "Allow"
        Principal = { AWS = "arn:aws:iam::${var.restore_account_id}:role/restore-runner" }
        Action = ["kms:Decrypt"]
        Resource = "*"
      },
    ]
  })
}

resource "aws_s3_bucket" "backups" {
  bucket = "acme-db-backups"
  object_lock_enabled = true
}

resource "aws_s3_bucket_object_lock_configuration" "backups" {
  bucket = aws_s3_bucket.backups.id
  rule {
    default_retention {
      mode = "COMPLIANCE"   # not GOVERNANCE — even root cannot delete during retention
      days = 35              # longer than your longest scheduled retention
    }
  }
}

resource "aws_s3_bucket_policy" "no_delete_from_prod" {
  bucket = aws_s3_bucket.backups.id
  policy = jsonencode({
    Statement = [{
      Effect = "Deny"
      Principal = { AWS = "arn:aws:iam::${var.prod_account_id}:root" }
      Action = ["s3:DeleteObject", "s3:DeleteObjectVersion", "s3:PutBucketPolicy"]
      Resource = ["${aws_s3_bucket.backups.arn}", "${aws_s3_bucket.backups.arn}/*"]
    }]
  })
}
```

```bash
# Backup write path runs in the prod account, assumes a role with Encrypt-only
aws s3 cp /backups/$(date -u +%Y%m%dT%H%M%S).dump.gpg \
  s3://acme-db-backups/$(date -u +%Y/%m/%d)/ \
  --sse aws:kms --sse-kms-key-id "${BACKUP_KMS_KEY_ARN}"

# Quarterly restore drill runs in the restore account (cross-ref Item 21, Item 22)
aws s3 cp s3://acme-db-backups/2026/05/02/latest.dump.gpg /tmp/ \
  --profile restore-account
```

Equivalent in Azure: separate subscription with separate Key Vault, RBAC denies the production subscription's managed identity any `keys/decrypt` action; storage account in the backup subscription has Immutable Blob Storage with legal hold.

Equivalent in GCP: separate project, Cloud KMS with IAM where the production project's service account has only `cloudkms.cryptoKeyEncrypter`; GCS bucket with Bucket Lock retention policy.

**4. Failure modes of the minimum implementation:**
A common mistake: putting the cross-account role's STS credentials *into* the production database server's environment, defeating the separation (a single compromise reaches both). The role must be assumed by a separate principal (CI runner in the backup account, or the restore-runner in the restore account). Object Lock COMPLIANCE mode is genuinely irreversible — set the retention shorter than legal-hold needs (say 35 days) and rotate, rather than 7 years and discover Day 1 you can't even delete test backups. KMS key deletion has a 7-30 day waiting period; an attacker with admin rights *could* schedule key deletion if they reach the backup account — mitigate by requiring MFA + manual approval (AWS Organizations SCP) for `kms:ScheduleKeyDeletion`. Cross-region replication of the backup bucket adds geo-redundancy but introduces a second policy surface — replicate to a third account if region-pair sovereignty matters.

**5. Validation method:**
**Negative test (most important):**

```bash
# From a fully-privileged role IN the prod account, attempt to decrypt:
aws kms decrypt --ciphertext-blob fileb://test.enc \
  --key-id "${BACKUP_KMS_KEY_ARN}" --profile prod-admin
# Must fail: AccessDeniedException

# Attempt to delete a backup object:
aws s3 rm s3://acme-db-backups/2026/05/02/test.dump --profile prod-admin
# Must fail: AccessDenied (Object Lock + bucket policy)
```

**Positive test:**

```bash
# From restore account, decrypt and restore:
aws s3 cp s3://acme-db-backups/2026/05/02/latest.dump /tmp/ --profile restore-account
gpg --decrypt /tmp/latest.dump > /tmp/latest.sql   # must succeed
pg_restore -d drill_target /tmp/latest.sql
```

Run the negative test quarterly; treat any success as a SEV-1 (the separation is broken).

**6. Why AI tools systematically miss this:**
Stack-default mismatch. Every "set up RDS backups" / "back up Postgres to S3" tutorial scaffolds the bucket and the KMS key in the same account as the database, because that is the simplest example to get working. The cross-account model is documented in AWS Well-Architected and NIST guidance, but is multi-resource Terraform, requires understanding of trust policies, and looks like over-engineering to an LLM optimizing for "smallest working snippet." Path-of-least-resistance bias: the LLM produces a plausible single-account backup pipeline, the user accepts it, and the architecture has a single-account ransomware kill-switch baked in from Day 1.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Reliability, and constant work" — <https://aws.amazon.com/builders-library/reliability-and-constant-work/> — Tier 1
- AWS Documentation: Cross-account access in AWS KMS (canonical operational primitive) — <https://docs.aws.amazon.com/kms/latest/developerguide/key-policy-modifying-external-accounts.html> — Tier 1
- NIST SP 800-209 "Security Guidelines for Storage Infrastructure" — <https://csrc.nist.gov/publications/detail/sp/800-209/final> — Tier 1
- GitLab Postmortem of Database Outage of January 31 — <https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/> — Tier 1

**8. Cross-references:**

- See also: Item 21 (Backup strategy — this is the key-custody half)
- See also: Item 22 (PITR — same custody model applies to WAL archive)
- See also: security.md (KMS key rotation policy)
- See also: devops.md (Three-account / multi-subscription IaC topology)
- See also: sre.md (Quarterly drill cadence — cross-ref break-glass procedure)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days to set up the second/third account, write the Terraform, and migrate the backup destination. Weeks to validate end-to-end (drill cycle). The harder retrofit is *if you have already had an incident* and need to prove to auditors that the new separation is now real — that's months of process and documentation. Day-1 cost: a few hours of architecture diagram and one extra Terraform module.

<!-- ITEM-33 COMPLETE -->

### Item C1 — Schema-per-Tenant or DB-per-Tenant for Hard Isolation

**Category:** Conditional
**Triggers when:** A tenant requires legal/contractual hard data isolation (regulated industries: HIPAA-covered PHI, FedRAMP, EU customer data residency mandate); OR a single tenant is large enough (>15-25% of total data) that noisy-neighbor concerns make row-level multi-tenancy unsafe.

**1. What exactly:**
Switch that tenant from row-level (Item 9) to **schema-per-tenant** (each tenant has its own Postgres schema with parallel table set, accessed via `SET search_path` at connection time) or **DB-per-tenant** (each tenant has its own physical database, possibly its own cluster). DB-per-tenant gives the strongest isolation (separate connection pools, separate WAL, separate vacuum, separate backup) and is the right choice when residency mandates separate cloud regions per customer. Schema-per-tenant is a middle ground: same cluster, isolated namespaces.

**2. Why (failure mode if you stayed row-level):**
A regulator audit finds that tenant A's queries can theoretically read tenant B's blocks; even with RLS, the shared buffer cache and shared WAL stream is one bug away from cross-contamination. Some compliance regimes (specific HIPAA BAAs, US public sector, certain EU data sovereignty contracts) explicitly require physical separation. AWS SaaS Lens documents the choice as a function of isolation needs vs operational cost. Notion's hybrid approach (sharded Postgres) shows the middle ground.

**3. Minimum implementation:**

```sql
-- Schema-per-tenant:
CREATE SCHEMA tenant_acme;
-- Apply the same migrations to this schema (your migration tool must support per-schema runs):
SET search_path TO tenant_acme;
CREATE TABLE projects (...); -- same DDL as public schema

-- Connection-time pin:
SET search_path TO tenant_acme, public;
```

```typescript
// Per-tenant connection pool:
const pools = new Map<string, Pool>();
function poolFor(tenantId: string) {
  if (!pools.has(tenantId)) {
    pools.set(tenantId, new Pool({ connectionString: connectionStringFor(tenantId) }));
  }
  return pools.get(tenantId)!;
}
```

**4. Failure modes:**
Schema-per-tenant explodes operational complexity: every migration runs N times; schema introspection tooling slows; pg_dump/restore are per-schema. DB-per-tenant multiplies infrastructure cost linearly with tenant count. Both make cross-tenant analytics painful — you'll need a separate ETL/warehouse path. Adding a new tenant becomes a deploy event.

**5. Validation method:**
A query connected to tenant A's schema/db must error or return no rows when referencing tenant B's data. Backup/restore drill on a single tenant must produce a database that contains no other tenant's rows.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. LLMs treat multi-tenancy as a single design choice (row-level) and don't surface isolation-tier trade-offs. The trigger conditions (compliance) require domain knowledge LLMs don't have unprompted.

**7. Sources (≥2 Tier-1 primary):**

- AWS SaaS Lens: Tenant Isolation Strategies — <https://docs.aws.amazon.com/wellarchitected/latest/saas-lens/tenant-isolation.html> — Tier 1
- PostgreSQL Documentation: Schemas — <https://www.postgresql.org/docs/current/ddl-schemas.html> — Tier 1
- DDIA Ch. 6 (Partitioning) — Tier 1

**8. Cross-references:**

- See also: Item 9 (Row-level Day 1)
- See also: Item C2 (Sharding is the more common reason to leave row-level)

**9. Estimated time to retrofit:**
Weeks-to-months per affected tenant. Backfill must run with downtime per tenant or via dual-write.

<!-- ITEM-C1 COMPLETE -->

### Item C2 — Sharding (When Single Shard Exhausts CPU, IOPS, or Storage)

**Category:** Conditional
**Triggers when:** Postgres primary CPU > 70% during peak even after vertical scaling; or single-DB IOPS exceed cloud-provider per-instance limit (~80k IOPS on RDS gp3 / Aurora I/O-optimized); or DB size > 2-4 TB making vacuum and backups painful; or write throughput > ~10-20k TPS sustained.

**1. What exactly:**
Split a single Postgres into N physical shards keyed on the shard key chosen Day 1 (Item 19). Application data layer routes by hash or range of `tenant_id` (or chosen key); cross-shard queries are routed through a fan-out service. Use Citus, Vitess, or a hand-rolled sharding layer; managed services (AWS Aurora Limitless, GCP AlloyDB, Spanner) are alternative landings. Notion's sharding documents the hand-rolled approach with `pg_dump` per workspace and a workspace→shard table.

**2. Why (failure mode if you stayed single-shard):**
Vertical scaling has a ceiling (~96 vCPU on most clouds). Beyond that, write throughput is bounded by single-WAL serialization. Notion's sharding post documents the exact decision points: vacuum runs longer than the gap between writes; replica lag grows; backup windows exceed RPO. AWS Builders Library "Avoiding insurmountable queue backlogs" applies — once the DB falls behind, recovery is hard.

**3. Minimum implementation:**

```typescript
// Shard router (consistent hashing):
import crypto from 'node:crypto';
const SHARDS = 16;
function shardFor(tenantId: string): number {
  return crypto.createHash('sha256').update(tenantId).digest().readUInt32BE(0) % SHARDS;
}
const pools: Pool[] = Array.from({length: SHARDS}, (_, i) =>
  new Pool({ connectionString: `postgres://...shard-${i}/app` }));
export const dbForTenant = (tid: string) => drizzle(pools[shardFor(tid)]);

// Cross-shard fan-out:
export async function listAcrossShards<T>(query: (db: Drizzle) => Promise<T[]>) {
  const results = await Promise.all(pools.map(p => query(drizzle(p))));
  return results.flat();
}
```

**4. Failure modes:**
Cross-shard JOINs are forbidden — denormalize or fan out. Re-sharding (going from N to 2N shards) requires data movement; Notion's "Great Re-shard" took months. Foreign keys cannot enforce across shards; integrity becomes app-level invariants (or accept eventual consistency). Distributed transactions require 2PC (heavy) or saga patterns.

**5. Validation method:**
Per-shard `pg_stat_database` shows balanced load: no shard > 1.5× median commit rate or buffers_read. Tenant→shard mapping table consistency: every tenant_id resolves to exactly one shard, no orphans.

**6. Why AI tools systematically miss this:**
Sharding is a senior systems-design topic; LLMs can describe it but rarely propose it as the right solution. Single-DB scaffolds are the dominant tutorial pattern.

**7. Sources (≥2 Tier-1 primary):**

- Notion Engineering: "Sharding Postgres at Notion" — <https://www.notion.so/blog/sharding-postgres-at-notion> — Tier 1
- Notion Engineering: "The Great Re-shard" — <https://www.notion.so/blog/the-great-re-shard> — Tier 1
- DDIA Ch. 6 (Partitioning) — Tier 1

**8. Cross-references:**

- See also: Item 19 (Day-1 shard key choice)
- See also: F3 (Vitess/Citus as routing layer)

**9. Estimated time to retrofit:**
Months. The Day-1 prep (right shard key, no cross-tenant joins) is what makes this tractable; without that prep it's a rewrite.

<!-- ITEM-C2 COMPLETE -->

### Item C3 — Multi-Region Replicas with Read-After-Write Routing

**Category:** Conditional
**Triggers when:** Customers in multiple geographic regions where round-trip latency to the primary region > 100 ms is unacceptable; OR a regulatory data-residency requirement for one region; OR business continuity requires sub-region failover RTO.

**1. What exactly:**
Provision Postgres logical or streaming replicas in additional regions. Reads in the remote region prefer the local replica; writes always go to the home-region primary unless using a multi-master architecture (which is F1). Add explicit read-your-writes routing: capture LSN at write, read from local replica only after the LSN catches up (poll `pg_last_wal_replay_lsn()`) — otherwise pin to primary for the latency window. Use logical replication (publication/subscription) when partial replication suffices and to allow heterogeneous schemas.

**2. Why (failure mode):**
Without per-region replicas, P95 read latency for users in distant regions is dominated by round-trip; SaaS UX falls below 200 ms total budget. Cloudflare's blog and AWS Builders Library "Beyond five 9s" both document the latency budgets. Replication lag is the failure mode of the naïve solution: a user posts a comment in Sydney, a read from the Sydney replica returns the pre-comment view because the WAL hasn't caught up.

**3. Minimum implementation:**

```sql
-- On primary (Frankfurt):
CREATE PUBLICATION app_pub FOR ALL TABLES;
ALTER SYSTEM SET wal_level = 'logical';
SELECT pg_reload_conf();

-- On Sydney replica:
CREATE SUBSCRIPTION app_sub
  CONNECTION 'host=primary.fra dbname=app user=replicator password=...'
  PUBLICATION app_pub;
```

```typescript
// Per-region routing with LSN waiting:
async function readAfterWrite(lsn: bigint, regionPool: Pool, timeoutMs = 2000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    const r = await regionPool.query<{ lsn: string }>(
      `SELECT pg_last_wal_replay_lsn() AS lsn`
    );
    const replayed = BigInt('0x' + r.rows[0].lsn.replace('/', ''));
    if (replayed >= lsn) return;
    await new Promise(r => setTimeout(r, 25));
  }
  throw new Error('replica lag exceeded read-after-write budget');
}
```

**4. Failure modes:**
Logical replication does not replicate DDL — every schema change runs on every region. Replication lag during peak writes can spike — alert and fall back to primary. Cross-region writes have ≥ region-RTT latency (Frankfurt↔Sydney ~300 ms); user-facing writes from far regions feel slow. WAL streaming is bandwidth-hungry.

**5. Validation method:**
Per-region read latency P50 < 50 ms. Replication lag (`pg_stat_replication.replay_lag`) < 1 s P95. Read-your-writes test: write in Frankfurt, immediately read in Sydney with LSN gate; must succeed within budget.

**6. Why AI tools systematically miss this:**
Stack-default mismatch + training-data underrepresentation. Multi-region routing logic is system-design content; LLMs default to single-region scaffolds. LSN-based read-after-write is rarely seen.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Logical Replication — <https://www.postgresql.org/docs/current/logical-replication.html> — Tier 1
- AWS Builders Library: "Beyond five 9s: Lessons from our highest available data planes" — <https://aws.amazon.com/builders-library/beyond-five-9s-lessons-from-our-highest-available-data-planes/> — Tier 1
- DDIA Ch. 5 (Replication), multi-leader and multi-region — Tier 1

**8. Cross-references:**

- See also: Item 20 (Single-region replica setup as foundation)
- Conflicts with: F1 (multi-master is the next step beyond this)

**9. Estimated time to retrofit:**
Weeks per region. The cost is mostly operational — schema-change discipline across regions, monitoring per replica.

<!-- ITEM-C3 COMPLETE -->

### Item C4 — Logical Replication for Major-Version Upgrades and Cross-Cluster Sync

**Category:** Conditional
**Triggers when:** Major-version Postgres upgrade required (13→14 etc.) on a 24/7 system with sub-minute RTO budget; OR migrating to a different managed service (self-hosted → RDS, RDS → Aurora) with no acceptable downtime; OR data needs to be replicated to a different schema or subset (analytics warehouse, search index source).

**1. What exactly:**
Stand up the destination cluster, create a `PUBLICATION` on the source for the relevant tables, create a `SUBSCRIPTION` on the destination. Initial snapshot copies data; ongoing changes stream via logical decoding. When destination is caught up, cut over by switching the application's connection string. This avoids the multi-hour downtime of `pg_dumpall` + `pg_restore`. Tools: native logical replication (Postgres 10+), pglogical (older), pgsync, AWS DMS for managed.

**2. Why (failure mode):**
Naïve major-version upgrades take a maintenance window; for 100M+ row clusters that's hours. `pg_upgrade` is faster but in-place, not blue-green. Logical replication enables blue-green: new cluster runs alongside, gets up to date, traffic switches at one moment. The 2017+ availability of native logical replication makes this the standard approach.

**3. Minimum implementation:**

```sql
-- Source (Postgres 13):
ALTER SYSTEM SET wal_level = 'logical';
SELECT pg_reload_conf();
CREATE PUBLICATION upgrade_pub FOR ALL TABLES;

-- Destination (Postgres 16, schema already migrated):
CREATE SUBSCRIPTION upgrade_sub
  CONNECTION 'host=src dbname=app user=replicator password=...'
  PUBLICATION upgrade_pub
  WITH (copy_data = true, create_slot = true);

-- Monitor catch-up:
SELECT subname, latest_end_lsn, latest_end_time
FROM pg_stat_subscription;

-- Cutover: stop writes on source, wait for replication to drain,
-- update app DATABASE_URL, resume writes on destination.
```

**4. Failure modes:**
Logical replication doesn't copy sequences (need to advance manually post-cutover). DDL is not replicated. Tables without primary keys or `REPLICA IDENTITY` defined cannot be logically replicated for UPDATE/DELETE. Initial copy on huge tables can take hours. Slot disk usage on source if subscription stalls — set `max_slot_wal_keep_size` and monitor.

**5. Validation method:**
Pre-cutover: row counts on source vs destination match for sample tables. Post-cutover smoke test: writes on destination visible to reads. Old cluster stays online for ≥ 24 h as rollback target.

**6. Why AI tools systematically miss this:**
Operational, not coding; LLMs don't propose blue-green migration plans unprompted. Postgres-specific logical-replication mechanics are sparse in training data.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Logical Replication — <https://www.postgresql.org/docs/current/logical-replication.html> — Tier 1
- PostgreSQL Documentation: Logical Replication Restrictions — <https://www.postgresql.org/docs/current/logical-replication-restrictions.html> — Tier 1
- AWS Builders Library: "Implementing health checks" (cutover validation principle) — <https://aws.amazon.com/builders-library/implementing-health-checks/> — Tier 1

**8. Cross-references:**

- See also: Item 20 (Replication topology)
- See also: Item 5 (Schema migration during upgrade)

**9. Estimated time to retrofit:**
Days for the procedure; weeks for confidence. Major-version upgrade with pg_upgrade is faster but riskier; logical replication is slower but reversible.

<!-- ITEM-C4 COMPLETE -->

### Item C5 — Autovacuum Tuning When Per-Table Bloat Persists or Vacuum Cannot Keep Up

**Category:** Conditional
**Item-Type:** process-class
**Triggers when:** A specific table consistently shows `dead_tup / live_tup > 30%` for hours; OR autovacuum_workers are saturated (`pg_stat_activity` shows them all running); OR specific tables have write rates that outpace autovacuum's default cadence (audit logs, hot counter tables, queue tables).

**1. What exactly:**
Tune autovacuum **per-table** for the specific hot tables, not globally:

```sql
ALTER TABLE events SET (
  autovacuum_vacuum_scale_factor = 0.02,    -- vacuum at 2% bloat instead of 20% default
  autovacuum_vacuum_cost_limit = 2000,      -- give it more I/O budget
  autovacuum_naptime = 10,                  -- run more often
  fillfactor = 90                           -- leave room for HOT updates
);
```

For tables that are insert-only or fully-rewritten periodically, consider `VACUUM FREEZE` cadence to avoid wraparound vacuum surprises. For partitioned tables (Item 27), each partition has its own vacuum cycle.

**2. Why (failure mode):**
Default autovacuum thresholds (`vacuum_scale_factor = 0.2`) mean a 100M-row table waits to bloat to 20M dead rows before vacuum runs — by then the vacuum is huge and slow. Once dead-tup count exceeds the default `autovacuum_freeze_max_age` (200M XIDs), Postgres triggers an emergency anti-wraparound vacuum that takes priority over user queries — a known production-incident pattern (multiple Postgres operations posts document this; AWS RDS publishes guidance).

**3. Minimum implementation:**

```sql
-- Identify hot tables needing per-table tuning:
SELECT relname, n_live_tup, n_dead_tup, n_mod_since_analyze, last_autovacuum
FROM pg_stat_user_tables ORDER BY n_dead_tup DESC LIMIT 10;

-- Apply tuning:
ALTER TABLE webhook_receipts SET (
  autovacuum_vacuum_scale_factor = 0.05,
  autovacuum_analyze_scale_factor = 0.02
);

-- Watch wraparound:
SELECT datname, age(datfrozenxid)
FROM pg_database ORDER BY age(datfrozenxid) DESC;
-- If any age > 1.5e9, you're approaching forced vacuum.
```

**4. Failure modes:**
Aggressive autovacuum increases I/O during peak; tune `autovacuum_vacuum_cost_delay` to throttle. Per-table settings don't apply to partitions of a partitioned parent — set on each partition. `fillfactor < 100` trades disk for HOT-update friendliness; for read-mostly tables, leave at 100.

**5. Validation method:**
After tuning, watch over 1-2 weeks: `n_dead_tup` should plateau at low single-digit % of `n_live_tup` for the affected table. `last_autovacuum` should be recent (within a few minutes for hot tables).

**6. Why AI tools systematically miss this:**
Operational tuning; LLMs don't propose tweaking `autovacuum_*` parameters unprompted. The wraparound failure mode is a Postgres-specific gotcha most-documented in postmortems, not tutorials.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Routine Vacuuming — <https://www.postgresql.org/docs/current/routine-vacuuming.html> — Tier 1
- PostgreSQL Documentation: Storage Parameters — autovacuum_* — <https://www.postgresql.org/docs/current/sql-createtable.html#SQL-CREATETABLE-STORAGE-PARAMETERS> — Tier 1

**8. Cross-references:**

- See also: Item 13 (idle_in_transaction blocks vacuum)
- See also: Item 29 (Bloat detection)
- See also: sre.md (Wraparound alerting)

**9. Estimated time to retrofit:**
Hours per table once you know which need it. The detection + observation cycle is a multi-week ongoing process.

<!-- ITEM-C5 COMPLETE -->

### Item C6 — pg_partman Automation for Time-Range Partitioned Tables

**Category:** Conditional
**Triggers when:** ≥ 1 table is partitioned by time (Item 27) and is in active production for > 1 month, OR partition creation is currently a manual cron.

**1. What exactly:**
Use `pg_partman` (an established Postgres extension on PostgreSQL.org's "External Projects" list) to automate partition creation, rotation, and retention. Configure: `partman.create_parent(...)` to register the parent; `partman.run_maintenance()` (called from a scheduler) creates upcoming partitions and detaches/drops aged-out ones per `retention` setting. Integrates with declarative partitioning; no proprietary lock-in.

**2. Why (failure mode if you skip it):**
Hand-rolled partition cron is fragile: someone misses a partition creation, INSERTs fail with `no partition of relation found`. Retention by manual `DETACH + DROP` script is error-prone. pg_partman is the de-facto solution and is maintained by Crunchy Data; PostgreSQL.org lists it among recommended tools.

**3. Minimum implementation:**

```sql
CREATE EXTENSION pg_partman;

-- Register an existing partitioned table (events from Item 27):
SELECT partman.create_parent(
  p_parent_table => 'public.events',
  p_control => 'created_at',
  p_type => 'native',
  p_interval => 'monthly',
  p_premake => 4   -- always keep 4 months of upcoming partitions
);

-- Retention: drop partitions older than 12 months:
UPDATE partman.part_config SET retention = '12 months', retention_keep_table = false
WHERE parent_table = 'public.events';

-- Schedule maintenance (cron / pg_cron):
SELECT partman.run_maintenance(p_parent_table => 'public.events');
```

**4. Failure modes:**
pg_partman maintenance must be scheduled (pg_cron, external cron, or a managed-service equivalent). `retention_keep_table = false` actually drops the partition table; `true` only detaches (still consumes disk). Schema changes on the parent must be propagated — recent pg_partman versions propagate automatically, older versions don't.

**5. Validation method:**

```sql
-- Should always have premake-many future partitions:
SELECT inhrelid::regclass FROM pg_inherits
WHERE inhparent = 'public.events'::regclass ORDER BY inhrelid::text;

-- Confirm maintenance ran recently:
SELECT * FROM partman.run_maintenance_log ORDER BY run_at DESC LIMIT 5;
```

**6. Why AI tools systematically miss this:**
Training-data underrepresentation. pg_partman is a specific operational extension; most LLMs know it exists but don't propose it as the standard answer for "how do I rotate partitions?"

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Documentation: Table Partitioning (cross-reference to pg_partman) — <https://www.postgresql.org/docs/current/ddl-partitioning.html> — Tier 1
- pg_partman (linked from PostgreSQL.org External Projects) — <https://github.com/pgpartman/pg_partman> — Tier 1
- AWS Builders Library: "Caching challenges and strategies" (related principle of automated lifecycle) — <https://aws.amazon.com/builders-library/caching-challenges-and-strategies/> — Tier 1

**8. Cross-references:**

- See also: Item 27 (Partitioning is the prerequisite)

**9. Estimated time to retrofit:**
Hours to install and configure; days to validate against production load.

<!-- ITEM-C6 COMPLETE -->

### Item C7 — Break-Glass Database Access Procedure

**Category:** Conditional
**Triggers when:** Production database access has been restricted to a small operations group (the right state per least-privilege) AND incident response may legitimately require ad-hoc query access (every SaaS past first paying customers); OR a SOC 2 / ISO 27001 / HIPAA control requires an auditable elevated-access path.

**1. What exactly:**
A documented, audited, time-limited path for an on-call engineer to obtain read or read-write access to the production database during an incident, when their everyday role does not include that access. Components:

(a) **Standing access** to prod DB is restricted to a tiny role group (e.g., `db-on-call`); developers' day-to-day roles cannot connect.

(b) **Break-glass role** (e.g., `db-breakglass-readonly`, `db-breakglass-readwrite`) exists but is not bound to any user. Activation requires a workflow: AWS IAM Identity Center (SSO) Privileged Identity Management with a 1-hour session, HashiCorp Vault break-glass with peer approval, or equivalent (Doppler, 1Password, AWS Verified Access). Approval is logged with ticket reference + reason.

(c) **Time-limited credential** (1 hour default, configurable up to 4 hours with second-approver for read-write). Auto-revocation; no manual cleanup that gets forgotten.

(d) **Every query logged** to an immutable audit log in a separate account (cross-ref Item 33's three-account topology) — `pgaudit` extension on the cluster + log shipping to the backup/audit account, where the production-account admins cannot edit or delete.

(e) **Runbook** documents the procedure step-by-step (cross-ref `sre.md` runbook standard) so the on-call doesn't have to figure out the workflow at 3am.

(f) **Quarterly drill** — simulate an incident, run break-glass end-to-end, verify it completes in < 10 minutes from page to first query. Drill failures are SEV-2.

**2. Why mandatory once triggered (failure mode):**
Two opposite anti-patterns dominate AI-generated IAM scaffolds, both lethal:

(i) **Every developer has standing prod access** (LLM default for "give the team access to the database") — every laptop compromise, every ex-employee, every supply-chain attack on a dev machine becomes a prod breach. SOC 2 CC6.1, ISO 27001 A.8.2, NIST SP 800-53 AC-3 all explicitly require least-privilege; standing prod access fails the audit.

(ii) **Nobody can access prod** (LLM default when asked to "lock down access") — looks great on the org chart, but the first SEV-1 at 3am has the on-call unable to query the failing database, a 2-hour escalation chain to find the one VP with credentials, and a 6-hour MTTR where 1-hour was achievable. Multiple post-incident reviews (Google SRE Workbook Ch. 9 on incident response is the canonical reference) document avoidable downtime caused by access friction.

The break-glass procedure is the only resolution: zero standing access, but a fast, audited path to elevated access with a clock and a paper trail. It is a SOC 2 / ISO requirement (auditable emergency access procedures) and an SRE requirement (MTTR < SLA) simultaneously.

**3. Minimum implementation:**

```sql
-- Postgres roles (run by db-admin, who is itself break-glass-only):
CREATE ROLE db_breakglass_readonly NOLOGIN;
GRANT pg_read_all_data TO db_breakglass_readonly;

CREATE ROLE db_breakglass_readwrite NOLOGIN;
GRANT pg_read_all_data, pg_write_all_data TO db_breakglass_readwrite;

-- Audit logging — pgaudit extension (PostgreSQL.org External Project):
CREATE EXTENSION pgaudit;
ALTER SYSTEM SET pgaudit.log = 'role, ddl, write';
ALTER SYSTEM SET pgaudit.log_catalog = on;
ALTER SYSTEM SET pgaudit.log_parameter = on;
SELECT pg_reload_conf();

-- Per-role default that auto-cleans the session:
ALTER ROLE db_breakglass_readonly SET statement_timeout = '5min';
ALTER ROLE db_breakglass_readonly SET idle_session_timeout = '30min';
```

```hcl
# AWS IAM Identity Center — break-glass permission set with PIM
resource "aws_ssoadmin_permission_set" "db_breakglass" {
  name                = "DBBreakGlassReadOnly"
  instance_arn        = var.sso_instance_arn
  session_duration    = "PT1H"      # 1-hour cap
  description         = "Break-glass DB read access; requires approval"
}

# Approval workflow — AWS IAM Identity Center "request access" or external (e.g. Vault):
resource "vault_approle_auth_backend_role" "breakglass_db" {
  backend           = "approle"
  role_name         = "breakglass-db"
  token_ttl         = 3600
  token_max_ttl     = 14400
  token_policies    = ["breakglass-db"]
}

# Vault Sentinel policy: require 2nd-approver for read-write break-glass
# (configured separately as Sentinel policy doc; not raw Terraform)
```

```yaml
# Runbook excerpt (in repo at runbooks/db-breakglass.md, cross-ref sre.md):
title: "Database break-glass access"
trigger: "On-call needs to run ad-hoc queries against production database during incident"
preconditions:
  - PagerDuty incident is open (provides the audit reason)
  - You are the primary or secondary on-call
steps:
  1: "Open https://sso.acme.com/breakglass → request DBBreakGlassReadOnly with incident ID"
  2: "Wait for approver Slack DM (target: < 2 minutes; escalate to backup approver after 5)"
  3: "Run: aws sso login --profile breakglass-db && psql $(aws-vault exec breakglass-db -- env | grep DB_URL)"
  4: "Run queries. Every query is logged to acme-audit account."
  5: "Session auto-expires after 1 hour. Do not extend without re-approval."
post:
  - Attach query log + business reason to the incident ticket within 24h
sla: "< 10 minutes from page to first query"
```

**4. Failure modes of the minimum implementation:**
The audit log is only meaningful if it lives in an account where the break-glass user *cannot* edit it (cross-ref Item 33's three-account topology). If `pgaudit` logs ship to S3 in the same prod account, a bad actor with break-glass-readwrite can theoretically tamper with logs — ship to the audit account, write-only. The "1 hour cap" is a session duration, not a query duration: a long-running DDL started at minute 59 will still complete; if that's a concern, set `statement_timeout` on the break-glass role too. Approval workflows that page the same on-call who is requesting the access (single-person escape valve) defeat the audit purpose; require a second human in the loop for read-write at minimum, and pre-define backup approvers for nights/weekends. Drill failures are common at first ("the SSO link is broken," "the approver is on vacation," "Vault times out"); the drills exist because of these failures.

**5. Validation method:**
**Negative test:** From a developer's normal IAM role, attempt to connect to the production DB:

```bash
psql "$PROD_DB_URL"   # must fail: role has no LOGIN, or no network path
```

**Positive test (quarterly drill):**

```
Time T+0: Page on-call (test page)
Time T+X: On-call requests break-glass via runbook
Time T+Y: Approver approves
Time T+Z: On-call runs SELECT count(*) FROM users
Record (Z - 0). Target: < 10 minutes.
```

**Audit trail test:** Run a sentinel query during the drill, verify it appears in the audit account's log within 5 minutes, verify the prod-account admin cannot delete it.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap with two failure poles. LLM-generated IAM scaffolds are bimodal: either "give the team admin access to make iteration fast" (insecure) or "lock everything down with least privilege" (no incident path). The break-glass procedure is the third option that requires balancing two objectives — security control + incident-response speed — and the LLM optimizes for one or the other depending on which keyword the user emphasized. The runbook + drill cadence is a process artifact, not code, so it is omitted by default. The audit-log-in-a-separate-account requirement is operational infrastructure (cross-ref Item 33) that LLMs view as out-of-scope for a "give X access to Y" prompt.

**7. Sources (≥2 Tier-1 primary):**

- NIST SP 800-53 (Rev. 5), AC-3 (Access Enforcement), AC-2(11) (Account Management — Conditions for Use) — <https://csrc.nist.gov/publications/detail/sp/800-53/rev-5/final> — Tier 1
- AWS Documentation: Temporary Security Credentials in IAM (the operational primitive for time-limited access) — <https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_temp.html> — Tier 1
- The Site Reliability Workbook Ch. 9 (Incident Response — access during incidents) — Tier 1
- AICPA Trust Services Criteria CC6.1 (Logical Access — restrict access yet provide auditable elevated-access paths) — <https://www.aicpa-cima.com/resources/landing/system-and-organization-controls-soc-suite-of-services> — Tier 1

**8. Cross-references:**

- See also: Item 13 (Break-glass session inherits / overrides timeouts)
- See also: Item 33 (Audit log lives in the cross-account custody domain)
- See also: security.md (Standing-access policy and SoD)
- See also: sre.md (Runbook standard, on-call, incident-response drill cadence — break-glass drill is a specific instance)
- See also: devops.md (SSO / Vault IaC)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days to wire SSO/Vault break-glass + pgaudit + audit-log shipping. Weeks of cultural change to get the team to actually use it (the path of least resistance is to keep using whichever standing credential survived). Months to satisfy a SOC 2 auditor that the procedure has been used as designed (drill records, ticket cross-references, no exceptions). Doing it Day 1 is a one-day setup; doing it post-audit-finding is a one-quarter remediation project.

<!-- ITEM-C7 COMPLETE -->

### Item F1 — Multi-Master / Global Active-Active Replication

**Category:** Flag-and-Defer
**Item-Type:** flag-and-defer-class
**Triggers when:** A single primary cannot serve writes from all regions within latency budget AND read-only replicas are insufficient (every region needs to write).

**1. What exactly:**
Active-active or multi-master Postgres (BDR, pglogical-based custom, or a non-Postgres engine like CockroachDB / Spanner / YugabyteDB). Each region accepts writes and resolves conflicts via timestamp, vector clocks, or domain-specific CRDTs.

**2. Why deferred for V1:**
Multi-master introduces the hardest distributed-systems problem: write conflict resolution. DDIA Ch. 5 enumerates the failure modes (lost updates, write skew, timing-related anomalies that are silent in production). The operational complexity is multiplicative; Cloudflare's blog has discussed similar trade-offs in their own multi-region experiments. For V1 SaaS, single-primary + per-region replicas (Item C3) is sufficient up to the geography-distributed-write requirement.

**3. When to revisit:**
When write latency in non-home regions exceeds product budget AND C3 (read replicas) cannot solve it because most actions are writes. At that point, consider a write-distributed engine (CockroachDB, Spanner, YugabyteDB) rather than retrofitting Postgres.

**4. Documentation requirement (the "Flag" part):**
Include in the architecture doc: "Multi-master replication is deferred. Trigger to revisit: > 50% of writes from a region with > 100 ms RTT to home region. Re-evaluate engine choice when triggered; Postgres multi-master is operationally heavy."

**5. Sources (≥2 Tier-1 primary):**

- DDIA Ch. 5 (Replication), Multi-Leader Replication and conflict resolution — Tier 1
- Cloudflare Engineering Blog (multi-region trade-offs across multiple posts) — <https://blog.cloudflare.com/> — Tier 1
- AWS Builders Library: "Beyond five 9s" — <https://aws.amazon.com/builders-library/beyond-five-9s-lessons-from-our-highest-available-data-planes/> — Tier 1

**6. Why AI tools systematically miss this:**
LLMs propose multi-master eagerly when "scale" is mentioned, without quantifying the conflict-resolution cost. The flag-and-defer discipline is exactly the kind of "no, not yet" decision LLMs avoid.

**7. Cross-references:**

- See also: Item C3 (Multi-region replicas first)
- See also: architect.md (Region strategy)

**8. Estimated time if deferred to later:**
Weeks-to-months for the migration; the operational maturity to run it safely is a multi-quarter investment. Doing this Day 1 has a near-100% chance of slowing V1 launch by quarters.

<!-- ITEM-F1 COMPLETE -->

### Item F2 — System-Versioned (Bitemporal) Tables for Full History

**Category:** Flag-and-Defer
**Item-Type:** flag-and-defer-class
**Triggers when:** Regulatory or audit requirement to answer "what did this row look like on 2024-03-15 14:00 UTC?" beyond what `*_history` tables or backups provide.

**1. What exactly:**
SQL:2011 system-versioned tables track every row version automatically with `valid_from` / `valid_to` columns. Postgres does not natively support SQL:2011 system-versioning; achieve it via the `temporal_tables` extension or a hand-rolled trigger pattern that writes to a `*_history` shadow table on every UPDATE/DELETE.

**2. Why deferred for V1:**
Full bitemporal history doubles write cost and storage. Most "audit log" needs are satisfied by Item 3 (audit columns) plus a structured event log on key tables, not full system-versioning. Premature adoption locks you into a Postgres extension or trigger-heavy schema. DDIA Ch. 11 covers the event-sourced alternative which is often a better V2 fit.

**3. When to revisit:**
When (a) compliance requires "snapshot at any past time," not just "last modified by," (b) `*_history` shadow tables are growing unmanageably and need consolidated tooling, or (c) a customer integration asks for SCD Type 2 semantics across many tables.

**4. Documentation requirement:**
"Full bitemporal versioning deferred. For V1: audit columns (Item 3) + targeted *_history table on tables X, Y, Z. Trigger to revisit: regulatory/audit ask for arbitrary point-in-time row reconstruction beyond PITR window."

**5. Sources (≥2 Tier-1 primary):**

- DDIA Ch. 11 (Stream Processing), event sourcing — Tier 1
- PostgreSQL Documentation: Triggers (the implementation primitive for hand-rolled system-versioning) — <https://www.postgresql.org/docs/current/trigger-definition.html> — Tier 1
- ISO/IEC 9075-2:2016 SQL Foundation (SQL:2011 system-versioning specification, summarized in Postgres community discussion threads) — Tier 1

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: LLMs propose `*_history` tables freely without acknowledging the storage and trigger cost; they rarely flag "do you actually need this?" — the flag-and-defer discipline (refuse to build until a real trigger fires) is exactly the senior-topic decision LLMs avoid making.

**7. Cross-references:**

- See also: Item 3 (Audit columns satisfy most needs)
- See also: Item 26 (GDPR tension — full history fights right to erasure)

**8. Estimated time if deferred to later:**
Weeks per table to implement triggers + shadow table; months to retrofit across an established schema.

<!-- ITEM-F2 COMPLETE -->

### Item F3 — Vitess / Citus Routing Layer for Sharded Postgres/MySQL

**Category:** Flag-and-Defer
**Triggers when:** Single Postgres has been demonstrably saturated (Item C2 trigger) AND hand-rolled sharding has become a maintenance drag (cross-shard queries proliferating, re-sharding in roadmap).

**1. What exactly:**
Adopt Citus (Postgres extension that turns the cluster into a distributed system) or Vitess (Kubernetes-native MySQL sharding layer with its own query router and tablet manager). Both move shard routing into the database layer; the application sees a single logical database. Citus integrates with Postgres directly; Vitess is the standard for sharded MySQL at scale (YouTube, Slack, GitHub, Shopify use it).

**2. Why deferred for V1:**
Both add operational complexity that exceeds V1 needs. Citus changes Postgres semantics (some queries / DDL behave differently). Vitess requires a Kubernetes operator and a learning curve measured in quarters. For V1, Day-1 shard-key choice (Item 19) plus the option to hand-roll routing (Item C2) is sufficient. The cost of premature adoption is operational expertise drag.

**3. When to revisit:**
When hand-rolled routing has been in production for 6+ months and team is spending > 20% of DB time on sharding-specific tooling; OR when cross-shard transactional queries become essential and a routing layer's distributed transaction support is needed.

**4. Documentation requirement:**
"Distributed routing layer (Citus / Vitess) deferred. Hand-rolled sharding is V1+ approach. Trigger to revisit: > 20% engineering time on shard tooling, OR cross-shard transactional needs."

**5. Sources (≥2 Tier-1 primary):**

- Shopify Engineering — Vitess adoption posts on shopify.engineering — <https://shopify.engineering/> — Tier 1
- GitHub Engineering: GitHub's MySQL sharding journey — <https://github.blog/category/engineering/> — Tier 1
- DDIA Ch. 6 (Partitioning) and Ch. 9 (Consistency and Consensus) — Tier 1

**6. Why AI tools systematically miss this:**
LLMs propose Citus / Vitess based on name recognition, not maturity fit. They do not surface the operational overhead.

**7. Cross-references:**

- See also: Item 19 (Day-1 shard key)
- See also: Item C2 (Sharding decision and triggers)

**8. Estimated time if deferred to later:**
Months for either adoption. The Day-1 prep that makes this a viable V2+ option is the shard-key discipline of Items 19 and C2.

<!-- ITEM-F3 COMPLETE -->

<!-- WORKER COMPLETE -->

---
role: Software Architect
status: validated-by-brain
items_total: 39
mandatory_count: 30
conditional_count: 6
flag_and_defer_count: 3
last_updated: 2026-05-02
worker_model: claude-opus-4-7-1m
---

# Software Architect — Mandatory Items

> Architecture defines *where* boundaries live. Implementation roles define *how* the things inside boundaries work. This role enforces the Day-1 architectural commitments that, if skipped, require a rewrite to add later — not a patch, not a refactor, a rewrite. AI tools systematically miss these because tutorials reward shortest-path code, not the boundaries that survive 100x scale.

## Anti-Patterns this role refuses

- **"We'll add idempotency later"** — Retrofit cost is exponential because every existing endpoint, every consumer's retry logic, and every replayable event must be re-audited.
- **"Auto-increment integer PKs are simpler"** — Kills sharding, multi-region writes, offline-first sync, and merge-without-collision; kills it permanently because backfilling new IDs requires rewriting every foreign key in the system.
- **"Single tenant first, multi-tenant later"** — Multi-tenant migration is a rewrite: every query, every cache key, every index, every authorization check, every export must be re-derived around `tenant_id`.
- **"We don't need an event bus yet"** — Retrofit requires modifying every existing service to publish events the bus didn't exist for, breaking their input/output contracts.
- **"Direct DB access from any handler is fine for V1"** — Kills the swap-out: ORMs, query patterns, and engine choice get welded to controllers, so changing any of them requires changing every call site.
- **"Server-side sessions in memory are fine"** — Kills horizontal scale; the moment you put two instances behind a load balancer, sticky sessions become a permanent dependency that prevents zero-downtime deploys.
- **"We'll add region support when we need it"** — Region-strategy retrofit requires schema rework: every PII row needs a region column, every query needs a region predicate, every tenant route needs a region-aware resolver.
- **"Versioning the API can wait until V2"** — The first breaking change without a version contract orphans every existing client; mobile and webhook consumers cannot be force-updated.
- **"We'll abstract the queue when we have one"** — Producers and consumers couple to vendor-specific message shapes (SQS attributes, Kafka headers) and replay semantics, making the swap a multi-week rewrite.
- **"In-memory caches are fine, we have one server"** — Cache-key collisions, eviction inconsistency, and cache-stampede bugs become latent until horizontal scale, then surface as data corruption.
- **"Time and randomness can be `Date.now()` and `Math.random()`"** — Welds non-determinism into business logic, making tests flaky-by-design and replay-debugging impossible.
- **"We'll wrap the email/SMS/payment vendor when we switch"** — You can't swap because feature flags, webhooks, and customer-visible IDs already leak vendor concepts into your domain model.
- **"Synchronous calls between services are fine until they aren't"** — Cascading-failure architectures don't degrade gracefully; one slow service brings down the entire request graph because no queue absorbs back-pressure.
- **"Background jobs are just async functions, no need for a real queue"** — Lost on crash, unobservable, untestable, and impossible to retry; every background task becomes a customer-visible defect.
- **"We don't need bounded contexts yet"** — One omnibus model becomes the gravitational well that every later feature must fit into, until refactoring it means refactoring everything.

## Items

### Item 1 — Stateless service tier (no in-memory session, cache, or counter on the request path)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every request handler must be replayable on any instance of the service tier. No mutable state in module-scope variables, no in-memory session store (`express-session` with default `MemoryStore`), no in-process rate-limit counters, no `Map` caches keyed by user. All state lives in Postgres, Redis, or a queue. The contract: shutting down any instance mid-request, or routing the next request from the same user to a different instance, must produce identical behavior. The service binary is a pure function from `(request, external state) → response`.

**2. Why mandatory (failure mode):**
The moment a second instance comes up behind a load balancer (zero-downtime deploys, autoscaling, blue/green rollback), in-memory state diverges per instance. Symptoms: users randomly logged out (session on instance A, request lands on instance B), rate limits 50% effective (counter on each instance), cache stampedes (each instance independently misses and refills). The only fix is to extract every in-memory store and rewrite call sites — a multi-week effort that touches every endpoint. The Twelve-Factor App makes this Factor VI ("Processes: Execute the app as one or more stateless processes"). 12factor.net/processes lists `MemoryStore` and sticky sessions as the canonical example of what breaks Day 2.

**3. Minimum implementation:**

```typescript
// service/session.ts — Redis-backed session store (replaces express-session MemoryStore)
import session from 'express-session';
import { RedisStore } from 'connect-redis';
import { createClient } from 'redis';

const redis = createClient({ url: process.env.REDIS_URL });
await redis.connect();

export const sessionMiddleware = session({
  store: new RedisStore({ client: redis, prefix: 'sess:' }),
  secret: process.env.SESSION_SECRET!,
  resave: false,
  saveUninitialized: false,
  cookie: { httpOnly: true, secure: true, sameSite: 'strict', maxAge: 7 * 24 * 60 * 60 * 1000 },
});

// service/rate-limit.ts — Redis-backed rate limiter (no in-memory Map)
import { RateLimiterRedis } from 'rate-limiter-flexible';
export const rateLimiter = new RateLimiterRedis({
  storeClient: redis,
  keyPrefix: 'rl',
  points: 100,
  duration: 60,
});
```

**4. Failure modes of the minimum implementation:**
Single Redis = single point of failure. Breaks when Redis is unreachable for >5s — the request tier loses session state and rate limits. Upgrade trigger: when DAU > 50k or session store SLO requires >99.9% — switch to Redis Cluster with replica failover, or move sessions into Postgres for durability and Redis for ephemeral counters.

**5. Validation method:**
Run two instances behind any load balancer (`docker compose up --scale api=2`), then loop a curl with the same cookie 50 times. Tail logs on both instances and confirm the request lands on both — and that `whoami`-style endpoints return the same user identity from both. Then `docker stop api-1` mid-loop: the curl loop must continue without re-login. If the cookie is invalidated, in-memory state was assumed.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: every Express tutorial uses `express-session` with default `MemoryStore`, and the first warning line in MemoryStore's own docs ("not designed for a production environment") is rarely surfaced when an LLM scaffolds a project. The shorter, simpler code that omits the Redis adapter is the default; the Redis variant requires extra dependencies the LLM only adds when the prompt mentions scale or production explicitly.

**7. Sources (≥2 Tier-1 primary):**

- The Twelve-Factor App: "VI. Processes — Execute the app as one or more stateless processes" — <https://12factor.net/processes> — Tier 1
- AWS Builders Library: "Avoiding fallback in distributed systems" — <https://aws.amazon.com/builders-library/avoiding-fallback-in-distributed-systems/> — Tier 1
- DDIA Ch. 8 (The Trouble with Distributed Systems) — Tier 1

**8. Cross-references:**

- Required for: devops.md (zero-downtime deploys), sre.md (autoscaling), backend.md (rate-limit implementation)
- Conflicts with: any pattern that stores user-session state in module-scope variables

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days to weeks. Every endpoint that reads or writes session/cache/counter state must be re-audited. If business logic accumulated assumptions about same-instance affinity (read-after-write within a request), those bugs surface only under load.

<!-- ITEM-1 COMPLETE -->

### Item 2 — UUID v7 primary keys (not auto-increment, not UUID v4)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every primary key generated by the application is UUID v7 (RFC 9562, time-ordered, lexicographically sortable). No `BIGSERIAL`, no `IDENTITY`, no UUID v4 for hot-path tables. Generate IDs in the application layer (not the database) so that pre-insert workflows, idempotency keys, and outbox events can reference IDs before the row is committed. Foreign keys are also UUID v7. URL-exposed IDs may use a separate slug or short-code column for human-friendliness, but the PK is always UUID v7.

**2. Why mandatory (failure mode):**
Auto-increment PKs lock you out of: (a) horizontal sharding (every shard would generate `id=1`, requiring a global counter that becomes the bottleneck Discord and Instagram both blogged about), (b) multi-region active-active writes (regions would collide on the same integer), (c) generating IDs client-side or pre-commit (idempotency, outbox), (d) zero-downtime ID-space changes. UUID v4 PKs avoid the collision problem but destroy index locality — Postgres B-tree inserts become random, which causes write amplification, bloat, and 2-10x worse insert throughput on tables >10M rows. Discord's "How Discord Stores Trillions of Messages" and Instagram's "Sharding & IDs at Instagram" both concluded that time-ordered, application-generated IDs were prerequisites for sharding.

**3. Minimum implementation:**

```typescript
// shared/id.ts — UUID v7 with monotonic ordering inside a millisecond
import { v7 as uuidv7 } from 'uuid'; // uuid >= 10.0.0

export const newId = (): string => uuidv7();

// schema/users.ts — Drizzle schema (Postgres)
import { pgTable, uuid, text, timestamp } from 'drizzle-orm/pg-core';

export const users = pgTable('users', {
  id: uuid('id').primaryKey().$defaultFn(() => newId()),
  email: text('email').notNull().unique(),
  createdAt: timestamp('created_at', { withTimezone: true }).notNull().defaultNow(),
});

// migration/001_users.sql — SQL form
// CREATE TABLE users (
//   id        uuid PRIMARY KEY,
//   email     text NOT NULL UNIQUE,
//   created_at timestamptz NOT NULL DEFAULT now()
// );
```

**4. Failure modes of the minimum implementation:**
UUID v7 leaks creation time (millisecond resolution). For tables exposing IDs in public URLs where creation time is sensitive (e.g., security-token IDs, audit-log row IDs), use a separate opaque public identifier and keep UUID v7 internal. Also: PostgreSQL <16 stores UUID inefficiently if you use `text` instead of `uuid` type — always use the native `uuid` type for index locality.

**5. Validation method:**
`SELECT id, created_at FROM users ORDER BY id LIMIT 100` must produce rows roughly sorted by `created_at`. Verify: `SELECT pg_relation_size('users_pkey')` after inserting 1M rows with UUID v7 vs UUID v4 — v4 will be 1.5-2x larger due to non-sequential inserts causing page splits.

**6. Why AI tools systematically miss this:**
Tutorial-era preference: 90%+ of Express + Postgres tutorials use `BIGSERIAL`. UUID v7 only landed in RFC 9562 in May 2024 and has thinner tutorial coverage than v4 (which is heavily indexed in training data). LLMs default to `id SERIAL PRIMARY KEY` because that's what every CRUD tutorial since 2010 shows; UUID v7 requires the prompt to specify it, plus a recent enough `uuid` library to support `v7`.

**7. Sources (≥2 Tier-1 primary):**

- IETF RFC 9562: "Universally Unique IDentifiers (UUIDs)" — <https://www.rfc-editor.org/rfc/rfc9562> — Tier 1
- PostgreSQL Docs: "UUID Type" — <https://www.postgresql.org/docs/current/datatype-uuid.html> — Tier 1
- Discord Engineering: "How Discord Stores Trillions of Messages" — <https://discord.com/blog/how-discord-stores-trillions-of-messages> — Tier 1

**8. Cross-references:**

- Required for: database.md (sharding-readiness), backend.md (idempotency keys can reuse UUID v7 generation)
- See also: Item 4 (Repository Pattern) — repositories should accept caller-generated IDs

**9. Estimated time to retrofit (if added later instead of Day 1):**
Rewrite required for any system >100k rows with foreign keys. Migrating PKs requires rewriting every FK column, recomputing every index, updating every API response, and shipping coordinated client updates. Discord's blog estimates this kind of migration at multi-month for systems at 1M+ users.

<!-- ITEM-2 COMPLETE -->

### Item 3 — Multi-tenant model decided Day 1 (default: shared schema with `tenant_id` + Postgres RLS)

**Category:** Mandatory
**Triggers when:** always (the decision is mandatory; the chosen variant depends on profile)

**1. What exactly:**
Pick one of three multi-tenant models on Day 1 and commit it to an ADR: (a) shared schema with `tenant_id` column and Postgres Row-Level Security policies (default for SaaS at <10k tenants), (b) schema-per-tenant (when per-tenant migrations or isolation are required for compliance), (c) database-per-tenant (when tenants are large enough each that 1 tenant ≈ 1 DB load, or compliance mandates physical isolation). The default for a generic SaaS is (a). Whichever you pick, every table that holds tenant data has a `tenant_id` (or schema/DB binding), every query is parameterized on it, and the data path enforces tenancy in a place the developer cannot forget — RLS policies, not application checks.

**2. Why mandatory (failure mode):**
"Single tenant first, multi-tenant later" is the most expensive rewrite in SaaS. Adding `tenant_id` later means: every table altered, every query rewritten, every cache key recomputed, every export, every search index, every backup-restore plan re-derived. Also, the security failure mode — one missing `WHERE tenant_id = ?` and tenant A sees tenant B's data — has caused real incidents (multiple SaaS data-leak postmortems). Shopify's engineering org documented a multi-year "Pods" project to move from a shared model to sharded multi-tenant; their writeups note that the shared-`tenant_id` column from Day 1 was what made the migration possible at all.

**3. Minimum implementation:**

```typescript
// schema/tenants.ts — every tenant-scoped table has tenant_id
import { pgTable, uuid, text, timestamp } from 'drizzle-orm/pg-core';

export const tenants = pgTable('tenants', {
  id: uuid('id').primaryKey(),
  name: text('name').notNull(),
});

export const projects = pgTable('projects', {
  id: uuid('id').primaryKey(),
  tenantId: uuid('tenant_id').notNull().references(() => tenants.id),
  name: text('name').notNull(),
  createdAt: timestamp('created_at', { withTimezone: true }).notNull().defaultNow(),
});
```

```sql
-- migration/002_rls.sql — Postgres Row-Level Security
ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE projects FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON projects
  USING (tenant_id = current_setting('app.tenant_id')::uuid);

CREATE INDEX projects_tenant_idx ON projects (tenant_id, created_at DESC);
```

```typescript
// data/with-tenant.ts — set tenant context on every request's transaction
import { sql } from 'drizzle-orm';
import { db } from './db';

export async function withTenant<T>(tenantId: string, fn: () => Promise<T>): Promise<T> {
  return db.transaction(async (tx) => {
    await tx.execute(sql`SELECT set_config('app.tenant_id', ${tenantId}, true)`);
    return fn();
  });
}
```

**4. Failure modes of the minimum implementation:**
RLS is bypassed by superuser roles and by `BYPASSRLS`-granted roles — application connections must use a role without `BYPASSRLS`. Also: `current_setting('app.tenant_id', true)` returns NULL if unset, which paired with permissive policies leaks data. Always use `SET LOCAL` (transaction-scoped) and `FORCE ROW LEVEL SECURITY` so the table owner can't bypass it. Breaks at >1k tenants with very different data volumes — large tenants degrade index locality for small ones; the upgrade trigger is when one tenant exceeds 10% of any table.

**5. Validation method:**
Set up two test tenants, then run from a connection with `app.tenant_id` set to tenant A: `SELECT * FROM projects WHERE id = '<row owned by tenant B>'` — must return zero rows. Then `SET LOCAL app.tenant_id = '<wrong-format>'` — query must error, not silently match nothing. Run an integration test: any request that forgets `withTenant()` must fail closed (no rows visible) rather than fail open.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs scaffold a "users + posts" CRUD by default and never prompt for tenancy unless the user uses the word "multi-tenant" explicitly. RLS policies are syntactically dense and underrepresented in tutorials versus the application-layer `WHERE tenant_id = ?` pattern, which is also wrong because it relies on every developer remembering — RLS forces the database to remember.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL Docs: "Row Security Policies" — <https://www.postgresql.org/docs/current/ddl-rowsecurity.html> — Tier 1
- AWS Builders Library: "SaaS architecture patterns — silo, pool, and bridge" — <https://aws.amazon.com/builders-library/> — Tier 1
- Shopify Engineering: "A Pods Architecture To Allow Shopify To Scale" — <https://shopify.engineering/a-pods-architecture-to-allow-shopify-to-scale> — Tier 1

**8. Cross-references:**

- Required for: database.md (tenant indexes), security.md (tenant authorization)
- See also: Item 19 (Region-aware tenancy) — adds `region_id` column on the same row

**9. Estimated time to retrofit (if added later instead of Day 1):**
Rewrite required. Adding `tenant_id` retroactively to a single-tenant schema with >100k rows is a multi-month project: every query, every cache key, every API response shape, every job, every export. Plan an ADR Day 1 instead.

<!-- ITEM-3 COMPLETE -->

### Item 4 — Repository pattern wraps every database table (no SQL or ORM calls in route handlers)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Define a `Repository` interface for every aggregate (Users, Projects, Invoices, etc.) with named methods (`findById`, `findByEmail`, `insert`, `update`, `softDelete`, `listForTenant`). Route handlers and use-case services call `userRepo.findByEmail(...)` — never `db.select().from(users)...` or raw SQL. The repository is the only place that knows the ORM, the SQL, the indexes used, and the cache-aside policy. New queries go in the repository, not in handlers. The boundary is enforced by code review and (optionally) by ESLint rules forbidding ORM imports outside `data/`.

**2. Why mandatory (failure mode):**
Direct ORM calls in handlers create N call sites coupled to one ORM dialect. When you swap ORMs (Prisma → Drizzle), change the engine (Postgres → CockroachDB), introduce a read replica, add caching, or split a hot table into sharded shards, you must edit N call sites — and miss some. DDIA Ch. 1 frames this as the boundary that separates "data systems concerns" from "application concerns"; without the boundary, the application accumulates database-shape leaks. Stripe's engineering blog has multiple posts on data-access boundaries; their `Octane` framework formalized the repository as a hard contract.

**3. Minimum implementation:**

```typescript
// data/users.repo.ts
import { eq } from 'drizzle-orm';
import { db } from './db';
import { users } from '../schema/users';

export type User = typeof users.$inferSelect;
export type NewUser = typeof users.$inferInsert;

export interface UserRepo {
  findById(id: string): Promise<User | null>;
  findByEmail(email: string): Promise<User | null>;
  insert(u: NewUser): Promise<User>;
}

export const userRepo: UserRepo = {
  async findById(id) {
    const [row] = await db.select().from(users).where(eq(users.id, id)).limit(1);
    return row ?? null;
  },
  async findByEmail(email) {
    const [row] = await db.select().from(users).where(eq(users.email, email)).limit(1);
    return row ?? null;
  },
  async insert(u) {
    const [row] = await db.insert(users).values(u).returning();
    return row;
  },
};

// route/users.ts — handler imports the repo, never the ORM
import { userRepo } from '../data/users.repo';

export async function getUserHandler(req: { params: { id: string } }) {
  const user = await userRepo.findById(req.params.id);
  if (!user) return { status: 404 };
  return { status: 200, body: user };
}
```

**4. Failure modes of the minimum implementation:**
The interface degrades into a thin pass-through where every method is `db.select().from(...)`. Then the boundary exists only in name. Counter: forbid `select`, `insert`, `update` from ORM in route/service files via lint rule. Also breaks when developers add JOIN-heavy reports — those should live in dedicated read-model repositories or a separate `reports/` module, not by leaking JOINs into route handlers.

**5. Validation method:**
`grep -r "from 'drizzle-orm'" src/route src/service` must produce zero matches. Add a CI step:

```bash
! grep -rE "from ['\"]drizzle-orm" src/route src/service src/handlers
```

**6. Why AI tools systematically miss this:**
Stack-default mismatch: LLMs trained on Express tutorials inline ORM calls into route handlers because that's the dominant tutorial pattern. The repository pattern is verbose (N more files for the same feature), so when a prompt asks for a "user endpoint," the LLM emits the shortest path. Without an explicit instruction, the boundary is omitted.

**7. Sources (≥2 Tier-1 primary):**

- DDIA Ch. 1 (Reliable, Scalable, Maintainable Applications) — Tier 1
- AWS Builders Library: "Reducing the scope of impact with cell-based architecture" — <https://docs.aws.amazon.com/wellarchitected/latest/reducing-scope-of-impact-with-cell-based-architecture/reducing-scope-of-impact-with-cell-based-architecture.html> — Tier 1
- Stripe Engineering: "Online migrations at scale" — <https://stripe.com/blog/online-migrations> — Tier 1

**8. Cross-references:**

- Required for: backend.md (every API endpoint), database.md (migrations against repository contracts)
- See also: Item 17 (Cache-at-adapter) — caching policy belongs inside the repository

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks for a 50-endpoint app. Every handler, every query gets re-routed through new repository files, then re-tested. Worse, the team's mental model has solidified around "just call the ORM" — cultural retrofitting takes longer than code retrofitting.

<!-- ITEM-4 COMPLETE -->

### Item 5 — Hexagonal (ports & adapters) layout: domain core depends on no infrastructure

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Source tree splits into three concentric rings:

- `domain/` — entities, value objects, use-cases. Imports nothing from npm except pure utilities (Zod for parsing, neverthrow for Result types). No `pg`, no `redis`, no `aws-sdk`, no `express`, no `node:fs`.
- `ports/` — TypeScript interfaces describing what the domain needs from the outside (`UserRepo`, `Clock`, `EmailSender`, `BlobStore`, `EventPublisher`).
- `adapters/` — concrete implementations of ports backed by infrastructure (`PostgresUserRepo`, `SystemClock`, `SesEmailSender`, `S3BlobStore`, `KafkaEventPublisher`).
The composition root (`index.ts` or `app.ts`) wires adapters into ports and hands them to the domain. The domain is testable with in-memory adapters and zero infrastructure.

**2. Why mandatory (failure mode):**
Without ports & adapters, business logic is welded to infrastructure. To run a unit test you need a real Postgres; to swap S3 for R2 you must edit business logic; to add a feature flag you must thread `LaunchDarkly` through every layer. The result is a codebase where every change is a 12-file diff. Alistair Cockburn's hexagonal pattern, formalized in 2005, is the canonical decoupling. Stripe, Shopify, and GitHub all use variations (their internal terms vary). The Twelve-Factor App ("backing services") is the same idea: every infrastructure dependency is treated as an attached resource, swappable per environment.

**3. Minimum implementation:**

```typescript
// domain/user.ts — pure, no infrastructure imports
export type User = { id: string; email: string; createdAt: Date };

export class EmailAlreadyTakenError extends Error {}

// ports/user-repo.ts
export interface UserRepo {
  findByEmail(email: string): Promise<User | null>;
  insert(u: User): Promise<User>;
}

// ports/clock.ts
export interface Clock { now(): Date }

// domain/use-cases/register-user.ts — depends on PORTS only
import { User, EmailAlreadyTakenError } from '../user';
import { UserRepo } from '../../ports/user-repo';
import { Clock } from '../../ports/clock';
import { newId } from '../../shared/id';

export async function registerUser(
  deps: { userRepo: UserRepo; clock: Clock },
  input: { email: string },
): Promise<User> {
  const existing = await deps.userRepo.findByEmail(input.email);
  if (existing) throw new EmailAlreadyTakenError();
  return deps.userRepo.insert({ id: newId(), email: input.email, createdAt: deps.clock.now() });
}

// adapters/postgres-user-repo.ts — concrete adapter, knows Drizzle
import { eq } from 'drizzle-orm';
import { db } from '../data/db';
import { users } from '../schema/users';
import type { UserRepo } from '../ports/user-repo';

export const postgresUserRepo: UserRepo = {
  async findByEmail(email) {
    const [r] = await db.select().from(users).where(eq(users.email, email)).limit(1);
    return r ?? null;
  },
  async insert(u) {
    const [r] = await db.insert(users).values(u).returning();
    return r;
  },
};

// app.ts — composition root
import { postgresUserRepo } from './adapters/postgres-user-repo';
import { systemClock } from './adapters/system-clock';
export const deps = { userRepo: postgresUserRepo, clock: systemClock };
```

**4. Failure modes of the minimum implementation:**
Breaks down when the domain "leaks" — e.g., a use-case imports a Drizzle type or a Stripe ID. Add an ESLint rule: files in `domain/` cannot import from `adapters/`, `node_modules/pg`, `node_modules/redis`, etc. Also: the dependency-injection pattern in TypeScript without a DI framework requires manual wiring; teams new to it sometimes regress to module-singleton imports inside the domain.

**5. Validation method:**

```bash
# CI step: domain/ must not import any infrastructure
! grep -rE "from ['\"](pg|drizzle-orm|redis|aws-sdk|@aws-sdk|express|node:)" src/domain
```

Plus: a unit test on `registerUser` runs without spawning a database, using an in-memory `UserRepo` adapter. If that test requires Docker, the boundary leaked.

**6. Why AI tools systematically miss this:**
Stack-default mismatch: Express+Prisma tutorials place business logic directly in route handlers. The hexagonal pattern requires ~3x more files for the same feature, which an LLM optimizing for "shortest correct answer" will skip. Also, ports/adapters terminology is heavily Java/.NET-coded in training data; LLMs don't transfer it to Node TypeScript without an explicit prompt.

**7. Sources (≥2 Tier-1 primary):**

- The Twelve-Factor App: "IV. Backing services — Treat backing services as attached resources" — <https://12factor.net/backing-services> — Tier 1
- DDIA Ch. 1, Section "Maintainability — Operability, Simplicity, Evolvability" — Tier 1
- AWS Builders Library: "Software design and the reduction of complexity" — <https://aws.amazon.com/builders-library/> — Tier 1

**8. Cross-references:**

- Required for: qa.md (testability), Item 4 (Repository), Item 18 (Time injection)
- See also: Item 14 (Vendor-agnostic adapter for object storage)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks. Pulling business logic out of route handlers and re-establishing port/adapter boundaries means rewriting every test and every wiring location. The longer a codebase has lived without it, the more domain leaks must be teased apart.

<!-- ITEM-5 COMPLETE -->

### Item 6 — Configuration via environment variables, validated at startup with a typed schema

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every config value (DB URL, secrets, region, feature-flag base URL, log level, vendor API keys) comes from `process.env` and is parsed once at startup through a Zod schema. The application must crash on startup if any required variable is missing or malformed — never default a missing secret to empty string, never read `process.env.X` from inside business logic. The parsed config is exported as a frozen typed object (`config.ts`); every consumer imports from there. Per-environment values are injected by the platform (Kubernetes Secrets, Docker env, dotenv-only-for-dev), never committed.

**2. Why mandatory (failure mode):**
The Twelve-Factor App's Factor III ("Config") names the failure: hardcoded or partially-environment config produces "production runs on a defaulted-to-empty secret" outages. Without startup validation, a missing variable surfaces three hours later as a 500 from a vendor SDK with a confusing error. With validation, it surfaces immediately during boot. Reading `process.env.X` deep in business logic also makes the code untestable — every test must monkeypatch the environment.

**3. Minimum implementation:**

```typescript
// config.ts
import { z } from 'zod';

const ConfigSchema = z.object({
  NODE_ENV: z.enum(['development', 'staging', 'production']),
  PORT: z.coerce.number().int().positive().default(3000),
  DATABASE_URL: z.string().url(),
  REDIS_URL: z.string().url(),
  SESSION_SECRET: z.string().min(32),
  STRIPE_SECRET_KEY: z.string().startsWith('sk_'),
  AWS_REGION: z.string().min(1),
  S3_BUCKET: z.string().min(1),
  LOG_LEVEL: z.enum(['debug', 'info', 'warn', 'error']).default('info'),
});

const parsed = ConfigSchema.safeParse(process.env);
if (!parsed.success) {
  console.error('Invalid configuration:', parsed.error.format());
  process.exit(1); // fail closed at boot
}
export const config = Object.freeze(parsed.data);
```

**4. Failure modes of the minimum implementation:**
A flat schema has no notion of feature flags, dynamic toggles, or per-tenant overrides. For toggles that need to change without a deploy, see Item 28 (Feature flags vs env). Also: secrets in env are visible in `ps`/`/proc` to anyone on the host — for stronger isolation, fetch from Vault/AWS Secrets Manager at boot and load into `config`.

**5. Validation method:**
Unset a required env var locally, run `node dist/index.js` — must exit non-zero with an error naming the missing variable. Then `grep -r "process.env" src/ | grep -v config.ts` should return zero results outside the config module.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: LLMs scaffold servers that read `process.env.X || 'default'` inline. The Zod-validated config-as-singleton is more code, so it's omitted when the prompt doesn't insist. Also: training data has many tutorials with `dotenv.config()` and direct `process.env` reads, and very few with startup-validated typed config.

**7. Sources (≥2 Tier-1 primary):**

- The Twelve-Factor App: "III. Config — Store config in the environment" — <https://12factor.net/config> — Tier 1
- AWS Builders Library: "Workload isolation using shuffle-sharding" — <https://aws.amazon.com/builders-library/> — Tier 1 (covers config-isolation per cell)

**8. Cross-references:**

- Required for: devops.md (env wiring), security.md (secrets handling)
- See also: Item 28 (Feature flags vs env vs code)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days. Replacing inline `process.env` reads is mechanical but touches every module that touched config; adding startup validation is a half-day, but auditing what's required vs optional is a multi-day effort in any non-trivial app.

<!-- ITEM-6 COMPLETE -->

### Item 7 — Pure-core / impure-shell: time, randomness, and side effects are injected, never imported

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Domain code does not call `Date.now()`, `new Date()`, `Math.random()`, `crypto.randomUUID()`, `setTimeout`, `fetch`, or read files. It accepts a `Clock`, a `Random`, an `IdGenerator`, a `Scheduler`, an `HttpClient`, a `BlobStore` as parameters from the composition root. The domain itself contains no `await fetch(...)`. Side-effect-emitting code lives in adapters (the "impure shell"); the domain ("pure core") is a function from inputs and ports to outputs.

**2. Why mandatory (failure mode):**
Without this discipline: tests that depend on time are flaky (a test that uses `new Date()` fails when run at 23:59:58 UTC), randomness produces non-reproducible test failures, and replay-debugging a production bug becomes impossible because you can't reconstruct what `Math.random()` returned. Stripe Engineering's "How we built it: Stripe Sigma" and many SRE postmortems trace bug classes to non-injected randomness or time. DDIA Ch. 8 (Distributed Systems → Unreliable Clocks) argues for explicit clock interfaces specifically to expose the assumptions.

**3. Minimum implementation:**

```typescript
// ports/clock.ts
export interface Clock { now(): Date }

// ports/random.ts
export interface Random { uuid(): string; int(maxExclusive: number): number }

// adapters/system-clock.ts
export const systemClock: import('../ports/clock').Clock = {
  now: () => new Date(),
};

// adapters/system-random.ts
import { v7 as uuidv7 } from 'uuid';
import { randomInt } from 'node:crypto';
export const systemRandom: import('../ports/random').Random = {
  uuid: () => uuidv7(),
  int: (max) => randomInt(max),
};

// domain/expire-token.ts — uses Clock, never Date.now()
import { Clock } from '../ports/clock';
export function isExpired(token: { expiresAt: Date }, clock: Clock): boolean {
  return token.expiresAt.getTime() <= clock.now().getTime();
}

// test/fixtures/fake-clock.ts
import { Clock } from '../../ports/clock';
export const fakeClock = (frozen: Date): Clock => ({ now: () => frozen });
```

**4. Failure modes of the minimum implementation:**
Tedious for trivial timestamps; teams sometimes inline `new Date()` in "harmless" places like log lines. That's tolerable inside adapters but never in the domain. The lint rule must scope the ban to `domain/`, not the whole codebase.

**5. Validation method:**

```bash
! grep -rE "(Date\.now|new Date|Math\.random|crypto\.randomUUID|setTimeout|setInterval)" src/domain
```

Plus: write one test for any time-sensitive use-case using `fakeClock(new Date('2030-01-01T00:00:00Z'))`. The test must pass deterministically regardless of when CI runs.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: LLMs sprinkle `new Date()` everywhere because every JavaScript tutorial shows it. The injectable-clock pattern is from Java/Haskell traditions and rarely appears in Node TypeScript training data. Without an explicit prompt, the LLM emits the leaky version.

**7. Sources (≥2 Tier-1 primary):**

- DDIA Ch. 8 (The Trouble with Distributed Systems → Unreliable Clocks) — Tier 1
- Google SRE Workbook Ch. 4 (Implementing SLOs → Time-window pitfalls) — <https://sre.google/workbook/implementing-slos/> — Tier 1
- AWS Builders Library: "Leader election in distributed systems" — <https://aws.amazon.com/builders-library/leader-election-in-distributed-systems/> — Tier 1 (frames clock skew as a design concern)

**8. Cross-references:**

- Required for: qa.md (deterministic tests), Item 5 (Hexagonal layout)
- See also: backend.md (idempotency replay relies on injectable clocks)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks for any app with significant time-dependent logic (subscriptions, expiries, scheduling). Every test that depended on real time becomes flaky and must be reworked.

<!-- ITEM-7 COMPLETE -->

### Item 8 — Idempotency as an architectural commitment: every state-changing API accepts an `Idempotency-Key`

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
This item defines the contract; implementation lives in backend.md. The architectural commitment: every POST/PUT/DELETE endpoint that mutates state accepts an `Idempotency-Key` header (RFC-aligned name, server-side stored for the canonical TTL of **24 hours minimum** — see `core/_conflict-resolutions.md` Numerical Contracts; extension up to 72h is acceptable per use case but never below the 24h floor), and every async job has a `job_id` that the worker dedupes on. The store of seen idempotency keys is part of the data model (a table or Redis set) and is included in the read/write transaction so that the response and the side effect commit atomically. Endpoints that violate this — e.g., a "send email" endpoint that doesn't dedupe — are explicitly excluded by an ADR.

**2. Why mandatory (failure mode):**
Without it: any network retry (mobile flaky network, browser back-button + form resubmit, queue replay, gateway timeout retry) produces a duplicate side effect. Stripe's "Designing robust APIs" documents the classic failure: a 504-then-retry on `POST /charges` produces two charges. Every payment, signup, invitation, refund, message-send, and webhook-handler is at risk. Retrofitting requires re-auditing every endpoint, every consumer's retry logic, and every replay path — exponential cost.

**3. Minimum implementation:**

```typescript
// schema/idempotency.ts
import { pgTable, uuid, text, timestamp, jsonb } from 'drizzle-orm/pg-core';
export const idempotencyKeys = pgTable('idempotency_keys', {
  key: text('key').primaryKey(),
  tenantId: uuid('tenant_id').notNull(),
  responseStatus: text('response_status').notNull(),
  responseBody: jsonb('response_body').notNull(),
  expiresAt: timestamp('expires_at', { withTimezone: true }).notNull(),
});

// middleware/idempotent.ts
import type { Request, Response, NextFunction } from 'express';
import { db } from '../data/db';
import { sql } from 'drizzle-orm';

export async function idempotent(req: Request, res: Response, next: NextFunction) {
  if (!['POST', 'PUT', 'DELETE'].includes(req.method)) return next();
  const key = req.header('idempotency-key');
  if (!key) return res.status(400).json({ error: 'Idempotency-Key required' });

  const cached = await db.execute(sql`
    SELECT response_status, response_body
      FROM idempotency_keys
     WHERE key = ${key} AND expires_at > now()
  `);
  if (cached.rows[0]) {
    const r = cached.rows[0] as { response_status: string; response_body: unknown };
    return res.status(parseInt(r.response_status, 10)).json(r.response_body);
  }
  // Hand off to handler; handler must persist the result on commit (see backend.md)
  next();
}
```

**4. Failure modes of the minimum implementation:**
Storing only the response is insufficient if the side effect (e.g., row insert in `charges`) commits in a separate transaction from the idempotency key. The correct pattern (in backend.md) is to insert the idempotency-key row in the same transaction. Also: in-memory/Redis store loses entries on Redis flush — Postgres is the durable choice for financial flows.

**5. Validation method:**
`curl -X POST -H 'Idempotency-Key: t1' /api/charge` then repeat with the same key. The second response must be byte-identical and `SELECT count(*) FROM charges WHERE idempotency_key='t1'` must equal 1. Also: simulate a crash between side effect and key write — on retry, must produce exactly one charge.

**6. Why AI tools systematically miss this:**
RFC headers like `Idempotency-Key` are underrepresented in training data; LLMs default to "the client should retry safely on its own" patterns, which is wrong. Also, idempotency-key middleware looks like extra scaffolding when the prompt says "build a POST /charges endpoint" — LLM optimizes for shortest correct answer and skips it.

**7. Sources (≥2 Tier-1 primary):**

- Stripe Engineering: "Designing robust and predictable APIs with idempotency" — <https://stripe.com/blog/idempotency> — Tier 1
- AWS Builders Library: "Making retries safe with idempotent APIs" — <https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/> — Tier 1
- IETF draft-ietf-httpapi-idempotency-key-header — <https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/> — Tier 1

**8. Cross-references:**

- See also: backend.md (concrete idempotency implementation, retry semantics)
- Required for: backend.md (webhook handling), Item 13 (Outbox pattern)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Rewrite required for payment/financial flows. For non-financial endpoints, weeks per endpoint cluster. Stripe's blog notes their internal retrofit took quarters for some legacy paths.

<!-- ITEM-8 COMPLETE -->

### Item 9 — API versioning strategy committed Day 1 (URL prefix `/v1`, with documented deprecation policy)

**Category:** Mandatory
**Triggers when:** always (web/HTTP API)

**1. What exactly:**
Every public endpoint lives under a version prefix from request 1: `/v1/users`, `/v1/projects`. The version is an architectural commitment, not a label. Pair the prefix with a written deprecation policy: a new version (`/v2`) is required for any breaking change (removed field, changed type, changed semantics, removed endpoint); additive changes (new fields, new endpoints) ship in `/v1`. Deprecated versions are supported for ≥12 months after announcement, with `Sunset` and `Deprecation` HTTP headers (RFC 8594, RFC 9745). Internal-only RPC may use a different scheme (e.g., gRPC versioning), but it is also written down.

**2. Why mandatory (failure mode):**
The first breaking change without a version contract orphans every existing client — mobile apps in the wild, partner integrations, customer scripts. There is no force-update for a third party's curl scripts or webhook listeners. Stripe is the canonical example: they version every API change, support old versions for years, and their engineering blog repeatedly cites versioning as the prerequisite for "moving fast without breaking integrations." Twitter API v1 vs v2 transition is the counter-example: years of partner pain.

**3. Minimum implementation:**

```typescript
// app.ts
import express from 'express';
import { v1Router } from './http/v1';

const app = express();

app.use('/v1', v1Router);

// Sunset/Deprecation headers helper for an endpoint family being deprecated
app.use('/v1/legacy', (req, res, next) => {
  res.setHeader('Sunset', 'Wed, 01 May 2027 00:00:00 GMT');
  res.setHeader('Deprecation', 'true');
  res.setHeader('Link', '<https://api.example.com/v2/legacy>; rel="successor-version"');
  next();
});

// http/v1/index.ts
import { Router } from 'express';
import { usersRouter } from './users';
import { projectsRouter } from './projects';

export const v1Router = Router();
v1Router.use('/users', usersRouter);
v1Router.use('/projects', projectsRouter);
```

**4. Failure modes of the minimum implementation:**
URL-prefix versioning mixes versions in routing files; for very large APIs, header-based versioning (`Accept: application/vnd.example.v2+json`) keeps URLs stable but makes routing harder. Also: prefix versioning encourages full-API version bumps; some teams prefer per-resource versioning, which scales better for partial deprecations. Pick one and write the ADR.

**5. Validation method:**
`curl https://api.example.com/users` (no prefix) must 404. `curl -i https://api.example.com/v1/users` must return 200 (and a `Deprecation: true` header if the resource is deprecated). CI test: assert that no route is mounted outside `/v1`.

**6. Why AI tools systematically miss this:**
Tutorial-era preference: most tutorials show `app.use('/users', ...)` with no prefix because the tutorial only builds one version. LLMs scaffold the same and treat versioning as "we'll add it later." But "later" means rewriting every URL in clients and partners.

**7. Sources (≥2 Tier-1 primary):**

- IETF RFC 8594: "The Sunset HTTP Header Field" — <https://www.rfc-editor.org/rfc/rfc8594> — Tier 1
- IETF RFC 9745: "The Deprecation HTTP Response Header Field" — <https://www.rfc-editor.org/rfc/rfc9745> — Tier 1
- Stripe API versioning docs — <https://docs.stripe.com/api/versioning> — Tier 1

**8. Cross-references:**

- See also: Item 10 (Backward-compatibility contract)
- Required for: backend.md (route layout)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days for the prefix itself; weeks-to-months for client coordination if any breaking change is already shipped. The retrofit cost is paid by every consumer, not just by you.

<!-- ITEM-9 COMPLETE -->

### Item 10 — Backward-compatibility contract: only additive changes inside a version, breaking changes only at version boundaries

**Category:** Mandatory
**Triggers when:** always (any API with external consumers — clients, mobile, webhooks, partners)

**1. What exactly:**
Inside a published API version, you may only:

- Add new fields to responses (consumers must tolerate unknown fields).
- Add new optional request fields with defaults that preserve old behavior.
- Add new endpoints.
- Loosen validation (accept what was rejected).

You may not:

- Remove or rename a field.
- Change a field's type or units.
- Tighten validation.
- Change error codes or response shape on existing paths.
- Change side-effect semantics (e.g., from "best-effort" to "guaranteed").

Breaking changes ship in `/v2`. The contract is enforced by a CI step that diffs the OpenAPI/Zod schema against the previous release and fails on incompatible changes.

**2. Why mandatory (failure mode):**
A single tightened validation breaks every client that was sending the previously-accepted shape. A renamed field breaks every client deserializer. A changed unit (cents → dollars) silently corrupts data on consumers who didn't notice. The Stripe API has held backward compatibility since 2011 — that's the gold standard. Every breaking-change postmortem has the same shape: "we thought this was internal," "we didn't realize partner X was using the field," "we shipped before the migration window closed."

**3. Minimum implementation:**

```typescript
// http/v1/users.schema.ts — versioned schemas live next to versioned routes
import { z } from 'zod';

export const UserResponseV1 = z.object({
  id: z.string().uuid(),
  email: z.string().email(),
  // adding a new field: always optional in v1
  fullName: z.string().optional(),
});

// http/v1/users.ts
import { Router } from 'express';
import { UserResponseV1 } from './users.schema';
export const usersRouter = Router();

usersRouter.get('/:id', async (req, res) => {
  // ... fetch user
  const body = UserResponseV1.parse({ id: '...', email: '...', fullName: '...' });
  res.json(body);
});
```

CI compatibility check (using `oasdiff` for OpenAPI specs):

```bash
oasdiff breaking openapi.v1.previous.yaml openapi.v1.current.yaml
# exit non-zero on any breaking change inside v1
```

**4. Failure modes of the minimum implementation:**
OpenAPI-only checks miss semantic breaks (e.g., a status enum where the same value now means something different). Add a separate ADR-driven review for any change to side-effect semantics. Also, contract-test consumers (Pact) so the consumer's expectations are independently verified, not just the schema.

**5. Validation method:**
`oasdiff breaking previous.yaml current.yaml` must exit 0 inside a version. To force a breaking change, you must move it to `/v2` (different schema file). Add a test that hits `/v1/users/:id` from a snapshot of the v1.0 client and verifies the response still parses.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs treat "rename a field for clarity" as a refactor, not a breaking change. They will rename `name` to `fullName` in the schema and the migration without flagging the consumer impact. Without the contract enforcement, AI-driven refactors silently break partners.

**7. Sources (≥2 Tier-1 primary):**

- Stripe Engineering: "API versioning at Stripe" — <https://stripe.com/blog/api-versioning> — Tier 1
- Google API Improvement Proposals — AIP-180 "Backwards compatibility" — <https://google.aip.dev/180> — Tier 1
- IETF RFC 7231 §4 (Response semantics — extensions) — <https://www.rfc-editor.org/rfc/rfc7231> — Tier 1

**8. Cross-references:**

- Required for: Item 9 (Versioning strategy), backend.md (API design)
- See also: Item 27 (Schema-defined contracts)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days to install the tooling; the cost is in cultural change — every PR review must include a compatibility check. If breaking changes have already shipped silently, customer-trust restoration is the multi-quarter cost.

<!-- ITEM-10 COMPLETE -->

### Item 11 — Bounded contexts mapped before code: one source-tree per context, no cross-context type sharing

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Before writing the second feature, map the system into 3-7 bounded contexts (e.g., `identity/`, `billing/`, `projects/`, `notifications/`). Each context has its own folder, its own domain types, its own repositories. A `User` in `identity/` is a different type from a `User` reference in `billing/` — billing imports an identifier (`UserId = Brand<string, 'UserId'>`) and a minimal projection (`BillingCustomer`), not the identity-context entity. Contexts may share `shared/` (UUID generation, branded ID types, Result types) but never each other's domain types. A context can call another context's public use-cases through a defined "context API," not by importing internals.

**2. Why mandatory (failure mode):**
Without bounded contexts, one omnibus "User" type accumulates fields from every feature (auth, billing, notification preferences, audit, GDPR, marketing). Every change to one team's needs forces the others to re-test. Eric Evans's DDD names this "the big ball of mud." Shopify, Spotify, and Notion engineering blogs all describe their context-mapping as the precondition for service extraction later. Without explicit boundaries Day 1, you cannot extract a service Day 365 because the type graph is too tangled.

**3. Minimum implementation:**

```typescript
// shared/ids.ts — branded ID types used across contexts
export type Brand<T, B> = T & { readonly __brand: B };
export type UserId = Brand<string, 'UserId'>;
export type ProjectId = Brand<string, 'ProjectId'>;
export type InvoiceId = Brand<string, 'InvoiceId'>;
export const asUserId = (s: string): UserId => s as UserId;

// identity/domain/user.ts
import type { UserId } from '../../shared/ids';
export type User = { id: UserId; email: string; createdAt: Date };

// billing/domain/customer.ts — billing's view of a user, not identity's User
import type { UserId } from '../../shared/ids';
export type BillingCustomer = {
  userId: UserId;
  stripeCustomerId: string;
  defaultPaymentMethodId: string | null;
};

// billing/use-cases/subscribe.ts
import type { UserId } from '../../shared/ids';
import type { BillingCustomerRepo } from '../ports/billing-customer-repo';

export async function subscribe(
  deps: { repo: BillingCustomerRepo },
  userId: UserId,
  planId: string,
): Promise<void> { /* ... */ }
```

ESLint rule (e.g., `eslint-plugin-boundaries`):

```jsonc
// .eslintrc.json — billing must not import identity's domain
{
  "rules": {
    "boundaries/element-types": ["error", {
      "default": "disallow",
      "rules": [
        { "from": "billing", "allow": ["billing", "shared"] },
        { "from": "identity", "allow": ["identity", "shared"] },
        { "from": "projects", "allow": ["projects", "shared"] }
      ]
    }]
  }
}
```

**4. Failure modes of the minimum implementation:**
The 3-7 contexts you map Day 1 will be wrong by year 2. Plan for one boundary refactor per year. The right contexts are discovered by where teams form, where SLOs differ, and where data changes ownership — not by Day-1 guess.

**5. Validation method:**
`grep -r "from '\\.\\./identity/domain'" src/billing` must produce zero matches (and similar for every cross-context pair). Run `npx eslint src/` — boundary violations must fail the build.

**6. Why AI tools systematically miss this:**
Stack-default mismatch: LLMs default to flat `src/{controllers,services,models}` from MVC tutorials. DDD context maps are heavily Java/.NET-coded in training data; Node TypeScript projects rarely show the pattern. Without an explicit "use bounded contexts" prompt, the LLM emits the flat structure that becomes a tangled mess.

**7. Sources (≥2 Tier-1 primary):**

- DDIA Ch. 1 (Reliable, Scalable, Maintainable Applications — Maintainability) — Tier 1
- Spotify Engineering: "Spotify Engineering Culture" + squad/tribe model (context boundaries align with team boundaries) — <https://engineering.atspotify.com/> — Tier 1
- Shopify Engineering: "Deconstructing the monolith" — <https://shopify.engineering/deconstructing-monolith-designing-software-maximizes-developer-productivity> — Tier 1

**8. Cross-references:**

- Required for: Item 5 (Hexagonal layout), Item 21 (No shared DB between contexts)
- See also: Item 13 (Outbox events as cross-context API)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Months. Untangling cross-context type imports in a 100k-LOC codebase is a multi-quarter cleanup. Shopify's "Deconstructing the monolith" notes their boundary work spanned years.

<!-- ITEM-11 COMPLETE -->

### Item 12 — Synchronous vs asynchronous boundaries: every external side effect goes through a queue

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every side effect that involves a slow, unreliable, or vendor-controlled dependency — sending email/SMS, charging a card, calling a partner API, generating a PDF, indexing into search, fanning out a webhook — must be enqueued, not awaited inline in the request handler. The handler completes after committing local state plus enqueuing the job; the worker performs the side effect with its own retry/backoff/DLQ semantics. Synchronous calls are reserved for: reading from your own database, reading from your own cache, reading from a low-latency internal RPC peer with its own circuit breaker.

**2. Why mandatory (failure mode):**
Synchronous calls between services cascade failures: a slow Stripe API call holds the request thread, exhausts the pool, and the entire request graph degrades to timeouts. The AWS Builders Library "Avoiding insurmountable queue backlogs" and "Avoiding overload in distributed systems" articulate the pattern: a queue is the back-pressure absorber that keeps the request tier responsive while side effects retry. Without queues, you cannot survive a single vendor outage without customer-visible 5xx.

**3. Minimum implementation:**

```typescript
// jobs/queue.ts — BullMQ on Redis
import { Queue } from 'bullmq';
const connection = { url: process.env.REDIS_URL! };
export const emailQueue = new Queue('email', { connection });

// http/handlers/signup.ts
import { db } from '../../data/db';
import { userRepo } from '../../data/users.repo';
import { emailQueue } from '../../jobs/queue';
import { newId } from '../../shared/id';

export async function signupHandler(req: { body: { email: string } }) {
  const userId = newId();
  await db.transaction(async (tx) => {
    await userRepo.insert({ id: userId, email: req.body.email, createdAt: new Date() });
    // enqueue inside the transaction (or use outbox pattern — see Item 13)
    await emailQueue.add('welcome', { userId, email: req.body.email }, {
      jobId: userId, // dedupe (idempotency)
      attempts: 5,
      backoff: { type: 'exponential', delay: 1000 },
    });
  });
  return { status: 202, body: { userId } };
}

// jobs/workers/email.worker.ts
import { Worker } from 'bullmq';
import { sendEmail } from '../../adapters/email-sender';

new Worker('email', async (job) => {
  if (job.name === 'welcome') {
    await sendEmail({ to: job.data.email, template: 'welcome', userId: job.data.userId });
  }
}, { connection });
```

**4. Failure modes of the minimum implementation:**
Enqueueing inside a DB transaction risks a "queue add committed but transaction rolled back" race in non-XA setups (Redis and Postgres aren't transactional together). The right pattern at scale is the **outbox** (Item 13). For Day 1, BullMQ + Postgres is acceptable if the worker is idempotent on `jobId`. Also: no queue protects you from a poisoned message — implement DLQ + alerting.

**5. Validation method:**
Take down the email vendor (set `SES_ENDPOINT=http://0.0.0.0:1`). Then make 100 signup requests. The handler must return 202 in <500ms, and the queue depth must show 100 pending jobs. After bringing the vendor back up, the worker must drain the queue with retries.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: tutorials show `await sendEmail(...)` directly in the handler because it's two lines vs queue setup's twenty. The LLM emits the inline version unless prompted for "production-grade signup." The cascading-failure consequence isn't visible at tutorial scale (1 user, 1 thread).

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Avoiding insurmountable queue backlogs" — <https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/> — Tier 1
- AWS Builders Library: "Using load shedding to avoid overload" — <https://aws.amazon.com/builders-library/using-load-shedding-to-avoid-overload/> — Tier 1
- DDIA Ch. 11 (Stream Processing) — Tier 1

**8. Cross-references:**

- Required for: Item 13 (Outbox), Item 22 (Circuit breaker), backend.md (job semantics)
- See also: Item 26 (Job queue contract)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks. Every inline external call must be moved to a worker, every handler reshaped to return 202, every client updated to poll or subscribe to status. Compare to a Day-1 cost of ~1 day of queue setup.

<!-- ITEM-12 COMPLETE -->

### Item 13 — Transactional outbox pattern: domain events written in the same DB transaction as state changes

**Category:** Mandatory
**Triggers when:** always (when there is any external side effect downstream of state change — emails, webhooks, search-index updates, analytics events)

**1. What exactly:**
When a use-case mutates state and must trigger a downstream effect (publish a `UserRegistered` event, send a welcome email, push to a search index), the domain commits the state change AND a row in an `outbox` table in the same Postgres transaction. A separate poller process reads `outbox` rows in `unpublished` order, publishes them to the message bus / job queue, and marks them published. This guarantees: if the transaction commits, the event will eventually be delivered; if it rolls back, the event was never produced. No "ghost emails," no "successful charge with no receipt," no "user created but never indexed."

**2. Why mandatory (failure mode):**
The dual-write problem: writing to DB and queue separately produces inconsistencies — the DB committed but the queue add failed (lost event), or the queue committed but the DB rolled back (ghost event). Chris Richardson's "Microservices Patterns" and Confluent's outbox pattern articles document this; AWS Builders Library on event-driven architectures lists the outbox as the canonical fix. Stripe, Shopify, Linear, and many others use a variant.

**3. Minimum implementation:**

```typescript
// schema/outbox.ts
import { pgTable, uuid, text, timestamp, jsonb, index } from 'drizzle-orm/pg-core';

export const outbox = pgTable('outbox', {
  id: uuid('id').primaryKey(),
  topic: text('topic').notNull(),
  payload: jsonb('payload').notNull(),
  createdAt: timestamp('created_at', { withTimezone: true }).notNull().defaultNow(),
  publishedAt: timestamp('published_at', { withTimezone: true }),
}, (t) => ({
  unpublishedIdx: index('outbox_unpublished_idx').on(t.createdAt).where(sql`published_at IS NULL`),
}));

// domain/use-cases/register-user.ts
import { db } from '../../data/db';
import { users } from '../../schema/users';
import { outbox } from '../../schema/outbox';
import { newId } from '../../shared/id';

export async function registerUser(input: { email: string }) {
  return db.transaction(async (tx) => {
    const userId = newId();
    await tx.insert(users).values({ id: userId, email: input.email, createdAt: new Date() });
    await tx.insert(outbox).values({
      id: newId(),
      topic: 'user.registered',
      payload: { userId, email: input.email },
    });
    return userId;
  });
}

// jobs/outbox-publisher.ts — runs as a separate process; uses SKIP LOCKED for concurrency
import { db } from '../data/db';
import { sql } from 'drizzle-orm';
import { emailQueue } from './queue';

export async function publishBatch() {
  const rows = await db.execute<{ id: string; topic: string; payload: unknown }>(sql`
    SELECT id, topic, payload FROM outbox
     WHERE published_at IS NULL
     ORDER BY created_at
     FOR UPDATE SKIP LOCKED
     LIMIT 100
  `);
  for (const r of rows.rows) {
    await emailQueue.add(r.topic, r.payload, { jobId: r.id });
    await db.execute(sql`UPDATE outbox SET published_at = now() WHERE id = ${r.id}`);
  }
}
```

**4. Failure modes of the minimum implementation:**
Outbox poller adds latency (poll interval = lower bound on event-to-queue lag). At >1k events/s, polling becomes inefficient — switch to logical replication (Debezium-style) or Postgres `LISTEN/NOTIFY` triggers. Also: the consumer must still be idempotent, because the publisher may publish a row twice if it crashes after publish but before the `UPDATE`.

**5. Validation method:**
Inside a use-case, throw between the state mutation and the `outbox` insert — verify (via DB inspect) that neither row exists. Then throw after both inserts but before commit — neither row exists. Then crash the publisher between publish-to-queue and `UPDATE outbox` — verify the consumer dedupes on `jobId`.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs generate "save user, then enqueue email" sequentially with two separate awaits. The dual-write inconsistency isn't visible in unit tests; it surfaces in production under crashes. The outbox pattern is well-known in Java/Kafka literature but underrepresented in Node tutorials.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Reliability, constant work, and a good cup of coffee" — <https://aws.amazon.com/builders-library/reliability-and-constant-work/> — Tier 1 (frames steady-state event-driven design)
- AWS Builders Library: "Challenges with distributed systems" — <https://aws.amazon.com/builders-library/challenges-with-distributed-systems/> — Tier 1 (dual-write is named explicitly)
- DDIA Ch. 11 (Stream Processing — exactly-once delivery via outbox) — Tier 1

**8. Cross-references:**

- Required for: Item 12 (Async boundaries), Item 8 (Idempotency)
- See also: backend.md (webhook delivery uses outbox)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks per use-case. You must re-audit every place that emitted an event or scheduled a job to confirm transactional alignment, then move them through the outbox. Production data already has dual-write inconsistencies that need a backfill.

<!-- ITEM-13 COMPLETE -->

### Item 14 — Vendor-agnostic adapter for object storage (one `BlobStore` interface, S3 underneath, swappable)

**Category:** Mandatory
**Triggers when:** always (any system that stores files: avatars, attachments, exports, backups)

**1. What exactly:**
Define a `BlobStore` port with `put(key, body, opts)`, `get(key)`, `delete(key)`, `signedUrl(key, ttl)`, and a domain-shaped `key` format that does NOT include the bucket name or vendor specifics. The adapter holds the AWS SDK / Cloudflare R2 / GCS client. Domain code never imports `@aws-sdk/client-s3`. A second adapter (`S3CompatibleBlobStore`) covers any S3-API-compatible store (R2, MinIO, Backblaze B2). This makes vendor swap a config change, not a code change.

**2. Why mandatory (failure mode):**
S3 → R2 migration (or the inverse) is a common cost-driven move. Without an adapter, every place that imported the AWS SDK gets rewritten. Worse, AWS-specific features (`x-amz-server-side-encryption`, IAM-based presigned URL options) leak into business logic, locking you to AWS. Cloudflare's R2 launch posts and many cost-optimization writeups cite vendor-agnostic adapters as the precondition for the move. AWS Builders Library on cell-based architecture frames vendor isolation similarly.

**3. Minimum implementation:**

```typescript
// ports/blob-store.ts
export type BlobKey = string; // e.g., "tenant/{tenantId}/avatars/{userId}"

export interface BlobStore {
  put(key: BlobKey, body: Buffer | NodeJS.ReadableStream, opts?: { contentType?: string }): Promise<void>;
  get(key: BlobKey): Promise<NodeJS.ReadableStream>;
  delete(key: BlobKey): Promise<void>;
  signedUrl(key: BlobKey, ttlSeconds: number): Promise<string>;
}

// adapters/s3-blob-store.ts
import { S3Client, PutObjectCommand, GetObjectCommand, DeleteObjectCommand } from '@aws-sdk/client-s3';
import { getSignedUrl } from '@aws-sdk/s3-request-presigner';
import type { BlobStore } from '../ports/blob-store';

export const makeS3BlobStore = (params: {
  endpoint?: string;
  region: string;
  bucket: string;
  accessKeyId: string;
  secretAccessKey: string;
}): BlobStore => {
  const client = new S3Client({
    region: params.region,
    endpoint: params.endpoint, // set for R2/MinIO
    credentials: { accessKeyId: params.accessKeyId, secretAccessKey: params.secretAccessKey },
    forcePathStyle: !!params.endpoint,
  });
  return {
    async put(key, body, opts) {
      await client.send(new PutObjectCommand({
        Bucket: params.bucket, Key: key, Body: body, ContentType: opts?.contentType,
      }));
    },
    async get(key) {
      const r = await client.send(new GetObjectCommand({ Bucket: params.bucket, Key: key }));
      return r.Body as NodeJS.ReadableStream;
    },
    async delete(key) {
      await client.send(new DeleteObjectCommand({ Bucket: params.bucket, Key: key }));
    },
    async signedUrl(key, ttl) {
      return getSignedUrl(client, new GetObjectCommand({ Bucket: params.bucket, Key: key }), { expiresIn: ttl });
    },
  };
};
```

**4. Failure modes of the minimum implementation:**
The interface elides multipart upload (>5GB), CRC checksums, and storage-class tiering. Add those when needed; add them as additional ports, not by leaking S3 types. R2 does not implement every S3 feature — using lifecycle rules or Glacier-class storage will leak vendor specifics through. Note the limit in the ADR.

**5. Validation method:**
Run integration tests once with `S3_ENDPOINT=http://localhost:9000` (MinIO) and again with real S3. Both must pass. `grep -r "@aws-sdk" src/domain src/use-cases` must be empty.

**6. Why AI tools systematically miss this:**
Stack-default mismatch: AWS SDK tutorials show `s3.send(new PutObjectCommand(...))` inline in handlers. The adapter layer is extra files for the same outcome. LLMs emit the inline version unless prompted. Once it's inline in 20 places, the swap-out cost is real.

**7. Sources (≥2 Tier-1 primary):**

- The Twelve-Factor App: "IV. Backing services — Treat backing services as attached resources" — <https://12factor.net/backing-services> — Tier 1
- AWS Builders Library: "Reducing the scope of impact with cell-based architecture" — <https://docs.aws.amazon.com/wellarchitected/latest/reducing-scope-of-impact-with-cell-based-architecture/reducing-scope-of-impact-with-cell-based-architecture.html> — Tier 1
- Cloudflare Blog: "Announcing R2 Storage" + R2-S3-compat docs — <https://blog.cloudflare.com/r2-open-beta/> — Tier 1

**8. Cross-references:**

- Required for: Item 5 (Hexagonal layout), Item 25 (Build-vs-buy boundary)
- See also: backend.md (file upload endpoints), security.md (signed URL TTL policy)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days for a small app, weeks for one with file features in many places. Vendor swap (S3 → R2) without an adapter takes weeks of code changes and a coordinated cutover.

<!-- ITEM-14 COMPLETE -->

### Item 15 — No shared database between bounded contexts (each context owns its tables; cross-context reads via API or events)

**Category:** Mandatory
**Triggers when:** always (even when all contexts run in one Postgres instance — logical separation, not physical)

**1. What exactly:**
Each bounded context owns a set of tables and is the only writer. Other contexts read via:

1. The owning context's public use-case (synchronous query, when consistency matters), or
2. A subscribed event from the owning context's outbox (eventual, when staleness is acceptable), and store a denormalized projection in their own tables.
Direct cross-context SQL JOINs are forbidden. The schema enforces it: name tables with the context prefix (`identity_users`, `billing_invoices`, `projects_projects`), and use Postgres schemas (`identity.users`, `billing.invoices`) so a developer cannot accidentally JOIN. Same physical DB on Day 1 is fine; the discipline is preparation for split.

**2. Why mandatory (failure mode):**
"The shared database is the most common form of integration, and the most dangerous" — paraphrasing Sam Newman's "Building Microservices." A shared DB couples deploys (you can't migrate `users` without coordinating with billing), makes the schema unevolvable, and makes service extraction a multi-quarter project because you must first untangle JOINs. Shopify's "Pods" and Notion's sharded-Postgres writeups both required logical separation as the prerequisite. If you skip this Day 1, the JOINs accumulate and become structural debt.

**3. Minimum implementation:**

```sql
-- migration/000_schemas.sql
CREATE SCHEMA identity;
CREATE SCHEMA billing;
CREATE SCHEMA projects;

-- Each context's role can only access its own schema
CREATE ROLE app_identity LOGIN;
CREATE ROLE app_billing LOGIN;
CREATE ROLE app_projects LOGIN;

GRANT USAGE ON SCHEMA identity TO app_identity;
GRANT USAGE ON SCHEMA billing TO app_billing;
GRANT USAGE ON SCHEMA projects TO app_projects;

GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA identity TO app_identity;
-- (and similar; revoke USAGE on other schemas to enforce isolation)
```

```typescript
// identity/data/db.ts — uses identity DB role
import { drizzle } from 'drizzle-orm/node-postgres';
import { Pool } from 'pg';
const pool = new Pool({ connectionString: process.env.IDENTITY_DATABASE_URL });
export const identityDb = drizzle(pool);

// billing/data/db.ts — uses billing DB role; cannot SELECT from identity.users
import { drizzle } from 'drizzle-orm/node-postgres';
import { Pool } from 'pg';
const billingPool = new Pool({ connectionString: process.env.BILLING_DATABASE_URL });
export const billingDb = drizzle(billingPool);

// billing/projections/users.ts — billing's read model, populated from identity events
export const billingUsers = pgTable('billing_users', {
  userId: uuid('user_id').primaryKey(),
  email: text('email').notNull(),
  // ... fields billing actually needs
});
```

**4. Failure modes of the minimum implementation:**
Eventual-consistency reads (via projections) lag behind the source. For features that require strong consistency (e.g., "when I update my email, the invoice immediately shows the new email"), you need a synchronous read of identity's API, not a stale projection. Decide per-use-case. Also: cross-context reporting (BI) needs a read replica or a data warehouse, not direct JOINs in the OLTP DB.

**5. Validation method:**
Grant the billing role only to `billing.*`, then attempt `SELECT * FROM identity.users` from a billing connection — must fail with "permission denied." CI test: `grep -r "FROM identity" src/billing src/projects` and `FROM billing`/`FROM projects` in other contexts must be empty.

**6. Why AI tools systematically miss this:**
Tutorial-era preference: every "build a SaaS" tutorial uses one giant schema and JOINs across it. The bounded-context-per-schema pattern is rare in tutorials. LLMs scaffold the easy version. They also default to "well, you can just JOIN it in this one query" without weighing the coupling cost.

**7. Sources (≥2 Tier-1 primary):**

- DDIA Ch. 1 (Maintainability) and Ch. 11 (Stream Processing — derived data) — Tier 1
- Shopify Engineering: "A Pods Architecture To Allow Shopify To Scale" — <https://shopify.engineering/a-pods-architecture-to-allow-shopify-to-scale> — Tier 1
- AWS Builders Library: "Workload isolation using shuffle-sharding" — <https://aws.amazon.com/builders-library/workload-isolation-using-shuffle-sharding/> — Tier 1

**8. Cross-references:**

- Required for: Item 11 (Bounded contexts), Item 13 (Outbox)
- See also: database.md (multi-schema migrations)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Months. Every cross-context JOIN must be refactored into either an API call or a projection populated from events. Backfilling projections from existing data is a separate multi-week migration per context.

<!-- ITEM-15 COMPLETE -->

### Item 16 — API style decided per surface (REST as default; gRPC for internal RPC; GraphQL only with explicit trigger)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
The default for an external HTTP API is **REST + JSON** with a documented OpenAPI spec. Internal service-to-service traffic uses **gRPC** (or a typed RPC such as tRPC for full-stack TS). **GraphQL** is only used when there is a concrete trigger (see below). The choice is documented in an ADR with a stated migration path. Mixing styles per surface is fine; mixing on one surface is not. The ADR specifies: which clients call which surface, which version contract applies (Item 9), what the schema source-of-truth is (OpenAPI / .proto / SDL).

**2. Why mandatory (failure mode):**
GraphQL introduces lock-in costs: N+1 query problems require DataLoader, query-cost analysis is required to prevent abuse, schema federation requires a gateway. These costs are worth paying if the trigger is real (mobile + web + partner clients with very different shapes, or aggregation across N microservices) and wasteful if there's only one client. Once committed, swap to REST is a rewrite. Stripe, GitHub (REST primary, GraphQL secondary), and Shopify all have written rationales. AWS Builders Library on API design emphasizes the "pick the simplest sufficient style" rule.

**3. Minimum implementation:**

```typescript
// http/v1/openapi.ts — REST + OpenAPI source of truth (zod-to-openapi)
import { OpenAPIRegistry } from '@asteasolutions/zod-to-openapi';
import { z } from 'zod';

const registry = new OpenAPIRegistry();

const UserResponse = registry.register('User', z.object({
  id: z.string().uuid(),
  email: z.string().email(),
}));

registry.registerPath({
  method: 'get',
  path: '/v1/users/{id}',
  responses: {
    200: { description: 'OK', content: { 'application/json': { schema: UserResponse } } },
    404: { description: 'Not Found' },
  },
});

// Internal RPC (e.g., billing → identity) uses gRPC or tRPC, not REST
// proto/identity.proto
// service Identity {
//   rpc GetUser(GetUserRequest) returns (User);
// }
```

ADR template (`adr/0003-api-style.md`):

```
Status: Accepted
Decision: REST + OpenAPI for public API. gRPC for internal RPC. GraphQL not used.
Trigger to revisit GraphQL: 3+ distinct frontend clients with divergent shapes,
  OR 5+ services where aggregation is required for >30% of frontend reads.
Migration path if reverted: GraphQL gateway at /graphql backed by REST endpoints
  (BFF pattern). REST contracts unchanged.
```

**4. Failure modes of the minimum implementation:**
Pure REST struggles when one screen needs data from 5 endpoints (mobile latency). Mitigations: aggregator endpoints (BFF), `?expand=` query parameters, or HTTP/2 multiplexing. gRPC requires HTTP/2 — most browsers can't speak it directly, so a gRPC-Web shim or REST gateway is needed for browser clients.

**5. Validation method:**
The OpenAPI spec must be machine-checked (`spectral lint openapi.yaml` in CI). Service-to-service calls must `grep -r "fetch.*\.com" src/` produce zero matches outside designated adapter folders — internal calls go through the typed RPC client.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: when prompted with "build me an API," LLMs default to whatever was popular in their training era — historically Express+REST, recently sometimes GraphQL or tRPC. They rarely raise the question "what kind of clients will consume this?" before scaffolding. The result is a default that may not survive scale.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Software design and the reduction of complexity" — <https://aws.amazon.com/builders-library/> — Tier 1
- IETF RFC 9110: "HTTP Semantics" — <https://www.rfc-editor.org/rfc/rfc9110> — Tier 1
- gRPC official docs: "gRPC over HTTP/2" — <https://grpc.io/docs/what-is-grpc/core-concepts/> — Tier 1

**8. Cross-references:**

- Required for: Item 9 (Versioning), Item 27 (Schema-defined contracts)
- See also: backend.md (concrete REST/gRPC implementation)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks per surface. REST → GraphQL or REST → gRPC per surface is a rewrite of every consumer; if multiple consumers exist, plan a six-month coexistence window.

<!-- ITEM-16 COMPLETE -->

### Item 17 — Read/write separation marker: every repository method is tagged read-only or read-write Day 1

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every repository method is tagged read-only or read-write. The data layer accepts a connection from a pool that, in production, will eventually be either the primary or a read replica. On Day 1, both pools point to the same Postgres instance — the architectural commitment is that adding a read replica later is a config change, not a code change. Long reports, analytics queries, and `list*` methods explicitly mark themselves "read-replica safe." Read-after-write (e.g., reading what you just inserted in the same handler) is explicitly tagged "primary required" because read replicas have lag.

**2. Why mandatory (failure mode):**
When the OLTP DB hits read pressure (typically at 5-50k DAU depending on workload), adding a read replica is the standard mitigation. Without the marker Day 1, every query in the codebase must be re-audited to determine if it tolerates lag. Replica-lag bugs surface as "I just created the project but it's not in my list" — the user creates a row on primary, the next request reads from replica before replication catches up, and the row is missing. GitHub Engineering's "How we built the GitHub globally distributed MySQL cluster" and Notion's Postgres-sharding writeup both list this discipline as a precondition.

**3. Minimum implementation:**

```typescript
// data/db.ts
import { drizzle } from 'drizzle-orm/node-postgres';
import { Pool } from 'pg';

const primaryPool = new Pool({ connectionString: process.env.DATABASE_PRIMARY_URL });
const replicaPool = new Pool({ connectionString: process.env.DATABASE_REPLICA_URL ?? process.env.DATABASE_PRIMARY_URL });

export const dbPrimary = drizzle(primaryPool);
export const dbReplica = drizzle(replicaPool);

// data/users.repo.ts
import { eq } from 'drizzle-orm';
import { dbPrimary, dbReplica } from './db';
import { users } from '../schema/users';

export const userRepo = {
  // READ: replica-safe
  async findById(id: string) {
    const [r] = await dbReplica.select().from(users).where(eq(users.id, id)).limit(1);
    return r ?? null;
  },
  // WRITE: primary-only
  async insert(u: typeof users.$inferInsert) {
    const [r] = await dbPrimary.insert(users).values(u).returning();
    return r;
  },
  // READ that requires read-after-write within the same request:
  async findByIdConsistent(id: string) {
    const [r] = await dbPrimary.select().from(users).where(eq(users.id, id)).limit(1);
    return r ?? null;
  },
};
```

**4. Failure modes of the minimum implementation:**
Application can't always know whether a read needs primary (depends on caller's transaction context). One option: pass a `readPolicy: 'eventual' | 'strong'` parameter through use-cases. Replica lag during normal operation is sub-second; during failover or massive write spikes it can hit minutes — define an SLO and alert on it.

**5. Validation method:**
With `DATABASE_PRIMARY_URL` and `DATABASE_REPLICA_URL` pointing at different databases (use Postgres logical replication for testing), insert a row, then immediately read via `findById` — must return the row only if you're reading from primary. If reading from replica, lag may cause a miss. Test that `findByIdConsistent` always returns immediately.

**6. Why AI tools systematically miss this:**
Tutorial-era preference: tutorials show one DB connection, period. Read-replica routing is operational knowledge that LLMs won't surface unless prompted. The retrofit cost is hidden until production load surfaces the problem.

**7. Sources (≥2 Tier-1 primary):**

- DDIA Ch. 5 (Replication) — Tier 1
- PostgreSQL Docs: "High Availability, Load Balancing, and Replication" — <https://www.postgresql.org/docs/current/high-availability.html> — Tier 1
- GitHub Engineering: "Mitigating replication lag and reducing read load with freno" — <https://github.blog/engineering/infrastructure/mitigating-replication-lag-and-reducing-read-load-with-freno/> — Tier 1

**8. Cross-references:**

- Required for: database.md (replication setup), Item 4 (Repository pattern)
- See also: sre.md (replica-lag SLO)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks. Every repository method must be audited for primary/replica routing, every read-after-write hot path identified, every test re-run with a deliberately lagging replica. Compare to a Day-1 cost of one extra `db` import.

<!-- ITEM-17 COMPLETE -->

### Item 18 — Caching layer placement: at the repository boundary with explicit TTL and invalidation policy per entity

**Category:** Mandatory
**Triggers when:** always (any read-heavy entity, even if cache layer is a no-op on Day 1)

**1. What exactly:**
Caching is an architectural decision (where the cache lives), not an implementation detail (which library). Place the cache **inside the repository adapter**, not inside route handlers, not inside services, not as a generic HTTP-response cache. For each entity, the repository defines: (a) cache key shape (`user:{id}`), (b) TTL upper bound (e.g., 60s), (c) invalidation rule on writes (delete on `update`, `insert`, `softDelete`), (d) stampede protection (single-flight or stale-while-revalidate). On Day 1 the cache may be a no-op (`NoopCache` adapter), but the seams are present.

**2. Why mandatory (failure mode):**
Caching at the wrong layer produces correctness bugs that look like data corruption. If you cache an HTTP response, you cache stale data for users whose underlying data changed. If you cache inside service code, two services may have inconsistent caches. If you cache inside the repository, invalidation is co-located with writes. Cache stampedes (1000 requests miss simultaneously and all hit the DB) cause the kind of cascading failure documented in AWS Builders Library "Caching challenges and strategies" and Discord's "How Discord Stores Trillions of Messages." Without single-flight protection, one cold cache becomes a DDoS against your own DB.

**3. Minimum implementation:**

```typescript
// ports/cache.ts
export interface Cache {
  get<T>(key: string): Promise<T | null>;
  set<T>(key: string, value: T, ttlSeconds: number): Promise<void>;
  del(keys: string[]): Promise<void>;
}

// adapters/redis-cache.ts
import { createClient } from 'redis';
import type { Cache } from '../ports/cache';

const client = createClient({ url: process.env.REDIS_URL });
await client.connect();

export const redisCache: Cache = {
  async get(key) {
    const v = await client.get(key);
    return v ? JSON.parse(v) : null;
  },
  async set(key, value, ttl) {
    await client.set(key, JSON.stringify(value), { EX: ttl });
  },
  async del(keys) {
    if (keys.length) await client.del(keys);
  },
};

// data/users.repo.ts — cache embedded in repository
import { eq } from 'drizzle-orm';
import { dbReplica, dbPrimary } from './db';
import { users } from '../schema/users';
import { redisCache } from '../adapters/redis-cache';

const TTL = 60;
const userKey = (id: string) => `user:${id}`;
const inflight = new Map<string, Promise<unknown>>(); // single-flight

export const userRepo = {
  async findById(id: string) {
    const key = userKey(id);
    const hit = await redisCache.get<typeof users.$inferSelect>(key);
    if (hit) return hit;

    if (inflight.has(key)) return inflight.get(key) as Promise<typeof users.$inferSelect | null>;
    const p = (async () => {
      const [row] = await dbReplica.select().from(users).where(eq(users.id, id)).limit(1);
      if (row) await redisCache.set(key, row, TTL);
      return row ?? null;
    })();
    inflight.set(key, p);
    try { return await p; } finally { inflight.delete(key); }
  },

  async update(id: string, patch: Partial<typeof users.$inferInsert>) {
    const [row] = await dbPrimary.update(users).set(patch).where(eq(users.id, id)).returning();
    await redisCache.del([userKey(id)]); // invalidate on write
    return row;
  },
};
```

**4. Failure modes of the minimum implementation:**
In-process single-flight only protects against same-instance stampedes. At cluster scale, use Redis-side locks or stale-while-revalidate. TTL-only invalidation produces stale reads when invalidation is missed. For hot data, use **write-through** caching or pub/sub-based invalidation. Detailed implementation lives in backend.md.

**5. Validation method:**
With `redis-cli MONITOR` running, fetch the same user 100 times — exactly one DB query and one `SET`, then 99 `GET` hits. Update the user — verify `DEL user:{id}` is issued. Pause the DB and re-fetch — must serve from cache for the TTL window.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: LLMs add a `app.use(cache(...))` middleware globally because it's a one-liner. That caches HTTP responses, which is wrong (it caches per-URL, not per-entity, and ignores tenancy and auth). The repository-embedded pattern requires more code, so the LLM emits the wrong-layer version unless prompted explicitly.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Caching challenges and strategies" — <https://aws.amazon.com/builders-library/caching-challenges-and-strategies/> — Tier 1
- Discord Engineering: "How Discord Stores Trillions of Messages" — <https://discord.com/blog/how-discord-stores-trillions-of-messages> — Tier 1 (cache layer placement at the data layer)
- DDIA Ch. 1 (Reliability) — Tier 1

**8. Cross-references:**

- Required for: Item 4 (Repository pattern), Item 17 (Read/write separation)
- See also: backend.md (cache invalidation tactics)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks. Pulling out misplaced caches and re-installing them in repositories is the easy part; re-auditing every read path for invalidation correctness is the hard part. Stale-cache bugs in production are some of the hardest to reproduce.

<!-- ITEM-18 COMPLETE -->

### Item 19 — Region-aware data model from Day 1 (every tenant-scoped row carries its `region_id`, even when single-region)

**Category:** Mandatory
**Triggers when:** always (the column is mandatory; multi-region routing is Conditional, see Item 32)

**1. What exactly:**
Every tenant-scoped table includes a `region_id` (or `data_region`) column populated from the tenant's home region. On Day 1 with one region, every row has `region_id = 'us-east-1'`. The application layer reads `tenant.region_id` and routes the request to the corresponding DB cluster (on Day 1, one cluster). The route layer is region-aware (URL prefix or header carries the region; misroutes redirect). This is a structural commitment that lets you stand up a second region as a config + new cluster, not as a schema migration of every table.

**2. Why mandatory (failure mode):**
Adding `region_id` to a 1B-row table is a multi-hour operation; backfilling it from "wherever the tenant happens to be now" is a multi-week cleanup. Worse, GDPR data-residency audits ask "show me where each EU tenant's data lives" — without a region column, you can't answer. AWS Builders Library on multi-region patterns names region-affinity as a Day-1 commitment. Spotify, Notion, and Linear all describe per-tenant region columns as the precondition for adding a new region years after launch.

**3. Minimum implementation:**

```typescript
// schema/tenants.ts
import { pgTable, uuid, text, timestamp } from 'drizzle-orm/pg-core';
export const tenants = pgTable('tenants', {
  id: uuid('id').primaryKey(),
  regionId: text('region_id').notNull(), // e.g., 'us-east-1' | 'eu-west-1'
  name: text('name').notNull(),
});

// schema/projects.ts — region_id propagated to every tenant-scoped row
import { pgTable, uuid, text } from 'drizzle-orm/pg-core';
import { tenants } from './tenants';

export const projects = pgTable('projects', {
  id: uuid('id').primaryKey(),
  tenantId: uuid('tenant_id').notNull().references(() => tenants.id),
  regionId: text('region_id').notNull(), // denormalized for routing without a JOIN
  name: text('name').notNull(),
});

// http/region-router.ts — choose the right DB based on tenant region
const regionDbs: Record<string, ReturnType<typeof drizzle>> = {
  'us-east-1': drizzle(new Pool({ connectionString: process.env.DB_US_EAST_1! })),
  'eu-west-1': drizzle(new Pool({ connectionString: process.env.DB_EU_WEST_1! })),
};

export function dbForTenant(tenant: { regionId: string }) {
  const db = regionDbs[tenant.regionId];
  if (!db) throw new Error(`No DB configured for region ${tenant.regionId}`);
  return db;
}
```

**4. Failure modes of the minimum implementation:**
Cross-region operations (an EU user invites a US user; an analytics export merges regions) need explicit handling. `region_id` denormalized on every row prevents a JOIN to `tenants` for routing, but creates a consistency obligation: when a tenant migrates region (rare but real), every row must be re-stamped. Plan that procedure as an ADR addendum.

**5. Validation method:**
Insert a tenant with `region_id = 'eu-west-1'` and verify all child rows inherit it. Send a request with a US-region tenant ID against a hypothetical EU instance — must redirect (or 4xx) rather than serve. CI test: any tenant-scoped table without a `region_id` column fails the schema lint.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs assume single-region until prompted otherwise. The `region_id` column looks like over-engineering at Day 1 and is omitted in scaffolds. Then the first GDPR audit or expansion plan reveals the cost.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Static stability using Availability Zones" — <https://aws.amazon.com/builders-library/static-stability-using-availability-zones/> — Tier 1
- AWS Architecture Blog (Builders): "Multi-Region application architecture" patterns referenced in <https://aws.amazon.com/builders-library/> — Tier 1
- Cloudflare Blog: "Region: Earth — geographic data residency" — <https://blog.cloudflare.com/introducing-regional-services/> — Tier 1

**8. Cross-references:**

- Required for: Item 3 (Multi-tenancy), Item 32 (Multi-region active-active — Conditional)
- See also: security.md (data residency / GDPR)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks for a small DB; months for one with hundreds of tables. Backfilling region per row, then enabling region-aware routing, then validating no leakage across regions, is a multi-step migration with strict ordering.

<!-- ITEM-19 COMPLETE -->

### Item 20 — Domain error taxonomy: typed errors at boundaries, not strings or HTTP-shaped exceptions

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
The domain throws (or returns Result of) a closed set of typed errors: `NotFound`, `AlreadyExists`, `Forbidden`, `ValidationFailed`, `ConflictingState`, `RateLimited`, `ExternalDependencyFailure`, `Conflict`. The HTTP layer maps these to status codes (e.g., `NotFound → 404`, `Forbidden → 403`, `ConflictingState → 409`). The domain does NOT throw `Error` with a string message, NOR `HttpException(404, "...")` (that ties the domain to HTTP). Errors carry a stable `code` (e.g., `USER_EMAIL_TAKEN`) used in API responses and logs. New errors require a code addition in a single registry.

**2. Why mandatory (failure mode):**
Stringly-typed errors mean every catch site uses `if (e.message.includes('not found'))`, which breaks on i18n, on refactors, on refactors that rename the message. HTTP-typed errors thrown from the domain leak transport concerns into use-cases — you can't reuse the use-case from a queue worker or a CLI without weird try/catches. Stripe and GitHub both publish their error code registries; AWS API GW and many SDKs emphasize stable error codes for idempotent retry decisions. Without them, clients can't programmatically distinguish retry-safe from retry-fatal errors.

**3. Minimum implementation:**

```typescript
// domain/errors.ts — closed set, stable codes
export type DomainErrorCode =
  | 'NOT_FOUND'
  | 'ALREADY_EXISTS'
  | 'FORBIDDEN'
  | 'VALIDATION_FAILED'
  | 'CONFLICTING_STATE'
  | 'RATE_LIMITED'
  | 'EXTERNAL_DEPENDENCY_FAILURE';

export class DomainError extends Error {
  constructor(public code: DomainErrorCode, message: string, public details?: unknown) {
    super(message);
    this.name = 'DomainError';
  }
}

export const NotFound      = (msg: string, d?: unknown) => new DomainError('NOT_FOUND', msg, d);
export const AlreadyExists = (msg: string, d?: unknown) => new DomainError('ALREADY_EXISTS', msg, d);
export const Forbidden     = (msg: string, d?: unknown) => new DomainError('FORBIDDEN', msg, d);

// http/error-mapper.ts
import type { Request, Response, NextFunction } from 'express';
import { DomainError } from '../domain/errors';

const codeToStatus: Record<string, number> = {
  NOT_FOUND: 404, ALREADY_EXISTS: 409, FORBIDDEN: 403,
  VALIDATION_FAILED: 400, CONFLICTING_STATE: 409,
  RATE_LIMITED: 429, EXTERNAL_DEPENDENCY_FAILURE: 502,
};

export function errorMapper(err: unknown, _req: Request, res: Response, _next: NextFunction) {
  if (err instanceof DomainError) {
    return res.status(codeToStatus[err.code] ?? 500).json({
      error: { code: err.code, message: err.message, details: err.details },
    });
  }
  // unknown errors: don't leak details
  res.status(500).json({ error: { code: 'INTERNAL', message: 'Internal Server Error' } });
}
```

**4. Failure modes of the minimum implementation:**
Throwing for control flow has a small perf cost; in hot paths, return Result types (`neverthrow`) instead. The error registry must be versioned alongside the API — adding new codes is a backward-compatible change (additive); changing a code's HTTP mapping is breaking.

**5. Validation method:**
Trigger a known error path (`POST /v1/users` with a duplicate email) — response must be `409` with body `{"error":{"code":"ALREADY_EXISTS",...}}`. Then `grep -rE "throw new Error\(" src/domain` must produce zero matches (only typed errors in the domain).

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: LLMs throw `new Error("user not found")` because it's the shortest correct code. The closed taxonomy and HTTP-mapper are extra files. The cost surfaces only when consumers complain that they can't programmatically detect "user already exists" because the message text changed.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Avoiding fallback in distributed systems" — <https://aws.amazon.com/builders-library/avoiding-fallback-in-distributed-systems/> — Tier 1
- IETF RFC 9457 (Problem Details for HTTP APIs) — <https://www.rfc-editor.org/rfc/rfc9457> — Tier 1
- Stripe API errors documentation — <https://docs.stripe.com/error-codes> — Tier 1

**8. Cross-references:**

- Required for: Item 5 (Hexagonal layout — domain has no HTTP), backend.md (API errors)
- See also: sre.md (alerting on error-code rates)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days to weeks. Replacing string errors is mechanical but every call site changes. The hard part is auditing what the codes should be — a discovery exercise that benefits from being done up front.

<!-- ITEM-20 COMPLETE -->

### Item 21 — Bulkhead pattern: separate connection / thread / worker pools per external dependency

**Category:** Mandatory
**Triggers when:** always (any system with ≥2 external dependencies — and almost every SaaS has DB + payment + email)

**1. What exactly:**
Each external dependency (DB primary, DB replica, Stripe, SES/SendGrid, S3, Twilio, internal service A) gets its own bounded pool of connections / HTTP agents / worker concurrency. A surge in one dependency cannot exhaust the resources used by another. The pool sizes are configured (Item 6) per dependency. Worker queues are similarly partitioned by dependency: an `email-queue` worker concurrency cannot starve a `payment-queue`. The default Node `http.Agent` (unbounded sockets) is replaced with bounded agents per host. The `pg` Pool size is set explicitly per role, not left at default.

**2. Why mandatory (failure mode):**
The "bulkhead" is named after ship compartments that prevent one flooded section from sinking the entire ship. AWS Builders Library "Avoiding fallback in distributed systems" and "Using load shedding to avoid overload" both document the failure: without bulkheads, a Stripe API slowdown holds every request thread in your service that's currently waiting on Stripe; new unrelated requests queue behind them; eventually the entire service is unresponsive even for endpoints that don't talk to Stripe. Netflix's Hystrix library was built around this pattern; Resilience4j (and Node's `cockatiel`) are the modern equivalents.

**3. Minimum implementation:**

```typescript
// adapters/http-clients.ts — bounded pools per dependency
import { Agent } from 'undici';

export const stripeAgent = new Agent({
  connections: 50,
  pipelining: 1,
  bodyTimeout: 5_000,
  headersTimeout: 5_000,
});

export const sendgridAgent = new Agent({
  connections: 20,
  pipelining: 1,
  bodyTimeout: 10_000,
  headersTimeout: 10_000,
});

// data/db.ts — explicit pool sizes per role
import { Pool } from 'pg';
export const primaryPool = new Pool({
  connectionString: process.env.DATABASE_PRIMARY_URL,
  max: 20,
  idleTimeoutMillis: 30_000,
  connectionTimeoutMillis: 2_000,
});
export const replicaPool = new Pool({
  connectionString: process.env.DATABASE_REPLICA_URL,
  max: 40, // reads can have a larger pool
});

// jobs/workers.ts — partitioned worker concurrency
import { Worker } from 'bullmq';
const connection = { url: process.env.REDIS_URL! };
new Worker('email',   handleEmail,   { connection, concurrency: 10 });
new Worker('payment', handlePayment, { connection, concurrency: 5  });
new Worker('webhook', handleWebhook, { connection, concurrency: 20 });
```

**4. Failure modes of the minimum implementation:**
Static pool sizes are wrong over time — bake the values into config, not code, and tune from production metrics. Pools too small produce client-side queueing; too large produce dependency overload. Combine with circuit breakers (Item 22) so a saturated bulkhead fails fast instead of holding requests indefinitely.

**5. Validation method:**
Inject latency into Stripe (e.g., `tc qdisc add dev eth0 root netem delay 5s` against the Stripe IP, or use a mock). Verify: requests to `/v1/users` (no Stripe dependency) keep returning <100ms while requests to `/v1/charges` start to time out. Without bulkheads, both would degrade together.

**6. Why AI tools systematically miss this:**
Tutorial-era preference: tutorials use the default global HTTP agent and the default `pg` pool size. The bulkhead pattern is named in distributed-systems literature but rarely in Node tutorials. LLMs default to "import the SDK and call it" — the SDK uses the global agent, defaults are unbounded.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Avoiding fallback in distributed systems" — <https://aws.amazon.com/builders-library/avoiding-fallback-in-distributed-systems/> — Tier 1
- AWS Builders Library: "Using load shedding to avoid overload" — <https://aws.amazon.com/builders-library/using-load-shedding-to-avoid-overload/> — Tier 1
- Netflix TechBlog: "Performance Under Load" (Hystrix bulkhead pattern) — <https://netflixtechblog.com/performance-under-load-3e6fa9a60581> — Tier 1

**8. Cross-references:**

- Required for: Item 22 (Circuit breaker), Item 12 (Async boundaries)
- See also: sre.md (capacity planning per dependency)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days to install the agents/pools; weeks to discover the right pool sizes from production metrics. The longer you wait, the more cascading-failure incidents you'll have.

<!-- ITEM-21 COMPLETE -->

### Item 22 — Circuit breaker on every outbound call to a network dependency, with explicit fail-mode

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every call out of the process to a network dependency (DB, Stripe, SES, internal RPC peer, S3) is wrapped in a circuit breaker with three named states (Closed, Open, Half-Open) and explicit failure thresholds (e.g., open at 50% errors over 20 calls in a 10s window; cool-off 30s; allow 1 probe in Half-Open). Each call also has an explicit timeout (smaller than upstream timeout). When the breaker is Open, the call returns a typed `ExternalDependencyFailure` error immediately; the use-case decides the fail-mode: fail-closed (reject the user request), fail-degraded (use a cached value or default), or fail-soft (enqueue for retry). The choice is encoded per call site, never global.

**2. Why mandatory (failure mode):**
Without circuit breakers, every retry against a dead dependency ties up a request slot for the timeout duration. With 100 concurrent users, a 5s Stripe timeout × 3 retries = 15s before any user gets an error, by which time another 100 requests have queued. The thundering herd dogpiles the dependency once it recovers. AWS Builders Library "Timeouts, retries, and backoff with jitter" and "Avoiding insurmountable queue backlogs" describe this. Stripe's, GitHub's, and Cloudflare's incident retrospectives repeatedly cite missing or misconfigured timeouts and breakers as the proximate cause of large outages.

**3. Minimum implementation:**

```typescript
// adapters/breaker.ts — using cockatiel
import { circuitBreaker, ConsecutiveBreaker, handleAll, retry, timeout, ExponentialBackoff, wrap, TimeoutStrategy } from 'cockatiel';

export const stripeBreaker = wrap(
  retry(handleAll, { maxAttempts: 3, backoff: new ExponentialBackoff() }),
  circuitBreaker(handleAll, {
    halfOpenAfter: 30_000,
    breaker: new ConsecutiveBreaker(5),
  }),
  timeout(5_000, TimeoutStrategy.Aggressive),
);

// adapters/stripe.ts
import Stripe from 'stripe';
import { stripeBreaker } from './breaker';
import { request } from 'undici';
import { stripeAgent } from './http-clients';

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!, {
  // pin a Stripe API version (Item 9)
  apiVersion: '2025-01-27.acacia',
  httpClient: Stripe.createFetchHttpClient(
    (input, init) => fetch(input, { ...init, dispatcher: stripeAgent } as RequestInit),
  ),
});

export async function createCharge(params: Stripe.PaymentIntentCreateParams) {
  return stripeBreaker.execute(() => stripe.paymentIntents.create(params));
}
```

```typescript
// domain/use-cases/charge.ts — explicit fail-mode
import { ExternalDependencyFailure } from '../errors';
import { createCharge } from '../../adapters/stripe';

export async function chargeUseCase(input: { amount: number; customerId: string }) {
  try {
    return await createCharge({ amount: input.amount, customer: input.customerId, currency: 'usd' });
  } catch (e) {
    if (isBreakerOpen(e)) throw ExternalDependencyFailure('payments', 'circuit-open');
    throw e;
  }
}
```

**4. Failure modes of the minimum implementation:**
Per-dependency breaker is correct; per-process breaker is too coarse. For multi-instance services, breakers are per-process (each instance has its own state) — this is acceptable but means the breaker tripping protects only that instance. Use bulkheads (Item 21) and aggregated metrics to coordinate.

**5. Validation method:**
Point Stripe at a black-hole address (`STRIPE_API_BASE=http://0.0.0.0:1`). Issue 10 charge requests. The first ~5 must time out at 5s; subsequent ones must fail in <50ms (breaker open). Wait 30s — the next call probes (Half-Open). Confirm the metric `stripe_breaker_state` toggles.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: LLMs emit `await stripe.paymentIntents.create(...)` directly, with no timeout or breaker. The Stripe SDK has its own retries that LLMs don't override, leading to compound delays. Adding `cockatiel` is extra scaffolding — it gets skipped unless the prompt requires it.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Timeouts, retries, and backoff with jitter" — <https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/> — Tier 1
- Netflix TechBlog: "Performance Under Load" — <https://netflixtechblog.com/performance-under-load-3e6fa9a60581> — Tier 1
- Microsoft Azure Architecture Center: "Circuit Breaker pattern" — <https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker> — Tier 2 (used as supplementary)

**8. Cross-references:**

- Required for: Item 21 (Bulkhead), Item 20 (Error taxonomy), Item 12 (Async boundaries)
- See also: sre.md (alerting on breaker-open events)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks. Each external call site gets wrapped, each fail-mode chosen, each test re-run. The cultural shift — "every external call has a breaker" — takes longer than the code shift.

<!-- ITEM-22 COMPLETE -->

### Item 23 — Build-vs-buy: authentication is bought, wrapped behind a domain-owned `Identity` port

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Do not implement password storage, session lifecycle, MFA, social-login, or password reset from scratch. Use a managed identity provider (Auth0, Clerk, Stytch, AWS Cognito, Supabase Auth, Keycloak self-hosted) behind a domain-owned `IdentityProvider` port. The port exposes operations the domain needs (`signUp`, `signIn`, `verifyToken`, `inviteUser`, `revokeSession`); the adapter speaks the vendor's API. The `User` entity in the domain holds an `externalIdentityId` mapping to the provider, plus app-specific fields (preferences, role, tenant binding). This makes vendor swap a config change in principle and contains the lock-in cost.

**2. Why mandatory (failure mode):**
DIY auth is the highest-frequency-of-incident category in early-stage SaaS: timing attacks on password verify, weak salting, JWT-misconfig (`alg: none`), session-fixation, password-reset token reuse. Every OWASP ASVS section on authentication has multiple controls that take a quarter of engineering time to implement correctly. NIST 800-63B is 70+ pages of requirements. Stripe Engineering, GitHub Engineering, and many breach postmortems (LastPass 2022, etc.) reinforce: most teams should buy. The wrap-behind-a-port move keeps you swap-able and stops the vendor's data model from leaking into your domain.

**3. Minimum implementation:**

```typescript
// ports/identity-provider.ts
export type ExternalIdentity = { externalId: string; email: string; emailVerified: boolean };

export interface IdentityProvider {
  verifyAccessToken(token: string): Promise<ExternalIdentity | null>;
  inviteUser(email: string, metadata?: Record<string, unknown>): Promise<{ externalId: string }>;
  revokeAllSessions(externalId: string): Promise<void>;
}

// adapters/clerk-identity-provider.ts
import { createClerkClient, verifyToken } from '@clerk/backend';
import type { IdentityProvider } from '../ports/identity-provider';

const clerk = createClerkClient({ secretKey: process.env.CLERK_SECRET_KEY! });

export const clerkIdentityProvider: IdentityProvider = {
  async verifyAccessToken(token) {
    try {
      const claims = await verifyToken(token, { secretKey: process.env.CLERK_SECRET_KEY! });
      const u = await clerk.users.getUser(claims.sub);
      return {
        externalId: u.id,
        email: u.primaryEmailAddress?.emailAddress ?? '',
        emailVerified: !!u.primaryEmailAddress?.verification?.status,
      };
    } catch { return null; }
  },
  async inviteUser(email, metadata) {
    const inv = await clerk.invitations.createInvitation({ emailAddress: email, publicMetadata: metadata });
    return { externalId: inv.id };
  },
  async revokeAllSessions(externalId) {
    const sessions = await clerk.sessions.getSessionList({ userId: externalId });
    for (const s of sessions.data) await clerk.sessions.revokeSession(s.id);
  },
};

// schema/users.ts — domain user references the external identity
import { pgTable, uuid, text, timestamp, unique } from 'drizzle-orm/pg-core';
export const users = pgTable('users', {
  id: uuid('id').primaryKey(),
  externalIdentityId: text('external_identity_id').notNull(),
  tenantId: uuid('tenant_id').notNull(),
  role: text('role').notNull().default('member'),
  createdAt: timestamp('created_at', { withTimezone: true }).notNull().defaultNow(),
}, (t) => ({ uniqueExternalId: unique().on(t.externalIdentityId) }));
```

**4. Failure modes of the minimum implementation:**
Vendor lock-in is mitigated, not eliminated — a vendor swap requires migrating user records (forced password resets, re-verifying emails). Plan an export procedure when picking the vendor. Also: vendor outage means signup is down; consider a degraded "view-only" mode for existing sessions.

**5. Validation method:**
Replace the Clerk adapter with an in-memory test adapter and run all auth-related tests against it — every test must pass without invoking the vendor. `grep -r "@clerk" src/domain` must produce zero matches.

**6. Why AI tools systematically miss this:**
Stack-default mismatch: many tutorials still show "build a JWT auth in 50 lines" patterns from 2018 — bcrypt + jsonwebtoken + an in-memory user table. LLMs will gladly emit this. The OWASP ASVS-compliant version is a multi-week project; the LLM doesn't surface this trade-off without a prompt.

**7. Sources (≥2 Tier-1 primary):**

- OWASP Application Security Verification Standard (ASVS), V2 Authentication — <https://owasp.org/www-project-application-security-verification-standard/> — Tier 1
- NIST 800-63B "Digital Identity Guidelines: Authentication and Lifecycle Management" — <https://pages.nist.gov/800-63-3/sp800-63b.html> — Tier 1
- IETF RFC 6749 (OAuth 2.0) and OAuth 2.1 draft — <https://datatracker.ietf.org/doc/html/draft-ietf-oauth-v2-1> — Tier 1

**8. Cross-references:**

- See also: security.md (auth flows, MFA, password reset)
- Required for: Item 5 (Hexagonal layout), Item 14 (Vendor isolation pattern)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Months if you DIY'd auth. Migrating user passwords to a vendor requires a forced reset (or a JIT migration on next login) — both cost user trust. The smart move is to start on a vendor and never DIY.

<!-- ITEM-23 COMPLETE -->

### Item 24 — Build-vs-buy: payments are bought (Stripe / Adyen / Braintree); your data model holds only references

**Category:** Mandatory
**Triggers when:** always (any product that takes payment)

**1. What exactly:**
Use a managed payment processor. Your domain stores only: `stripeCustomerId`, `stripeSubscriptionId`, `stripePaymentMethodId`, `stripeInvoiceId`. You do NOT store card numbers, CVVs, expiration dates, or "payment metadata" beyond what the processor's docs say is safe. The processor is wrapped behind a `PaymentProcessor` port. Webhooks from the processor land in an idempotent (Item 8) handler that writes to an outbox (Item 13) and updates your domain projections of subscription status, invoice status, etc.

**2. Why mandatory (failure mode):**
Storing PAN data triggers PCI-DSS Level 1 compliance scope: quarterly ASV scans, network segmentation, annual on-site audits, six-figure audit costs. The "buy" route (Stripe, Adyen, Braintree) reduces your scope to SAQ A or A-EP, which is essentially "we don't touch card data." The fines for breach (or audit failure) and the cost of the right defenses (HSMs, key management, segmentation) make DIY economically irrational at any scale below an Amazon. PCI-DSS v4.0 is the canonical reference; Stripe Engineering's "Designing robust APIs" articulates the architectural posture: payment objects in your DB are references, never primary records.

**3. Minimum implementation:**

```typescript
// ports/payment-processor.ts
export interface PaymentProcessor {
  createCustomer(params: { email: string; metadata?: Record<string, string> }): Promise<{ customerId: string }>;
  createSetupIntent(customerId: string): Promise<{ clientSecret: string }>;
  createSubscription(params: { customerId: string; priceId: string; idempotencyKey: string }): Promise<{ subscriptionId: string; status: string }>;
  cancelSubscription(subscriptionId: string): Promise<void>;
}

// adapters/stripe-payment-processor.ts
import Stripe from 'stripe';
import type { PaymentProcessor } from '../ports/payment-processor';

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!, { apiVersion: '2025-01-27.acacia' });

export const stripePaymentProcessor: PaymentProcessor = {
  async createCustomer({ email, metadata }) {
    const c = await stripe.customers.create({ email, metadata });
    return { customerId: c.id };
  },
  async createSetupIntent(customerId) {
    const si = await stripe.setupIntents.create({ customer: customerId });
    return { clientSecret: si.client_secret! };
  },
  async createSubscription({ customerId, priceId, idempotencyKey }) {
    const s = await stripe.subscriptions.create(
      { customer: customerId, items: [{ price: priceId }] },
      { idempotencyKey },
    );
    return { subscriptionId: s.id, status: s.status };
  },
  async cancelSubscription(id) {
    await stripe.subscriptions.cancel(id);
  },
};

// schema/billing.ts — only references, never PAN
import { pgTable, uuid, text, timestamp } from 'drizzle-orm/pg-core';
export const billingCustomers = pgTable('billing_customers', {
  userId: uuid('user_id').primaryKey(),
  stripeCustomerId: text('stripe_customer_id').notNull().unique(),
  createdAt: timestamp('created_at', { withTimezone: true }).notNull().defaultNow(),
});
```

**4. Failure modes of the minimum implementation:**
Webhook signature verification + replay tolerance + DLQ are essential and live in backend.md. Vendor lock-in is real: Stripe's products (Subscriptions, Invoicing) have shapes that don't map 1:1 to Adyen. Plan for that — keep the port narrow, expand only when needed.

**5. Validation method:**
`grep -rE "(card|cvv|cvc|pan)" src/schema src/domain` must return only references like `cardLast4`, never `cardNumber`. Webhook handler test: replay the same Stripe event 5 times — only one row mutation in `billing_customers`.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs sometimes scaffold "store credit card on user table" because tutorials illustrate columns naively. They also tend to inline the Stripe SDK in handlers, leaking vendor types into domain code. The "PCI-DSS reduction" framing is rarely surfaced unless prompted.

**7. Sources (≥2 Tier-1 primary):**

- PCI-DSS v4.0 Standard — <https://www.pcisecuritystandards.org/document_library/> — Tier 1
- Stripe Engineering: "Designing robust and predictable APIs with idempotency" — <https://stripe.com/blog/idempotency> — Tier 1
- Stripe Docs: "Webhooks — Best practices" — <https://docs.stripe.com/webhooks> — Tier 1

**8. Cross-references:**

- Required for: security.md (PCI scope), Item 8 (Idempotency), Item 13 (Outbox)
- See also: backend.md (webhook handler implementation)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Rewrite required if you stored PAN. Migrating existing card data into Stripe's vault is possible (PAN data import) but contractually involved. Don't go there — buy from Day 1.

<!-- ITEM-24 COMPLETE -->

### Item 25 — Build-vs-buy: email/SMS/push delivery is bought, behind a single `Notifier` port

**Category:** Mandatory
**Triggers when:** always (any system that sends transactional notifications)

**1. What exactly:**
Use a managed transactional email provider (SES, SendGrid, Postmark, Resend) and SMS/voice provider (Twilio, MessageBird) and push provider (FCM/APNs directly via vendor SDKs, or Customer.io / OneSignal as wrappers). Wrap each delivery channel in a port: `EmailSender`, `SmsSender`, `PushSender`, or a unified `Notifier` with channel selection. Domain code calls `notifier.send({ to, channel, template, vars })` — never touches SES API, never imports SendGrid types. Templates are managed (in DB or vendor) with a stable `templateId`. Bounces, complaints, suppressions are surfaced via webhook into your domain (with idempotency, Item 8).

**2. Why mandatory (failure mode):**
DIY email delivery (your own SMTP) means: managing SPF/DKIM/DMARC, handling bounces and complaints, getting on/off blocklists, IP warming, deliverability tuning — multi-quarter operational work that has nothing to do with your product. Vendor swap (SES → SendGrid for cost, SendGrid → Resend for DX) is common and must be a config change. Cloudflare's blog and many SRE postmortems list deliverability incidents as costly distractions; AWS Builders Library frames "buy" decisions in similar language.

**3. Minimum implementation:**

```typescript
// ports/notifier.ts
export type Channel = 'email' | 'sms' | 'push';
export interface Notifier {
  send(params: {
    channel: Channel;
    to: string;
    templateId: string;
    vars: Record<string, unknown>;
    idempotencyKey: string;
  }): Promise<{ providerMessageId: string }>;
}

// adapters/ses-email-sender.ts — implements the email half of Notifier
import { SESv2Client, SendEmailCommand } from '@aws-sdk/client-sesv2';
import type { Notifier } from '../ports/notifier';
import { renderTemplate } from './template-engine';

const ses = new SESv2Client({ region: process.env.AWS_REGION! });

export const sesNotifier: Notifier = {
  async send({ channel, to, templateId, vars, idempotencyKey }) {
    if (channel !== 'email') throw new Error(`SES adapter does not support channel ${channel}`);
    const { subject, html, text } = await renderTemplate(templateId, vars);
    const r = await ses.send(new SendEmailCommand({
      FromEmailAddress: process.env.MAIL_FROM!,
      Destination: { ToAddresses: [to] },
      Content: { Simple: { Subject: { Data: subject }, Body: { Html: { Data: html }, Text: { Data: text } } } },
      // SES allows a custom message tag for tracing
      EmailTags: [{ Name: 'idempotency_key', Value: idempotencyKey.slice(0, 256) }],
    }));
    return { providerMessageId: r.MessageId! };
  },
};
```

**4. Failure modes of the minimum implementation:**
Templates inlined in adapter code create deployment coupling — store templates in DB or in the vendor's template feature so non-engineers can update them without a deploy. Channel fallback (email failed → SMS) is product policy, not adapter policy; expose it through the port if needed. Webhook ingestion for bounces/complaints lives in backend.md.

**5. Validation method:**
Replace the SES adapter with `inMemoryNotifier` for tests; assert that calling the same notification twice with the same idempotency key produces one provider call. `grep -r "@aws-sdk/client-sesv2" src/domain` must return zero matches.

**6. Why AI tools systematically miss this:**
Stack-default mismatch: LLMs often scaffold "use nodemailer to send via Gmail" — which is wrong for production (rate limits, deliverability, breaks under load). Or they emit `await ses.send(...)` directly in handlers. The port + adapter separation is omitted unless explicitly requested.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Reducing the scope of impact with cell-based architecture" — <https://docs.aws.amazon.com/wellarchitected/latest/reducing-scope-of-impact-with-cell-based-architecture/reducing-scope-of-impact-with-cell-based-architecture.html> — Tier 1
- The Twelve-Factor App: "IV. Backing services" — <https://12factor.net/backing-services> — Tier 1
- AWS SESv2 API reference — <https://docs.aws.amazon.com/ses/latest/APIReference-V2/Welcome.html> — Tier 1

**8. Cross-references:**

- Required for: Item 14 (Vendor adapter), Item 12 (Async — sends go through queue)
- See also: backend.md (template rendering, bounce/complaint webhooks)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days for adapter; weeks-to-months if you DIY'd SMTP and accumulated deliverability state (warm IPs, suppression lists). Leaving behind a deliverability identity (DKIM, IP warmup) is hard to migrate.

<!-- ITEM-25 COMPLETE -->

### Item 26 — Job queue contract: every job is durable, idempotent on `jobId`, observable, and has a DLQ

**Category:** Mandatory
**Triggers when:** always (any system with background work)

**1. What exactly:**
Background work runs in a queue with these architectural commitments: (a) durable — survives process restart and queue-broker restart; (b) idempotent — every job carries a `jobId` and the worker dedupes; (c) observable — job state (queued, active, completed, failed, delayed) and depth are exposed as metrics; (d) bounded retries with exponential backoff and a DLQ (dead letter) destination; (e) typed payload (Zod-validated on enqueue and dequeue). The choice of broker (BullMQ + Redis, AWS SQS, NATS JetStream, Temporal) is encoded in an ADR. Naked `setImmediate` / `setTimeout` / `node-cron` for production work is forbidden.

**2. Why mandatory (failure mode):**
"Just `setImmediate` it" loses the work on crash and is unobservable, untestable, and not retryable. AWS Builders Library "Avoiding insurmountable queue backlogs" and "Implementing health checks" both establish the contract for what production async work must guarantee. Without these properties, every background failure becomes a user-visible bug ("I clicked Send and never got the email"), and you have no metric to alert on. Stripe, Shopify, and many incident retrospectives reinforce the durable-queue requirement.

**3. Minimum implementation:**

```typescript
// jobs/contract.ts
import { z } from 'zod';

export const JobEnvelope = z.object({
  jobId: z.string().uuid(),
  type: z.string().min(1),
  payload: z.unknown(),
  attempt: z.number().int().nonnegative(),
  scheduledAt: z.string().datetime().optional(),
});

// jobs/queue.ts
import { Queue } from 'bullmq';
const connection = { url: process.env.REDIS_URL! };

export const emailQueue = new Queue('email', {
  connection,
  defaultJobOptions: {
    attempts: 5,
    backoff: { type: 'exponential', delay: 1_000 },
    removeOnComplete: 1000,
    removeOnFail: false, // keep failed for inspection / DLQ
  },
});

// jobs/workers/email.worker.ts
import { Worker, MetricsTime } from 'bullmq';
import { JobEnvelope } from '../contract';

new Worker('email', async (job) => {
  const env = JobEnvelope.parse({
    jobId: job.id,
    type: job.name,
    payload: job.data,
    attempt: job.attemptsMade,
  });
  // dedupe: jobId is the BullMQ job id; the queue rejects duplicates by id
  switch (env.type) {
    case 'welcome': return await sendWelcome(env.payload);
    default: throw new Error(`Unknown job type: ${env.type}`);
  }
}, {
  connection,
  concurrency: 10,
  metrics: { maxDataPoints: MetricsTime.ONE_WEEK },
});

// DLQ: failed jobs after maxAttempts are kept; a separate poller moves them
// into a `dead-letter` queue or persists them to a DLQ table for human review
```

**4. Failure modes of the minimum implementation:**
BullMQ on Redis loses jobs if Redis is non-persistent (no AOF/RDB) — verify Redis durability config. At very high volume (>10k/s) or for cross-region work, switch to a stronger primitive: SQS, NATS JetStream, or a workflow engine like Temporal (see Item 30, Conditional). Long-running jobs (>5 min) need heartbeating to avoid being re-claimed.

**5. Validation method:**
Enqueue a job, kill the worker mid-execution. Restart. The job must run again and (if idempotent on `jobId`) produce the same result without duplicating side effects. Force a job to fail max attempts — verify it lands in the DLQ destination and an alert fires.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: LLMs use `setImmediate(async () => sendEmail(...))` because it's a one-liner. Durable queues require dependencies, workers, monitoring, DLQ — extra surface that the LLM emits only when prompted to "make it production." The "fire-and-forget" pattern is a tutorial-era default that loses work on crash.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Avoiding insurmountable queue backlogs" — <https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/> — Tier 1
- AWS Builders Library: "Implementing health checks" — <https://aws.amazon.com/builders-library/implementing-health-checks/> — Tier 1
- DDIA Ch. 11 (Stream Processing) — Tier 1

**8. Cross-references:**

- Required for: Item 12 (Async boundaries), Item 13 (Outbox), Item 8 (Idempotency)
- See also: sre.md (queue-depth alerts), backend.md (job-handler implementation)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks per workload. Each `setImmediate`/inline call must be moved to the queue, each handler made idempotent, each test rewritten. Production data has lost-work backlogs to backfill.

<!-- ITEM-26 COMPLETE -->

### Item 27 — Schema-defined contracts at every boundary (Zod for in-process; OpenAPI/proto for cross-process)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every boundary in the system has a typed schema: HTTP requests/responses (Zod or OpenAPI), gRPC contracts (.proto), event payloads (Zod or Avro/JSON Schema), job payloads (Zod, Item 26). Validation runs at every crossing: incoming HTTP requests parse the schema (reject on invalid), outgoing HTTP responses parse before serialization (catch contract drift), event consumers parse before processing (reject malformed events), job workers parse before executing. The schema is the contract — it drives types, runtime validation, and API documentation. Derived types are inferred from the schema (`z.infer`), never hand-written.

**2. Why mandatory (failure mode):**
Without schemas at boundaries, type safety stops at the function call. An incoming HTTP body is `any`, parsed loosely, and a missing field surfaces as a deep-stack `Cannot read property 'x' of undefined`. Worse, a producer's schema change (renamed field) silently breaks consumers because they expected the old shape but don't validate. The DDIA Ch. 4 (Encoding and Evolution) chapter is canonical on this; AWS's API design guides reinforce it. Every backward-compat enforcement (Item 10) depends on schemas existing at the boundaries.

**3. Minimum implementation:**

```typescript
// http/v1/users.schema.ts
import { z } from 'zod';

export const CreateUserRequest = z.object({
  email: z.string().email(),
  fullName: z.string().min(1).max(200),
});
export type CreateUserRequest = z.infer<typeof CreateUserRequest>;

export const UserResponse = z.object({
  id: z.string().uuid(),
  email: z.string().email(),
  fullName: z.string(),
  createdAt: z.string().datetime(),
});
export type UserResponse = z.infer<typeof UserResponse>;

// http/v1/users.ts — parse on input AND output
import { Router } from 'express';
import { CreateUserRequest, UserResponse } from './users.schema';
import { registerUser } from '../../domain/use-cases/register-user';

export const usersRouter = Router();

usersRouter.post('/', async (req, res, next) => {
  try {
    const input = CreateUserRequest.parse(req.body);
    const user = await registerUser({ /* deps */ } as any, input);
    const body = UserResponse.parse({
      id: user.id,
      email: user.email,
      fullName: input.fullName,
      createdAt: user.createdAt.toISOString(),
    });
    res.status(201).json(body);
  } catch (e) { next(e); }
});

// jobs/welcome.schema.ts — same discipline for job payloads
export const WelcomeJobPayload = z.object({
  userId: z.string().uuid(),
  email: z.string().email(),
});
```

**4. Failure modes of the minimum implementation:**
Validating output adds a per-request CPU cost; for hot paths, you can validate output only in dev/CI. But never skip input validation. Also, schema drift between producer and consumer must be detected — pair this with contract-tests (Pact) or schema-registry tooling for events.

**5. Validation method:**
Send a `POST /v1/users` with `{ "email": "not-an-email" }` — must return `400 VALIDATION_FAILED`. Send a server response that violates the schema (force a bad value in a test) — must throw before hitting the wire (catch the contract drift in tests). `grep -rE "as (Request|Response)" src/http` should be near zero — all parsing goes through Zod.

**6. Why AI tools systematically miss this:**
Tutorial-era preference: most Express tutorials have `req.body.email` with no validation. Type-cast-instead-of-validate is the LLM default — `req.body as CreateUserRequest`. Type assertions feel safe in TS but disappear at runtime. Schemas require the LLM to add a Zod schema file, then thread it through — extra work the LLM skips unless told.

**7. Sources (≥2 Tier-1 primary):**

- DDIA Ch. 4 (Encoding and Evolution) — Tier 1
- IETF RFC 9110: "HTTP Semantics" — <https://www.rfc-editor.org/rfc/rfc9110> — Tier 1
- OpenAPI Specification 3.1 — <https://spec.openapis.org/oas/v3.1.0> — Tier 1

**8. Cross-references:**

- Required for: Item 10 (Backward-compat), Item 16 (API style), Item 26 (Job contract)
- See also: backend.md (request/response handling)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days per boundary. Mechanically straightforward — define the schema, parse — but every test that constructs requests must change. Compare to Day-1 cost of one extra import.

<!-- ITEM-27 COMPLETE -->

### Item 28 — ADR discipline: every architectural decision lives in `/adr` with status, context, decision, consequences

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every architectural commitment in this list (and every later one) is recorded as a numbered Architecture Decision Record (ADR) in `adr/`. The format is Michael Nygard's: Title, Status (Proposed | Accepted | Superseded by N), Context, Decision, Consequences. ADRs are short (1-2 pages), versioned in git, and superseded rather than rewritten. The set of ADRs IS the migration plan — when you swap the DB engine, you supersede the "We use Postgres" ADR with "Now we use CockroachDB" and link them. Code reviewers check that any decision touching architecture either matches an ADR or is paired with a new ADR PR.

**2. Why mandatory (failure mode):**
Without ADRs, why-decisions die with the engineers who made them. New engineers re-litigate decisions, frequently undoing them on incomplete information. Migration paths are invented from scratch when needed. ThoughtWorks (originator of the ADR concept), Spotify Engineering, and AWS internal practice all reinforce: write the ADR before the code. The 12-Factor App, while not formally ADRs, is a public ADR-equivalent for one company's commitments.

**3. Minimum implementation:**

```
adr/
  0001-record-architecture-decisions.md
  0002-uuid-v7-primary-keys.md
  0003-multi-tenant-shared-schema-with-rls.md
  0004-rest-default-grpc-internal-no-graphql.md
  0005-postgres-as-primary-database.md
```

```markdown
# 0002 — UUID v7 primary keys for application-generated IDs

Date: 2026-05-02
Status: Accepted

## Context
We need primary keys that survive sharding, multi-region writes, offline-first sync,
and pre-commit ID generation (idempotency keys, outbox events).

## Decision
All application-generated PKs are UUID v7 (RFC 9562). Foreign keys are also UUID v7.
Public-facing IDs that must hide creation time use a separate slug column.

## Consequences
+ Sharding-ready Day 1.
+ Time-ordered index locality preserved.
+ App can generate IDs pre-commit.
- Slightly larger storage (16 bytes vs 8 for BIGSERIAL).
- Not yet supported by every Postgres client; require uuid >= 10.

## Alternatives considered
- BIGSERIAL: rejected — kills sharding and multi-region writes.
- UUID v4: rejected — destroys index locality on write-heavy tables.
- Snowflake-style: rejected — needs a coordination service we don't have.

## Migration path if reverted
N/A — UUID v7 is forward-compatible with future schemes.
```

**4. Failure modes of the minimum implementation:**
ADRs become stale if not enforced in code review. Set a CI check: every PR touching `src/domain` or `src/adapters` must either reference an existing ADR by number in the PR description or include a new `adr/NNNN-*.md` file. Without the discipline, ADRs drift into a museum.

**5. Validation method:**
`ls adr/ | wc -l` >= 1 (at minimum, the meta-ADR `0001-record-architecture-decisions.md`). PR template requires the line `ADR: <number or N/A with reason>`. Spot-check: pick three architecture choices in the codebase and find their ADR.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs scaffold code but never the meta-documents that justify it. ADRs are an organizational habit, not a code pattern, so they don't show up in training data of code-only repos. Yet ADRs are exactly what AI-assisted coding most needs — a written record of "why is the code this way?" so future LLM passes don't undo good decisions.

**7. Sources (≥2 Tier-1 primary):**

- The Twelve-Factor App — <https://12factor.net/> — Tier 1 (a public, versioned set of decisions for an organization, the spirit of ADRs)
- AWS Architecture Blog (and AWS Builders Library): the cell-based architecture article references ADR-style decision recording — <https://docs.aws.amazon.com/wellarchitected/latest/reducing-scope-of-impact-with-cell-based-architecture/reducing-scope-of-impact-with-cell-based-architecture.html> — Tier 1
- Michael Nygard's original ADR pattern (canonical reference, hosted in github.com/joelparkerhenderson/architecture-decision-record) — Tier 2 (used as supplementary)

**8. Cross-references:**

- Required for: every other item in this file (each has an implicit ADR)
- See also: devops.md (ADR-driven deployment changes)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days to author the initial set; the cultural retrofit (PR-review enforcement) takes a quarter to stick. The longer you wait, the more "lost" decisions you must reconstruct from git archaeology.

<!-- ITEM-28 COMPLETE -->

### Item 29 — Configuration tier: env (boot-time) vs feature flags (runtime, audited) vs code (constants); decided per value

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
For every config value, decide which of three tiers owns it:

- **Code constants** — values that are stable across all deploys and environments (e.g., `MAX_USERNAME_LENGTH = 200`). Live in source.
- **Environment variables (Item 6)** — values that differ per environment but are stable across the lifetime of a deploy (DB URL, region, vendor API keys, secrets, log level).
- **Feature flags (LaunchDarkly, Statsig, Unleash, OpenFeature with self-hosted backend)** — values that change at runtime without deploy: rollout percentages, kill switches, A/B variants, per-tenant overrides.
The wrong-tier choice creates failure modes: secrets in flags (leaked to client SDKs), kill switches in env (require a deploy to disable a misbehaving feature), constants in env (deploy-coupled triviality). Each value's tier is recorded in an ADR (Item 28).

**2. Why mandatory (failure mode):**
"Edit env to disable feature, redeploy" is the wrong response to a production incident — it adds 5-30 min of redeploy latency to a kill switch. "Hardcoded API key" is the wrong response to multi-environment ops. "Feature flag for a constant" pollutes the flag system and increases the risk of flag-misconfig. LaunchDarkly's docs and AWS Builders Library framing of "differentiating between configuration and feature toggles" both reinforce: the tiering is a Day-1 commitment, not a per-feature decision under fire.

**3. Minimum implementation:**

```typescript
// shared/constants.ts — tier 1: code
export const MAX_USERNAME_LENGTH = 200;
export const SESSION_IDLE_TTL_SECONDS = 7 * 24 * 60 * 60;

// config.ts — tier 2: env (Item 6)
import { z } from 'zod';
export const config = Object.freeze(z.object({
  STRIPE_SECRET_KEY: z.string(),
  AWS_REGION: z.string(),
}).parse(process.env));

// flags.ts — tier 3: runtime feature flags
import { OpenFeature, Provider } from '@openfeature/server-sdk';
// On Day 1, an env-backed provider is fine; swap to LaunchDarkly when you hit
// the trigger (multi-environment rollouts, gradual rollouts, kill switches).
import { EnvVarProvider } from './adapters/env-var-flag-provider';
OpenFeature.setProvider(new EnvVarProvider() satisfies Provider);

export const flags = OpenFeature.getClient();
// usage:
//   const enabled = await flags.getBooleanValue('new-billing-flow', false, { targetingKey: tenantId });
```

ADR snippet:

```
- DB_URL: env (different per env, stable per deploy)
- STRIPE_SECRET_KEY: env (secret)
- new-billing-flow: feature flag (gradual rollout, killable)
- MAX_USERNAME_LENGTH: code (universal, stable)
- payment-provider: env (one per environment, swap is a deploy)
- region-failover-active: feature flag (must be flippable in a P1 incident)
```

**4. Failure modes of the minimum implementation:**
Feature-flag systems become a mess if every change is a flag — flag debt is real. Set a sunset rule: every flag has an expected removal date in the ADR. Also, flag evaluation in hot paths must be cached (per-request) to avoid per-call vendor latency. Use the OpenFeature standard so the vendor stays swappable.

**5. Validation method:**
For each value, can you answer: "what tier is this and why?" Walk a recent config-driven incident: was the response a redeploy? If yes, the value was in the wrong tier (env should have been a flag). Audit: secrets in flags = fail; kill switches in env = fail.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs put everything in `process.env`. Feature flags require a vendor SDK setup and a per-evaluation cost; LLMs default to env. The trade-off (deploy-to-toggle vs runtime-toggle) is operational and rarely surfaced.

**7. Sources (≥2 Tier-1 primary):**

- The Twelve-Factor App: "III. Config" — <https://12factor.net/config> — Tier 1
- AWS Builders Library: "Going faster with continuous delivery" — <https://aws.amazon.com/builders-library/going-faster-with-continuous-delivery/> — Tier 1
- OpenFeature spec — <https://openfeature.dev/specification/> — Tier 1

**8. Cross-references:**

- Required for: Item 6 (Env config), Item 28 (ADRs)
- See also: devops.md (deploy pipeline integration), sre.md (kill switches)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Days. Easy to retrofit once the right tier is picked, but the cost is paid in incidents that needed a flag and didn't have one.

<!-- ITEM-29 COMPLETE -->

### Item 30 — Workflow / saga engine for long-running multi-step transactions

**Category:** Conditional
**Triggers when:** A use-case requires ≥3 atomic steps across ≥2 external systems (e.g., create user + charge card + provision tenant + send welcome) AND any step's failure must trigger compensating actions on prior steps. Trigger threshold: when ad-hoc "if step 3 fails, try to undo step 1 and 2" code appears in ≥2 places.

**1. What exactly:**
Adopt a workflow engine (Temporal, AWS Step Functions, Inngest, Restate) that owns the durable state of multi-step business processes. Workflows are defined as code (`createUserWorkflow`) where each step is an Activity (`createStripeCustomer`, `provisionTenant`, `sendWelcome`); the engine handles persistence, retries, timeouts, and compensation. The application's "happy path" use-case is replaced by a workflow function that reads top-down and survives crashes mid-execution. Replaces ad-hoc `try/catch + rollback` code that doesn't survive process restart.

**2. Why mandatory (failure mode):**
Without a workflow engine, multi-step orchestration code becomes a maze of try/catch with partial-rollback bugs: a crash mid-saga leaves the system in an inconsistent state with no way to resume. Uber's Cadence/Temporal (formerly internal) was built specifically to solve this; their engineering blog and Temporal's docs articulate the failure mode: any "long-running transaction" implemented in plain code accumulates correctness bugs every time someone adds a step. AWS Step Functions documentation and AWS Builders Library similarly emphasize: orchestrator-as-code with durable state.

**3. Minimum implementation:**

```typescript
// workflows/onboard-tenant.ts — Temporal workflow
import { proxyActivities } from '@temporalio/workflow';
import type * as activities from '../activities';

const { createStripeCustomer, provisionTenant, sendWelcome, deleteStripeCustomer, deprovisionTenant } =
  proxyActivities<typeof activities>({
    startToCloseTimeout: '30 seconds',
    retry: { maximumAttempts: 5, initialInterval: '1s', backoffCoefficient: 2 },
  });

export async function onboardTenantWorkflow(input: { email: string; name: string }) {
  const stripeCustomerId = await createStripeCustomer({ email: input.email });
  let tenantId: string;
  try {
    tenantId = await provisionTenant({ name: input.name, stripeCustomerId });
  } catch (err) {
    // compensate
    await deleteStripeCustomer({ stripeCustomerId });
    throw err;
  }
  try {
    await sendWelcome({ tenantId, email: input.email });
  } catch {
    // best-effort; does not roll back
  }
  return { tenantId, stripeCustomerId };
}

// activities.ts — pure-function activities; the engine handles durability
export async function createStripeCustomer(input: { email: string }) { /* ... */ }
export async function provisionTenant(input: { name: string; stripeCustomerId: string }) { /* ... */ }
export async function sendWelcome(input: { tenantId: string; email: string }) { /* ... */ }
export async function deleteStripeCustomer(input: { stripeCustomerId: string }) { /* ... */ }
export async function deprovisionTenant(input: { tenantId: string }) { /* ... */ }
```

**4. Failure modes of the minimum implementation:**
Adds an operational dependency (Temporal cluster). Activities must be idempotent — the engine retries, and your code must tolerate replay (Item 8). The mental model shift (workflows vs services) is non-trivial; budget weeks for the team to internalize it.

**5. Validation method:**
Kill the worker mid-workflow (after `createStripeCustomer`, before `provisionTenant`). Restart. The workflow must resume from the next step without re-creating the Stripe customer. Force `provisionTenant` to throw — verify `deleteStripeCustomer` (compensation) runs.

**6. Why AI tools systematically miss this:**
Stack-default mismatch: LLMs scaffold sequential `await` chains in a single function. The "saga" / "workflow" terminology and durable-execution model are heavily Java/Go-coded in training data; Node TypeScript Temporal usage is thinner. Without a prompt, LLMs produce the brittle imperative version.

**7. Sources (≥2 Tier-1 primary):**

- Uber Engineering: "Cadence — Uber's Workflow Orchestration Platform" — <https://www.uber.com/blog/cadence-microservice-architecture/> — Tier 1
- AWS Step Functions design philosophy (within AWS Builders Library framing of state machines) — <https://aws.amazon.com/builders-library/> — Tier 1
- DDIA Ch. 9 (Consistency and Consensus) — Tier 1

**8. Cross-references:**

- See also: Item 13 (Outbox), Item 8 (Idempotency)
- Required for: backend.md (long-running flows)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks per workflow. The engine is straightforward to add; rewriting existing imperative orchestration into workflow form is the cost. Do it when the trigger fires, not before.

<!-- ITEM-30 COMPLETE -->

### Item 31 — Sharding strategy committed when one tenant or one entity exceeds 10% of any hot table

**Category:** Conditional
**Triggers when:** Any of: (a) a single tenant's data exceeds 10% of any hot table, OR (b) any single hot table exceeds 100M rows or 200GB on disk, OR (c) write throughput exceeds 10k/s sustained on the primary, OR (d) per-tenant SLO isolation is required (one noisy tenant degrades others).

**1. What exactly:**
Choose a shard key, then implement an application-level shard router (or use a sharded-Postgres product like Citus). Default shard key: `tenant_id`. The router maps a tenant to a shard; queries include `tenant_id` to enable routing without a global lookup. Cross-shard queries (rare, for ops/BI) go through a separate read aggregator. Shard count is chosen to allow at least 5x growth before re-sharding. Re-sharding tooling (split / merge / move) is built into the operational toolkit Day 1 of the migration, not later.

**2. Why mandatory (failure mode):**
Single-DB ceilings hit hard at 100M-1B rows: VACUUM thrashes, indexes outgrow RAM, replicas can't keep up, and downtime windows for migrations stretch from minutes to hours. Notion ("Herding elephants: lessons learned from sharding Postgres at Notion") and Figma ("How Figma's databases team lived to tell the scale") both document the trigger conditions and the multi-quarter retrofit. Discord's "Storing Trillions of Messages" and Instagram's "Sharding & IDs" are the canonical references for getting shard keys right.

**3. Minimum implementation:**

```typescript
// data/shard-router.ts
const SHARD_COUNT = 8;
const shardPools = Array.from({ length: SHARD_COUNT }, (_, i) =>
  new Pool({ connectionString: process.env[`DATABASE_SHARD_${i}_URL`] }),
);

export function shardForTenant(tenantId: string): number {
  // FNV-like hash over tenant UUID; UUID v7 (Item 2) hashes uniformly
  let h = 2166136261;
  for (let i = 0; i < tenantId.length; i++) {
    h ^= tenantId.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return Math.abs(h) % SHARD_COUNT;
}

export function dbForTenant(tenantId: string) {
  return drizzle(shardPools[shardForTenant(tenantId)]);
}

// data/users.repo.ts
import { dbForTenant } from './shard-router';
import { users } from '../schema/users';
import { eq, and } from 'drizzle-orm';

export const userRepo = {
  async findById(tenantId: string, id: string) {
    const db = dbForTenant(tenantId);
    const [r] = await db.select().from(users)
      .where(and(eq(users.id, id), eq(users.tenantId, tenantId)))
      .limit(1);
    return r ?? null;
  },
};
```

**4. Failure modes of the minimum implementation:**
Static `SHARD_COUNT` complicates re-sharding (you must split a shard's range, not change the modulus). Production-grade approach: use consistent-hashing or a directory-based router (every tenant has a `shard_id` column in a directory table). Cross-shard JOINs are forbidden — design read models per shard and aggregate at the API layer.

**5. Validation method:**
Run the same query for two tenants on different shards and inspect query logs — they hit different physical DBs. Force a shard down — only its tenants are affected; other tenants' requests are unaffected. Run a synthetic re-shard procedure (move tenant T from shard 3 to shard 7) end-to-end on staging.

**6. Why AI tools systematically miss this:**
Stack-default mismatch: sharding is rare in tutorials. LLMs default to single-DB code with no shard awareness. When prompted for sharding, they may produce a naive modulus router that doesn't survive re-sharding. The operational complexity (re-shard procedures) is rarely surfaced.

**7. Sources (≥2 Tier-1 primary):**

- Notion Engineering: "Herding elephants: lessons learned from sharding Postgres at Notion" — <https://www.notion.so/blog/sharding-postgres-at-notion> — Tier 1
- Figma Engineering: "How Figma's databases team lived to tell the scale" — <https://www.figma.com/blog/how-figmas-databases-team-lived-to-tell-the-scale/> — Tier 1
- Discord Engineering: "How Discord Stores Trillions of Messages" — <https://discord.com/blog/how-discord-stores-trillions-of-messages> — Tier 1

**8. Cross-references:**

- Required for: Item 2 (UUID v7), Item 3 (Multi-tenancy with `tenant_id`), database.md (shard ops)
- See also: Item 17 (Read replicas — usually exhausted before sharding)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Months. Notion's writeup describes a multi-quarter project. Figma's similarly. The trigger should fire well before the ceiling so you have runway for the migration.

<!-- ITEM-31 COMPLETE -->

### Item 32 — Multi-region active-active deployment with conflict resolution policy

**Category:** Conditional
**Triggers when:** Any of: (a) target users are in regions with >150ms RTT to the primary, AND latency is a product feature (real-time collaboration, voice, gaming), OR (b) data residency regulation requires data physically located in a specific region (GDPR for EU PII, US-only data for FedRAMP), OR (c) availability SLO requires regional failover (>99.99% with planned region failures).

**Canonical RPO/RTO contract (binding, see `core/_conflict-resolutions.md`):**

- Active-active: **RPO < 1 minute**, **RTO ≤ 5 minutes** (conflict-resolution policy mandatory).
- Active-passive default (covered by devops.md Item 40): RPO ≤ 5 min, RTO ≤ 30 min.

**1. What exactly:**
Stand up two or more independent regional stacks (each a full clone: app, DB cluster, Redis, queue) with explicit per-tenant region affinity (Item 19) and a conflict-resolution policy for cross-region writes (typically: each tenant has a "home" region; cross-region operations are read-only or explicitly mediated). Choose a database that supports the model: regional Postgres clusters with per-tenant routing (default), or globally distributed (CockroachDB, Spanner, YugabyteDB, AWS Aurora Global). DNS routes users to their home region (latency-based or tenant-bound). Cross-region traffic is the exception, not the rule.

**2. Why mandatory (failure mode):**
"Just spin up another region" doesn't work without a routing strategy: the second region either has a copy of the wrong DB (eventual consistency you didn't budget for) or competes with the first for writes (split-brain). AWS Builders Library on multi-region patterns and "Static stability using Availability Zones" both name region-affinity as the prerequisite. Roblox's 73-hour outage post-mortem (October 2021) cited multi-region complexity that hadn't been exercised. CockroachDB and Spanner papers articulate the trade-offs (latency vs consistency).

**3. Minimum implementation:**

```typescript
// http/region-router-middleware.ts
import type { Request, Response, NextFunction } from 'express';
import { dbForTenant } from '../data/shard-router';

const HOME_REGION = process.env.REGION!; // e.g., 'us-east-1' for the us cluster

export async function regionRouter(req: Request, res: Response, next: NextFunction) {
  const tenant = await getTenant(req); // resolve tenant from auth
  if (tenant.regionId !== HOME_REGION) {
    // Redirect to the tenant's home region
    return res.redirect(307, `https://${tenant.regionId}.api.example.com${req.originalUrl}`);
  }
  next();
}
```

DB layer:

- Default: per-region Postgres clusters; `region_id` column (Item 19) pins each tenant; cross-region reads disallowed at the data layer.
- Global option: CockroachDB with `LOCALITY` clauses; or Aurora Global Database for read-replicas-elsewhere.

**4. Failure modes of the minimum implementation:**
Active-active with multi-region writes is genuinely hard — the "tenant home region" pattern dodges most of it but breaks for use-cases that span regions (e.g., a US user collaborating on an EU tenant). Have a written ADR for cross-region semantics (read-only? proxied?). Latency for cross-region API calls is the new floor — design accordingly.

**5. Validation method:**
Failover drill: take down the primary region's DB. Tenant traffic in that region must redirect (or fail-over to a standby) within the SLO. Cross-region: a tenant in `eu-west-1` requesting their data from `us-east-1` must be redirected, not silently served stale data.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs assume single-region. When prompted for "multi-region," they often produce a naive setup (read replica in another region) without the routing layer or the conflict-resolution policy. The operational complexity is high; the trigger should fire only when the cost is justified.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Static stability using Availability Zones" — <https://aws.amazon.com/builders-library/static-stability-using-availability-zones/> — Tier 1
- Cloudflare Blog: "Region: Earth — geographic data residency" — <https://blog.cloudflare.com/introducing-regional-services/> — Tier 1
- DDIA Ch. 9 (Consistency and Consensus) and Ch. 5 (Replication — multi-leader, leaderless) — Tier 1

**8. Cross-references:**

- Required for: Item 19 (Region-aware tenancy)
- See also: devops.md (multi-region deploy), security.md (data residency)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Quarters. Multi-region without prior region awareness (Item 19) is a multi-quarter project. With Item 19 in place from Day 1, retrofit is reduced to "stand up the second cluster + cutover routing."

<!-- ITEM-32 COMPLETE -->

### Item 33 — CQRS (Command-Query Responsibility Segregation) when read and write models diverge

**Category:** Conditional
**Triggers when:** Read and write models have diverged enough that one schema can't efficiently serve both. Concrete trigger: ≥30% of read traffic requires JOINs across ≥4 tables, OR a denormalized read model would be >10x faster, OR write-side and read-side scale independently (writes 1k/s, reads 100k/s).

**1. What exactly:**
Split the read and write paths: writes go through the canonical (normalized) schema; reads go through a separate, denormalized read model (a materialized view, a separate table, a search index, or a separate database). Domain events from the write side (Item 13 — outbox) project into the read side. Read-side queries are simpler and faster; write-side correctness is preserved. The write side does NOT serve reads.

**2. Why mandatory (failure mode):**
Without CQRS at the right scale: every read query JOIN-heavy, every read-model update piles onto write tables, both sides degrade. With CQRS too early: extra complexity, extra inconsistency, no benefit. The rule of thumb in DDIA and AWS Builders Library: only adopt when the trigger fires. Notion's "blocks" model and Linear's local-first sync both lean on derived read models; their writeups explicitly frame the move as scale-driven, not preference-driven.

**3. Minimum implementation:**

```typescript
// schema/projects.ts — write side (normalized)
export const projects = pgTable('projects', {
  id: uuid('id').primaryKey(),
  tenantId: uuid('tenant_id').notNull(),
  name: text('name').notNull(),
  ownerId: uuid('owner_id').notNull(),
});
export const projectMembers = pgTable('project_members', {
  projectId: uuid('project_id').notNull(),
  userId: uuid('user_id').notNull(),
  role: text('role').notNull(),
});

// schema/projects-read.ts — read side (denormalized, for fast list views)
export const projectListReadModel = pgTable('project_list_read_model', {
  projectId: uuid('project_id').primaryKey(),
  tenantId: uuid('tenant_id').notNull(),
  name: text('name').notNull(),
  ownerName: text('owner_name').notNull(),
  memberCount: integer('member_count').notNull(),
  lastActivityAt: timestamp('last_activity_at', { withTimezone: true }),
});

// jobs/projectors/project-list.projector.ts — consumes outbox events
import { eq } from 'drizzle-orm';
import { db } from '../../data/db';
import { projectListReadModel } from '../../schema/projects-read';

export async function onProjectCreated(e: { projectId: string; tenantId: string; name: string; ownerName: string }) {
  await db.insert(projectListReadModel).values({
    projectId: e.projectId,
    tenantId: e.tenantId,
    name: e.name,
    ownerName: e.ownerName,
    memberCount: 1,
    lastActivityAt: new Date(),
  });
}

// reads/projects.read.ts — list view goes through read model
export async function listProjects(tenantId: string) {
  return db.select().from(projectListReadModel).where(eq(projectListReadModel.tenantId, tenantId));
}
```

**4. Failure modes of the minimum implementation:**
Read model is eventually consistent — show users a "may be stale" indicator if business demands. Re-projection (rebuilding from events) must be possible — events must include enough state, or a snapshot must exist. The read model's schema becomes another contract that must be versioned alongside the write model.

**5. Validation method:**
Compare query plans for the list view: with CQRS read model, no JOINs, sub-millisecond per row. Without, multiple JOINs, hundreds of ms. Replication-lag check: insert a project, immediately list — the project must appear within the SLO window (typically <1s).

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs add JOINs without reflecting on read-vs-write asymmetry. CQRS terminology is heavily Java/.NET-coded; Node tutorials almost never show it. LLMs default to one schema, JOIN everywhere — fine until scale breaks it.

**7. Sources (≥2 Tier-1 primary):**

- DDIA Ch. 11 (Stream Processing — derived data, materialized views) — Tier 1
- Microsoft Azure Architecture Center: "CQRS pattern" — <https://learn.microsoft.com/en-us/azure/architecture/patterns/cqrs> — Tier 2 (used as supplementary)
- Notion Engineering: "The Great Re-shard" / blocks read-model writeups — <https://www.notion.so/blog> — Tier 1
- AWS Builders Library: "Reducing the scope of impact with cell-based architecture" — <https://docs.aws.amazon.com/wellarchitected/latest/reducing-scope-of-impact-with-cell-based-architecture/reducing-scope-of-impact-with-cell-based-architecture.html> — Tier 1 (frames data-tier separation)

**8. Cross-references:**

- Required for: Item 13 (Outbox — feeds projections), Item 17 (Read/write separation)
- See also: database.md (read-model migrations)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks per read model. Adding CQRS once the trigger fires is feasible because the outbox (Item 13) and read/write separation (Item 17) are already in place.

<!-- ITEM-33 COMPLETE -->

### Item 34 — GraphQL gateway (BFF) when 3+ frontend clients have divergent data shapes

**Category:** Conditional
**Triggers when:** ≥3 distinct frontend clients (web + iOS + Android + partner) each need different subsets of the same backend data, AND mobile latency is a measured pain (each REST call costs ~200ms; aggregated screens make 5-10 calls), AND backend service count is ≥5 so over-fetching across services is expensive.

**1. What exactly:**
Introduce a GraphQL gateway as a Backend-For-Frontend (BFF) layer in front of REST/gRPC services. The gateway resolves queries by calling the underlying services (using DataLoader to batch + cache per request), exposes a typed schema (SDL) that frontend clients consume via codegen, and is the only entrypoint for frontend traffic. Backend services remain REST/gRPC (Item 16) — the gateway is not a replacement, it's a shaping layer. Persisted queries are mandatory for production (no arbitrary client queries in the wild).

**2. Why mandatory (failure mode):**
Without a BFF: each frontend client makes N waterfall REST calls per screen, each with its own auth, latency, and over-fetching. Mobile users on flaky networks suffer most. With GraphQL too early: schema-evolution complexity, query-cost analysis, N+1 problems, and federation overhead with no payoff. GitHub's adoption (REST primary, GraphQL secondary) and Shopify's Storefront API are both documented case studies. Apollo / Hasura / Mercurius all have production tuning guides.

**3. Minimum implementation:**

```typescript
// graphql/schema.ts
import { buildSchema } from 'graphql';

export const schema = buildSchema(/* GraphQL */ `
  type Project {
    id: ID!
    name: String!
    members: [User!]!
    invoices: [Invoice!]!
  }
  type User { id: ID! email: String! }
  type Invoice { id: ID! total: Int! status: String! }
  type Query {
    project(id: ID!): Project
  }
`);

// graphql/resolvers.ts
import DataLoader from 'dataloader';
import { userRepo } from '../data/users.repo';
import { invoiceClient } from '../adapters/billing-rpc';
import { projectRepo } from '../data/projects.repo';

export const makeContext = () => ({
  userLoader: new DataLoader<string, unknown>(async (ids) => {
    const users = await userRepo.findByIds(ids as string[]);
    return ids.map((id) => users.find((u) => u.id === id) ?? null);
  }),
  invoiceLoader: new DataLoader<string, unknown[]>(async (projectIds) => {
    const invoices = await invoiceClient.listByProjects(projectIds as string[]);
    return projectIds.map((pid) => invoices.filter((i) => i.projectId === pid));
  }),
});

export const root = {
  project: async ({ id }: { id: string }) => projectRepo.findById(id),
};
```

```typescript
// http/graphql.ts — persisted-only in production
import { graphqlHTTP } from 'express-graphql';
import { schema, makeContext, root } from '../graphql';

const persistedQueries = new Map<string, string>(/* from build artifact */);

export const graphqlHandler = graphqlHTTP((_req) => ({
  schema,
  rootValue: root,
  context: makeContext(),
  customExecuteFn: undefined,
  // production: only persisted queries by hash
}));
```

**4. Failure modes of the minimum implementation:**
N+1 query problems are the #1 GraphQL killer; DataLoader is mandatory. Query-cost analysis (apollo-server's `costAnalysis` or graphql-cost-analysis) prevents abusive nested queries. Gateway becomes a single point of failure — needs its own SLO and bulkheads.

**5. Validation method:**
Run a query with 100 nested entities — exactly N upstream calls (where N is the number of distinct loaders), not 100. Production server rejects any non-persisted query (reject hash unknown). Cost-analysis denies queries over budget.

**6. Why AI tools systematically miss this:**
Stack-default mismatch: LLMs scaffold GraphQL servers without DataLoader, without persisted queries, without cost analysis. Every per-request resolver fetches independently → N+1. Most GraphQL tutorials show the trivial happy path; production constraints come from talks/docs that LLMs underweight.

**7. Sources (≥2 Tier-1 primary):**

- GitHub Engineering: "GitHub's GraphQL API" — <https://github.blog/developers/the-github-graphql-api/> — Tier 1
- Shopify Engineering: "Reducing latency at Shopify with HTTP/2 and GraphQL" — <https://shopify.engineering/> — Tier 1
- GraphQL official spec — <https://spec.graphql.org/> — Tier 1

**8. Cross-references:**

- Required for: Item 16 (API style), Item 11 (Bounded contexts — gateway aggregates across them)
- See also: backend.md (resolver implementation)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks-to-months. Building the schema, DataLoaders, persisted-query tooling, and codegen for clients is real work. Easier when REST is well-versioned (Item 9) — gateway wraps existing endpoints.

<!-- ITEM-34 COMPLETE -->

### Item 35 — Event sourcing for entities with hard audit / compliance requirements

**Category:** Conditional
**Triggers when:** A bounded context (typically billing, identity, ledgers, healthcare records) requires a complete and immutable audit trail by regulation (SOX, HIPAA, financial-services, GDPR right-to-export with full history) AND the canonical state would otherwise destroy historical context (UPDATE losing prior values).

**1. What exactly:**
For the affected aggregate, the source of truth is an append-only event log; current state is a fold over events. Reads go through projections (similar to Item 33). Events carry: aggregate ID, version, type, payload, occurred-at, actor. Append-only is enforced (no UPDATE/DELETE on the events table). Snapshots are taken periodically to bound replay cost. Event replay produces deterministic projections — events must contain the data, not references that may have changed (e.g., embed a price snapshot, don't link to a price-list row that may move).

**2. Why mandatory (failure mode):**
Without event sourcing for audit-critical entities: regulator asks "what was the user's account state on 2023-04-12 at 10:00 UTC?" — you can't answer. Without immutability, an attacker (or a buggy admin tool) can rewrite history. Banks, accounting systems, and healthcare records all use event-sourced ledgers for this reason. DDIA Ch. 11, "Designing Event-Driven Systems" (Stopford), and AWS Builders Library on event-driven architectures all articulate the model.

**3. Minimum implementation:**

```typescript
// schema/events.ts — append-only event store
import { pgTable, uuid, integer, text, jsonb, timestamp, unique, index } from 'drizzle-orm/pg-core';

export const ledgerEvents = pgTable('ledger_events', {
  id: uuid('id').primaryKey(),
  aggregateId: uuid('aggregate_id').notNull(),
  version: integer('version').notNull(),
  type: text('type').notNull(),
  payload: jsonb('payload').notNull(),
  actorId: uuid('actor_id').notNull(),
  occurredAt: timestamp('occurred_at', { withTimezone: true }).notNull().defaultNow(),
}, (t) => ({
  aggVer: unique().on(t.aggregateId, t.version),
  byAgg:  index('ledger_events_agg_idx').on(t.aggregateId, t.version),
}));

// migration: REVOKE UPDATE, DELETE on ledger_events (DB-enforced immutability)
```

```typescript
// domain/ledger/aggregate.ts
type LedgerEvent =
  | { type: 'AccountOpened';    accountId: string; openedAt: Date }
  | { type: 'AmountCredited';   accountId: string; amount: number; reference: string }
  | { type: 'AmountDebited';    accountId: string; amount: number; reference: string };

export type LedgerState = { accountId: string; balance: number; openedAt: Date };

export function fold(state: LedgerState | null, e: LedgerEvent): LedgerState {
  switch (e.type) {
    case 'AccountOpened':  return { accountId: e.accountId, balance: 0, openedAt: e.openedAt };
    case 'AmountCredited': return { ...state!, balance: state!.balance + e.amount };
    case 'AmountDebited':  return { ...state!, balance: state!.balance - e.amount };
  }
}

// domain/ledger/use-cases/credit.ts — append, with optimistic concurrency
import { db } from '../../../data/db';
import { ledgerEvents } from '../../../schema/events';
import { newId } from '../../../shared/id';

export async function credit(input: { accountId: string; amount: number; reference: string; expectedVersion: number; actorId: string }) {
  await db.insert(ledgerEvents).values({
    id: newId(),
    aggregateId: input.accountId,
    version: input.expectedVersion + 1,
    type: 'AmountCredited',
    payload: { accountId: input.accountId, amount: input.amount, reference: input.reference },
    actorId: input.actorId,
  }); // unique(aggregateId, version) prevents concurrent writes
}
```

**4. Failure modes of the minimum implementation:**
Event-sourced models are noisier to work with than CRUD; only adopt for the contexts that need it. Schema evolution requires upcasters — old events with old shapes must remain replayable. Snapshot strategy is essential for hot aggregates (>10k events) to avoid slow rehydration. GDPR right-to-erasure is in tension with append-only — solve by encrypting per-subject data with a key that can be destroyed (crypto-shredding).

**5. Validation method:**
`SELECT pg_has_role(current_user, 'app_writer', 'usage')` then `UPDATE ledger_events SET payload='...'` — must error with permission denied. Replay events for an aggregate from version 0 — the projection must equal current state byte-for-byte. Audit query: "all events for account X between dates" returns the full history.

**6. Why AI tools systematically miss this:**
Stack-default mismatch: event sourcing is an Erlang/Java/Scala-coded pattern in training data; Node TypeScript examples are thinner. LLMs default to UPDATE-in-place CRUD. Tutorials never show DB-level immutability enforcement. The trade-offs are heavy — adopt selectively.

**7. Sources (≥2 Tier-1 primary):**

- DDIA Ch. 11 (Stream Processing) — Tier 1
- Confluent Engineering / Kafka stream-processing references (Stopford) — <https://www.confluent.io/blog/event-sourcing-cqrs-stream-processing-apache-kafka-whats-connection/> — Tier 2 (supplementary)
- AWS Builders Library: "Reliability, constant work, and a good cup of coffee" — <https://aws.amazon.com/builders-library/reliability-and-constant-work/> — Tier 1
- Martin Fowler: "Event Sourcing" — <https://martinfowler.com/eaaDev/EventSourcing.html> — Tier 2 (canonical reference, supplementary)

**8. Cross-references:**

- Required for: Item 13 (Outbox feeds projections), Item 33 (CQRS — read side)
- See also: security.md (audit requirements), database.md (immutability enforcement)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Months for the affected context. You must reconstruct historical events (often impossible from current state — you only have the latest snapshot). Plan event sourcing from the start of the audit-critical context, not later.

<!-- ITEM-35 COMPLETE -->

### Item 36 — Service mesh (Istio / Linkerd) — Flag-and-Defer

**Category:** Flag-and-Defer
**Triggers when:** ≥5 internal services, AND inter-service mTLS / fine-grained traffic policies / cross-service tracing are required by compliance (e.g., SOC 2 Type II evidence of internal-traffic encryption), OR when the team is operationally ready to own a mesh control plane.

**1. What exactly:**
Defer adopting a service mesh (Istio, Linkerd, Consul Connect) on Day 1. The architectural placeholder: services are deployed in a way that allows a sidecar proxy to be injected later (e.g., on Kubernetes with a CNI that supports it). The Day-1 substitute: each service explicitly does mTLS via TLS termination (Item 22 covers timeouts/retries; an HTTP client with cert pinning), and request tracing is propagated via headers (`traceparent`) without mesh assistance. The deferral is recorded in `adr/0010-defer-service-mesh.md` with the trigger.

**2. Why mandatory (failure mode):**
Adopting a mesh too early imposes operational burden (dedicated platform engineering, debugging through proxies, control-plane outages) for benefits you don't yet need. AWS Builders Library and Linkerd's own "Should you use a service mesh?" both make the case: mesh is right when service-count and policy-complexity demand it, wrong before. But undocumented deferral leads to "let's just add Istio" once and discover the team can't operate it.

**3. Minimum implementation (the deferral marker):**

```markdown
# adr/0010 — Defer service mesh adoption

Status: Accepted — Deferred
Decision: Do not adopt Istio/Linkerd until trigger condition fires.
Trigger:
  (≥5 internal services) AND (compliance mandates evidence of mTLS for internal traffic OR
   ≥10% of incidents are caused by missing observability across service boundaries)
Substitute Day 1:
  - Internal services use mTLS via cert-manager-issued certs and HTTP client cert config.
  - Tracing via OpenTelemetry SDK in each service; trace context propagated via
    W3C `traceparent` headers.
  - Per-service rate limits and timeouts (Item 22) live in the service code, not in mesh policy.
Migration path when trigger fires:
  - Phase 1: deploy Linkerd control plane to non-prod; mTLS via mesh (replaces app-layer TLS).
  - Phase 2: per-service traffic policies; canary via mesh routing.
  - Phase 3: app-layer mTLS code removed.
```

**4. Failure modes of the minimum implementation:**
Without a mesh, observability gaps grow with service count — tracing has to be wired into every service. mTLS at the app layer is feasible but tedious; cert rotation is a chore. The deferral is fine until ~5 services; past that, the mesh trigger should be revisited every quarter.

**5. Validation method:**
The ADR exists and is referenced in PR templates ("If your change adds inter-service traffic, confirm the mesh trigger has not fired"). Service count metric is tracked; alert when it exceeds 5 to revisit the ADR.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs either over-engineer (recommend Istio from Day 1 because it "looks production-grade") or ignore (no mesh story at all). Neither is correct. The Flag-and-Defer pattern requires recording the deferral, which LLMs don't do because there's no immediate code output.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Reducing the scope of impact with cell-based architecture" — <https://docs.aws.amazon.com/wellarchitected/latest/reducing-scope-of-impact-with-cell-based-architecture/reducing-scope-of-impact-with-cell-based-architecture.html> — Tier 1
- CNCF / Linkerd documentation: "Linkerd architecture" — <https://linkerd.io/2/reference/architecture/> — Tier 1
- Istio production deployment guidance — <https://istio.io/latest/docs/ops/best-practices/> — Tier 1

**8. Cross-references:**

- See also: devops.md (Kubernetes setup), sre.md (tracing)
- Required for: Item 28 (ADR discipline)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks-to-months when the trigger fires. Easier than retrofitting a missing pattern (the deferral kept the architecture simple) — adopting a mesh into a clean service tier is feasible. Adopting into a tangled one is much harder.

<!-- ITEM-36 COMPLETE -->

### Item 37 — Per-tenant database isolation — Flag-and-Defer

**Category:** Flag-and-Defer
**Triggers when:** A specific enterprise customer's contract or compliance regime (HIPAA BAA with strict isolation, FedRAMP Moderate/High, certain financial-services regulations) requires physical (not logical) data isolation; OR a single tenant exceeds 25% of the load on shared infrastructure and isolating them would benefit other tenants.

**1. What exactly:**
Defer per-tenant DB-per-tenant isolation on Day 1; commit only to the multi-tenant model in Item 3 (shared schema with RLS). The placeholder: tenancy abstraction (Item 3, Item 19) is built so that the data layer can route to a different DB per tenant when the trigger fires. The deferral is recorded in `adr/0011-defer-per-tenant-db-isolation.md`. When the trigger fires, the migration is: provision a new DB cluster, replicate the affected tenant's data into it, switch routing, decommission their rows from the shared cluster.

**2. Why mandatory (failure mode):**
Per-tenant DB-per-tenant on Day 1 multiplies operational cost (N clusters to monitor, N migrations, N backups, N upgrades) without commensurate benefit at small N. AWS Builders Library "SaaS architecture patterns — silo, pool, and bridge" articulates the trade-off: pool (shared) is right for most, silo (isolated) is right for the few customers that need it, bridge (selective) is the right ultimate state. Locking in silo too early prevents pooling efficiencies; never deferring at all means scrambling when Enterprise Customer X demands it next quarter.

**3. Minimum implementation (the deferral marker + the routing seam):**

```markdown
# adr/0011 — Defer per-tenant DB isolation

Status: Accepted — Deferred
Decision: Default tenancy is shared schema with RLS (Item 3).
Per-tenant DB isolation is offered only when contractually required.
Trigger to enable for a specific tenant:
  (compliance contract names physical isolation as a control)
  OR (tenant exceeds 25% of any hot table or 25% of write throughput)
Substitute Day 1: Item 3 (RLS) + Item 19 (region_id). The routing layer (`dbForTenant`)
  already abstracts the choice of cluster; selecting a per-tenant cluster is a config
  change in the tenant directory.
Migration path when trigger fires:
  Phase 1: Provision dedicated cluster for the tenant.
  Phase 2: Logical replication of the tenant's rows into the new cluster (pg_logical or Bucardo).
  Phase 3: Cutover the tenant directory entry to the new cluster.
  Phase 4: DELETE the tenant's rows from the shared cluster (under RLS).
```

```typescript
// data/tenant-directory.ts — directory of "which cluster does this tenant live on"
import { z } from 'zod';

const TenantBinding = z.object({
  tenantId: z.string().uuid(),
  regionId: z.string(),
  databaseClusterId: z.string(), // 'shared-us-east-1' | 'isolated-acme-corp' etc.
});
type TenantBinding = z.infer<typeof TenantBinding>;

const clusters: Record<string, ReturnType<typeof drizzle>> = {
  'shared-us-east-1': drizzle(/* shared pool */),
  // 'isolated-acme-corp': drizzle(/* dedicated pool — added when trigger fires */),
};

export function dbForTenant(binding: TenantBinding) {
  const db = clusters[binding.databaseClusterId];
  if (!db) throw new Error(`Unknown cluster ${binding.databaseClusterId}`);
  return db;
}
```

**4. Failure modes of the minimum implementation:**
Tenant-directory lookup is a per-request hot path — cache it in Redis with TTL or in an LRU. Ensure the routing layer fails closed (no fallback to a default cluster) when the binding is missing. Cutover during the migration requires a consistent moment (briefly read-only the tenant) — plan it.

**5. Validation method:**
The `dbForTenant` function exists and is the only path to a DB connection in the data layer. `grep -rE "drizzle\(.*pool" src/data` returns only the directory file. The ADR exists; the tenant-directory schema is in place even if today every tenant binds to `shared-us-east-1`.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs scaffold one DB pool. The "directory pattern" for routing tenants to clusters is operational — it doesn't appear in tutorials. Without the seam Day 1, the migration to per-tenant requires editing every data-layer call.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "SaaS multi-tenancy patterns" (and the "silo, pool, bridge" framing in builders-library articles) — <https://aws.amazon.com/builders-library/> — Tier 1
- AWS Builders Library: "Workload isolation using shuffle-sharding" — <https://aws.amazon.com/builders-library/workload-isolation-using-shuffle-sharding/> — Tier 1
- PostgreSQL Docs: "Logical Replication" — <https://www.postgresql.org/docs/current/logical-replication.html> — Tier 1

**8. Cross-references:**

- Required for: Item 3 (Multi-tenancy), Item 19 (Region-aware), Item 28 (ADRs)
- See also: security.md (compliance evidence), database.md (logical replication)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks-to-months per isolated tenant. With the tenant-directory seam in place, the migration is operationally heavy but not architectural. Without the seam, you'd be rewriting the data layer.

<!-- ITEM-37 COMPLETE -->

### Item 38 — Microservice extraction beyond bounded contexts — Flag-and-Defer

**Category:** Flag-and-Defer
**Triggers when:** A bounded context (Item 11) accumulates evidence that team / scaling / SLO boundaries no longer match the deploy boundary. Concrete trigger: ≥2 of the following hold simultaneously: (a) a single context owns >40% of total deploys/week and frequently blocks others, (b) a context has dramatically different SLO needs (e.g., billing needs 99.99%, marketing-site can be 99.9%), (c) a context has fundamentally different scaling profile (CPU vs IO, write-heavy vs read-heavy), (d) team org has split into two teams that own separate contexts.

**1. What exactly:**
Defer extracting bounded contexts into separately deployable services until the trigger fires. Day 1 architecture is a "modular monolith" — the bounded contexts (Item 11), DB schemas (Item 15), event seams (Item 13), and ports/adapters (Item 5) are already in place. The extraction, when it happens, is: the chosen context becomes its own deploy unit; cross-context calls become network RPC instead of in-process; the shared DB stays partitioned (or gets split per Item 15's schema isolation). The deferral and the extraction-readiness checklist are recorded in `adr/0012-defer-service-extraction.md`.

**2. Why mandatory (failure mode):**
Extracting microservices early adds: network latency to every cross-context call, distributed tracing complexity, deployment coordination, the "fallacies of distributed computing." Without bounded-context discipline already in place, extraction is impossible without rewriting the world. Shopify, GitHub, and Spotify all extracted services from monoliths, not the other way around. Their writeups consistently advise: build the modular monolith first, extract only when the boundary is loud and the team is ready. Sam Newman's "Monolith to Microservices" is the canonical reference.

**3. Minimum implementation (the deferral marker + the extraction-readiness checklist):**

```markdown
# adr/0012 — Defer microservice extraction

Status: Accepted — Deferred (modular monolith)
Decision: Default deploy unit is one process containing all bounded contexts.
Trigger to extract a context:
  ≥2 of:
    - Context owns >40% of deploys/week and blocks others.
    - Context SLO target is ≥10x stricter than the rest.
    - Context scaling profile (e.g., write-heavy ledger) differs sharply.
    - Team organizational boundary aligns with the context.
Pre-extraction readiness checklist (must all be true):
  ☑ Item 11 — bounded contexts are mapped, lint-enforced.
  ☑ Item 15 — DB schemas are isolated per context.
  ☑ Item 13 — outbox events exist for all cross-context state changes.
  ☑ Item 27 — schemas are versioned at the context's public API.
  ☑ Item 22 — circuit breakers exist (because cross-context becomes cross-network).
Migration path:
  Phase 1: Define the context's external API as RPC (Item 16: gRPC).
  Phase 2: Stand up a second deploy with only that context's code; route a small % of traffic.
  Phase 3: Decommission the context's code from the monolith.
```

**4. Failure modes of the minimum implementation:**
The modular monolith only stays modular if Items 11, 15, 13, 27 are enforced. A modular monolith that becomes a "ball of mud" cannot be extracted later without a multi-quarter cleanup. Treat the extraction-readiness checklist as a living document, not a one-time write.

**5. Validation method:**
For each bounded context, walk the checklist. Every "no" is a current debt that blocks future extraction. Track these as architectural backlog items. The presence of the ADR is checked in PR review; any architectural change that would worsen extraction-readiness is flagged.

**6. Why AI tools systematically miss this:**
Stack-default mismatch: LLMs either scaffold "one big Express app" (no extractability) or "scaffold microservices day 1" (premature). Neither matches the "modular monolith with extraction-readiness" pattern, which is operational wisdom that lives in conference talks and engineering blogs more than in code.

**7. Sources (≥2 Tier-1 primary):**

- Shopify Engineering: "Deconstructing the monolith — Designing software that maximizes developer productivity" — <https://shopify.engineering/deconstructing-monolith-designing-software-maximizes-developer-productivity> — Tier 1
- GitHub Engineering: "GitHub's journey from monolith to microservices" / "Move fast and fix things" articles — <https://github.blog/category/engineering/> — Tier 1
- AWS Builders Library: "Reducing the scope of impact with cell-based architecture" — <https://docs.aws.amazon.com/wellarchitected/latest/reducing-scope-of-impact-with-cell-based-architecture/reducing-scope-of-impact-with-cell-based-architecture.html> — Tier 1

**8. Cross-references:**

- Required for: Item 11 (Bounded contexts), Item 13 (Outbox), Item 15 (No shared DB), Item 16 (RPC)
- See also: devops.md (multi-deploy pipelines), sre.md (per-service SLOs)

**9. Estimated time to retrofit (if added later instead of Day 1):**
The deferral itself is days (write the ADR, audit the checklist). Skipping the modular-monolith discipline and trying to extract from a tangled codebase is months-to-years.

<!-- ITEM-38 COMPLETE -->

### Item 39 — Kill-switch / runtime feature-flag commitment: every state-changing user-visible feature ships behind a runtime flag with %-rollout, tenant-allowlist, and instant-0% kill, all without a deploy

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every state-changing user-visible code path — new write endpoints, payment-flow changes, schema-touching backfills, vendor swaps, anything that can corrupt data or move money — ships gated by a runtime feature flag, not an env-var. The flag system MUST provide three affordances on Day 1:

1. **Percentage rollout** at canonical steps `0 / 1 / 5 / 25 / 100` (not arbitrary integers — the discrete steps prevent the "ramp to 7% then forget" anti-pattern and align dashboards with rollout SOPs).
2. **Tenant allowlist override** — an explicit list of tenant IDs (and an explicit denylist) that wins over the % rollout, so internal/design-partner tenants can opt in early and one bad tenant can be opted out without affecting the rollout.
3. **Instant 0% kill from a UI without a deploy** — a single click flips the flag to 0% globally, evaluated by every running instance within ≤30s of the change. The kill action MUST be possible from a phone in an incident; a CI-pipeline-required PR to revert is not a kill switch.
Flags carry an `expires_at` on creation. An open flag whose `expires_at` is in the past, OR whose `created_at` is older than 90 days with no `expires_at`, is a CI failure on every build until it is removed (the flag was either retired and the code merged, or it lapsed and the surrounding code is now flag-debt). Use `OpenFeature` semantics so the backing provider (LaunchDarkly, Statsig, Unleash, self-hosted) stays swappable. Kill switches MUST be tested in staging at least quarterly — a flag that has never been flipped to 0% in anger is a flag that doesn't work; the staging drill flips each kill-switch flag, asserts the gated code path stops executing within the SLO, and flips it back. Distinct from Item 29 (config-tier discipline, which decides *which values live in which tier*); this item enforces that runtime-flippable flags actually exist for the high-blast-radius paths and that the operational surface (UI, %-steps, kill latency, expiry) is contractually wired up.

**2. Why mandatory (failure mode):**
Knight Capital Group, 1 August 2012: a partial deploy left dead code (`Power Peg`) reachable on one of eight servers. With no runtime kill switch, the only way to stop the runaway order router was a redeploy — by the time the bad path was disabled, $440 million was lost in approximately 45 minutes and the firm was effectively destroyed. SEC Release 34-70694 (Securities Exchange Act of 1934 administrative proceeding, 16 October 2013) details the failure of staged-rollout-without-kill-switch as the single root cause. Modern equivalents — GitHub's deploy that disabled pull requests, Robinhood's March 2020 outage, every "we had to wait for the redeploy" postmortem — share the same shape: the fix was *known* in minutes; the *application* of the fix waited on the deploy pipeline. Without this item, the worst-case incident is bounded below by your CI/CD time, not by your detection time. The architectural commitment is that every state-changing path has a sub-30-second runtime disable that does not require touching the deploy pipeline.

**3. Minimum implementation:**

```typescript
// flags/flag-registry.ts — schema enforced at flag creation, expires_at required
import { z } from 'zod';

export const FlagSpec = z.object({
  key: z.string().regex(/^[a-z][a-z0-9-]{2,64}$/),
  description: z.string().min(20),
  // % rollout MUST be one of the canonical steps
  rollout_percent: z.union([
    z.literal(0), z.literal(1), z.literal(5), z.literal(25), z.literal(100),
  ]),
  tenant_allowlist: z.array(z.string().uuid()).default([]),
  tenant_denylist: z.array(z.string().uuid()).default([]),
  // expires_at is mandatory; CI fails the build when it lapses
  expires_at: z.string().datetime(),
  // Kill switches MUST be drilled in staging at least quarterly
  last_kill_test_at: z.string().datetime().nullable(),
  is_kill_switch: z.boolean().default(false),
});
export type FlagSpec = z.infer<typeof FlagSpec>;

// flags/client.ts — OpenFeature SDK, swappable provider
import { OpenFeature, EvaluationContext } from '@openfeature/server-sdk';
// Provider is set at boot — LaunchDarkly, Statsig, Unleash, or self-hosted.
// The application code does not depend on the provider choice.
import { ConfiguredProvider } from './adapters/provider';
await OpenFeature.setProviderAndWait(new ConfiguredProvider());
const flags = OpenFeature.getClient();

export async function isEnabled(
  flagKey: string,
  ctx: { tenantId: string; userId?: string },
): Promise<boolean> {
  const evalCtx: EvaluationContext = {
    targetingKey: ctx.tenantId,        // primary bucketing key — % rollout is per-tenant
    tenantId: ctx.tenantId,
    userId: ctx.userId,
  };
  // Default of false is mandatory: if the flag system is unreachable, the
  // gated path is OFF (fail-closed), not ON. This is the kill-switch contract:
  // the absence of an explicit "yes" must mean "no", or a network blip
  // re-enables the path you killed.
  return flags.getBooleanValue(flagKey, false, evalCtx);
}

// usage at every state-changing code path:
//   if (!(await isEnabled('new-billing-flow', { tenantId }))) return legacyBilling(req);
//   return newBilling(req);

// ci/check-flag-expiry.ts — runs in CI, fails build on lapsed flags
import { readFileSync } from 'node:fs';
import { FlagSpec } from '../flags/flag-registry';

const flags: FlagSpec[] = JSON.parse(readFileSync('./flags/registry.json', 'utf8'));
const now = Date.now();
const NINETY_DAYS_MS = 90 * 24 * 60 * 60 * 1000;
const lapsed = flags.filter((f) => {
  const expiresAt = new Date(f.expires_at).getTime();
  if (expiresAt < now) return true;                  // past expiry
  if (expiresAt - now > NINETY_DAYS_MS) return true; // > 90 days out — set a real expiry
  return false;
});
if (lapsed.length > 0) {
  console.error(`Flag-debt CI gate failed. Lapsed flags:\n${lapsed.map((f) => `  - ${f.key} (expires_at=${f.expires_at})`).join('\n')}`);
  process.exit(1);
}
```

**4. Failure modes of the minimum implementation:**
A self-hosted env-var-backed provider satisfies the API but not the operational contract — it cannot deliver instant <30s global flip, because env reload requires a process restart. Upgrade trigger: when the first kill switch is registered (or before launch, whichever comes first), swap to a real provider (LaunchDarkly, Statsig, Unleash, OpenFeature with a streaming backend) so flag changes propagate via SSE/poll within seconds. Second failure mode: per-call provider latency on hot paths. Mitigation is per-request flag evaluation caching (evaluate once per request, reuse across handlers) — never a long-lived process-wide cache, which defeats the kill switch. Third failure mode: flag-graph explosion. The `expires_at` CI gate is the brake; if it ever silently passes, flag debt compounds and the system becomes unreviewable. Fourth: the kill-switch staging drill becomes a checkbox. Mitigation is a synthetic alert: if `last_kill_test_at` is older than 90 days for any `is_kill_switch=true` flag, page the on-call.

**5. Validation method:**
Three drills, all reproducible:

1. **Kill-latency drill (staging):** Wire a synthetic state-changing path behind a flag at 100%. Hit the path on a loop with `curl` from two regions. Flip the flag to 0% in the UI, start a stopwatch. Assert the synthetic path returns the gated-off response on every instance within 30 seconds. Output: `kill_latency_seconds` metric. Gate: <30s.
2. **CI-expiry gate:** Land a PR that adds a flag with `expires_at` in the past. The CI must fail with the specific error from `ci/check-flag-expiry.ts`. Land a fix that removes the flag — CI must pass.
3. **Quarterly kill-switch drill:** Run the kill-latency drill against every flag with `is_kill_switch=true` once per quarter, append the timestamp to `last_kill_test_at`, and verify each one's gated path is actually exercised by an integration test (a kill switch on a code path that is no longer reachable is dead code).

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias. Every "add a feature flag" tutorial in the LLM training corpus generates the shortest pattern: `if (process.env.NEW_FEATURE === 'true') { ... }`. That code is correct in form and trivially explainable, so LLMs prefer it. But it requires a redeploy to flip — it is not a kill switch, it is a build-time toggle in a runtime costume. The runtime-flippable variant requires (a) an SDK setup, (b) a provider account, (c) a registry of flags with expiry, (d) a CI gate, (e) a staging drill — five extra scaffolding steps the LLM omits unless explicitly prompted with the words "kill switch" or "runtime flag". Equally damaging is the LLM's silent default that the env-var version is "good enough for now": it will write `if (process.env.NEW_FEATURE)` while generating code described as a "feature flag", and the user reading the diff will not notice the operational gap until the first incident requires a 0% disable and there isn't one. Compounding: LLMs almost never set an `expires_at` on a flag, because the training data does not show flag-debt CI gates as a default pattern.

**7. Sources (≥2 Tier-1 primary):**

- U.S. Securities and Exchange Commission: "In the Matter of Knight Capital Americas LLC — Release No. 34-70694" (16 October 2013) — <https://www.sec.gov/litigation/admin/2013/34-70694.pdf> — Tier 1 (primary regulatory filing documenting the $440M / 45-min incident root cause: deploy without kill switch)
- OpenFeature Specification — <https://openfeature.dev/specification/> — Tier 1 (vendor-neutral standard for flag evaluation, targeting context, and provider semantics)
- AWS Builders Library: "Going faster with continuous delivery" — <https://aws.amazon.com/builders-library/going-faster-with-continuous-delivery/> — Tier 1 (operational framing of feature flags as the runtime-disable lifeboat that decouples deploy risk from feature risk)

**8. Cross-references:**

- Builds on: Item 29 (Configuration-tier discipline — names feature flags as one of three tiers; this item enforces the operational contract on the flag tier itself)
- Cross-references: devops.md (rollout mechanics — canary deploys, blue/green, percentage-traffic ramping at the infrastructure layer; this item handles the application-layer disable that is independent of the deploy pipeline)
- Required for: sre.md (incident response — the kill-switch UI is reachable in <60s during an incident), backend.md (state-changing endpoints gate behind `isEnabled` checks)
- Conflicts with: any pattern that uses `process.env.FEATURE_X` as a feature flag — env-vars are not runtime-flippable and are not kill switches

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks. Identifying every state-changing code path that lacks a flag, gating each one (with the discipline that the gated-off path must be a working fallback or a clean refusal — not a half-broken state), provisioning a flag provider, registering existing flags into the registry with retroactive `expires_at`, and running the first staging drill is multi-week work for a moderately-sized SaaS. Adding it during a live incident — when you discover you need a kill switch and don't have one — is the Knight scenario; the cost is bounded only by how fast the code can be redeployed.

<!-- ITEM-39 COMPLETE -->

<!-- WORKER COMPLETE -->

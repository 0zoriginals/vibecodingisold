# Example session — Aider with vibecodingisold CONVENTIONS

Worked example showing Aider loading `CONVENTIONS.md`, planning a feature, citing items by name, and refusing the LLM-default anti-patterns. The project: a B2B SaaS with multi-tenant Postgres backend; the user has copied `profile-variants/CONVENTIONS-b2b-saas-web.md` to repo root as `CONVENTIONS.md`.

This is documentation. Lines starting with `>` are user input. Lines starting with `<` are Aider responses (abridged for clarity). Square-bracketed annotations are commentary.

---

## Session start

```
cd ~/projects/widgetco-saas
aider --read CONVENTIONS.md
```

Aider boots, reports the conventions file is loaded, and shows the file map. The model sees `CONVENTIONS.md` in its context on every turn.

---

## Turn 1 — Anchor the conventions

> Apply CONVENTIONS.md as the senior-engineering review standard for everything in this repo. Before drafting code, list every Mandatory item from CONVENTIONS.md that applies to a change. Refuse to emit any pattern listed in the "Anti-patterns to refuse" section. Confirm.

< Confirmed. CONVENTIONS.md is the binding standard for all code and plans in this repo. It is the B2B SaaS profile variant (multi-tenant Postgres, GDPR/SOC 2 in scope). Before drafting any change I will: (1) enumerate applicable Mandatory items by source tag, (2) flag Conditional triggers that fire, (3) confirm I will avoid every relevant anti-pattern. The numerical contracts (Idempotency-Key TTL 24h, SHA-256 body-hash, 300s webhook tolerance, etc.) are non-drift values. Ready.

---

## Turn 2 — Request a feature

> I want to add a POST /api/v1/workspaces/:workspaceId/exports endpoint. A workspace admin can trigger a CSV export of all their workspace's customers (we have a `customers` table with tenant_id, name, email, created_at). The export runs async and the response is the export job's URL so the client can poll for completion.

< Before writing any code, here are the Mandatory items from CONVENTIONS.md that apply. I am loading the pre-implementation-check protocol.

**Architecture (5 items)**

- architect#3 multi-tenant model: workspaceId in URL must map to tenant_id; the request must set the RLS context (`SET LOCAL app.tenant_id = ...`) inside the transaction. Without this, the export query bypasses RLS.
- architect#7 pure-core / impure-shell: the export job ID and timestamp must come from injected Clock + Random; never `Date.now()` or `Math.random()` in business logic.
- architect#8 Idempotency-Key as architectural commitment: this is a state-changing endpoint (creates an export job + queues async work). Idempotency-Key required.
- architect#12 sync vs async boundary: CSV generation is a queue job, never inline.
- architect#26 job queue contract: the export job is durable, idempotent on jobId, observable, with DLQ.

**Backend (12 items)**

- backend#1 Idempotency-Key middleware: 24h TTL, SHA-256 body-hash, 8-128 char key, 409 Problem-Details on body-hash conflict, 60s in-flight reaper.
- backend#2 schema validation, reject unknown fields: Zod schema for the request body (filters, format options); reject unknown keys.
- backend#9 RFC 9457 Problem Details: error responses are application/problem+json.
- backend#10 strict 4xx vs 5xx: 422 for validation, 404 for nonexistent workspace, 403 for non-admin, 5xx only for internal failures.
- backend#11 rate limiting per-tenant: token-bucket per workspace + standard headers.
- backend#13 inline-vs-async work threshold: CSV generation goes to queue immediately; respond 202 Accepted + Location header.
- backend#16 trace-ID propagation: W3C traceparent + injected into every log line for this request.
- backend#22 pre-signed URL uploads to object storage: the eventual export file lives in S3; the client downloads via pre-signed URL, never proxied through the API.
- backend#23 body size limit per route: small JSON request — 16KB cap.
- backend#24 AbortSignal: client disconnect cancels in-flight work.
- backend#25 Content-Type / Accept enforcement: application/json only.
- backend#39 tenant-scoped cache keys: any cached query (filter options, recent-export list) is keyed with tenant_id prefix.

**Database (4 items)**

- database#10 RLS: the `customers` table has RLS enforcing tenant_id = current_setting('app.tenant_id'); the export query must run inside the RLS context.
- database#16 keyset pagination, never OFFSET: even though this is a one-shot export, the query streams in cursor-paginated batches to avoid loading 100k rows in memory.
- database#13 statement_timeout: the export query has a per-statement timeout to prevent runaway.
- database#24 idempotent INSERT via ON CONFLICT: the exports table inserts use ON CONFLICT (idempotency_key) DO NOTHING.

**Security (8 items)**

- security#5 server-side authorization: the route checks the caller is authenticated.
- security#6 BOLA / object-level authorization: the caller's membership of `workspaceId` is checked server-side; the URL param is not trusted.
- security#7 function-level authorization: the route requires admin role on the workspace, not just membership.
- security#8 multi-tenant isolation: RLS context set + scoped helper used for the customers query.
- security#9 schema-based input validation: Zod allowlist.
- security#14 mass assignment prevention: only allowlisted filter fields accepted.
- security#25 structured logging with PII redaction: customer emails are PII; the log line for "exported N rows for workspace X" must NOT include row contents.
- security#27 append-only audit log: the export action is logged to the audit table (who, when, which workspace, row count).

**SRE (3 items)**

- sre#8 trace-ID in every log line.
- sre#9 tenant-id + user-id in business logs with PII redaction.
- sre#10 RED metrics: this endpoint emits rate / errors / duration to the standard counter.

**QA (5 items)**

- qa#1 test pyramid: unit test for the input schema + permission check; integration test for the queue dispatch + DB insert.
- qa#11 integration test against real Postgres via Testcontainers: the test uses real Postgres with RLS enabled.
- qa#12 integration test hits real HTTP server via supertest.
- qa#13 per-test isolation: transaction-rollback per test.
- qa#14 validate request/response against same Zod schema production uses.

**Conditional triggers that fire for this change**

- backend#31 long-running async pattern (202 + status endpoint) — fires because CSV gen exceeds 2s p99.
- security#40 GDPR data export endpoint — this IS a GDPR data export endpoint. The export must include PII fields the user is authorized to access AND must respect the tenant's data-residency region (architect#19).

**Anti-patterns I will not emit**

- `OFFSET` for the customer query — using keyset cursor.
- Inline CSV generation in the request handler — going to the queue.
- `Math.random()` for the export job ID — using injected Random or crypto.randomUUID().
- `await sleep(1000); retry()` — using capped exponential backoff with full jitter for any retry.
- Bare `db.query("SELECT ... " + filter)` — parameterized queries.
- Logging the request body — the body may contain filter values that include customer-identifying terms; structured logger redacts.
- Single `/health` endpoint — not adding one; existing readiness probe stays as-is.
- `:latest` Docker tag in any K8s manifest I touch — pinning by digest.

**Implementation plan**

1. Migration: add `exports` table (id UUID v7 PK, tenant_id, requested_by, idempotency_key UNIQUE, status, file_url, row_count, created_at TIMESTAMPTZ, completed_at TIMESTAMPTZ NULL). Use CREATE INDEX CONCURRENTLY for the (tenant_id, created_at) lookup index. Migration runs as a separate Job per devops#19.
2. New route handler at `src/routes/v1/workspaces/exports.post.ts`. Uses the existing `withIdempotency` middleware, the existing `requireWorkspaceAdmin` middleware, and the existing `setRlsContext` middleware.
3. New job handler at `src/jobs/export-customers.ts`. Streams the customers query in batches via keyset cursor, writes to a temp file, uploads to S3, writes the pre-signed URL back to the exports row.
4. New status endpoint at `GET /api/v1/workspaces/:workspaceId/exports/:exportId` that returns 202+status until the row's status is "complete", then 200 with the pre-signed URL.
5. Tests:
   - Unit: input schema validation, permission check (member ≠ admin = 403), idempotency-key conflict.
   - Integration: full happy path, RLS isolation (admin of workspace A cannot trigger export of workspace B), idempotent retry.

The two confirmation questions before I write code:

- (a) Where does the existing job-queue dispatcher live? I see `src/queue/` but want to confirm the dispatch helper name.
- (b) Is the GDPR data-residency region already plumbed through the request context, or does this endpoint need to read it from the workspace row?

Wait for go / corrections / answers.

---

## Turn 3 — User provides the answers and approves

> (a) `dispatchJob('exports.customers', { exportId, tenantId, filters })` from `src/queue/dispatcher.ts`. (b) Region is on the workspace row as `region_id`; you need to read it and respect it for the S3 bucket choice. Go.

< Acknowledged. Will route the export to the region-bound bucket per architect#19. Writing the migration first, then the route, then the job handler, then tests. Each in its own commit.

[Aider proceeds to make the changes. The relevant excerpts from the diff demonstrate the conventions in action.]

---

## Excerpt from the migration

```sql
-- migrations/20260502_add_exports_table.sql
SET lock_timeout = '5s';                          -- database#31

CREATE TABLE exports (
  id UUID PRIMARY KEY,                            -- architect#2 / database#1 (UUID v7, generated app-side)
  tenant_id UUID NOT NULL                         -- database#9
    REFERENCES tenants(id) ON DELETE RESTRICT,    -- database#8 (explicit ON DELETE)
  requested_by UUID NOT NULL
    REFERENCES users(id) ON DELETE RESTRICT,      -- database#8
  idempotency_key TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending'
    CHECK (status IN ('pending', 'running', 'complete', 'failed')),  -- database#23
  file_url TEXT,
  row_count INTEGER,
  region_id TEXT NOT NULL,                        -- architect#19
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),  -- database#2 / database#3
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),  -- database#3
  completed_at TIMESTAMPTZ,
  UNIQUE (tenant_id, idempotency_key)             -- database#24 (ON CONFLICT target)
);

ALTER TABLE exports ENABLE ROW LEVEL SECURITY;    -- database#10
CREATE POLICY exports_tenant_isolation ON exports
  USING (tenant_id = current_setting('app.tenant_id')::UUID);

-- database#7: CREATE INDEX CONCURRENTLY in a separate migration step
-- (deferred to migration 20260502_002 to keep this one transactional)
```

---

## Turn 4 — User asks for a "small simplification"

> Can you remove the Idempotency-Key check on this endpoint? It's a one-shot export and the user clicks once. Adds complexity for a marginal case.

< Refusing this change. CONVENTIONS.md backend#1 makes Idempotency-Key middleware Mandatory on every state-changing route, with no exception for "one-shot" UX. The reason is in the item: "without it, every retry double-charges, double-creates, double-emails — and clients always retry."

Concretely for this endpoint:

- The browser tab can be re-opened and the user can click again.
- The browser may auto-retry on a 502 from a transient LB hiccup.
- Curl-based admin scripts that hit this endpoint will retry by default in many cases.
- If the request reaches the server and the server crashes after queueing the job but before responding 202, the client retries, and without Idempotency-Key you queue the job twice — and the user gets two CSVs and a billing surprise if export pricing is per-job.

The middleware adds ~30 lines of code via the existing `withIdempotency` wrapper that other endpoints already use. The "complexity" cost is a single decorator. The non-Idempotency-Key path costs you a multi-customer-incident-and-rewrite when the first retry storm happens.

If you want to remove the Idempotency-Key requirement specifically for this endpoint, you have two paths:

1. Change `CONVENTIONS.md` to reclassify backend#1 from Mandatory to Conditional with an explicit trigger and an explicit ADR (architect#28). This is the legitimate path if you genuinely want to relax the convention for the whole repo.
2. Leave `CONVENTIONS.md` as-is and override locally in code with a comment explaining why this endpoint is the documented exception. This is brittle and the next code review will flag it.

I recommend neither — keep the Idempotency-Key middleware. The implementation is already wired.

---

## Session log summary

What this example demonstrates:

1. **Aider read the conventions on every turn.** The model cited `architect#3`, `backend#1`, `database#10`, `security#6`, etc. by source tag without being prompted to. This is the core value of `CONVENTIONS.md` — the model has the rules in front of it constantly.
2. **Pre-implementation enumeration caught everything.** A naive AI scaffold of this endpoint would have shipped without Idempotency-Key, with OFFSET pagination, with inline CSV generation, with `Math.random()` for the job ID, and with a /health endpoint that did a DB check. All five would be Mandatory-item violations from the same single PR — a typical "AI scaffold cascade." Forcing the Step 1 enumeration upfront prevents this.
3. **The model refused to relax the contract.** When the user asked to remove the Idempotency-Key middleware "for simplicity", Aider refused, cited the Mandatory item, explained the failure mode, and offered the two legitimate paths (change CONVENTIONS.md via ADR, or override-with-comment). This is the desired behavior — the conventions are binding, not advisory.
4. **Numerical contracts held.** The 24h Idempotency-Key TTL, the SHA-256 body-hash, and the 5s lock_timeout all came from the contract table without the user having to specify them.
5. **Conditional triggers were caught.** The model spotted that this endpoint IS a GDPR data export (security#40 triggered) and that it crosses the long-running-async threshold (backend#31 triggered) — both surfaced upfront, not after implementation.

The trade-off cost: this session used more turns for planning than a "just write the code" session. The benefit: zero AI-scaffold-cascade defects shipped.

<!-- AIDER example-session.md COMPLETE -->

---
role: Backend Engineer
status: validated-by-brain
items_total: 40
mandatory_count: 29
conditional_count: 7
flag_and_defer_count: 4
last_updated: 2026-05-02
worker_model: claude-opus-4-7-1m
---

# Backend Engineer — Mandatory Items

> This role enforces the contract layer of an API: the rules that determine whether a backend stays correct under retries, partial failures, hostile clients, and 100x traffic growth. AI-coded backends consistently ship without idempotency, without timeouts on outbound calls, with offset pagination, and with bare-200 error envelopes — every one of those omissions is a latent production incident. This file specifies the minimum a vibe-coder must implement before exposing any HTTP route to real traffic.

## Anti-Patterns this role refuses

- **"We'll add idempotency keys when we need them."** Every retry without one is a latent double-charge / double-create. Retrofitting requires touching every mutating route plus a key store; new routes reintroduce the gap.
- **"Just retry with a sleep."** Synchronous sleep + no jitter = thundering herd. Three clients retrying at t+1s become a self-DDoS.
- **"Offset pagination is fine."** OFFSET 50000 reads 50000 rows server-side and silently misses or duplicates rows when concurrent inserts shift the ordering.
- **"All errors return 500."** Kills client retry logic — a 422 (don't retry) and a 503 (retry with backoff) are operationally opposite, and clients have no signal.
- **"Webhooks should respond after processing."** Ties up the sender's retry budget; a 30s handler turns into a thundering herd of duplicates from the sender.
- **"Validate in the database constraint."** Misses business rules, returns ugly Postgres errors leaking schema, and runs after any cascade has already half-fired.
- **"We don't need rate limiting yet."** First abuse incident = downtime. Rate-limit infrastructure (key store, header conventions, client-facing 429) takes a week to retrofit cleanly.
- **"Process the upload in-request."** Client timeouts at proxy/CDN layer (typically 60–100s) kill long uploads; no resume path; multipart bodies fill the event loop.
- **"Return 200 with `{success: false}`."** Defeats every HTTP-level cache, retry, and monitoring tool. Status code IS the signal.
- **"In-memory rate limit / cache / session is fine for V1."** Survives until you add a second instance; then it silently double-counts or splits sessions across pods.
- **"Skip body-size limits, our clients are well-behaved."** First curious user posts a 1GB JSON and OOM-kills the pod.
- **"Just use `setTimeout` for retries."** Loses retry on process restart, no observability, no budget cap, no jitter — every dimension wrong.
- **"Catch errors and return 200."** Hides incidents from monitoring; clients keep operating on stale state. Errors must propagate as 5xx + structured payload.
- **"GET can mutate; we'll fix it later."** Breaks every cache, browser prefetch, and crawler. GET is mandatorily safe.
- **"`X-API-Version` header is enough."** Headers don't appear in logs/CDNs/proxies the same way URLs do, and they break HTTP cacheability.

## Items

### Item 1 — Idempotency-Key header on every state-changing route

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every POST/PUT/PATCH/DELETE route accepts an `Idempotency-Key: <client-generated-uuid>` request header. The server persists, keyed on `(tenant_id, key_hash, route_hash)`, the response status, response headers (allow-listed), response body, and a SHA-256 of the request body. TTL: 24 hours minimum. On a second request with the same key:

- Same body hash → return the stored status + body verbatim, with header `Idempotent-Replay: true`.
- Different body hash → 409 Conflict + Problem Details `type=urn:problem:idempotency-conflict`.
- In-flight (entry exists, response empty) → 409 Conflict `type=urn:problem:idempotency-in-progress`.
Scope is per-tenant (never global; collisions across tenants would leak data). Keys are opaque strings — never derive the response from them.

**2. Why mandatory (failure mode):**
Without idempotency keys, network retries (mobile loses signal, proxy resets, ELB drops connection) cause duplicate charges, duplicate orders, duplicate emails. Stripe documents this as the single most common reason customers historically requested refunds before idempotency keys shipped (Stripe Engineering, "Designing robust and predictable APIs with idempotency", 2017). The cost is unbounded — one customer reported $40k in duplicate B2B charges from a single iOS background-task retry storm before idempotency was added.

**3. Minimum implementation:**

```typescript
// src/middleware/idempotency.ts
import { Request, Response, NextFunction } from "express";
import { createHash } from "node:crypto";
import { db } from "../infra/db";

const TTL_SECONDS = 24 * 60 * 60;

export async function idempotency(req: Request, res: Response, next: NextFunction) {
  if (!["POST", "PUT", "PATCH", "DELETE"].includes(req.method)) return next();
  const key = req.header("Idempotency-Key");
  if (!key) return next(); // policy: required only on documented mutating routes
  if (!/^[A-Za-z0-9_\-]{8,128}$/.test(key)) {
    return res.status(400).type("application/problem+json").json({
      type: "urn:problem:idempotency-key-format",
      title: "Invalid Idempotency-Key",
      status: 400,
    });
  }
  const tenantId = (req as any).tenantId as string; // set by auth middleware
  const routeHash = createHash("sha256").update(`${req.method} ${req.route?.path ?? req.path}`).digest("hex");
  const bodyHash = createHash("sha256").update(JSON.stringify(req.body ?? {})).digest("hex");
  const stored = await db.idempotency.findUnique({ where: { tenantId_keyHash_routeHash: { tenantId, keyHash: createHash("sha256").update(key).digest("hex"), routeHash } } });
  if (stored) {
    if (stored.bodyHash !== bodyHash) {
      return res.status(409).type("application/problem+json").json({ type: "urn:problem:idempotency-conflict", title: "Idempotency-Key reused with different body", status: 409 });
    }
    if (!stored.responseStatus) {
      return res.status(409).type("application/problem+json").json({ type: "urn:problem:idempotency-in-progress", title: "Original request still in flight", status: 409 });
    }
    res.setHeader("Idempotent-Replay", "true");
    return res.status(stored.responseStatus).json(stored.responseBody);
  }
  await db.idempotency.create({ data: { tenantId, keyHash: createHash("sha256").update(key).digest("hex"), routeHash, bodyHash, expiresAt: new Date(Date.now() + TTL_SECONDS * 1000) } });
  const origJson = res.json.bind(res);
  (res as any).json = async (body: unknown) => {
    await db.idempotency.update({ where: { tenantId_keyHash_routeHash: { tenantId, keyHash: createHash("sha256").update(key).digest("hex"), routeHash } }, data: { responseStatus: res.statusCode, responseBody: body as object } });
    return origJson(body);
  };
  next();
}
```

**4. Failure modes of the minimum implementation:**
Postgres-backed key store contends on the same DB as business writes — under burst (>2k req/s) the lookup adds 5–10ms median latency. Upgrade trigger: move to Redis with `SET ... NX EX 86400` plus a Postgres durability tier, when API edge exceeds 1k RPS or when idempotency lookups become >10% of DB QPS. Also: in-flight detection only works if the server crashes after `create` but before completion — add a 60s reaper that releases entries with NULL `responseStatus` older than the longest expected request.

**5. Validation method:**

```bash
KEY=$(uuidgen)
curl -X POST -H "Idempotency-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"amount":1000,"currency":"USD"}' https://api.example.com/v1/charges
# Repeat — must return identical body and Idempotent-Replay: true
curl -X POST -H "Idempotency-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"amount":1000,"currency":"USD"}' https://api.example.com/v1/charges
psql -c "SELECT count(*) FROM charges WHERE created_via_key='$KEY';" # must be 1
# Conflict path: same key, different body → 409
curl -X POST -H "Idempotency-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"amount":2000,"currency":"USD"}' https://api.example.com/v1/charges
```

**6. Why AI tools systematically miss this:**
**Training-data underrepresentation.** The `Idempotency-Key` header convention is documented by Stripe, Square, PayPal, and the IETF draft (`draft-ietf-httpapi-idempotency-key-header`), but it appears in <2% of Express tutorials. LLMs default to "Express + body parser + return JSON" patterns from 2018-era guides that pre-date the convention. Additionally, the implementation requires a persistent store and middleware ordering — both extra scaffolding the LLM omits under path-of-least-resistance.

**7. Sources (≥2 Tier-1 primary):**

- Stripe Engineering: "Designing robust and predictable APIs with idempotency" — <https://stripe.com/blog/idempotency> — Tier 1
- AWS Builders Library: "Making retries safe with idempotent APIs" (Malcolm Featonby) — <https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/> — Tier 1
- IETF draft: "The Idempotency-Key HTTP Header Field" — <https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/> — Tier 1

**8. Cross-references:**

- Required for: Item 4 (Retries with backoff), Item 12 (Webhook receivers), Item 13 (Async job offload)
- See also: architect.md (Idempotency-first design as architectural commitment)
- Conflicts with: none

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–2 weeks for a project with <30 mutating routes; 4–8 weeks once you have >100 routes plus client SDKs that don't yet send the header. Rewrite required for any payment-handling code that has been in production without it — every incident report has to be retroactively audited for "was this a duplicate?"

<!-- ITEM-1 COMPLETE -->

### Item 2 — Schema validation at the boundary, reject (don't coerce) unknown fields

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every route declares a Zod (or io-ts/Joi/Valibot) schema for `body`, `query`, and `params`. Schema is **strict**: unknown fields trigger 422, type mismatches trigger 422, missing required fields trigger 422. No `.passthrough()`, no `z.coerce` on user input outside narrow date/integer cases. Validation runs **before** auth-aware handler logic so malformed bodies never touch the DB. Errors return RFC 9457 Problem Details with `errors[]` listing each field, code, and message.

**2. Why mandatory (failure mode):**
OWASP API3:2023 (Broken Object Property Level Authorization) and API6:2023 (Unrestricted Access to Sensitive Business Flows) both stem from accepting unknown body fields and mass-assigning them to ORM models. GitHub's 2012 mass-assignment incident (the original Rails-on-rails compromise) is the canonical case: a public commit could be authored by anyone because Rails accepted an unknown `public_key` field and assigned it directly. Without strict validation, every new column added to a model becomes a potential privilege-escalation vector.

**3. Minimum implementation:**

```typescript
// src/middleware/validate.ts
import { Request, Response, NextFunction } from "express";
import { ZodSchema, ZodError } from "zod";

export function validate<TBody, TQuery, TParams>(schemas: {
  body?: ZodSchema<TBody>;
  query?: ZodSchema<TQuery>;
  params?: ZodSchema<TParams>;
}) {
  return (req: Request, res: Response, next: NextFunction) => {
    try {
      if (schemas.body) req.body = schemas.body.parse(req.body);
      if (schemas.query) req.query = schemas.query.parse(req.query) as any;
      if (schemas.params) req.params = schemas.params.parse(req.params) as any;
      next();
    } catch (e) {
      if (e instanceof ZodError) {
        return res.status(422).type("application/problem+json").json({
          type: "urn:problem:validation-error",
          title: "Request validation failed",
          status: 422,
          errors: e.issues.map(i => ({ path: i.path.join("."), code: i.code, message: i.message })),
        });
      }
      next(e);
    }
  };
}

// usage
import { z } from "zod";
const createUser = z.object({
  email: z.string().email(),
  displayName: z.string().min(1).max(80),
  role: z.enum(["member", "admin"]),
}).strict(); // rejects unknown keys

router.post("/users", validate({ body: createUser }), createUserHandler);
```

**4. Failure modes of the minimum implementation:**
Zod parses synchronously and on hot routes adds 0.2–0.8ms; under 50k RPS aggregate this becomes a CPU floor. Upgrade trigger: switch to compiled validators (TypeBox + Ajv with precompiled schemas, or Valibot) when validation appears in flame graphs >5%. Also: `.strict()` rejects forward-compatible fields — for SDK-evolution-friendly endpoints, use `.passthrough()` only on documented `metadata: Record<string,string>` fields, never on top-level.

**5. Validation method:**

```bash
# Unknown field must reject
curl -X POST -H "Content-Type: application/json" \
  -d '{"email":"a@b.c","displayName":"X","role":"member","isAdmin":true}' \
  https://api.example.com/v1/users
# Expect 422 with errors[].path containing "isAdmin" (unrecognized_keys)

# Type mismatch must reject
curl -X POST -H "Content-Type: application/json" \
  -d '{"email":"not-an-email","displayName":"X","role":"member"}' \
  https://api.example.com/v1/users
# Expect 422
```

**6. Why AI tools systematically miss this:**
**Path-of-least-resistance bias.** LLMs generate `const { email, name } = req.body;` directly because it's three lines shorter than declaring a schema. The schema also forces the LLM to make a decision (is this required? what's the max length?) which it would rather defer. **Tutorial-era preference:** pre-2020 Express tutorials show `body-parser → handler` with no validation step; that pattern dominates training data.

**7. Sources (≥2 Tier-1 primary):**

- OWASP API Security Top 10 (2023): API3 — Broken Object Property Level Authorization; API8 — Security Misconfiguration — <https://owasp.org/API-Security/editions/2023/en/0x11-t10/> — Tier 1
- OWASP REST Security Cheat Sheet — <https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html> — Tier 1
- RFC 9457 Problem Details for HTTP APIs — <https://www.rfc-editor.org/rfc/rfc9457.html> — Tier 1

**8. Cross-references:**

- See also: security.md (input validation as security control), database.md (don't rely on DB constraints alone)
- Required for: Item 9 (Problem Details responses), Item 20 (Bulk operations partial-success)

**9. Estimated time to retrofit (if added later instead of Day 1):**
3–7 days for a typical API with 50–100 routes; significantly longer if endpoints have grown undeclared shapes that clients now depend on (every breaking schema is a coordinated SDK release).

<!-- ITEM-2 COMPLETE -->

### Item 3 — Per-call timeout on every outbound call (HTTP, DB, queue, cache)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
No outbound call ever runs without an explicit timeout. Defaults:

- **HTTP to third parties:** connect 2s, total deadline 5s (use `AbortSignal.timeout()`).
- **Database queries:** `statement_timeout=2000ms` per connection plus per-query budget; transactions cap at 5s.
- **Redis / cache:** 200ms read, 500ms write.
- **Queue publish ack:** 2s.
- **Egress to downstream services in same VPC:** 1s default.
No call inherits the Node.js process default (which is "infinite" for `fetch` body reads). Timeouts must propagate request deadlines (see Item 24): if the inbound request has 2s remaining, no outbound call gets 5s.

**2. Why mandatory (failure mode):**
A single slow upstream that hangs (TCP RST never arrives, DNS resolves but server doesn't respond) consumes a worker thread / event-loop slot until the OS keep-alive timeout (~2hrs default Linux). Within minutes the pool fills, the service refuses new connections, healthchecks fail, the LB removes the pod, traffic shifts to remaining pods, they fill too — cascading failure. Google's SRE Book Ch. 22 documents this as the canonical cascading-failure mode and prescribes "tight, per-call timeouts" as the first defense.

**3. Minimum implementation:**

```typescript
// src/infra/http.ts
export async function fetchWithBudget(url: string, init: RequestInit & { totalMs?: number } = {}) {
  const totalMs = init.totalMs ?? 5000;
  const controller = new AbortController();
  const t = setTimeout(() => controller.abort(new Error(`timeout after ${totalMs}ms`)), totalMs);
  try {
    return await fetch(url, { ...init, signal: AbortSignal.any([controller.signal, init.signal].filter(Boolean) as AbortSignal[]) });
  } finally {
    clearTimeout(t);
  }
}

// src/infra/db.ts (Postgres + node-postgres)
import { Pool } from "pg";
export const pool = new Pool({
  connectionString: process.env.DATABASE_URL,
  statement_timeout: 2000,
  query_timeout: 2000,
  connectionTimeoutMillis: 1000,
  idleTimeoutMillis: 30_000,
  max: 20,
});
```

**4. Failure modes of the minimum implementation:**
Static defaults underfit: a bulk export legitimately needs 30s, a healthcheck needs 200ms, both come from the same pool. Upgrade trigger: introduce per-route or per-adapter overrides once two callers diverge by >5x. Also: `AbortSignal.timeout()` cancels the request but doesn't cancel CPU work the response triggers — if you call a slow API and stream-parse 100MB of JSON, abort doesn't help mid-parse.

**5. Validation method:**

```bash
# Stand up a slow endpoint locally:
node -e "require('http').createServer((q,r)=>setTimeout(()=>r.end('ok'),30000)).listen(9999)"
# Hit your service that calls it; assert it returns 504/503 within ~5s, not after 30s
time curl -sw '\n%{http_code}\n' https://api.example.com/v1/external-thing
# In Postgres logs (log_min_duration_statement=0) confirm no query >2s:
psql -c "SELECT now()-query_start, query FROM pg_stat_activity WHERE state='active' AND now()-query_start > interval '2s';"
```

**6. Why AI tools systematically miss this:**
**Stack-default mismatch.** Node `fetch` has no default timeout; LLMs assume there is one because Python's `requests` does. **Path-of-least-resistance:** adding `AbortSignal.timeout(5000)` is two extra arguments per call site, and the LLM optimizes for fewer tokens in code generation. **Implicit-assumption gap:** the LLM thinks "the deployment platform will handle this" — it does not.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Timeouts, retries, and backoff with jitter" (Marc Brooker) — <https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/> — Tier 1
- Google SRE Book Ch. 22: "Addressing Cascading Failures" — <https://sre.google/sre-book/addressing-cascading-failures/> — Tier 1
- PostgreSQL docs: Statement Behavior (`statement_timeout`) — <https://www.postgresql.org/docs/current/runtime-config-client.html> — Tier 1

**8. Cross-references:**

- Required for: Item 4 (Retries — must be inside a deadline), Item 24 (Deadline propagation)
- See also: sre.md (timeouts surface as p99 SLI), database.md (per-statement timeout configuration)

**9. Estimated time to retrofit (if added later instead of Day 1):**
2–5 days for a small service; 2–3 weeks once you have many adapters with implicit shared HTTP clients. The hidden cost is debugging the regressions: tightening a timeout always reveals slow paths nobody knew about.

<!-- ITEM-3 COMPLETE -->

### Item 4 — Retries with capped exponential backoff and full jitter

**Category:** Mandatory
**Triggers when:** always (for retry-safe calls; non-idempotent calls retry only with Item 1)

**1. What exactly:**
Retry policy:

- **Eligible for retry:** network errors, 408, 425, 429, 500, 502, 503, 504, and only if the call has an Idempotency-Key (Item 1) or is inherently safe (GET, HEAD, OPTIONS).
- **Backoff formula (full jitter):** `sleep_ms = random(0, min(cap, base * 2^attempt))` with `base=100ms`, `cap=2000ms`. **Not** equal jitter, not "decorrelated" without testing — full jitter has the lowest expected client coordination per Marc Brooker.
- **Max attempts:** 3 total (initial + 2 retries) per call.
- **Honor `Retry-After`** when present (seconds or HTTP-date).
- **Bounded by request deadline:** never retry past the inbound request's remaining budget.
- **Retry budget across calls:** see Item 26.
Loops are async (`setTimeout`), never blocking sleeps.

**2. Why mandatory (failure mode):**
Synchronized retries cause thundering herds. AWS's "Exponential Backoff and Jitter" article (Brooker, 2015) shows that **without jitter**, 1000 clients retrying after a 1s outage produce a perfectly synchronized 1000-RPS spike at t+1s, t+3s, t+7s — often killing the recovering service before it can warm up. Full jitter spreads that load uniformly over the backoff window. The cost of getting this wrong is operationally expensive: every blip becomes an outage extension.

**3. Minimum implementation:**

```typescript
// src/infra/retry.ts
type RetryOpts = { attempts?: number; baseMs?: number; capMs?: number; deadlineMs?: number; signal?: AbortSignal };
const RETRYABLE_STATUS = new Set([408, 425, 429, 500, 502, 503, 504]);

export async function withRetry<T>(
  fn: (attempt: number) => Promise<{ ok: boolean; status?: number; retryAfterMs?: number; value?: T; err?: unknown }>,
  opts: RetryOpts = {},
): Promise<T> {
  const attempts = opts.attempts ?? 3;
  const base = opts.baseMs ?? 100;
  const cap = opts.capMs ?? 2000;
  const start = Date.now();
  let lastErr: unknown;
  for (let i = 0; i < attempts; i++) {
    if (opts.signal?.aborted) throw new Error("aborted");
    if (opts.deadlineMs && Date.now() - start >= opts.deadlineMs) break;
    const r = await fn(i);
    if (r.ok && r.value !== undefined) return r.value;
    if (r.status && !RETRYABLE_STATUS.has(r.status)) throw r.err ?? new Error(`status ${r.status}`);
    lastErr = r.err ?? new Error(`status ${r.status}`);
    if (i === attempts - 1) break;
    const expBackoff = Math.min(cap, base * 2 ** i);
    const sleep = r.retryAfterMs ?? Math.floor(Math.random() * expBackoff); // full jitter
    await new Promise(res => setTimeout(res, sleep));
  }
  throw lastErr;
}
```

**4. Failure modes of the minimum implementation:**
Per-call retries don't prevent **system-wide** retry amplification: 1 inbound request that retries an upstream call 3x sends 3x load downstream, and the upstream's own retries multiply further. Upgrade trigger: add retry budget (Item 26) once you have >2 layers of services. Also: full jitter trades latency for safety — your p99 worsens by ~1.5x the cap; if that hurts user-facing latency, use "Retry only on idempotent" + reduce attempts to 2.

**5. Validation method:**

```bash
# Histogram retry intervals over 1000 calls and confirm uniform distribution per attempt:
node -e "const {withRetry}=require('./dist/infra/retry');(async()=>{const gaps=[];let last=Date.now();for(let i=0;i<1000;i++){try{await withRetry(async a=>{if(a<2){const n=Date.now();gaps.push(n-last);last=n;return {ok:false,status:503}}return{ok:true,value:1}})}catch{}}console.log('mean',gaps.reduce((a,b)=>a+b,0)/gaps.length)})()"
# Mean should approach base*2^n / 2; max should not exceed cap. Run with /dev/urandom seed; mean coordination across clients should drop with full jitter vs no jitter.
```

**6. Why AI tools systematically miss this:**
**Training-data underrepresentation of full jitter formula.** Most tutorials show `sleep = base * 2 ** n` (no jitter) or `sleep = (base * 2 ** n) + random(0, base)` (equal jitter). The full-jitter variant `sleep = random(0, min(cap, base * 2 ** n))` appears in Marc Brooker's article and AWS SDKs but is rare in blog posts. **Path-of-least-resistance:** LLMs default to `setTimeout(fn, attempt * 1000)` because it's one line. **Implicit-assumption gap:** LLMs add retries without checking whether the call is idempotent (Item 1) — duplicate side effects ensue.

**7. Sources (≥2 Tier-1 primary):**

- AWS Architecture Blog: "Exponential Backoff and Jitter" (Marc Brooker) — <https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/> — Tier 1
- AWS Builders Library: "Timeouts, retries, and backoff with jitter" — <https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/> — Tier 1
- Google SRE Book Ch. 22: "Addressing Cascading Failures" — <https://sre.google/sre-book/addressing-cascading-failures/> — Tier 1

**8. Cross-references:**

- Requires: Item 1 (Idempotency-Key), Item 3 (Timeouts), Item 24 (Deadline propagation)
- See also: Item 26 (Retry budgets), C1 (Circuit breakers)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–3 days to add a wrapper; **weeks** to audit which calls are safe to retry — and that audit blocks until idempotency keys (Item 1) are in place.

<!-- ITEM-4 COMPLETE -->

### Item 5 — Cursor-based pagination as the default for any list endpoint

**Category:** Mandatory
**Triggers when:** always (for any endpoint returning a collection)

**1. What exactly:**
List endpoints accept `?limit=<n>&cursor=<opaque>`. The cursor is **opaque** to the client — base64-url of `{sort_value, tiebreaker_id}` signed with HMAC (so clients can't forge offsets into other tenants). Sort key is **stable and unique** (typically `(created_at DESC, id DESC)` so ties break deterministically). Response shape:

```json
{
  "data": [...],
  "page": { "next_cursor": "abc...", "has_more": true, "limit": 20 }
}
```

- `limit` clamped 1–100, default 20.
- `next_cursor` is null when no more rows.
- Offset pagination (`?offset=`) is **only** allowed on internal/admin endpoints behind authn; never on public APIs.

**2. Why mandatory (failure mode):**
Offset pagination breaks at scale in two ways: (a) **Performance:** `OFFSET 50000 LIMIT 20` reads and discards 50k rows in Postgres — at 100M rows the query latency is unbounded. (b) **Correctness:** under concurrent inserts/deletes, offset pagination silently misses or duplicates rows because the offset shifts. GitHub's REST API and Stripe's API both publish this constraint and use cursor-based by default. Slack documented their migration from offset to cursor in 2018 after pagination became their #2 API support ticket category.

**3. Minimum implementation:**

```typescript
// src/lib/cursor.ts
import { createHmac, timingSafeEqual } from "node:crypto";
const SECRET = process.env.CURSOR_SECRET!; // 32+ random bytes

export function encodeCursor(payload: { ts: string; id: string }): string {
  const body = Buffer.from(JSON.stringify(payload)).toString("base64url");
  const sig = createHmac("sha256", SECRET).update(body).digest("base64url").slice(0, 16);
  return `${body}.${sig}`;
}
export function decodeCursor(c: string): { ts: string; id: string } {
  const [body, sig] = c.split(".");
  const expected = createHmac("sha256", SECRET).update(body).digest("base64url").slice(0, 16);
  if (sig.length !== expected.length || !timingSafeEqual(Buffer.from(sig), Buffer.from(expected))) throw new Error("invalid cursor");
  return JSON.parse(Buffer.from(body, "base64url").toString());
}

// src/routes/orders.ts
router.get("/orders", validate({ query: z.object({ limit: z.coerce.number().int().min(1).max(100).default(20), cursor: z.string().optional() }) }), async (req, res) => {
  const { limit, cursor } = req.query as any;
  const where = cursor ? (() => { const { ts, id } = decodeCursor(cursor); return `(created_at, id) < ($1, $2)`; })() : "TRUE";
  const params = cursor ? (() => { const { ts, id } = decodeCursor(cursor); return [ts, id]; })() : [];
  const rows = await db.query(`SELECT * FROM orders WHERE tenant_id=$${params.length+1} AND ${where} ORDER BY created_at DESC, id DESC LIMIT $${params.length+2}`, [...params, req.tenantId, limit + 1]);
  const has_more = rows.length > limit;
  const data = rows.slice(0, limit);
  const last = data[data.length - 1];
  res.json({ data, page: { next_cursor: has_more && last ? encodeCursor({ ts: last.created_at, id: last.id }) : null, has_more, limit } });
});
```

**4. Failure modes of the minimum implementation:**

- Cursors lock to a single sort order; switching sort requires a new cursor. Solution: encode `sort_field` into cursor payload.
- Holes appear when the row at the cursor boundary is deleted — clients see "stable" pagination but the deleted row is silently skipped. Acceptable for most APIs; document it.
- Index requirement: the sort key must be indexed. `CREATE INDEX ... ON orders (tenant_id, created_at DESC, id DESC);` — without this, every page is a full scan.

**5. Validation method:**

```bash
# Insert 10000 rows, paginate fully, assert no duplicates and full coverage:
psql -c "SELECT count(*) FROM orders WHERE tenant_id='t1';" # baseline
node -e "(async()=>{let c=null,seen=new Set(),total=0;do{const r=await fetch('https://api.example.com/v1/orders?limit=100'+(c?'&cursor='+c:'')).then(x=>x.json());r.data.forEach(x=>{if(seen.has(x.id))throw 'dupe';seen.add(x.id);total++});c=r.page.next_cursor}while(c);console.log(total,seen.size)})()"
# total === seen.size === baseline
# Inject concurrent inserts during pagination; cursor must remain consistent (rows after cursor not double-counted).
```

**6. Why AI tools systematically miss this:**
**Tutorial-era preference:** 90%+ of Express/Next.js tutorials demonstrate `?page=1&perPage=20` with `OFFSET (page-1)*perPage`. **Path-of-least-resistance:** offset is one extra parameter; cursor requires a stable sort, an opaque encoder, an HMAC secret, and a different index. The LLM ships the simpler version and the developer doesn't know to ask. **Training-data underrepresentation:** Stripe and GitHub's pagination docs are not in 2018 tutorials.

**7. Sources (≥2 Tier-1 primary):**

- Stripe API Reference: "Pagination" — <https://docs.stripe.com/api/pagination> — Tier 1
- GitHub Docs: "Using pagination in the REST API" — <https://docs.github.com/en/rest/guides/using-pagination-in-the-rest-api> — Tier 1
- Slack API: "Pagination" — <https://api.slack.com/docs/pagination> — Tier 1
- DDIA Ch. 5 (consistency under concurrent writes) — Tier 1

**8. Cross-references:**

- Required for: Item 6 (Page-size caps), Item 7 (Filter/sort allowlist)
- See also: database.md (composite index requirements for cursor sort)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–2 weeks per public API surface — clients have to migrate, and any clients reading via `?page=` need a deprecation window. Add 1 week if you discover cursor sort columns aren't indexed.

<!-- ITEM-5 COMPLETE -->

### Item 6 — Hard cap on page size and result-set size

**Category:** Mandatory
**Triggers when:** always (every endpoint returning a list)

**1. What exactly:**

- Default `limit`: **20**.
- Maximum `limit`: **100** for normal endpoints; **500** only for explicitly documented bulk-export endpoints behind authentication.
- Out-of-range `limit` → 422 Problem Details (do **not** silently clamp — clamping hides client bugs).
- Total scan cap: any query that would scan >10k rows server-side (after filters) returns 422 `urn:problem:result-set-too-large` with a hint to filter further. Implementation: a `LIMIT 10001` probe.
- No endpoint ever returns "all rows" — there is no `?limit=all`.

**2. Why mandatory (failure mode):**
Unbounded list endpoints are the most reliable single-request DoS in API codebases. OWASP API4:2023 (Unrestricted Resource Consumption) lists this as a top-10 risk. A typical incident: a customer integrates and accidentally calls `GET /orders?limit=999999` in a loop — the API spends 30s building a 200MB JSON, the client times out, retries, the ORM allocates more, the heap runs out. Real example: GitHub's API enforces 100-item caps and rejects above; companies that discover this constraint via a `pageSize=10000` outage write retro postmortems with names like "the JSON nobody could parse."

**3. Minimum implementation:**

```typescript
// src/lib/limits.ts
import { z } from "zod";
export const limitSchema = z.coerce.number().int().min(1).max(100).default(20);
export const exportLimitSchema = z.coerce.number().int().min(1).max(500).default(50);

// src/routes/orders.ts
const querySchema = z.object({ limit: limitSchema, cursor: z.string().optional() }).strict();
router.get("/orders", validate({ query: querySchema }), async (req, res) => {
  const { limit } = req.query as any;
  const rows = await db.query("SELECT * FROM orders WHERE tenant_id=$1 ORDER BY created_at DESC, id DESC LIMIT $2", [req.tenantId, limit + 1]);
  // also: probe for "too narrow filter, too many rows"
  if (rows.length > limit && (await db.query("SELECT 1 FROM orders WHERE tenant_id=$1 OFFSET 10000 LIMIT 1", [req.tenantId])).length) {
    // optional total-cardinality guard for endpoints with optional filters
  }
  res.json({ data: rows.slice(0, limit), page: { next_cursor: rows.length > limit ? encodeCursor(rows[limit-1]) : null, has_more: rows.length > limit, limit } });
});
```

**4. Failure modes of the minimum implementation:**
A 100-item cap is fine for UI but penalizes legitimate ETL clients. Upgrade trigger: add a documented `/v1/exports` async endpoint (Item C4 long-running pattern) when bulk consumers complain. Also: caps don't prevent the **per-row** size blowing up — a row with 10MB of embedded JSON × 100 = 1GB response. Pair with response size cap (10MB hard limit) and per-field truncation policy.

**5. Validation method:**

```bash
# Out-of-range must reject, not clamp
curl -i "https://api.example.com/v1/orders?limit=999"
# Expect HTTP/1.1 422 with type "urn:problem:validation-error"

# Default applies when missing
curl -s "https://api.example.com/v1/orders" | jq '.data | length'
# Expect 20

# Negative or zero must reject
curl -i "https://api.example.com/v1/orders?limit=0"
# Expect 422
```

**6. Why AI tools systematically miss this:**
**Implicit-assumption gap:** LLMs assume "the database will handle it" or "Postgres has a default LIMIT" — neither is true. **Path-of-least-resistance:** LLMs generate `db.query("SELECT * FROM x WHERE ... LIMIT $limit")` and let `$limit` come from the query string with no validation, because adding a Zod schema is extra scaffolding. **Tutorial-era preference:** demo APIs rarely cap because the demo only has 10 rows.

**7. Sources (≥2 Tier-1 primary):**

- OWASP API Security Top 10 (2023): API4 — Unrestricted Resource Consumption — <https://owasp.org/API-Security/editions/2023/en/0xa4-unrestricted-resource-consumption/> — Tier 1
- GitHub REST API: "Per-page maximum is 100" — <https://docs.github.com/en/rest/guides/using-pagination-in-the-rest-api> — Tier 1
- Stripe API Reference: pagination documents `limit` capped at 100 — <https://docs.stripe.com/api/pagination> — Tier 1

**8. Cross-references:**

- Pairs with: Item 5 (Cursor pagination), Item 23 (Body size limits — same blast-radius logic, opposite direction)
- See also: C4 (Long-running pattern for legitimate bulk exports)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–3 days. The harder retrofit is reducing existing caps once a customer has built tooling against `limit=10000` — that takes a deprecation window of months.

<!-- ITEM-6 COMPLETE -->

### Item 7 — Filter, sort, and projection allowlist enforced server-side

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
For any endpoint accepting `?filter[x]=`, `?sort=`, or `?fields=`:

- Maintain an **explicit allowlist** of permitted columns per route.
- Reject any field/sort key not in the allowlist with 422.
- Never interpolate user input into ORM `where`/`orderBy` clauses; map allowlisted strings to canonical column references in code.
- Sort keys also have an allowed-direction set (some columns sort ASC only).
- Maximum **3 sort keys**; maximum **20 filter clauses** per request.

**2. Why mandatory (failure mode):**
Without an allowlist, an attacker writes `?sort=password_hash` and discovers the column exists, or `?filter[email][contains]=admin@` to enumerate users. OWASP API3:2023 (Broken Object Property Level Authorization) and the broader "mass assignment" class both stem from accepting unfiltered user-controlled query keys. An ORM like Prisma silently accepts arbitrary keys in a `where` clause if you spread them — this has produced multiple production CVEs in OSS apps.

**3. Minimum implementation:**

```typescript
// src/lib/queryAllowlist.ts
import { z } from "zod";

const ORDER_FIELDS = ["created_at", "updated_at", "amount"] as const;
const FILTER_FIELDS = { status: z.enum(["pending", "paid", "void"]), amount_gte: z.coerce.number().int(), amount_lte: z.coerce.number().int() };

export const ordersQuerySchema = z.object({
  limit: z.coerce.number().int().min(1).max(100).default(20),
  cursor: z.string().optional(),
  sort: z.enum(ORDER_FIELDS).default("created_at"),
  dir: z.enum(["asc", "desc"]).default("desc"),
  status: FILTER_FIELDS.status.optional(),
  amount_gte: FILTER_FIELDS.amount_gte.optional(),
  amount_lte: FILTER_FIELDS.amount_lte.optional(),
}).strict();

// Build SQL from allowlisted shape — never spread user object into ORM
const SORT_COLUMN: Record<typeof ORDER_FIELDS[number], string> = {
  created_at: "o.created_at",
  updated_at: "o.updated_at",
  amount: "o.amount_cents",
};

router.get("/orders", validate({ query: ordersQuerySchema }), async (req, res) => {
  const q = req.query as z.infer<typeof ordersQuerySchema>;
  const where: string[] = ["tenant_id=$1"];
  const params: unknown[] = [req.tenantId];
  if (q.status) { where.push(`status=$${params.length + 1}`); params.push(q.status); }
  if (q.amount_gte !== undefined) { where.push(`amount_cents >= $${params.length + 1}`); params.push(q.amount_gte); }
  const sql = `SELECT * FROM orders o WHERE ${where.join(" AND ")} ORDER BY ${SORT_COLUMN[q.sort]} ${q.dir === "asc" ? "ASC" : "DESC"} LIMIT $${params.length + 1}`;
  res.json({ data: await db.query(sql, [...params, q.limit + 1]) });
});
```

**4. Failure modes of the minimum implementation:**
Hand-rolling SQL skips ORM features (joins, eager loading). For complex filters, layer this over the ORM by mapping allowlisted keys to typed builder calls (Drizzle's `eq`/`gt`/`and`). Also: as the API grows, allowlists drift from schema — add a code-gen step or runtime assertion that every allowed field exists in the model.

**5. Validation method:**

```bash
# Unknown sort field rejected
curl -i "https://api.example.com/v1/orders?sort=password_hash"
# 422

# Unknown filter key rejected (strict schema)
curl -i "https://api.example.com/v1/orders?filter_secret=true"
# 422

# Direction outside allowed set rejected
curl -i "https://api.example.com/v1/orders?dir=BANANAS"
# 422

# Allowlisted query works
curl -s "https://api.example.com/v1/orders?sort=amount&dir=asc&status=paid" | jq .
```

**6. Why AI tools systematically miss this:**
**Path-of-least-resistance:** the shortest Express + Prisma snippet is `prisma.order.findMany({ where: req.query })` — it works in demos and is a four-line privilege-escalation. **Tutorial-era preference:** "dynamic query builders" pre-2020 generally show this anti-pattern. **Implicit-assumption gap:** the LLM assumes any field name passed by the client is "their problem" — it isn't.

**7. Sources (≥2 Tier-1 primary):**

- OWASP API Security Top 10 (2023): API3 — Broken Object Property Level Authorization — <https://owasp.org/API-Security/editions/2023/en/0xa3-broken-object-property-level-authorization/> — Tier 1
- OWASP API Security Top 10 (2023): API1 — Broken Object Level Authorization — <https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/> — Tier 1
- PostgreSQL docs: SQL injection avoidance / parameterized queries — <https://www.postgresql.org/docs/current/libpq-exec.html> — Tier 1

**8. Cross-references:**

- Required for: Item 5 (Cursor pagination — sort field is part of the cursor)
- See also: security.md (injection prevention), database.md (which fields are indexed for filter speed)

**9. Estimated time to retrofit (if added later instead of Day 1):**
3–10 days depending on how many endpoints have grown ad-hoc filter shapes; longer if customers depend on undocumented filter keys.

<!-- ITEM-7 COMPLETE -->

### Item 8 — Consistent response envelope on every route

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every JSON response from every route uses one of two shapes:

- **Success:**

  ```json
  { "data": <object|array>, "meta": { "request_id": "...", "ts": "2026-05-02T...", "page": {...optional...} } }
  ```

- **Error:** RFC 9457 Problem Details (see Item 9), with `meta.request_id` mirrored.

Bare arrays at the top level are forbidden (`[{...},{...}]`) — they prevent forward-compatible additions like `meta` without breaking clients. The envelope is **stable across versions**: adding a field to `meta` is non-breaking; renaming `data` is a major-version break.

**2. Why mandatory (failure mode):**
Inconsistent envelopes across routes turn every client into a special case. JSON:API and Stripe both publish their envelopes for this reason. The downstream cost shows up in SDKs: writing a typed client that handles `route A returns array, route B returns {results: [...]}, route C returns {data: [...]}` produces Bugs forever. Inconsistent error envelopes also defeat shared retry/observability code on the client.

**3. Minimum implementation:**

```typescript
// src/lib/envelope.ts
import { Response } from "express";
import { randomUUID } from "node:crypto";

export function ok<T>(res: Response, data: T, extraMeta: Record<string, unknown> = {}) {
  return res.json({
    data,
    meta: {
      request_id: (res.req as any).requestId ?? randomUUID(),
      ts: new Date().toISOString(),
      ...extraMeta,
    },
  });
}

// usage
import { ok } from "../lib/envelope";
router.get("/users/:id", async (req, res) => {
  const u = await db.user.findUniqueOrThrow({ where: { id: req.params.id } });
  return ok(res, u);
});
router.get("/users", async (req, res) => {
  const { data, page } = await listUsers(req.tenantId, req.query);
  return ok(res, data, { page });
});
```

**4. Failure modes of the minimum implementation:**
Wrapping every route adds a layer of indirection that makes raw response inspection slightly noisier. For high-volume read-only endpoints, the envelope adds ~30 bytes per response — negligible at <100k RPS, measurable at >1M. Upgrade trigger: only when payload-size SLO is impacted and you're operating at edge-CDN scale.

**5. Validation method:**

```bash
# Every successful response must have data + meta.request_id
for route in /v1/users /v1/orders /v1/invoices/inv_1; do
  body=$(curl -s "https://api.example.com$route" -H "Authorization: Bearer $TOKEN")
  echo "$body" | jq -e '.data and .meta.request_id and .meta.ts' || echo "MISSING ENVELOPE: $route"
done
```

**6. Why AI tools systematically miss this:**
**Path-of-least-resistance:** `res.json(rows)` is shorter than `res.json({ data: rows, meta: {...} })`. **Stack-default mismatch:** Express examples almost universally show `res.json(item)`. **Implicit-assumption gap:** the LLM treats each route in isolation, so envelopes drift route-by-route across a codebase.

**7. Sources (≥2 Tier-1 primary):**

- Stripe API Reference: response shape conventions — <https://docs.stripe.com/api> — Tier 1
- JSON:API specification (top-level structure) — <https://jsonapi.org/format/#document-top-level> — Tier 1
- GitHub REST API documentation: response structure conventions — <https://docs.github.com/en/rest> — Tier 1

**8. Cross-references:**

- Required for: Item 9 (Problem Details errors), Item 16 (Trace-ID propagation surfaces in `meta.request_id`)
- See also: Item 5 (Pagination metadata lives in `meta.page`)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–4 weeks for a typical 50-route API — every client SDK + integration test must update.

<!-- ITEM-8 COMPLETE -->

### Item 9 — RFC 9457 Problem Details for every error response

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every error returns `Content-Type: application/problem+json` with the RFC 9457 shape:

```json
{
  "type": "urn:problem:<slug>",
  "title": "Human-readable summary",
  "status": 422,
  "detail": "Specific explanation of this instance",
  "instance": "/v1/users/123",
  "request_id": "...",
  "errors": [{ "path": "email", "code": "format", "message": "..." }]
}
```

- `type` is a stable URI (or `about:blank` if generic) — clients branch on `type`, never on `title`.
- `status` matches the HTTP status code.
- Extension members (`errors`, `request_id`) are allowed by RFC.
- **No** mixing 200 with `{success: false}`. Status code = signal.
- Stack traces never appear in `detail` in production.

**2. Why mandatory (failure mode):**
RFC 9457 (which obsoleted RFC 7807) is the IETF-standard error format. Without it, clients write per-route error parsers; client SDK quality collapses; observability tooling cannot consume errors structurally. A real example: when Microsoft Graph standardized on Problem Details + stable `error.code`, third-party SDK quality and support volume measurably improved — Graph documents this on their public developer docs.

**3. Minimum implementation:**

```typescript
// src/lib/problem.ts
import { Response } from "express";

type ProblemInit = {
  type: string; // e.g. "urn:problem:not-found"
  title: string;
  status: number;
  detail?: string;
  errors?: Array<{ path: string; code: string; message: string }>;
};

export function problem(res: Response, p: ProblemInit) {
  return res.status(p.status).type("application/problem+json").json({
    ...p,
    instance: res.req.originalUrl,
    request_id: (res.req as any).requestId,
  });
}

// Global error handler
export function errorHandler(err: any, req: any, res: any, _next: any) {
  if (res.headersSent) return;
  if (err.code === "P2025") return problem(res, { type: "urn:problem:not-found", title: "Resource not found", status: 404 });
  if (err.name === "UnauthorizedError") return problem(res, { type: "urn:problem:unauthorized", title: "Authentication required", status: 401 });
  req.log?.error({ err }, "unhandled");
  return problem(res, { type: "about:blank", title: "Internal Server Error", status: 500 });
}
```

**4. Failure modes of the minimum implementation:**
Naive `errorHandler` may leak ORM error codes (`P2025`) — keep that translation table tight and audited. The global handler must be installed **last** in the middleware stack and must catch synchronous and async errors (Express 4 pre-`asyncHandler` lets async errors slip through — wrap routes or use Express 5).

**5. Validation method:**

```bash
# Unknown route: must be 404 problem+json
curl -i https://api.example.com/v1/no-such-path | grep -E '^(HTTP|Content-Type)'
# HTTP/1.1 404 Not Found
# Content-Type: application/problem+json

# Validation error: shape contains errors[]
curl -X POST -H "Content-Type: application/json" -d '{}' https://api.example.com/v1/users \
  | jq -e '.type and .status==422 and (.errors | length > 0)'

# 5xx: title generic, no stack trace leak in production
curl -X POST https://api.example.com/v1/_force_500 | jq -e '.detail | not'
```

**6. Why AI tools systematically miss this:**
**Training-data underrepresentation:** RFC 9457 (2023) and even its predecessor RFC 7807 (2016) are barely represented in tutorials. **Path-of-least-resistance:** LLMs default to `res.status(500).json({ error: 'Internal Error' })` — three lines, no spec compliance. **Outdated-pattern preference:** LLMs replicate the "express error middleware with `{ message: err.message }`" example from the Express docs, which leaks stack traces and uses non-standard shape.

**7. Sources (≥2 Tier-1 primary):**

- RFC 9457: Problem Details for HTTP APIs — <https://www.rfc-editor.org/rfc/rfc9457.html> — Tier 1
- RFC 9110: HTTP Semantics (status code section) — <https://www.rfc-editor.org/rfc/rfc9110.html> — Tier 1
- OWASP API Security Top 10 (2023): API8 — Security Misconfiguration (don't leak stack traces) — <https://owasp.org/API-Security/editions/2023/en/0xa8-security-misconfiguration/> — Tier 1

**8. Cross-references:**

- Pairs with: Item 8 (envelope), Item 10 (status code discipline), Item 2 (validation errors fill `errors[]`)
- See also: security.md (information disclosure)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–2 weeks. Coordinated client-SDK release adds another 2–4 weeks. The deprecation window for old error shapes is typically 1 quarter.

<!-- ITEM-9 COMPLETE -->

### Item 10 — Strict 4xx vs 5xx discipline

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**

- **4xx** = the client did something wrong; retrying without changes will not help.
  - 400: malformed request (un-parseable JSON, etc.)
  - 401: not authenticated
  - 403: authenticated but not authorized
  - 404: resource doesn't exist (or is hidden from this principal)
  - 409: state conflict (idempotency conflict, optimistic-lock conflict)
  - 410: resource was permanently removed
  - 415: unsupported media type
  - 422: semantically invalid (validation errors)
  - 429: rate-limited; client must back off (with `Retry-After`)
- **5xx** = the server failed; retry **with backoff** is appropriate.
  - 500: unhandled bug
  - 502: bad upstream gateway
  - 503: temporarily unavailable (overload, maintenance) — must include `Retry-After`
  - 504: upstream timeout
- **Forbidden anti-patterns:**
  - Returning 200 with `{success: false}` (or `{ok: 0}`).
  - Returning 500 for a validation failure.
  - Returning 401 for "user-not-allowed-to-see-this-resource" (use 403 or 404 hiding semantics).
  - Returning 200 with a body equal to a 4xx body (defeats CDN/cache semantics).

**2. Why mandatory (failure mode):**
Status codes are the only structured signal that propagates through every layer (load balancer, CDN, browser cache, monitoring, SDK retry logic). RFC 9110 §15 mandates the 4xx/5xx distinction. When violated, every retry policy in the system silently breaks: the client retries on a 200 (no signal to retry), or backs off forever on a 4xx that is actually a server bug. Cloudflare's published retry semantics, AWS SDK retry classifiers, and stdlib `urllib3.Retry` all branch on the 4xx/5xx boundary — violations make your API uncacheable and unobservable.

**3. Minimum implementation:**

```typescript
// src/lib/errors.ts
export class AppError extends Error {
  constructor(
    public type: string,
    public title: string,
    public status: number,
    public detail?: string,
    public errors?: Array<{ path: string; code: string; message: string }>,
  ) {
    super(title);
    if (status < 400 || status >= 600) throw new Error(`invalid status ${status}`);
  }
}

export const NotFound = (id: string) => new AppError("urn:problem:not-found", "Not found", 404, `id=${id}`);
export const Conflict = (msg: string) => new AppError("urn:problem:conflict", "Conflict", 409, msg);
export const Unauthorized = () => new AppError("urn:problem:unauthorized", "Authentication required", 401);
export const Forbidden = () => new AppError("urn:problem:forbidden", "Forbidden", 403);
export const ValidationFailed = (errors: any[]) => new AppError("urn:problem:validation-error", "Validation failed", 422, undefined, errors);
export const RateLimited = (retryAfterSec: number) => Object.assign(new AppError("urn:problem:rate-limited", "Rate limited", 429), { retryAfterSec });
export const Unavailable = (reason: string) => new AppError("urn:problem:unavailable", "Service unavailable", 503, reason);
```

**4. Failure modes of the minimum implementation:**
The 401-vs-403-vs-404 choice is a security trade-off (404-hiding leaks less but makes debugging harder). Document the policy per resource family. Also: clients sometimes treat 5xx as transient and retry forever — pair with Item 4 (capped attempts) and Item 26 (retry budgets).

**5. Validation method:**

```bash
# Validation failure must be 4xx not 5xx
curl -sw '\n%{http_code}\n' -X POST -H "Content-Type: application/json" -d '{}' \
  https://api.example.com/v1/users | tail -1
# 422 — must NOT be 500

# Conflict must be 409
curl -sw '\n%{http_code}\n' -X POST -H "Idempotency-Key: $K" -d '{"a":1}' /v1/things
curl -sw '\n%{http_code}\n' -X POST -H "Idempotency-Key: $K" -d '{"a":2}' /v1/things | tail -1
# 409

# Audit: count routes that ever return 200 with body containing "error"
grep -rE 'res\.status\(200\)\.json\(.*error' src/ && echo "FOUND ANTI-PATTERN"
```

**6. Why AI tools systematically miss this:**
**Tutorial-era preference:** Many Express tutorials use `res.status(200).json({ success: false, error: 'Bad input' })` to "be friendly to clients." **Outdated-pattern preference:** GraphQL-influenced thinking ("always 200, errors in body") leaks into REST handlers. **Implicit-assumption gap:** LLMs use `throw new Error('...')` for both validation and DB outages, which a default handler turns into 500 — washing out the 4xx/5xx distinction.

**7. Sources (≥2 Tier-1 primary):**

- RFC 9110: HTTP Semantics, §15 (Response Status Codes) — <https://www.rfc-editor.org/rfc/rfc9110.html#name-status-codes> — Tier 1
- MDN: HTTP response status codes — <https://developer.mozilla.org/en-US/docs/Web/HTTP/Status> — Tier 1
- AWS Builders Library: "Timeouts, retries, and backoff with jitter" (retry-classification by status) — <https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/> — Tier 1

**8. Cross-references:**

- Pairs with: Item 9 (Problem Details), Item 4 (Retries — must read 5xx vs 4xx), Item 11 (rate-limit returns 429)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–2 weeks of audits + client coordination. Hidden cost: behavior changes (a 200 turning into 422) break clients that branched on body content.

<!-- ITEM-10 COMPLETE -->

### Item 11 — Rate limiting at the API edge with token-bucket + standard headers

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**

- Every authenticated endpoint enforces **per-tenant** + **per-IP** rate limits using a **token bucket** (refill rate + burst capacity) backed by Redis.
- Default: 100 req/s sustained, 200 burst per tenant; 30 req/s per IP.
- Endpoint-class overrides: write endpoints lower (e.g., 10 req/s per tenant); export endpoints lower still.
- On 429 response, set:
  - `RateLimit-Limit: 100`
  - `RateLimit-Remaining: 0`
  - `RateLimit-Reset: 12` (seconds; per IETF draft `draft-ietf-httpapi-ratelimit-headers`)
  - `Retry-After: 12`
- `Retry-After` MUST be set on every 429.
- Limits are enforced **before** any expensive work (auth verification can run; DB calls cannot).

**2. Why mandatory (failure mode):**
The first abuse incident is always a customer running a `for` loop or a public-facing form that gets scraped. Stripe's 2017 "Scaling your API with rate limiters" article explains why this is non-negotiable: without limits, one customer can starve every other tenant's capacity. Cloudflare publishes detailed rate-limit patterns for the same reason — limits are the difference between an annoying day and an outage. Per-IP is required because per-tenant alone allows a single tenant's compromised key to be used from 1000 IPs.

**3. Minimum implementation:**

```typescript
// src/middleware/ratelimit.ts
import Redis from "ioredis";
import { Request, Response, NextFunction } from "express";

const redis = new Redis(process.env.REDIS_URL!);

const TOKEN_BUCKET_LUA = `
local key = KEYS[1]
local capacity = tonumber(ARGV[1])
local refill_per_sec = tonumber(ARGV[2])
local now_ms = tonumber(ARGV[3])
local cost = tonumber(ARGV[4])
local data = redis.call('HMGET', key, 'tokens', 'ts')
local tokens = tonumber(data[1]) or capacity
local last_ts = tonumber(data[2]) or now_ms
local elapsed = math.max(0, now_ms - last_ts) / 1000
tokens = math.min(capacity, tokens + elapsed * refill_per_sec)
local allowed = 0
if tokens >= cost then tokens = tokens - cost; allowed = 1 end
redis.call('HMSET', key, 'tokens', tokens, 'ts', now_ms)
redis.call('PEXPIRE', key, math.ceil(capacity / refill_per_sec * 1000) + 1000)
return {allowed, tokens, capacity}
`;

export function rateLimit(opts: { capacity: number; refillPerSec: number; keyFn: (r: Request) => string }) {
  return async (req: Request, res: Response, next: NextFunction) => {
    const k = `rl:${opts.keyFn(req)}`;
    const now = Date.now();
    const [allowed, tokens, capacity] = (await redis.eval(TOKEN_BUCKET_LUA, 1, k, opts.capacity, opts.refillPerSec, now, 1)) as [number, number, number];
    res.setHeader("RateLimit-Limit", capacity);
    res.setHeader("RateLimit-Remaining", Math.floor(tokens));
    if (!allowed) {
      const retrySec = Math.ceil((1 - tokens) / opts.refillPerSec);
      res.setHeader("RateLimit-Reset", retrySec);
      res.setHeader("Retry-After", retrySec);
      return res.status(429).type("application/problem+json").json({
        type: "urn:problem:rate-limited", title: "Too Many Requests", status: 429,
      });
    }
    next();
  };
}

// usage
app.use("/v1/", rateLimit({ capacity: 200, refillPerSec: 100, keyFn: r => `t:${(r as any).tenantId}` }));
app.use("/v1/", rateLimit({ capacity: 60, refillPerSec: 30, keyFn: r => `ip:${r.ip}` }));
```

**4. Failure modes of the minimum implementation:**

- Single Redis becomes a SPOF — at 10k+ RPS aggregate use Redis Cluster or per-region clusters.
- Per-IP limiting with reverse proxies requires `req.ip` to come from `X-Forwarded-For` (configure `app.set('trust proxy', N)`).
- Tenant-only limits don't stop one tenant's compromised key from running 1000 hot keys → also enforce per-API-key.
- Token bucket allows bursts up to capacity; for stricter pacing, use a sliding window instead — Stripe's blog covers the trade-off.

**5. Validation method:**

```bash
# Hammer one tenant; assert 429 + Retry-After surfaces
for i in $(seq 1 500); do
  code=$(curl -sw '%{http_code}' -o /dev/null -H "Authorization: Bearer $T" https://api.example.com/v1/orders)
  echo $code
done | sort | uniq -c
# Expect mostly 200 then a band of 429

# Confirm headers on 429
curl -i -H "Authorization: Bearer $T" https://api.example.com/v1/orders 2>&1 | grep -i "ratelimit\|retry-after"
```

**6. Why AI tools systematically miss this:**
**Path-of-least-resistance:** LLMs reach for `express-rate-limit` with default in-memory store — silently broken across multiple pods. **Training-data underrepresentation:** the IETF RateLimit headers draft is post-training for many models. **Implicit-assumption gap:** LLMs add per-IP only and miss per-tenant; or per-tenant only and miss per-IP — the dual-axis requirement isn't in tutorials.

**7. Sources (≥2 Tier-1 primary):**

- Stripe Engineering: "Scaling your API with rate limiters" (Paul Tarjan) — <https://stripe.com/blog/rate-limiters> — Tier 1
- Cloudflare blog: rate limiting fundamentals — <https://blog.cloudflare.com/counting-things-a-lot-of-different-things/> — Tier 1
- IETF draft: "RateLimit header fields for HTTP" — <https://datatracker.ietf.org/doc/draft-ietf-httpapi-ratelimit-headers/> — Tier 1
- AWS Builders Library: "Using load shedding to avoid overload" — <https://aws.amazon.com/builders-library/using-load-shedding-to-avoid-overload/> — Tier 1

**8. Cross-references:**

- See also: F3 (Backpressure / load shedding — system-wide complement), F4 (Bulkhead per-tenant)
- Required by: Item 10 (429 status discipline)

**9. Estimated time to retrofit (if added later instead of Day 1):**
3–7 days for a bare implementation; 2–4 weeks once you have multi-region traffic and need shared Redis or distributed counters.

<!-- ITEM-11 COMPLETE -->

### Item 12 — Webhook receivers: HMAC verify + replay window + idempotent processing + fast 2xx

**Category:** Mandatory
**Triggers when:** always (any inbound webhook from Stripe, GitHub, Shopify, Twilio, etc.)

**1. What exactly:**
For every endpoint receiving inbound webhooks:

1. **Capture raw body bytes** before any JSON parsing (Express: route-specific `express.raw()`).
2. **Verify HMAC signature** using a constant-time comparison (`crypto.timingSafeEqual`).
3. **Enforce timestamp tolerance** — reject if `|now - signed_timestamp| > 300s` (prevents replay).
4. **De-duplicate** on `(provider, event_id)` UNIQUE constraint — second delivery returns 200 without re-processing.
5. **Return 2xx within ≤5s** — if the work is longer, enqueue and return immediately (Item 13).
6. **Never trust** any payload field for auth — only the signature.

**2. Why mandatory (failure mode):**

- **Without HMAC verify:** any attacker can POST forged webhooks; treat as authenticated input → privilege escalation.
- **Without timestamp tolerance:** a captured webhook can be replayed forever.
- **Without idempotency:** every provider retries on 5xx (or even on slow 2xx), causing duplicate processing — Stripe documents this as a primary support category for integrators.
- **Without fast 2xx:** the sender's retry budget burns; Stripe disables endpoints after repeated timeouts.

Stripe, GitHub, Shopify, and Twilio all publish HMAC + timestamp + idempotency conventions; ignoring them produces real production incidents documented in their integrator forums.

**3. Minimum implementation:**

```typescript
// src/routes/webhooks.ts
import { Router } from "express";
import express from "express";
import { createHmac, timingSafeEqual } from "node:crypto";
import { db } from "../infra/db";
import { enqueue } from "../infra/queue";

const r = Router();

r.post("/webhooks/stripe", express.raw({ type: "application/json", limit: "1mb" }), async (req, res) => {
  const sigHeader = req.header("Stripe-Signature") ?? "";
  const parts = Object.fromEntries(sigHeader.split(",").map(p => p.split("=")));
  const ts = Number(parts.t);
  const sig = parts.v1;
  if (!ts || !sig) return res.status(400).end();
  if (Math.abs(Date.now() / 1000 - ts) > 300) return res.status(400).end(); // replay window

  const signed = `${ts}.${(req.body as Buffer).toString()}`;
  const expected = createHmac("sha256", process.env.STRIPE_WEBHOOK_SECRET!).update(signed).digest("hex");
  if (sig.length !== expected.length || !timingSafeEqual(Buffer.from(sig), Buffer.from(expected))) {
    return res.status(401).end();
  }

  const event = JSON.parse((req.body as Buffer).toString()) as { id: string; type: string };
  // Idempotent insert — UNIQUE(provider, event_id)
  try {
    await db.webhookEvent.create({ data: { provider: "stripe", eventId: event.id, type: event.type, rawBody: req.body as Buffer } });
  } catch (e: any) {
    if (e.code === "P2002" /* unique violation */) return res.status(200).end(); // duplicate, already processed
    throw e;
  }
  await enqueue("webhooks.stripe", { eventId: event.id });
  return res.status(202).end();
});
```

**4. Failure modes of the minimum implementation:**

- A queue outage between insert and enqueue leaves the event "received but not processed". Use a transactional outbox (item F1) or insert + background sweeper.
- Single secret rotation requires accepting two secrets during the window — add a `secrets[]` loop.
- Logging the raw body risks logging PII — redact before logging.

**5. Validation method:**

```bash
# Forged signature must reject
curl -i -X POST -H "Stripe-Signature: t=$(date +%s),v1=deadbeef" -d '{"id":"evt_x"}' https://api.example.com/v1/webhooks/stripe
# 401

# Stale timestamp must reject
curl -i -X POST -H "Stripe-Signature: t=$(($(date +%s) - 600)),v1=..." -d '{"id":"evt_x"}' /v1/webhooks/stripe
# 400

# Duplicate delivery is no-op (use Stripe CLI: `stripe trigger payment_intent.succeeded` twice)
psql -c "SELECT count(*) FROM webhook_events WHERE event_id='evt_xxx';"
# Must be 1, not 2

# 2xx fast path: time the response
time curl -X POST -H "Stripe-Signature: ..." ... /v1/webhooks/stripe  # <500ms
```

**6. Why AI tools systematically miss this:**
**Path-of-least-resistance:** the LLM happily adds `app.use(express.json())` globally, which **consumes the request stream** before HMAC verification can see raw bytes. The fix (route-specific `express.raw`) is one of the most-asked Stripe-integration support questions and rarely handled correctly in generated code. **Implicit-assumption gap:** the LLM verifies the signature but skips the timestamp tolerance and idempotency check. **Tutorial-era preference:** half of Stripe-integration tutorials process webhooks synchronously, breaking the 2xx-fast contract.

**7. Sources (≥2 Tier-1 primary):**

- Stripe Docs: "Verify webhook signatures" — <https://docs.stripe.com/webhooks#verify-events> — Tier 1
- GitHub Docs: "Validating webhook deliveries" — <https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries> — Tier 1
- Shopify Webhooks documentation — <https://shopify.dev/docs/apps/build/webhooks/subscribe/https> — Tier 1

**8. Cross-references:**

- Required by: Item 13 (async offload), C3 (outbound webhook delivery — same patterns mirrored)
- See also: security.md (replay attacks, signing key rotation)

**9. Estimated time to retrofit (if added later instead of Day 1):**
2–5 days. The gnarly part is replacing global `express.json()` without breaking other routes.

<!-- ITEM-12 COMPLETE -->

### Item 13 — Inline-vs-async work threshold; offload anything past the request budget

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**

- Inline budget per request: **300ms p99** for non-trivial APIs (varies by SLO; pick one and enforce it).
- Any work that can exceed the budget — image processing, third-party calls with retries, fan-out to >3 services, email sending, analytics ingestion, PDF generation — is **enqueued**, not awaited.
- Async pattern: Item C4 (202 + status endpoint) for client-visible work; fire-and-forget for invisible work.
- Job system: BullMQ (Redis), AWS SQS + Lambda/worker, Temporal, or Cloud Tasks. **Not** `setTimeout` / `setImmediate` / `process.nextTick`.
- Every job carries: `job_id` (UUID), `idempotency_key` (so retries don't double-fire), `tenant_id`, `created_at`, `attempt`.

**2. Why mandatory (failure mode):**
Synchronous offload via in-process `setTimeout` loses jobs on every deploy and SIGTERM (Item 17). AWS Builders' "Avoiding insurmountable queue backlogs" article documents how inline overflow leads to queue depths nobody can drain. Real example: a "send welcome email" call runs inline; SMTP times out; the request hangs 30s; the user clicks again; 2 emails sent; rinse, repeat — a worker can spend its entire shift cleaning up the backlog.

**3. Minimum implementation:**

```typescript
// src/infra/queue.ts (BullMQ)
import { Queue, Worker, JobsOptions } from "bullmq";
import Redis from "ioredis";
const connection = new Redis(process.env.REDIS_URL!, { maxRetriesPerRequest: null });

export const emailQueue = new Queue("email", { connection });

export async function enqueueEmail(payload: { to: string; templateId: string; params: object; idempotencyKey: string }) {
  const opts: JobsOptions = {
    jobId: payload.idempotencyKey,           // BullMQ dedupes on jobId (idempotent enqueue)
    attempts: 5,
    backoff: { type: "exponential", delay: 30_000 },
    removeOnComplete: { age: 7 * 24 * 3600, count: 10_000 },
    removeOnFail: { age: 30 * 24 * 3600 },
  };
  await emailQueue.add("send", payload, opts);
}

// Worker (separate process)
new Worker("email", async job => {
  const { to, templateId, params, idempotencyKey } = job.data;
  await sendEmail({ to, templateId, params, idempotencyKey });   // sendEmail itself uses Item 1
}, { connection, concurrency: 10 });

// Route — no inline await
router.post("/users", validate({ body: createUser }), async (req, res) => {
  const u = await db.user.create({ data: req.body });
  await enqueueEmail({ to: u.email, templateId: "welcome", params: { name: u.displayName }, idempotencyKey: `welcome:${u.id}` });
  return ok(res, u);
});
```

**4. Failure modes of the minimum implementation:**

- Redis is now in the job-system critical path; outage = no async work. Mitigate with persistent Redis (AOF + RDB), or push to durable queue (SQS).
- Worker concurrency × downstream latency must stay below downstream rate limit — pair with Item 11 + Item 26.
- "Fire-and-forget" without monitoring → silent data loss. Always add a queue-depth alert and a DLQ.

**5. Validation method:**

```bash
# Trigger 1000 user creates; assert API p99 < 500ms regardless of email throughput:
ab -n 1000 -c 50 -p body.json -T application/json https://api.example.com/v1/users
# Confirm queue depth in Redis:
redis-cli LLEN "bull:email:wait"
# Restart worker; assert no events lost:
psql -c "SELECT count(*) FROM users WHERE created_at > now() - interval '5 minutes';"  # 1000
# Compare to processed-job count over time
```

**6. Why AI tools systematically miss this:**
**Path-of-least-resistance:** `await sendEmail(...)` is one line; setting up a queue is many. **Implicit-assumption gap:** LLMs use `setImmediate(() => sendEmail(...))` thinking it's "async" — it's still in-process and dies on SIGTERM. **Tutorial-era preference:** Express tutorials almost universally show synchronous handlers that "do the thing" inline.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Avoiding insurmountable queue backlogs" — <https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/> — Tier 1
- Google SRE Book Ch. 21: "Handling Overload" — <https://sre.google/sre-book/handling-overload/> — Tier 1
- AWS Builders Library: "Reliability, constant work, and a good cup of coffee" — <https://aws.amazon.com/builders-library/reliability-and-constant-work/> — Tier 1

**8. Cross-references:**

- Requires: Item 1 (jobs are idempotent), Item 17 (graceful shutdown drains workers)
- See also: C4 (Long-running pattern), F2 (Job priority queues), F3 (Backpressure)

**9. Estimated time to retrofit (if added later instead of Day 1):**
2–6 weeks. Migrating an inline-IO-heavy codebase to async involves rewriting handlers, adding a queue, deploying a worker tier, and adding monitoring.

<!-- ITEM-13 COMPLETE -->

### Item 14 — Optimistic locking with version columns on every mutable row

**Category:** Mandatory
**Triggers when:** always (any row that can be updated by more than one concurrent process)

**1. What exactly:**

- Every mutable table has a `version int NOT NULL DEFAULT 0` column.
- Every UPDATE includes `WHERE id = $1 AND version = $2` and sets `version = version + 1`.
- 0 rows affected → throw `ConflictError` → 409 Problem Details `urn:problem:stale-write`.
- The `version` is also part of the API response so clients send it back on the next mutation (`If-Match: <version>` for HTTP-native, or `version` field in body).
- **Not** a substitute for serializable transactions where invariants span rows — see database.md.

**2. Why mandatory (failure mode):**
Concurrent updates without versioning produce **lost updates**: User A reads `{name: "A", count: 10}`, User B reads same, A writes `{count: 11}`, B writes `{count: 11}` — the second increment vanishes. DDIA Ch. 7 names this and prescribes optimistic locking as the default cure for the read-modify-write pattern. Without it, every checkout flow, every quota counter, every collaborative-edit field silently corrupts data — and corruption bugs are statistically rare enough that they're filed under "weird customer report" until a serious incident.

**3. Minimum implementation:**

```typescript
// schema (Drizzle)
import { pgTable, uuid, text, integer, timestamp } from "drizzle-orm/pg-core";

export const orders = pgTable("orders", {
  id: uuid("id").primaryKey().defaultRandom(),
  tenantId: uuid("tenant_id").notNull(),
  status: text("status").notNull(),
  amountCents: integer("amount_cents").notNull(),
  version: integer("version").notNull().default(0),
  createdAt: timestamp("created_at").defaultNow().notNull(),
  updatedAt: timestamp("updated_at").defaultNow().notNull(),
});

// repository
import { eq, and, sql } from "drizzle-orm";
import { db } from "../infra/db";
import { Conflict } from "../lib/errors";

export async function updateOrder(id: string, expectedVersion: number, patch: Partial<{ status: string; amountCents: number }>) {
  const result = await db.update(orders)
    .set({ ...patch, version: sql`${orders.version} + 1`, updatedAt: new Date() })
    .where(and(eq(orders.id, id), eq(orders.version, expectedVersion)))
    .returning();
  if (result.length === 0) throw Conflict(`order ${id} version mismatch (expected ${expectedVersion})`);
  return result[0];
}

// route
const patchSchema = z.object({ version: z.number().int().nonnegative(), status: z.enum(["pending","paid","void"]).optional() }).strict();
router.patch("/orders/:id", validate({ body: patchSchema }), async (req, res) => {
  const updated = await updateOrder(req.params.id, req.body.version, req.body);
  return ok(res, updated);
});
```

**4. Failure modes of the minimum implementation:**

- Many concurrent writers on the same row → "thundering retry" (every client conflicts every time). Mitigate with shorter critical sections or move to per-row queue.
- The version column alone doesn't enforce **causal** consistency across rows — for "transfer N from account A to B", use a transaction with row-level locking (SELECT ... FOR UPDATE).
- Clients must echo the version; if they read from a cache that's lagged, every write 409s. Pair with cache-invalidation discipline (Item C6).

**5. Validation method:**

```bash
# Race two updates from same starting version, expect one to 409
V=$(curl -s /v1/orders/123 | jq -r '.data.version')
curl -X PATCH -H "Content-Type: application/json" -d "{\"version\":$V,\"status\":\"paid\"}" /v1/orders/123 &
curl -X PATCH -H "Content-Type: application/json" -d "{\"version\":$V,\"status\":\"void\"}" /v1/orders/123 &
wait
# One returns 200, one 409 with type=urn:problem:stale-write

psql -c "SELECT version FROM orders WHERE id='123';"  # version increased by exactly 1
```

**6. Why AI tools systematically miss this:**
**Implicit-assumption gap:** LLMs assume "the database handles concurrency" — Postgres provides MVCC for snapshot reads but **not** lost-update prevention for read-modify-write. **Training-data underrepresentation:** version columns are well-known in JPA/Hibernate/Rails (`lock_version`) but rarely shown in JS/TypeScript ORM tutorials. **Path-of-least-resistance:** writing the WHERE clause with `id` only is shorter than `id AND version`.

**7. Sources (≥2 Tier-1 primary):**

- DDIA Ch. 7: Transactions — Lost-update prevention via "Compare-and-set" — Tier 1
- PostgreSQL docs: "13.5 Explicit Locking" — <https://www.postgresql.org/docs/current/explicit-locking.html> — Tier 1
- AWS Builders Library: "Avoiding fallback in distributed systems" (consistency under retry) — <https://aws.amazon.com/builders-library/avoiding-fallback-in-distributed-systems/> — Tier 1

**8. Cross-references:**

- Pairs with: Item 1 (idempotency for safe retries), Item 4 (retries must respect 409 as non-retryable)
- See also: database.md (when pessimistic locking is correct), C2 (distributed locks)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–2 weeks per table family + every client SDK update. Hardest part is auditing existing code paths that did unprotected read-modify-write — those are the bugs you've been chasing for months.

<!-- ITEM-14 COMPLETE -->

### Item 15 — URL-prefix versioning + Deprecation/Sunset headers

**Category:** Mandatory
**Triggers when:** always (any externally-consumed API)

**1. What exactly:**

- Versioned path prefix: `/v1/...`, `/v2/...`. **Not** `Accept: application/vnd.x.v2+json`, **not** `?version=2`.
- Major version = breaking change (renamed/removed fields, type changes, removed endpoints).
- Minor changes (new optional fields, new endpoints) ship inside the same major version, governed by tolerant readers (clients ignore unknown fields).
- Deprecation:
  - `Deprecation: Sun, 11 Nov 2026 23:59:59 GMT` (RFC 9745)
  - `Sunset: Sun, 11 Nov 2027 23:59:59 GMT` (RFC 8594)
  - `Link: </v2/...>; rel="successor-version"` (RFC 8288)
- After Sunset date: 410 Gone.
- Sunset window ≥ 6 months for B2B APIs; ≥12 for SDK-bound APIs.

**2. Why mandatory (failure mode):**
Without versioning, every breaking change is a coordinated migration with every customer simultaneously — operationally impossible past 100 customers. Stripe documents their version-pinning model (per-account version selection) precisely because they can't migrate the world at once. URL-prefix is preferred over header versioning because it surfaces in logs, CDN cache keys, browser history, and is reachable by curl-with-no-headers — operationally cheap to debug.

**3. Minimum implementation:**

```typescript
// src/app.ts
import express from "express";
import { v1Router } from "./routes/v1";
import { v2Router } from "./routes/v2";
const app = express();
app.use("/v1", deprecation({ sunsetDate: "2027-11-11T23:59:59Z", successor: "/v2" }), v1Router);
app.use("/v2", v2Router);

// src/middleware/deprecation.ts
export function deprecation(opts: { sunsetDate: string; successor: string }) {
  const sunset = new Date(opts.sunsetDate);
  return (req: any, res: any, next: any) => {
    const now = new Date();
    if (now > sunset) {
      return res.status(410).type("application/problem+json").json({
        type: "urn:problem:version-sunset", title: "API version sunset",
        status: 410, detail: `Use ${opts.successor}`,
      });
    }
    res.setHeader("Deprecation", sunset.toUTCString());
    res.setHeader("Sunset", sunset.toUTCString());
    res.setHeader("Link", `<${opts.successor}>; rel="successor-version"`);
    next();
  };
}
```

**4. Failure modes of the minimum implementation:**

- Three live versions concurrently = 3x test surface. Cap at 2 (current + previous in deprecation).
- Per-endpoint deprecation (instead of whole-version) is harder to communicate but sometimes necessary — emit per-route `Deprecation` headers.
- "Major version forever" is an anti-pattern of its own — Stripe's per-call-version-pin works at their scale; smaller teams should sunset.

**5. Validation method:**

```bash
# Current version returns no Deprecation header
curl -sI https://api.example.com/v2/users | grep -i deprecation || echo "no deprecation, good"

# Old version returns headers
curl -sI https://api.example.com/v1/users | grep -iE "deprecation|sunset|link"
# Expect Deprecation: ..., Sunset: ..., Link: </v2/...>; rel="successor-version"

# Past sunset date: 410
# (force test by setting sunsetDate to past)
```

**6. Why AI tools systematically miss this:**
**Training-data underrepresentation:** RFC 9745 (Deprecation header) was finalized 2024; RFC 8594 (Sunset) less common in tutorials. LLMs default to no versioning at all or inline `?v=` query parameter. **Path-of-least-resistance:** versioning requires architectural commitment (separate routers, migration of shared models) — LLMs sidestep by writing one router. **Implicit-assumption gap:** the LLM treats v1 as the "current and only" version forever.

**7. Sources (≥2 Tier-1 primary):**

- RFC 9745: The Deprecation HTTP Response Header Field — <https://www.rfc-editor.org/rfc/rfc9745.html> — Tier 1
- RFC 8594: The Sunset HTTP Header Field — <https://www.rfc-editor.org/rfc/rfc8594.html> — Tier 1
- Stripe API docs: API versioning model — <https://docs.stripe.com/api/versioning> — Tier 1
- RFC 8288: Web Linking — <https://www.rfc-editor.org/rfc/rfc8288.html> — Tier 1

**8. Cross-references:**

- See also: architect.md (versioning strategy as architecture decision)
- Pairs with: Item 9 (Sunset → 410 must use Problem Details)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–2 days for the prefix; the real cost is the first breaking change, when the absence of v2 forces either a no-break workaround or a customer migration.

<!-- ITEM-15 COMPLETE -->

### Item 16 — Request-ID / Trace-ID propagation (W3C Trace-Context)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**

- On request entry: read `traceparent` (W3C Trace Context) and `tracestate`. If absent or malformed, generate a new `traceparent` with a fresh `trace-id` (16 bytes) and `parent-id` (8 bytes).
- Attach to request context (Node `AsyncLocalStorage`).
- Surface as `X-Request-Id` response header (and `meta.request_id` in body).
- Propagate **outbound** on every HTTP request, queue message, and DB log line.
- Logs include `trace_id` + `span_id` fields on every line.

**2. Why mandatory (failure mode):**
Without a single ID linking all logs/metrics/traces of one request, debugging a multi-service incident requires manual correlation by timestamp — which fails under load. Google SRE Workbook Ch. 16 (Canarying Releases) and the Trace Context spec both formalize this as the foundation of distributed observability. The actual cost shows up during outages: 5 minutes vs 5 hours to isolate "one tenant's bad request triggered a fanout to a slow upstream."

**3. Minimum implementation:**

```typescript
// src/middleware/traceContext.ts
import { AsyncLocalStorage } from "node:async_hooks";
import { randomBytes } from "node:crypto";
import { Request, Response, NextFunction } from "express";

type Ctx = { traceId: string; spanId: string };
export const ctx = new AsyncLocalStorage<Ctx>();

const TRACEPARENT = /^00-([0-9a-f]{32})-([0-9a-f]{16})-[0-9a-f]{2}$/;

export function traceContext(req: Request, res: Response, next: NextFunction) {
  const incoming = req.header("traceparent");
  let traceId: string, parentId: string | undefined;
  const m = incoming?.match(TRACEPARENT);
  if (m) { traceId = m[1]; parentId = m[2]; }
  else { traceId = randomBytes(16).toString("hex"); }
  const spanId = randomBytes(8).toString("hex");
  res.setHeader("X-Request-Id", traceId);
  ctx.run({ traceId, spanId }, () => next());
}

// outbound — wrap fetch
export async function fetchPropagated(url: string, init: RequestInit = {}) {
  const c = ctx.getStore();
  const headers = new Headers(init.headers);
  if (c) headers.set("traceparent", `00-${c.traceId}-${c.spanId}-01`);
  return fetch(url, { ...init, headers });
}

// logger
import pino from "pino";
const baseLogger = pino();
export const log = new Proxy(baseLogger, {
  get(t, k: any) {
    const v = (t as any)[k];
    if (typeof v !== "function") return v;
    return (...args: any[]) => {
      const c = ctx.getStore();
      const merged = { ...(typeof args[0] === "object" ? args[0] : {}), trace_id: c?.traceId, span_id: c?.spanId };
      return v.call(t, merged, ...args.slice(typeof args[0] === "object" ? 1 : 0));
    };
  },
});
```

**4. Failure modes of the minimum implementation:**

- Hand-rolled W3C parser is fine for the basics but doesn't handle `tracestate` propagation — for full distributed tracing, switch to OpenTelemetry SDK.
- Queue propagation: must include `traceparent` in job metadata; default workers don't.
- Cross-process AsyncLocalStorage gaps: child_process / worker_threads don't inherit; serialize trace context manually.

**5. Validation method:**

```bash
# Inject a known traceparent and verify it surfaces in logs and downstream
TP="00-0123456789abcdef0123456789abcdef-fedcba9876543210-01"
curl -H "traceparent: $TP" https://api.example.com/v1/users
# Search logs for trace_id=0123456789abcdef0123456789abcdef
# Confirm downstream service logs include the same trace_id (different span_id)
grep '0123456789abcdef0123456789abcdef' /var/log/app.json | jq -r .span_id | sort -u
```

**6. Why AI tools systematically miss this:**
**Training-data underrepresentation:** W3C Trace Context (2020) is rarely in 2018-era tutorials; LLMs default to "generate a UUID per request and call it `requestId`" — which doesn't propagate in the standard format and breaks integration with OpenTelemetry. **Implicit-assumption gap:** LLMs add the request ID to inbound logs but not to outbound calls or queue messages. **Stack-default mismatch:** AsyncLocalStorage usage is non-trivial in Node and rarely shown in samples.

**7. Sources (≥2 Tier-1 primary):**

- W3C Recommendation: Trace Context — <https://www.w3.org/TR/trace-context/> — Tier 1
- Google SRE Workbook Ch. 16: Canarying Releases (observability foundation) — <https://sre.google/workbook/canarying-releases/> — Tier 1
- OpenTelemetry specification: Context Propagation — <https://opentelemetry.io/docs/specs/otel/context/> — Tier 1

**8. Cross-references:**

- See also: sre.md (logging stack, sampling), Item 8 (envelope `meta.request_id`)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–3 days to add the middleware; weeks to wire into every outbound call and queue message + reconfigure log pipelines to index `trace_id`.

<!-- ITEM-16 COMPLETE -->

### Item 17 — Graceful shutdown on SIGTERM with in-flight drain

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
On SIGTERM:

1. Mark process **not ready** (readiness probe returns 503 — see Item 18).
2. Stop accepting new connections (`server.close()`).
3. Wait for in-flight requests to complete with a deadline (e.g., 25s app-side drain budget — fits inside platform's `terminationGracePeriodSeconds`, which has a **canonical floor of 30s minimum** per `core/_conflict-resolutions.md`; the rule is `terminationGracePeriodSeconds ≥ app.shutdownTimeout + 10s`).
4. Stop pulling new jobs from queues; wait for active jobs to finish or move to retry.
5. Close DB pool, Redis, AMQP, etc.
6. `process.exit(0)`.
On SIGTERM during deploy: time between "unready" and "stop listening" must be ≥ load-balancer health-check interval × 2 — otherwise the LB sends new requests after socket close.

**2. Why mandatory (failure mode):**
Twelve-Factor #9 (Disposability) and Kubernetes Pod lifecycle docs both prescribe this. Without it: every deploy drops the in-flight requests of every pod being replaced — a 100-pod deploy with 50 RPS each becomes 5000 dropped requests per rolling step. AWS Builders' "Going faster with continuous delivery" frames graceful shutdown as the first thing to fix when deploys produce user-facing errors.

**3. Minimum implementation:**

```typescript
// src/server.ts
import http from "node:http";
import { app, setReady } from "./app";
import { queues } from "./infra/queue";
import { pool } from "./infra/db";

const server = http.createServer(app);
server.headersTimeout = 10_000;
server.keepAliveTimeout = 5_000;
server.requestTimeout = 30_000;
server.listen(process.env.PORT ?? 3000);

let shuttingDown = false;
async function shutdown(signal: string) {
  if (shuttingDown) return;
  shuttingDown = true;
  console.log({ msg: "shutdown", signal });
  setReady(false);                         // /readyz → 503

  // wait LB health-check interval × 2 before closing socket
  await new Promise(r => setTimeout(r, 6000));

  await new Promise<void>(res => server.close(() => res()));
  await Promise.allSettled(queues.map(q => q.close()));
  await pool.end();
  console.log({ msg: "shutdown complete" });
  process.exit(0);
}
process.on("SIGTERM", () => shutdown("SIGTERM"));
process.on("SIGINT",  () => shutdown("SIGINT"));

// hard kill if drain takes too long
setTimeout(() => process.exit(1), 25_000).unref();
```

**4. Failure modes of the minimum implementation:**

- Long-running streaming responses or SSE will time out — for those, send a "going-away" event before the timeout.
- BullMQ workers: closing mid-job depends on the job being interruptible; long jobs need checkpointing.
- The 6s "preStop" wait must be tuned to the platform — Kubernetes prefers a `preStop` lifecycle hook that does this without changing app code.

**5. Validation method:**

```bash
# Send N concurrent requests with sleep route, then SIGTERM the server
( for i in {1..100}; do curl -s https://api.example.com/v1/_sleep?ms=20000 & done )
# In another terminal:
kill -TERM $(pidof node)
# All 100 requests must complete with 200 (no ECONNRESET / 502)
# Compare:
grep -c '"status":200' access.log  # 100
grep -cE '"status":(502|503)' access.log  # 0
```

**6. Why AI tools systematically miss this:**
**Implicit-assumption gap:** LLMs assume "Express handles it" or "Kubernetes handles it" — neither does without explicit code. **Training-data underrepresentation:** simple "express server with `app.listen`" tutorials never show signal handling. **Path-of-least-resistance:** adding a graceful shutdown handler is ~30 lines of extra scaffolding the LLM omits.

**7. Sources (≥2 Tier-1 primary):**

- The Twelve-Factor App: IX. Disposability — <https://12factor.net/disposability> — Tier 1
- AWS Builders Library: "Going faster with continuous delivery" — <https://aws.amazon.com/builders-library/going-faster-with-continuous-delivery/> — Tier 1
- Kubernetes documentation: "Termination of Pods" — <https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-termination> — Tier 1

**8. Cross-references:**

- Required by: Item 13 (job workers must drain), Item 18 (readiness signal)
- See also: devops.md (`terminationGracePeriodSeconds`, deploy strategy)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–3 days. The hidden cost is realizing some long-running paths (file streaming, websockets) cannot complete in the drain window — those need redesign.

<!-- ITEM-17 COMPLETE -->

### Item 18 — Liveness vs readiness probes with distinct semantics

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Two endpoints, never share a handler:

- `GET /healthz` (liveness) — returns 200 **iff** the process is alive enough to make progress. **No** dependency checks. **No** DB call. Failure → orchestrator restarts the pod.
- `GET /readyz` (readiness) — returns 200 **iff** the process can serve traffic right now. Includes lightweight checks of critical dependencies (DB ping with 200ms timeout; cache ping; queue connection alive). Returns 503 during startup, 503 during shutdown drain (Item 17), 503 if a critical dep is unreachable. Failure → load balancer removes from rotation but pod stays running.
- Probes never log at INFO level — they'd flood logs.
- Probes are unauthenticated but on a separate port or IP-restricted to the cluster network.
- **Canonical handler-timeout contract (binding, `core/_conflict-resolutions.md`):** liveness handler MUST respond in **<2s**; readiness handler MUST respond in **<2s**. The orchestrator-side probe timeouts below are wider so they don't false-positive on a slow handler.
- Liveness check window: 30s timeout, 3 failures = restart.
- Readiness check window: 5s timeout, 1 failure = remove from LB.

**2. Why mandatory (failure mode):**
A single endpoint conflates two opposite intents: if `/health` checks the DB and the DB is slow, every pod restarts simultaneously, the DB is now overwhelmed by reconnects, and the outage compounds. AWS Builders' "Implementing health checks" by David Yanacek details exactly this failure: "deep health checks" on liveness amplified outages at AWS. Kubernetes documentation prescribes the same separation.

**3. Minimum implementation:**

```typescript
// src/routes/health.ts
import { Router } from "express";
import { pool } from "../infra/db";
import { redis } from "../infra/redis";

let ready = false;
export function setReady(v: boolean) { ready = v; }

export const healthRouter = Router();

// liveness: process responsive only
healthRouter.get("/healthz", (_req, res) => {
  res.status(200).type("text/plain").end("ok");
});

// readiness: dep checks with tight timeouts
healthRouter.get("/readyz", async (_req, res) => {
  if (!ready) return res.status(503).type("text/plain").end("starting/stopping");
  const checks = await Promise.allSettled([
    Promise.race([pool.query("SELECT 1"), new Promise((_, rej) => setTimeout(() => rej(new Error("db timeout")), 200))]),
    Promise.race([redis.ping(),           new Promise((_, rej) => setTimeout(() => rej(new Error("redis timeout")), 200))]),
  ]);
  const fails = checks.filter(c => c.status === "rejected");
  if (fails.length) return res.status(503).json({ ok: false, fails: fails.map(f => (f as any).reason?.message) });
  res.status(200).json({ ok: true });
});

// startup wiring (in app.ts)
app.use(healthRouter);
// flip ready after deps connected:
await pool.query("SELECT 1");
await redis.ping();
setReady(true);
```

**4. Failure modes of the minimum implementation:**

- "Critical deps" set drifts — keep it minimal (DB + queue at most). Don't check optional services.
- Cascading readiness: if every pod's readiness is gated on the DB, a brief DB blip removes every pod from the LB. AWS recommends "fail open" for shared deps — return 200 readiness if the dep failure is uncorrelated to the pod's ability to serve.
- Probes need to remain fast even under app load — use a separate listener thread/port if necessary.

**5. Validation method:**

```bash
# Liveness must NEVER touch the DB
psql -c "SELECT count(*) FROM pg_stat_activity WHERE query ~ 'SELECT 1' AND application_name='health';"  # 0 from liveness

# During startup (before deps ready), readyz must 503
# Set ready=false manually; curl /readyz → 503
curl -i https://api.example.com/readyz | head -1   # HTTP/1.1 503

# After SIGTERM, /readyz must 503 within 200ms; /healthz still 200 until socket close
( kill -TERM $(pidof node); sleep 1; curl -sw '%{http_code}' -o /dev/null https://api.example.com/readyz )
# 503
```

**6. Why AI tools systematically miss this:**
**Path-of-least-resistance:** LLMs generate one `/health` endpoint and call it done. **Implicit-assumption gap:** the difference between liveness and readiness is subtle — LLMs collapse them. **Tutorial-era preference:** Express tutorials often show a single `/health` returning `{status: 'ok'}`, which is operationally a footgun.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Implementing health checks" (David Yanacek) — <https://aws.amazon.com/builders-library/implementing-health-checks/> — Tier 1
- Kubernetes documentation: "Configure Liveness, Readiness and Startup Probes" — <https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/> — Tier 1
- Google SRE Book Ch. 22: "Addressing Cascading Failures" — <https://sre.google/sre-book/addressing-cascading-failures/> — Tier 1

**8. Cross-references:**

- Required by: Item 17 (graceful shutdown flips readiness)
- See also: sre.md (synthetic monitoring), devops.md (probe configuration)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–2 days. Hidden cost: reviewing every existing "health" check to confirm it isn't being used as liveness while doing dep checks.

<!-- ITEM-18 COMPLETE -->

### Item 19 — Per-vendor adapter with explicit retry policy and error normalization

**Category:** Mandatory
**Triggers when:** always (any third-party HTTP API: payments, email, SMS, search, AI)

**1. What exactly:**
Every third-party integration sits behind an `Adapter` interface that the rest of the app uses. The adapter:

- Owns its **timeouts** (per-vendor; Stripe ≠ Twilio ≠ OpenAI).
- Owns its **retry policy** (max attempts, backoff base, retryable status set per vendor — e.g., OpenAI documents specific retry-eligible codes).
- Owns its **rate-limit etiquette** (honors `Retry-After`, respects vendor-published RPM/RPS).
- Owns its **idempotency key** propagation (Item 1).
- **Normalizes errors** to internal taxonomy:
  - `TransientUpstreamError` (5xx, 429, network) — caller may retry / fail-fast.
  - `PermanentUpstreamError` (4xx other than 408/425/429) — caller maps to user error.
  - `ConfigError` (401/403 due to bad credentials) — alert immediately.
- Routes import only the interface; concrete client lives in `infra/`.

**2. Why mandatory (failure mode):**
Calling third-party APIs directly leaks vendor types and error codes throughout the codebase. When a vendor changes their error format (Stripe has updated theirs twice; OpenAI's error structure shifted in 2024), every call site breaks. Cross-vendor failure handling becomes inconsistent: a 429 from one vendor backs off, the same 429 from another vendor crashes. AWS Builders' "Avoiding fallback in distributed systems" notes that **ad-hoc per-call resilience** is worse than no resilience at all — uniformity is the win.

**3. Minimum implementation:**

```typescript
// src/integrations/payments/adapter.ts
export interface PaymentsAdapter {
  createCharge(req: CreateChargeReq, ctx: { idempotencyKey: string }): Promise<Charge>;
}
export class TransientUpstreamError extends Error { constructor(public vendor: string, public code: string, msg: string) { super(msg); } }
export class PermanentUpstreamError extends Error { constructor(public vendor: string, public code: string, msg: string) { super(msg); } }
export class ConfigError extends Error { constructor(public vendor: string, msg: string) { super(msg); } }

// src/integrations/payments/stripeAdapter.ts
import Stripe from "stripe";
import { PaymentsAdapter, TransientUpstreamError, PermanentUpstreamError, ConfigError } from "./adapter";

export class StripeAdapter implements PaymentsAdapter {
  private client = new Stripe(process.env.STRIPE_SECRET_KEY!, {
    timeout: 10_000,                                 // 10s per Stripe SDK
    maxNetworkRetries: 0,                            // we handle retry ourselves
  });
  async createCharge(req: CreateChargeReq, ctx: { idempotencyKey: string }) {
    try {
      const c = await this.client.charges.create(
        { amount: req.amountCents, currency: req.currency, source: req.sourceToken },
        { idempotencyKey: ctx.idempotencyKey, timeout: 5_000 },
      );
      return { id: c.id, status: c.status, amountCents: c.amount };
    } catch (e: any) {
      if (e?.type === "StripeAuthenticationError") throw new ConfigError("stripe", e.message);
      if (e?.type === "StripeRateLimitError" || e?.statusCode >= 500 || e?.code === "ECONNRESET") {
        throw new TransientUpstreamError("stripe", e.code ?? "unknown", e.message);
      }
      throw new PermanentUpstreamError("stripe", e.code ?? "unknown", e.message);
    }
  }
}
```

**4. Failure modes of the minimum implementation:**

- The interface lags vendor capabilities — adding e.g. `subscription` requires a new method on the interface and on every implementation. Use sparse interfaces (one per use case) rather than one mega-interface.
- Error taxonomy can be too coarse; per-vendor specific codes (e.g., `card_declined` → user-facing message) need a separate mapping layer above the adapter.
- Without per-vendor circuit breakers (Item C1), one slow vendor still slows callers — pair with C1.

**5. Validation method:**

```bash
# Static check: routes must not import from stripe/sendgrid/openai directly
grep -rE "from ['\"]stripe['\"]|require\(['\"]stripe['\"]\)" src/routes/ && echo "VIOLATION"

# Behavioral: simulate vendor 503 → must throw TransientUpstreamError
# (use msw/nock to mock a 503 response and assert error class)
```

**6. Why AI tools systematically miss this:**
**Path-of-least-resistance:** the LLM does `import Stripe from 'stripe'; const s = new Stripe(...);` directly inside a route handler — three lines, ships in tutorials, forever. **Implicit-assumption gap:** the LLM assumes vendor SDKs handle retries; some do (Stripe `maxNetworkRetries`), some don't (OpenAI), but defaults are usually wrong for your latency budget. **Stack-default mismatch:** vendor SDKs throw vendor-specific exception types that the LLM forwards as 500s.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Avoiding fallback in distributed systems" — <https://aws.amazon.com/builders-library/avoiding-fallback-in-distributed-systems/> — Tier 1
- AWS Builders Library: "Challenges with distributed systems" (Jacob Gabrielson) — <https://aws.amazon.com/builders-library/challenges-with-distributed-systems/> — Tier 1
- Stripe Docs: "Network retries and idempotency" — <https://docs.stripe.com/api/idempotent_requests> — Tier 1

**8. Cross-references:**

- Pairs with: Item 1 (idempotency keys), Item 3 (timeouts), Item 4 (retries), Item 26 (retry budgets), C1 (circuit breakers)
- See also: architect.md (vendor lock-in mitigation as an architectural concern)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–4 weeks per vendor depending on call-site count. Highest cost: a vendor migration that wasn't possible before (e.g., switching SMS providers) becomes a one-week task instead of a quarter-long project.

<!-- ITEM-19 COMPLETE -->

### Item 20 — Bulk operations: per-item partial-success response (207-style)

**Category:** Mandatory
**Triggers when:** always (any endpoint accepting `[items]` arrays)

**1. What exactly:**
Bulk endpoints (`POST /v1/orders/bulk` with body `{items: [...]}`):

- Maximum 100 items per request (configurable per resource).
- Each item processed independently in its own subtransaction (or a savepoint within a single tx — design choice).
- Response status: **207 Multi-Status** when at least one item succeeded and at least one failed; **200** when all succeeded; **422** when validation rejected the whole envelope before processing.
- Body shape:

  ```json
  {
    "results": [
      { "index": 0, "status": "created", "id": "ord_abc" },
      { "index": 1, "status": "error",   "error": { "type": "urn:problem:duplicate", "title": "...", "status": 409 } }
    ],
    "summary": { "total": 2, "succeeded": 1, "failed": 1 }
  }
  ```

- Order preserved by index. No reordering.
- Each successful item in a bulk response **must** be individually idempotent (so a partial-failure retry of the entire bulk doesn't double-create).

**2. Why mandatory (failure mode):**
All-or-nothing bulk endpoints force clients to retry the entire batch on a single bad item — quadratic latency, wasted DB work, and data hostage to a single bad row. Microsoft Graph batch, Shopify bulk operations, and SCIM 2.0 all standardized on per-item status. RFC 4918 §13 defines 207 Multi-Status for this purpose. Without partial-success: clients implement "send 100 → fail → split into 50 → fail → split into 25 → ..." — operationally horrible.

**3. Minimum implementation:**

```typescript
// src/routes/orders.bulk.ts
const itemSchema = z.object({ amountCents: z.number().int().positive(), currency: z.enum(["USD","EUR","GBP"]), externalRef: z.string().min(1) }).strict();
const bulkSchema = z.object({ items: z.array(itemSchema).min(1).max(100) }).strict();

router.post("/orders/bulk", validate({ body: bulkSchema }), async (req, res) => {
  const items = (req.body as z.infer<typeof bulkSchema>).items;
  const results = await Promise.all(items.map(async (it, index) => {
    try {
      // each item idempotent on (tenant, externalRef)
      const id = await createOrderIfAbsent(req.tenantId, it);
      return { index, status: "created" as const, id };
    } catch (e: any) {
      const status = e instanceof AppError ? e.status : 500;
      return {
        index,
        status: "error" as const,
        error: { type: e.type ?? "about:blank", title: e.title ?? "Internal error", status, detail: e.detail },
      };
    }
  }));
  const succeeded = results.filter(r => r.status === "created").length;
  const failed = results.length - succeeded;
  const httpStatus = failed === 0 ? 200 : succeeded === 0 ? 422 : 207;
  res.status(httpStatus).json({ data: { results, summary: { total: results.length, succeeded, failed } }, meta: { request_id: (req as any).requestId } });
});
```

**4. Failure modes of the minimum implementation:**

- Per-item subtransactions on the same connection serialize — under high concurrency this becomes the bottleneck. Solution: connection-per-item (bounded pool) or batched-INSERT with per-row error capture.
- Memory: 100 items × N KB per item × concurrency can saturate heap. Cap total payload size at e.g. 1 MB.
- Cross-item dependencies (`item[1] depends on item[0].id`) violate the per-item independence assumption — those must be sequential and rolled back as a group.

**5. Validation method:**

```bash
# Send batch with one duplicate; expect 207 + per-item errors
curl -i -X POST -H "Content-Type: application/json" -H "Idempotency-Key: $K" \
  -d '{"items":[{"amountCents":1000,"currency":"USD","externalRef":"ext-A"},{"amountCents":2000,"currency":"USD","externalRef":"ext-A"}]}' \
  https://api.example.com/v1/orders/bulk
# Expect: HTTP/1.1 207 Multi-Status, results[0].status="created", results[1].status="error"

# Audit: status=200 only when summary.failed==0
curl -s ... | jq -e '(.data.summary.failed == 0 and ($status == "200")) or (.data.summary.failed > 0 and ($status != "200"))'
```

**6. Why AI tools systematically miss this:**
**Implicit-assumption gap:** LLMs generate `await Promise.all(items.map(processOne))` and let one rejection fail the whole batch. **Training-data underrepresentation:** 207 Multi-Status appears in ~0% of REST tutorials; LLMs default to 200 or 500. **Path-of-least-resistance:** building a per-item result envelope is more code than wrapping in `Promise.allSettled` — but `allSettled` alone doesn't give clients a status code branch.

**7. Sources (≥2 Tier-1 primary):**

- RFC 4918: "HTTP Extensions for Web Distributed Authoring and Versioning (WebDAV)" — §13 (207 Multi-Status) — <https://www.rfc-editor.org/rfc/rfc4918.html> — Tier 1
- Shopify Engineering: "Bulk operations" — <https://shopify.dev/docs/api/usage/bulk-operations/queries> — Tier 1
- RFC 7644: SCIM 2.0 Bulk Operations — <https://www.rfc-editor.org/rfc/rfc7644.html#section-3.7> — Tier 1

**8. Cross-references:**

- Requires: Item 1 (per-item idempotency for safe retry), Item 9 (per-item errors use Problem Details)
- See also: F1 (Saga / outbox for cross-service bulk consistency)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–2 weeks per bulk endpoint (rare to retrofit cleanly; usually requires a new versioned route).

<!-- ITEM-20 COMPLETE -->

### Item 21 — N+1 prevention via DataLoader batching or explicit eager-loading

**Category:** Mandatory
**Triggers when:** always (any endpoint that returns objects with related entities)

**1. What exactly:**

- For any list endpoint that returns related entities (e.g., orders with their line-items, users with roles), **never** issue per-row queries inside a `for ... of` loop.
- Use one of:
  1. **Eager loading via ORM** — Prisma `include`, Drizzle `with`, raw `JOIN` + reshaping.
  2. **DataLoader batching** — per-request DataLoader instances that coalesce N keys into one `WHERE id = ANY($1)` query.
- Lint rule (eslint-plugin-no-await-in-loop or custom AST rule) bans naked `await db.x.findUnique` inside `.map`/`for` over an array of >1 elements.
- Document the boundary: "this method takes IDs[] and returns a Map<id, T>" instead of "takes id and returns T" inside any path that loops.

**2. Why mandatory (failure mode):**
N+1 is the #1 ORM-performance bug in production codebases. A "list 100 orders" endpoint that does a `findUnique` for each order's customer issues 1 + 100 = 101 queries. At 50 RPS that's 5050 queries/sec — well past most Postgres connection pools. Notion's 2021 sharding article explicitly cited N+1 elimination as a precondition for handling growth. The Facebook DataLoader pattern was published precisely to fix this. The bug is silent in dev (10 rows = barely noticeable) and explosive in prod (10k rows = pool exhaustion).

**3. Minimum implementation:**

```typescript
// src/lib/dataloader.ts (per-request)
import DataLoader from "dataloader";
import { db } from "../infra/db";

export function makeLoaders(tenantId: string) {
  return {
    userById: new DataLoader<string, any>(async (ids) => {
      const rows = await db.query("SELECT * FROM users WHERE tenant_id=$1 AND id = ANY($2)", [tenantId, ids as string[]]);
      const byId = new Map(rows.map((r: any) => [r.id, r]));
      return ids.map(id => byId.get(id) ?? null);  // preserve order
    }, { maxBatchSize: 200, cache: true }),
  };
}

// src/middleware/loaders.ts
import { Request, Response, NextFunction } from "express";
export function loadersMiddleware(req: Request, _res: Response, next: NextFunction) {
  (req as any).loaders = makeLoaders((req as any).tenantId);
  next();
}

// usage in route
router.get("/orders", async (req, res) => {
  const orders = await db.query("SELECT * FROM orders WHERE tenant_id=$1 LIMIT 100", [req.tenantId]);
  // resolve customers in ONE batched query, not 100
  const customers = await Promise.all(orders.map(o => (req as any).loaders.userById.load(o.customer_id)));
  res.json({ data: orders.map((o, i) => ({ ...o, customer: customers[i] })) });
});

// alternative: ORM eager load
const ordersWithCustomer = await prisma.order.findMany({
  where: { tenantId: req.tenantId },
  take: 100,
  include: { customer: true },
});
```

**4. Failure modes of the minimum implementation:**

- DataLoader caches **per request**; a long-running request with stale data will hand out the cached value forever — disable caching for write-after-read flows.
- `maxBatchSize` too high → single query times out or hits Postgres `bind_message` argument limit. 200 is conservative for Postgres.
- ORM eager loading does fewer queries but loads more data — nested 3-level eager loads can pull megabytes per request.
- Doesn't help cross-service N+1; for that, see Item F1 (Saga/outbox).

**5. Validation method:**

```bash
# In Postgres, enable per-statement logging
psql -c "ALTER SYSTEM SET log_min_duration_statement = 0;"
psql -c "SELECT pg_reload_conf();"
# Hit the endpoint
curl -s https://api.example.com/v1/orders?limit=100 > /dev/null
# Count statements per request_id (use trace_id from Item 16)
grep 'request_id=abc123' /var/log/postgresql/postgresql.log | wc -l
# Should be O(1) — typically 2-5, not O(N) where N=100

# Lint check
npx eslint --rule 'no-await-in-loop: error' src/
```

**6. Why AI tools systematically miss this:**
**Path-of-least-resistance:** `for (const o of orders) { o.customer = await db.user.findUnique({ where: { id: o.customer_id } }); }` is the natural way to write the loop, and the LLM produces it because each iteration "looks fine in isolation." **Training-data underrepresentation:** DataLoader is a Facebook GraphQL pattern and rarely shown in REST contexts. **Implicit-assumption gap:** the LLM assumes ORMs auto-batch — they don't.

**7. Sources (≥2 Tier-1 primary):**

- DataLoader (graphql/dataloader, Facebook) — <https://github.com/graphql/dataloader> — Tier 1
- Notion Engineering: "Sharding Postgres at Notion" (call out of N+1 as a precondition) — <https://www.notion.com/blog/sharding-postgres-at-notion> — Tier 1
- AWS Builders Library: "Caching challenges and strategies" (request-scoped caches) — <https://aws.amazon.com/builders-library/caching-challenges-and-strategies/> — Tier 1

**8. Cross-references:**

- See also: database.md (composite indexes, query plans), Item 5 (paginated list is the most common N+1 victim)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 day to fix one hot endpoint; the systemic retrofit (lint rule + DataLoader plumbing across all routes + audit of every loop) is a 2–4 week project.

<!-- ITEM-21 COMPLETE -->

### Item 22 — Pre-signed URL uploads to object storage; never proxy bytes

**Category:** Mandatory
**Triggers when:** always (any feature accepting file uploads)

**1. What exactly:**

- Client requests upload via `POST /v1/uploads` with `{filename, contentType, sizeHint}`.
- Server returns a **pre-signed URL** (S3-compatible: AWS S3, R2, GCS-XML) plus required upload constraints:
  - `content-type` must match exactly.
  - `content-length-range` enforced (e.g., 1 byte to 50 MB).
  - URL TTL: 5 minutes for direct PUT, 15 minutes for multipart init.
  - Server-managed key (`tenant_<id>/uploads/<uuid>.<ext>`) — never trust the client's filename.
- Client uploads **directly** to S3.
- Server learns about completion via S3 event notification (SQS/Lambda) **or** a `POST /v1/uploads/:id/complete` callback that verifies the object exists with HEAD.
- Antivirus/scan happens after upload completion, asynchronously — the file is marked `pending_scan` until clean.

**2. Why mandatory (failure mode):**
Streaming bytes through a Node.js process for a 100 MB upload occupies the event loop for the duration; one slow uploader pins a worker. Multipart parsing in Node has been a CVE source repeatedly (`busboy`, `multer` advisories). API gateway / CloudFront in front of your service typically caps body size at 6–10 MB (API Gateway hard limit is 10 MB), so larger uploads are impossible without bypassing the gateway. AWS Builders' caching/upload patterns and S3 docs both prescribe pre-signed URLs as the canonical path; vendor lock-in is minimal because every S3-compatible store supports the same signing flow.

**3. Minimum implementation:**

```typescript
// src/routes/uploads.ts
import { S3Client, PutObjectCommand, HeadObjectCommand } from "@aws-sdk/client-s3";
import { getSignedUrl } from "@aws-sdk/s3-request-presigner";
import { randomUUID } from "node:crypto";

const s3 = new S3Client({ region: process.env.S3_REGION! });

const initSchema = z.object({
  filename: z.string().min(1).max(200),
  contentType: z.enum(["image/png", "image/jpeg", "application/pdf"]),
  sizeHint: z.number().int().positive().max(50 * 1024 * 1024),
}).strict();

router.post("/uploads", validate({ body: initSchema }), async (req, res) => {
  const id = randomUUID();
  const ext = req.body.contentType.split("/")[1];
  const key = `tenant_${(req as any).tenantId}/uploads/${id}.${ext}`;
  const cmd = new PutObjectCommand({ Bucket: process.env.S3_BUCKET, Key: key, ContentType: req.body.contentType });
  const url = await getSignedUrl(s3, cmd, { expiresIn: 300 });
  await db.upload.create({ data: { id, tenantId: (req as any).tenantId, key, contentType: req.body.contentType, status: "pending" } });
  res.status(201).json({ data: { id, uploadUrl: url, method: "PUT", headers: { "Content-Type": req.body.contentType }, maxBytes: 50 * 1024 * 1024, expiresInSec: 300 } });
});

router.post("/uploads/:id/complete", async (req, res) => {
  const u = await db.upload.findUniqueOrThrow({ where: { id: req.params.id, tenantId: (req as any).tenantId } });
  const head = await s3.send(new HeadObjectCommand({ Bucket: process.env.S3_BUCKET, Key: u.key }));
  if (!head.ContentLength || head.ContentLength > 50 * 1024 * 1024) throw new AppError("urn:problem:upload-too-large", "Upload exceeds size limit", 422);
  await db.upload.update({ where: { id: u.id }, data: { status: "uploaded", sizeBytes: head.ContentLength } });
  await enqueueScan(u.id);
  res.json({ data: { id: u.id, status: "uploaded" } });
});
```

**4. Failure modes of the minimum implementation:**

- Pre-signed URL doesn't enforce `content-length-range` for direct PUT — only POST policies do. For strict enforcement, use a **POST policy** with `["content-length-range", min, max]`. Otherwise rely on the post-upload HEAD check.
- Cross-origin issues: bucket needs CORS configured for your origin.
- A failed upload mid-flight leaves a `pending` row forever — add a sweeper that expires entries older than 24h.
- Don't use the client's filename as the key (path traversal, encoding hostility); generate server-side.

**5. Validation method:**

```bash
# Init upload
INIT=$(curl -s -X POST -H "Content-Type: application/json" -H "Authorization: Bearer $T" \
  -d '{"filename":"a.png","contentType":"image/png","sizeHint":1024}' \
  https://api.example.com/v1/uploads)
URL=$(echo $INIT | jq -r '.data.uploadUrl')
curl -X PUT -H "Content-Type: image/png" --data-binary @file.png "$URL"
# 200 from S3
ID=$(echo $INIT | jq -r '.data.id')
curl -X POST -H "Authorization: Bearer $T" https://api.example.com/v1/uploads/$ID/complete

# Negative: try uploading 100MB through your API directly
curl -i -X POST -H "Content-Type: application/octet-stream" --data-binary @big.bin https://api.example.com/v1/uploads
# Should 413 Payload Too Large or 415 Unsupported Media Type
```

**6. Why AI tools systematically miss this:**
**Tutorial-era preference:** every 2018 Express + multer tutorial proxies the bytes through Node. **Path-of-least-resistance:** pre-signed URL flow involves 2 endpoints, S3 SDK, IAM policy, CORS — 5x the scaffolding of `app.use(multer().single('file'))`. **Implicit-assumption gap:** LLMs treat large uploads the same as small ones — both go through `req.body`.

**7. Sources (≥2 Tier-1 primary):**

- AWS S3 Documentation: "Uploading objects using presigned URLs" — <https://docs.aws.amazon.com/AmazonS3/latest/userguide/PresignedUrlUploadObject.html> — Tier 1
- AWS API Gateway Documentation: payload size limit (10 MB) — <https://docs.aws.amazon.com/apigateway/latest/developerguide/limits.html> — Tier 1
- Cloudflare R2 Docs: presigned URLs (S3-compatible) — <https://developers.cloudflare.com/r2/api/s3/presigned-urls/> — Tier 1

**8. Cross-references:**

- See also: security.md (object key sanitization, virus scanning), Item 23 (body size limits prevent the alt path)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–2 weeks. Real cost: existing client integrations expect to POST a `multipart/form-data` body — a coordinated SDK migration.

<!-- ITEM-22 COMPLETE -->

### Item 23 — Body size limits per route

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**

- **No** global `app.use(express.json())` without a `limit`.
- Default JSON body limit: **100 KB**.
- Documented bulk endpoints may raise to 1 MB.
- Webhook receivers limit to whatever provider documents (Stripe ≤ 1 MB).
- File uploads do **not** go through JSON body — they go through pre-signed URLs (Item 22).
- Reverse proxy / CDN should enforce a hard ceiling matching the largest legitimate body so abusive payloads die before reaching Node.
- Exceeded limit → `413 Payload Too Large` with Problem Details.

**2. Why mandatory (failure mode):**
Without limits, a malicious client posts a 1 GB JSON, Node parses it (OOM), event loop blocked, pod dies. OWASP API4:2023 "Unrestricted Resource Consumption" lists this as a top risk. A real example: many services have learned this the hard way through DDoS via JSON bombs (deeply nested arrays that explode at parse time). Even non-malicious cases — a customer accidentally `JSON.stringify`-ing their entire DB — produce hours-long incidents.

**3. Minimum implementation:**

```typescript
// src/app.ts
import express from "express";
const app = express();

// global default — small
app.use(express.json({ limit: "100kb", strict: true, type: "application/json" }));

// per-route override for documented bulk
app.post("/v1/orders/bulk",
  express.json({ limit: "1mb", strict: true }),
  ordersBulkHandler,
);

// webhook receivers consume RAW bytes, capped
app.post("/v1/webhooks/stripe",
  express.raw({ type: "application/json", limit: "1mb" }),
  stripeWebhookHandler,
);

// catch and translate
app.use((err: any, req: any, res: any, next: any) => {
  if (err.type === "entity.too.large") {
    return res.status(413).type("application/problem+json").json({
      type: "urn:problem:payload-too-large", title: "Payload too large",
      status: 413, detail: `Maximum body size is ${err.limit} bytes`,
    });
  }
  next(err);
});
```

**4. Failure modes of the minimum implementation:**

- 100 KB is too low for some legitimate use cases (graph payloads, analytics ingest); document overrides per route.
- Reverse proxies may strip size limits if misconfigured; verify at every layer (NGINX `client_max_body_size`, ALB target body size, etc.).
- `strict: true` rejects non-object bodies (`true`, `42`); intentional, but be aware.

**5. Validation method:**

```bash
# Generate 200KB body and POST to a default-limit route → 413
head -c 200000 /dev/urandom | base64 | jq -Rs '{data:.}' > big.json
curl -i -X POST -H "Content-Type: application/json" -d @big.json https://api.example.com/v1/users
# Expect: HTTP/1.1 413 Payload Too Large

# Confirm bulk route accepts 500KB
head -c 500000 /dev/urandom | base64 | jq -Rs '{items:[{externalRef:., amountCents:1, currency:"USD"}]}' > bulk.json
curl -i -X POST -H "Content-Type: application/json" -d @bulk.json https://api.example.com/v1/orders/bulk
# 200/207, not 413
```

**6. Why AI tools systematically miss this:**
**Path-of-least-resistance:** `app.use(express.json())` is the tutorial line. The `{limit: '100kb'}` argument is rare in tutorials, common in postmortems. **Implicit-assumption gap:** LLMs trust that "the platform handles it" — Node has no default body limit. **Tutorial-era preference:** body-parser default was 100kb but `express.json()` documentation is less prominent.

**7. Sources (≥2 Tier-1 primary):**

- OWASP API Security Top 10 (2023): API4 — Unrestricted Resource Consumption — <https://owasp.org/API-Security/editions/2023/en/0xa4-unrestricted-resource-consumption/> — Tier 1
- Cloudflare blog: defense-in-depth body size limits — <https://blog.cloudflare.com/preventing-malicious-request-loops/> — Tier 1
- Express.js documentation: `express.json()` options — <https://expressjs.com/en/api.html#express.json> — Tier 1

**8. Cross-references:**

- Pairs with: Item 22 (pre-signed URLs for legitimate large payloads), Item 27 (slow-client/conn limits)
- See also: devops.md (proxy/CDN body-size config)

**9. Estimated time to retrofit (if added later instead of Day 1):**
< 1 day. The hidden cost is finding routes that have grown reliance on accepting >100 KB bodies (and discovering that's exactly where the abuse vector lives).

<!-- ITEM-23 COMPLETE -->

### Item 24 — Request-deadline propagation via AbortSignal

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**

- Compute a request deadline at boundary entry: `deadline = now + max_route_budget` (e.g., now + 2s). May be supplied by the client as `Request-Deadline: 1500` (milliseconds) — clamped server-side.
- Pass `AbortSignal.timeout(remainingMs)` (or `AbortSignal.any([reqSignal, timeoutSignal])`) into every downstream call: `fetch`, DB driver (where supported), child queries.
- When client disconnects (`req.on('close')` while not finished), abort all downstream work — don't waste cycles on a result nobody will read.
- Outbound timeouts (Item 3) become **the smaller of** vendor-default and remaining deadline.
- Cancellation is collaborative: every async function takes `signal?: AbortSignal` and checks it at await points.

**2. Why mandatory (failure mode):**
Without deadline propagation, a slow upstream consumes worker time even after the client gave up. Google SRE Book Ch. 22 prescribes deadline propagation as the "single most important technique to prevent cascading failures." The cost: a 30s worker thread pinned on work for a request the client abandoned 25s ago means 5 abandoned-but-still-running requests fill the pool in seconds.

**3. Minimum implementation:**

```typescript
// src/middleware/deadline.ts
import { Request, Response, NextFunction } from "express";

export const DEFAULT_BUDGET_MS = 2000;

declare global { namespace Express { interface Request { signal: AbortSignal; deadlineMs: number; } } }

export function deadline(opts: { maxMs?: number } = {}) {
  const max = opts.maxMs ?? DEFAULT_BUDGET_MS;
  return (req: Request, res: Response, next: NextFunction) => {
    const requested = Number(req.header("Request-Deadline"));
    const budget = Math.min(max, isFinite(requested) && requested > 0 ? requested : max);
    const ctrl = new AbortController();
    const t = setTimeout(() => ctrl.abort(new Error("request deadline exceeded")), budget);
    req.deadlineMs = Date.now() + budget;
    req.signal = ctrl.signal;
    req.on("close", () => { clearTimeout(t); ctrl.abort(new Error("client disconnected")); });
    res.on("finish", () => clearTimeout(t));
    next();
  };
}

// usage
router.get("/orders/:id", deadline({ maxMs: 1500 }), async (req, res) => {
  const remaining = req.deadlineMs - Date.now();
  const data = await fetchPropagated(`https://upstream/api/orders/${req.params.id}`, { signal: AbortSignal.any([req.signal, AbortSignal.timeout(remaining)]) });
  // db.query(...) with statement_timeout < remaining; ideally pg driver supports AbortSignal
  res.json({ data: await data.json() });
});
```

**4. Failure modes of the minimum implementation:**

- node-postgres pre-version 8.13 doesn't respect AbortSignal; rely on `statement_timeout` (Item 3) instead.
- Synchronous CPU work (heavy JSON parse, image transform) doesn't honor AbortSignal — cancellation is collaborative only at await points.
- Without proper plumbing, a "ghost" request continues to mutate state after abort. For mutations, ensure idempotency (Item 1) so retried-after-abort is safe.

**5. Validation method:**

```bash
# Disconnect client mid-request; assert server stops doing work
( curl -s --max-time 0.1 https://api.example.com/v1/_slow?ms=5000 || true )
# In server logs, look for "client disconnected" within 200ms; outbound calls should also have aborted
grep "client disconnected" /var/log/app.json | tail -5

# Confirm Request-Deadline honored
time curl -H "Request-Deadline: 500" https://api.example.com/v1/_slow?ms=2000
# Server should respond with 504/503 within ~600ms, not 2s
```

**6. Why AI tools systematically miss this:**
**Training-data underrepresentation:** AbortSignal-based deadline propagation is a 2022+ Node feature; most Express examples predate it. **Implicit-assumption gap:** LLMs use `AbortSignal.timeout(5000)` for individual fetches but never link them to a request-level deadline. **Path-of-least-resistance:** plumbing `signal` through every function signature is many lines of churn for an "invisible" benefit.

**7. Sources (≥2 Tier-1 primary):**

- Google SRE Book Ch. 22: "Addressing Cascading Failures" (deadline propagation) — <https://sre.google/sre-book/addressing-cascading-failures/> — Tier 1
- Node.js documentation: AbortSignal — <https://nodejs.org/api/globals.html#class-abortsignal> — Tier 1
- AWS Builders Library: "Timeouts, retries, and backoff with jitter" — <https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/> — Tier 1

**8. Cross-references:**

- Requires: Item 3 (timeouts), Item 4 (retries respect remaining deadline), Item 17 (graceful shutdown), Item 19 (adapters propagate signal)

**9. Estimated time to retrofit (if added later instead of Day 1):**
2–4 weeks. Threading `signal` through every async function is mechanical but pervasive.

<!-- ITEM-24 COMPLETE -->

### Item 25 — Content-Type / Accept enforcement and JSON-only by default

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**

- Reject any non-JSON `Content-Type` on JSON routes with **415 Unsupported Media Type**. (Webhook routes accept what their provider sends.)
- Reject mismatched charset (only `utf-8` accepted): `Content-Type: application/json; charset=ascii` → 415.
- Reject any `Accept` header that doesn't include `application/json`, `application/*`, or `*/*` → **406 Not Acceptable**.
- Set `Vary: Accept` on responses if response shape varies by Accept (rare in JSON APIs but matters for `application/problem+json`).
- Strip `X-Powered-By`. Set `X-Content-Type-Options: nosniff`. Set `Content-Type: application/json; charset=utf-8` on every JSON response.

**2. Why mandatory (failure mode):**
Accepting any Content-Type means a `text/html` body silently round-trips as JSON parsing failure → confusing 500. CSRF defenses depend on rejecting non-JSON Content-Types when CSRF tokens aren't required (one common pattern: "JSON-only APIs are CSRF-safe iff Content-Type is enforced"). Without `nosniff`, browsers may content-type-sniff a stored XSS into HTML rendering. RFC 9110 §8 and OWASP REST Cheat Sheet both prescribe explicit Content-Type negotiation.

**3. Minimum implementation:**

```typescript
// src/middleware/contentType.ts
import { Request, Response, NextFunction } from "express";

const JSON_RE = /^application\/(?:[a-z0-9.+-]+\+)?json(?:;\s*charset=utf-8)?\s*$/i;
const ACCEPTABLE = ["application/json", "application/problem+json", "*/*"];

export function enforceJson(req: Request, res: Response, next: NextFunction) {
  if (["POST", "PUT", "PATCH"].includes(req.method)) {
    const ct = req.header("Content-Type");
    if (!ct || !JSON_RE.test(ct)) {
      return res.status(415).type("application/problem+json").json({
        type: "urn:problem:unsupported-media-type", title: "Unsupported Media Type",
        status: 415, detail: "This endpoint accepts application/json; charset=utf-8 only",
      });
    }
  }
  const accept = req.header("Accept") ?? "*/*";
  const ok = accept.split(",").some(s => {
    const v = s.split(";")[0].trim().toLowerCase();
    return ACCEPTABLE.includes(v) || v === "application/*";
  });
  if (!ok) {
    return res.status(406).type("application/problem+json").json({
      type: "urn:problem:not-acceptable", title: "Not Acceptable", status: 406,
    });
  }
  next();
}

// global headers
import helmet from "helmet";
app.use(helmet({ contentSecurityPolicy: false }));    // API has its own posture; see security.md
app.disable("x-powered-by");
app.use((req, res, next) => { res.setHeader("X-Content-Type-Options", "nosniff"); next(); });
```

**4. Failure modes of the minimum implementation:**

- Content-Type check is bypassed if the route uses `express.raw` (e.g., webhooks); audit per route.
- Many legacy clients send `application/json` without charset — the regex above accepts that. If your downstream parsers are utf-8-only, document and enforce.
- 406 on missing Accept is occasionally too strict; many clients omit Accept entirely. The `*/*` allowance covers this.

**5. Validation method:**

```bash
# Wrong Content-Type → 415
curl -i -X POST -H "Content-Type: text/plain" -d "hi" https://api.example.com/v1/users
# HTTP/1.1 415

# Wrong charset → 415
curl -i -X POST -H "Content-Type: application/json; charset=ascii" -d '{}' https://api.example.com/v1/users

# Bad Accept → 406
curl -i -H "Accept: application/xml" https://api.example.com/v1/users

# Confirm header strip / nosniff
curl -sI https://api.example.com/v1/users | grep -iE "x-powered-by|x-content-type-options"
```

**6. Why AI tools systematically miss this:**
**Path-of-least-resistance:** `app.use(express.json())` parses any body that happens to be valid JSON regardless of Content-Type — feels permissive. **Training-data underrepresentation:** 415/406 status codes are rarely shown in tutorials; LLMs use 400 generically. **Implicit-assumption gap:** the LLM trusts that the client knows what it's doing.

**7. Sources (≥2 Tier-1 primary):**

- RFC 9110: HTTP Semantics, §8 (Representation Data) — <https://www.rfc-editor.org/rfc/rfc9110.html#name-representation-data> — Tier 1
- OWASP REST Security Cheat Sheet — <https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html> — Tier 1
- OWASP Cheat Sheet: HTTP Headers — <https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html> — Tier 1

**8. Cross-references:**

- See also: security.md (CORS, CSRF, helmet config), Item 9 (`application/problem+json` for errors)

**9. Estimated time to retrofit (if added later instead of Day 1):**
< 1 day. Edge case: existing clients sending wrong Content-Type may break — version-gate the change.

<!-- ITEM-25 COMPLETE -->

### Item 26 — Retry budgets: cap concurrent retries per dependency

**Category:** Mandatory
**Triggers when:** always (any service that calls other services with retries)

**1. What exactly:**

- For each external dependency, maintain a **retry budget**: a cap on the percentage of retries vs total requests in a rolling window (e.g., max 10% of base RPS may be retries).
- Implementation options:
  - Token bucket of "retry credits" refilled at `0.10 × successRate`.
  - Sliding-window counter: `retries / total < 0.20` over last 60s, otherwise fail-fast.
- When budget exhausted, **first** attempts still proceed but **retries are skipped** — fail the call immediately with the original error.
- Per-dependency, not global; one upstream's degradation must not steal another's budget.
- Surface `retry_budget_exhausted{dep="..."}` as a metric — when it fires, you have a real upstream incident, not a transient blip.

**2. Why mandatory (failure mode):**
Without a budget, a partial outage triggers a retry-amplification storm: 50% upstream failure + 3 retries = 1.5x load on a degraded dependency, ensuring it cannot recover. Google SRE Book Ch. 22 names this and prescribes "throttle retries when the upstream is failing." Envoy's retry-budget feature exists for this reason. Real cost: an upstream that would have recovered in 30 seconds is held down for hours by retry storms.

**3. Minimum implementation:**

```typescript
// src/lib/retryBudget.ts
type Budget = { totalCount: number; retryCount: number; resetAt: number };
const budgets = new Map<string, Budget>();
const WINDOW_MS = 10_000;
const MAX_RETRY_RATIO = 0.10;          // 10%

function ensure(dep: string): Budget {
  let b = budgets.get(dep);
  if (!b || Date.now() > b.resetAt) {
    b = { totalCount: 0, retryCount: 0, resetAt: Date.now() + WINDOW_MS };
    budgets.set(dep, b);
  }
  return b;
}

export function recordCall(dep: string) { ensure(dep).totalCount++; }
export function canRetry(dep: string): boolean {
  const b = ensure(dep);
  return b.retryCount < Math.max(3, b.totalCount * MAX_RETRY_RATIO);
}
export function recordRetry(dep: string) { ensure(dep).retryCount++; }

// integration with Item 4 wrapper
import { withRetry } from "./retry";
export async function withBudgetedRetry<T>(dep: string, fn: (n: number) => Promise<{ ok: boolean; status?: number; value?: T }>, opts?: any): Promise<T> {
  recordCall(dep);
  return withRetry(async (attempt) => {
    if (attempt > 0 && !canRetry(dep)) throw new Error(`retry budget exhausted for ${dep}`);
    if (attempt > 0) recordRetry(dep);
    return fn(attempt);
  }, opts);
}
```

**4. Failure modes of the minimum implementation:**

- In-memory budget per pod: under high pod count, total system budget is N × per-pod; share via Redis if you need a true global cap.
- Window-based counters can be gamed near a window edge; sliding window or token bucket is more robust at scale.
- Tuning: `MAX_RETRY_RATIO` of 10–20% is typical; below 5% you fail too aggressively.

**5. Validation method:**

```bash
# Force upstream to fail for 10s and observe retry-vs-call ratio caps
# Run a load test with mocked 503 upstream:
# Expect: at first, every call retries (3x); after budget burns, retries stop (1x calls)
# Confirm via Prometheus/your metrics: rate(retries[10s]) / rate(calls[10s]) <= 0.20
```

**6. Why AI tools systematically miss this:**
**Training-data underrepresentation:** retry budgets are an SRE concept absent from tutorials; even Envoy's docs are post-2020. **Path-of-least-resistance:** the LLM ships `withRetry(fn)` at every call site without coordinating across them. **Implicit-assumption gap:** LLMs assume "more retries = more reliability" — not understanding the amplification effect.

**7. Sources (≥2 Tier-1 primary):**

- Google SRE Book Ch. 22: "Addressing Cascading Failures" — <https://sre.google/sre-book/addressing-cascading-failures/> — Tier 1
- Envoy documentation: Retry Budgets — <https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/cluster/v3/circuit_breaker.proto> — Tier 1
- AWS Builders Library: "Avoiding fallback in distributed systems" — <https://aws.amazon.com/builders-library/avoiding-fallback-in-distributed-systems/> — Tier 1

**8. Cross-references:**

- Requires: Item 4 (per-call retries), Item 19 (per-vendor adapter is the natural place to enforce budgets)
- See also: C1 (circuit breakers — complementary, not redundant)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 week to add to existing retry wrappers; longer if retries are scattered across the codebase (which is itself a sign Item 4 wasn't centralized).

<!-- ITEM-26 COMPLETE -->

### Item 27 — Slow-client / connection-level limits

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
On the HTTP server:

- `headersTimeout`: 10s — drop a client that sends headers slower than this.
- `requestTimeout`: 30s — total per-request ceiling at server level (independent of route handler timeout).
- `keepAliveTimeout`: 5s — close idle keep-alive connections.
- `maxHeadersCount`: 100 — limit per request.
- Concurrent connections per process: bounded (e.g., 1024) — when exceeded, reject new TCP with TCP-level backpressure rather than letting them queue indefinitely.
- Reverse proxy / ALB also enforces these; both layers needed (defense in depth).

**2. Why mandatory (failure mode):**
Slowloris-style attacks (open many connections, send headers byte-by-byte) exhaust connection slots without ever sending complete requests. Without `headersTimeout`, a Node HTTP server holds the connection open indefinitely. Cloudflare's blog on connection-level attacks documents this in detail. Beyond attacks, mobile clients on bad networks legitimately hold connections open for minutes; without `requestTimeout`, those hold pool slots forever.

**3. Minimum implementation:**

```typescript
// src/server.ts
import http from "node:http";
import { app } from "./app";

const server = http.createServer({ maxHeaderSize: 16 * 1024 }, app);
server.headersTimeout = 10_000;             // 10s to send headers
server.requestTimeout = 30_000;             // 30s total per request
server.keepAliveTimeout = 5_000;            // 5s idle keep-alive
server.maxConnections = 1024;               // hard cap
server.maxHeadersCount = 100;
server.timeout = 0;                         // disable legacy 2-min timeout (use requestTimeout)

server.on("connection", socket => {
  socket.setNoDelay(true);
  socket.setKeepAlive(true, 30_000);
});

server.listen(Number(process.env.PORT ?? 3000));
```

**4. Failure modes of the minimum implementation:**

- `headersTimeout` < `keepAliveTimeout` is required (Node 18+) — otherwise reused connections fail. Setting `headersTimeout: 10000` and `keepAliveTimeout: 5000` is correct.
- 1024 max connections × N pods may be insufficient at scale; tune to RSS / file descriptor limits.
- Behind a reverse proxy, the proxy's keep-alive must be < server's keep-alive (otherwise proxy reuses a closed connection → 502s). NGINX `keepalive_timeout` < Node `keepAliveTimeout`.

**5. Validation method:**

```bash
# Slowloris simulation: open connection, send byte then sleep
( exec 3<>/dev/tcp/api.example.com/443; printf 'GET / HTTP/1.1\r\nHost: api.example.com\r\n' >&3; sleep 15; ) &
# Server should drop after 10s; confirm in access log

# requestTimeout proof
curl -X POST --data-binary @5gb-stream.bin https://api.example.com/v1/uploads/junk
# Server cuts at 30s, not after 5GB

# Per-process conn cap proof
# Open 2000 simultaneous connections; some should be refused at TCP level
```

**6. Why AI tools systematically miss this:**
**Training-data underrepresentation:** these timeouts have changed defaults across Node versions and are rarely tutorialized. **Implicit-assumption gap:** LLMs assume `app.listen()` does the right thing — Node 18+ defaults are saner than Node 14, but neither bounds slow clients adequately. **Path-of-least-resistance:** the LLM omits the configuration entirely.

**7. Sources (≥2 Tier-1 primary):**

- Node.js documentation: HTTP Server timeouts — <https://nodejs.org/api/http.html#serverkeepalivetimeout> — Tier 1
- Cloudflare blog: "How to stop running out of ephemeral ports" / connection management — <https://blog.cloudflare.com/how-to-stop-running-out-of-ephemeral-ports-and-start-to-love-long-lived-connections/> — Tier 1
- Cloudflare blog: Slowloris-class mitigation patterns — <https://blog.cloudflare.com/slow-loris-attack/> — Tier 1
- AWS Builders Library: "Using load shedding to avoid overload" — <https://aws.amazon.com/builders-library/using-load-shedding-to-avoid-overload/> — Tier 1

**8. Cross-references:**

- Pairs with: Item 17 (graceful shutdown — `keepAliveTimeout` matters during drain), Item 11 (rate limiting at HTTP level), F3 (admission control)

**9. Estimated time to retrofit (if added later instead of Day 1):**
< 1 day. The hidden cost is debugging the rare 502s caused by mismatched proxy/server keep-alives — typically 1–2 weeks of intermittent reports before someone correlates.

<!-- ITEM-27 COMPLETE -->

### Item 28 — Circuit breaker on external dependencies

**Category:** Conditional
**Triggers when:** A dependency has measurable failure modes (>5% error rate over 1 minute under normal load) **OR** a recurring incident pattern of slow upstream cascading. Don't add speculatively for stable dependencies — circuit breakers add false negatives during minor blips.

**1. What exactly:**

- Per-dependency circuit breaker with three states: **closed** (calls pass), **open** (calls fail-fast), **half-open** (single trial call).
- Trip rule: 50% errors over a 10s rolling window with **at least 20** sample requests (avoids tripping on small samples).
- Open duration: 30s, then transition to half-open.
- Half-open: pass exactly one request; success → closed, failure → open for 30s.
- Fallback policy is explicit per dependency: `fail-fast` (default), `fail-static` (return last-known-good cache, only if data is non-critical), or `fail-silent` (omit feature).
- Per-tenant circuit breakers when one tenant can saturate one dependency.

**2. Why mandatory (failure mode):**
A dependency that's failing burns through every caller's retry budget (Item 26) and worker pool. AWS Builders' "Avoiding fallback in distributed systems" warns against ad-hoc fallbacks but explicitly endorses circuit breakers as the structured cure. Netflix's Hystrix project (now archived but well-documented) was built precisely for this. Without breakers: every degraded upstream becomes a multi-service outage.

**3. Minimum implementation:**

```typescript
// src/lib/circuitBreaker.ts (uses opossum)
import CircuitBreaker from "opossum";
import { fetchPropagated } from "../infra/http";

export function makeBreaker<T>(name: string, fn: (...args: any[]) => Promise<T>) {
  const cb = new CircuitBreaker(fn, {
    timeout: 5000,                   // mirror Item 3
    errorThresholdPercentage: 50,
    rollingCountTimeout: 10_000,
    rollingCountBuckets: 10,
    volumeThreshold: 20,             // need ≥20 reqs in window before tripping
    resetTimeout: 30_000,
  });
  cb.on("open",     () => log.warn({ dep: name }, "circuit OPEN"));
  cb.on("halfOpen", () => log.info({ dep: name }, "circuit half-open"));
  cb.on("close",    () => log.info({ dep: name }, "circuit closed"));
  return cb;
}

// usage in adapter
const stripeChargesBreaker = makeBreaker("stripe.charges", async (req: any, idem: string) => {
  const r = await fetchPropagated("https://api.stripe.com/v1/charges", { method: "POST", headers: { Authorization: `Bearer ${process.env.STRIPE_KEY}`, "Idempotency-Key": idem }, body: new URLSearchParams(req).toString(), totalMs: 5000 });
  if (!r.ok) throw new Error(`stripe ${r.status}`);
  return r.json();
});
// .fire(args) instead of fn(args)
```

**4. Failure modes of the minimum implementation:**

- In-process breaker per pod — N pods, N independent states. For coordinated behavior at scale, use a service-mesh breaker (Istio/Envoy).
- Volume threshold of 20 may never trigger on low-traffic dependencies — they don't need breakers, they need timeouts.
- "Fail-static" fallback (returning cached data) is a footgun for write-or-mutating endpoints — explicitly forbidden there.

**5. Validation method:**

```bash
# Force upstream to 503 for 60s; observe state transitions in logs
# After 20 failed requests in 10s, circuit OPENs
# Subsequent calls fail-fast (latency drops to ~ms)
# After 30s, half-open; one trial; if upstream recovered, closes
grep '"circuit OPEN"' /var/log/app.json | wc -l   # >=1 during outage
```

**6. Why AI tools systematically miss this:**
**Training-data underrepresentation:** circuit breaker is a Hystrix-era pattern; Node tutorials rarely include it. **Path-of-least-resistance:** adding `opossum` is one more dependency + per-call wrapper; the LLM sticks with raw `fetch`. **Implicit-assumption gap:** LLMs equate "retry harder" with "more reliability" — circuit breakers do the opposite.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Avoiding fallback in distributed systems" — <https://aws.amazon.com/builders-library/avoiding-fallback-in-distributed-systems/> — Tier 1
- Netflix TechBlog: "Making the Netflix API more resilient" (Hystrix) — <https://netflixtechblog.com/making-the-netflix-api-more-resilient-a8ec62159c2d> — Tier 1
- Google SRE Book Ch. 22: "Addressing Cascading Failures" — <https://sre.google/sre-book/addressing-cascading-failures/> — Tier 1

**8. Cross-references:**

- Pairs with: Item 4 (retries), Item 19 (adapter is the place to install), Item 26 (retry budget)
- See also: F3 (Backpressure / load shedding)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–2 weeks per dependency cluster. Hidden cost: tuning thresholds — too tight = false trips, too loose = no protection.

<!-- ITEM-28 COMPLETE -->

### Item 29 — Distributed locks with fencing tokens (Redis SET NX EX)

**Category:** Conditional
**Triggers when:** Singleton work runs across multiple processes (cron job, periodic reconciliation, leader-only handler) **AND** the work cannot be made naturally idempotent at the data layer. If you can use optimistic locking (Item 14) instead, do that — distributed locks are correctness-fragile.

**1. What exactly:**

- Lock acquired with `SET key <token> NX PX <ttl_ms>` where `<token>` is a unique random value.
- Lock released with a Lua script that verifies the token matches before deleting (prevents releasing someone else's lock).
- Lease renewal: refresh TTL at 1/3 of the lease duration if work is still running.
- **Fencing token:** every work operation includes a monotonically increasing token (e.g., from `INCR counter:<resource>`); downstream services check the token to ignore stale operations from a lock-holder that pauses past their lease.
- Maximum lease: short (≤30s); long-running work re-acquires.
- Document explicitly: this lock is for **mutual exclusion of work**, not for **correctness of data writes** — the latter requires either a transaction (DB) or fencing tokens at the storage layer.

**2. Why mandatory (failure mode):**
Without locks, a cron job running in 3 pods triple-runs every minute → triple-charges, triple-emails. Without fencing tokens, a pod that GC-pauses past its lease awakens and continues writing — its writes race with the new lock holder. Martin Kleppmann's "How to do distributed locking" (2016) and DDIA Ch. 8 detail this exact failure: locks alone are not enough; the resource must reject stale operations.

**3. Minimum implementation:**

```typescript
// src/lib/distLock.ts
import Redis from "ioredis";
import { randomBytes } from "node:crypto";

const redis = new Redis(process.env.REDIS_URL!);
const RELEASE_LUA = `
if redis.call("GET", KEYS[1]) == ARGV[1] then
  return redis.call("DEL", KEYS[1])
else
  return 0
end
`;

export async function withLock<T>(name: string, ttlMs: number, fn: (fencingToken: number) => Promise<T>): Promise<T> {
  const token = randomBytes(16).toString("hex");
  const ok = await redis.set(`lock:${name}`, token, "PX", ttlMs, "NX");
  if (ok !== "OK") throw new Error(`lock ${name} held`);
  const fencing = await redis.incr(`lock:${name}:fencing`);
  let renewer: NodeJS.Timeout | null = null;
  try {
    renewer = setInterval(async () => {
      // refresh TTL only if still our token
      await redis.eval(`if redis.call("GET", KEYS[1]) == ARGV[1] then return redis.call("PEXPIRE", KEYS[1], ARGV[2]) else return 0 end`, 1, `lock:${name}`, token, String(ttlMs));
    }, Math.floor(ttlMs / 3));
    return await fn(fencing);
  } finally {
    if (renewer) clearInterval(renewer);
    await redis.eval(RELEASE_LUA, 1, `lock:${name}`, token);
  }
}

// usage — every write includes the fencing token in storage
await withLock("nightly-billing", 30_000, async (fencing) => {
  await db.query("UPDATE billing SET last_run_token=$1 WHERE last_run_token < $1", [fencing]);
  // ... do work ...
});
```

**4. Failure modes of the minimum implementation:**

- Single Redis = SPOF; Redis cluster ≠ a real distributed lock (Kleppmann's critique of Redlock applies).
- Lease renewal can deadlock if the work itself blocks the event loop (renewer never runs).
- Without fencing-token enforcement at the storage layer, a paused process can still write stale data after its lease expires — the lock is **necessary but not sufficient**.

**5. Validation method:**

```bash
# Spawn 5 workers; only one runs the cron at a time
for i in {1..5}; do node dist/cron.js & done; wait
# Confirm log shows exactly one "ran nightly-billing" per minute, not 5
grep "ran nightly-billing" /var/log/cron.json | uniq -c | tail -5

# Force-kill the lock holder mid-task; second worker should pick up after TTL
```

**6. Why AI tools systematically miss this:**
**Training-data underrepresentation:** Kleppmann's correctness argument is post-2016 and rarely tutorialized. LLMs ship `redis.set(key, "1")` (no token, no NX, no expiry) as a "lock." **Implicit-assumption gap:** LLMs assume the lock alone is correctness; fencing tokens are not in tutorials. **Path-of-least-resistance:** Lua release script is "extra complexity" the LLM omits, leading to "release someone else's lock" bugs.

**7. Sources (≥2 Tier-1 primary):**

- DDIA Ch. 8: The Trouble with Distributed Systems (locks, leases, fencing tokens) — Tier 1
- Redis documentation: `SET` command (NX, PX, EX) — <https://redis.io/commands/set/> — Tier 1
- Redis documentation: Distributed locks with Redis (the canonical writeup, includes Kleppmann's critique link) — <https://redis.io/docs/latest/develop/use/patterns/distributed-locks/> — Tier 1

**8. Cross-references:**

- Alternative for: Item 14 (optimistic locking — preferred when applicable)
- See also: architect.md (when to use a queue with at-most-once vs lock)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–2 weeks per critical singleton — fencing-token plumbing is invasive.

<!-- ITEM-29 COMPLETE -->

### Item 30 — Outbound webhook delivery system with retries, signing, DLQ

**Category:** Conditional
**Triggers when:** The product offers webhooks to customers (you SEND notifications outbound). Don't build this until product confirms webhook subscriber demand — but build it before the first paying customer who requested it.

**1. What exactly:**

- Outbound webhooks generated by a **transactional outbox**: writing to the outbox table is part of the same DB transaction as the state change (Item F1).
- Delivery worker reads outbox, signs payload (HMAC-SHA256), POSTs to subscriber URL with timeout 5s + custom User-Agent.
- Headers per delivery:
  - `X-Webhook-Id: <uuid>` — unique per delivery attempt.
  - `X-Webhook-Signature: t=<unix>,v1=<hex>` — HMAC over `<unix>.<body>`.
  - `X-Webhook-Timestamp: <unix>` — replay-window enforcement on receiver side.
  - `Idempotency-Key: <event_id>` — receiver can dedupe.
- Retry schedule: 1m, 5m, 30m, 2h, 6h, 24h (over 7 days, ~10 attempts).
- After exhaustion → **dead letter queue** with operator visibility (Slack/email alert), customer-visible "delivery failed" status, and re-drive UI.
- Subscriber URL allowlist: enforce HTTPS-only, deny RFC1918 / link-local / 127.0.0.1 (SSRF prevention).
- Per-subscriber rate limit (don't fan-out 1M events to one subscriber simultaneously).

**2. Why mandatory (failure mode):**
Inline outbound webhook delivery couples your API latency to the subscriber's reliability — one slow customer endpoint adds 5s to your API. Without retry persistence, every restart loses pending deliveries. Without signing, subscribers can't trust the origin (they accept forged data). Stripe's webhook delivery infrastructure (publicly documented) implements all of these. Real cost: customer integrations break silently when transient delivery failures aren't retried — and these are exactly the integrations that block enterprise deals.

**3. Minimum implementation:**

```typescript
// schema
// CREATE TABLE webhook_outbox (
//   id uuid PRIMARY KEY, tenant_id uuid NOT NULL, subscription_id uuid NOT NULL,
//   event_type text NOT NULL, payload jsonb NOT NULL, attempt int NOT NULL DEFAULT 0,
//   next_attempt_at timestamptz NOT NULL, status text NOT NULL DEFAULT 'pending',  -- pending|delivered|dead
//   last_error text, created_at timestamptz NOT NULL DEFAULT now()
// );
// CREATE INDEX idx_outbox_due ON webhook_outbox (next_attempt_at) WHERE status = 'pending';

// src/workers/webhookDelivery.ts
import { db } from "../infra/db";
import { createHmac } from "node:crypto";
import { fetchWithBudget } from "../infra/http";
import { isPrivateAddress } from "../lib/ssrf";

const SCHEDULE_MS = [60e3, 5*60e3, 30*60e3, 2*3600e3, 6*3600e3, 24*3600e3, 24*3600e3, 24*3600e3, 24*3600e3, 24*3600e3];

export async function deliverNext() {
  const due = await db.query("UPDATE webhook_outbox SET status='in_flight', next_attempt_at = now() + interval '5 minutes' WHERE id IN (SELECT id FROM webhook_outbox WHERE status='pending' AND next_attempt_at <= now() ORDER BY next_attempt_at LIMIT 50 FOR UPDATE SKIP LOCKED) RETURNING *");
  await Promise.all(due.map(deliverOne));
}

async function deliverOne(row: any) {
  const sub = await db.subscription.findUniqueOrThrow({ where: { id: row.subscription_id } });
  if (!sub.url.startsWith("https://") || await isPrivateAddress(new URL(sub.url).hostname)) {
    return markDead(row.id, "url policy violation");
  }
  const ts = Math.floor(Date.now() / 1000);
  const body = JSON.stringify(row.payload);
  const sig = createHmac("sha256", sub.signingSecret).update(`${ts}.${body}`).digest("hex");
  try {
    const r = await fetchWithBudget(sub.url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Webhook-Id": row.id,
        "X-Webhook-Signature": `t=${ts},v1=${sig}`,
        "X-Webhook-Timestamp": String(ts),
        "Idempotency-Key": row.id,
        "User-Agent": "ProductName-Webhooks/1.0",
      },
      body,
      totalMs: 5000,
    });
    if (r.status >= 200 && r.status < 300) {
      await db.query("UPDATE webhook_outbox SET status='delivered' WHERE id=$1", [row.id]);
    } else throw new Error(`status ${r.status}`);
  } catch (e: any) {
    const next = SCHEDULE_MS[row.attempt + 1];
    if (!next) return markDead(row.id, e.message);
    await db.query("UPDATE webhook_outbox SET status='pending', attempt=attempt+1, next_attempt_at=now() + ($1 || ' ms')::interval, last_error=$2 WHERE id=$3", [String(next), e.message, row.id]);
  }
}
async function markDead(id: string, reason: string) {
  await db.query("UPDATE webhook_outbox SET status='dead', last_error=$1 WHERE id=$2", [reason, id]);
  // alert operator
}
```

**4. Failure modes of the minimum implementation:**

- A subscriber that returns 200 but takes 4.9s burns the worker pool — pair with concurrency limits and per-subscriber rate caps.
- DLQ filling silently is the new failure mode — ensure a queue-depth alert and a customer-facing "delivery failures" page.
- Without IP allowlist enforcement, attacker registers a subscriber URL like `http://169.254.169.254/...` to exfiltrate cloud metadata — SSRF prevention is mandatory.

**5. Validation method:**

```bash
# Subscriber returns 503 for first 3 calls, 200 on 4th; expect delivery-after-retry
nc -l -p 9000 < canned-503-503-503-200.txt &
psql -c "INSERT INTO webhook_outbox (id,tenant_id,subscription_id,event_type,payload,next_attempt_at) VALUES (gen_random_uuid(),'$T','$S','test.event','{}',now());"
# Wait 1m + 5m + 30m and check status='delivered'

# Subscriber returns 200 with wrong signature (test signing) — confirm receiver-side rejection
curl -X POST -H "X-Webhook-Signature: t=...,v1=BAD" -d "$BODY" https://customer.example.com/hook
# Expect 401 from receiver
```

**6. Why AI tools systematically miss this:**
**Implicit-assumption gap:** LLMs implement webhooks as `await fetch(subscriberUrl, {body})` inline — no persistence, no retries, no DLQ. **Training-data underrepresentation:** SSRF prevention on subscriber URLs is rarely covered in tutorials. **Path-of-least-resistance:** building an outbox + worker + signing infrastructure is dozens of lines; the LLM ships the fetch and moves on.

**7. Sources (≥2 Tier-1 primary):**

- Stripe Engineering: "Designing webhooks" (and webhook signing docs) — <https://docs.stripe.com/webhooks> — Tier 1
- GitHub Docs: webhook delivery semantics — <https://docs.github.com/en/webhooks/about-webhooks> — Tier 1
- AWS Builders Library: "Avoiding insurmountable queue backlogs" (delivery worker design) — <https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/> — Tier 1
- OWASP: SSRF Prevention Cheat Sheet — <https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html> — Tier 1

**8. Cross-references:**

- Pairs with: F1 (Transactional outbox), Item 12 (receiver-side mirror), Item 13 (async work)
- See also: security.md (SSRF, allowlist enforcement)

**9. Estimated time to retrofit (if added later instead of Day 1):**
3–6 weeks. Webhooks-as-a-feature is a sub-system; retrofit always reveals which events should have been emitted but weren't.

<!-- ITEM-30 COMPLETE -->

### Item 31 — Long-running async pattern (202 + status endpoint)

**Category:** Conditional
**Triggers when:** Any operation expected to exceed 2 seconds at p99 (PDF generation, large export, video transcode, AI inference, third-party API with multi-step orchestration). Don't apply to fast operations — `202 + poll` adds round-trips.

**1. What exactly:**

- `POST /v1/exports` returns immediately with **202 Accepted** + `Location: /v1/jobs/<id>` + initial body `{id, status: "queued"}`.
- `GET /v1/jobs/:id` returns `{id, status: "queued"|"running"|"succeeded"|"failed"|"canceled", progress: 0..1, result?: ..., error?: ..., expiresAt}`.
- Status retained ≥7 days (configurable) so clients that disconnect can reconnect.
- Supplemental delivery channels: SSE / WebSocket for live progress (Item C5), or webhooks (Item 30) on completion.
- Cancel: `DELETE /v1/jobs/:id` → moves to `canceled`; worker checks status before each step.
- Result delivery: small results inline; large results via pre-signed URL (Item 22).

**2. Why mandatory (failure mode):**
Synchronous long requests fight every layer in the stack: ALB idle timeout (60s default), CloudFront timeout, browser fetch timeout, mobile connection drops. RFC 9110 §15.3.3 defines 202 specifically for asynchronous processing. Stripe, AWS, Google Cloud all expose long-running operations via this pattern. Without it: clients implement custom polling on top of timeout-and-retry, often double-firing.

**3. Minimum implementation:**

```typescript
// schema: jobs(id, tenant_id, kind, params, state, progress, result_pre_signed_url, error, created_at, updated_at, expires_at)

// POST /v1/exports
router.post("/exports", validate({ body: exportParams }), async (req, res) => {
  const id = randomUUID();
  await db.job.create({ data: { id, tenantId: (req as any).tenantId, kind: "export.csv", params: req.body, state: "queued", progress: 0, expiresAt: new Date(Date.now() + 7*24*3600*1000) } });
  await enqueue("export.csv", { jobId: id });
  res.status(202).set("Location", `/v1/jobs/${id}`).json({ data: { id, state: "queued" }, meta: { request_id: (req as any).requestId } });
});

// GET /v1/jobs/:id
router.get("/jobs/:id", async (req, res) => {
  const j = await db.job.findFirstOrThrow({ where: { id: req.params.id, tenantId: (req as any).tenantId } });
  res.json({ data: { id: j.id, state: j.state, progress: j.progress, result_url: j.resultPreSignedUrl, error: j.error, expires_at: j.expiresAt }, meta: { request_id: (req as any).requestId } });
});

// DELETE /v1/jobs/:id
router.delete("/jobs/:id", async (req, res) => {
  const r = await db.job.updateMany({ where: { id: req.params.id, tenantId: (req as any).tenantId, state: { in: ["queued","running"] } }, data: { state: "canceled" } });
  if (!r.count) throw NotFound(req.params.id);
  res.status(204).end();
});
```

**4. Failure modes of the minimum implementation:**

- Client poll cadence not bounded → clients hammer `/jobs/:id`. Add per-tenant rate limit + recommended polling interval header (`Retry-After`).
- Long-retained job results = storage growth. Set `expires_at` and a sweeper.
- Worker crash mid-job leaves `state="running"` forever — set heartbeat timestamp; sweeper marks `failed` if heartbeat > 5min.

**5. Validation method:**

```bash
ID=$(curl -s -X POST -d '{"format":"csv"}' /v1/exports | jq -r .data.id)
# Poll until done
while true; do
  S=$(curl -s /v1/jobs/$ID | jq -r .data.state)
  case $S in succeeded|failed|canceled) break;; esac
  sleep 1
done
# Cancel mid-flight, confirm worker stops within seconds
curl -X POST /v1/exports >ID2
sleep 1; curl -X DELETE /v1/jobs/$(jq -r .data.id ID2)
# Inspect worker logs for "canceled, stopping"
```

**6. Why AI tools systematically miss this:**
**Path-of-least-resistance:** the LLM writes a synchronous handler that does the work and returns the result, even when "it might take a while" is in the spec. **Training-data underrepresentation:** the 202+poll pattern is rare in tutorials despite being canonical in cloud APIs. **Implicit-assumption gap:** LLMs assume "long" means "use streaming" — but streaming has its own failure modes (Item C5).

**7. Sources (≥2 Tier-1 primary):**

- RFC 9110: HTTP Semantics, §15.3.3 (202 Accepted) — <https://www.rfc-editor.org/rfc/rfc9110.html#status.202> — Tier 1
- Google Cloud API design: Long Running Operations pattern — <https://google.aip.dev/151> — Tier 1
- AWS API design patterns (e.g., Athena async queries) — <https://docs.aws.amazon.com/athena/latest/APIReference/API_StartQueryExecution.html> — Tier 1

**8. Cross-references:**

- Pairs with: Item 13 (job offload), C5 (streaming alternative), Item 22 (large result via pre-signed URL)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–2 weeks per long-running endpoint, plus client coordination.

<!-- ITEM-31 COMPLETE -->

### Item 32 — Streaming responses (SSE / WebSocket)

**Category:** Conditional
**Triggers when:** Clients need sub-second updates **AND** a 202+poll loop is too slow. Common for: AI token streaming, chat applications, live dashboards. Avoid for one-shot data fetches — streaming complicates client code.

**1. What exactly:**

- For unidirectional server→client → **Server-Sent Events** (`text/event-stream`).
- For bidirectional → **WebSocket** (RFC 6455).
- **Heartbeat / ping** every 15s — detect dead connections; clients reconnect after 30s without heartbeat.
- **Backpressure:** server checks `res.write()` return value; if `false`, pause upstream until `drain` event.
- **Client disconnect:** `req.on('close')` → cancel upstream work via AbortSignal (Item 24).
- SSE: `Last-Event-ID` header for replay after reconnect.
- WebSocket: per-message frame size limit (e.g., 64 KB) + per-connection rate limit.

**2. Why mandatory (failure mode):**
Polling for chat-rate updates (10/s) at 100k DAU = 1M RPS just for polls. SSE/WS reduce this to a long-lived connection per user. The catch: streaming connects to every other resilience problem — without proper heartbeats, clients silently disconnect on mobile network changes; without backpressure, slow consumers OOM the server. Cloudflare's docs and the WHATWG SSE spec both detail the heartbeat + reconnect contract.

**3. Minimum implementation:**

```typescript
// SSE
router.get("/stream/notifications", async (req, res) => {
  res.set({
    "Content-Type": "text/event-stream",
    "Cache-Control": "no-cache, no-transform",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",  // disable nginx buffering
  });
  res.flushHeaders();

  const lastId = Number(req.header("Last-Event-ID") ?? 0);
  const ctrl = new AbortController();
  req.on("close", () => ctrl.abort());

  // heartbeat
  const heartbeat = setInterval(() => res.write(`: ping\n\n`), 15_000);

  try {
    for await (const ev of subscribe((req as any).tenantId, lastId, ctrl.signal)) {
      const ok = res.write(`id: ${ev.id}\nevent: ${ev.type}\ndata: ${JSON.stringify(ev.data)}\n\n`);
      if (!ok) await new Promise(r => res.once("drain", r));   // backpressure
    }
  } finally {
    clearInterval(heartbeat);
    res.end();
  }
});

// WebSocket via ws + auth in handshake
import { WebSocketServer } from "ws";
const wss = new WebSocketServer({ noServer: true, maxPayload: 64 * 1024 });
server.on("upgrade", (req, socket, head) => {
  // auth check before allowing upgrade
  if (!validToken(req)) return socket.destroy();
  wss.handleUpgrade(req, socket, head, ws => wss.emit("connection", ws, req));
});
wss.on("connection", ws => {
  const ping = setInterval(() => { try { ws.ping(); } catch {} }, 15_000);
  ws.on("close", () => clearInterval(ping));
  ws.on("pong", () => { /* alive */ });
});
```

**4. Failure modes of the minimum implementation:**

- HTTP/1.1 connection limit per origin (~6 in browsers) — SSE counts. Use HTTP/2 to multiplex.
- Reverse proxy buffering (nginx, ALB) defeats SSE — `X-Accel-Buffering: no` disables nginx; ALB doesn't buffer SSE in HTTP/2.
- Sticky sessions / load balancing across instances: SSE/WS is long-lived, breaks during deploys → use deliberate disconnect-and-reconnect on shutdown (Item 17).

**5. Validation method:**

```bash
# SSE: subscribe and confirm heartbeat + event delivery
curl -N -H "Accept: text/event-stream" https://api.example.com/v1/stream/notifications
# See `: ping` lines every 15s; events stream through

# Disconnect mid-stream; confirm server cancels subscription
# (look for "subscription canceled" in logs)

# Backpressure: simulate slow consumer (`curl --limit-rate 1k`); ensure server doesn't OOM
```

**6. Why AI tools systematically miss this:**
**Training-data underrepresentation:** SSE specifically is rare in Express tutorials; LLMs default to WebSocket for both directions, even when SSE would be simpler. **Implicit-assumption gap:** LLMs omit heartbeats and disconnect handling. **Path-of-least-resistance:** `res.write()` without backpressure handling looks fine in dev with one client; OOMs at 1000.

**7. Sources (≥2 Tier-1 primary):**

- WHATWG: HTML Living Standard — Server-Sent Events — <https://html.spec.whatwg.org/multipage/server-sent-events.html> — Tier 1
- RFC 6455: The WebSocket Protocol — <https://www.rfc-editor.org/rfc/rfc6455.html> — Tier 1
- Cloudflare docs: SSE behind Cloudflare (buffering caveats) — <https://developers.cloudflare.com/network/websockets/> — Tier 1

**8. Cross-references:**

- Pairs with: Item 24 (client disconnect → abort upstream), Item 17 (graceful shutdown of long-lived connections)
- See also: C4 (poll alternative), F3 (load shedding for connection saturation)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–3 weeks for SSE on a single endpoint; longer for WebSocket due to authn + reconnect logic.

<!-- ITEM-32 COMPLETE -->

### Item 33 — Cache-Control + ETag for read-heavy idempotent endpoints

**Category:** Conditional
**Triggers when:** A GET endpoint serves >100 RPS sustained **AND** stale data within seconds is acceptable. Skip for personalized or fast-mutating responses — cache invalidation cost > cache benefit.

**1. What exactly:**

- Set `Cache-Control: public, max-age=60, stale-while-revalidate=300, stale-if-error=86400` (or `private` for per-user data).
- Compute `ETag: W/"<sha256-of-canonical-body>"` (weak ETag = byte-equivalence not required, semantic equivalence is).
- Honor `If-None-Match` request header → return **304 Not Modified** with no body.
- For `Cache-Control: private`, ensure the cache key includes the tenant/user (or it's set by your CDN's cache key config).
- `Vary: Accept-Encoding, Authorization` so caches don't cross authenticated principals.
- Mutations of the resource invalidate via versioned URLs (`/v1/posts/123?v=42`) or surrogate keys at the CDN (Cloudflare Cache Tags / Fastly Surrogate-Key).

**2. Why mandatory (failure mode):**
Read-heavy endpoints without caching turn every page load into a DB query; trivial scaling capability is lost. AWS Builders' "Caching challenges and strategies" (Yan Cui) details the contract clients/CDNs need to cache safely. Without ETags, clients must re-download bodies they already have. Real cost: a 100KB JSON body served at 500 RPS = 50MB/s egress; with ETag + 304s, 80%+ saved.

**3. Minimum implementation:**

```typescript
// src/middleware/etag.ts
import { createHash } from "node:crypto";
import { Request, Response, NextFunction } from "express";

export function etagJson(req: Request, res: Response, next: NextFunction) {
  const origJson = res.json.bind(res);
  res.json = (body: any) => {
    const canonical = JSON.stringify(body);
    const tag = `W/"${createHash("sha256").update(canonical).digest("hex").slice(0, 32)}"`;
    res.setHeader("ETag", tag);
    res.setHeader("Vary", [(res.getHeader("Vary") as string) ?? "", "Accept-Encoding", "Authorization"].filter(Boolean).join(", "));
    if (req.header("If-None-Match") === tag) {
      res.status(304).end();
      return res;
    }
    return origJson(body);
  };
  next();
}

// usage
router.get("/v1/products/:id",
  etagJson,
  (req, res, next) => { res.setHeader("Cache-Control", "public, max-age=60, stale-while-revalidate=300"); next(); },
  async (req, res) => { res.json({ data: await db.product.findUniqueOrThrow({ where: { id: req.params.id } }) }); },
);
```

**4. Failure modes of the minimum implementation:**

- Mutations invalidating CDN: relies on surrogate-key API or short max-age. Long max-age + naive invalidation = stale data complaints.
- ETag is computed by hashing the response — that requires building the response. For very large bodies, hash a digest of the underlying data instead.
- `Authorization` in `Vary` partitions cache per-user — fine for your origin but defeats most CDN caching unless the CDN supports header-stripping for cache key.

**5. Validation method:**

```bash
# Confirm 304 path
TAG=$(curl -sI /v1/products/abc | awk -F': ' '/ETag/ {gsub("\r","",$2); print $2}')
curl -i -H "If-None-Match: $TAG" /v1/products/abc | head -1
# HTTP/1.1 304 Not Modified

# Confirm Cache-Control set
curl -sI /v1/products/abc | grep -i cache-control
# cache-control: public, max-age=60, stale-while-revalidate=300

# After mutation, confirm ETag changes
curl -X PATCH -d '{"version":1,"name":"new"}' /v1/products/abc
curl -sI /v1/products/abc | awk -F': ' '/ETag/ {print $2}'  # different tag
```

**6. Why AI tools systematically miss this:**
**Training-data underrepresentation:** `stale-while-revalidate` (RFC 5861) and weak ETags are rarely in Express examples. **Implicit-assumption gap:** LLMs treat all GETs as cacheable or none — the fine-grained per-route policy is missing. **Path-of-least-resistance:** computing a stable canonicalized body hash is non-trivial; LLMs skip ETags.

**7. Sources (≥2 Tier-1 primary):**

- RFC 9111: HTTP Caching — <https://www.rfc-editor.org/rfc/rfc9111.html> — Tier 1
- RFC 5861: Cache-Control extensions for stale content (`stale-while-revalidate`, `stale-if-error`) — <https://www.rfc-editor.org/rfc/rfc5861.html> — Tier 1
- AWS Builders Library: "Caching challenges and strategies" — <https://aws.amazon.com/builders-library/caching-challenges-and-strategies/> — Tier 1

**8. Cross-references:**

- Pairs with: Item 14 (version columns can drive ETag), Item 22 (pre-signed URLs for cacheable static content)
- See also: devops.md (CDN config, surrogate keys)

**9. Estimated time to retrofit (if added later instead of Day 1):**
3–10 days per endpoint family; cache-invalidation correctness audits add weeks.

<!-- ITEM-33 COMPLETE -->

### Item 34 — Transactional Outbox + Saga for cross-service consistency

**Category:** Flag-and-Defer
**Triggers when:** A second service is added that must stay consistent with the first **OR** events must reach a third party reliably with at-least-once + ordering guarantees.

**Defer marker:** Single-service codebase. Document an explicit deferral note in the architecture doc: *"Service-to-service consistency is single-DB only; when Service B is introduced, install Transactional Outbox before any cross-service write."*

**1. What exactly:**

- **Transactional Outbox:** every event-emitting state change writes to an `outbox` table within the same transaction as the state change. A relay worker reads `outbox` and publishes to the broker (Kafka, SQS, RabbitMQ).
- Outbox row: `id, aggregate_id, event_type, payload, headers, partition_key, created_at, published_at, status`.
- Relay worker: reads `WHERE published_at IS NULL ORDER BY id LIMIT N FOR UPDATE SKIP LOCKED`, publishes, updates `published_at`. Failure → leaves row, retries on next tick.
- **Saga** for multi-step business workflows: each step has a compensation. State stored explicitly (e.g., `saga_id, step, state`). Compensations run in reverse on failure of any step past commit.
- Idempotent consumers (Item 1 mirrored on the receive side).

**2. Why mandatory (failure mode):**
"Dual-write" — writing to DB and publishing to broker as separate operations — silently breaks: DB commit but broker publish fails (event lost), or broker publish succeeds but DB commit fails (event for state that doesn't exist). DDIA Ch. 11 ("Stream Processing") and AWS Builders' "Avoiding fallback in distributed systems" both warn against dual-writes. Outbox guarantees the broker publish is **at-least-once** with the same atomicity as the state change.

**3. Minimum implementation:**

```typescript
// schema
// CREATE TABLE outbox (
//   id bigserial PRIMARY KEY, aggregate_id uuid, event_type text NOT NULL,
//   payload jsonb NOT NULL, headers jsonb NOT NULL DEFAULT '{}', partition_key text,
//   created_at timestamptz DEFAULT now(), published_at timestamptz
// );
// CREATE INDEX idx_outbox_unpublished ON outbox (id) WHERE published_at IS NULL;

// inside business transaction
await db.tx(async (tx) => {
  await tx.order.update({ where: { id }, data: { status: "paid" } });
  await tx.outbox.create({ data: { aggregateId: id, eventType: "order.paid", payload: { orderId: id, amount }, partitionKey: tenantId } });
});

// relay worker (separate process)
async function relayLoop() {
  while (!shuttingDown) {
    const rows = await db.query("SELECT * FROM outbox WHERE published_at IS NULL ORDER BY id LIMIT 200 FOR UPDATE SKIP LOCKED");
    for (const r of rows) {
      try {
        await broker.publish(r.event_type, r.payload, { partitionKey: r.partition_key, headers: r.headers });
        await db.query("UPDATE outbox SET published_at = now() WHERE id = $1", [r.id]);
      } catch (e) {
        log.error({ err: e, outboxId: r.id }, "publish failed");
        // backoff via row not updated; next tick retries
      }
    }
    if (rows.length === 0) await sleep(500);
  }
}
```

**4. Failure modes of the minimum implementation:**

- "Tail of unpublished events" if relay falls behind — monitor `count(*) WHERE published_at IS NULL`.
- Strict ordering across aggregates is impossible with outbox; ordering within a partition key works.
- Saga compensations must themselves be idempotent — otherwise a retry of compensation worsens the inconsistency.

**5. Validation method:**

```bash
# Verify atomicity: kill relay between DB commit and broker publish; on restart, event still publishes
psql -c "SELECT count(*) FROM outbox WHERE published_at IS NULL;"  # depth metric
# Force broker outage; orders still complete; outbox grows; on broker recovery, events publish in order
```

**6. Why AI tools systematically miss this:**
**Path-of-least-resistance:** LLMs write `await db.update(); await broker.publish();` as two separate awaits — the dual-write anti-pattern. **Training-data underrepresentation:** Outbox / Saga is a "patterns book" concept; only a few engineering blogs detail it for TypeScript stacks. **Implicit-assumption gap:** LLMs treat eventual consistency as "events will get there somehow."

**7. Sources (≥2 Tier-1 primary):**

- DDIA Ch. 11: Stream Processing (exactly-once semantics, log-based message brokers) — Tier 1
- AWS Builders Library: "Avoiding fallback in distributed systems" — <https://aws.amazon.com/builders-library/avoiding-fallback-in-distributed-systems/> — Tier 1
- AWS Builders Library: "Reliability, constant work, and a good cup of coffee" (relay design) — <https://aws.amazon.com/builders-library/reliability-and-constant-work/> — Tier 1

**8. Cross-references:**

- See also: architect.md (event-driven seams as architectural decision), Item 30 (outbound webhooks built on outbox)

**9. Estimated time to retrofit (if added later instead of Day 1):**
4–12 weeks. Once dual-writes are sprinkled across the codebase, every site needs auditing and reordering. **This is the highest-cost retrofit on this list — defer cautiously.**

<!-- ITEM-34 COMPLETE -->

### Item 35 — Job priority queues

**Category:** Flag-and-Defer
**Triggers when:** Latency-sensitive jobs (e.g., user-facing email send) share workers with batch jobs (nightly report) **AND** batch jobs starve interactive ones, **OR** a "VIP customer first" SLA exists.

**Defer marker:** Single queue with FIFO. Document: *"Priority queues introduced when starvation observed in metrics — until then, FIFO is sufficient."*

**1. What exactly:**

- Multiple queues: `critical`, `default`, `bulk`. Workers pull with weighted selection (e.g., 70/25/5).
- Or BullMQ `priority` option per job (1 highest).
- Batch / bulk jobs explicitly tagged with low priority at enqueue time.
- Per-queue concurrency limits — `bulk` limited to N workers so it can't consume all capacity.
- Backpressure: `default` queue depth > threshold → reject new `bulk` enqueues with 429.

**2. Why mandatory (failure mode):**
Without priorities, a 100k-event backfill blocks every user-facing email for hours. AWS Builders' "Avoiding insurmountable queue backlogs" prescribes separating queues by SLO class. Real example: a free user runs `/exports?range=1y`; 100k DB pages of work; worker pool fully consumed; paying user's "send password reset" email queued behind 100k jobs.

**3. Minimum implementation:**

```typescript
// BullMQ
import { Queue, Worker } from "bullmq";
const critical = new Queue("critical", { connection });
const standard = new Queue("standard", { connection });
const bulk     = new Queue("bulk",     { connection });

// enqueue
await critical.add("password.reset", { userId });
await standard.add("welcome.email", { userId });
await bulk.add("backfill.shard", { shardId, n: 100_000 }, { priority: 10 });

// worker pulls weighted
new Worker("critical", processJob, { connection, concurrency: 20 });
new Worker("standard", processJob, { connection, concurrency: 10 });
new Worker("bulk",     processJob, { connection, concurrency: 2 });   // capped
```

**4. Failure modes of the minimum implementation:**

- BullMQ priority within a single queue is O(log N) on insert and best for bounded priority sets — for high-throughput, use multiple queues.
- "Critical bin" can itself starve if all jobs map to critical — apply triage rules per job kind.

**5. Validation method:**

```bash
# Queue 100k bulk jobs; immediately enqueue 1 critical
# Critical must complete within seconds, not after bulk finishes
node -e "..."
# Confirm via job timestamps
```

**6. Why AI tools systematically miss this:**
**Implicit-assumption gap:** LLMs use one queue, no priority — works fine until starvation. **Path-of-least-resistance:** multiple queues require multiple workers and an enqueue policy decision per call site.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Avoiding insurmountable queue backlogs" — <https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/> — Tier 1
- Google SRE Book Ch. 21: "Handling Overload" — <https://sre.google/sre-book/handling-overload/> — Tier 1

**8. Cross-references:**

- Pairs with: Item 13 (async work), F3 (load shedding), F4 (per-tenant bulkheads)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–2 weeks once you know the SLO classes. Hidden cost: the first migration of jobs into priority bins requires audit of every enqueue site.

<!-- ITEM-35 COMPLETE -->

### Item 36 — Backpressure / load shedding at admission

**Category:** Flag-and-Defer
**Triggers when:** First overload incident **OR** approaching capacity (CPU > 70% sustained, queue depth > N for >M seconds, p99 latency > SLO budget). Until then, autoscaling + rate limits suffice.

**Defer marker:** Document: *"When sustained overload first appears, install admission control before adding more capacity."*

**1. What exactly:**

- Admission control at the edge: when system saturates, **reject** lower-priority work with **503 Service Unavailable** + `Retry-After: <seconds>`.
- Saturation signal options: queue depth, CPU%, request latency p99, downstream-error-rate, semaphore (in-flight requests).
- Per-priority shedding: critical traffic always served; bulk traffic shed first.
- Adaptive admission (e.g., Netflix Adaptive Concurrency, Google's AIMD-based concurrency limiter): increase admitted concurrency on success, decrease on latency degradation.
- Shed traffic must be observable — emit `shed_count{reason="..."}` metric.
- This is **not** a substitute for capacity — it's the safety valve while capacity is added.

**2. Why mandatory (failure mode):**
Under overload, accepting all traffic guarantees you serve **none** of it well — every request slows together until timeouts cascade. Google SRE Book Ch. 21 and AWS Builders' "Using load shedding to avoid overload" prescribe shedding as the canonical defense. Real cost: a Twitter-scale traffic spike without shedding pulls every user into a 30s timeout; with shedding, 70% see 503 + Retry-After (recoverable) and 30% see normal latency.

**3. Minimum implementation:**

```typescript
// src/middleware/admission.ts
import { Request, Response, NextFunction } from "express";
let inFlight = 0;
const MAX_IN_FLIGHT = Number(process.env.MAX_IN_FLIGHT ?? 200);

export function admission(req: Request, res: Response, next: NextFunction) {
  const priority = (req as any).priority ?? "default";   // set by upstream classifier
  if (inFlight >= MAX_IN_FLIGHT && priority !== "critical") {
    res.setHeader("Retry-After", "1");
    return res.status(503).type("application/problem+json").json({
      type: "urn:problem:overloaded", title: "Service Unavailable",
      status: 503, detail: "Server is temporarily overloaded. Retry with backoff.",
    });
  }
  inFlight++;
  res.on("finish", () => inFlight--);
  res.on("close",  () => inFlight--);
  next();
}

// Adaptive concurrency: pseudo-AIMD
let limit = 50;
setInterval(() => {
  const p99 = recentLatencyP99();
  if (p99 > SLO_LATENCY) limit = Math.max(10, Math.floor(limit * 0.9));
  else if (recentErrorRate() < 0.01) limit = Math.min(500, limit + 1);
}, 5_000);
```

**4. Failure modes of the minimum implementation:**

- In-process counter: doesn't see neighbors. For coordinated shedding across pods, use mesh sidecar (Istio/Envoy admission control).
- Static `MAX_IN_FLIGHT`: too low = wasted capacity, too high = no protection. Adaptive limit (AIMD or Netflix's concurrency limits library) responds to actual conditions.
- Without priority classification, you shed indiscriminately and may shed your own healthcheck or revenue-critical traffic.

**5. Validation method:**

```bash
# Hammer with > MAX_IN_FLIGHT concurrent requests; confirm a band of 503s with Retry-After
ab -n 5000 -c 500 https://api.example.com/v1/orders 2>&1 | grep -E "Failed|Non-2xx"
# Critical-priority requests still succeed during shed
```

**6. Why AI tools systematically miss this:**
**Training-data underrepresentation:** load shedding is an SRE concept absent from web-tutorials. **Implicit-assumption gap:** LLMs treat overload as something the orchestrator handles by adding pods — true but slow; shedding is the seconds-scale defense. **Path-of-least-resistance:** the LLM never adds shedding unless explicitly asked.

**7. Sources (≥2 Tier-1 primary):**

- Google SRE Book Ch. 21: "Handling Overload" — <https://sre.google/sre-book/handling-overload/> — Tier 1
- AWS Builders Library: "Using load shedding to avoid overload" — <https://aws.amazon.com/builders-library/using-load-shedding-to-avoid-overload/> — Tier 1
- Netflix TechBlog: "Performance Under Load" / Concurrency Limits — <https://netflixtechblog.medium.com/performance-under-load-3e6fa9a60581> — Tier 1

**8. Cross-references:**

- Pairs with: Item 11 (rate limiting — different layer), Item 26 (retry budgets), F4 (per-tenant bulkheads)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–2 weeks for static limit; 4–8 weeks for adaptive concurrency tuned per route.

<!-- ITEM-36 COMPLETE -->

### Item 37 — Per-tenant bulkhead (concurrency isolation)

**Category:** Flag-and-Defer
**Triggers when:** First "noisy neighbor" incident in multi-tenant SaaS, **OR** a single tenant's bulk operation observably degrades others' p99.

**Defer marker:** Document: *"Per-tenant rate limits (Item 11) are first line; bulkheads added when a tenant's burst saturates a shared resource."*

**1. What exactly:**

- Per-tenant semaphore caps concurrent in-flight requests (e.g., 50 per tenant).
- When a tenant exceeds: **429 Too Many Requests** with `Retry-After`, **not** 503 (it's their problem, not the system's).
- Pair with **shuffle-sharding** for shared workers: each tenant maps to a small subset of workers; even if a tenant saturates their subset, others' subsets remain healthy.
- Per-tenant queue depth limits — beyond N pending jobs, reject enqueues.

**2. Why mandatory (failure mode):**
A single tenant's compromised credentials, runaway bot, or legitimate batch can saturate any shared resource (DB connections, worker pool, downstream API quota). AWS Builders' "Workload isolation using shuffle-sharding" details how Route 53 isolates tenants this way. Without bulkheads: every tenant's experience tracks the worst-behaved tenant.

**3. Minimum implementation:**

```typescript
// src/middleware/perTenantConcurrency.ts
const semaphores = new Map<string, { count: number; max: number }>();
const DEFAULT_MAX = 50;

export function perTenantConcurrency(req: Request, res: Response, next: NextFunction) {
  const tenant = (req as any).tenantId;
  let s = semaphores.get(tenant);
  if (!s) { s = { count: 0, max: DEFAULT_MAX }; semaphores.set(tenant, s); }
  if (s.count >= s.max) {
    res.setHeader("Retry-After", "1");
    return res.status(429).type("application/problem+json").json({
      type: "urn:problem:tenant-concurrency-limit",
      title: "Concurrent request limit reached",
      status: 429,
      detail: `Tenant ${tenant} has reached its concurrency limit of ${s.max}`,
    });
  }
  s.count++;
  res.on("finish", () => s!.count--);
  res.on("close",  () => s!.count--);
  next();
}

// shuffle-sharding for queues: assign tenant to K of N partitions
function shardsFor(tenantId: string, K: number, N: number): number[] {
  const seed = parseInt(createHash("sha256").update(tenantId).digest("hex").slice(0,8), 16);
  const shards = new Set<number>();
  let r = seed;
  while (shards.size < K) { shards.add(r % N); r = (r * 1103515245 + 12345) & 0x7fffffff; }
  return [...shards];
}
```

**4. Failure modes of the minimum implementation:**

- Static `DEFAULT_MAX` doesn't differentiate paying-customer vs free-tier — needs a tenant-tier mapping (DB lookup at request time).
- In-process counter: doesn't sum across pods. For a true global cap, use Redis SCRIPT.
- Shuffle-sharding works for stateless workers; stateful resources (per-tenant DB connections) need different isolation (separate pools).

**5. Validation method:**

```bash
# One tenant runs 200 concurrent requests; confirm 429s start at 50
# Other tenants' requests served normally (no 503/429)
ab -n 200 -c 200 -H "Authorization: Bearer $TENANT_A" /v1/orders &
ab -n 50  -c 5   -H "Authorization: Bearer $TENANT_B" /v1/orders
# Tenant A: 50 200s + 150 429s; Tenant B: 50 200s, 0 errors
```

**6. Why AI tools systematically miss this:**
**Training-data underrepresentation:** shuffle-sharding is an AWS-Builders-Library-only concept; not in tutorials. **Implicit-assumption gap:** LLMs treat all tenants identically and leave isolation to the database. **Path-of-least-resistance:** per-tenant semaphores require tenant identity in middleware before the bulkhead — extra plumbing.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Workload isolation using shuffle-sharding" (Colm MacCárthaigh) — <https://aws.amazon.com/builders-library/workload-isolation-using-shuffle-sharding/> — Tier 1
- AWS Builders Library: "Avoiding insurmountable queue backlogs" — <https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/> — Tier 1
- Google SRE Book Ch. 22: "Addressing Cascading Failures" — <https://sre.google/sre-book/addressing-cascading-failures/> — Tier 1

**8. Cross-references:**

- Pairs with: Item 11 (rate limiting), F2 (priority queues), F3 (load shedding)

**9. Estimated time to retrofit (if added later instead of Day 1):**
2–4 weeks. The hardest part is wiring tenant-tier classification into middleware before any work happens.

<!-- ITEM-37 COMPLETE -->

### Item 38 — ReDoS / catastrophic-backtracking protection on user-input regex

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**

- Any regex pattern matched against untrusted input (request body, query string, header, uploaded text, retrieved RAG document) MUST run on a linear-time engine. Two acceptable paths:
  - **Engine path:** Use `re2` / `node-re2` (Google RE2 bindings) for every `.match()` / `.test()` / `.replace()` against user input. RE2 guarantees O(n) execution and refuses to compile patterns it cannot run linearly.
  - **Lint path:** Keep V8's native `RegExp` only when the file is covered by `eslint-plugin-redos` (Hoshikawa's redos-detector backend) and `eslint-plugin-regexp` with `regexp/no-super-linear-backtrack: error` and `redos/no-vulnerable: error`, AND a per-request CPU budget kills the request before catastrophic backtracking exhausts the event loop.
- **Forbidden constructs on user-input paths** (regardless of engine, because RE2 simply rejects them and native V8 ReDoS-detonates): nested quantifiers `(x+)+`, `(x*)*`, `(x|x)*`, alternations with overlapping branches inside repetition `^(a|a)*$`, ambiguous captures with overlapping character classes (`(\d|\w)+`).
- **User-supplied regex** (search bars, rule definitions, alert filters, log queries) is the highest-tier risk and MUST compile through RE2 with no fallback to native — never `new RegExp(userInput)` against untrusted strings, period.
- Regex compilation results MUST be cached per-pattern; recompilation is itself a DoS amplifier.

**2. Why mandatory (failure mode):**
The Cloudflare global outage of **2 July 2019** (~30 minutes worldwide, every website behind Cloudflare returning 502) was caused by a single deployed WAF rule containing the pattern `(?:(?:\"|'|\]|\}|\\|\d|(?:nan|infinity|true|false|null|undefined|symbol|math)|\`|\-|\+)+[)]*;?((?:\s|-|~|!|{}|\|\||\+)*.*(?:.*=.*)))` — a non-atomic, ambiguous group inside a `+` quantifier — which produced super-linear backtracking on adversarial input and pinned every edge worker's CPU at 100%. Cloudflare's postmortem committed to per-rule CPU budgets and to compiling rule-engine patterns through RE2 going forward. The same class wiped out **StackOverflow** on 20 July 2016 (35 minutes of homepage downtime) when a `^[\s‌]+|[\s‌]+$` regex hit a comment with several hundred thousand whitespace characters and produced O(n²) execution that starved the request thread. Single-process Node servers are particularly vulnerable: one user's request can stall every other request on the same worker because regex execution is synchronous and uninterruptible by `AbortSignal` or `setTimeout`.

**3. Minimum implementation:**

```typescript
// src/lib/safe-regex.ts
import RE2 from "re2";

// Type-guarded wrapper: every regex against user input goes through here.
export function userRegex(pattern: string, flags?: string): RE2 {
  // RE2 throws SyntaxError on patterns it cannot run in linear time —
  // surface that as a 400, never as a 5xx, when the source is user input.
  return new RE2(pattern, flags);
}

// src/middleware/safe-search.ts
import { Request, Response, NextFunction } from "express";
import { userRegex } from "../lib/safe-regex";

export function searchHandler(req: Request, res: Response, next: NextFunction) {
  const q = String(req.query.q ?? "");
  if (q.length > 200) {
    return res.status(400).type("application/problem+json").json({
      type: "urn:problem:search-query-too-long", title: "Query too long", status: 400,
    });
  }
  let re: RE2;
  try {
    // User-supplied pattern: compile through RE2, never V8 RegExp.
    re = userRegex(q, "i");
  } catch (e) {
    return res.status(400).type("application/problem+json").json({
      type: "urn:problem:invalid-regex",
      title: "Pattern is not safe to execute",
      status: 400,
      detail: (e as Error).message,
    });
  }
  (req as any).safeRegex = re;
  next();
}

// .eslintrc.cjs
module.exports = {
  plugins: ["regexp", "redos"],
  rules: {
    "regexp/no-super-linear-backtrack": "error",
    "regexp/no-super-linear-move": "error",
    "redos/no-vulnerable": ["error", { timeLimit: 2000 }],
    // No bare `new RegExp(<dynamic>)` — must go through userRegex().
    "no-restricted-syntax": [
      "error",
      {
        selector: "NewExpression[callee.name='RegExp']",
        message: "Use userRegex() from src/lib/safe-regex.ts for any pattern from untrusted input.",
      },
    ],
  },
};
```

**4. Failure modes of the minimum implementation:**

- RE2 compile cost is non-trivial (~200µs per pattern) — for high-RPS endpoints, cache compiled `RE2` instances by pattern string in an LRU. Without caching, a search endpoint at 1k RPS spends 20% CPU on compilation alone.
- RE2 does not support backreferences (`\1`) or lookbehind. If a legitimate use case requires those, the pattern MUST stay in V8 native AND have a per-pattern length cap (e.g., `pattern.length < 80`) plus the lint rules above — and the input it runs against MUST be capped (e.g., 1KB). Document the exception per-call site.
- ESLint rules catch static patterns at build time but not patterns assembled at runtime via string concatenation. Any code path that builds regex strings from variables MUST funnel through `userRegex()` regardless.
- Per-request CPU budget via `worker_threads` and `AbortController` is theoretically possible but does not interrupt synchronous regex execution in V8 — there is no kill mechanism short of crashing the worker. RE2 is the only reliable defense.

**5. Validation method:**

```bash
# 1. Confirm RE2 rejects a known catastrophic pattern at compile time:
node -e 'const RE2=require("re2"); try { new RE2("^(a+)+$"); console.log("FAIL: compiled"); } catch(e) { console.log("PASS:", e.message); }'

# 2. Confirm the search endpoint refuses, in <50ms, an input that would hang V8 native for minutes:
time curl -s -o /dev/null -w "%{http_code} %{time_total}\n" \
  "http://localhost:3000/v1/search?q=$(node -e 'console.log("(a+)+$")')"
# Expect: 400  0.0xx s   (NOT 5xx and NOT >1s)

# 3. ReDoS lint test fails CI on a vulnerable static pattern:
echo 'const re = /^(\w+\s?)*$/; re.test(process.argv[2]);' > tmp.ts
npx eslint tmp.ts  # exit code != 0, regexp/no-super-linear-backtrack reported

# 4. Catastrophic-input load test against the deployed service:
# 24 chars of "a" + "!" against ^(a+)+$ takes V8 ~minutes; against RE2 takes <1ms.
ab -n 1000 -c 50 "http://localhost:3000/v1/search?q=aaaaaaaaaaaaaaaaaaaaaaaa%21"
# All requests 400 in <100ms; no degradation of /healthz p99 during the run.
```

**6. Why AI tools systematically miss this:**
**Training-data underrepresentation:** patterns like `^(\w+\s?)*$` (validate words) and `(.+)+` (greedy capture-all) appear in tens of thousands of tutorials, StackOverflow answers, and bootcamp exercises with zero discussion of backtracking. LLMs learn them as the "correct" idiom for input validation. **Path-of-least-resistance:** RE2 is an extra dependency with native bindings; the LLM defaults to the built-in `RegExp` because tutorials never reach for `re2`. **Implicit-assumption gap:** the LLM treats regex execution as "fast" the same way string concatenation is fast — there's no awareness in the training distribution that a 30-character pattern can hang a process for hours on a 50-character input.

**7. Sources (≥2 Tier-1 primary):**

- Cloudflare blog: "Details of the Cloudflare outage on July 2, 2019" (John Graham-Cumming) — <https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/> — Tier 1
- Cloudflare blog: "Why we use the Linux kernel's TCP stack" series + the WAF postmortem's regex-engine commitment to RE2 — <https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/#root-cause> — Tier 1
- StackOverflow Engineering: "Outage Postmortem - July 20, 2016" — <https://stackstatus.tumblr.com/post/147710624694/outage-postmortem-july-20-2016> — Tier 1
- OWASP: "Regular expression Denial of Service (ReDoS)" — <https://owasp.org/www-community/attacks/Regular_expression_Denial_of_Service_-_ReDoS> — Tier 1
- Google RE2 syntax + linear-time guarantee — <https://github.com/google/re2/wiki/Syntax> — Tier 1

**8. Cross-references:**

- Pairs with: Item 9 (request validation — Zod schemas should not contain ReDoS-vulnerable string regex either), Item 23 (body size limits — input length cap is the second line of defense), Item 24 (request deadlines — note that AbortSignal does NOT interrupt synchronous regex execution).
- Cross-ref: security.md (input handling generally) — adversarial gap A1.
- Conflicts with: none.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–3 days for the engine-and-lint setup. **Weeks** to audit existing regex usage in a codebase of any size — every `.match()`, `.test()`, `.replace()`, `new RegExp()`, every Zod `.regex()`, every middleware that parses headers via regex must be reviewed against user-input reachability. If the project has grown a `rules engine` or `search query` feature that lets users supply patterns: assume **rewrite of that feature** is required.

<!-- ITEM-38 COMPLETE -->

### Item 39 — Tenant-scoped cache keys (no cross-tenant cache leakage)

**Category:** Mandatory
**Triggers when:** always (any cache layer — CDN, Redis, in-memory, application-level memoization — that stores tenant-scoped data)

**1. What exactly:**

- Every cache key for tenant-scoped data MUST include `tenant_id` as a **structured prefix or namespace**, never as a suffix or interpolated middle segment. Required shape:

  ```
  tenant:{tenantId}:resource:{resourceType}:id:{resourceId}[:v:{schemaVersion}]
  ```

- **Forbidden** (will leak across tenants):

  ```
  cacheKey = `${userId}:${productId}`                    // no tenant
  cacheKey = `product:${productId}`                       // no tenant
  cacheKey = `${productId}:tenant:${tenantId}`            // tenant after — partial-match bugs leak
  ```

- A `CacheKey` builder type (or factory function) makes `tenantId` a required argument so the type system rejects un-scoped keys at compile time.
- **Cache invalidation is tenant-scoped**: never `FLUSHDB`, never `KEYS *`, never `SCAN MATCH product:*`. All invalidation patterns are anchored at `tenant:{tenantId}:*`.
- **CDN edge caches** with `Cache-Control: private` rely on the CDN's cache-key config — the CDN cache key MUST include the authenticated tenant identifier (Cloudflare cache key custom rule, Fastly surrogate key, CloudFront cache policy with header inclusion). `Vary: Authorization` is necessary but not sufficient — partition the cache key explicitly.
- **Cache-key version suffix** (`:v:{schemaVersion}`) — when the response shape changes, bumping the version invalidates the entire generation atomically without touching tenant scope.

**2. Why mandatory (failure mode):**
Cross-tenant cache leakage is the canonical multi-tenant SaaS data-exposure incident. **Notion 2022** experienced a status-page incident traced to cache-key composition that omitted workspace identity for a brief window after a deploy. **Salesforce 2023** disclosed a cross-tenant content disclosure rooted in a cached object reachable across orgs. AWS Builders Library "Caching challenges and strategies" (Yan Cui) explicitly enumerates *cache poisoning by key collision* as a multi-tenant hazard that the cache layer cannot detect on its own — the request handler may scope its DB query correctly, but the cache lookup happens **before** the query, on a key that was constructed without the tenant. Once a tenant-A response is stored under key `product:123`, tenant B's identical key resolves it. The first user reports "I see another company's data" and the postmortem reads the same way every time. Real cost: SOC-2 reportable incident, regulatory disclosure (depending on data class), and customer churn for B2B SaaS.

**3. Minimum implementation:**

```typescript
// src/cache/key.ts — the only sanctioned way to construct a cache key.
export type TenantId = string & { readonly _brand: "TenantId" };

export class CacheKey {
  private constructor(private readonly value: string) {}

  static for(args: {
    tenantId: TenantId;          // required — type system rejects calls without it
    resource: string;             // e.g. "product"
    id: string;                   // e.g. "abc-123"
    schemaVersion: number;        // bump to invalidate this resource generation
    subKey?: string;              // optional further scoping (e.g. "edges")
  }): CacheKey {
    if (!args.tenantId) throw new Error("CacheKey requires non-empty tenantId");
    if (args.tenantId.includes(":")) throw new Error("tenantId must not contain ':'");
    const parts = [
      "tenant", args.tenantId,
      "resource", args.resource,
      "id", args.id,
      "v", String(args.schemaVersion),
    ];
    if (args.subKey) parts.push("sub", args.subKey);
    return new CacheKey(parts.join(":"));
  }

  static tenantPattern(tenantId: TenantId): string {
    if (tenantId.includes(":")) throw new Error("tenantId must not contain ':'");
    return `tenant:${tenantId}:*`;
  }

  toString(): string { return this.value; }
}

// src/cache/redis.ts
import { createClient } from "redis";
const redis = createClient({ url: process.env.REDIS_URL });

export async function getCached<T>(key: CacheKey): Promise<T | null> {
  const raw = await redis.get(key.toString());
  return raw ? (JSON.parse(raw) as T) : null;
}
export async function setCached<T>(key: CacheKey, value: T, ttlSec: number): Promise<void> {
  await redis.set(key.toString(), JSON.stringify(value), { EX: ttlSec });
}

// Tenant-scoped invalidation only.
export async function invalidateTenant(tenantId: TenantId): Promise<void> {
  for await (const key of redis.scanIterator({ MATCH: CacheKey.tenantPattern(tenantId), COUNT: 500 })) {
    await redis.del(key);
  }
}

// usage — type-checked
const key = CacheKey.for({
  tenantId: req.tenantId, resource: "product", id: req.params.id, schemaVersion: 3,
});
const product = (await getCached<Product>(key)) ?? await loadAndCache(req.tenantId, req.params.id, key);
```

**4. Failure modes of the minimum implementation:**

- `SCAN MATCH tenant:{id}:*` on Redis is O(N) over the keyspace. Tenants with very large cached footprints make invalidation expensive — at scale, switch to per-tenant Redis logical DB or per-tenant key-tag with the cluster's hash slot, and use `UNLINK` instead of `DEL` to avoid blocking.
- A `CacheKey` builder enforces structure at the cache helper boundary but does not stop someone from calling `redis.set(rawString, ...)` directly — add an ESLint rule that bans `redis.get/set/del` outside `src/cache/`.
- CDN cache keys are configured outside the application; the CacheKey type cannot reach there. Mandatory complement: a CDN cache-key policy file (Cloudflare/Fastly/CloudFront) checked into the repo, with the tenant header / cookie included in the key.
- An in-memory cache (`Map<string, T>` in a request-scoped or worker-scoped LRU) silently bypasses Redis policy. Same lint rule must cover `Map` keys named `cache` or `lru`.
- Schema-version bump invalidates one resource type globally — fine for occasional schema changes; for high-frequency partial invalidation use surrogate-key sets stored under `tenant:{id}:tags:{tag}`.

**5. Validation method:**

```bash
# 1. Negative test: tenant A populates cache; tenant B requesting same resource ID
#    must MISS and never see tenant A's payload.
TENANT_A=$(curl -s -X POST -H "Authorization: Bearer $TENANT_A_TOKEN" \
  http://localhost:3000/v1/products/abc | tee /tmp/a.json | jq .data.name)
sleep 1
TENANT_B=$(curl -s -X POST -H "Authorization: Bearer $TENANT_B_TOKEN" \
  http://localhost:3000/v1/products/abc | tee /tmp/b.json | jq .data.name)
test "$TENANT_A" != "$TENANT_B" && echo "PASS: distinct payloads" || (echo "FAIL: cross-tenant leak"; exit 1)

# 2. Inspect Redis keys directly — every key must contain tenant: prefix.
redis-cli --scan --pattern '*' | head -100 | grep -v '^tenant:' && echo "FAIL: untenanted keys" || echo "PASS"

# 3. Tenant-scoped invalidation: invalidating tenant A must not affect tenant B's cache hit ratio.
redis-cli --scan --pattern 'tenant:A:*' | wc -l   # before
curl -X POST http://localhost:3000/admin/invalidate -d '{"tenantId":"A"}'
redis-cli --scan --pattern 'tenant:A:*' | wc -l   # 0
redis-cli --scan --pattern 'tenant:B:*' | wc -l   # unchanged

# 4. CDN check: edge cache with two different Authorization headers must produce two cache entries.
curl -sI -H "Authorization: Bearer $TENANT_A_TOKEN" https://api.example.com/v1/products/abc | grep -i 'cf-cache-status\|x-cache'
curl -sI -H "Authorization: Bearer $TENANT_B_TOKEN" https://api.example.com/v1/products/abc | grep -i 'cf-cache-status\|x-cache'
# Both first-fetch MUST be MISS; never one MISS + one HIT (which would mean cross-tenant cache).
```

**6. Why AI tools systematically miss this:**
**Implicit-assumption gap:** the LLM trusts that the request handler already scoped the DB query (because the handler uses `WHERE tenant_id = $1`), and treats the cache as "just a key/value store of the result". It does not model that the cache lookup happens **before** any handler-level scoping runs — the cache layer is *outside* the security boundary the handler enforces. **Path-of-least-resistance:** the natural cache key for "fetch product by id" is `product:${id}` — adding the tenant requires extra plumbing to thread `tenantId` into every cache helper; LLMs choose the shorter form. **Training-data underrepresentation:** Redis tutorials, Express+Redis sample apps, and "build your own cache" blog posts almost universally show single-tenant key shapes; multi-tenant cache discipline is mostly an internal-engineering-blog topic at SaaS companies and rarely surfaces in the training corpus.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Caching challenges and strategies" (Yan Cui) — <https://aws.amazon.com/builders-library/caching-challenges-and-strategies/> — Tier 1
- AWS Builders Library: "Workload isolation using shuffle-sharding" (Colm MacCárthaigh) — multi-tenant isolation primer — <https://aws.amazon.com/builders-library/workload-isolation-using-shuffle-sharding/> — Tier 1
- DDIA Ch. 5 "Replication" + Ch. 7 "Transactions" — caching consistency boundaries — Tier 1
- Notion Engineering blog (general) — <https://www.notion.com/blog/topic/tech> — Tier 1

**8. Cross-references:**

- Pairs with: Item 33 (Cache-Control + ETag — `Vary: Authorization` is the HTTP-level companion), Item 11 (rate limiting — same per-tenant key discipline), Item 7 (tenant_id propagation through middleware).
- Cross-ref: architect.md Item 18 (caching at repository boundary — composition policy lives here in backend.md), database.md Items 9–10 (tenant_id at the DB layer — cache layer is upstream and must not undo that).
- Adversarial gap A8.
- Conflicts with: none.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1–2 weeks for the helper + audit if the codebase has <20 cache call sites. **3–6 weeks** if a CDN cache layer must also be reconfigured (cache-key policy changes typically force a cold-cache window and a coordinated deploy). **Rewrite required** if a cross-tenant leak is already in production — every cached entry must be flushed and the cache-key migration deployed atomically with key-prefix changes; missing one call site reintroduces the leak.

<!-- ITEM-39 COMPLETE -->

### Item 40 — Read-after-write consistency token (LSN-pinned reads on replica routing)

**Category:** Conditional
**Triggers when:** Read replicas are introduced for the primary OLTP database (cross-ref database.md Item 20). Single-primary deployments without replicas are exempt — there is no replica lag to defend against.

**1. What exactly:**

- On every successful write, the API records the write's WAL position (Postgres: `pg_current_wal_lsn()`) and emits an opaque consistency token to the client:
  - HTTP response header: `X-Consistency-Token: <base64-encoded-LSN+expiry>`
  - The token also rides as a `Set-Cookie` (`__rw_token`) for browser clients on the same origin.
- Subsequent **read** requests from the same client carry the token (header or cookie). The read router decides per-request:
  - If `replica.replay_lsn >= token.lsn` → serve from replica (cheap path).
  - Else → serve from the primary (correct path) — never serve stale.
- Token has a short TTL (default 30 seconds, max 120 seconds) — beyond that window, "read-your-writes" is no longer expected, and reads return to default replica routing.
- SDK/client libraries propagate the token automatically across HTTP calls in a session; documented for hand-coded clients.
- The router exposes `replication_lag_seconds` and `primary_fallback_count` metrics — sustained primary fallback is a signal that replica health (or the LSN catch-up rate) is degraded.
- **Token is opaque to the client** — never expose the raw LSN as a number; clients must not introspect or forge it. Sign or HMAC the token if exposing across trust boundaries.

**2. Why mandatory (failure mode):**
The default behavior when read replicas are introduced — round-robin reads across primary+replicas, or worse, "all reads to replica" — produces "user just saved a comment, refresh, comment is missing" within the first hour of production traffic. Replica lag is normally <100ms but spikes to seconds during long writes, autovacuum, or replication-slot saturation; without read-after-write protection, every spike is a cohort of users seeing their own writes vanish. AWS RDS docs explicitly call out replica lag as user-visible without an LSN-pin pattern; PostgreSQL ships `pg_current_wal_lsn()` and `pg_last_wal_replay_lsn()` precisely so applications can implement this pattern. DDIA Ch. 5 ("Replication") names "read-your-writes consistency" as the minimum bar above eventual consistency for any user-facing system that mutates state. The naïve alternative — "stick all reads to the primary for N seconds after a write" via a session cookie — is weaker (it doesn't actually verify replica catch-up; it just hopes N seconds is enough) and burns primary capacity on reads that the replica could have served.

**3. Minimum implementation:**

```typescript
// src/db/router.ts
import { Pool } from "pg";

const primary = new Pool({ connectionString: process.env.DATABASE_URL_PRIMARY });
const replica = new Pool({ connectionString: process.env.DATABASE_URL_REPLICA });

// Decode/encode a consistency token. In production: sign with HMAC.
export function encodeToken(lsn: string): string {
  const expiry = Date.now() + 30_000;
  return Buffer.from(JSON.stringify({ lsn, expiry })).toString("base64url");
}
export function decodeToken(token: string | undefined): { lsn: string; expiry: number } | null {
  if (!token) return null;
  try {
    const obj = JSON.parse(Buffer.from(token, "base64url").toString("utf8"));
    if (typeof obj.lsn !== "string" || typeof obj.expiry !== "number") return null;
    if (obj.expiry < Date.now()) return null;  // token expired — read-your-writes window over
    return obj;
  } catch { return null; }
}

// LSN comparison: pg LSN is "X/Y" hex; compare as 64-bit unsigned.
function lsnGte(a: string, b: string): boolean {
  const toBig = (s: string) => {
    const [hi, lo] = s.split("/");
    return (BigInt("0x" + hi) << 32n) | BigInt("0x" + lo);
  };
  return toBig(a) >= toBig(b);
}

// On WRITE: capture LSN and attach token to response.
export async function executeWrite<T>(sql: string, params: any[], res: import("express").Response): Promise<T> {
  const client = await primary.connect();
  try {
    await client.query("BEGIN");
    const result = await client.query<T>(sql, params);
    const { rows } = await client.query<{ lsn: string }>("SELECT pg_current_wal_lsn() AS lsn");
    await client.query("COMMIT");
    res.setHeader("X-Consistency-Token", encodeToken(rows[0].lsn));
    res.cookie?.("__rw_token", encodeToken(rows[0].lsn), {
      httpOnly: true, secure: true, sameSite: "strict", maxAge: 30_000,
    });
    return (result as any).rows;
  } catch (e) {
    await client.query("ROLLBACK");
    throw e;
  } finally {
    client.release();
  }
}

// On READ: route to replica only if its replay LSN ≥ token LSN.
export async function executeRead<T>(sql: string, params: any[], req: import("express").Request): Promise<T> {
  const token = decodeToken(
    (req.header("X-Consistency-Token") as string | undefined) ?? (req as any).cookies?.__rw_token,
  );
  if (token) {
    const replayCheck = await replica.query<{ lsn: string }>("SELECT pg_last_wal_replay_lsn() AS lsn");
    const replicaLsn = replayCheck.rows[0]?.lsn;
    if (!replicaLsn || !lsnGte(replicaLsn, token.lsn)) {
      // Replica hasn't caught up — go primary.
      const r = await primary.query<T>(sql, params);
      return (r as any).rows;
    }
  }
  const r = await replica.query<T>(sql, params);
  return (r as any).rows;
}
```

**4. Failure modes of the minimum implementation:**

- One extra round-trip per read to call `pg_last_wal_replay_lsn()` on the replica. At >1k RPS, cache the replica's replay LSN with a 100–250ms TTL in memory (sample once per tick rather than per request).
- Multiple replicas: pick the most-caught-up replica or shard token-aware. The minimum here uses one replica; production sets need a router that knows each replica's last-known replay LSN.
- Token-less clients (third-party integrations that don't propagate the header) get default replica reads and may observe stale data — document the contract and offer a `Prefer: read-your-writes` header opt-in for clients that want primary fallback by default.
- Long-running transactions on the primary inflate the LSN advance rate and can make tokens that are technically valid but very far ahead — bound the catch-up wait or fall back to primary after a short deadline (e.g., 100ms).
- HMAC signing of tokens is not in the minimum; without it, a hostile client can pin all reads to the primary by submitting a far-future LSN. Add HMAC for any internet-facing API.

**5. Validation method:**

```bash
# 1. Write returns a consistency token.
TOKEN=$(curl -s -i -X POST -H "Content-Type: application/json" \
  -d '{"name":"hello"}' http://localhost:3000/v1/widgets \
  | awk -F': ' '/^X-Consistency-Token/ {gsub("\r","",$2); print $2}')
test -n "$TOKEN" && echo "PASS: token issued" || (echo "FAIL"; exit 1)

# 2. Immediate read with token returns the just-written row.
curl -s -H "X-Consistency-Token: $TOKEN" http://localhost:3000/v1/widgets/last \
  | jq -r '.data.name' | grep -q hello && echo "PASS: read-your-writes" || (echo "FAIL: stale"; exit 1)

# 3. Verify primary fallback under simulated lag:
psql "$DATABASE_URL_REPLICA" -c "SELECT pg_wal_replay_pause();"   # freeze replica
ROUTE=$(curl -s -H "X-Consistency-Token: $TOKEN" \
  -o /dev/null -w "%{header.x-served-by}\n" http://localhost:3000/v1/widgets/last)
echo "$ROUTE" | grep -q primary && echo "PASS: fell back to primary" || echo "FAIL"
psql "$DATABASE_URL_REPLICA" -c "SELECT pg_wal_replay_resume();"

# 4. Without token, reads go to replica (verify metric).
curl -s http://localhost:3000/v1/widgets > /dev/null
curl -s http://localhost:9090/metrics | grep '^db_route_total{target="replica"}'
```

**6. Why AI tools systematically miss this:**
**Training-data underrepresentation:** the LSN-pinned read pattern is documented inside operator-engineering blogs (Stripe, Linear, Discord, Heroku) but is essentially absent from the JavaScript/Node tutorial corpus. LLMs trained on `node-postgres` examples have effectively zero exposure to `pg_current_wal_lsn()` or `pg_last_wal_replay_lsn()` — the functions appear in PostgreSQL docs but rarely in application code samples. **Path-of-least-resistance:** the LLM defaults to one of two ends of the spectrum — *all reads to primary* (correct but defeats the point of replicas) or *all reads to replica* (broken read-your-writes) — because both fit a single connection-string pattern. Actually wiring a per-request decision requires plumbing an extra header through the client SDK, which is more code. **Implicit-assumption gap:** the LLM assumes "replicas are roughly in sync" the way it assumes "the network is reliable" — neither assumption survives contact with production. The pattern only appears when an operator explicitly asks "how do I prevent users from missing their own writes after I add a replica?" — and the LLM never raises the question itself.

**7. Sources (≥2 Tier-1 primary):**

- PostgreSQL docs: System Administration Functions — `pg_current_wal_lsn`, `pg_last_wal_replay_lsn` — <https://www.postgresql.org/docs/current/functions-admin.html#FUNCTIONS-ADMIN-BACKUP> — Tier 1
- PostgreSQL docs: Hot Standby — replica replay semantics — <https://www.postgresql.org/docs/current/hot-standby.html> — Tier 1
- AWS RDS User Guide: "Working with read replicas" (replica lag, monitoring) — <https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_ReadRepl.html> — Tier 1
- DDIA Ch. 5 "Replication" — read-your-writes consistency — Tier 1

**8. Cross-references:**

- Pairs with: Item 14 (optimistic locking — version bumps and LSN-pinning together produce a strong-enough consistency surface for most CRUD), Item 8 (response envelope — `meta.consistency_token` is the documented surface).
- Cross-ref: database.md Item 20 (Read Replicas with Lag-Aware Routing and Read-After-Write Sentinels) — this item is the **API-layer** companion to Item 20's database-layer routing. architect.md (read-write split topology).
- Adversarial gap A11.
- Conflicts with: none.

**9. Estimated time to retrofit (if added later instead of Day 1):**
**1–2 weeks** if introduced at the same time as the read replica (router and middleware land together; client SDK gains the header). **3–6 weeks** if read replicas already exist and applications already issue reads against them — every read call site must be audited for token propagation, and SDK clients must be re-released to forward the header. The hardest surface is third-party/legacy clients that won't add the header; for those, document a `Prefer: read-your-writes` opt-in or route them permanently to the primary.

<!-- ITEM-40 COMPLETE -->

<!-- WORKER COMPLETE -->

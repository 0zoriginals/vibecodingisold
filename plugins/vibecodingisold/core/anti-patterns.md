---
type: cross-cutting-anti-patterns
generated_at: 2026-05-02
generated_by: synthesis-subagent
total_patterns: 58
categories: 7
---

# Cross-Cutting AI-Generated-Code Anti-Patterns

> Patterns that AI coding tools (Claude, Cursor, Cline, Aider, Copilot, Codex, ChatGPT-as-IDE)
> produce by default and that ALL 7 senior-engineering roles refuse. Reading this list before
> prompting an AI tool reduces the rework rate by giving you the negative cases to forbid in your
> system prompt.
>
> Each entry follows: pattern → source role(s) that catch it → which item enforces the fix →
> why the LLM produced it.

---

## 1. Training-data underrepresentation

Patterns that LLMs miss because their tutorial corpus rarely includes them. The pattern is
*correct*, just not popular enough to dominate the training set.

- **No `Idempotency-Key` header on state-changing endpoints.** Caught by architect Item 8 + backend Item 1. RFC headers like `Idempotency-Key` are underrepresented vs. plain "POST /charge" tutorials; LLMs default to "just retry the call."
- **HTTP problem details (RFC 9457) ignored in error responses.** Caught by backend Item 9. Error responses in tutorials are almost always `{ error: "message" }`; the RFC structure is rare.
- **No HMAC verification on inbound webhooks.** Caught by security Item 29 + backend Item 12. Tutorials show "/webhook receives JSON, parse, save"; signing comes up only in vendor-specific docs.
- **Cursor pagination missing — `OFFSET 50000` everywhere.** Caught by backend Item 5 + database Item 16. Tutorials use OFFSET because the math is obvious; keyset is "Senior PostgreSQL" content.
- **`Math.random()` for security tokens.** Caught by security Item 17. CSPRNG (`crypto.randomBytes`) is rare in JS tutorials; `Math.random()` is the first answer on every "random string" search.
- **No `lock_timeout` on schema migrations.** Caught by database Item 31. The GitHub 2018 outage taught the industry but the lesson is in postmortems, not in `prisma migrate` README.
- **No transactional outbox — direct emit-to-bus from a write handler.** Caught by architect Item 13 + backend Item 34. Outbox is a Garcia-Molina pattern from 1987 SAGAs paper, rare in 2024 microservices tutorials.
- **No fencing token on distributed locks.** Caught by backend Item 29. Martin Kleppmann's "How to do distributed locking" (2016) is the canonical critique but Redis SETNX tutorials don't cite it.
- **No region-aware data model — `region_id` column missing Day 1.** Caught by architect Item 19. Multi-region content in training data assumes you'll add the column "later."
- **No pinned third-party GitHub Actions (uses `@v3` or `@main`).** Caught by devops Item 51. Pin-by-SHA is post-tj-actions-2025 hygiene; pre-2025 training data uses tag pinning.

## 2. Path-of-least-resistance bias

Patterns where the LLM picks shorter / simpler code that omits a safety layer. Mechanical
preference for less scaffolding.

- **No idempotency middleware — "we'll add it later" is the LLM's default.** Caught by architect Item 8. Adding the key store + middleware is 30 lines of scaffolding the LLM omits unless explicitly asked.
- **No retry with capped exponential backoff + full jitter — `await sleep(1000); retry()`.** Caught by backend Item 4. Three lines vs. fifteen lines; the LLM picks three.
- **No timeout on outbound calls — bare `fetch(url)`.** Caught by backend Item 3. The default Node `fetch` has no timeout; AbortController boilerplate is omitted.
- **No body size limit — Express defaults are accepted.** Caught by backend Item 23. The default `1mb` is treated as adequate; per-route caps require an extra middleware line.
- **No graceful shutdown handler — process exits abruptly on SIGTERM.** Caught by backend Item 17. SIGTERM listener + drain is 25 lines of code that LLMs skip; the resulting in-flight request loss is invisible in dev.
- **No `npm ci` in CI — `npm install` is the default.** Caught by security Item 31. `npm install` is the household command; `npm ci` requires the LLM to know about lockfile reproducibility.
- **`.env` checked into the repo — `git add .` includes it.** Caught by security Item 19. `.gitignore` for `.env` is "obvious to humans"; LLMs that scaffold a project add the file before adding the ignore rule.
- **Catch-all error handler returns 200.** Caught by backend Item 30 anti-pattern. Returning 5xx requires propagation; returning 200 with `{success: false}` is one line.
- **`Math.random()` for everything — including session IDs.** Caught by security Item 17. Same code, simpler import.
- **No request-deadline propagation via AbortSignal.** Caught by backend Item 24. Threading the signal through every layer is an 80-line refactor; LLMs omit.

## 3. Outdated-pattern preference

Patterns where training data has more 2018-era code than 2024-era code, so the LLM emits a
deprecated form.

- **Session cookies missing SameSite — pre-2020 default.** Caught by security Item 3. SameSite became default in Chrome Feb 2020; pre-2020 tutorials dominate.
- **JWT in localStorage.** Caught by security Item 19 anti-pattern + Item 16. The "easy frontend auth" tutorial era is 2018; HttpOnly cookies for JWT are 2024 best practice.
- **`SHA-256(password)` to hash passwords.** Caught by security Item 1 anti-pattern + Item 1. bcrypt and SHA were "good enough" in 2014 tutorials; Argon2id is 2017+.
- **OAuth implicit flow.** Caught by security Item 2. Deprecated by OAuth 2.1 (2024); PKCE is the modern flow but tutorials lag.
- **HTTP/1.1 patterns assumed (no HTTP/2 push, no QUIC concerns).** Caught by devops Item 28. Edge TLS termination patterns from 2017 are dominant.
- **`var` and `==` in generated JS.** Caught by qa Item 1 (style enforcement). ES6 `let`/`const`/`===` is universal in 2024 but training data spans 2010-2022.
- **`render()` lifecycle methods in React.** (Out-of-scope for V1 but a pattern future Frontend role would catch.) React Hooks are 2019; class components dominate older tutorials.
- **OAuth implicit flow with `Access-Control-Allow-Origin: *` plus credentials.** Caught by security Item 22. Browsers reject this combination since 2016; tutorials still show it.

## 4. Implicit-assumption gap

Patterns where the LLM assumes the user will add the missing piece "later" or "in production."

- **No tenant_id column at table-create — "we'll multi-tenant later."** Caught by architect Item 3 + database Item 9. Multi-tenant retrofit is a rewrite; LLM treats tenant_id as a Phase-2 concern.
- **No created_at / updated_at audit columns.** Caught by database Item 3. LLM assumes user will add them when needed; never gets added.
- **No soft-delete (`deleted_at`).** Caught by database Item 4. Hard DELETE is one line; soft delete + partial indexes is a discipline.
- **No PII redaction in logs — log the whole request body.** Caught by sre Item 9 + security Item 25. LLM assumes user will redact in production; default is "log everything."
- **No rate limiting on `/login`.** Caught by security Item 4. LLM assumes user will add it later when "abuse becomes a problem."
- **No CSRF protection on cookie-authenticated endpoints.** Caught by security Item 47. LLM assumes SameSite cookie attribute (often also missing) is sufficient.
- **No bounce / complaint webhook handling on transactional email.** Caught by security Item 50. LLM ships SendGrid integration without configuring DKIM or processing bounces.
- **No read-after-write consistency token.** Caught by backend Item 40 + database Item 20. LLM assumes user will accept "eventual consistency" without disclosure to the client.
- **No backup encryption-key separation from production.** Caught by database Item 33 + devops Item 25. LLM treats "backup" as a checkbox; ransomware-survivable custody is an extra step.
- **No status page at all, or status page on the same infra as the app.** Caught by devops Item 53. LLM assumes user "knows" status pages need to be on different infra.
- **No DST-safe cron schedule — `node-cron` defaults to system timezone.** Caught by gap A9 (folded into backend Item-class). LLM uses `0 2 * * *` in local time; the "spring forward" hour disappears.
- **No HIBP compromised-password check on registration.** Caught by security Item 46. LLM assumes user will add it when "we get serious about security."

## 5. Stack-default mismatch

Patterns where the LLM applies idioms from one stack to a different stack.

- **MongoDB-style filter objects passed unsanitized — works for SQL too.** Caught by security Item 35. NoSQL injection is a different vector than SQL injection; LLM trained on Mongo defaults.
- **Express middleware patterns applied to Fastify or Hono.** Cross-cutting risk — caught by qa Item 11 (integration tests with real framework). Mocks hide the framework difference.
- **Node `process.env.X` ?? default — no startup validation.** Caught by architect Item 6 + devops Item 33. Other ecosystems (Spring, .NET) have built-in config schemas; Node tutorials don't.
- **`Date.now()` as ambient time — Java's `Clock` injection pattern not transferred.** Caught by architect Item 7 + qa Item 21. Java/Kotlin training data has `Clock.systemUTC()`; JS training data has `Date.now()`.
- **`.env` file as the only config source — appropriate for local dev, lethal in production.** Caught by security Item 20 + devops Item 24. 12-factor recommends env vars; tutorials translate to `.env` and stop there.
- **Postgres-specific patterns applied to MySQL or SQLite.** Caught by database Item 8 (ON DELETE behavior — MySQL InnoDB has subtler defaults). LLM defaults to Postgres syntax for any "SQL" prompt.
- **Kubernetes patterns assumed for non-K8s targets (Vercel, Fly, Hetzner).** Caught by devops Item 14 (probes). Liveness/readiness conventions don't translate to Vercel functions.
- **REST patterns applied to GraphQL endpoints — pagination, error envelopes diverge.** Caught by architect Item 16 + backend Item 8.

## 6. Tutorial-era preference

Patterns from outdated bootcamp / blog tutorials that the LLM still emits because the training
data has more of them.

- **Express with `body-parser` (deprecated since Express 4.16, 2017).** Caught by backend Item 23. The `express.json()` built-in is 7+ years old but `body-parser` tutorials persist.
- **`md5` / `sha1` for "fingerprinting" data integrity.** Caught by security Item 1 anti-pattern. Both broken for any cryptographic purpose; cited in 2024 LLM output regularly.
- **Sequelize / TypeORM patterns over Prisma / Drizzle.** Defaults from older tutorials; not necessarily wrong but the modern picks have better safety defaults.
- **`useEffect` without dependency array — silent infinite loops.** (Frontend-V2.) Caught by qa Item 16 component tests.
- **Mongoose schemas without strict mode.** Caught by security Item 9. `strict: false` was the 2017 default; `strict: 'throw'` is 2024 hygiene.
- **`eval()` and `new Function()` for "dynamic" logic.** Caught by security Item 11 (command injection class). Old PHP/JS tutorials normalize this.
- **`process.exit(0)` to "shut down cleanly."** Caught by backend Item 17. Skips drain, kills in-flight; tutorials use it for "exit" examples.
- **Hardcoded `TLS 1.0` or `TLS 1.1` in cipher suite configs.** Caught by security Item 15. Both deprecated since 2020; tutorials lag.

## 7. Context-loss

Patterns where the LLM forgets a requirement across multi-turn conversations or large file
generations.

- **Tenant_id added to schema in turn 3, omitted from query in turn 7.** Caught by database Item 9 + 10 (RLS catches the omission). Long conversations drop the constraint.
- **Idempotency-key middleware mounted in turn 4, new route added in turn 9 doesn't go through it.** Caught by backend Item 1 — middleware should be route-default, not opt-in.
- **CORS allowlist defined for `/api/*`, new `/v2/*` route added without it.** Caught by security Item 22.
- **Test DB factory built in turn 2, turn 8 generates inline-literal fixtures.** Caught by qa Item 9 + 20.
- **`region_id` column added in turn 5, queries written in turn 11 forget the predicate.** Caught by architect Item 19 + database Item 9.

---

## Common failure cascades

A single AI-generated SaaS scaffold typically chains multiple anti-patterns into a defect that is
expensive to retrofit. Three observed patterns, each catastrophic in its own way:

**Cascade A — "The Express tutorial scaffold."** No idempotency-key middleware (anti-pattern 1 +
2) → JWT-in-localStorage (anti-pattern 3) → auto-increment integer PKs (anti-pattern 1) → `.env`
checked into the repo (anti-pattern 2) → no tenant_id column (anti-pattern 4) → no rate limit on
`/login` (anti-pattern 4). Net result: a SaaS that ships with double-charges on retry, an XSS-to-
account-takeover chain, no path to multi-region, leaked credentials, no path to multi-tenant, and
an open `/login` for credential stuffing. Each defect requires a multi-day-to-multi-week rewrite
to fix.

**Cascade B — "The Stripe webhook integration."** No HMAC verification (anti-pattern 1) → no
idempotent processing (anti-pattern 1) → 30-second handler that returns after processing
(anti-pattern 2) → catch-all `200 OK` even on internal failure (anti-pattern 2) → no audit log of
which events were processed (anti-pattern 4). Net result: missed payments, duplicate fulfillment,
Stripe sender-side throttling, silent business-logic divergence. The fix touches every integration
point and requires reprocessing back-traffic from Stripe's event log.

**Cascade C — "The migration that took the database down."** `ALTER TABLE users ADD COLUMN
status text NOT NULL DEFAULT 'active'` (anti-pattern 4: rewrites whole table on PG <11) →
no `lock_timeout` set (anti-pattern 1) → migration runs in the deploy step instead of out-of-band
(anti-pattern 2: devops Item 19 violation) → no expand/contract pattern (anti-pattern 1) →
rollback requires reverse migration that doesn't exist (anti-pattern 4). Net result: hours of
write outage, blocked autovacuum, deadlocks across all callers, and a recovery path that requires
manual intervention by the founder. Three separate items (database 5/6/31) plus devops 19 plus
backend 18 (probes) prevent each layer of this cascade.

The cascade pattern matters more than any individual anti-pattern: each item in this list
participates in 2-5 cascades, and the cost of letting any one slip in Day 1 is multiplied by the
others that slip with it. The 7 role files exist precisely because no single role catches all
cascades — they reinforce each other in defense-in-depth.

---

<!-- ANTI-PATTERNS COMPLETE -->

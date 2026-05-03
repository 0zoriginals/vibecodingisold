---
phase: 3
type: adversarial-review
reviewed_at: 2026-05-02
reviewer: subagent (general-purpose)
roles_reviewed: 7
items_reviewed: 291
---

# Adversarial Review — vibecodingisold V1

> Review covers seven role files (architect 38, backend 37, database 39 [30 mandatory + 9 conditional/flag-and-defer], security 45, devops 48, sre 45, qa 39 = 291 items).
> The reviewer searched every role file for keywords before claiming a gap; remaining gaps survived that filter.
> The body of each role file was extensively grepped rather than fully read line-by-line. False-negative risk on existence checks is therefore concentrated in the "exists but uses different vocabulary" category — flagged where suspected.

---

## Section A: Missing Mandatory Items (gaps)

### Gap A1 — ReDoS / catastrophic-regex protection

**Suggested role file:** backend.md (with cross-ref from security.md)
**Why it should be Mandatory:** The Cloudflare global outage of 2 July 2019 (~30 minutes worldwide) was caused by a single deployed WAF regex with super-linear backtracking that pegged 100% CPU on every edge. Cloudflare published a detailed postmortem committing to per-rule CPU budgets and an alternate regex engine (RE2) for any user-controlled pattern. The same class wiped out StackOverflow's homepage in 2016 (35 minutes) — also a single regex eating CPU on the request path. AI-generated code routinely emits `String.prototype.match` against user input with patterns containing nested quantifiers (`(a+)+b`, `^(\w+\s?)*$`), all classic exponential-time inputs. The default Node `RegExp` engine is backtracking and unbounded.
**Evidence:** Cloudflare blog "Details of the Cloudflare outage on July 2, 2019" — `https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/`; StackOverflow incident postmortem 20 July 2016 — `https://stackstatus.tumblr.com/post/147710624694/outage-postmortem-july-20-2016`.
**Why it's not redundant with existing items:** A grep for `regex|backtrack|ReDoS|catastrophic` across all 7 role files returned zero hits. Backend Item 23 (body size limits), Item 27 (slow-client limits), and Item 11 (rate limiting) bound external pressure but not internal CPU per request. Item 24 (request deadlines via AbortSignal) does not interrupt synchronous regex execution in V8.
**Recommended item field-1 (What exactly):** Any regex applied to untrusted input must use a linear-time engine (`re2` npm package, `node-re2`) OR the regex must be linted by `eslint-plugin-redos` / `eslint-plugin-regexp` and additionally bounded with a per-request CPU/wall-clock budget. Forbid patterns containing nested quantifiers (`(x+)+`, `(x*)*`, `(x|x)*`) on any code path that touches user input. Treat user-supplied regex (search, filter, rule definitions) as the highest tier — they MUST be compiled with RE2.
**Suggested category:** Mandatory
**Suggested trigger (if Conditional):** n/a

---

### Gap A2 — Feature flag / kill switch as a deploy-and-incident control

**Suggested role file:** architect.md (kill-switch facet) and devops.md (rollout facet)
**Why it should be Mandatory:** Knight Capital's 1 August 2012 incident lost $440M in 45 minutes because a partial deploy left an old feature flag (`Power Peg`) reachable on one of eight servers, with no kill switch to disable runaway order routing. SEC release 34-70694 documents the failure of staged rollout + the absence of a single-action runtime disable. Modern equivalent: every "rollout went sideways" postmortem since (GitHub bad deploy disabling pull requests; Robinhood March 2020) had to wait for a redeploy because no flag existed to disable the bad path. AI tools generate `if (process.env.NEW_FEATURE)` patterns that require a redeploy to flip — not a runtime kill switch.
**Evidence:** SEC Release 34-70694 (Knight Capital settlement, 16 Oct 2013) — `https://www.sec.gov/litigation/admin/2013/34-70694.pdf`; Henrico Dolfing's mainstream writeup citing same — `https://www.henricodolfing.com/2019/06/project-failure-case-study-knight-capital.html`.
**Why it's not redundant with existing items:** Architect Item 29 ("Configuration tier: env vs feature flags vs code") names runtime feature flags as one of three tiers, but it is framed as a *configuration discipline* item (where do values live) rather than as a *kill-switch / staged rollout* commitment with explicit incident-response semantics. There is no item that mandates: (a) every irreversible / high-blast-radius code path is gated behind a runtime-flippable flag, (b) the flag system supports per-percentage and per-tenant ramping, (c) the flag dashboard is reachable in <60s during an incident. SRE Item 22 (incident command) and DevOps Items 17/18/39 (rolling deploy, rollback, canary) cover deploy-side recovery but not the *application-side disable* that Knight needed.
**Recommended item field-1 (What exactly):** Every state-changing user-visible feature ships behind a runtime flag with three required affordances: (1) % rollout (0/1/5/25/100), (2) tenant allowlist override, (3) instant 0% kill from a UI without a deploy. Flags expire automatically; an open flag older than 90 days is a CI failure (use `OpenFeature` semantics with `expires_at`). Kill switches MUST be tested in staging at least quarterly — a flag that has never been flipped in anger is not a kill switch.
**Suggested category:** Mandatory (kill-switch + rollout discipline). Architect Item 29 should be cross-referenced.
**Suggested trigger (if Conditional):** n/a

---

### Gap A3 — Prompt injection / LLM input/output handling

**Suggested role file:** security.md (with cross-ref from backend.md)
**Why it should be Mandatory:** This V1 explicitly targets AI-assisted SaaS, yet the security file has zero items on prompt injection, indirect prompt injection (data exfiltration via embedded instructions in user-uploaded content), or LLM output handling. OWASP LLM Top 10 (2025) puts LLM01 Prompt Injection and LLM02 Sensitive Information Disclosure at the top. Real exploitation: Bing Chat sidebar 2023 (indirect injection via webpage content), Notion AI 2024 prompt-injection PoCs, ChatGPT plugin chained-injection. AI-generated code that calls an LLM almost always concatenates `system_prompt + user_input` directly with no separator policy and no output sanitization before downstream use (e.g., feeding LLM JSON output back into a database without schema validation).
**Evidence:** OWASP Top 10 for LLM Applications v2025 — `https://genai.owasp.org/llmrisk/llm01-prompt-injection/`; Simon Willison's ongoing prompt-injection writeups — `https://simonwillison.net/series/prompt-injection/`; NIST AI RMF Profile + AI 600-1 (Generative AI Profile, July 2024).
**Why it's not redundant with existing items:** No grep hits for `prompt injection|LLM|RAG` in any role file. Backend Item 3 (timeouts), Item 23 (body limits), Item 19 (per-vendor adapter) cover transport-level concerns for any vendor (including OpenAI/Anthropic) but say nothing about *content* sanitation. Security Item 9 (Zod schema validation) handles structured payloads but not free-text concatenation into a prompt.
**Recommended item field-1 (What exactly):** Any LLM call must (1) separate system instructions from user content using vendor-specific message-role boundaries (never string-concatenated system+user); (2) strip or escape known injection markers in retrieved context (RAG documents, tool outputs) — minimum: `</system>`, `<|im_start|>`, role-impersonation strings; (3) treat LLM output as untrusted user input — Zod-validate before any DB write or downstream tool call; (4) constrain tool-use scopes — an LLM cannot call a tool that the underlying user could not call directly (authorization context propagation); (5) log full prompt+response for 30 days for incident forensics, with PII redaction.
**Suggested category:** Conditional
**Suggested trigger (if Conditional):** When the application makes calls to any LLM (OpenAI, Anthropic, Google, on-prem) on a user-facing path, OR when any user-supplied content (uploads, profile fields, doc imports) is later fed into an LLM context.

---

### Gap A4 — CSRF protection for cookie-authenticated endpoints

**Suggested role file:** security.md
**Why it should be Mandatory:** CSRF remains exploitable any time a session cookie authorizes a state change without a separate proof-of-intent. Modern SameSite=Lax (default in Chrome since Feb 2020) blocks cross-site POST with cookies but does not block top-level GET-state-changing endpoints, does not block subdomain attacks, and does not protect endpoints that allow `Content-Type: text/plain` or form submissions. Spring CSRF research 2023 and assorted CTF writeups still feature the pattern. The NVD has 100+ recent CVEs tagged CWE-352 in 2024 alone.
**Evidence:** OWASP Cross-Site Request Forgery Prevention Cheat Sheet — `https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html`; MDN SameSite cookies — `https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie/SameSite`.
**Why it's not redundant with existing items:** Security Item 3 sets cookie attributes including SameSite — but the cheat sheet is explicit that SameSite is "defense in depth, not a CSRF defense" because it can be bypassed via subdomain, top-level GET, link-prefetching, and CORS-credential mode misconfigurations. Backend Item 25 enforces JSON Content-Type, which is *one* CSRF defense for pure JSON APIs — but it is buried as an aside ("CSRF defenses depend on rejecting non-JSON Content-Types"). There is no standalone item naming CSRF, no double-submit cookie / synchronizer-token pattern, and no test for state-changing GETs.
**Recommended item field-1 (What exactly):** For any cookie-authenticated app: (a) all state changes use POST/PUT/PATCH/DELETE — never GET; (b) one of the two patterns is enforced by middleware: synchronizer token (server-side) OR signed double-submit cookie; (c) Origin / Referer header check rejects requests where Origin ≠ allowlist (defense in depth alongside SameSite=Strict on the auth cookie); (d) JSON-only APIs explicitly reject `Content-Type: application/x-www-form-urlencoded` and `text/plain`. Provide a cypress/playwright test: a malicious origin must not be able to mutate state via image-tag, form-post, or fetch.
**Suggested category:** Conditional
**Suggested trigger (if Conditional):** When the application uses any browser cookie (session or otherwise) to authorize state-changing requests. (Pure Bearer-token APIs without cookies are exempt.)
**Recommended item field-9 (Estimated retrofit time):** 2-4 days; "rewrite required" if endpoints currently allow GET-state changes.

---

### Gap A5 — Compromised-password / pwned-password check on registration and reset

**Suggested role file:** security.md
**Why it should be Mandatory:** NIST 800-63B §5.1.1.2 (current revision 4 draft) requires verifiers to compare prospective passwords against a list of known-compromised values. Without this, every ~70% of users who reuse passwords and were in any prior breach (Have I Been Pwned indexes 12B+ unique credentials) come pre-compromised on Day 1. Snowflake 2024 incidents (Item 4 mentions MFA but not the underlying credential-stuffing precursor) and the 2024 Twilio Authy breach both pivoted via pre-compromised credentials. AI-generated registration flows uniformly omit this check.
**Evidence:** NIST 800-63B-4 (draft 2025) §5.1.1.2 "memorized secret verifiers" — `https://pages.nist.gov/800-63-4/sp800-63b.html`; Have I Been Pwned k-Anonymity API — `https://haveibeenpwned.com/API/v3#PwnedPasswords`.
**Why it's not redundant with existing items:** Security Item 1 (Argon2id) handles at-rest hashing only. Item 4 (login rate limiting) reduces brute-force success but does not stop an attacker who has the cleartext from a prior breach. Item 34 (MFA support) is the second factor — but NIST 800-63B mandates the compromised-check on the *first* factor (the password) in addition to MFA. No grep hits for HIBP, breached, compromised-password, pwned.
**Recommended item field-1 (What exactly):** On `/register` and `/reset-password`, compute SHA-1 of the proposed password, take the first 5 hex chars, query the HIBP Pwned Passwords k-anonymity API (`https://api.pwnedpasswords.com/range/<5chars>`); if the suffix is in the response with count >0, reject with a non-revealing message ("This password has appeared in known breaches; please choose a different one"). Cache the API response for 24h, with a graceful-degradation fallback that warns rather than blocks if the API is unreachable. Optionally self-host the password set (offline downloadable from HIBP, ~16GB).
**Suggested category:** Mandatory
**Suggested trigger (if Conditional):** n/a

---

### Gap A6 — HTTP request smuggling and host-header / cache-key hardening

**Suggested role file:** security.md (with reverse-proxy facet to devops.md)
**Why it should be Mandatory:** James Kettle's 2019 BlackHat research re-opened HTTP request smuggling and it has only intensified — Atlassian, Salesforce, Shopify, GitHub all paid bounties on HRS variants 2020-2024. Web-cache poisoning via Host-header injection took down Drupal sites and gave attackers admin-impersonation cookies on multiple SaaS in 2022. The class is not "exotic": any setup with a CDN/edge proxy in front of a Node origin (i.e. every project this guide will produce) is in scope.
**Evidence:** PortSwigger research "HTTP Desync Attacks: Request Smuggling Reborn" (2019) — `https://portswigger.net/research/http-desync-attacks-request-smuggling-reborn`; "Web Cache Deception" (Omer Gil, 2017) — `https://omergil.blogspot.com/2017/02/web-cache-deception-attack.html`.
**Why it's not redundant with existing items:** Security has TLS, HSTS, security headers, CORS — but nothing about Transfer-Encoding/Content-Length disagreement, malformed chunk handling, Host-header validation against allowlist, or cache-key normalization. Backend Item 25 enforces Content-Type but not the smuggling vector. DevOps Item 28 covers TLS termination but not request-line normalization.
**Recommended item field-1 (What exactly):** (1) The origin server rejects ambiguous framing: any request with both `Transfer-Encoding` and `Content-Length` returns 400; any TE with non-`chunked` value returns 400. (2) Host header is validated server-side against a static allowlist; mismatch returns 421 Misdirected. (3) Edge cache key includes `Host` and any path-segment that would otherwise enable cache-key confusion (`/api/users/123/../admin` normalized before hashing). (4) The proxy and origin run the same HTTP parser version (or both are tested against the smuggling test corpus from `smuggler.py`).
**Suggested category:** Mandatory (any production app)
**Suggested trigger (if Conditional):** n/a

---

### Gap A7 — SSRF via cloud-metadata + URL-shortener / redirect handling

**Suggested role file:** security.md (extend Item 12 to cover the redirect class explicitly, OR add as a separate item)
**Why it should be Mandatory:** Item 12 (SSRF) covers IMDSv2 and private-IP allowlist, which is necessary but not sufficient. Capital One 2019 (~$190M settlement, 100M records) was SSRF → IMDS → privileged role even though IMDSv1 was the only direct cause; the SSRF entry vector itself was a misconfigured WAF + URL-fetcher that *followed redirects without re-checking*. Modern SSRF chains: attacker submits `https://benign.example.com/r?u=http://169.254.169.254/`, the fetch library follows the 302 transparently, and the private-IP check never re-runs on the redirect target.
**Evidence:** Capital One indictment (DOJ filing, 29 Jul 2019) — `https://www.justice.gov/usao-wdwa/press-release/file/1188626/download`; HackerOne SSRF Disclosure database; OWASP SSRF Cheat Sheet — `https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html`.
**Why it's not redundant with existing items:** Item 12 (verified) blocks private IPs at the initial DNS resolution but does not (in the snippet I reviewed) hook the *redirect* event to re-resolve. The minimum implementation in the role file ought to set `maxRedirects: 0` (or a custom redirect handler that re-validates), and explicitly disable cookie-jar-on-redirect.
**Recommended item field-1 (What exactly):** Either (a) extend Item 12's minimum implementation: `maxRedirects: 0` plus an explicit redirect handler that re-runs the full validation (DNS resolution + private-IP block + scheme allowlist) on each Location header, OR (b) add a sibling item "SSRF on redirect" that the original Item 12 cross-references.
**Suggested category:** Mandatory (extend Item 12)
**Suggested trigger (if Conditional):** n/a

---

### Gap A8 — Tenant-scoped cache key discipline

**Suggested role file:** backend.md (with cross-ref from architect Item 18)
**Why it should be Mandatory:** Salesforce 2023, Notion 2022 (status-page incident), and at least one Atlassian incident in the past 24 months traced to *cache key omitting tenant_id* — one tenant's response served to another. Architect Item 18 mentions caching at the repository boundary with TTL/invalidation but does not prescribe `tenant_id`/`user_id` inclusion in the cache key as a hard rule. AI tools generate `cacheKey = ${userId}:${productId}` by default and skip `tenant_id` because the request handler already scoped the query — but the cache layer is *outside* the query scope.
**Evidence:** Notion status — November 2022 cache poisoning incident (referenced in their Engineering blog); generic pattern documented at AWS Builders Library "Caching challenges and strategies" — `https://aws.amazon.com/builders-library/caching-challenges-and-strategies/`.
**Why it's not redundant with existing items:** Architect Item 18 covers TTL+invalidation but not key-composition policy. Backend Item 33 (Cache-Control + ETag) refers to "include the tenant/user in the cache key" but only in passing under a conditional ("for `Cache-Control: private`"). Database Items 9-10 enforce tenant_id at the DB layer but the cache layer is upstream.
**Recommended item field-1 (What exactly):** Every cache key for a tenant-scoped resource includes `tenant_id` (or `user_id` for per-user) as the first segment. A cache-key linter (or a `CacheKey` builder type with required `tenantId` field) rejects keys missing the tenant scope. Negative test: with cache populated for tenant A, request the same resource as tenant B — must result in cache miss + new entry, never tenant-A's payload.
**Suggested category:** Mandatory (when a cache layer exists)
**Suggested trigger (if Conditional):** When any caching is in place (CDN, Redis, in-memory) for tenant-scoped data.

---

### Gap A9 — Background job time-zone / DST / cron-frequency safety

**Suggested role file:** backend.md (with cross-ref from architect Item 30 saga and qa Item 21 clock injection)
**Why it should be Mandatory:** DST transitions cause "double-fire" or "skipped-fire" of cron jobs scheduled in local time; PayPal 2018, Slack 2020 (status page note) and assorted billing systems have outages traced to "the 2:30 AM job that never ran on the day clocks moved" or "ran twice on the rollback day". AI-generated schedulers default to local-time crons (`node-cron`'s default timezone is system) and to `setInterval` for daily jobs, which drifts after process restart.
**Evidence:** Falsehoods Programmers Believe About Time (Henne) — anchored at IETF tzdata; Stripe Engineering "Recurring billing reliability" patterns. AWS EventBridge Scheduler docs explicitly enumerate the DST hazard — `https://docs.aws.amazon.com/scheduler/latest/UserGuide/managing-schedule-recurring.html`.
**Why it's not redundant with existing items:** Database Item 2 (TIMESTAMPTZ) handles storage but not scheduling. Architect Item 26 (job queue) and Item 30 (saga) cover durability but not the cron-frequency-with-DST hazard. QA Item 21 (clock injection) covers tests, not the production scheduler config.
**Recommended item field-1 (What exactly):** All recurring jobs are configured with an explicit IANA timezone (default: `UTC`); any human-facing schedule that must be in a local zone uses the named zone (`America/New_York`) and the scheduler library is verified to respect tzdb DST transitions. Idempotency-on-day-key (`tenant_id|jobName|YYYY-MM-DD`) prevents double-fire; cron expressions that fall in the "spring forward" gap (e.g., 2:30 AM in US/Eastern) are linted and rejected.
**Suggested category:** Mandatory (when any recurring job exists)

---

### Gap A10 — Migration safety for large-table operations and locking timeouts

**Suggested role file:** database.md (extend Item 6 OR new item)
**Why it should be Mandatory:** GitHub October 2018 outage (24h+) was preceded by a network partition, but the *recovery* was extended by exactly the issue Item 6 partially addresses: ALTERs on large tables took out the database. GitLab 2017 incident itself (cited in qa.md) was different. The widespread variant — `ALTER TABLE t ADD COLUMN c text NOT NULL DEFAULT 'x'` rewriting the whole table on PG <11 — gets generated by AI tools constantly. Item 6 lists "forbidden patterns" but lacks an enforcement mechanism (`lock_timeout` + `statement_timeout` set to short values for migrations) and does not address the "long migration on a hot table blocks all writes" recovery path.
**Evidence:** GitHub Engineering "October 21 post-incident analysis" — `https://github.blog/2018-10-30-oct21-post-incident-analysis/`; PG docs `lock_timeout` / `statement_timeout`; Square Engineering "Safe and unsafe operations for high-volume Postgres".
**Why it's not redundant with existing items:** Item 6 lists what is forbidden but not the operational guard rail (`SET lock_timeout = '5s';` at the start of every migration so that a blocked DDL fails fast instead of starving the whole DB). Item 13 sets statement timeouts at the application connection level — the migration tool runs out-of-band and typically inherits the database default (no timeout).
**Recommended item field-1 (What exactly):** Every migration runner script begins with `SET lock_timeout = '5s'; SET statement_timeout = '5min';` (per-step). Migrations that genuinely need longer (PRO TIP: most don't, they need the *operation* to take longer but to acquire the lock fast) are explicitly annotated and reviewed. CI lint rule rejects raw `ALTER TABLE` without a corresponding pattern from Item 6's table.
**Suggested category:** Mandatory (extend Item 6)

---

### Gap A11 — Read-after-write consistency token / read-your-writes

**Suggested role file:** database.md (extend Item 20) and architect.md
**Why it should be Mandatory:** Item 20 (Read replicas with lag-aware routing) introduces the problem but the recommended pattern in industry is the *write-token* (also called "lsn pin" / "consistency token"): the writer returns the WAL LSN it wrote at; the next read either targets the primary or waits for the chosen replica to catch up to that LSN. This is the pattern used by Stripe (operations API), Linear (sync engine), and Discord. Without it, "user just saved a comment, refresh, comment is missing" is week-1 behavior.
**Evidence:** PostgreSQL docs `pg_current_wal_lsn` + `pg_last_wal_replay_lsn`; Stripe Engineering "Online migrations at scale" — `https://stripe.com/blog/online-migrations`; Linear sync engine talk (Tuomas Artman 2023).
**Why it's not redundant with existing items:** Item 20 mentions "read-after-write sentinels" in its name and partially addresses it, but the V1 review should verify the minimum implementation actually shows the LSN-token pattern, not just sticky-routing-to-primary-for-N-seconds (a weaker variant). If absent, this is a fill-in.
**Recommended item field-1 (What exactly):** API responses that mutate state include a `x-consistency-token` header (encoded LSN). Subsequent reads from the same client send the token; the read-router either dispatches to the primary or to a replica that has replayed past that LSN. SDK clients propagate the token automatically across HTTP calls.
**Suggested category:** Mandatory (verify Item 20 covers this; if not, add)

---

### Gap A12 — Email deliverability hardening (SPF/DKIM/DMARC + bounce handling)

**Suggested role file:** devops.md or architect.md (under Item 25 "Notifier" port)
**Why it should be Mandatory:** Google and Yahoo Feb 2024 sender requirements made DMARC alignment effectively mandatory for any sender ≥5k/day to Gmail/Yahoo. Without DMARC, transactional email (signup verification, password reset, billing) lands in spam — silently breaking the password-reset flow. AI-generated code defaults to `nodemailer` with a Gmail SMTP and never configures DKIM signing, SPF alignment, or bounce-webhook handling.
**Evidence:** Google "Email sender guidelines (Feb 2024)" — `https://support.google.com/mail/answer/81126`; Yahoo Sender Best Practices — `https://senders.yahooinc.com/best-practices/`; M3AAWG sender guidelines.
**Why it's not redundant with existing items:** Architect Item 25 names a `Notifier` port for email/SMS/push but says nothing about DMARC alignment. DevOps Item 29 covers domain hardening (registrar-lock) but not sending-domain DKIM. Security Item 27 (audit log) covers events, not delivery.
**Recommended item field-1 (What exactly):** SPF + DKIM (2048-bit) + DMARC `p=reject` (or `quarantine` during a 30-day ramp) configured on the sending domain; bounce/complaint webhooks from the ESP are processed and a `bounced_at` column is enforced in the `users` or `email_addresses` table, suppressing further sends. Use a dedicated subdomain for transactional (`mail.acme.com`) so a marketing reputation collapse doesn't take down password resets.
**Suggested category:** Mandatory (any project that sends transactional email — i.e. essentially all)

---

### Gap A13 — Postgres autovacuum / wraparound monitoring

**Suggested role file:** sre.md or database.md
**Why it should be Mandatory:** Sentry 2015, Mailchimp 2019, and several reported Heroku Postgres incidents traced to transaction-ID wraparound or "dead-tuple bloat eats all IO". Database Item C5 names autovacuum tuning as Conditional (when bloat persists) — but the *monitoring* (alert when `age(datfrozenxid) > 1.5B`) should be Mandatory regardless of whether tuning is needed. Item 17 (pg_stat_statements) is for queries, not vacuum.
**Evidence:** Sentry Engineering "Transaction ID Wraparound: A Walk Through" — `https://blog.sentry.io/transaction-id-wraparound-in-postgres/`; PostgreSQL docs "Routine Vacuuming".
**Why it's not redundant with existing items:** Item C5 is opt-in. SRE Item 11 (USE metrics) talks about saturation generally but not the PG-specific wraparound metric. SRE Item 14 (business metrics + anomaly detection) is application-level, not DB-internals.
**Recommended item field-1 (What exactly):** Two Prometheus-style alerts on the primary: (1) `pg_database_xact_commit_age_seconds` over 1.5B XIDs (warn) / 1.9B (page); (2) per-table `pg_stat_user_tables.n_dead_tup / n_live_tup > 0.2`. Dashboard panel showing per-table dead-tuple ratio. Logged when autovacuum is canceled or skipped.
**Suggested category:** Mandatory (any production Postgres)

---

### Gap A14 — Backup encryption-key separation from backup storage

**Suggested role file:** devops.md (extend Item 25)
**Why it should be Mandatory:** GitLab 2017's recovery problem (cited in qa.md) was that backups *were* taken but were not verified to be restorable. The companion problem — backups encrypted with a key managed in the same blast radius as the cluster — bit Code Spaces 2014 (they were ransomware'd via the same AWS console that owned the backups; company shut down the same week). DevOps Item 25 says "encrypted backups" but does not require the encryption-key custody to be in a separate account / separate IAM role / separate region from the running database.
**Evidence:** Code Spaces 2014 shutdown notice (archived) — `http://web.archive.org/web/20140618030820/http://www.codespaces.com/`; AWS Backup vault-lock docs — `https://docs.aws.amazon.com/aws-backup/latest/devguide/vault-lock.html`.
**Why it's not redundant with existing items:** Item 25 (encrypted backups) and Item 43 (off-cloud backup copy) are both close. The missing piece is *immutability + key separation*: a backup that the production cluster's IAM principal can delete is not a ransomware-survivable backup. Vault-lock / S3 Object Lock with COMPLIANCE retention is the implementation.
**Recommended item field-1 (What exactly):** Backups land in an S3 bucket / equivalent in a *separate* AWS account ("backup account") owned by a different IAM principal than the production cluster. The bucket has Object Lock with COMPLIANCE-mode retention (cannot be deleted even by root). Encryption KMS key is a separate CMK in the backup account, not the production CMK. Tested quarterly by attempting to delete a backup with the production role — must fail.
**Suggested category:** Mandatory (extend Item 25 or add as Item 25b)

---

### Gap A15 — Database connection-string / DSN not in env files at rest

**Suggested role file:** security.md or devops.md
**Why it should be Mandatory:** Toyota 2023 (300k credentials leaked because a misconfigured Cloud setting exposed DB connection strings); MongoDB Atlas 2024 ("connection string in client-side bundle" CVE class). DevOps Item 24 says "no secrets in env files in repo, or CI logs" — covers the repo path. Missing: the *image* path. A DSN baked into a Docker image as `ENV DATABASE_URL=postgres://...` (very common AI-generated pattern) is in the image registry, in `docker history`, in build logs.
**Evidence:** Toyota disclosure (Asahi Shimbun, 12 May 2023); MongoDB Atlas "How to Avoid Hardcoded Connection Strings" — `https://www.mongodb.com/blog/`.
**Why it's not redundant with existing items:** DevOps Item 24 covers repo + CI logs; Item 33 covers env validation at startup. Neither explicitly forbids `ENV` in Dockerfile or `--build-arg` for secrets. Security Item 19 covers gitleaks, Item 20 covers runtime secret manager — but not the image-baking case.
**Recommended item field-1 (What exactly):** Dockerfile `ENV` and `ARG` directives MUST NOT contain values matching DSN/secret patterns (regex enforced in CI). Use multi-stage with a non-secret build image and inject secrets only at container start (entrypoint reads from secret manager). Hadolint rule + a CI grep over the final image's `docker history` rejects any layer that contains a DSN.
**Suggested category:** Mandatory (extend Item 24 or add)

---

### Gap A16 — Frontend bundle integrity (SRI) and third-party JS supply chain

**Suggested role file:** security.md
**Why it should be Mandatory:** British Airways 2018 Magecart (mentioned briefly in security Item 13's "Why mandatory" but not actually addressed by the item) and Polyfill.io supply-chain incident June 2024 (200k+ sites compromised when the domain was sold to a malicious operator) both succeeded because the host site loaded third-party JS without Subresource Integrity hashes. SRI on `<script>` and `<link>` tags is a one-line CSP-adjacent defense that no AI tool generates by default.
**Evidence:** Polyfill.io supply-chain incident — `https://sansec.io/research/polyfill-supply-chain-attack`; W3C SRI specification — `https://www.w3.org/TR/SRI/`; British Airways ICO penalty — `https://ico.org.uk/about-the-ico/media-centre/news-and-blogs/2020/10/ico-fines-british-airways-20m-for-data-breach-affecting-more-than-400-000-customers/`.
**Why it's not redundant with existing items:** Security Item 21 covers Helmet headers (CSP, COOP, COEP). Item 13 covers XSS-output-encoding + CSP for first-party JS. Neither covers third-party script integrity.
**Recommended item field-1 (What exactly):** All `<script src="https://3p...">` and `<link rel="stylesheet" href="https://3p...">` tags include `integrity="sha384-..."` and `crossorigin="anonymous"`. CSP `require-sri-for script style` (where supported). CI lint over rendered HTML / Vite bundle output rejects external script tags missing `integrity`. Self-host risky polyfills and SDKs.
**Suggested category:** Mandatory (any web frontend)

---

### Gap A17 — Production database access break-glass + JIT credentials

**Suggested role file:** security.md or devops.md
**Why it should be Mandatory:** Most "engineer accidentally drops prod table" postmortems (GitLab 2017 was the canonical case — `rm -rf` on the wrong host, but the underlying enabler was permanent SSH access to db1.cluster) trace to standing prod-DB credentials on engineer laptops. AWS Builders Library and the Google SRE Book argue for break-glass: zero standing access, JIT elevation through an audited workflow, automatic revocation. AI-generated runbooks tell you to "ssh into prod and run psql".
**Evidence:** GitLab postmortem 2017 (cited in role files) — `https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/`; AWS "How to perform break-glass on AWS" — `https://docs.aws.amazon.com/whitepapers/latest/aws-security-incident-response-guide/`; Teleport / StrongDM / AWS Session Manager docs.
**Why it's not redundant with existing items:** No role file mandates zero standing prod-DB access. Security Items 5/7 cover request-level authorization (production runtime), not human access to the DB host. DevOps Item 27 covers private subnets but engineers can still bastion in.
**Recommended item field-1 (What exactly):** No engineer holds permanent credentials to the prod database. Production access is via JIT system (AWS SSM Session Manager, Teleport, StrongDM) that issues a 1-hour credential after an approval workflow (Slack `/access prod-db reason="<text>"` + named approver). Every session is logged with `pg_stat_statements` + audit hook + recorded session video. Direct DB host access is via a bastion that requires MFA + has session recording.
**Suggested category:** Conditional
**Suggested trigger (if Conditional):** When the production database holds PII of any user OR when the team has 3+ engineers OR when SOC 2 / ISO 27001 is on the roadmap.

---

### Gap A18 — Pinned third-party GitHub Actions and reusable-workflow versions

**Suggested role file:** devops.md
**Why it should be Mandatory:** tj-actions/changed-files supply-chain compromise (March 2025): a maintainer's PAT was abused to retag every release to a malicious commit, and any repo using `@v44` (mutable tag) executed the malicious payload, exfiltrating secrets. ~23k repos hit. The defense was already known: pin Actions by full commit SHA (`@a8c7b6...`), not by tag. AI-generated workflows always use `@v3` / `@main`.
**Evidence:** StepSecurity "Harden Runner — tj-actions/changed-files compromise" March 2025; GitHub security advisory GHSA-mrrh-fwg8-r2c3; CISA alert AA25-077A.
**Why it's not redundant with existing items:** Item 31 (Renovate / Dependabot) covers npm/pip dependencies, not Actions. Item 32 (SBOM) lists what's in the artefact, not what runs in CI. Item 7 (OIDC) reduces blast radius on CI cloud creds but does not stop secret exfil from build-time env (npm tokens, GHCR PATs).
**Recommended item field-1 (What exactly):** Every `uses:` in `.github/workflows/*.yml` is pinned to a 40-char commit SHA. Renovate is configured with `pinDigests: true` for actions. CI lint rule (e.g. `actionlint` + custom regex) rejects any `uses: org/repo@v` tag. Whitelist: only Actions from a vetted set (`actions/*`, `docker/*`, ≤10 third-party allowlisted with a maintainer-trust review).
**Suggested category:** Mandatory

---

### Gap A19 — Test data PII/secret leakage prevention

**Suggested role file:** qa.md (extend Item 29 anonymization)
**Why it should be Mandatory:** Item 29 covers the anonymization pipeline before prod data enters non-prod. Companion gap: AI-generated unit tests routinely seed *real-looking but fake* PII (`email: 'john.doe@gmail.com'`, real phone numbers, real domain names) which then end up in CI logs, screenshots, error messages — and over time some are accidentally real (developer copy-paste). Stripe internal guidance and Twilio's PII-in-test-data postmortems flag this. The discipline is to use reserved-for-test ranges: emails at `@example.com` (RFC 2606), phones in 555-01xx (NANP), credit cards in Stripe test ranges (`4242-...`).
**Evidence:** RFC 2606 (reserved domains) — `https://www.rfc-editor.org/rfc/rfc2606.html`; NANP 555-line reservation; Stripe test card numbers — `https://docs.stripe.com/testing#cards`.
**Why it's not redundant with existing items:** Item 9 (test data builders/factories) and Item 29 (anonymization) are adjacent. The missing layer is the lint/test-fixture review that *requires* faker.js seeded values OR RFC-2606 domains, and rejects any literal that matches a "real-PII heuristic" (Luhn-passing card, valid TLD email).
**Recommended item field-1 (What exactly):** ESLint rule (custom or `eslint-plugin-security`) flags string literals in test files matching: card numbers passing Luhn that aren't in Stripe test set; emails not at `*.example.{com,org,net}` or `*.test`; phone numbers not in 555-0100..0199. Faker is the default for synthetic; explicit fixtures use the reserved ranges.
**Suggested category:** Mandatory (extend Item 9 or 29)

---

### Gap A20 — Domain-name expiration and registrar-account ownership

**Suggested role file:** devops.md (extend Item 29)
**Why it should be Mandatory:** Item 29 covers registrar-lock + MFA + low TTL. It does not address the operational hazard: domain expiration. Marketo June 2017 (a multi-day P0 because the domain expired and DNS-over-IP was insufficient); Foursquare 2010; HBO Max 2020 (`hbomax.com` lapsed briefly). For a small AI-coded SaaS, the founder's personal credit card on the registrar is a single-fault domain in the literal sense.
**Evidence:** "Domain Expiry: A Cautionary Tale" — multiple postmortems compiled at HighScalability.com; ICANN registrar requirements.
**Why it's not redundant with existing items:** Item 29 = lock + MFA. Missing: auto-renew with a backup payment method, expiration alerting (60/30/7 days), and registrar-account 2-person rule (not a single founder email).
**Recommended item field-1 (What exactly):** Auto-renew enabled with two billing methods. Calendar alert at T-60d / T-30d / T-7d / T-1d to a shared inbox AND a Slack channel — not a single person. Registrar account uses a role email (`domains@acme.com`) with two human delegates, MFA, and recovery codes stored in the password manager + offline.
**Suggested category:** Mandatory (extend Item 29)

---

### Gap A21 — Outage / status-page external dependency (no self-hosted single-DC status page)

**Suggested role file:** sre.md (extend Item 23)
**Why it should be Mandatory:** Item 23 covers status-page automation tied to alert state. The classic anti-pattern, however, is the status page hosted on the same infrastructure that just went down: AWS us-east-1 outages 2017, 2021, 2023 each took down customer status pages running on AWS us-east-1. Recommendation is to host the status page on a different provider and a different region, or use a SaaS status page (Statuspage.io / Better Stack / Instatus) that is provider-isolated.
**Evidence:** AWS us-east-1 multi-incident history; "Don't host your status page on the thing that breaks" — recurring SRE advice.
**Why it's not redundant with existing items:** Item 23 establishes status-page-must-exist + automation; it does not establish provider-isolation.
**Recommended item field-1 (What exactly):** Status page is hosted on a different provider than the primary application stack (e.g., app on AWS → status on Cloudflare Pages or Statuspage.io). DNS for the status subdomain has a different nameserver provider than the apex (defense for registrar-side outages too). Page is reachable when the primary is fully down — verified during DR drill.
**Suggested category:** Mandatory (extend Item 23)

---

## Section B: Cross-Role Conflicts

### Conflict B1 — RLS as the tenant-isolation primary control

**Role A:** architect.md Item 3 — "Multi-tenant model decided Day 1 (default: shared schema with `tenant_id` + Postgres RLS)"
**Role B:** database.md Item 10 — "Postgres Row-Level Security (RLS) Policies for Tenant Isolation"
**Role C:** security.md Item 8 — "Multi-tenant isolation enforced server-side (RLS or scoped query helper)"
**Nature of conflict:** Not contradictory but the *level of mandate* differs. Architect/Database treat RLS as the default primary; Security gives an alternative ("RLS or scoped query helper"). Without alignment, a project could implement only the application-layer scoped helper, miss the DB-side defense in depth, and still pass each role's checklist.
**Recommended resolution:** Synthesis should fold security.md Item 8 into "RLS *and* scoped query helper" (defense in depth) when default profile is shared-schema-Postgres. Make the "scoped query helper only" path explicitly a Conditional with trigger "non-Postgres datastore". Cross-reference all three items.

---

### Conflict B2 — Idempotency-Key ownership: backend vs architect

**Role A:** architect.md Item 8 — "Idempotency as an architectural commitment: every state-changing API accepts an `Idempotency-Key`"
**Role B:** backend.md Item 1 — "Idempotency-Key header on every state-changing route"
**Nature of conflict:** Same item content at two levels. Either redundant (architect should be the principle, backend the implementation) or risk of drift if recommended TTLs / storage backends diverge.
**Recommended resolution:** Architect = the *commitment* + the data shape (key, TTL, body-hash). Backend = the *implementation* (middleware, store interface). Cross-reference each from the other; the synthesis pass should verify that the body-hash policy and the conflict-on-mismatch behavior are stated identically in both.

---

### Conflict B3 — Liveness/readiness probes: 3-way ownership

**Role A:** devops.md Item 14 — "Distinct liveness, readiness, and startup probes — correctly tuned"
**Role B:** backend.md Item 18 — "Liveness vs readiness probes with distinct semantics"
**Role C:** sre.md Item 26 — "Liveness vs readiness probe separation" + Item 27 — "Health-check handler timeout strictly less than orchestrator probe timeout"
**Nature of conflict:** Three role files specify the same probes. Reasonable split: backend owns the *handler implementation*, devops owns the *manifest tuning*, SRE owns the *operational semantics*. Risk: if probe timeouts in devops Item 14 and SRE Item 27 diverge numerically, a deploy is broken.
**Recommended resolution:** Designate SRE Item 26+27 as the canonical *contract* (what semantic distinguishes live/ready). Devops Item 14 cross-references for tuning numbers. Backend Item 18 cross-references for handler shape. Synthesis must align timeout ranges across all three items.

---

### Conflict B4 — Graceful shutdown: backend vs devops

**Role A:** backend.md Item 17 — "Graceful shutdown on SIGTERM with in-flight drain"
**Role B:** devops.md Item 15 — "Graceful shutdown: SIGTERM-aware app, terminationGracePeriodSeconds, preStop drain"
**Nature of conflict:** Backend = app behavior; DevOps = orchestrator config. Both required; risk = `terminationGracePeriodSeconds` (devops) shorter than the app's drain budget (backend) results in SIGKILL mid-drain.
**Recommended resolution:** Same pattern as B3. Designate backend Item 17 as canonical for the *handler*, devops Item 15 for the *manifest* with a numerical contract: `terminationGracePeriodSeconds ≥ app.shutdownTimeout + 10s`.

---

### Conflict B5 — Vulnerability scanning: 3 places

**Role A:** devops.md Item 10 — "Image vulnerability scan in CI with severity-gated blocking"
**Role B:** devops.md Item 31 — "Dependency vulnerability scanning + automated update PRs (Renovate / Dependabot)"
**Role C:** security.md Item 30 — "Dependency vulnerability scanning in CI with severity gate"
**Role D:** qa.md Item 25 — "Dependency vulnerability scanning blocks merge on high/critical findings"
**Nature of conflict:** Four items effectively addressing two distinct things: (image scan, dependency scan). Risk: severity thresholds drift across files.
**Recommended resolution:** Single severity-gate policy lives in security.md Item 30 (canonical). DevOps Item 10 references for image/container scanning. QA Item 25 references for "merge gate" enforcement.  DevOps Item 31 stays as the auto-update-PRs operational item (not the gate itself). Synthesis aligns the threshold (e.g., "HIGH+CRITICAL with available fix block merge; CRITICAL without fix opens a tracked exception ticket").

---

### Conflict B6 — Secret management: devops vs security

**Role A:** devops.md Item 24 — "Cloud secret manager at runtime; never bake secrets into images, env files in repo, or CI logs"
**Role B:** security.md Item 19 — "No secrets in repo: gitleaks pre-commit + GitHub push protection"
**Role C:** security.md Item 20 — "Secrets loaded from a secret manager at runtime, not from `.env`"
**Nature of conflict:** Three near-duplicates. Risk: rotation policy stated in one (e.g., "automated where supported") is silent in others.
**Recommended resolution:** security.md owns the *what* (no plaintext anywhere, rotation, scanning). devops.md owns the *delivery mechanism* (IAM role to fetch + boot-time injection). Cross-references both ways. Synthesis should verify rotation cadence is named once.

---

### Conflict B7 — Dependency vuln scanning vs license scanning vs SAST: who owns what

**Role A:** qa.md Item 24 (SAST) / Item 25 (deps) / Item 26 (secrets)
**Role B:** security.md Item 30 (deps)
**Role C:** devops.md Item 10 (image) / Item 31 (deps + auto-PRs) / Item 32 (SBOM) / Item 45 (license)
**Role D:** security.md Item 39 (license — GPL/AGPL contamination)
**Nature of conflict:** License scanning appears in both devops Item 45 (Conditional? — for proprietary distribution) and security Item 39 (GPL contamination). Either is fine if intent differs (devops = packaging gate; security = legal-risk class).
**Recommended resolution:** Keep both, but make devops Item 45 reference security Item 39 as the "what" and itself focus on "where in the pipeline".

---

### Conflict B8 — Multi-region failover: architect vs devops

**Role A:** architect.md Item 32 — "Multi-region active-active deployment with conflict resolution policy"
**Role B:** devops.md Item 40 — "Multi-region active-passive (or active-active) failover infrastructure"
**Role C:** sre.md Item 32 — "External multi-region synthetic probes for top user journeys"
**Nature of conflict:** Architect names active-active as the pattern (Conditional); DevOps allows active-passive *or* active-active. Conflict in default posture.
**Recommended resolution:** Both are valid; architect should explicitly name active-passive as the *cheaper default* with active-active as Conditional ("when RPO ≤ seconds and conflict-resolution policy is defined"). Synthesis should align: active-passive = default Conditional trigger "when 99.95%+ availability committed"; active-active = stronger trigger "when global write latency or regional sovereignty requires".

---

### Conflict B9 — Idempotency on webhook receivers: backend vs security

**Role A:** backend.md Item 12 — "Webhook receivers: HMAC verify + replay window + idempotent processing + fast 2xx"
**Role B:** security.md Item 29 — "Webhook signature verification (HMAC-SHA-256, timestamped, constant-time)"
**Nature of conflict:** Backend covers the full receiver pattern; Security covers signature verification only. Risk: replay-window value (e.g., 5 min) stated in one but not the other could drift.
**Recommended resolution:** Security owns signature crypto contract. Backend owns the rest (idempotency replay, fast-2xx). Cross-reference. Synthesis verifies the timestamp tolerance number is identical.

---

## Section C: Items in Wrong Role File

### Misplacement C1 — devops.md Item 14 (probes) overlaps backend.md Item 18 and sre.md Item 26

Already covered as Conflict B3. Suggest treating as 3-role-coordination, not misplacement.

### Misplacement C2 — qa.md Item 38 — Chaos engineering suite for resilience verification

**Current location:** qa.md Item 38
**Suggested location:** sre.md (which already has Item 43 — Chaos engineering program)
**Why misplaced:** Chaos engineering is a *production resilience* practice, not a testing-pyramid concern. SRE already owns Item 43. Having two items in two roles risks divergence. The qa.md treatment of chaos as a "test suite" is a category error — the value is in production traffic, not pre-merge.
**Recommended action:** Cross-reference only (qa.md Item 38 becomes a one-line pointer to sre.md Item 43, OR is folded entirely).

### Misplacement C3 — qa.md Item 39 — Quarterly rollback drill

**Current location:** qa.md Item 39
**Suggested location:** devops.md (which has Item 18 — Tested rollback under 60s) and/or sre.md (Item 38 — Quarterly DR drill)
**Why misplaced:** Quarterly rollback drill is an operational/SRE practice, not a QA practice. The QA worker's framing as "test of the deploy pipeline" is plausible but the dominant ownership is operational.
**Recommended action:** Cross-reference. Keep qa.md Item 39 as a brief "validation method" pointer to the operational item.

### Misplacement C4 — security.md Item 39 (License scanning, GPL/AGPL)

**Current location:** security.md Item 39
**Suggested location:** Stays in security.md (legal-risk framing is correct), but devops.md Item 45 should cross-reference, not duplicate.
**Recommended action:** Cross-reference.

### Misplacement C5 — qa.md Item 32 — Load testing pre-launch + smoke load on every release

**Current location:** qa.md Item 32
**Suggested location:** sre.md (which has Item 30 — Load test against realistic traffic profile before launch)
**Why misplaced:** Load testing as a *capacity validation* belongs to SRE; load testing as a *regression suite* is QA. Having both items risks divergence in tooling and budget assertions.
**Recommended action:** Synthesis should split clearly: SRE Item 30 = "before launch + capacity model" with realistic-traffic emphasis; QA Item 32 = "smoke load on every release" CI-gate with a budget assertion. Cross-reference. Verify that performance budgets are stated in only one place.

### Misplacement C6 — security.md Item 42 (Pen test) vs Item 43 (Bug bounty)

Both fit in security.md. No misplacement, but observing they are adjacent and Conditional is appropriate.

### Misplacement C7 — devops.md Item 11 (Image signing with Sigstore) is adjacent to security.md Item 19/20 (secrets) and security.md territory generally

**Current location:** devops.md Item 11
**Suggested location:** Stays — image signing is a CI/CD pipeline concern. devops.md is correct. Add cross-reference from security.md (the supply-chain risk *class* belongs to security).
**Recommended action:** Cross-reference only.

### Misplacement C8 — backend.md Item 27 (Slow-client / connection-level limits) vs devops.md ingress

**Current location:** backend.md Item 27
**Suggested location:** Acceptable — both edge proxy (devops) and origin (backend) need it. Keep with cross-reference to devops.md Item 30 (WAF + DDoS).
**Recommended action:** Cross-reference.

No other misplacements detected. The 7 role files are mostly well-bounded by domain.

---

## Section D: Citation Validity Spot-Check

Sample selected to span every Tier-1 source category named in `source-tier-index.md`:

### Citation D1 — <https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/>

**Cited in:** backend.md Items 3, 4, 24, 26 (per backend.md_sources.md)
**URL exists:** Yes
**Title plausible for source:** Yes — confirmed "Timeouts, retries, and backoff with jitter" by Marc Brooker (Senior Principal Engineer, AWS)
**Notes:** Verified via WebFetch. Author and content match the citation.

### Citation D2 — <https://stripe.com/blog/idempotency>

**Cited in:** backend.md Item 1; architect.md Item 8
**URL exists:** Yes
**Title plausible for source:** Yes — "Designing robust and predictable APIs with idempotency" by Brandur Leach (Stripe), 22 Feb 2017
**Notes:** Verified.

### Citation D3 — <https://www.rfc-editor.org/rfc/rfc9457.html>

**Cited in:** backend.md Items 2, 9
**URL exists:** Yes
**Title plausible for source:** Yes — RFC 9457 "Problem Details for HTTP APIs" (July 2023, obsoletes 7807)
**Notes:** Verified.

### Citation D4 — <https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/>

**Cited in:** backend.md Item 7
**URL exists:** Yes
**Title plausible for source:** Yes — OWASP API1:2023 Broken Object Level Authorization
**Notes:** Verified.

### Citation D5 — <https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/>

**Cited in:** referenced in adversarial-gap A1; not used in role files
**URL exists:** Yes
**Title plausible for source:** Yes — by John Graham-Cumming, 12 Jul 2019
**Notes:** Verified. Cloudflare did not appear to be cited for this incident in any of the 7 role files (grep confirmed); reinforces Gap A1.

### Citation D6 — <https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/>

**Cited in:** qa.md and source-tier-index.md
**URL exists:** Yes
**Title plausible for source:** Yes — postmortem of January 31 outage. Confirmed root cause: engineer wiped primary instead of secondary; ~6h LVM-snapshot recovery; backups had silently failed.
**Notes:** Verified. This is the postmortem referenced in Section E.

### Citation D7 — <https://discord.com/blog/how-discord-stores-trillions-of-messages>

**Cited in:** architect.md Item 2 (UUID v7 PKs)
**URL exists:** Yes
**Title plausible for source:** Yes — "How Discord Stores Trillions of Messages" by Bo Ingram, 6 Mar 2023
**Notes:** Verified.

### Citation D8 — <https://corp.roblox.com/newsroom/2022/01/roblox-return-to-service-10-28-10-31-2021>

**Cited in:** qa.md_sources.md ("Roblox 73-hour outage post-mortem")
**URL exists:** Yes (with a 301 redirect to about.roblox.com)
**Title plausible for source:** Yes — confirmed Consul streaming + BoltDB freelist root cause, 73h outage, 50M DAU impacted.
**Notes:** Source-tier-index.md and qa.md_sources.md cite the `corp.roblox.com` form which redirects. Synthesis should update to the canonical `about.roblox.com` URL to avoid relying on a permanent redirect.

### Citation D9 — <https://www.notion.com/blog/sharding-postgres-at-notion>

**Cited in:** backend.md Item 21 (per sources file)
**URL exists:** Yes
**Title plausible for source:** Yes — "Herding elephants: Lessons learned from sharding Postgres at Notion" by Garrett Fidalgo, 6 Oct 2021
**Notes:** Verified. Note that the actual title is "Herding elephants" — the cited form in backend.md_sources.md ("Sharding Postgres at Notion") is a paraphrase, not the verbatim title. Synthesis may want to update.

### Citation D10 — <https://owasp.org/www-project-application-security-verification-standard/>

**Cited in:** security.md (Item 1 Argon2id) and source-tier-index.md
**URL exists:** Yes
**Title plausible for source:** Yes — OWASP ASVS project page (current stable v5.0.0, May 2025)
**Notes:** Verified. ASVS 4.0 is referenced in role files; ASVS 5.0 is now the current stable. Synthesis may want to refresh the version reference (ASVS 4.0 → 5.0 where appropriate). Not a citation defect, but an outdated-version flag.

### Citation D11 — <https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/>

**Cited in:** backend.md Item 1; architect.md Item 8
**URL exists:** Yes
**Title plausible for source:** Yes — "The Idempotency-Key HTTP Header Field" — note: draft is currently EXPIRED (last revision 07, Oct 2025).
**Notes:** Citation is valid as a Tier-1 IETF reference, but the synthesis pass should note in field-2 / field-7 of the relevant items that the draft has not yet reached RFC status — the de-facto Stripe pattern is the operational anchor.

### Citation D12 — <https://github.blog/2018-10-30-oct21-post-incident-analysis/>

**Cited in:** referenced in Section E coverage assessment (network partition + MySQL replication)
**URL exists:** Yes
**Title plausible for source:** Yes — confirmed: 24h11m of degradation, 43-second network partition, Orchestrator failover misbehaved relative to app tier.
**Notes:** Verified. This URL was not found in role-file source lists during grep — flagged in Section E as "should be cited if not already".

### Citation D13 — <https://stripe.com/blog/online-migrations>

**Cited in:** architect.md Item 5; database.md (Item 5/6 expand-contract context)
**URL exists:** Yes
**Title plausible for source:** Yes — "Online migrations at scale" by Jacqueline Xu, 2 Feb 2017
**Notes:** Verified.

### Citation D14 — <https://aws.amazon.com/builders-library/reducing-the-scope-of-impact-with-cell-based-architecture/>

**Cited in:** architect.md (8 separate items per sources file: 4, 14, 18, 25, 28, 33, 36, 38)
**URL exists:** **No — HTTP 404** (verified via both WebFetch and `curl -sI`).
**Title plausible for source:** Title is real ("Reducing the Scope of Impact with Cell-Based Architecture"), but it lives at a different URL: `https://docs.aws.amazon.com/wellarchitected/latest/reducing-scope-of-impact-with-cell-based-architecture/reducing-scope-of-impact-with-cell-based-architecture.html` (verified live). The original AWS Builders Library URL was apparently relocated to AWS Whitepapers / Well-Architected guidance.
**Notes:** **CITATION DEFECT.** Eight item-citations in architect.md point at a 404. Synthesis MUST replace all eight with the live whitepaper URL. The content itself is legitimate and matches the items' arguments; only the URL is broken. Recommended replacement: `https://docs.aws.amazon.com/wellarchitected/latest/reducing-scope-of-impact-with-cell-based-architecture/reducing-scope-of-impact-with-cell-based-architecture.html` (publication date Sep 20, 2023, attributed to AWS Well-Architected guidance).

### Citation D15 — <https://shopify.engineering/a-pods-architecture-to-allow-shopify-to-scale>

**Cited in:** architect.md (cited per architect_sources)
**URL exists:** Yes
**Title plausible for source:** Yes — by Xavier Denis, 2 Mar 2018
**Notes:** Verified.

### Citation D16 — <https://aws.amazon.com/builders-library/avoiding-fallback-in-distributed-systems/>

**Cited in:** backend.md Items 14, 19, 26, 28, 34
**URL exists:** Yes
**Title plausible for source:** Yes — by Jacob Gabrielson (Senior Principal Engineer, AWS); cites the 2001 Amazon retail outage cache-fallback example.
**Notes:** Verified.

**Citation validity rate (16-source sample):** 15 of 16 verified. **1 hard defect** (D14, AWS cell-based architecture URL — used 8× in architect.md). 4 soft notes: D8 redirect, D9 paraphrased title, D10 version drift (ASVS 4.0 → 5.0), D11 expired draft status.

---

## Section E: Postmortem-Backed Coverage Assessment

### E1. Knight Capital 2012 ($440M, 45min) — feature flag / kill switch

**Coverage in role files:** Architect Item 29 (configuration tier mentions feature flags as one tier; lists "kill switches" in passing). DevOps Items 17/18 (rolling deploy, rollback). NO standalone item explicitly enforcing the kill-switch pattern Knight needed. Knight Capital appears in role files only via database.md (different context).
**Verdict:** **Partial coverage → see Gap A2.** The deploy-side hygiene is covered; the runtime-disable lifeboat is not.

### E2. AWS S3 February 2017 — typo in command, lack of safe-deploy automation

**Coverage:** DevOps Item 21 (all infra in Terraform; no click-ops) addresses one part — preventing manual command typos in cloud console. Item 23 (`terraform plan` as required check) addresses the safe-apply path. SRE Item 22 (incident command) covers response.
**Verdict:** **Covered.** The "no manual prod commands" pattern is well-handled.

### E3. GitHub October 2018 — network partition, MySQL replication divergence

**Coverage:** Architect Item 32 (multi-region) and DevOps Item 40 (failover infra) cover the architectural pattern. Database Item 20 (read replicas with lag-aware routing) is closest. NO item explicitly addresses "automated failover misbehaving when app tier doesn't support the new topology" (the actual root-cause pattern from this incident).
**Verdict:** **Partial coverage.** A "topology-aware failover gating" pattern is missing — orchestrator should not promote a replica if app-tier health checks fail. This is implicit in DevOps Item 14 + SRE Item 26 (probes) but not made explicit. Suggest cross-reference + a clarifying note in Architect Item 32 or DevOps Item 40.

### E4. Cloudflare July 2019 — regex backtracking, no resource limits

**Coverage:** **None.** Confirmed by grep. See Gap A1.
**Verdict:** **GAP — see Gap A1.**

### E5. GitLab January 2017 — backup mechanisms all broken

**Coverage:** DevOps Item 25 (encrypted backups w/ documented RPO/RTO), Item 26 (quarterly restore drills), Item 43 (off-cloud backup copy). Database Item 21 (backup strategy + verified restore drills), Item 22 (PITR via WAL). QA Item 39 (rollback drill). The drill-discipline answer to GitLab is well-covered.
**Verdict:** **Covered.** This is one of the strongest coverage areas in the role files. Add: backup-key custody separation (Gap A14) closes the residual ransomware-class risk.

### E6. CircleCI January 2023 — credential compromise, secret rotation

**Coverage:** DevOps Item 7 (OIDC for CI; no long-lived cloud keys) explicitly cites "the 2022 CircleCI breach" in its rationale. Item 24 (secret manager at runtime). Security Items 19/20 (secrets discipline).
**Verdict:** **Covered.** Best-cited postmortem in the role files. The complementary gap is third-party Action pinning (Gap A18 — tj-actions/changed-files March 2025).

### E7. Roblox October 2021 (73h) — Consul, observability gaps

**Coverage:** Roblox postmortem is cited in qa.md_sources.md and qa.md verification. The specific failure modes — single-Consul-cluster blast radius, BoltDB freelist pathology, circular telemetry dependency — are partially covered: Architect Item 11 (bounded contexts), Item 21 (bulkheads), DevOps Item 38 (anti-affinity / topology spread). The unique Roblox lesson "circular dependency between observability and the system being observed" is NOT explicitly covered. SRE Items 6-16 (logs, metrics, traces) build the observability stack but do not flag self-referential dependency.
**Verdict:** **Partial coverage.** Missing item: "observability stack must not depend on the systems it observes for liveness" — could be a Conditional in sre.md.

### E8. Datadog March 2023 — multi-region failure, dependency chain

**Coverage:** Architect Item 21 (bulkhead per dependency), Item 22 (circuit breaker on every outbound call). SRE Item 4 (multi-burn-rate alerts). DevOps Item 40 (multi-region failover).
**Verdict:** **Covered structurally.** The Datadog-specific "systemd update broke control plane in 5 regions simultaneously" is the kind of incident Architect Item 32 multi-region active-active is *insufficient* against — needs region-staggered config rollout. Suggest minor synthesis-time addendum to Architect Item 32 or DevOps Item 39 (canary).

### E9. SolarWinds 2020 — supply chain compromise

**Coverage:** DevOps Item 11 (image signing with Sigstore — explicitly cites SolarWinds). Item 32 (SBOM). Security Item 30 (deps scanning). Security Item 31 (lockfile discipline / `npm ci`). Citation in security Item 30 explicitly names SolarWinds.
**Verdict:** **Covered.** Add Gap A18 (pinned third-party Actions) for the post-SolarWinds CI-supply-chain class (Codecov 2021, tj-actions 2025).

### E10. MOVEit 2023 — vendor SQL injection, rapid disclosure

**Coverage:** Security Item 10 (parameterized queries) explicitly cites MOVEit 2023 / CVE-2023-34362 in the "why mandatory" field. Security Item 30 (deps scanning) catches the patch-availability class. Item 27 (audit log).
**Verdict:** **Covered.** The role file does name the incident.

---

## Section F: Summary & Recommendations

- **Total gaps identified:** 21 (A1–A21)
  - High-priority (hard Mandatory gaps): A1 ReDoS, A2 Kill-switch, A4 CSRF, A5 Pwned-passwords, A6 HTTP smuggling/host-header, A16 SRI / 3P-JS, A18 Pinned GitHub Actions
  - Medium-priority (extends existing items): A7 SSRF redirects, A8 Cache-key tenant scoping, A10 Migration lock_timeout, A11 Read-after-write LSN token, A14 Backup key custody, A15 DSN-in-image, A21 Out-of-band status page
  - Conditional: A3 Prompt injection, A17 Break-glass DB access
  - Operational discipline: A9 DST/cron, A12 DMARC, A13 Vacuum-wraparound, A19 Test-data PII hygiene, A20 Domain-renewal
- **Total conflicts identified:** 9 (B1–B9). All are coordination problems, not contradictions — they require synthesis to designate canonical ownership and align numbers (timeouts, severities, retention).
- **Total misplacements:** 5 explicit + 3 acceptable-with-cross-ref. Notable: chaos engineering (qa→sre), rollback drill (qa→ops), load testing (split between qa and sre).
- **Citation validity rate (sample):** 15/16 verified. **1 hard defect**: AWS cell-based architecture URL (8 references in architect.md → 404). 4 soft notes: Roblox redirect, Notion title paraphrase, ASVS version drift (4.0 → 5.0), IETF Idempotency-Key draft expired status.
- **Overall verdict on Phase-1 output:** **PASS-WITH-GAPS.** The 7 role files are unusually thorough — coverage of cascade failures, retries-with-jitter, idempotency, RLS, observability stacks, and supply-chain hygiene is at-or-above what a typical platform-engineering checklist gets. The gaps are real but mostly *incremental*, not foundational. The biggest structural risks: (a) the AI-coded SaaS angle is undersold on the LLM-specific items (Gap A3), (b) modern web-supply-chain (Gap A16, A18) is thin, (c) one citation is broken in 8 places (D14).

### Top 5 highest-priority gaps to address in Phase 4

1. **Gap A2 — Kill-switch / runtime feature-flag commitment.** Knight Capital is the single most-cited postmortem in this category; not having an item explicitly mandating runtime-flippable disables for blast-radius features is a glaring omission for an AI-coded-SaaS guide.
2. **Citation defect D14 (AWS cell-based architecture URL — 404 in 8 places).** Mechanical fix; high reader-trust impact; unblock with a sed-style replacement to the live whitepaper URL.
3. **Gap A3 — Prompt injection / LLM input-output handling.** The project's own framing (AI-assisted SaaS) makes the absence of any LLM security item conspicuous. Even a Conditional item would close it.
4. **Gap A1 — ReDoS protection.** A 2-line `re2` swap or a lint rule prevents a Cloudflare-class outage. Cheap to add, high impact.
5. **Gap A18 — Pinned third-party GitHub Actions.** Post-tj-actions/changed-files (2025) this should be table stakes; current coverage is missing.

<!-- ADVERSARIAL REVIEW COMPLETE -->

---
role: Security Engineer
status: validated-by-brain
items_total: 45
mandatory_count: 34
conditional_count: 7
flag_and_defer_count: 4
last_updated: 2026-05-02
worker_model: claude-opus-4-7-1m
---

# Security Engineer — Mandatory Items

> Application-security patterns that AI-coded SaaS systematically gets wrong. Each item names a concrete attack scenario, a verifiable defense, the failure mode, and the AI-tool-specific reason it gets skipped. Scope: authentication, authorization, input handling, cryptography, secret management, headers, file handling, logging, API security, dependencies, privacy hooks. Out of scope: network/firewall (devops.md), SLO-style monitoring (sre.md), API contract design (backend.md), schema modeling (database.md beyond encryption).

## Anti-Patterns this role refuses

- "We'll do security after launch" — retrofit cost typically >100k$ and most controls require Day-1 placement.
- "JWT in localStorage is fine" — XSS reads localStorage; the token gets stolen on the first reflective injection.
- "Validate on the frontend" — clients are untrusted; validation belongs at the trust boundary on the server.
- "Roll our own crypto" — AES-GCM-with-static-IV, MD5-of-password, custom JWT verifiers all read like green code, all are broken.
- "We'll add MFA when paying customers ask" — credential-stuffing tools hit week-1 sign-in pages first.
- "SHA-256 to hash passwords" — fast hash; full crack on a single 4090 in hours.
- ".env in repo for dev convenience" — leaked on first push; secret rotation is then a fire drill.
- "Allow `Access-Control-Allow-Origin: *` plus credentials" — sounds permissive; rejected by browsers and signals misconfig anyway.
- "Validate file extension to block uploads" — extensions are user-controlled; magic-byte sniffing is the floor.
- "Wildcard CSP because it's complex" — same as having no CSP; LLMs default to omission.

## Items

### Item 1 — Argon2id password hashing with ASVS V2.4 parameters

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Hash every user-chosen password with Argon2id using parameters m=19456 (19 MiB), t=2, p=1 — the OWASP ASVS V2.4.1 "second option" baseline that runs in ~250 ms on commodity hardware. Store the full PHC-format encoded string (`$argon2id$v=19$m=19456,t=2,p=1$<salt>$<hash>`) so parameters self-describe and rotation is possible. Forbidden alternatives: MD5, SHA-1, SHA-2 family applied to passwords, PBKDF2 with <600k iterations, bcrypt with cost <12. No global pepper without an HSM; salt-per-user is implicit in Argon2.

**2. Why mandatory (failure mode):**
Password databases leak. The only question after a leak is how long offline cracking takes. LinkedIn 2012 leaked 117M unsalted SHA-1 hashes — ≥90% recovered within days. Adobe 2013 used 3DES-ECB on >150M user records, yielding plaintext via known-plaintext analysis on common passwords. RockYou 2009 stored 32M passwords in plaintext. Fast-hash storage turns every breach into a credential-stuffing campaign across the rest of the web.

**3. Minimum implementation:**
```typescript
import argon2 from 'argon2';

export async function hashPassword(plain: string): Promise<string> {
  return argon2.hash(plain, {
    type: argon2.argon2id,
    memoryCost: 19456, // 19 MiB
    timeCost: 2,
    parallelism: 1,
  });
}

export async function verifyPassword(
  storedHash: string,
  plain: string,
): Promise<boolean> {
  try {
    return await argon2.verify(storedHash, plain);
  } catch {
    return false;
  }
}
```

**4. Failure modes of the minimum implementation:**
m=19 MiB is fine up to ~50 logins/sec/core; above that, RAM pressure causes login latency spikes — bump to m=46 MiB and add a Redis-fronted login queue. If Argon2 cost is bumped, support dual-verify (try old params, re-hash on success) for one rotation cycle so users aren't locked out. Never lower the cost factor for "performance" without rotating salts.

**5. Validation method:**
`SELECT password_hash FROM users LIMIT 5;` — every row must start with `$argon2id$v=19$m=19456,t=2,p=1$`. Run a unit test that hashes the same plaintext twice and asserts the outputs differ (proves unique salt). Microbenchmark on the target instance: `console.time('h'); await hashPassword('x'); console.timeEnd('h');` must be ≥250 ms.

**6. Why AI tools systematically miss this:**
Outdated-pattern preference + path-of-least-resistance. Training data is dominated by 2014-2019 Express/Mongo tutorials using `bcrypt.hash(pw, 10)` or `crypto.createHash('sha256').update(pw).digest('hex')`. Argon2id became OWASP's preferred KDF in ASVS 4.0 (2019); most accepted StackOverflow answers predate that. The `bcrypt` import is also one character shorter than `argon2`, which biases LLM completion under any token-length prior.

**7. Sources (≥2 Tier-1 primary):**
- OWASP ASVS 4.0.3, V2.4 Credential Storage — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- NIST SP 800-63B §5.1.1.2 (Memorized Secret Verifiers) — https://pages.nist.gov/800-63-3/sp800-63b.html — Tier 1
- RFC 9106 (Argon2 Memory-Hard Function for Password Hashing) — https://www.rfc-editor.org/rfc/rfc9106 — Tier 1

**8. Cross-references:**
- See also: Item 18 (Password reset tokens), Item 34 (MFA enrollment).
- Conflicts with: legacy bcrypt-only stacks (resolve via dual-verify lazy migration).
- Required for: Item 27 (Audit log) — failed-login events feed audit stream.

**9. Estimated time to retrofit:**
1-2 days application-side; weeks of organic re-hash on next-login (lazy migration). On confirmed password DB compromise: rewrite required and forced password reset for all users.

<!-- ITEM-1 COMPLETE -->

### Item 2 — OAuth 2.1 with PKCE on every authorization-code flow

**Category:** Mandatory
**Triggers when:** always (any browser or native client obtaining tokens for your API)

**1. What exactly:**
Use the Authorization Code flow with PKCE (RFC 7636) for all clients — public AND confidential. Generate `code_verifier` as 43-128 chars from `crypto.randomBytes`, send `code_challenge = BASE64URL(SHA256(code_verifier))` with `code_challenge_method=S256`. Forbid `plain` method. Forbid the Implicit flow (`response_type=token`) and the Resource Owner Password Credentials grant — both are removed from OAuth 2.1. Require `state` parameter (CSRF protection) bound to the user's session. Refresh tokens must rotate on every use; the previous refresh token must be invalidated server-side and reuse must trigger family revocation.

**2. Why mandatory (failure mode):**
Without PKCE, a malicious app on the same device (mobile) or a network attacker intercepting the redirect can replay an authorization code and obtain tokens. The OAuth 2.0 Security BCP (RFC 9700) explicitly mandates PKCE for all clients after years of incidents with mobile-app code interception. Without refresh-token rotation, a stolen refresh token grants permanent access; with rotation, replay of an already-used token signals theft and triggers revocation of the entire token family.

**3. Minimum implementation:**
```typescript
import crypto from 'node:crypto';

function base64url(buf: Buffer) {
  return buf.toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

export function startAuthFlow() {
  const verifier = base64url(crypto.randomBytes(32));
  const challenge = base64url(crypto.createHash('sha256').update(verifier).digest());
  const state = base64url(crypto.randomBytes(16));
  // store {verifier, state} server-side keyed by session
  const url = new URL('https://idp.example.com/authorize');
  url.searchParams.set('response_type', 'code');
  url.searchParams.set('client_id', process.env.CLIENT_ID!);
  url.searchParams.set('redirect_uri', process.env.REDIRECT_URI!);
  url.searchParams.set('code_challenge', challenge);
  url.searchParams.set('code_challenge_method', 'S256');
  url.searchParams.set('state', state);
  return { url: url.toString(), verifier, state };
}
```

**4. Failure modes of the minimum implementation:**
The example stores `verifier` server-side, which is correct — never put it in localStorage. Breaks if your IdP doesn't support PKCE (some legacy enterprise IdPs); upgrade or front with a compliant gateway. Breaks for non-browser CLIs; use Device Authorization Grant (RFC 8628) instead.

**5. Validation method:**
Inspect the authorize URL in the browser's network tab — `code_challenge_method=S256` and `code_challenge` must be present. Negative test: replay a used authorization code at the token endpoint — must return `invalid_grant`. Refresh-token rotation test: call `/token` twice with the same refresh token — second call must fail and revoke the family.

**6. Why AI tools systematically miss this:**
Outdated-pattern preference. OAuth 2.0 (RFC 6749, 2012) is heavily represented in training data; OAuth 2.1 (draft) and the 2024 RFC 9700 BCP are not. LLMs frequently emit Implicit-flow code for "SPA login", and they treat PKCE as "only for mobile". They also default to non-rotating refresh tokens because rotation requires extra storage scaffolding.

**7. Sources (≥2 Tier-1 primary):**
- RFC 7636 (Proof Key for Code Exchange) — https://www.rfc-editor.org/rfc/rfc7636 — Tier 1
- RFC 9700 (Best Current Practice for OAuth 2.0 Security) — https://www.rfc-editor.org/rfc/rfc9700 — Tier 1
- OWASP API Security Top 10 2023, API2 Broken Authentication — https://owasp.org/API-Security/editions/2023/en/0xa2-broken-authentication/ — Tier 1

**8. Cross-references:**
- See also: Item 3 (Session cookies), Item 16 (JWT pitfalls).
- Required for: Item 38 (WebAuthn) — passkey login still terminates in token issuance.

**9. Estimated time to retrofit:**
3-5 days when the IdP supports PKCE. Rewrite required if you hardcoded the Implicit flow into a SPA's auth library.

<!-- ITEM-2 COMPLETE -->

### Item 3 — Session cookie attributes (HttpOnly, Secure, SameSite, host-only)

**Category:** Mandatory
**Triggers when:** always (any cookie carrying authentication state)

**1. What exactly:**
Auth/session cookies must set `HttpOnly; Secure; SameSite=Lax` (or `Strict` for admin surfaces); never set `Domain=.example.com` for the auth cookie — leave Domain unset so it is host-only and can't be read by sibling subdomains. Set a finite `Max-Age` (e.g. 14 days) and rotate the session ID on every privilege transition (login, role change, MFA step-up). Idle timeout 60 min for sensitive apps; absolute lifetime 12 h for admin panels. Never store session tokens in `localStorage` or `sessionStorage`.

**2. Why mandatory (failure mode):**
Without `HttpOnly`, any reflected/stored XSS bug exfiltrates the session via `document.cookie`. Without `Secure`, the cookie ships over plaintext HTTP after a downgrade and a coffee-shop attacker captures it. Without `SameSite=Lax`, a CSRF GET/POST from any other origin replays the cookie. Sharing the cookie across `*.example.com` means any subdomain XSS (a marketing landing page, a customer-uploaded HTML preview) becomes an account-takeover. localStorage tokens are read by JS on first XSS — Slack, Zoom, and others have shipped CVEs caused by token-in-storage patterns.

**3. Minimum implementation:**
```typescript
import express from 'express';

const app = express();

app.post('/login', async (req, res) => {
  const sid = createSession(req.user.id); // returns 32-byte random id
  res.cookie('sid', sid, {
    httpOnly: true,
    secure: true,
    sameSite: 'lax',
    path: '/',
    maxAge: 14 * 24 * 60 * 60 * 1000,
    // no `domain` — host-only
  });
  res.json({ ok: true });
});
```

**4. Failure modes of the minimum implementation:**
`SameSite=Lax` still allows top-level GET — if your app performs state-changing GETs (it shouldn't), use `Strict`. Cross-site iframe embeds break under `Lax`; that's usually correct, but if you legitimately embed (e.g. Stripe Checkout in iframe), use a separate cookie scope. `secure: true` requires HTTPS — under `localhost` development you may need a conditional, but never let `secure: false` leak into production builds.

**5. Validation method:**
Browser DevTools → Application → Cookies. The `sid` cookie row must show `HttpOnly ✓ Secure ✓ SameSite=Lax`. Curl test: `curl -i https://app.example.com/login -d ...` — `Set-Cookie` header must include all three flags. Run https://csp-evaluator.withgoogle.com/ adjacent to a CSP audit.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance + training-data underrepresentation. `res.cookie('sid', sid)` works without flags and runs on dev HTTP. SameSite default became `Lax` in Chrome 80 (2020), but most express-session and passport.js examples in training data predate that. LLMs also frequently set `domain` to satisfy a "cookie shared across subdomains" request, opening the host-only protection.

**7. Sources (≥2 Tier-1 primary):**
- OWASP ASVS 4.0.3, V3 Session Management — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- RFC 6265bis (Cookies: HTTP State Management Mechanism) — https://www.rfc-editor.org/rfc/rfc6265 — Tier 1
- OWASP Top 10 2021, A07 Identification and Authentication Failures — https://owasp.org/Top10/A07_2021-Identification_and_Authentication_Failures/ — Tier 1

**8. Cross-references:**
- See also: Item 13 (XSS+CSP) — defense-in-depth for cookie theft, Item 21 (Security headers).
- Required for: Item 27 (Audit log) — session creation/destruction events.

**9. Estimated time to retrofit:**
2-4 hours per app surface; a few days when refactoring an SPA that uses localStorage tokens (you must also add a CSRF strategy for the new cookie-based flow).

<!-- ITEM-3 COMPLETE -->

### Item 4 — Login rate limiting per-IP and per-account with non-DoS lockout

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Apply two independent rate limits at `/login`, `/forgot-password`, `/oauth/token`: (a) per-IP — token bucket, e.g. 30 attempts/15 min/IP, exponential backoff after threshold; (b) per-account — sliding window, e.g. 10 failed attempts/account → require CAPTCHA + email-based step-up; never hard-lock the account on raw attempt count alone (DoS vector). Use a centralized store (Redis) so multi-instance deployments share counters. Always run constant-time response timing on `/login` regardless of whether the username exists (prevents user enumeration).

**2. Why mandatory (failure mode):**
Credential-stuffing tooling (OpenBullet, SilverBullet) is plug-and-play; an attacker downloads a known breach corpus and replays it. Snowflake-customer breach 2024 (UNC5537) compromised ≥165 organizations including Ticketmaster and Santander via stuffed credentials against accounts without MFA — Mandiant attributed root cause to "lack of network policies and MFA" with no per-account stuffing protection. Hard account-lockout enables a DoS where an attacker locks every user out by knowing their email.

**3. Minimum implementation:**
```typescript
import { RateLimiterRedis } from 'rate-limiter-flexible';
import Redis from 'ioredis';

const redis = new Redis(process.env.REDIS_URL!);
const ipLimiter = new RateLimiterRedis({
  storeClient: redis, keyPrefix: 'login_ip',
  points: 30, duration: 900, blockDuration: 900,
});
const accountLimiter = new RateLimiterRedis({
  storeClient: redis, keyPrefix: 'login_acct',
  points: 10, duration: 900,
});

export async function loginGuard(ip: string, email: string) {
  await ipLimiter.consume(ip);            // throws on exceed
  await accountLimiter.consume(email);    // throws → require step-up
}
```

**4. Failure modes of the minimum implementation:**
A botnet rotates IPs, defeating the per-IP limit; layer with WAF / Turnstile-style proof-of-work + ASN reputation. Per-email limit is bypassed by an attacker who picks one password and tries it against millions of emails ("low-and-slow stuffing"); detect via per-IP and per-ASN aggregates plus impossible-travel signals.

**5. Validation method:**
Hit `/login` with wrong creds 31 times from one IP in <15 min — must receive HTTP 429 on the 31st. Per-account: 11 wrong passwords for `victim@example.com` from different IPs — 11th must require CAPTCHA. User-enumeration test: time `POST /login` with existent vs nonexistent email — distribution must be statistically indistinguishable.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. LLMs treat rate limiting as "infrastructure layer" and assume Cloudflare/Nginx handles it; they also frequently emit a single per-IP limiter and forget the per-account dimension. The non-DoS lockout pattern (CAPTCHA + step-up rather than hard lock) is rarely shown in tutorials, which still emit "lock account after 5 failures".

**7. Sources (≥2 Tier-1 primary):**
- OWASP ASVS 4.0.3, V11.1.4 / V2.2 Anti-Automation — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- OWASP Top 10 2021, A07 Identification and Authentication Failures — https://owasp.org/Top10/A07_2021-Identification_and_Authentication_Failures/ — Tier 1
- Mandiant "UNC5537 Targets Snowflake Customer Instances" (2024) — https://cloud.google.com/blog/topics/threat-intelligence/unc5537-snowflake-data-theft-extortion — Tier 1

**8. Cross-references:**
- See also: Item 28 (API rate limiting per identity), Item 34 (MFA — primary defense against stuffing).
- Required for: Item 27 (Audit log of failed logins).

**9. Estimated time to retrofit:**
1-2 days for the application limiter; 1 week to instrument metrics and tune thresholds without false positives.

<!-- ITEM-4 COMPLETE -->

### Item 5 — Server-side authorization on every protected request

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every protected route must, on each request, (a) authenticate the principal from a server-trusted source (signed session, verified JWT), (b) authorize the action against an explicit policy. Never rely on "the UI hid the button" or on a client-supplied role claim, tenant ID, or admin flag. Encode the authorization decision in code that runs on every request — a middleware that loads a decision-engine policy or calls a centralized `can(principal, action, resource)` function. Default-deny: a route without an explicit policy must be unreachable.

**2. Why mandatory (failure mode):**
Broken Access Control was OWASP's #1 risk category in 2021. Real cases: USPS Informed Visibility 2018 — any logged-in user could query any other user's account by changing the URL parameter. Optus 2022 (10M Australian records) — unauthenticated API endpoint exposed customer data. Parler 2021 — sequential post-IDs scrape-able with no auth check. The pattern is identical across all of them: authentication check passed, authorization check missing.

**3. Minimum implementation:**
```typescript
import { Request, Response, NextFunction } from 'express';

type Principal = { userId: string; tenantId: string; roles: string[] };

declare module 'express-serve-static-core' {
  interface Request { principal?: Principal }
}

export function requireAuth(req: Request, res: Response, next: NextFunction) {
  const p = verifySession(req.cookies.sid);
  if (!p) return res.status(401).end();
  req.principal = p;
  next();
}

export function require(action: string) {
  return async (req: Request, res: Response, next: NextFunction) => {
    const p = req.principal!;
    const allowed = await policy.can(p, action, req.params);
    if (!allowed) return res.status(403).end();
    next();
  };
}

app.get('/api/invoices/:id', requireAuth, require('invoice:read'), getInvoice);
```

**4. Failure modes of the minimum implementation:**
The example assumes `policy.can` is correctly implemented (see Item 6 for object-level checks). Breaks under route aliases — `app.get('/internal/*', adminHandler)` without the middleware is a backdoor. Add a router-level audit that fails CI if a route has no policy decorator.

**5. Validation method:**
For every protected route, run a test as an unauthenticated user (must 401) and as an authenticated user without permission (must 403). CI gate: a script that walks all `app.{get,post,put,patch,delete}` registrations and asserts every one has either `requireAuth + require()` or an explicit `// PUBLIC` annotation.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance + training-data underrepresentation. Middleware-only authentication is a common tutorial pattern; explicit per-action authorization checks are rare. LLMs often emit `if (req.user) { ... }` and stop there. They also default to trusting client-sent tenant_id or role values when generating multi-tenant scaffolding.

**7. Sources (≥2 Tier-1 primary):**
- OWASP Top 10 2021, A01 Broken Access Control — https://owasp.org/Top10/A01_2021-Broken_Access_Control/ — Tier 1
- OWASP ASVS 4.0.3, V4 Access Control — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- OWASP API Security Top 10 2023, API5 Broken Function Level Authorization — https://owasp.org/API-Security/editions/2023/en/0xa5-broken-function-level-authorization/ — Tier 1

**8. Cross-references:**
- See also: Item 6 (BOLA/IDOR), Item 7 (Function-level), Item 8 (Tenant isolation).
- Required for: Item 27 (Audit log of authorization decisions).

**9. Estimated time to retrofit:**
1-3 weeks for an app with a dozen routes; rewrite required for apps that scattered authorization checks across templates and front-end conditionals.

<!-- ITEM-5 COMPLETE -->

### Item 6 — Object-level authorization (BOLA / IDOR prevention)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
On every record fetch, update, or delete by primary key, verify the principal owns or has been granted access to that specific record server-side — never assume the URL was generated by your own UI. Pattern: the WHERE clause must always include the ownership predicate (`AND tenant_id = $1 AND owner_id = $2` or equivalent), not a separate "load then check ownership" sequence (TOCTOU + easy-to-forget). Replace sequential numeric IDs in URLs with random UUIDs or signed opaque IDs to reduce enumeration risk — but never rely on ID secrecy as the authorization boundary.

**2. Why mandatory (failure mode):**
BOLA is API1:2023 in the OWASP API Top 10 — the single most exploited API flaw. Real cases: Parler 2021 sequential post-ID scraping; T-Mobile 2023 API exposing 37M customer records via user-controlled identifier; Optus 2022 customer-detail endpoint accepting any account number. Attack surface is enormous because every list/detail endpoint is a candidate; a single missed predicate exposes all rows in the table.

**3. Minimum implementation:**
```typescript
import { db } from './db';

export async function getInvoice(req: Request, res: Response) {
  const { id } = req.params;
  const { tenantId, userId } = req.principal!;
  const rows = await db.query(
    `SELECT * FROM invoices
       WHERE id = $1 AND tenant_id = $2
         AND (owner_id = $3 OR EXISTS (
              SELECT 1 FROM invoice_grants
                WHERE invoice_id = $1 AND user_id = $3))`,
    [id, tenantId, userId],
  );
  if (rows.length === 0) return res.status(404).end(); // 404 not 403 — no leak
  res.json(rows[0]);
}
```

**4. Failure modes of the minimum implementation:**
Inline predicates are easy to forget on the next route; long-term, push the predicate into a query helper or use Postgres Row-Level Security so the leak surface is the GUC setter, not every SQL. Returning `404` (not `403`) prevents leaking which IDs exist; a `403` confirms existence.

**5. Validation method:**
Negative test per resource: as user A, `GET /api/invoices/<id-owned-by-user-B>` — must return 404. CI: a fuzzer that for each `/:id` route swaps the ID with one owned by a different tenant and asserts non-200. Code-search lint: any SQL query mentioning a primary key without `tenant_id` predicate fails review.

**6. Why AI tools systematically miss this:**
Training-data underrepresentation + implicit-assumption gap. CRUD scaffolding tutorials show `Model.findById(req.params.id)` with no ownership predicate — the LLM extrapolates this pattern. Multi-tenant ownership predicates are rarely in training data because most tutorials are single-user.

**7. Sources (≥2 Tier-1 primary):**
- OWASP API Security Top 10 2023, API1 Broken Object Level Authorization — https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/ — Tier 1
- OWASP Top 10 2021, A01 Broken Access Control — https://owasp.org/Top10/A01_2021-Broken_Access_Control/ — Tier 1
- OWASP ASVS 4.0.3, V4.2 Operation Level Access Control — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1

**8. Cross-references:**
- See also: Item 5 (Server-side authz), Item 8 (Tenant isolation).
- Required for: Item 14 (Mass assignment) — both target object integrity.

**9. Estimated time to retrofit:**
2-6 weeks for a typical app; rewrite if access patterns are sprawled across services without a single resolver layer.

<!-- ITEM-6 COMPLETE -->

### Item 7 — Function-level authorization at the route layer

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every privileged action — admin endpoints, bulk operations, configuration changes, exports — has an explicit role/permission check at the route definition, not in the rendered template or button visibility. Admin routes live in a separately-mounted router (`/admin/*`) that requires an admin role at mount time; non-admins receive 404 not 403. Forbid "admin via client-side toggle". Use one canonical allowlist (`POLICY` table) of {role × action} that is the only source of truth.

**2. Why mandatory (failure mode):**
"Function-level authorization missing" is API5:2023. Real cases: Optus 2022, Microsoft Power Apps 2021 (38M records exposed via misconfigured permissions), Coinbase 2021 SMS-MFA bypass via unprotected internal action. Pattern: "/admin/users/delete" assumed to be hidden because it's not in nav — an attacker scans the URL space (often via JS bundle inspection) and hits it directly.

**3. Minimum implementation:**
```typescript
const adminRouter = express.Router();
adminRouter.use(requireAuth, require('admin'));
adminRouter.post('/users/:id/disable', disableUser);
adminRouter.post('/billing/refund', refundBilling);

app.use('/admin', adminRouter);
// adminRouter is unmounted on misconfiguration — no fallback to public router
```

**4. Failure modes of the minimum implementation:**
Internal endpoints in shared routers (`/api/users/admin-bulk-export`) bypass the admin router. Audit: any handler whose name or path contains `admin|internal|debug|export` must be inside the admin router or fail CI lint.

**5. Validation method:**
Crawl the JS bundle for any string matching `/admin/` or `/internal/`; for each URL discovered, hit it as a non-admin — must return 401/404. ZAP active scan with a low-priv account against the full route map.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance. LLMs emit a single `app.use(authMiddleware)` and assume a role check inside the handler is "enough". They rarely scaffold a separately-mounted admin router because it requires extra app layout decisions.

**7. Sources (≥2 Tier-1 primary):**
- OWASP API Security Top 10 2023, API5 Broken Function Level Authorization — https://owasp.org/API-Security/editions/2023/en/0xa5-broken-function-level-authorization/ — Tier 1
- OWASP ASVS 4.0.3, V4.1 General Access Control — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- OWASP Top 10 2021, A01 Broken Access Control — https://owasp.org/Top10/A01_2021-Broken_Access_Control/ — Tier 1

**8. Cross-references:**
- See also: Item 5 (Server-side authz), Item 27 (Audit log of admin actions).

**9. Estimated time to retrofit:**
1-2 weeks for medium-size apps.

<!-- ITEM-7 COMPLETE -->

### Item 8 — Multi-tenant isolation enforced server-side (RLS or scoped query helper)

**Category:** Mandatory
**Triggers when:** always for any multi-tenant app (every B2B SaaS)

**1. What exactly:**
Every query that touches tenant-scoped data must filter by `tenant_id` derived from the authenticated principal — never from request body, query string, or path parameter. Two acceptable patterns: (a) Postgres Row-Level Security with a `current_setting('app.tenant_id')` GUC set at the start of each transaction by trusted middleware; (b) a query-builder wrapper that injects the tenant filter automatically and rejects raw SQL. Forbid bare `db.query` calls in business code.

**2. Why mandatory (failure mode):**
Cross-tenant data leakage is the existential B2B SaaS bug — a single missed predicate exposes every other customer's data. Examples are typically silenced by NDAs, but the Atlassian Confluence 2022 incident (CVE-2022-26134) and recurring HubSpot/Mailchimp postmortems show the pattern: one query without the tenant predicate returns rows from all tenants. RLS makes this fail-closed: the GUC is unset → no rows visible.

**3. Minimum implementation:**
```sql
ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation ON invoices
  USING (tenant_id = current_setting('app.tenant_id')::uuid);
```
```typescript
export async function withTenant<T>(
  tenantId: string,
  fn: (c: PoolClient) => Promise<T>,
): Promise<T> {
  const client = await pool.connect();
  try {
    await client.query("BEGIN");
    await client.query("SELECT set_config('app.tenant_id', $1, true)", [tenantId]);
    const out = await fn(client);
    await client.query("COMMIT");
    return out;
  } catch (e) {
    await client.query("ROLLBACK"); throw e;
  } finally { client.release(); }
}
```

**4. Failure modes of the minimum implementation:**
RLS is bypassed by table owners (the migration role); business code must connect as a non-superuser. Forgetting `set_config` returns zero rows (fail-closed) — that's the desired property but causes false outages if middleware is missed; alert on "0-row queries from authenticated traffic". Connection pooling: ensure `set_config(..., true)` is transaction-local.

**5. Validation method:**
Set `app.tenant_id='aaa'`, insert a row; switch to `bbb`, `SELECT * FROM invoices` must return empty. CI: a fuzzer that crafts requests with manipulated `tenant_id` in body/headers and asserts 403 or empty result.

**6. Why AI tools systematically miss this:**
Stack-default mismatch + training-data underrepresentation. Most ORM tutorials are single-tenant. Generated code reads `tenantId` from `req.body.tenant_id` because that "matches the form". RLS appears in <1% of Node tutorials.

**7. Sources (≥2 Tier-1 primary):**
- PostgreSQL Documentation, Row Security Policies — https://www.postgresql.org/docs/current/ddl-rowsecurity.html — Tier 1
- OWASP ASVS 4.0.3, V4.2 Operation Level Access Control — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- OWASP API Security Top 10 2023, API1 Broken Object Level Authorization — https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/ — Tier 1

**8. Cross-references:**
- See also: Item 6 (BOLA), database.md (multi-tenant schema).
- Required for: Item 32 (Data classification per tenant).

**9. Estimated time to retrofit:**
2-6 weeks for query-helper retrofit; 4-12 weeks for RLS adoption on a mature schema (each table needs a policy, role separation, migration role auditing).

<!-- ITEM-8 COMPLETE -->

### Item 9 — Schema-based input validation at the trust boundary (Zod, allowlist)

**Category:** Mandatory
**Triggers when:** always (any HTTP/RPC handler accepting client input)

**1. What exactly:**
Every request handler validates `body`, `params`, and `query` against a Zod (or Valibot/Yup) schema before any business logic runs. Allowlist: declare exactly the fields you accept — `.strict()` so unknown fields cause rejection. Coerce types only after validation passes. Reject on first error; do not silently ignore. Forbid `Object.assign(model, req.body)` patterns.

**2. Why mandatory (failure mode):**
Without trust-boundary validation, every downstream layer must defend against malformed input — and one missed defense is a vuln. Mass-assignment (Item 14), SQL injection (Item 10), and prototype pollution all exploit unvalidated inputs reaching deeper code. Specifically prototype-pollution incidents — including the GitHub `merge` package CVE-2018-16469 family — flow from accepting `__proto__` keys verbatim.

**3. Minimum implementation:**
```typescript
import { z } from 'zod';

const CreateInvoice = z.object({
  customerId: z.string().uuid(),
  amountCents: z.number().int().positive().max(1_000_00),
  description: z.string().min(1).max(500),
}).strict();

app.post('/invoices', requireAuth, require('invoice:create'), async (req, res) => {
  const parsed = CreateInvoice.safeParse(req.body);
  if (!parsed.success) return res.status(400).json({ error: parsed.error.flatten() });
  const inv = await createInvoice(req.principal!.tenantId, parsed.data);
  res.status(201).json(inv);
});
```

**4. Failure modes of the minimum implementation:**
Zod errors leak field names that may be sensitive — flatten and sanitize before returning. Schemas drift from DB schema; generate from one source (drizzle-zod, prisma-zod) where possible.

**5. Validation method:**
Send a request with an extra field — must 400. Send with a missing required field — must 400 with field-specific error. Coverage gate: every handler must reference a schema name (lint rule) — any handler reading `req.body.x` directly fails CI.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance. `req.body.x` is shorter than declaring a schema. LLMs frequently destructure with optional chaining and TypeScript casts (`req.body as CreateInvoiceDto`) that erase rather than verify the runtime shape.

**7. Sources (≥2 Tier-1 primary):**
- OWASP ASVS 4.0.3, V5 Validation, Sanitization and Encoding — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- OWASP Top 10 2021, A03 Injection — https://owasp.org/Top10/A03_2021-Injection/ — Tier 1
- OWASP API Security Top 10 2023, API3 Broken Object Property Level Authorization — https://owasp.org/API-Security/editions/2023/en/0xa3-broken-object-property-level-authorization/ — Tier 1

**8. Cross-references:**
- See also: Item 14 (Mass assignment), Item 10 (SQL injection).

**9. Estimated time to retrofit:**
2-4 weeks for a 50-handler app; longer if response shape is also unvalidated (recommend, but not strictly required).

<!-- ITEM-9 COMPLETE -->

### Item 10 — Parameterized queries and ORM-managed SQL (no string interpolation)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
All SQL is constructed with placeholders or via an ORM/query-builder that parameterizes. Forbid template-literal SQL containing user input (`` `SELECT ... WHERE id = ${id}` ``). For dynamic identifiers (table names, column names) — which placeholders cannot bind — use an allowlist mapping or `pg-format`'s `%I` identifier escape; never interpolate raw strings. Use Prisma, Drizzle, Kysely, or `pg`'s parameterized API.

**2. Why mandatory (failure mode):**
SQL injection is OWASP A03 and remains in the wild despite being a 25-year-old class. Recent: MOVEit Transfer 2023 (CVE-2023-34362) — Cl0p ransomware exfiltrated data from ≥2,500 organizations including BBC, British Airways, US federal agencies. Heartland Payment Systems 2008 was a single-vector SQLi → 134M cards.

**3. Minimum implementation:**
```typescript
import { Pool } from 'pg';
const pool = new Pool();

// Bad:  await pool.query(`SELECT * FROM users WHERE email='${email}'`);
// Good:
export async function findUser(email: string) {
  const { rows } = await pool.query(
    'SELECT id, email FROM users WHERE email = $1',
    [email],
  );
  return rows[0];
}
```

**4. Failure modes of the minimum implementation:**
Parameter binding doesn't help with dynamic ORDER BY or column names — those are common bypass paths. For sort fields, allowlist with a mapping `{ name: 'name', email: 'email' }` and reject unknown keys. Stored-procedure injection still possible if procedures concatenate input internally — audit them too.

**5. Validation method:**
Static analysis: a custom ESLint rule rejecting tagged template `sql\`...\`` that contains `${` outside of `sql.identifier` or `sql.raw` allowed wrappers. Negative test: `' OR '1'='1` in an email field — query returns no rows and DB log shows the literal as parameter, not in SQL text.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance. Template literals with `${}` are the natural completion in TypeScript; LLMs emit them when reaching for "build this query dynamically". They also frequently use `pg`'s `unsafe` query patterns when the prompt asks for "performance" or "complex query".

**7. Sources (≥2 Tier-1 primary):**
- OWASP Top 10 2021, A03 Injection — https://owasp.org/Top10/A03_2021-Injection/ — Tier 1
- OWASP ASVS 4.0.3, V5.3 Output Encoding and Injection Prevention — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- CISA Alert AA23-158A "MOVEit Transfer Vulnerability" — https://www.cisa.gov/news-events/cybersecurity-advisories/aa23-158a — Tier 1

**8. Cross-references:**
- See also: Item 9 (Input validation), Item 14 (Mass assignment).

**9. Estimated time to retrofit:**
1-2 weeks per service; weeks more if dynamic-identifier patterns are deeply embedded.

<!-- ITEM-10 COMPLETE -->

### Item 11 — OS command-injection prevention (execFile, never exec, with array args)

**Category:** Mandatory
**Triggers when:** always (any code path that spawns a child process from user input)

**1. What exactly:**
Never call `child_process.exec`, `execSync`, or `spawn(..., { shell: true })` with strings derived from user input. Use `child_process.execFile` (or `spawn` with `shell: false`, the default) and pass arguments as an array. For shelling out to known binaries, the binary path is a constant; user-supplied data is only ever an argv element. If a feature genuinely needs shell metacharacters, use a high-level library (e.g. `sharp` for images instead of ImageMagick CLI, `pdf-lib` instead of `pdftk`).

**2. Why mandatory (failure mode):**
Command injection is one of the original OWASP A03 patterns and remains in the wild. Real recent: GitLab CVE-2022-2884 (RCE via repo import URL passed to a shell), TeamCity CVE-2023-42793 (auth bypass + RCE via shell construction). The cost of a single injection is full host takeover; the defense is one line of code.

**3. Minimum implementation:**
```typescript
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
const exec = promisify(execFile);

// Bad:  exec(`pdftk input.pdf cat ${userPages} output out.pdf`)
// Good:
export async function extractPages(input: string, pages: string) {
  if (!/^[0-9,\-]+$/.test(pages)) throw new Error('invalid pages');
  return exec('pdftk', [input, 'cat', pages, 'output', 'out.pdf'], {
    timeout: 30_000,
    maxBuffer: 10 * 1024 * 1024,
  });
}
```

**4. Failure modes of the minimum implementation:**
`execFile` still passes argv to the binary — if the binary itself shells out (legacy wrapper scripts, ImageMagick `delegates.xml`), you re-introduce the vector. Verify the target binary's argument handling. Add a `timeout` and `maxBuffer` to bound resource use.

**5. Validation method:**
Negative test: pass `pages = "1; rm -rf /tmp/foo"` — must reject at validation. Static analysis: an ESLint rule banning `child_process.exec` and `child_process.execSync` outright; allow only `execFile` and `spawn` (with explicit `shell: false`).

**6. Why AI tools systematically miss this:**
Path-of-least-resistance + outdated-pattern preference. `exec` accepts a single string and is the shortest completion; `execFile` requires splitting argv. Many StackOverflow accepted answers from 2010-2016 use `exec` with template literals — that pattern dominates training data.

**7. Sources (≥2 Tier-1 primary):**
- OWASP Top 10 2021, A03 Injection — https://owasp.org/Top10/A03_2021-Injection/ — Tier 1
- OWASP ASVS 4.0.3, V5.3.8 (OS Command Injection) — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- Node.js Security Best Practices — https://nodejs.org/en/learn/getting-started/security-best-practices — Tier 1

**8. Cross-references:**
- See also: Item 24 (Image processing), Item 12 (SSRF — same trust-boundary concept).

**9. Estimated time to retrofit:**
Hours per call site once identified; days to find them all in a mature codebase.

<!-- ITEM-11 COMPLETE -->

### Item 12 — SSRF prevention (deny private IPs, IMDSv2, allowlist destinations)

**Category:** Mandatory
**Triggers when:** always (any feature that fetches a URL on the user's behalf — webhooks, image proxies, "import from URL", OAuth callbacks)

**1. What exactly:**
Server-side outbound HTTP from user-supplied URLs must (a) resolve the hostname, (b) reject any address in private/reserved ranges (RFC 1918, link-local 169.254/16 — including AWS IMDS 169.254.169.254 — loopback 127/8, IPv6 unique-local fc00::/7, IPv6 link-local fe80::/10), (c) re-validate after redirects (DNS rebinding), (d) prefer an explicit allowlist of destination hosts when the feature allows. On AWS specifically, enforce IMDSv2 on every EC2 instance (token-required metadata) so even a successful SSRF can't read instance credentials trivially.

**2. Why mandatory (failure mode):**
Capital One 2019 — Paige Thompson exploited SSRF on an EC2-hosted WAF to read IMDSv1 instance credentials, then pulled 100M customer records from S3. The RCA pattern is canonical: server fetched a user-controlled URL, hit `http://169.254.169.254/latest/meta-data/iam/security-credentials/`, exfiltrated keys. SSRF is OWASP A10:2021 directly because of this class.

**3. Minimum implementation:**
```typescript
import { lookup } from 'node:dns/promises';
import net from 'node:net';

const PRIVATE = [/^10\./, /^192\.168\./, /^172\.(1[6-9]|2\d|3[0-1])\./,
                 /^127\./, /^169\.254\./, /^0\./];

async function assertPublic(host: string) {
  const { address } = await lookup(host);
  if (net.isIP(address) === 6) throw new Error('ipv6 not allowed');
  if (PRIVATE.some(r => r.test(address))) throw new Error('private addr');
}

export async function safeFetch(url: string) {
  const u = new URL(url);
  if (u.protocol !== 'https:') throw new Error('https only');
  await assertPublic(u.hostname);
  const res = await fetch(u, { redirect: 'manual', signal: AbortSignal.timeout(5000) });
  if (res.status >= 300 && res.status < 400) throw new Error('redirect blocked');
  return res;
}
```

**4. Failure modes of the minimum implementation:**
DNS rebinding: attacker's DNS returns public IP on first lookup, private IP on second. Mitigation: pin the resolved IP and use it for the actual TCP connection. The example also doesn't cover IPv6 ranges fully — block by category, not by regex, in production. Allow-known-hosts is strictly better than block-known-private when feasible.

**5. Validation method:**
Negative tests: `safeFetch('http://169.254.169.254/...')` must throw, `safeFetch('http://127.0.0.1:5432')`, `http://[::1]/`, `http://10.0.0.1/`, all must throw. Verify on AWS: `curl -s http://169.254.169.254/latest/meta-data/` from the running instance — must require token (IMDSv2). EC2 audit: `aws ec2 describe-instances --query 'Reservations[].Instances[].MetadataOptions'` — `HttpTokens` must equal `required`.

**6. Why AI tools systematically miss this:**
Training-data underrepresentation. SSRF defenses are subtle and recent (Capital One 2019 popularized them); pre-2019 fetch tutorials don't include them. LLMs emit `await fetch(req.body.url)` as the natural pattern.

**7. Sources (≥2 Tier-1 primary):**
- OWASP Top 10 2021, A10 Server-Side Request Forgery — https://owasp.org/Top10/A10_2021-Server-Side_Request_Forgery_(SSRF)/ — Tier 1
- OWASP API Security Top 10 2023, API7 SSRF — https://owasp.org/API-Security/editions/2023/en/0xa7-server-side-request-forgery/ — Tier 1
- AWS EC2 User Guide, "Use IMDSv2" — https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-IMDS-use-IMDSv2.html — Tier 1

**8. Cross-references:**
- See also: Item 23 (File upload — server fetches by URL), devops.md (egress firewall as defense-in-depth).

**9. Estimated time to retrofit:**
1 week per service once identified; weeks more to find every fetch site (search for `fetch(`, `axios.`, `got.`, `request(`).

<!-- ITEM-12 COMPLETE -->

### Item 13 — XSS prevention with context-aware encoding and Content-Security-Policy

**Category:** Mandatory
**Triggers when:** always (any HTML rendered from data — server templates, React components, emails)

**1. What exactly:**
(a) Use a templating/UI framework that escapes by default (React, Vue, Svelte, server templates with auto-escape). Forbid `dangerouslySetInnerHTML`, `v-html`, `{@html}` with anything other than a sanitized HTML AST (DOMPurify with a strict allowlist). (b) Set a strict Content-Security-Policy: `default-src 'self'; script-src 'self' 'nonce-<random>'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; require-trusted-types-for 'script'`. The nonce is generated per-request (`crypto.randomBytes(16)`) and added to every legitimate `<script>`. Forbid `'unsafe-inline'` and `'unsafe-eval'`.

**2. Why mandatory (failure mode):**
XSS = arbitrary JS in user context = full account takeover. Cookie HttpOnly flag (Item 3) prevents direct cookie theft, but a malicious script can still call privileged APIs as the user, set up keyloggers, or rotate sessions. CSP cuts the impact even when an XSS exists. Real cases: TweetDeck 2014 (stored XSS via tweet content), British Airways 2018 Magecart (stored XSS / supply-chain JS injection — ICO fined £20M), Discord/Slack-class incidents.

**3. Minimum implementation:**
```typescript
import crypto from 'node:crypto';
import express from 'express';

app.use((req, res, next) => {
  const nonce = crypto.randomBytes(16).toString('base64');
  res.locals.cspNonce = nonce;
  res.setHeader('Content-Security-Policy',
    [
      "default-src 'self'",
      `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'`,
      "style-src 'self'",
      "img-src 'self' data:",
      "object-src 'none'",
      "base-uri 'self'",
      "frame-ancestors 'none'",
      "require-trusted-types-for 'script'",
    ].join('; '),
  );
  next();
});
```

**4. Failure modes of the minimum implementation:**
`'strict-dynamic'` propagates trust to scripts loaded by trusted scripts — be aware of supply-chain risk. CSP with nonces breaks third-party tag-managers; isolate them or use SRI + hash-allowlist instead. Trusted Types isn't supported in Safari yet (2026); accept the polyfill or document the gap.

**5. Validation method:**
Run https://csp-evaluator.withgoogle.com/ against your `Content-Security-Policy` header — it must score "Strong CSP". curl test: `curl -i https://app.example.com/` and confirm header presence + `nonce-` value rotates per request. XSS regression: a stored field with `<img src=x onerror=alert(1)>` rendered into a page must not execute — verify in browser.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance. CSP is verbose and easy to break, so LLMs emit no CSP at all or `Content-Security-Policy: default-src *` to silence errors. They also frequently emit `dangerouslySetInnerHTML={{ __html: userBio }}` because it's the simplest way to "render formatted text".

**7. Sources (≥2 Tier-1 primary):**
- OWASP Top 10 2021, A03 Injection (XSS subsumed) — https://owasp.org/Top10/A03_2021-Injection/ — Tier 1
- OWASP ASVS 4.0.3, V5.3 Output Encoding and Injection Prevention — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- Google web.dev "Strict CSP" — https://web.dev/articles/strict-csp — Tier 1

**8. Cross-references:**
- See also: Item 21 (Other security headers), Item 3 (HttpOnly cookies — defense in depth).

**9. Estimated time to retrofit:**
1-2 weeks to add CSP without breaking the app; longer when third-party tags need to migrate to nonces/hashes.

<!-- ITEM-13 COMPLETE -->

### Item 14 — Mass assignment / over-posting prevention (allowlist updateable fields)

**Category:** Mandatory
**Triggers when:** always (any handler that updates a model from request body)

**1. What exactly:**
Never spread `req.body` into an ORM update or model constructor. Define a per-route allowlist schema of exactly the fields that route may write. Server-controlled fields (`isAdmin`, `tenantId`, `passwordHash`, `emailVerified`, `id`, `createdAt`) are never in the allowlist; they are set by trusted code paths only. For Prisma/Drizzle, build the update object from the validated Zod output, picking explicit keys.

**2. Why mandatory (failure mode):**
GitHub 2012 — a researcher exploited Rails mass assignment to add his SSH key to the rails project organization. Same class: HackerOne report against various platforms where users elevated themselves to admin by adding `"role": "admin"` to a profile-update PUT. OWASP API3:2023 covers exactly this.

**3. Minimum implementation:**
```typescript
const UpdateProfile = z.object({
  displayName: z.string().min(1).max(60),
  bio: z.string().max(500),
  avatarUrl: z.string().url(),
}).strict();

app.patch('/me', requireAuth, async (req, res) => {
  const parsed = UpdateProfile.safeParse(req.body);
  if (!parsed.success) return res.status(400).end();
  const { displayName, bio, avatarUrl } = parsed.data;
  await db.update(users)
    .set({ displayName, bio, avatarUrl })
    .where(eq(users.id, req.principal!.userId));
  res.status(204).end();
});
```

**4. Failure modes of the minimum implementation:**
Spreading `parsed.data` (`set({ ...parsed.data })`) regresses to mass assignment if the schema is later loosened. Lock down with explicit picks; CI lint rule that bans `set({ ...x })` and `Object.assign(model, x)` in update handlers.

**5. Validation method:**
Send `PATCH /me` with `{"displayName": "x", "isAdmin": true}` — schema rejects (strict mode) or DB row's `is_admin` remains false. Test for every server-controlled field.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance. Spreading `req.body` is the most concise update pattern and dominates ORM tutorials. LLMs do not distinguish between user-controlled and server-controlled fields when generating CRUD scaffolding.

**7. Sources (≥2 Tier-1 primary):**
- OWASP API Security Top 10 2023, API3 Broken Object Property Level Authorization — https://owasp.org/API-Security/editions/2023/en/0xa3-broken-object-property-level-authorization/ — Tier 1
- OWASP ASVS 4.0.3, V5.1.2 (Mass Parameter Assignment) — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- OWASP Top 10 2021, A04 Insecure Design — https://owasp.org/Top10/A04_2021-Insecure_Design/ — Tier 1

**8. Cross-references:**
- See also: Item 9 (Input validation), Item 6 (BOLA).

**9. Estimated time to retrofit:**
1-3 weeks for a typical CRUD app.

<!-- ITEM-14 COMPLETE -->

### Item 15 — TLS 1.3 minimum, HSTS preload, modern cipher suites

**Category:** Mandatory
**Triggers when:** always (every public endpoint)

**1. What exactly:**
Terminate TLS at a load balancer or reverse proxy configured for TLS 1.3 (RFC 8446) preferred, TLS 1.2 with strong AEAD ciphers as the floor, all of SSL 2/3, TLS 1.0, TLS 1.1 disabled. Send `Strict-Transport-Security: max-age=63072000; includeSubDomains; preload` and submit the apex domain to https://hstspreload.org. Redirect plain HTTP → HTTPS at the edge. Disable TLS compression (CRIME), disable renegotiation, enable OCSP stapling, prefer X25519 / P-256 ECDH key exchange.

**2. Why mandatory (failure mode):**
Without HSTS, an active MITM strips the TLS upgrade on first visit (sslstrip). Cookie `Secure` (Item 3) is bypassable in absence of HSTS via a sibling subdomain or initial HTTP load. Public coffee-shop networks remain hostile in 2026; corporate guest Wi-Fi includes interception proxies. HSTS preload removes the bootstrap problem (browser ships the rule).

**3. Minimum implementation:**
```typescript
// At the application layer (when not behind a TLS-terminating LB):
app.use((req, res, next) => {
  res.setHeader(
    'Strict-Transport-Security',
    'max-age=63072000; includeSubDomains; preload',
  );
  next();
});
```
TLS configuration belongs at the LB/proxy. For Nginx: `ssl_protocols TLSv1.3 TLSv1.2; ssl_ciphers ECDHE+AESGCM:ECDHE+CHACHA20:!aNULL; ssl_prefer_server_ciphers off;`.

**4. Failure modes of the minimum implementation:**
HSTS preload commits all subdomains to HTTPS forever — internal subdomains that are still HTTP will break. Inventory before submitting. `max-age` can't be reduced for users who already cached the directive; rolling back is painful.

**5. Validation method:**
https://www.ssllabs.com/ssltest/ score must be A or A+. `curl -I https://app.example.com/` includes the HSTS header. https://hstspreload.org status check confirms preload listing.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap — LLMs assume the "platform" terminates TLS and don't include HSTS-related code. They also frequently emit `max-age=31536000` without `preload` because the `preload` directive is rare in older docs.

**7. Sources (≥2 Tier-1 primary):**
- RFC 6797 (HTTP Strict Transport Security) — https://www.rfc-editor.org/rfc/rfc6797 — Tier 1
- RFC 8446 (TLS 1.3) — https://www.rfc-editor.org/rfc/rfc8446 — Tier 1
- OWASP ASVS 4.0.3, V9 Communication — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1

**8. Cross-references:**
- See also: Item 3 (Secure cookies), Item 21 (Headers), devops.md (LB config).

**9. Estimated time to retrofit:**
Hours at LB level; days for HSTS preload submission inventory.

<!-- ITEM-15 COMPLETE -->

### Item 16 — JWT pitfalls (alg allowlist, aud/iss enforcement, signature-before-claim)

**Category:** Mandatory
**Triggers when:** always (whenever JWTs are accepted as authentication or authorization tokens)

**1. What exactly:**
When verifying JWTs: (a) explicitly pin the expected algorithm (`RS256`/`ES256`/`EdDSA` for asymmetric, `HS256` for shared-secret service-to-service); never call a verifier that "auto-detects" the algorithm. Reject `alg: none` always. (b) Verify signature before reading any claim (most libraries do; some don't). (c) Validate `iss`, `aud`, `exp`, `nbf` on every verify. (d) Short access-token lifetime (≤15 min); refresh via opaque tokens (Item 2). (e) Use a JWKs endpoint with cached, signed keys — no inline `kid`-controlled URL fetches. (f) Never put PII or secrets in the JWT payload (it's base64url, not encrypted) unless using JWE.

**2. Why mandatory (failure mode):**
The "alg=none" / algorithm-confusion family of CVEs has been re-discovered every year since 2015 and continues. Recent: CVE-2022-21449 (Java psychic-signatures, ECDSA with all-zero values verifies). RFC 8725 was issued specifically to enumerate the booby traps. Microsoft Storm-0558 2023 — a stolen MSA consumer-account signing key was used to forge Azure AD tokens because token-validation logic accepted a key not actually scoped to the audience.

**3. Minimum implementation:**
```typescript
import { jwtVerify, createRemoteJWKSet } from 'jose';

const JWKS = createRemoteJWKSet(new URL(`${process.env.IDP_URL}/.well-known/jwks.json`));

export async function verifyAccessToken(token: string) {
  const { payload } = await jwtVerify(token, JWKS, {
    algorithms: ['RS256'],          // pin
    issuer: process.env.IDP_URL!,
    audience: process.env.API_AUD!,
    clockTolerance: 5,
  });
  return payload;
}
```

**4. Failure modes of the minimum implementation:**
JWKS endpoints can rotate keys; `jose` caches by default but a misconfigured TTL causes either stale-key denials or slow rotations. If you sign your own tokens, prefer EdDSA (`Ed25519`) over RS256 for forward-looking simplicity.

**5. Validation method:**
Negative tests: forge a token with `alg: none` and an unsigned payload — must reject. Forge with `alg: HS256` and the public key as the HMAC secret (algorithm-confusion attack) — must reject. Tamper a single character of the signature — must reject.

**6. Why AI tools systematically miss this:**
Outdated-pattern preference. Pre-2019 JWT examples often use `jwt.verify(token, secret)` without `algorithms` option — many such examples remain in training data. The "alg=none" historical bug (Auth0 advisory 2015) doesn't appear prominently in completion priors.

**7. Sources (≥2 Tier-1 primary):**
- RFC 8725 (JSON Web Token Best Current Practices) — https://www.rfc-editor.org/rfc/rfc8725 — Tier 1
- OWASP ASVS 4.0.3, V3.5 Token-based Session Management — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- Microsoft MSRC, Storm-0558 token-forging incident analysis — https://msrc.microsoft.com/blog/2023/09/results-of-major-technical-investigations-for-storm-0558-key-acquisition/ — Tier 1

**8. Cross-references:**
- See also: Item 2 (OAuth 2.1 PKCE), Item 17 (CSPRNG).

**9. Estimated time to retrofit:**
1-3 days per service.

<!-- ITEM-16 COMPLETE -->

### Item 17 — CSPRNG for all security tokens (crypto.randomBytes, never Math.random)

**Category:** Mandatory
**Triggers when:** always (any token, ID, salt, nonce, recovery code, session ID)

**1. What exactly:**
All security-relevant random values come from `crypto.randomBytes` / `crypto.randomUUID` (Node) — backed by OS CSPRNG (`/dev/urandom`, `BCryptGenRandom`). Forbid `Math.random()` for anything that determines authority or uniqueness. Token entropy ≥128 bits (16 bytes) — encode as base64url for URL-safe transport. UUIDs used as security tokens must be v4 (random) — never v1 (timestamp+MAC).

**2. Why mandatory (failure mode):**
`Math.random` outputs are predictable from a few observed values; researchers have demonstrated full state recovery. If session IDs or password-reset tokens come from `Math.random`, an attacker mints valid tokens for any user. UUIDv1 leaks the generating host's MAC and a high-resolution timestamp — predictable enough to enumerate.

**3. Minimum implementation:**
```typescript
import crypto from 'node:crypto';

export function newToken(bytes = 32): string {
  return crypto.randomBytes(bytes).toString('base64url');
}

export function newId(): string {
  return crypto.randomUUID(); // v4
}
```

**4. Failure modes of the minimum implementation:**
At very early process boot, `/dev/urandom` may briefly under-seed; modern Linux kernels block until seeded, but containerized environments with no entropy source can stall. Long-form: rely on the kernel's blocking `getrandom(2)` semantics.

**5. Validation method:**
Statistical sanity: generate 1M tokens, no collisions and uniform byte distribution. Code search: any use of `Math.random` in security-adjacent paths fails review.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance. `Math.random()` is one short call; `crypto.randomBytes(32).toString('hex')` is longer. LLMs especially default to `Math.random` for "generate a quick random ID" prompts.

**7. Sources (≥2 Tier-1 primary):**
- OWASP ASVS 4.0.3, V6.3 Random Values — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- OWASP Top 10 2021, A02 Cryptographic Failures — https://owasp.org/Top10/A02_2021-Cryptographic_Failures/ — Tier 1
- Node.js Crypto API, `crypto.randomBytes` — https://nodejs.org/api/crypto.html#cryptorandombytessize-callback — Tier 1

**8. Cross-references:**
- See also: Item 18 (Reset tokens), Item 33 (Encryption keys).

**9. Estimated time to retrofit:**
Hours per call site.

<!-- ITEM-17 COMPLETE -->

### Item 18 — Password reset tokens: single-use, short-lived, hashed at rest

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Password-reset tokens are: (a) ≥128 bits from CSPRNG (Item 17); (b) lifetime ≤30 min from issue; (c) single-use — invalidate on first use AND on any subsequent successful auth/password change; (d) stored hashed (SHA-256 is fine here — pre-image resistance, not slow KDF needed because tokens are high-entropy); (e) the email response is identical for "user exists" and "user does not exist" — no enumeration; (f) the reset link uses HTTPS and a path that doesn't appear in HTTP Referer.

**2. Why mandatory (failure mode):**
Long-lived or replayable reset tokens enable account takeover via inbox compromise, link logging by mail relays, or shoulder-surfing. Storing tokens plaintext in DB means a DB read = mass account takeover. Enumeration response (different message for unknown email) lets attackers harvest valid emails for credential stuffing (Item 4).

**3. Minimum implementation:**
```typescript
import crypto from 'node:crypto';

export async function startReset(email: string) {
  const user = await findUserByEmail(email);
  // identical response either way:
  if (user) {
    const raw = crypto.randomBytes(32).toString('base64url');
    const hash = crypto.createHash('sha256').update(raw).digest('hex');
    await db.insert(resetTokens).values({
      userId: user.id, tokenHash: hash,
      expiresAt: new Date(Date.now() + 30 * 60 * 1000),
    });
    await sendMail(email, `https://app.example.com/reset?t=${raw}`);
  }
  return { ok: true };
}
```

**4. Failure modes of the minimum implementation:**
A user who triggered reset by accident is locked out by a later legitimate password change (acceptable). Race condition if two reset emails are issued; ensure only-most-recent token is valid. SMTP delivery delays past 30 min cause UX friction; document.

**5. Validation method:**
Use the link twice — second use must 410. Sleep 31 min, use once — must 410. Inspect `reset_tokens.token_hash` — never raw token. Time the response of `startReset('exists@x')` vs `startReset('doesnotexist@x')` — must be statistically equal.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. Many tutorials store the raw token in DB ("we'll just compare strings"). The single-use invalidation on next login is rarely shown. Enumeration-safe response is a research-paper-tier subtlety LLMs often omit.

**7. Sources (≥2 Tier-1 primary):**
- OWASP ASVS 4.0.3, V2.5 Credential Recovery — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- NIST SP 800-63B §5.1.1.2 — https://pages.nist.gov/800-63-3/sp800-63b.html — Tier 1
- OWASP Top 10 2021, A07 Identification and Authentication Failures — https://owasp.org/Top10/A07_2021-Identification_and_Authentication_Failures/ — Tier 1

**8. Cross-references:**
- See also: Item 1 (Argon2id — re-hash on reset), Item 17 (CSPRNG).

**9. Estimated time to retrofit:**
2-4 days.

<!-- ITEM-18 COMPLETE -->

### Item 19 — No secrets in repo: gitleaks pre-commit + GitHub push protection

**Category:** Mandatory
**Triggers when:** always (the moment you run `git init`)

**1. What exactly:**
(a) Pre-commit hook running `gitleaks` (or `trufflehog`) blocks commits containing high-entropy strings or known secret formats (AWS keys, GitHub tokens, Stripe keys, Slack webhooks). (b) `.gitignore` includes `.env*` (keep `.env.example` only), `*.pem`, `*.p12`, `id_rsa*`, `secrets/`. (c) GitHub repository has Push Protection enabled (Secret scanning + push protection block). (d) On secret detection in history (even after fix), the secret is rotated immediately — git history is forever. (e) CI gate: same `gitleaks` run as a workflow on every PR.

**2. Why mandatory (failure mode):**
Once a secret hits a public repo (or even private — many breaches involve dev-laptop compromise of cloned repos), assume it is compromised. Rewriting history doesn't help: GitHub events archives, npm-style packages, search bots cache. Real cases: Toyota 2022 — credentials in a public GitHub repo for 5 years exposed 296k customer records; Uber 2016 — AWS keys in private GitHub repo accessed via stolen creds → 57M user records; npm event-stream 2018 — token leak enabled supply-chain compromise.

**3. Minimum implementation:**
```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.21.2
    hooks:
      - id: gitleaks
```
```yaml
# .github/workflows/secrets.yml
name: secrets
on: [pull_request, push]
jobs:
  gitleaks:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }
      - uses: gitleaks/gitleaks-action@v2
        env: { GITLEAKS_LICENSE: ${{ secrets.GITLEAKS_LICENSE }} }
```

**4. Failure modes of the minimum implementation:**
Detection has false-negatives on custom secret formats (internal API keys); add custom regex rules. Push Protection bypasses are auditable but possible; review the audit log monthly. Pre-commit alone doesn't help if developers use `--no-verify`; pair with server-side enforcement.

**5. Validation method:**
Try to commit a string `AKIAIOSFODNN7EXAMPLE12345` — pre-commit must block. Try to push the same to GitHub — push must be rejected with secret-scanning message.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. LLMs treat secret hygiene as "the user will configure their CI". They cheerfully `git add .env` if asked to "save my work" without prompting and frequently commit `config.json` containing API keys when iterating quickly.

**7. Sources (≥2 Tier-1 primary):**
- OWASP ASVS 4.0.3, V14.1 Build Configuration / V14.4 Configuration — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- GitHub Security, Secret scanning and push protection — https://docs.github.com/en/code-security/secret-scanning — Tier 1
- OWASP Top 10 2021, A05 Security Misconfiguration — https://owasp.org/Top10/A05_2021-Security_Misconfiguration/ — Tier 1

**8. Cross-references:**
- See also: Item 20 (Secret manager), devops.md (CI hygiene).

**9. Estimated time to retrofit:**
Half a day to set up; days to weeks to remediate any historical leaks (rotation across all dependent systems).

<!-- ITEM-19 COMPLETE -->

### Item 20 — Secrets loaded from a secret manager at runtime, not from `.env`

**Category:** Mandatory
**Triggers when:** always for staging/prod (dev may use `.env.local`, never committed)

**1. What exactly:**
Production process boot fetches secrets from a managed store: AWS Secrets Manager, GCP Secret Manager, HashiCorp Vault, Doppler, or Kubernetes External Secrets. The runtime IAM identity (instance role, workload identity, K8s ServiceAccount with IRSA/OIDC) authenticates — no static credential file on disk. Secrets land in process env at boot or are pulled lazily; they never appear in container images or git. Each environment has independent secret values; no shared "shared-prod-staging" secret.

**2. Why mandatory (failure mode):**
`.env` files leak via misconfigured Docker `ADD` instructions, build-cache layers, container-image registries with public access (Travis CI 2022 incident leaked tokens), or compromised CI workers (Codecov 2021 — the bash uploader was modified to exfiltrate env vars from CI runners → impacted hundreds of orgs including GoDaddy, Confluent, Rapid7, HashiCorp). A managed secret store is also the only practical foundation for rotation (Item 26-equivalent).

**3. Minimum implementation:**
```typescript
import { SecretsManagerClient, GetSecretValueCommand }
  from '@aws-sdk/client-secrets-manager';

const sm = new SecretsManagerClient({});

export async function loadSecrets() {
  const { SecretString } = await sm.send(
    new GetSecretValueCommand({ SecretId: process.env.SECRETS_ARN! }),
  );
  const parsed = JSON.parse(SecretString!);
  for (const [k, v] of Object.entries(parsed)) process.env[k] = v as string;
}
```

**4. Failure modes of the minimum implementation:**
Secret fetch on cold start adds latency; cache in memory and refresh on a schedule. If the secret manager is down, app cannot boot — that is intentional (fail-closed). Avoid logging the response object.

**5. Validation method:**
Image audit: `docker run --entrypoint env <image>` from a clean pull — no production secrets present. `aws iam get-role-policy` confirms the runtime role has only `secretsmanager:GetSecretValue` for the specific secret ARN.

**6. Why AI tools systematically miss this:**
Stack-default mismatch. `dotenv` is the dominant tutorial pattern; `process.env.X` from a checked-in `.env` "just works" locally and LLMs replicate it for prod. Cloud-secret-manager wiring is verbose and varies per cloud — LLMs default to `dotenv`.

**7. Sources (≥2 Tier-1 primary):**
- OWASP ASVS 4.0.3, V6.4 Secret Management — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- The Twelve-Factor App, Config — https://12factor.net/config — Tier 1
- Codecov Security Update — https://about.codecov.io/security-update/ — Tier 1

**8. Cross-references:**
- See also: Item 19 (No secrets in repo), Item 33 (KMS for data keys).

**9. Estimated time to retrofit:**
2-5 days for a single service; weeks across an organization with many services.

<!-- ITEM-20 COMPLETE -->

### Item 21 — Security headers via Helmet defaults plus Permissions-Policy / COOP / COEP

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Set on every HTML response: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` (or `frame-ancestors 'none'` in CSP — Item 13), `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=()` (allowlist features actually used), `Cross-Origin-Opener-Policy: same-origin`, `Cross-Origin-Resource-Policy: same-site`, `Cross-Origin-Embedder-Policy: require-corp` (only if your app supports SharedArrayBuffer-tier isolation; otherwise omit COEP). Use `helmet()` for sensible defaults plus per-route overrides.

**2. Why mandatory (failure mode):**
Each header closes a class: nosniff blocks MIME-sniffing XSS where an `image/svg+xml` is interpreted as JS, X-Frame-Options/frame-ancestors blocks clickjacking, Referrer-Policy stops query-string secret leaks via Referer, Permissions-Policy denies a compromised page access to powerful APIs, COOP/CORP harden against Spectre-class cross-origin reads.

**3. Minimum implementation:**
```typescript
import helmet from 'helmet';

app.use(helmet({
  contentSecurityPolicy: false, // managed separately (Item 13)
  crossOriginOpenerPolicy: { policy: 'same-origin' },
  crossOriginResourcePolicy: { policy: 'same-site' },
  referrerPolicy: { policy: 'strict-origin-when-cross-origin' },
}));

app.use((req, res, next) => {
  res.setHeader('Permissions-Policy',
    'camera=(), microphone=(), geolocation=(), payment=()');
  next();
});
```

**4. Failure modes of the minimum implementation:**
COEP can break legitimate third-party embeds; test before enabling. Helmet defaults shift across major versions; pin and revisit on upgrade.

**5. Validation method:**
https://securityheaders.com/?q=https://app.example.com — score must be A or A+. `curl -I` confirms each header.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance. LLMs forget headers because they don't change app behavior visibly. Helmet adoption is common, but per-route Permissions-Policy and COOP rarely appear in completions.

**7. Sources (≥2 Tier-1 primary):**
- OWASP ASVS 4.0.3, V14.4 HTTP Security Headers — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- OWASP Top 10 2021, A05 Security Misconfiguration — https://owasp.org/Top10/A05_2021-Security_Misconfiguration/ — Tier 1
- Mozilla Web Security Guidelines — https://infosec.mozilla.org/guidelines/web_security — Tier 1

**8. Cross-references:**
- See also: Item 13 (CSP), Item 22 (CORS).

**9. Estimated time to retrofit:**
2-4 hours per app; longer when COEP is desired.

<!-- ITEM-21 COMPLETE -->

### Item 22 — CORS allowlist with explicit origins; never `*` with credentials

**Category:** Mandatory
**Triggers when:** always (any cross-origin browser API)

**1. What exactly:**
`Access-Control-Allow-Origin` is set per-request to the exact value in the `Origin` request header IF that origin is in your allowlist; otherwise omit the header. Forbid `Access-Control-Allow-Origin: *` together with `Access-Control-Allow-Credentials: true` (browsers reject this combination, but the misconfig signals carelessness). Forbid reflecting arbitrary `Origin` values. Pre-flight (`OPTIONS`) must mirror the same allowlist; `Access-Control-Allow-Methods` and `-Headers` must be explicit lists, not `*`.

**2. Why mandatory (failure mode):**
A wide CORS policy turns CSRF protections into theater — a malicious site reads private API responses cross-origin. Real cases: numerous bug-bounty disclosures (HackerOne reports against Glassdoor, Slack, others) of `Access-Control-Allow-Origin: <attacker.com>` reflection. With credentials, the attacker reads the victim's authenticated data.

**3. Minimum implementation:**
```typescript
const ALLOW = new Set([
  'https://app.example.com',
  'https://admin.example.com',
]);

app.use((req, res, next) => {
  const origin = req.headers.origin;
  if (origin && ALLOW.has(origin)) {
    res.setHeader('Access-Control-Allow-Origin', origin);
    res.setHeader('Vary', 'Origin');
    res.setHeader('Access-Control-Allow-Credentials', 'true');
    res.setHeader('Access-Control-Allow-Methods', 'GET, POST, PATCH, DELETE');
    res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization');
  }
  if (req.method === 'OPTIONS') return res.status(204).end();
  next();
});
```

**4. Failure modes of the minimum implementation:**
Suborigin allowlists need exact match including port. Wildcards in subdomains require regex — keep them anchored (`^https://[a-z0-9-]+\.example\.com$`) and test the regex.

**5. Validation method:**
`curl -i -H 'Origin: https://evil.example' https://api.example.com/x` — response must NOT include `Access-Control-Allow-Origin: https://evil.example`. With allowed origin: header must echo back exactly.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance. `app.use(cors())` with default `*` "fixes the CORS error" the dev sees in console; LLMs emit it without configuring origins. Same is true for `Access-Control-Allow-Origin: *` headers in framework templates.

**7. Sources (≥2 Tier-1 primary):**
- OWASP ASVS 4.0.3, V14.5.3 (CORS) — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- OWASP Top 10 2021, A05 Security Misconfiguration — https://owasp.org/Top10/A05_2021-Security_Misconfiguration/ — Tier 1
- MDN, Cross-Origin Resource Sharing — https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS — Tier 1

**8. Cross-references:**
- See also: Item 3 (SameSite cookies), Item 21 (Other headers).

**9. Estimated time to retrofit:**
Hours.

<!-- ITEM-22 COMPLETE -->

### Item 23 — File upload validation: magic-byte sniffing, size limit, isolated storage

**Category:** Mandatory
**Triggers when:** always (any endpoint accepting user-uploaded files)

**1. What exactly:**
(a) Reject by `Content-Length` exceeding the per-route limit before reading body. (b) Sniff actual bytes using a magic-number library (`file-type`) — never trust the `Content-Type` header or filename extension. (c) Allowlist of accepted MIME types per feature (e.g. avatar = jpeg/png/webp only). (d) Store on object storage (S3/GCS) under randomized opaque keys; never store under user-controlled filenames inside the web root. (e) Serve via signed URLs or via a handler that re-emits with `Content-Disposition: attachment` and `Content-Security-Policy: default-src 'none'`. (f) Strip metadata (EXIF location data) for image uploads.

**2. Why mandatory (failure mode):**
File-upload bugs deliver: (i) RCE when a `.php`/`.jsp` is uploaded into a web root that executes it (still common in PHP apps), (ii) stored XSS when an SVG is rendered inline, (iii) PII leakage when EXIF GPS is preserved, (iv) DoS via zip-bombs and pixel-flood images. Jira's CVE-2022-26134 chain involved similar input-trust flaws. Avatar/SVG XSS has paid out ≥$10k bounties at major SaaS.

**3. Minimum implementation:**
```typescript
import { fileTypeFromBuffer } from 'file-type';
import multer from 'multer';

const upload = multer({ limits: { fileSize: 5 * 1024 * 1024 } });
const ALLOWED = new Set(['image/jpeg', 'image/png', 'image/webp']);

app.post('/avatar', requireAuth, upload.single('file'), async (req, res) => {
  if (!req.file) return res.status(400).end();
  const sniff = await fileTypeFromBuffer(req.file.buffer);
  if (!sniff || !ALLOWED.has(sniff.mime)) return res.status(415).end();
  const key = `${req.principal!.userId}/${crypto.randomUUID()}.${sniff.ext}`;
  await s3.send(new PutObjectCommand({
    Bucket: process.env.AVATARS_BUCKET, Key: key,
    Body: req.file.buffer, ContentType: sniff.mime,
    ServerSideEncryption: 'AES256',
  }));
  res.json({ key });
});
```

**4. Failure modes of the minimum implementation:**
Magic-byte detection can be fooled by polyglot files (valid JPEG + valid HTML); pair with `Content-Disposition: attachment` and a separate sandbox subdomain for serving. Image-decoder bugs (libvips, ImageMagick CVEs) require staying current — pin and patch.

**5. Validation method:**
Upload `payload.php` renamed to `.png` with PHP code in body — sniff rejects (PHP not in magic-byte signatures). Upload SVG with `<script>` — rejected (not in allowlist). Inspect S3 ACL — bucket is private, default `BlockPublicAccess` on.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. Tutorial uploads typically check `req.file.mimetype` (the client-asserted header) and stop. Magic-byte sniffing is a separate library import most LLMs skip.

**7. Sources (≥2 Tier-1 primary):**
- OWASP ASVS 4.0.3, V12 Files and Resources — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- OWASP Top 10 2021, A04 Insecure Design — https://owasp.org/Top10/A04_2021-Insecure_Design/ — Tier 1
- AWS S3 User Guide, Blocking public access — https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html — Tier 1

**8. Cross-references:**
- See also: Item 24 (Image processing), Item 12 (SSRF — fetch-by-URL feature variants).

**9. Estimated time to retrofit:**
1-2 weeks per upload feature when also moving storage off the app box.

<!-- ITEM-23 COMPLETE -->

### Item 24 — Image processing via library bindings (sharp/libvips); never shell to ImageMagick

**Category:** Mandatory
**Triggers when:** always (any code path that resizes/transcodes images from user input)

**1. What exactly:**
Use `sharp` (libvips bindings) for image transformations. Forbid `child_process.exec('convert ...')` against ImageMagick CLI with user-controlled arguments, paths, or filenames. If ImageMagick is unavoidable, run it inside a sandbox (gVisor, Firecracker, or at minimum a strict `policy.xml` disabling URL/MSL/EPHEMERAL coders). Pin versions and watch CVE feeds (libvips CVE-2024-XX, ImageMagick CVE-202x-yyyy keep coming).

**2. Why mandatory (failure mode):**
ImageTragick (CVE-2016-3714) — RCE via crafted MVG/MSL content reaching the `system()` delegate. Variants keep recurring; ImageMagick's policy.xml is the practical defense. Calling out of the language runtime to a binary that historically shells out is unsafe by default.

**3. Minimum implementation:**
```typescript
import sharp from 'sharp';

export async function makeThumbnail(input: Buffer): Promise<Buffer> {
  return sharp(input, { failOn: 'error' })
    .rotate()                 // honor EXIF orientation, then strip
    .resize(512, 512, { fit: 'cover' })
    .toFormat('webp', { quality: 80 })
    .withMetadata({})         // strip EXIF
    .toBuffer();
}
```

**4. Failure modes of the minimum implementation:**
libvips itself ships CVEs occasionally; pin and patch within 7 days of advisory. Resource limits: a malicious 50000×50000 PNG decompresses to 7.5 GB — set `sharp.cache(false)` and pre-validate dimensions via `sharp(buffer).metadata()` before processing.

**5. Validation method:**
Upload an MVG file disguised as PNG (Item 23 magic-byte check should already reject); separately, fuzz `sharp` with the AFL/libfuzzer corpus for libvips. Negative test: 50k×50k PNG → metadata check rejects before allocation.

**6. Why AI tools systematically miss this:**
Outdated-pattern preference. Pre-2018 image-resize tutorials use `gm` (GraphicsMagick) or `imagemagick` Node libraries that shell out. `sharp` is more recent and slightly different API; LLMs reach for the older pattern.

**7. Sources (≥2 Tier-1 primary):**
- OWASP ASVS 4.0.3, V12.5 File Download — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- OWASP Top 10 2021, A06 Vulnerable and Outdated Components — https://owasp.org/Top10/A06_2021-Vulnerable_and_Outdated_Components/ — Tier 1
- ImageMagick "Security Policy" documentation — https://imagemagick.org/script/security-policy.php — Tier 1

**8. Cross-references:**
- See also: Item 11 (Command injection), Item 23 (File upload).

**9. Estimated time to retrofit:**
1-2 days to swap to sharp.

<!-- ITEM-24 COMPLETE -->

### Item 25 — Structured logging with PII/secret redaction at the logger layer

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Use a structured JSON logger (pino, winston) with a redaction allow/deny rule applied at the logger level — not in each call site. Redact paths: `password`, `token`, `authorization`, `cookie`, `set-cookie`, `ssn`, `creditCard`, `dob`, `pan`. Default to "log only fields explicitly added to a per-domain context object"; bare `logger.info(req.body)` is forbidden by lint. Forward logs to a central system (Datadog, Loki, CloudWatch) and apply additional egress redaction before persistence.

**2. Why mandatory (failure mode):**
Logs leak secrets in three ways: (a) error objects include `password` from request bodies; (b) headers (`Authorization: Bearer ...`) are logged on incoming-request tracing; (c) external-API request/response captures include API keys. Real: GitHub disclosed in 2018 that a bug had captured plaintext passwords in internal logs (no breach but immediate forced reset). Twitter 2018 same class. Spinnaker postmortems list the same pattern.

**3. Minimum implementation:**
```typescript
import pino from 'pino';

export const logger = pino({
  level: process.env.LOG_LEVEL ?? 'info',
  redact: {
    paths: [
      'password', '*.password', 'token', '*.token',
      'req.headers.authorization', 'req.headers.cookie',
      'res.headers["set-cookie"]',
      'creditCard', '*.creditCard', 'pan', '*.pan',
      'ssn', '*.ssn', 'dob', '*.dob',
    ],
    censor: '[REDACTED]',
  },
});
```

**4. Failure modes of the minimum implementation:**
Redaction misses fields not in the path list — adopt allowlist-style logging where possible. Stack traces may include argument values; use Sentry's `beforeSend` to scrub. Third-party SDKs may log on their own — review.

**5. Validation method:**
Push a request including `Authorization: Bearer secret123`. Inspect log line — `authorization` field shows `[REDACTED]`. Fuzz: random subset of redact paths must always be redacted.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. LLMs default to `console.log(req)` or `logger.info({ req, res })`. Redaction config is verbose and rarely shown in tutorials.

**7. Sources (≥2 Tier-1 primary):**
- OWASP Top 10 2021, A09 Security Logging and Monitoring Failures — https://owasp.org/Top10/A09_2021-Security_Logging_and_Monitoring_Failures/ — Tier 1
- OWASP ASVS 4.0.3, V7 Error Handling and Logging — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- The Twelve-Factor App, Logs — https://12factor.net/logs — Tier 1

**8. Cross-references:**
- See also: Item 26 (No stack traces to client), Item 27 (Audit log), sre.md (logging pipeline).

**9. Estimated time to retrofit:**
3-7 days.

<!-- ITEM-25 COMPLETE -->

### Item 26 — Error handling: generic 500 to client, full trace server-side only

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
A single error-handling middleware: log the full error with stack and request correlation ID server-side; return to the client a generic JSON body with the correlation ID and a stable error code (`{ "error": "internal_error", "requestId": "..." }`). Never leak stack traces, library names, file paths, SQL fragments, or framework versions to the client. Production-mode build flag disables verbose error pages (`NODE_ENV=production`, but verify; many frameworks have additional flags).

**2. Why mandatory (failure mode):**
Stack traces feed reconnaissance — version disclosure points to known CVEs, file paths reveal app layout, error messages can contain table/column names that aid SQLi. OWASP A09. The fingerprint also shortens an attacker's discovery loop from days to minutes.

**3. Minimum implementation:**
```typescript
import { randomUUID } from 'node:crypto';

app.use((req, _res, next) => {
  (req as any).id = req.headers['x-request-id'] ?? randomUUID();
  next();
});

app.use((err: any, req: Request, res: Response, _next: NextFunction) => {
  logger.error({ err, reqId: (req as any).id, path: req.path }, 'unhandled');
  if (res.headersSent) return;
  res.status(500).json({ error: 'internal_error', requestId: (req as any).id });
});
```

**4. Failure modes of the minimum implementation:**
GraphQL responses by default include `extensions` with stack info — set `formatError` to scrub in prod. Some frameworks (Next.js dev server) leak; verify with prod build, not dev.

**5. Validation method:**
Force a route to throw — response body must contain only `{ error, requestId }`, no stack. Search response body for `at /` (typical stack frame) — must not appear. Look for framework version strings in response headers — strip via `app.disable('x-powered-by')`.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance. Default Express error response in dev mode shows full stack — LLMs replicate that "for debugging" without conditional gating on production.

**7. Sources (≥2 Tier-1 primary):**
- OWASP Top 10 2021, A09 Security Logging and Monitoring Failures — https://owasp.org/Top10/A09_2021-Security_Logging_and_Monitoring_Failures/ — Tier 1
- OWASP ASVS 4.0.3, V7.4 Error Handling — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- OWASP Top 10 2021, A05 Security Misconfiguration — https://owasp.org/Top10/A05_2021-Security_Misconfiguration/ — Tier 1

**8. Cross-references:**
- See also: Item 25 (Log redaction), sre.md (request-ID propagation).

**9. Estimated time to retrofit:**
1-2 days.

<!-- ITEM-26 COMPLETE -->

### Item 27 — Append-only audit log for security events

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Persist every security-relevant event to an append-only store: login success/failure, MFA challenge result, password change, role change, permission grant/revoke, API key creation, data export, admin action. Schema: `(id, ts, principal_id, tenant_id, event_type, target_type, target_id, ip, user_agent, request_id, metadata jsonb)`. Forbid UPDATE and DELETE on the table; use a Postgres role without those grants. Ship a tamper-evident copy to a separate system (CloudTrail equivalent or S3 with Object Lock) — at minimum, replicate to a different account/project.

**2. Why mandatory (failure mode):**
Without audit logs you cannot answer "what did the attacker do" after a breach — and SOC 2 / ISO 27001 / GDPR Art. 32 require the ability. Without tamper-evidence, an attacker who gains DB write can erase their tracks. Real cases: Uber 2022 breach RCA — investigators reconstructed timeline only because of independent audit logs in HashiCorp Vault and AWS CloudTrail.

**3. Minimum implementation:**
```sql
CREATE TABLE audit_log (
  id           bigserial PRIMARY KEY,
  ts           timestamptz NOT NULL DEFAULT now(),
  principal_id uuid,
  tenant_id    uuid,
  event_type   text NOT NULL,
  target_type  text,
  target_id    text,
  ip           inet,
  user_agent   text,
  request_id   uuid,
  metadata     jsonb NOT NULL DEFAULT '{}'::jsonb
);
REVOKE UPDATE, DELETE ON audit_log FROM app_role;
GRANT INSERT, SELECT ON audit_log TO app_role;
```
```typescript
export async function audit(ev: AuditEvent) {
  await db.insert(auditLog).values(ev);
}
```

**4. Failure modes of the minimum implementation:**
A DB-superuser breach can still tamper. Defense-in-depth: stream every insert to S3 with Object Lock (write-once-read-many) or to a separate logging account. Volume: high-traffic apps need partitioning or a dedicated log-store (Loki, Elastic, BigQuery).

**5. Validation method:**
Trigger every event type in CI; assert each lands in `audit_log` with the expected fields. As `app_role`, attempt `DELETE FROM audit_log WHERE 1=1` — must fail with insufficient privilege.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. LLMs assume "we have application logs already" — but app logs are not append-only and don't survive a breach. Audit-log tables, role separation, and replication to immutable storage almost never appear in tutorial code.

**7. Sources (≥2 Tier-1 primary):**
- OWASP Top 10 2021, A09 Security Logging and Monitoring Failures — https://owasp.org/Top10/A09_2021-Security_Logging_and_Monitoring_Failures/ — Tier 1
- OWASP ASVS 4.0.3, V7.1 Log Content / V7.3 Log Protection — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- NIST SP 800-53 Rev. 5, AU control family (Audit and Accountability) — https://csrc.nist.gov/publications/detail/sp/800-53/rev-5/final — Tier 1

**8. Cross-references:**
- See also: Item 5 (Authorization), Item 19/20 (Secret hygiene), sre.md (log retention).

**9. Estimated time to retrofit:**
1-2 weeks for the schema + emission; weeks more for tamper-evidence stream.

<!-- ITEM-27 COMPLETE -->

### Item 28 — API rate limiting per identity (token bucket, per-user, per-endpoint)

**Category:** Mandatory
**Triggers when:** always (every authenticated API)

**1. What exactly:**
Apply a token-bucket limiter keyed on `(principal_id, route_class)` with a per-route rate ceiling and a per-tenant ceiling. Limits live in a centralized store (Redis) so multiple instances share state. Return `429` with `Retry-After` and `RateLimit-*` headers (RFC 9331). Layer with edge limits (Cloudflare, ALB) for unauthenticated traffic. Whitelist health-check paths separately. For expensive endpoints (exports, search), use lower buckets.

**2. Why mandatory (failure mode):**
Without per-identity limits, a single credential — leaked or shared — can saturate compute, hit downstream pricing tiers, or deny service to other tenants on shared infra. OWASP API4:2023 ("Unrestricted Resource Consumption") covers this. Stripe's rate-limit blog post describes how unbounded per-key calls force other users into degradation.

**3. Minimum implementation:**
```typescript
import { RateLimiterRedis } from 'rate-limiter-flexible';
const apiLimiter = new RateLimiterRedis({
  storeClient: redis, keyPrefix: 'api',
  points: 600,    // requests
  duration: 60,   // per 60s
});

export async function rateLimit(req: Request, res: Response, next: NextFunction) {
  const key = req.principal?.userId ?? `ip:${req.ip}`;
  try {
    const r = await apiLimiter.consume(key);
    res.setHeader('RateLimit-Limit', '600');
    res.setHeader('RateLimit-Remaining', r.remainingPoints.toString());
    next();
  } catch (r: any) {
    res.setHeader('Retry-After', Math.ceil(r.msBeforeNext / 1000).toString());
    res.status(429).end();
  }
}
```

**4. Failure modes of the minimum implementation:**
A single static bucket is too coarse for "expensive vs cheap" endpoints; layer per-route classes. Redis outage takes down rate limiting; fail-open with a degraded mode in-memory limiter rather than hard-fail.

**5. Validation method:**
Burst 700 requests in 60s as one user — last 100 must return 429 with `Retry-After`. Inspect `RateLimit-Remaining` decrements correctly.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. LLMs assume "Cloudflare/API-Gateway handles it". Per-identity limits at the application layer also require auth context, which LLMs frequently apply at the wrong middleware order.

**7. Sources (≥2 Tier-1 primary):**
- OWASP API Security Top 10 2023, API4 Unrestricted Resource Consumption — https://owasp.org/API-Security/editions/2023/en/0xa4-unrestricted-resource-consumption/ — Tier 1
- Stripe Engineering "Scaling your API with rate limiters" — https://stripe.com/blog/rate-limiters — Tier 1
- AWS Builders Library "Using load shedding to avoid overload" — https://aws.amazon.com/builders-library/using-load-shedding-to-avoid-overload/ — Tier 1

**8. Cross-references:**
- See also: Item 4 (Login rate limit), Item 29 (Webhook), backend.md (idempotency).

**9. Estimated time to retrofit:**
1-2 weeks.

<!-- ITEM-28 COMPLETE -->

### Item 29 — Webhook signature verification (HMAC-SHA-256, timestamped, constant-time)

**Category:** Mandatory
**Triggers when:** always (any inbound webhook from Stripe, GitHub, Slack, your own systems)

**1. What exactly:**
Every inbound webhook handler: (a) reads the signing secret from secret manager; (b) recomputes HMAC over the canonical payload (raw body bytes + delivery timestamp from header); (c) compares against the provided signature using `crypto.timingSafeEqual`; (d) rejects deliveries older than ~5 minutes (replay window); (e) deduplicates by event ID idempotency key. Never parse the body as JSON before verifying — verify on raw bytes.

**2. Why mandatory (failure mode):**
Unsigned/unverified webhook handlers are open endpoints — anyone POSTing well-formed JSON triggers privileged actions (refund, account delete, role grant). Real cases: numerous bug-bounty disclosures; specifically the pattern where a third-party integration handler accepts attacker-spoofed webhooks. Stripe's webhook-signing design (Stripe Engineering blog) is the canonical reference.

**3. Minimum implementation:**
```typescript
import crypto from 'node:crypto';
import express from 'express';

app.post('/webhooks/stripe',
  express.raw({ type: 'application/json' }),
  (req, res) => {
    const sig = req.headers['stripe-signature'] as string;
    const [tsPart, v1Part] = sig.split(',').map(s => s.split('=')[1]);
    const ts = Number(tsPart);
    if (Math.abs(Date.now() / 1000 - ts) > 300) return res.status(400).end();

    const expected = crypto
      .createHmac('sha256', process.env.STRIPE_WEBHOOK_SECRET!)
      .update(`${ts}.${req.body.toString('utf8')}`)
      .digest('hex');

    const a = Buffer.from(expected, 'hex');
    const b = Buffer.from(v1Part ?? '', 'hex');
    if (a.length !== b.length || !crypto.timingSafeEqual(a, b))
      return res.status(401).end();

    // ...idempotent processing keyed by event.id...
    res.status(200).end();
  });
```

**4. Failure modes of the minimum implementation:**
Body parsers earlier in the middleware chain consume the raw bytes — must register `express.raw` for the route or before any body-parser. Replay window of 5 min may be too short for systems with retry storms; pair with idempotency-key dedup.

**5. Validation method:**
POST a webhook payload without the signature header — must 401. Modify one byte of body — must 401. Replay an old delivery (timestamp 10 min ago) — must 400.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance. The straightforward implementation `if (req.body.type === ...)` skips signature verification entirely. LLMs use `==` or `===` for hex string comparison instead of `timingSafeEqual`, leaking timing info. They also frequently parse JSON before verifying, defeating the raw-bytes invariant.

**7. Sources (≥2 Tier-1 primary):**
- Stripe Engineering, "Webhooks signatures" — https://stripe.com/docs/webhooks/signatures — Tier 1
- OWASP API Security Top 10 2023, API8 Security Misconfiguration — https://owasp.org/API-Security/editions/2023/en/0xa8-security-misconfiguration/ — Tier 1
- OWASP ASVS 4.0.3, V13.2 RESTful Web Service / V6.2 Algorithms — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1

**8. Cross-references:**
- See also: Item 17 (CSPRNG for secret generation), backend.md (idempotency), Item 28 (rate limits).

**9. Estimated time to retrofit:**
1-2 days per webhook source.

<!-- ITEM-29 COMPLETE -->

### Item 30 — Dependency vulnerability scanning in CI with severity gate

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
CI runs `npm audit --omit=dev --audit-level=high` (or `pnpm audit`, `pip-audit`, `govulncheck`) on every PR and on a daily schedule against the main branch. PR must fail on `high`/`critical`. Use Dependabot (or Renovate) to file PRs with the patch. Run `osv-scanner` for cross-ecosystem coverage. Generate an SBOM (CycloneDX) per release and store with the artifact.

**2. Why mandatory (failure mode):**
Equifax 2017 — known Apache Struts CVE-2017-5638 with patch available 2 months prior; missing dependency-scan process → 147M consumer records breached, $1.4B settlement. Log4Shell 2021 (CVE-2021-44228) — orgs without SBOMs had no idea where Log4j was deployed; the ones with SBOMs could patch in hours. SolarWinds 2020 reinforced supply-chain visibility.

**3. Minimum implementation:**
```yaml
# .github/workflows/audit.yml
name: audit
on: [pull_request, schedule]
jobs:
  npm-audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20', cache: 'npm' }
      - run: npm ci --omit=dev
      - run: npm audit --omit=dev --audit-level=high
      - uses: google/osv-scanner-action/osv-scanner-action@v1
        with: { scan-args: |-
            --recursive ./ }
```

**4. Failure modes of the minimum implementation:**
`npm audit` has a high false-positive rate on dev-only paths; use `--omit=dev`. Critical advisories can land mid-week — the daily scheduled run plus Dependabot covers it. Transitive vulns require `npm overrides` or a fork until upstream patches.

**5. Validation method:**
Add a known-vulnerable dependency (`lodash@4.17.20`) — pipeline must fail. Remove — must pass.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. Generated CI workflows include lint and test but rarely audit. Without an explicit prompt for security scanning, LLMs do not add it.

**7. Sources (≥2 Tier-1 primary):**
- OWASP Top 10 2021, A06 Vulnerable and Outdated Components — https://owasp.org/Top10/A06_2021-Vulnerable_and_Outdated_Components/ — Tier 1
- OWASP ASVS 4.0.3, V14.2 Dependency — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- CISA Alert AA17-181A "Petya Ransomware" / Equifax breach analysis — https://www.cisa.gov/news-events/alerts/2017/03/10/apache-struts-vulnerability-cve-2017-5638 — Tier 1

**8. Cross-references:**
- See also: Item 31 (Lockfiles), Item 39 (License scanning), devops.md (CI).

**9. Estimated time to retrofit:**
A few hours; weeks to clear the backlog of pre-existing advisories.

<!-- ITEM-30 COMPLETE -->

### Item 31 — Lockfile discipline and reproducible installs (`npm ci`, frozen lockfiles)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Commit `package-lock.json` (or `pnpm-lock.yaml`/`yarn.lock`). CI installs with `npm ci` (not `npm install`) — fails on lockfile/manifest mismatch and never mutates the lockfile. Local dev contributors update lockfiles only via explicit `npm install <pkg>` PRs. Pin to specific Node major (`engines.node`) and check `--ignore-scripts` policy for transitive postinstall risks. Enable npm's `--audit-signatures` for sigstore-signed packages where supported.

**2. Why mandatory (failure mode):**
Without lockfiles, "works on my machine" diverges from prod — and worse, attackers can publish a malicious version of a transitive dep that is silently picked up. The `event-stream` 2018 incident (npm package taken over and modified to steal cryptocurrency wallets) infected anyone who installed without a strict lockfile or before the affected version range was pinned. The PyPI "ctx" 2022 takeover and `colors.js` 2022 sabotage have the same lesson.

**3. Minimum implementation:**
```json
// package.json
{
  "engines": { "node": ">=20" },
  "scripts": {
    "ci": "npm ci --audit-signatures && npm run build && npm test"
  }
}
```
```yaml
# CI fragment
- run: npm ci --audit-signatures
```

**4. Failure modes of the minimum implementation:**
`npm ci` does not install optional native modules across architectures cleanly; pin platform in CI. `--audit-signatures` only helps for signed packages — adoption is partial in 2026.

**5. Validation method:**
Delete a `dependencies` entry and run `npm ci` — must fail rather than silently fix. Confirm `package-lock.json` is unchanged after CI runs (no diffs).

**6. Why AI tools systematically miss this:**
Stack-default mismatch. `npm install` is the muscle-memory completion; LLMs emit it in CI scripts. The distinction between `install` and `ci` is rarely emphasized in tutorial content.

**7. Sources (≥2 Tier-1 primary):**
- OWASP Top 10 2021, A08 Software and Data Integrity Failures — https://owasp.org/Top10/A08_2021-Software_and_Data_Integrity_Failures/ — Tier 1
- The Twelve-Factor App, Dependencies — https://12factor.net/dependencies — Tier 1
- npm docs, `npm ci` — https://docs.npmjs.com/cli/v10/commands/npm-ci — Tier 1

**8. Cross-references:**
- See also: Item 30 (Dep scanning), devops.md (Build hygiene).

**9. Estimated time to retrofit:**
Hours.

<!-- ITEM-31 COMPLETE -->

### Item 32 — Data classification at the schema level (PII / sensitive / public tags)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every column storing user data is tagged with a classification: `public`, `internal`, `pii`, `sensitive` (PCI/PHI/auth-secret). Tags live in code beside the schema (Drizzle/Prisma comments, separate registry file). Use the registry to drive: (a) log redaction (Item 25), (b) export endpoints (Item 40), (c) deletion endpoints, (d) encryption-at-rest decisions (Item 33). When a new column is added, CI requires a classification or fails.

**2. Why mandatory (failure mode):**
Without classification, every change is a coin flip about whether a new column is leakable. Down the line, GDPR Art. 30 records-of-processing, SOC 2 controls, and incident response all require knowing where PII lives. After a breach, "what was exposed" is the first question — without classification you guess.

**3. Minimum implementation:**
```typescript
// data-classification.ts
export const CLASSIFICATION = {
  users: {
    id: 'internal', email: 'pii', phone: 'pii',
    password_hash: 'sensitive', display_name: 'pii',
    is_admin: 'internal', created_at: 'internal',
  },
  invoices: {
    id: 'internal', amount_cents: 'pii', stripe_pmt_id: 'sensitive',
  },
} as const;

// CI script asserts every (table, column) pair from information_schema is in CLASSIFICATION.
```

**4. Failure modes of the minimum implementation:**
Drift between schema and registry; CI gate prevents new drift but a backfill is needed at adoption. Hand-curation across hundreds of columns is slow — automate from migrations.

**5. Validation method:**
CI script: list every column from `information_schema.columns WHERE table_schema = 'public'`; assert each is present in `CLASSIFICATION`. Failure on missing entries.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. Schema generation focuses on types; classification is a meta-layer LLMs don't generate without explicit prompting.

**7. Sources (≥2 Tier-1 primary):**
- NIST SP 800-53 Rev. 5, RA-2 Security Categorization — https://csrc.nist.gov/publications/detail/sp/800-53/rev-5/final — Tier 1
- OWASP Top 10 2021, A02 Cryptographic Failures (data sensitivity) — https://owasp.org/Top10/A02_2021-Cryptographic_Failures/ — Tier 1
- OWASP ASVS 4.0.3, V8 Data Protection — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1

**8. Cross-references:**
- See also: Item 25 (Log redaction), Item 33 (Encryption-at-rest), Item 40 (GDPR endpoints).

**9. Estimated time to retrofit:**
1-2 weeks for initial classification of a medium schema.

<!-- ITEM-32 COMPLETE -->

### Item 33 — Encryption at rest for sensitive data using AES-256-GCM via cloud KMS

**Category:** Mandatory
**Triggers when:** always (any storage of secrets, OAuth refresh tokens, API keys, customer PII beyond email)

**1. What exactly:**
For sensitive columns: encrypt with envelope encryption — generate a per-record data-key (DEK) via `crypto.randomBytes(32)`, encrypt the plaintext with AES-256-GCM (12-byte IV from `crypto.randomBytes`, 16-byte tag, optional AAD = record identifiers), then encrypt the DEK with a KMS-managed customer master key (CMK). Store `{ ciphertext, iv, tag, encrypted_dek, kms_key_id }`. Forbid AES-CBC for new code; forbid static IVs; forbid rolling your own AEAD. Database-level TDE (Postgres, RDS) is a baseline but does NOT replace application-level encryption for high-sensitivity fields — TDE only protects offline media theft.

**2. Why mandatory (failure mode):**
Database compromises happen via SQLi, leaked backups, misconfigured S3, stolen replicas, terminated employees. AES-GCM with KMS-managed keys forces an attacker to also compromise IAM. Real cases: LastPass 2022 — stolen encrypted vaults, but vault metadata was unencrypted, plus the master-password KDF was weak; the breach is ongoing in offline cracking. Codecov 2021 leaked env vars (which were not encrypted-in-app).

**3. Minimum implementation:**
```typescript
import crypto from 'node:crypto';
import { KMSClient, EncryptCommand, DecryptCommand } from '@aws-sdk/client-kms';

const kms = new KMSClient({});

export async function encrypt(plaintext: Buffer, aad: Buffer) {
  const dek = crypto.randomBytes(32);
  const iv = crypto.randomBytes(12);
  const cipher = crypto.createCipheriv('aes-256-gcm', dek, iv);
  cipher.setAAD(aad);
  const ct = Buffer.concat([cipher.update(plaintext), cipher.final()]);
  const tag = cipher.getAuthTag();
  const { CiphertextBlob } = await kms.send(new EncryptCommand({
    KeyId: process.env.KMS_KEY_ID, Plaintext: dek,
  }));
  return { ct, iv, tag, edek: CiphertextBlob! };
}
```

**4. Failure modes of the minimum implementation:**
DEK reuse across records breaks AES-GCM's IV-uniqueness guarantee — generate per-record. Forgetting AAD allows ciphertext swap (record A's ct attached to record B's metadata). Caching the decrypted DEK in process memory long-term defeats the model — decrypt on demand.

**5. Validation method:**
Inspect storage row — only ciphertext bytes visible, no plaintext fragments. Negative test: try to decrypt with a different `aad` — `auth tag mismatch`. KMS audit: `aws cloudtrail lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=Decrypt` shows every decrypt with caller identity.

**6. Why AI tools systematically miss this:**
Outdated-pattern preference + path-of-least-resistance. Pre-2018 tutorials use AES-CBC with HMAC bolted on; LLMs replicate. Envelope encryption is verbose and KMS APIs are vendor-specific — LLMs default to "store the key in env var".

**7. Sources (≥2 Tier-1 primary):**
- OWASP Top 10 2021, A02 Cryptographic Failures — https://owasp.org/Top10/A02_2021-Cryptographic_Failures/ — Tier 1
- OWASP ASVS 4.0.3, V6.2 Algorithms / V8.2 Client-side Data Protection — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- AWS KMS Cryptographic Details — https://docs.aws.amazon.com/kms/latest/cryptographic-details/intro.html — Tier 1

**8. Cross-references:**
- See also: Item 32 (Classification), Item 17 (CSPRNG), database.md (TDE / backup encryption).

**9. Estimated time to retrofit:**
2-4 weeks per service; weeks more for backfill/re-encryption of historical data.

<!-- ITEM-33 COMPLETE -->

### Item 34 — MFA support with TOTP minimum, recovery codes, step-up for admin

**Category:** Mandatory
**Triggers when:** always (every multi-user product offers MFA Day 1, admin accounts are required to enroll)

**1. What exactly:**
Offer TOTP (RFC 6238) using 30-second period, 6-digit codes, SHA-1 (still RFC default and what authenticator apps support), with ±1 step drift. Generate the secret via CSPRNG, present once as `otpauth://` QR. Store secret encrypted (Item 33). Issue 8-10 recovery codes at enrollment, hash before storage (Argon2id — these are short, must be slow-hashed; or 16 random bytes hex hashed with SHA-256 since they have ≥128 bits entropy). Force MFA for admins; allow opt-in for end users. Enforce MFA before sensitive actions (password change, billing, admin) via step-up.

**2. Why mandatory (failure mode):**
Credential stuffing without MFA = automatic takeover of any reused-password account. Snowflake 2024 (Item 4) — every compromised customer had no MFA on the affected accounts. Mandiant attributed root cause to lack of enforced MFA. The "we'll add MFA when paying customers ask" pattern is exactly what fails in week 1.

**3. Minimum implementation:**
```typescript
import { authenticator } from 'otplib';
import qrcode from 'qrcode';

export async function startMfaEnrollment(userId: string) {
  const secret = authenticator.generateSecret();           // 32-char base32
  const uri = authenticator.keyuri(userId, 'ExampleApp', secret);
  await db.update(users).set({ pending_mfa_secret_enc: await encrypt(secret) })
    .where(eq(users.id, userId));
  return { qr: await qrcode.toDataURL(uri) };
}

export async function verifyMfa(userId: string, code: string) {
  const secret = await loadDecryptedSecret(userId);
  return authenticator.verify({ token: code, secret });
}
```

**4. Failure modes of the minimum implementation:**
TOTP is phishable in real time (attacker proxies). High-value accounts should support WebAuthn (Item 38). SMS as a second factor is below baseline — refuse SMS as MFA except as a transitional fallback.

**5. Validation method:**
Enrollment + verify with a real authenticator app. Step-up: attempt `/admin/refund` without recent MFA — must require code. Recovery: use a recovery code, then assert it cannot be reused.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. MFA is treated as a "later" feature; LLMs don't add it unless asked. Recovery codes are the most-omitted piece — many tutorials end at TOTP enrollment.

**7. Sources (≥2 Tier-1 primary):**
- RFC 6238 (TOTP) — https://www.rfc-editor.org/rfc/rfc6238 — Tier 1
- NIST SP 800-63B §5.1.4 / §5.1.5 — https://pages.nist.gov/800-63-3/sp800-63b.html — Tier 1
- OWASP Top 10 2021, A07 Identification and Authentication Failures — https://owasp.org/Top10/A07_2021-Identification_and_Authentication_Failures/ — Tier 1

**8. Cross-references:**
- See also: Item 38 (WebAuthn passkeys, conditional), Item 27 (Audit log of MFA events).

**9. Estimated time to retrofit:**
1-2 weeks.

<!-- ITEM-34 COMPLETE -->

### Item 35 — NoSQL injection sanitization for MongoDB-style operators

**Category:** Conditional
**Triggers when:** Application uses MongoDB, Mongoose, or any document store accepting filter objects derived from request input

**1. What exactly:**
When using Mongo-style queries, never pass `req.body`/`req.query` directly into a filter. Either (a) construct queries from primitives only — explicit string/number coercion before query building — or (b) use a sanitizer (`express-mongo-sanitize`) that strips keys starting with `$` or containing `.`. Validate with a schema (Item 9) that rejects object-typed values where strings are expected, e.g. `{ password: { "$ne": "" } }` payloads.

**2. Why mandatory (failure mode):**
The classic auth-bypass is `POST /login {"email":"x", "password":{"$ne":null}}` — Mongo evaluates `password != null`, returning the first user matching email and granting the session. Variants involve `$gt`, `$where` (server-side eval), and array-injection. NoSQL injection is OWASP A03 territory.

**3. Minimum implementation:**
```typescript
import mongoSanitize from 'express-mongo-sanitize';
app.use(mongoSanitize({ replaceWith: '_' }));

const Login = z.object({
  email: z.string().email(),
  password: z.string(),
}).strict();

app.post('/login', async (req, res) => {
  const parsed = Login.safeParse(req.body);
  if (!parsed.success) return res.status(400).end();
  const user = await db.collection('users').findOne({ email: parsed.data.email });
  // ...verify password hash...
});
```

**4. Failure modes of the minimum implementation:**
Sanitizer strips operator keys but doesn't catch `$where` already-resolved into a stringified function. Schema-first (Zod) validation is the stronger defense; sanitizer is belt-and-suspenders.

**5. Validation method:**
POST `{"email":"a@b.com","password":{"$ne":""}}` — schema must reject (password expected string).

**6. Why AI tools systematically miss this:**
Stack-default mismatch. LLMs treat Mongo filters as JSON-equivalent and pass `req.body` straight in. The `$` operator family is rarely covered in security tutorials.

**7. Sources (≥2 Tier-1 primary):**
- OWASP Top 10 2021, A03 Injection — https://owasp.org/Top10/A03_2021-Injection/ — Tier 1
- OWASP ASVS 4.0.3, V5.3 Output Encoding and Injection Prevention — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- MongoDB Manual, "Query and Projection Operators" — https://www.mongodb.com/docs/manual/reference/operator/query/ — Tier 1

**8. Cross-references:**
- See also: Item 9 (Validation), Item 10 (SQLi for relational).

**9. Estimated time to retrofit:**
1-3 days.

<!-- ITEM-35 COMPLETE -->

### Item 36 — XML external-entity (XXE) hardening when parsing XML

**Category:** Conditional
**Triggers when:** Application parses XML — SOAP integrations, SAML SSO assertions, OOXML (DOCX/XLSX) ingestion, SVG with embedded XML, RSS

**1. What exactly:**
Disable external-entity expansion in every XML parser. For Node, prefer `fast-xml-parser` (no entity resolution by default) or `libxmljs2` with `noent: false, nonet: true, noblanks: true`. For SAML specifically, use a vetted library (`saml2-js`, `passport-saml`) that explicitly disables external entities. Disable XInclude, DOCTYPE processing, and network access for XML resolvers. For SVG, require sanitization via DOMPurify configured for SVG.

**2. Why mandatory (failure mode):**
XXE escalates from "I parse some XML" to "read /etc/passwd, SSRF the cloud metadata service" via `<!ENTITY xxe SYSTEM "file:///etc/passwd">`. SAML XXE on auth providers has been exploited repeatedly (DUO, others' RCAs). SVG-XXE in CMS upload flows feeds the same chain.

**3. Minimum implementation:**
```typescript
import { XMLParser } from 'fast-xml-parser';
const parser = new XMLParser({
  processEntities: false,
  allowBooleanAttributes: false,
  ignoreAttributes: false,
});
export const parseXml = (s: string) => parser.parse(s);
```

**4. Failure modes of the minimum implementation:**
Some parsers re-enable entities silently in newer versions; pin and review changelogs. SAML signature wrapping (XSW) is a separate class — use a SAML library, never roll your own assertion verification.

**5. Validation method:**
Parse `<!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><foo>&xxe;</foo>` — output must not include file contents.

**6. Why AI tools systematically miss this:**
Training-data underrepresentation. XML is yesterday's problem; few modern Node tutorials include it. When an LLM does generate XML parsing, it uses defaults without considering external entities.

**7. Sources (≥2 Tier-1 primary):**
- OWASP Top 10 2017, A04 XML External Entities (still relevant) — https://owasp.org/www-project-top-ten/2017/A4_2017-XML_External_Entities_(XXE) — Tier 1
- OWASP ASVS 4.0.3, V5.5.2 (XML Parsers) — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- OWASP Top 10 2021, A05 Security Misconfiguration — https://owasp.org/Top10/A05_2021-Security_Misconfiguration/ — Tier 1

**8. Cross-references:**
- See also: Item 12 (SSRF — XXE often pivots to SSRF), Item 23 (File upload — SVG).

**9. Estimated time to retrofit:**
1-2 days per parser.

<!-- ITEM-36 COMPLETE -->

### Item 37 — mTLS between internal services

**Category:** Conditional
**Triggers when:** ≥2 internal services communicate across a network you don't fully control (multi-VPC, multi-cluster, multi-region, hybrid cloud) OR compliance regime mandates "encryption in transit between systems" (HIPAA, PCI-DSS)

**1. What exactly:**
Internal traffic is mutually-authenticated TLS — both client and server present certificates issued by an internal CA (cert-manager + Issuer, AWS Private CA, HashiCorp Vault PKI). Identity is bound to the workload (SPIFFE SVID, K8s ServiceAccount). Cert TTL ≤24 h, automatic rotation. Service-mesh adoption (Istio, Linkerd, Consul Connect) typically delivers this for free with sidecar/ambient proxies.

**2. Why mandatory (failure mode):**
"Internal network" is not a trust boundary. Lateral movement after any node compromise is the typical path in breach RCAs (Capital One, Uber 2022, Microsoft Storm-0558). mTLS forces the attacker to also steal a workload certificate — a much harder bar.

**3. Minimum implementation:**
```typescript
import https from 'node:https';
import fs from 'node:fs';
const agent = new https.Agent({
  cert: fs.readFileSync('/var/run/secrets/svc/tls.crt'),
  key:  fs.readFileSync('/var/run/secrets/svc/tls.key'),
  ca:   fs.readFileSync('/var/run/secrets/svc/ca.crt'),
  rejectUnauthorized: true,
});
// fetch(url, { dispatcher: ... }) similarly with undici.
```
Most teams should adopt Istio/Linkerd rather than wire it per-service.

**4. Failure modes of the minimum implementation:**
Cert rotation gaps cause outages; automate or use sidecar mesh. mTLS does not prevent application-level attacks once a service is compromised — pair with authorization (Item 5).

**5. Validation method:**
`openssl s_client -connect svc:443 -CAfile ca.crt -cert client.crt -key client.key` succeeds; without client cert fails. Mesh dashboards report 100% mTLS for connections.

**6. Why AI tools systematically miss this:**
Stack-default mismatch. Inter-service Node samples use plain HTTP. mTLS configuration crosses infra boundaries that LLMs don't generate together.

**7. Sources (≥2 Tier-1 primary):**
- OWASP ASVS 4.0.3, V9.2 Server Communication — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- NIST SP 800-207 (Zero Trust Architecture) — https://csrc.nist.gov/publications/detail/sp/800-207/final — Tier 1
- CNCF SPIFFE/SPIRE documentation — https://spiffe.io/docs/latest/spiffe-about/overview/ — Tier 1

**8. Cross-references:**
- See also: Item 15 (TLS 1.3), devops.md (Service mesh), Item 33 (KMS for cert key custody).

**9. Estimated time to retrofit:**
2-6 weeks for mesh adoption; longer hand-rolled.

<!-- ITEM-37 COMPLETE -->

### Item 38 — WebAuthn / passkeys for high-value accounts

**Category:** Conditional
**Triggers when:** Product handles admin / finance / healthcare / customer-support accounts that can act on customer data; OR fraud/CTO bug-bounty signals indicate phishing of TOTP

**1. What exactly:**
Implement WebAuthn (passkeys) using `@simplewebauthn/server` and `@simplewebauthn/browser`. Store credential public keys per user. Require user verification (PIN/biometric on the authenticator). Support multiple credentials per user (work laptop + phone). Phishing-resistant: the browser binds the assertion to the verifying RP origin, defeating real-time-proxy attacks that work against TOTP.

**2. Why mandatory (failure mode):**
Real-time proxy phishing (Evilginx, Modlishka) bypasses TOTP and SMS. Coinbase 2021 SMS-based account takeovers in the thousands. WebAuthn / FIDO2 is the only widely-deployed phishing-resistant factor. CISA and the White House Executive Order 14028 push agencies toward FIDO2 specifically.

**3. Minimum implementation:**
```typescript
import { generateRegistrationOptions, verifyRegistrationResponse }
  from '@simplewebauthn/server';

export async function startRegister(user: User) {
  const options = await generateRegistrationOptions({
    rpName: 'ExampleApp', rpID: 'app.example.com',
    userID: Buffer.from(user.id),
    userName: user.email,
    attestationType: 'none',
    authenticatorSelection: { residentKey: 'preferred', userVerification: 'preferred' },
  });
  await db.insert(webauthnChallenges).values({ userId: user.id, challenge: options.challenge });
  return options;
}
```

**4. Failure modes of the minimum implementation:**
Lost-device recovery is hard — require ≥2 credentials enrolled or a trusted recovery flow before deactivating fallback factors.

**5. Validation method:**
Register a passkey (Touch ID, security key); login fully with passkey only. Phishing test: attempt assertion against a different origin — must fail.

**6. Why AI tools systematically miss this:**
Training-data underrepresentation. WebAuthn matured 2018-2022; tutorial content is sparse vs TOTP. LLMs default to TOTP because more samples exist.

**7. Sources (≥2 Tier-1 primary):**
- W3C Web Authentication Level 3 — https://www.w3.org/TR/webauthn-3/ — Tier 1
- NIST SP 800-63B §5.2.10 Verifier Compromise Resistance — https://pages.nist.gov/800-63-3/sp800-63b.html — Tier 1
- OWASP ASVS 4.0.3, V2.7 Out of Band Verifier — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1

**8. Cross-references:**
- See also: Item 34 (TOTP MFA — keep as fallback), Item 2 (OAuth 2.1).

**9. Estimated time to retrofit:**
3-5 weeks including UX work.

<!-- ITEM-38 COMPLETE -->

### Item 39 — License scanning to catch GPL/AGPL contamination

**Category:** Conditional
**Triggers when:** Product is sold as closed-source SaaS or distributed binary; AGPL specifically poisons SaaS distribution

**1. What exactly:**
CI runs `license-checker --production --onlyAllow 'MIT;Apache-2.0;BSD-2-Clause;BSD-3-Clause;ISC;CC0-1.0;Unlicense'` (or equivalent for your ecosystem) and fails on any unlisted license in production deps. Maintain an exceptions allowlist with explicit legal sign-off. For binaries, generate an SBOM (CycloneDX) and verify with `syft` + `grype` license module.

**2. Why mandatory (failure mode):**
Pulling in an AGPL transitive dependency to a SaaS forces you to release your service source code on request. Pulling in GPL forces source-release on binary distribution. Discovery happens during M&A diligence; remediation late is expensive. Real cases: multiple acquihire deals have been delayed/repriced over GPL contamination.

**3. Minimum implementation:**
```yaml
# CI fragment
- run: npx license-checker --production
        --onlyAllow 'MIT;Apache-2.0;BSD-2-Clause;BSD-3-Clause;ISC;CC0-1.0;Unlicense'
```

**4. Failure modes of the minimum implementation:**
License declarations in package metadata are sometimes wrong; spot-check legal-critical deps manually. Dual-licensed packages need explicit policy.

**5. Validation method:**
Add a GPL-3.0 dep; CI must fail. Remove; must pass.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. Legal/license posture is outside an LLM's typical "code quality" frame.

**7. Sources (≥2 Tier-1 primary):**
- OWASP ASVS 4.0.3, V14.2 Dependency — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- OWASP Top 10 2021, A06 Vulnerable and Outdated Components — https://owasp.org/Top10/A06_2021-Vulnerable_and_Outdated_Components/ — Tier 1
- The Linux Foundation, SPDX License List — https://spdx.org/licenses/ — Tier 1

**8. Cross-references:**
- See also: Item 30 (Dep scanning), Item 31 (Lockfiles).

**9. Estimated time to retrofit:**
Hours.

<!-- ITEM-39 COMPLETE -->

### Item 40 — GDPR data export and deletion endpoints

**Category:** Conditional
**Triggers when:** Application processes personal data of EU/EEA/UK residents (regardless of where the company is based — GDPR is extra-territorial); also covered by California CCPA/CPRA, Brazil LGPD, similar laws in other jurisdictions

**1. What exactly:**
Implement: (a) `POST /me/data-export` issuing an async job that produces a JSON+CSV bundle of all PII (driven by the classification registry — Item 32) and emails a download link; (b) `POST /me/delete` that soft-deletes the account, purges PII after a grace period, and propagates the deletion across data warehouses, analytics (Segment, Amplitude), email vendors (Customer.io), CDNs cached avatars, and backups (mark for purge on next rotation). Track the request in `audit_log` with timestamps to demonstrate Art. 17 compliance.

**2. Why mandatory (failure mode):**
GDPR Art. 15 (right of access) and Art. 17 (right to erasure) require both endpoints with response within 30 days. CNIL/ICO/DPA fines have hit Amazon (€746M), Meta (€405M), Clearview AI; small companies are not exempt. Bolting them on later requires touching every PII-storing system — exponentially harder than Day 1.

**3. Minimum implementation:**
```typescript
app.post('/me/delete', requireAuth, async (req, res) => {
  const { userId } = req.principal!;
  await db.transaction(async (tx) => {
    await tx.update(users).set({
      email: `deleted-${userId}@example.invalid`,
      display_name: 'deleted user', deleted_at: new Date(),
    }).where(eq(users.id, userId));
    await audit({ event_type: 'user.delete_requested', principal_id: userId });
  });
  await jobs.enqueue('purgeUserAcrossSystems', { userId });
  res.status(202).end();
});
```

**4. Failure modes of the minimum implementation:**
Backups and cold storage rarely allow targeted deletion — document a deletion-via-rotation policy. Analytics vendors have separate deletion APIs; integrate them in the purge job.

**5. Validation method:**
Trigger export — bundle includes every PII column from the registry. Trigger delete — after grace, `users.email` is anonymized, all child PII rows are zeroed, downstream systems acknowledge purge.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. LLMs do not surface privacy obligations unless explicitly asked. Cross-system propagation is invisible to a single-repo prompt.

**7. Sources (≥2 Tier-1 primary):**
- EU GDPR full text, Art. 15 (access), Art. 17 (erasure), Art. 30 (records) — https://gdpr-info.eu/ — Tier 1
- OWASP ASVS 4.0.3, V8.3 Sensitive Private Data — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- NIST SP 800-53 Rev. 5, PT control family (PII Processing and Transparency) — https://csrc.nist.gov/publications/detail/sp/800-53/rev-5/final — Tier 1

**8. Cross-references:**
- See also: Item 32 (Classification — drives the export contents), Item 27 (Audit log of requests).

**9. Estimated time to retrofit:**
2-6 weeks; rewrite if PII is sprawled across systems with no inventory.

<!-- ITEM-40 COMPLETE -->

### Item 41 — Cookie consent and pre-consent tracking blocking

**Category:** Conditional
**Triggers when:** Application is accessible to EU/EEA/UK residents AND drops any cookie/local-storage item beyond strictly-necessary (analytics, ad-tech, A/B testing, third-party fonts that log)

**1. What exactly:**
Block all non-strictly-necessary tracking until the user opts in via a consent banner that meets ePrivacy/GDPR standards: equally prominent "Reject All" button, granular categories (analytics, marketing, functional), no pre-ticked boxes, no nag-loops. Persist consent server-side keyed to user (when authenticated) or to a randomly-generated client ID. Use Google Consent Mode v2 / IAB TCF if integrating ad platforms. Audit third-party scripts on the page to confirm none fire pre-consent.

**2. Why mandatory (failure mode):**
French CNIL fined Google €150M and Meta €60M in 2022 specifically over consent-banner design. Once the page loads `gtag.js` or a Facebook pixel before consent, you are non-compliant — and the fix is not "add a banner", it is "stop loading those scripts until consent". Many SaaS sites still ship a banner with an "Accept" button and no "Reject" button — instant violation.

**3. Minimum implementation:**
```typescript
// Defer analytics until consent
declare global { interface Window { __consent?: { analytics: boolean } } }

function bootAnalytics() {
  if (!window.__consent?.analytics) return;
  // load segment/posthog/etc
}

// Banner sets window.__consent and persists choice
```

**4. Failure modes of the minimum implementation:**
"Strictly necessary" is narrowly defined — session cookies are fine, A/B-test cookies are not. Tag managers can fire scripts even with consent off if mis-configured.

**5. Validation method:**
First page load with no consent — DevTools Network tab shows zero requests to `google-analytics.com`, `facebook.com`, etc. CNIL has a free auditor that scans pages.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap + stack-default mismatch. Tutorial code wires `gtag` directly into the page head. Consent gating is a separate concern that LLMs treat as a UI/legal afterthought.

**7. Sources (≥2 Tier-1 primary):**
- EU GDPR + ePrivacy Directive — https://gdpr-info.eu/ — Tier 1
- CNIL "Cookies and other trackers" guidelines — https://www.cnil.fr/en/cookies-and-other-trackers — Tier 1
- OWASP ASVS 4.0.3, V8.3 Sensitive Private Data — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1

**8. Cross-references:**
- See also: Item 40 (GDPR endpoints), Item 32 (Classification).

**9. Estimated time to retrofit:**
1-3 weeks including legal review.

<!-- ITEM-41 COMPLETE -->

### Item 42 — Third-party penetration test (annual + before SOC 2 / before enterprise sales)

**Category:** Flag-and-Defer
**Triggers when:** Pre-SOC 2 Type II audit window opens; OR first enterprise contract requests a "recent pen-test attestation"; OR product reaches public availability with paying customers

**1. What exactly:**
Engage an external CREST/OSCP-credentialed pen-test firm (NCC Group, Bishop Fox, Trail of Bits, Doyensec, Cure53) for a 1-2 week black/grey-box engagement against staging or a clean prod-equivalent environment. Scope: web app, API, authentication, multi-tenant isolation, payment flow if applicable. Receive an executive summary + technical findings + retest after fixes. Annual cadence at minimum; after every major architecture change.

**2. Why mandatory (failure mode):**
Internal review and automated scanners miss logic flaws — pen-testers find auth-bypass-via-state-machine and tenant-leak-via-export bugs that no static tool can. SOC 2 Type II Common Criteria CC7 expects evidence of vulnerability assessment; enterprise procurement asks for the latest report. Deferring past the trigger blocks deals.

**3. Minimum implementation:**
Process, not code — track in a runbook:
1. Statement of work scoped to specific URLs and APIs.
2. Provide test accounts at each privilege level.
3. Read-only DB access for code review (or full read).
4. Findings tracked in a Jira/Linear "pen-test-2026" project.
5. Critical/High fixes within 30 days; retest before report finalization.

**4. Failure modes of the minimum implementation:**
Scope-too-narrow yields a clean report that misses obvious holes — push for the broadest scope you can budget. Pen-test ≠ continuous testing — pair with bug bounty (Item 43) once mature.

**5. Validation method:**
Final report on file, fixes verified, retest letter on file. Date stamp <12 months for SOC 2 evidence.

**6. Why AI tools systematically miss this:**
Out of LLM scope; flag for the human.

**7. Sources (≥2 Tier-1 primary):**
- OWASP ASVS 4.0.3, V1.14 Configuration Architecture (testing requirements per level) — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- NIST SP 800-53 Rev. 5, CA-8 Penetration Testing — https://csrc.nist.gov/publications/detail/sp/800-53/rev-5/final — Tier 1
- AICPA SOC 2 Trust Services Criteria — https://www.aicpa-cima.com/topic/audit-assurance/audit-and-assurance-greater-than-soc-2 — Tier 1

**8. Cross-references:**
- See also: Item 43 (Bug bounty), Item 27 (Audit log — pen-tester actions are scoped).

**9. Estimated time to retrofit:**
4-8 weeks lead time + 1-2 weeks engagement + fix-cycle.

<!-- ITEM-42 COMPLETE -->

### Item 43 — Public bug-bounty program (HackerOne / Bugcrowd / Intigriti)

**Category:** Flag-and-Defer
**Triggers when:** Product is post-Series-A, OR holds non-trivial PII at scale (≥100k users), OR has consumer trust requirements (financial, health). Open the program after baseline maturity to avoid drowning in low-quality reports

**1. What exactly:**
Run a managed bounty program with explicit scope, rules of engagement, response SLA (triage <72h, resolution per severity), payout schedule (e.g., $500 low / $2k med / $10k high / $30k+ critical). Publish a `/.well-known/security.txt` (RFC 9116) with contact + policy. Internal triage team handles inflow; engineers commit to fix windows. Always publish a CVE if external-facing.

**2. Why mandatory (failure mode):**
Bounty programs find continuous, real-world bugs that pen-tests miss between annual cycles. Without one, researchers either drop bugs publicly (full-disclosure) or sell to brokers. Stripe, Shopify, Discord all credit bounty programs with critical pre-exploit catches in their public retros.

**3. Minimum implementation:**
A Markdown policy + `security.txt`:
```
# /.well-known/security.txt
Contact: mailto:security@example.com
Policy: https://example.com/security/policy
Acknowledgments: https://example.com/security/hall-of-fame
Preferred-Languages: en
Expires: 2027-01-01T00:00:00Z
```

**4. Failure modes of the minimum implementation:**
Open-scope unscaffolded → flood of low-value reports. Start private (invite-only on HackerOne), promote based on signal.

**5. Validation method:**
`security.txt` reachable; first-week reports triaged within SLA; payouts processed.

**6. Why AI tools systematically miss this:**
Out of scope for code generation.

**7. Sources (≥2 Tier-1 primary):**
- RFC 9116 (security.txt) — https://www.rfc-editor.org/rfc/rfc9116 — Tier 1
- OWASP ASVS 4.0.3, V1.1.7 (Coordinated disclosure) — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- CISA "Coordinated Vulnerability Disclosure" guidance — https://www.cisa.gov/coordinated-vulnerability-disclosure-process — Tier 1

**8. Cross-references:**
- See also: Item 42 (Pen-test).

**9. Estimated time to retrofit:**
4-8 weeks to launch.

<!-- ITEM-43 COMPLETE -->

### Item 44 — HSM-backed key custody / FIPS 140-3

**Category:** Flag-and-Defer
**Triggers when:** Compliance regime requires FIPS 140-2/-3 validated key custody (US federal, FedRAMP Moderate+, some HIPAA interpretations, financial/PCI L1 in some scopes); OR processing card data at scale (PCI-DSS L1)

**1. What exactly:**
Move CMKs (Item 33) from soft-key cloud KMS to validated HSM service: AWS CloudHSM, GCP Cloud HSM, Azure Dedicated HSM, or on-prem Thales/Entrust. Code uses the same KMS/PKCS#11 surface; the difference is hardware non-extractability and FIPS validation paperwork.

**2. Why mandatory (failure mode):**
For regulated workloads, soft-key KMS does not satisfy auditors. Without HSM-backed custody you can't sign FedRAMP, can't certify PCI L1 in some scopes, and can't sell into healthcare workloads under stricter HIPAA interpretations. Adoption pre-trigger is wasted spend.

**3. Minimum implementation:**
Replace `KMSClient` calls with CloudHSM-backed `KmsClient` configured against a CloudHSM cluster, or use AWS KMS "External" with HSM-backed import. Verify FIPS-validated endpoint (`kms-fips.<region>.amazonaws.com`).

**4. Failure modes of the minimum implementation:**
HSM clusters are expensive and operationally heavy; only pay this cost when triggered.

**5. Validation method:**
Auditor reviews the HSM attestation + endpoint usage in CloudTrail/equivalent.

**6. Why AI tools systematically miss this:**
Out of LLM-code scope; flag.

**7. Sources (≥2 Tier-1 primary):**
- NIST FIPS 140-3 — https://csrc.nist.gov/publications/detail/fips/140/3/final — Tier 1
- AWS CloudHSM Documentation — https://docs.aws.amazon.com/cloudhsm/latest/userguide/introduction.html — Tier 1
- PCI DSS v4.0 — https://www.pcisecuritystandards.org/document_library/ — Tier 1

**8. Cross-references:**
- See also: Item 33 (KMS), Item 45 (BYOK).

**9. Estimated time to retrofit:**
4-12 weeks.

<!-- ITEM-44 COMPLETE -->

### Item 45 — Bring-your-own-key (BYOK) / customer-managed keys for enterprise tenants

**Category:** Flag-and-Defer
**Triggers when:** Enterprise procurement asks "can we use our own KMS key?", OR security review template demands customer-controlled keys, OR vertical-specific compliance (banking, defense) demands separability

**1. What exactly:**
Architect data encryption (Item 33) so the CMK can be a per-tenant customer-controlled key. Tenant configures a KMS key in their own AWS/GCP/Azure account and grants your service IAM permission to call `Encrypt`/`Decrypt`. Loss of key access by the customer = your service can no longer access their data (intentional separability). Maintain key-version metadata per record so re-key on rotation is feasible.

**2. Why mandatory (failure mode):**
BYOK is a frequent enterprise procurement gate; lack of it loses six- and seven-figure deals. Architecting for it Day 1 is dramatically cheaper than retrofitting an existing single-key encryption layer (which is closer to "rewrite required").

**3. Minimum implementation:**
Per-tenant KMS key ARN stored in `tenants.kms_key_arn`. Encryption flow looks up tenant's key, then calls `Encrypt` with cross-account `RoleArn`. Decryption symmetric. Audit log captures `key_arn` per access.

**4. Failure modes of the minimum implementation:**
Cross-account IAM is fragile; document the trust policy template you give to customers. Customer-key revocation must surface as a clean error (not a 500 cascade).

**5. Validation method:**
End-to-end with a test customer KMS key: encrypt → revoke key access → decrypt fails cleanly with a tenant-specific error code; restore access → decrypt succeeds.

**6. Why AI tools systematically miss this:**
Out of single-repo scope.

**7. Sources (≥2 Tier-1 primary):**
- AWS KMS, "Cross-account access" — https://docs.aws.amazon.com/kms/latest/developerguide/key-policies.html — Tier 1
- NIST SP 800-57 Part 1, Key Management Recommendations — https://csrc.nist.gov/publications/detail/sp/800-57-part-1/rev-5/final — Tier 1
- OWASP ASVS 4.0.3, V6.4 Secret Management / V1.6 Cryptographic Architecture — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1

**8. Cross-references:**
- See also: Item 33 (KMS envelope), Item 44 (HSM).

**9. Estimated time to retrofit:**
6-12 weeks if Item 33 was done correctly Day 1; rewrite required otherwise.

<!-- ITEM-45 COMPLETE -->

<!-- WORKER COMPLETE -->

---
type: prompt-template
template: profile-mobile-app
profile: mobile-app
approx_tokens: 2000
fits_in: any LLM
v1_gaps_flagged: 5
generated_at: 2026-05-02
---

# Mobile App + Backend Profile Prompt

> Mobile-first product (iOS/Android/RN/Flutter) backed by web-callable API. This prompt covers ONLY the backend portion — mobile-platform-specific items (push, IAP receipt validation, on-device storage, deep links, certificate pinning) are V1 GAPS flagged inline.

---

BEGIN PROMPT

You are a senior staff engineer reviewing a mobile-app backend plan against production-grade engineering practices for this profile. The mobile-client portion of V1 has known gaps — flag them but do not block on them. For each backend item: addressed (with one-line note) OR missing (with one-line suggestion). Refuse to soften.

## CONTEXT

```yaml
project_name: ___
one_line: ___
mobile_platforms: ___                      # iOS | Android | both | React Native | Flutter
backend_stack: ___
expected_DAU_12mo: ___
geographic_reach: ___                      # global = GDPR fires
auth_model: ___                            # OAuth 2.1 PKCE highly recommended for native
payment_model: ___                         # Stripe web | Apple IAP | Google IAP | mix
plan_status: ___
```

## V1 GAPS (mobile-platform-specific) — flag these but accept them in V1

These five concerns have NO covering item in V1. Treat as known-unsafe defaults:

1. **Push notification security** — APNs/FCM token storage, device-binding, push-payload signature/encryption, silent-push abuse.
2. **App-store review hooks** — review-mode account, demo fixtures, locked entitlements, reviewer-account discipline.
3. **Local-storage encryption on device** — iOS Keychain / Android Keystore + EncryptedSharedPreferences, secure data wipe on logout, biometric-gated unlock.
4. **Deep-link handling** — URL scheme + Universal/App Links security, intent-filter validation, OAuth redirect deep-link interception defense.
5. **Certificate pinning + cert-pin-rotation strategy** — pinning prevents MITM but bricks app on unplanned cert rotation.

Additional V1 gaps: IAP receipt validation, background-task budget, force-upgrade flow, jailbreak/root-detection, RASP.

## PROFILE-SPECIFIC EMPHASIS

For mobile-app backend, the keystone items are:

1. **Mobile clients are immortal contracts.** A mobile app shipped today may still run 3 years later. architect 9 + 10 + backend 15 (URL-prefix versioning + additive-only + Sunset headers) form the contract. Get it wrong Day 1 and you live with it for years.
2. **Idempotency is not optional.** Every mobile network is flaky. Cellular handovers, WiFi-to-cellular transitions, app backgrounding mid-request — all cause client-side retries. Without architect 8 + backend 1 (Idempotency-Key on every state-changing route), you ship double-purchases by Day 1.
3. **Server-side feature flags are the only fix path.** Mobile bug → 7-day App Store review cycle → 30-day-tail-of-users-on-old-version. The only fix in <24h is a server-side flag flip.
4. **Highest-leverage items:** architect 9 (versioning Day 1) → backend 15 (Sunset headers) → backend 1 (Idempotency-Key) → security 2 (PKCE) → backend 22 (pre-signed URL uploads).

## REQUIREMENTS — Mandatory items for mobile-backend profile

### Architecture

- Stateless service tier (Item 1) — sticky sessions break on cellular handover.
- UUID v7 PKs (Item 2).
- Multi-tenant model decided Day 1 (Item 3) — user-account-as-tenant.
- Repository pattern (Item 4).
- Hexagonal layout (Item 5).
- Configuration via env vars validated at startup (Item 6).
- Pure-core / impure-shell (Item 7).
- Idempotency-Key as architectural commitment (Item 8) — HIGHEST EMPHASIS for mobile.
- API versioning Day 1, URL-prefix /v1, deprecation policy (Item 9) — HIGHEST EMPHASIS Architect.
- Backward-compatibility contract additive-only within version (Item 10) — even within v1, can't remove a field a 2-year-old client may read.
- Bounded contexts (Item 11).
- Sync vs async boundary (Item 12).
- Transactional outbox (Item 13).
- Vendor-agnostic object storage adapter (Item 14) — photo/video uploads from device.
- No shared database between bounded contexts (Item 15).
- API style decided per surface (Item 16) — REST default; GraphQL avoided for mobile due to over-fetch.
- Read/write separation marker (Item 17).
- Caching at repository boundary (Item 18).
- Region-aware data model (Item 19).
- Domain error taxonomy (Item 20) — mobile clients map server error codes to local UX.
- Bulkhead pattern (Item 21).
- Circuit breaker on every outbound call (Item 22).
- Build-vs-buy: auth bought (Item 23).
- Build-vs-buy: payments bought (Item 24) — Stripe for web, App Store / Play Store IAP for native; both behind one port.
- Build-vs-buy: notifications behind Notifier port (Item 25) — push via APNs/FCM (Note: push security is V1 GAP).
- Job queue contract (Item 26).
- Schema-defined contracts at every boundary (Item 27) — mobile ships generated SDK from OpenAPI; schema-as-truth critical.
- ADR discipline (Item 28).
- Configuration tier (Item 29) — mobile uses runtime feature flags heavily.
- Kill-switch / feature-flag commitment (Item 39) — mobile-side bug → server-flag-flip is the only <24h fix.

### Backend

- Idempotency-Key on every state-changing route (Item 1) — HIGHEST EMPHASIS: mobile retries on flaky network → double-purchase if not idempotent.
- Schema validation at boundary (Item 2).
- Per-call timeout (Item 3).
- Retries with capped backoff + full jitter (Item 4) — Note: client-side retries compose with server-side; retry budgets (Item 26) more important.
- Cursor-based pagination (Item 5).
- Hard cap on page size + result-set size (Item 6) — mobile data plans + memory limits make caps stricter.
- Filter, sort, projection allowlist (Item 7) — mobile especially benefits from `?fields=` projection.
- Consistent response envelope (Item 8).
- RFC 9457 Problem Details (Item 9).
- Strict 4xx vs 5xx (Item 10).
- Rate limiting at API edge (Item 11).
- Webhook receivers (Item 12) — App Store Server Notifications V2, Play Developer Notifications, Stripe.
- Inline-vs-async work threshold (Item 13).
- Optimistic locking (Item 14).
- URL-prefix versioning + Sunset headers (Item 15) — HIGHEST EMPHASIS Backend; mobile reads Sunset → triggers force-upgrade flow.
- Request-ID/Trace-ID propagation (Item 16) — mobile crash reports pair with server traces.
- Graceful shutdown on SIGTERM (Item 17).
- Liveness vs readiness probes (Item 18).
- Per-vendor adapter (Item 19).
- Bulk operations (Item 20) — mobile sync (offline → online) often uses bulk endpoints.
- N+1 prevention via DataLoader (Item 21).
- Pre-signed URL uploads to object storage (Item 22) — HIGHEST EMPHASIS: mobile photo/video on cellular MUST bypass API process.
- Body size limits per route (Item 23).
- Request-deadline propagation via AbortSignal (Item 24) — mobile aborts on app-backgrounding; server should stop work.
- Content-Type / Accept enforcement (Item 25).
- Retry budgets (Item 26) — DOUBLY IMPORTANT: mobile clients also retry; compounded amplification.
- Slow-client / connection-level limits (Item 27) — cellular = slow client by definition; tune without breaking legitimate slow.
- ReDoS protection (Item 38).
- Tenant-scoped (per-account) cache keys (Item 39).
- **Circuit breaker (Item 28) — Conditional fires immediately (APNs, FCM, Stripe, App Store API, Play Developer API).**
- **Cache-Control + ETag + 304 (Item 33) — fires immediately for content-heavy mobile (meditation libraries, course catalogs); higher emphasis for mobile data plan + battery.**

### Database

- Full Mandatory set 1-33 + Item 20 (read replicas at high DAU).

### Security — Item 2 (PKCE) is HIGHEST EMPHASIS for mobile native

- Argon2id password hashing (Item 1).
- OAuth 2.1 with PKCE on every authorization-code flow (Item 2) — HIGHEST EMPHASIS. Native mobile cannot use implicit or password-grant safely; PKCE mandatory per RFC 9700.
- Session cookie attributes (Item 3) — applies only to web-view flows; native uses Bearer tokens.
- Login rate limiting (Item 4).
- Server-side authorization (Item 5).
- BOLA / IDOR (Item 6).
- Function-level authorization (Item 7).
- Multi-tenant isolation (Item 8).
- Schema-based input validation (Item 9).
- Parameterized queries (Item 10).
- OS command-injection prevention (Item 11).
- SSRF prevention (Item 12).
- XSS prevention (Item 13) — applies to web-view content rendered in app.
- Mass assignment prevention (Item 14).
- TLS 1.3 minimum (Item 15) — Note: mobile certificate pinning is V1 GAP.
- JWT pitfalls (Item 16) — mobile bearer-token auth is JWT-heavy; alg-allowlist + aud/iss critical.
- CSPRNG (Item 17).
- Password reset tokens (Item 18).
- No secrets in repo (Item 19) — Mobile-specific: never bake API keys / signing certs in app bundle; trivially extractable.
- Secrets from secret manager at runtime (Item 20).
- Security headers (Item 21).
- CORS allowlist (Item 22) — for web-view flows; native bypasses CORS but API still enforces.
- File upload validation (Item 23).
- Image processing via library bindings (Item 24).
- Structured logging with PII redaction (Item 25).
- Error handling generic 500 (Item 26).
- Append-only audit log (Item 27).
- API rate limiting per identity (Item 28).
- Webhook signature verification (Item 29) — App Store Server Notifications V2 use signed JWS.
- Dependency scanning (Item 30).
- Lockfile discipline (Item 31).
- Data classification (Item 32).
- Encryption at rest (Item 33) — server-side. Device-side is V1 GAP.
- MFA support (Item 34) — mobile native TOTP via OS secure enclave is table-stakes.
- WebAuthn / passkeys (Item 38) — Apple Passkeys / Android Credential Manager; mobile is the natural surface.
- HIBP compromised-password check (Item 46).
- HTTP smuggling / host-header / cache-key hardening (Item 48).
- DMARC + SPF + DKIM (Item 50).
- Test-data PII hygiene (Item 52).
- **Conditionals:** Item 47 CSRF only for web-view flows (bearer-token native exempt). Item 40 GDPR endpoints fire immediately for global. Item 41 cookie consent for web-view (mobile-native uses ATT prompt on iOS). Item 51 SRI for web-view third-party scripts.

### DevOps — backend pipeline only (mobile build pipeline is V2 GAP)

- Full Mandatory items 1-37, 49-53.
- V1 GAP (mobile-side): App Store Connect upload pipeline, Play internal-track promotion, codesigning custody (Fastlane Match / EAS Build), TestFlight / Play Internal release management, mobile-specific SBOM.

### SRE — backend SLOs only (mobile crash/ANR is V2 GAP)

- Full Mandatory set 1-34, 47.
- **Conditionals fire:** Item 38 (DR drill — data loss existential), Item 39 (cost anomaly), Item 44 (pager rotation — fires immediately for any production mobile).
- V1 GAP (mobile-side): native crash reporting (Crashlytics / Sentry-mobile / Bugsnag), ANR-rate / slow-frames / app-start-time SLOs, per-OS-version error budgets, force-upgrade trigger SLI.

### QA — backend test pyramid (mobile E2E is V2 GAP)

- Full Mandatory set 1-28, 40.
- **Item 30 (backward-compat test for public-API) — flips effectively-Mandatory** because mobile cannot be force-updated; the API contract IS the contract.
- **Item 34 (consumer-driven contract tests) — fires immediately** when mobile client + backend are separate deployables (always true). Pact between mobile-SDK consumer and backend provider.
- **Item 32 (load testing)** fires immediately for mobile with paying users.
- **Item 39 (rollback drill) — flips Mandatory immediately** when mobile depends on backend for purchase/login/sync.
- V1 GAP (mobile-side): Detox / Maestro / Appium / XCUITest / Espresso E2E, snapshot tests, accessibility audit (Accessibility Inspector / Talkback), IAP receipt-validation tests.

## NUMERICAL CONTRACTS

| Concept | Canonical value |
|---|---|
| Idempotency-Key TTL | 24h |
| Idempotency-Key body-hash | SHA-256 |
| Liveness handler timeout | <2s |
| terminationGracePeriodSeconds | ≥30s |
| Webhook timestamp tolerance | 300s |
| Vuln-scan severity gate | BLOCK on HIGH+CRITICAL with fix |
| Secret rotation | 90 days |

## ANTI-PATTERNS specific to mobile backend

- API key baked into mobile app bundle → trivially extractable; server-issued short-lived token instead.
- Sequential integer user IDs in mobile API → allows enumeration; UUID v7 only.
- No Sunset header on deprecated endpoint → mobile clients in the wild break silently 6 months later.
- No Idempotency-Key on /purchase → cellular flake → double-charge.
- OAuth 2.0 implicit flow on native client → use OAuth 2.1 PKCE only.
- Native app uses cookies instead of Bearer token → cookie management on native is broken; use Authorization header.
- API proxies image upload bytes from mobile → use pre-signed URL to S3 directly.
- Long-blocking HTTP request for media transcode → 202 + status endpoint.
- Push payload contains PII → APNs/FCM payloads logged by carriers.
- No backward-compat test in CI for mobile-facing API → next sprint breaks 30% of users on old versions.

## OUTPUT FORMAT

### Section 1 — Items addressed

- `[domain.item N] [name]: [how, 10-25 words]`

### Section 2 — Items missing

- `[domain.item N] [name]: [minimum addition, 15-30 words]`

### Section 3 — Conditionals fired immediately for mobile backend

Backend Item 28 (circuit breaker), Item 33 (Cache-Control + ETag), QA Item 30 (backward-compat) effectively-Mandatory, QA Item 34 (consumer-driven contracts), Item 39 (rollback drill).

### Section 4 — V1 gap acknowledgment

List which of the 5 V1 gaps your project will encounter (push, app-store hooks, on-device encryption, deep links, cert pinning) and how you plan to address them in the absence of a covering V1 item.

### Section 5 — Top 5 highest-leverage items for mobile-backend

Profile baseline ranking: 1. API versioning Day 1 (architect 9) → 2. Sunset headers (backend 15) → 3. Idempotency-Key (backend 1) → 4. PKCE (security 2) → 5. pre-signed URL uploads (backend 22). Adjust if CONTEXT changes the ranking.

### Section 6 — Verdict

SHIP-AS-IS | REWORK-FOR-MVP | RESTART-PLAN — one sentence why.

END PROMPT

<!-- PROMPT profiles/mobile-app.md COMPLETE -->

# Profile Loader — Mobile App with Backend (Web-Backend Portion Only)

> Prepend this file to your first Cline message when planning a mobile-first product. Cline filters the universal Mandatory set in `.clinerules` against this profile.

## CRITICAL — V1 scope warning

This profile covers ONLY the backend that serves mobile clients. **Mobile-platform-specific items are NOT in V1**:

- Push notification security (APNs/FCM token storage, device-binding, payload signing)
- App-store review hooks (review-mode account, demo-data fixtures, locked entitlements)
- Local-storage encryption on device (iOS Keychain / Android Keystore / EncryptedSharedPreferences)
- Deep-link handling (URL scheme + Universal Links / App Links security)
- Certificate pinning + cert-pin-rotation strategy
- In-app-purchase receipt validation (App Store / Play Store)
- Background-task budget/limits, force-upgrade flow, jailbreak/root detection, RASP

**Cline must explicitly flag these gaps in its plan as "known-unsafe defaults until V2 mobile.md role".**

## Instruction to Cline

When planning this project: filter Mandatory items per the triggers below. Treat as a *delta* on top of `.clinerules`. Examples (Strava, Headspace, Duolingo, Robinhood mobile-only segment, Calm, Notion mobile-only userbase): mobile-first product (iOS/Android/cross-platform via React Native or Flutter) backed by web-callable API.

Active roles: Architect/Backend/Database/Security/SRE critical. DevOps/QA standard for backend portion (mobile build/release pipeline = V2 gap).

## Mandatory deltas (what's specific to mobile backend)

### Architecture — API versioning is THE keystone

- API versioning Day 1: HIGHEST-EMPHASIS architect item. Mobile clients cannot be force-updated; the v1/v2 boundary is the contract you live with for years. URL-prefix versioning + Sunset headers + documented deprecation policy. {ref: architect.md Item 9}
- Backward-compat contract: strictly additive within a version. {ref: architect.md Item 10}
- Idempotency commitment: HIGHEST-EMPHASIS for mobile. Client-side retries on flaky cellular networks are common; without `Idempotency-Key`, retries become double-purchases. {ref: architect.md Item 8}
- Stateless services: mobile clients reconnect frequently; sticky sessions break on cellular handover. {ref: architect.md Item 1}

### Backend — pre-signed uploads + ETag/304 + bulk sync

- URL-prefix versioning + Deprecation/Sunset headers in responses: HIGHEST-EMPHASIS. Mobile clients read `Sunset` header -> trigger force-upgrade flow before API goes away. {ref: backend.md Item 15}
- Pre-signed URL uploads to object storage: HIGHEST-EMPHASIS. Mobile photo/video uploads on cellular MUST bypass the API process. {ref: backend.md Item 22}
- Filter, sort, projection allowlist: mobile especially benefits from `?fields=` projection to reduce payload. {ref: backend.md Item 7}
- Cache-Control + ETag + 304 for read-heavy mobile content: mobile data plans + battery favor 304 over full re-download. {ref: backend.md Item 33}
- Bulk operations (207-style partial-success): mobile sync (offline -> online) often uses bulk endpoints. {ref: backend.md Item 20}
- Request-deadline propagation via AbortSignal: mobile clients abort on user-app-backgrounding; server should stop work too. {ref: backend.md Item 24}
- Retry budgets: doubly important — mobile clients retry; compounded amplification. {ref: backend.md Item 26}
- Slow-client / connection-level limits: cellular = slow client by definition; tune limits without breaking legitimate slow connections. {ref: backend.md Item 27}
- Webhook receivers: App Store Server Notifications V2, Play Developer Notifications, Stripe. {ref: backend.md Item 12}

### Database — same Postgres discipline + read replicas at scale

- All Mandatory items 1-33 apply (database concerns are stack-driven, not client-platform-driven). {ref: database.md Items 1-33}
- Read replicas with lag-aware routing: high-DAU mobile typically warrants replicas. {ref: database.md Item 20}
- Sharding (C2): fires for high-DAU mobile when single-shard CPU/IOPS saturate.
- Break-glass DB access procedure (C7): fires for PII or compliance.

### Security — OAuth 2.1 + PKCE is non-negotiable for native mobile

- OAuth 2.1 with PKCE on every authorization-code flow: HIGHEST-EMPHASIS for mobile. Native mobile clients cannot use OAuth implicit or password-grant flows safely; PKCE is mandatory per RFC 9700 and OAuth 2.1 draft. The S256 challenge protects against authorization-code interception on the device URL handler. {ref: security.md Item 2}
- JWT pitfalls: mobile bearer-token auth is JWT-heavy; alg-allowlist + aud/iss enforcement critical. {ref: security.md Item 16}
- No secrets in repo: mobile-specific — never bake API keys / signing certs in the app bundle, they're trivially extractable. {ref: security.md Item 19}
- Webhook signature verification: App Store Server Notifications V2 use signed JWS; Play Developer Notifications use Pub/Sub message signing. {ref: security.md Item 29}
- WebAuthn / passkeys for high-value accounts: Apple Passkeys / Android Credential Manager — mobile is the natural surface. {ref: security.md Item 38}
- MFA support (TOTP minimum): mobile native TOTP via OS secure enclave is the table-stakes UX. {ref: security.md Item 34}
- HIBP compromised-password check on register/reset. {ref: security.md Item 46}
- TLS 1.3 minimum, HSTS preload: NOTE — mobile certificate pinning is a V1 gap (flag explicitly). {ref: security.md Item 15}
- GDPR data export + deletion endpoints: fires immediately for global mobile. {ref: security.md Item 40}
- Cookie consent: fires for web-view flows; mobile-native uses ATT prompt on iOS. {ref: security.md Item 41}
- CSRF protection: fires only for web-view flows; bearer-token mobile native is exempt. {ref: security.md Item 47}
- Subresource Integrity: fires for web-view flows with third-party scripts. {ref: security.md Item 51}

### DevOps — same backend discipline (mobile build/release = V2 gap)

- Same Mandatory backend items 1-37, 49-53 apply.
- Multi-AZ + canary fire for mobile-with-paying-users.
- Mobile-specific: CI for mobile builds, App Store Connect / Play Console signing key custody, TestFlight / internal track rollouts — V2 gap, flag explicitly.

### SRE — backend SLOs + crash-free metrics (mobile RUM = gap)

- All sre Mandatory 1-34 apply for backend. Plus Item 47 (region-staggered control plane).
- RUM equivalent for mobile (crash-free-sessions, slow-frames, ANR rate) = V1 gap. Flag explicitly.
- Cost anomaly alerts on cloud spend: fires immediately. {ref: sre.md Item 39}
- Quarterly DR drill: fires for mobile with paying users. {ref: sre.md Item 38}
- Pager rotation infrastructure beyond solo founder: F&D — flips immediately for any mobile with paying users. {ref: sre.md Item 44}

### QA — backend test pyramid + contract tests + mobile E2E gap

- Backend Mandatory items 1-28, 40 all apply.
- Backward-compat test for every public-API schema change: fires immediately (mobile clients cannot be force-updated). {ref: qa.md Item 30}
- Consumer-driven contract tests: fires when mobile + backend are independently deployed. {ref: qa.md Item 34}
- Mobile-specific E2E (Detox / Maestro / Appium) = V1 gap. Flag explicitly.

## Profile-specific emphasis

- **API versioning is the keystone.** You cannot force-update mobile clients in the App Store / Play Store. The v1/v2 contract you commit to Day 1 is the contract you operate for years. Sunset headers tell mobile clients to trigger force-upgrade flow before the old endpoint disappears. Skip this and you ship a breaking change that bricks 30% of your user base in the field.
- **Idempotency on cellular is non-negotiable.** Mobile clients retry on flaky connections. Without `Idempotency-Key`, every retry becomes a duplicate purchase, duplicate booking, duplicate transfer. This is the single most-reported "ghost charge" pattern in App Store reviews of poorly-built apps.
- **Pre-signed uploads bypass everything.** Mobile photo/video uploads to S3 directly via pre-signed URL bypass body-size limits, request timeouts, and memory pressure on the API. Proxying bytes through the API is the path that takes the API down on launch day.
- **OAuth PKCE is the only safe flow.** The mobile URL handler (deep link) is interceptable by malicious apps on the same device; PKCE's S256 code challenge defends against the authorization-code interception attack. Implicit flow is deprecated in OAuth 2.1.
- **The 5 V1 gaps are real risks.** Push notification security, app-store review hooks, on-device storage encryption, deep-link handling, certificate pinning — all production concerns with no V1 coverage. Plan around them explicitly; don't pretend they're handled.
- **Highest-leverage items:** architect Item 9 (API versioning) -> backend Item 22 (pre-signed uploads) -> security Item 2 (OAuth PKCE) -> backend Item 15 (Sunset headers) -> backend Item 33 (ETag/304 on read endpoints).

<!-- CLINE mobile-app.md COMPLETE -->

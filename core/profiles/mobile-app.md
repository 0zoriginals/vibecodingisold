---
type: project-profile
profile: mobile-app
generated_at: 2026-05-02
mandatory_items_count: 220
v1_gaps_flagged: 5
approx_input_tokens: 8200
---

# Profile: Mobile App with Backend (Web-Backend Portion Only)

> A mobile-first product (iOS / Android / cross-platform via React Native or Flutter) backed by a web-callable API. This profile covers ONLY the backend that serves the mobile clients — the mobile-platform-specific items (push notifications, in-app purchase receipts, deep links, on-device storage encryption, app-store review hooks) are NOT yet in V1 and are flagged as gaps. Examples: Strava, Headspace, Duolingo, Robinhood (mobile-only segment), Calm, Notion mobile-only userbase.
>
> **Worked example:** [examples/mobile-app-example.md](../../examples/mobile-app-example.md) — ShelfTrack (fictional B2C mobile inventory app, React Native, on-device LLM recipe suggestion). Includes honest treatment of the 5 documented V1 gaps.

## Active roles (with weighting)

- **Architect:** critical — API versioning becomes the keystone item because mobile clients cannot be force-updated; the v1/v2 boundary is the contract you live with for years.
- **Backend:** critical — same backend role as B2C/B2B, with elevated emphasis on Item 15 (URL-prefix versioning + Deprecation/Sunset headers) and Item 22 (pre-signed URL uploads, since mobile networks are flaky).
- **Database:** critical — same as B2C; user-account scoping is the dominant tenancy model.
- **Security:** critical — OAuth 2.1 PKCE (Item 2) is non-negotiable for native mobile clients; certificate pinning is a gap.
- **DevOps:** standard — same backend deployment discipline; mobile build/release pipeline is a gap (V2).
- **SRE:** critical — RUM equivalent for mobile (crash-free-sessions, slow-frames, ANR rate) is a gap; backend SLOs apply normally.
- **QA:** standard — backend QA applies; mobile-specific E2E (Detox / Maestro / Appium) is a gap.
- **Mobile (NOT IN V1):** the mobile-client role file does not yet exist.

## V1 gaps explicitly flagged

These five mobile-specific concerns have NO covering item in any V1 role file. Treat as known-unsafe defaults until V2 mobile.md role:

1. **Push notification security** — APNs / FCM token storage, device-binding, push-payload signature/encryption, silent-push abuse defense. NO V1 item.
2. **App-store review hooks** — review-mode account, demo-data fixtures, locked-down entitlements during review, App Store / Play Store reviewer-account discipline. NO V1 item.
3. **Local-storage encryption on device** — iOS Keychain / Android Keystore + EncryptedSharedPreferences usage, secure data wipe on logout, biometric-gated unlock. NO V1 item.
4. **Deep-link handling** — URL scheme + Universal Links / App Links security, intent-filter validation, OAuth redirect deep-link interception defense. NO V1 item.
5. **Certificate pinning + cert-pin-rotation strategy** — pinning prevents MITM but bricks the app on unplanned cert rotation; the rotation playbook is a gap. NO V1 item.

Additional mobile-platform gaps in V1: in-app-purchase receipt validation (App Store / Play Store), background-task budget/limits, force-upgrade flow, jailbreak/root-detection-vs-graceful-degradation, RASP (Runtime Application Self-Protection).

## Mandatory items (filtered — backend portion only)

### Architect (29 items active)

- **architect.md Item 1 — Stateless service tier:** Mandatory
  - Mobile clients reconnect frequently; sticky sessions break on cellular handover.
- **architect.md Item 2 — UUID v7 primary keys:** Mandatory
- **architect.md Item 3 — Multi-tenant model decided Day 1:** Mandatory
  - User-account-as-tenant; same isolation discipline.
- **architect.md Item 4 — Repository pattern:** Mandatory
- **architect.md Item 5 — Hexagonal layout:** Mandatory
- **architect.md Item 6 — Configuration via env vars validated at startup:** Mandatory
- **architect.md Item 7 — Pure-core / impure-shell:** Mandatory
- **architect.md Item 8 — Idempotency as architectural commitment:** Mandatory
  - Highest-emphasis item for mobile: client-side retries on flaky cellular networks are common. Without `Idempotency-Key`, retries become double-purchases.
- **architect.md Item 9 — API versioning strategy committed Day 1 (URL prefix `/v1`, deprecation policy):** Mandatory
  - Highest-emphasis Architect item for this profile. Mobile clients in the wild can be 2+ years old; v1 must remain callable for years after v2 ships.
- **architect.md Item 10 — Backward-compatibility contract (additive-only within a version):** Mandatory
  - Same reason; even within v1, you cannot remove a field a 2-year-old client may read.
- **architect.md Item 11 — Bounded contexts mapped before code:** Mandatory
- **architect.md Item 12 — Sync vs async boundary:** Mandatory
- **architect.md Item 13 — Transactional outbox:** Mandatory
- **architect.md Item 14 — Vendor-agnostic adapter for object storage:** Mandatory
  - Photo / video uploads from device.
- **architect.md Item 15 — No shared database between bounded contexts:** Mandatory
- **architect.md Item 16 — API style decided per surface:** Mandatory
  - REST default for mobile; gRPC if both clients support it (rare for cross-platform); GraphQL avoided for mobile due to over-fetch concerns.
- **architect.md Item 17 — Read/write separation marker:** Mandatory
- **architect.md Item 18 — Caching at repository boundary:** Mandatory
- **architect.md Item 19 — Region-aware data model:** Mandatory
- **architect.md Item 20 — Domain error taxonomy:** Mandatory
  - Mobile clients map server error codes to local UX; stable taxonomy critical.
- **architect.md Item 21 — Bulkhead pattern:** Mandatory
- **architect.md Item 22 — Circuit breaker on every outbound call:** Mandatory
- **architect.md Item 23 — Build-vs-buy: authentication is bought:** Mandatory
- **architect.md Item 24 — Build-vs-buy: payments are bought:** Mandatory
  - Stripe for web-purchase paths; App Store / Play Store IAP for mobile-native purchases — both wrapped behind a single port.
- **architect.md Item 25 — Build-vs-buy: email/SMS/push:** Mandatory
  - Push delivery via APNs / FCM; vendor-neutral abstraction (e.g., OneSignal / Pusher / native FCM) behind `Notifier` port. Note: push *security* is V1 gap (above).
- **architect.md Item 26 — Job queue contract:** Mandatory
- **architect.md Item 27 — Schema-defined contracts at every boundary:** Mandatory
  - Mobile clients ship with a generated SDK from the OpenAPI; schema-as-truth is critical.
- **architect.md Item 28 — ADR discipline:** Mandatory
- **architect.md Item 29 — Configuration tier:** Mandatory
  - Mobile uses runtime feature flags heavily (force-upgrade banner, A/B test cohorts).
- **architect.md Item 39 — Kill-switch / runtime feature-flag commitment:** Mandatory
  - Mobile-side bug → server-side feature flag flip is the only fix path that doesn't require app-store review; %-rollout + instant kill is critical.
- **architect.md Item 32 — Multi-region active-active deployment:** Conditional-trigger:global-mobile-userbase (typically fires for global mobile)
- **architect.md Item 30 — Workflow / saga engine:** Conditional-trigger:long-running-multi-step (fires for IAP purchase reconciliation)
- **architect.md Item 36 — Service mesh:** F&D
- **architect.md Item 37 — Per-tenant database isolation:** F&D — typically does NOT fire for B2C-style mobile

### Backend (33 items active)

- **backend.md Item 1 — Idempotency-Key on every state-changing route:** Mandatory
  - Highest-emphasis item: mobile retries on flaky network → double-purchase / double-post if not idempotent.
- **backend.md Item 2 — Schema validation at boundary:** Mandatory
- **backend.md Item 3 — Per-call timeout:** Mandatory
- **backend.md Item 4 — Retries with capped exponential backoff and full jitter:** Mandatory
  - Note: client-side retries from mobile compose with server-side retries; retry budgets (Item 26) become more important.
- **backend.md Item 5 — Cursor-based pagination:** Mandatory
- **backend.md Item 6 — Hard cap on page size and result-set size:** Mandatory
  - Mobile data plans + memory limits make this stricter (typically smaller caps than web).
- **backend.md Item 7 — Filter, sort, projection allowlist:** Mandatory
  - Mobile especially benefits from `?fields=` projection to reduce payload.
- **backend.md Item 8 — Consistent response envelope:** Mandatory
- **backend.md Item 9 — RFC 9457 Problem Details:** Mandatory
- **backend.md Item 10 — Strict 4xx vs 5xx discipline:** Mandatory
- **backend.md Item 11 — Rate limiting at the API edge:** Mandatory
- **backend.md Item 12 — Webhook receivers (App Store Server Notifications V2, Play Developer Notifications, Stripe):** Mandatory
- **backend.md Item 13 — Inline-vs-async work threshold:** Mandatory
- **backend.md Item 14 — Optimistic locking with version columns:** Mandatory
- **backend.md Item 15 — URL-prefix versioning + Deprecation/Sunset headers:** Mandatory
  - Highest-emphasis Backend item. Mobile clients read `Sunset` header → trigger force-upgrade flow before the API goes away.
- **backend.md Item 16 — Request-ID / Trace-ID propagation (W3C Trace-Context):** Mandatory
  - Mobile crash reports pair with server traces via this header.
- **backend.md Item 17 — Graceful shutdown on SIGTERM:** Mandatory
- **backend.md Item 18 — Liveness vs readiness probes:** Mandatory
- **backend.md Item 19 — Per-vendor adapter:** Mandatory
- **backend.md Item 20 — Bulk operations:** Mandatory
  - Mobile sync (offline → online) often uses bulk endpoints.
- **backend.md Item 21 — N+1 prevention via DataLoader:** Mandatory
- **backend.md Item 22 — Pre-signed URL uploads to object storage:** Mandatory
  - Highest-emphasis: mobile photo/video uploads on cellular MUST bypass the API process.
- **backend.md Item 23 — Body size limits per route:** Mandatory
- **backend.md Item 24 — Request-deadline propagation:** Mandatory
  - Mobile clients abort on user-app-backgrounding; server should stop work too.
- **backend.md Item 25 — Content-Type / Accept enforcement:** Mandatory
- **backend.md Item 26 — Retry budgets:** Mandatory
  - Doubly-important because mobile clients also retry; compounded amplification.
- **backend.md Item 27 — Slow-client / connection-level limits:** Mandatory
  - Cellular = slow client by definition; tune limits accordingly without breaking legitimate slow connections.
- **backend.md Item 38 — ReDoS protection:** Mandatory
- **backend.md Item 39 — Tenant-scoped cache keys (per-account):** Mandatory
- **backend.md Item 28 — Circuit breaker on external dependencies:** Conditional-trigger:multiple-external-deps (fires immediately — APNs, FCM, Stripe, App Store API, Play Developer API)
- **backend.md Item 33 — Cache-Control + ETag + 304:** Conditional-trigger:read-heavy-mobile-content (fires immediately for content-heavy mobile apps — meditation libraries, course catalogs, feed)
  - Higher emphasis: mobile data plans + battery favor 304 over full re-download.
- **backend.md Item 31 — Long-running async pattern (202 + status endpoint):** Conditional-trigger:expensive-operations (fires for video processing, ML inference, exports)
- **backend.md Item 32 — Streaming responses:** Conditional-trigger:realtime-features (fires for chat / live-feed / live-tracking)
- **backend.md Item 36 — Backpressure / load shedding:** F&D — flips to Mandatory once viral spike or app-launch-day exceeds autoscaling
- **backend.md Item 30 — Outbound webhook delivery system:** Conditional-trigger:product-offers-webhooks (typically does NOT fire for pure mobile-consumer)
- **backend.md Item 40 — Read-after-write consistency token:** Conditional-trigger:read-replicas-in-use
- **backend.md Item 37 — Per-tenant bulkhead:** F&D

### Database (35 items active)

All 33 Mandatory items 1–33 apply, plus Item 20 (read replicas) and triggered Conditionals.

- **database.md Items 1–33 (full Mandatory set):** Mandatory
  - Every item applies; database concerns are stack-driven (Postgres), not client-platform-driven.
- **database.md Item 20 — Read replicas with lag-aware routing:** Mandatory
  - High-DAU mobile typically warrants replicas.
- **database.md Item C5 — Autovacuum tuning:** Conditional-trigger:per-table-bloat-persists (fires for hot like/event tables)
- **database.md Item C6 — pg_partman automation:** Conditional-trigger:partitioning-active
- **database.md Item C2 — Sharding:** Conditional-trigger:single-shard-CPU/IOPS-saturation (fires for high-DAU mobile)
- **database.md Item C7 — Break-glass database access procedure:** Conditional-trigger:PII-or-compliance
- **database.md Item C3 — Multi-region replicas:** Conditional-trigger:multi-region-active-active

### Security (40 items active — including elevated PKCE and gaps flagged)

- **security.md Item 1 — Argon2id password hashing:** Mandatory
- **security.md Item 2 — OAuth 2.1 with PKCE on every authorization-code flow:** Mandatory
  - HIGHEST-EMPHASIS for mobile. Native mobile clients cannot use OAuth implicit or password-grant flows safely; PKCE is mandatory per RFC 9700 and current OAuth 2.1 draft. The S256 challenge protects against authorization-code interception on the device URL handler.
- **security.md Item 3 — Session cookie attributes:** Mandatory
  - Note: native mobile typically uses Bearer tokens via Authorization header instead of cookies; cookie attributes apply only to web-view flows.
- **security.md Item 4 — Login rate limiting:** Mandatory
- **security.md Item 5 — Server-side authorization on every protected request:** Mandatory
- **security.md Item 6 — BOLA / IDOR prevention:** Mandatory
- **security.md Item 7 — Function-level authorization at the route layer:** Mandatory
- **security.md Item 8 — Multi-tenant isolation server-side:** Mandatory
- **security.md Item 9 — Schema-based input validation:** Mandatory
- **security.md Item 10 — Parameterized queries:** Mandatory
- **security.md Item 11 — OS command-injection prevention:** Mandatory
- **security.md Item 12 — SSRF prevention:** Mandatory
- **security.md Item 13 — XSS prevention with CSP:** Mandatory
  - Applies to web-view content rendered inside the mobile app.
- **security.md Item 14 — Mass assignment / over-posting prevention:** Mandatory
- **security.md Item 15 — TLS 1.3 minimum, HSTS preload, modern cipher suites:** Mandatory
  - Mobile certificate pinning is a V1 gap — see top of file.
- **security.md Item 16 — JWT pitfalls:** Mandatory
  - Mobile bearer-token auth is JWT-heavy; alg-allowlist + aud/iss enforcement critical.
- **security.md Item 17 — CSPRNG for all security tokens:** Mandatory
- **security.md Item 18 — Password reset tokens:** Mandatory
- **security.md Item 19 — No secrets in repo:** Mandatory
  - Mobile-specific: never bake API keys / signing certs in the app bundle; they're trivially extractable.
- **security.md Item 20 — Secrets loaded from secret manager at runtime:** Mandatory
- **security.md Item 21 — Security headers:** Mandatory
  - Helmet defaults apply to API responses.
- **security.md Item 22 — CORS allowlist:** Mandatory
  - For web-view flows; native mobile bypasses CORS but the API still enforces.
- **security.md Item 23 — File upload validation:** Mandatory
- **security.md Item 24 — Image processing via library bindings:** Mandatory
- **security.md Item 25 — Structured logging with PII/secret redaction:** Mandatory
- **security.md Item 26 — Error handling (generic 500):** Mandatory
- **security.md Item 27 — Append-only audit log for security events:** Mandatory
- **security.md Item 28 — API rate limiting per identity:** Mandatory
- **security.md Item 29 — Webhook signature verification:** Mandatory
  - App Store Server Notifications V2 use signed JWS; Play Developer Notifications use Pub/Sub message signing.
- **security.md Item 30 — Dependency vulnerability scanning in CI:** Mandatory
- **security.md Item 31 — Lockfile discipline:** Mandatory
- **security.md Item 32 — Data classification at the schema level:** Mandatory
- **security.md Item 33 — Encryption at rest for sensitive data:** Mandatory
  - Server-side. Device-side is V1 gap.
- **security.md Item 34 — MFA support (TOTP minimum):** Mandatory
  - Mobile native TOTP via OS secure enclave is the table-stakes UX.
- **security.md Item 38 — WebAuthn / passkeys for high-value accounts:** Mandatory
  - Apple Passkeys / Android Credential Manager for biometric auth — mobile is the natural surface.
- **security.md Item 46 — HIBP compromised-password check:** Mandatory
- **security.md Item 48 — HTTP request smuggling, host-header, cache-key hardening:** Mandatory
- **security.md Item 50 — DMARC + SPF + DKIM:** Mandatory
- **security.md Item 52 — Test-data PII hygiene:** Mandatory
- **security.md Item 47 — CSRF protection:** Conditional-trigger:cookie-authenticated-flows (fires only for web-view flows; bearer-token mobile native is exempt)
- **security.md Item 40 — GDPR data export and deletion endpoints:** Conditional-trigger:EU-customers (fires immediately for global mobile)
- **security.md Item 41 — Cookie consent and pre-consent tracking blocking:** Conditional-trigger:EU-traffic (fires for web-view flows; mobile-native uses ATT prompt on iOS)
- **security.md Item 49 — Prompt injection / LLM input-output handling:** Conditional-trigger:LLM-on-user-path
- **security.md Item 51 — Subresource Integrity:** Conditional-trigger:web-view-with-third-party-scripts (fires for web-view flows)
- **security.md Item 35 — NoSQL injection sanitization:** Conditional-trigger:MongoDB-or-similar
- **security.md Item 36 — XML external-entity (XXE) hardening:** Conditional-trigger:XML-parsing
- **security.md Item 37 — mTLS between internal services:** Conditional-trigger:zero-trust-internal-network
- **security.md Item 39 — License scanning:** Conditional-trigger:proprietary-distribution
- **security.md Item 42 — Third-party penetration test:** F&D — flips before App Store / Play Store featured placement or first enterprise contract
- **security.md Item 43 — Public bug-bounty program:** F&D
- **security.md Item 44 — HSM-backed key custody:** F&D
- **security.md Item 45 — BYOK:** F&D

### DevOps (42 items active — backend pipeline only; mobile build pipeline is V2 gap)

All Mandatory items 1–37, 49–53 apply.

- **devops.md Items 1–37 (CI/CD baseline, runtime hardening, secrets, backups, networking):** Mandatory
- **devops.md Item 49 — Feature-flag rollout mechanics:** Mandatory
  - Mobile + feature flags = bug-fix-without-app-store-review path.
- **devops.md Item 50 — DSN / connection-string hygiene:** Mandatory
- **devops.md Item 51 — Pinned third-party GitHub Actions:** Mandatory
- **devops.md Item 52 — Domain registrar lock + auto-renewal + TLS auto-renewal monitoring:** Mandatory
- **devops.md Item 53 — Out-of-band status page:** Mandatory
- **devops.md Item 38 — Pod anti-affinity / topology-spread:** Conditional-trigger:multi-AZ
- **devops.md Item 39 — Canary releases with automated rollback signal:** Conditional-trigger:DAU-≥-10k
- **devops.md Item 40 — Multi-region active-passive failover:** Conditional-trigger:99.95%+-SLA-or-global-userbase
- **devops.md Item 41 — Drift detection:** Conditional-trigger:multi-engineer-team
- **devops.md Item 42 — Anonymized prod-shape staging data refresh:** Conditional-trigger:integration-bugs
- **devops.md Item 43 — Off-cloud backup copy:** Conditional-trigger:single-cloud-blast-radius-concern
- **devops.md Item 44 — Ephemeral preview environments per PR:** Conditional-trigger:design-review-friction
- **devops.md Item 45 — License scanning:** Conditional-trigger:proprietary-distribution
- **devops.md Item 46 — Service mesh:** F&D
- **devops.md Item 47 — GitOps:** F&D
- **devops.md Item 48 — Progressive delivery platform:** F&D

V1 gap (DevOps mobile-side): App Store Connect upload pipeline, Play Store internal-track promotion, codesigning key custody (Fastlane Match / EAS Build), TestFlight / Play Internal release management, mobile-specific SBOM (Cocoapods / SPM / Gradle dependency attestation).

### SRE (44 items active — backend SLOs only; mobile crash/ANR is V2 gap)

- **sre.md Items 1–34 (full Mandatory set):** Mandatory
- **sre.md Item 47 — Region-staggered config and control-plane rollout:** Mandatory
- **sre.md Item 35 — Deterministic log sampling:** Conditional-trigger:log-volume-cost-pressure
- **sre.md Item 36 — Tail-based trace sampling:** Conditional-trigger:trace-volume-cost-pressure
- **sre.md Item 38 — Quarterly DR drill against actual backup restore:** Conditional-trigger:enterprise-SLA-or-data-loss-existential
- **sre.md Item 39 — Cost anomaly alerts:** Conditional-trigger:cloud-spend-≥-$1k/mo
- **sre.md Item 40 — Real-User Monitoring (RUM):** Conditional-trigger:web-frontend (fires only for web-view flows; native mobile RUM is V1 gap)
  - V1 gap: native-mobile-RUM (crash-free-sessions, slow-frames, ANR rate, network-error-by-platform) is NOT in V1; flag as Mandatory-by-trigger once mobile.md role exists in V2.
- **sre.md Item 41 — Source maps uploaded for symbolicated client errors:** Conditional-trigger:Sentry-or-equivalent (fires for web-view; native mobile dSYM/proguard upload is the equivalent — V1 gap)
- **sre.md Item 42 — Quarterly capacity planning:** Conditional-trigger:autoscaling-saturated
- **sre.md Item 46 — Observability stack independence:** Conditional-trigger:Roblox-class-cascade-risk
- **sre.md Item 37 — Continuous synthetic load:** Conditional-trigger:low-natural-traffic
- **sre.md Item 43 — Chaos engineering program:** F&D
- **sre.md Item 44 — Pager rotation infrastructure:** F&D — flips immediately for any production mobile app
- **sre.md Item 45 — Documented on-call compensation policy:** F&D

V1 gap (SRE mobile-side): native-mobile crash reporting (Crashlytics / Sentry-mobile / Bugsnag), ANR-rate / slow-frames / app-start-time SLOs, per-OS-version error budgets, force-upgrade trigger SLI.

### QA (32 items active — backend test pyramid; mobile-E2E is V2 gap)

- **qa.md Items 1–28 (full Mandatory set):** Mandatory
- **qa.md Item 40 — Test-data PII hygiene enforcement:** Mandatory
- **qa.md Item 30 — Backward-compatibility test for every public-API schema change:** Mandatory-by-trigger:public-API-with-mobile-clients (fires immediately — mobile cannot be force-updated, so the API contract IS the contract)
  - This Conditional flips effectively-Mandatory for this profile.
- **qa.md Item 32 — Load testing pre-launch + smoke load:** Conditional-trigger:performance-SLA (fires immediately for mobile with paying users)
- **qa.md Item 35 — Synthetic monitors:** Conditional-trigger:critical-paths-with-low-traffic
- **qa.md Item 33 — DAST baseline scan:** Conditional-trigger:public-API + compliance-program
- **qa.md Item 34 — Consumer-driven contract tests:** Conditional-trigger:≥2-independently-deployed-services (fires when mobile client + backend are separate deployables, which is always true)
  - Pact between mobile-SDK consumer and backend provider.
- **qa.md Item 29 — Anonymization pipeline:** Conditional-trigger:prod-shape-data-needed
- **qa.md Item 31 — Visual regression testing:** Conditional-trigger:brand-critical-UI (fires for design-led mobile apps; native mobile snapshot tests are V1 gap)
- **qa.md Item 36 — Keyboard navigation + screen-reader audit:** Conditional-trigger:WCAG-contracted (mobile-side: VoiceOver / TalkBack — V1 gap for the mobile-native portion)
- **qa.md Item 37 — Mutation testing:** F&D
- **qa.md Item 38 — Chaos engineering (cross-reference):** F&D
- **qa.md Item 39 — Quarterly rollback drill (cross-reference):** F&D — flips Mandatory immediately when mobile clients depend on backend for purchase / login / sync

V1 gap (QA mobile-side): Detox / Maestro / Appium / XCUITest / Espresso E2E, snapshot tests via SwiftUI-snapshot-testing or Paparazzi, accessibility audit using Accessibility Inspector / Talkback automated checks, IAP receipt-validation tests via App Store Sandbox / Play License Tester.

## Conditional items NOT triggered for this profile

- **architect.md Item 33 — CQRS:** Read/write divergence rare in mobile-backend.
- **architect.md Item 34 — GraphQL gateway (BFF):** Mobile-only typically picks REST or one mobile-specific gateway.
- **architect.md Item 35 — Event sourcing:** Hard audit/compliance trigger doesn't fire.
- **backend.md Item 30 — Outbound webhook delivery system:** Mobile consumers don't consume webhooks.
- **backend.md Item 37 — Per-tenant bulkhead:** Per-account concurrency isolation unusual.
- **security.md Item 35 — NoSQL injection sanitization:** Default Postgres.
- **security.md Item 39 — License scanning:** SaaS-only mobile.

## Profile-specific emphasis

**Mobile clients are immortal contracts.** A mobile app shipped today may still be running on a user's device 3 years later (especially Android, where users delay OS updates). architect Item 9 + Item 10 + backend Item 15 (URL-prefix versioning + additive-only + Sunset headers) form the contract that lets you evolve the API without bricking old clients. Get this wrong Day 1 and you live with the choice for years; you cannot cleanly retrofit a Sunset header policy after the fact because you don't know what each user has installed.

**Idempotency is not optional.** Every mobile network is flaky. Cellular handovers, WiFi-to-cellular transitions, app backgrounding mid-request — all cause client-side retries. Without architect Item 8 + backend Item 1 (Idempotency-Key on every state-changing route), you ship double-purchases and duplicate-comments by Day 1. This is the highest-leverage individual item for the profile.

**Push, IAP, and on-device storage are V1 gaps.** Five mobile-platform-specific concerns are flagged at the top of this file — they are NOT covered by V1 role files. Treat them as known-unsafe defaults: build them with care now, expect a V2 mobile.md role to formalize the patterns. The most dangerous of these is in-app-purchase receipt validation: a missed receipt-validation step costs you both fraud loss AND App Store / Play Store policy violations.

**Server-side feature flags are the only fix path.** Mobile bug → 7-day App Store review cycle → 30-day-tail-of-users-on-old-version. The only way to ship a fix in <24 hours is a server-side flag flip. architect Item 39 + devops Item 49 (kill-switch + feature-flag rollout) become operationally essential, not nice-to-have.

**Highest-leverage items for this profile:** architect Item 9 (versioning strategy Day 1) → backend Item 15 (Sunset headers) → backend Item 1 (Idempotency-Key) → security Item 2 (PKCE) → backend Item 22 (pre-signed URL uploads).

## Skip / not-applicable items

Backend portions of these don't apply for mobile-first products:

- **backend.md Item 30 — Outbound webhook delivery system** — mobile consumers don't consume webhooks.
- **architect.md Item 35 — Event sourcing** — V2 complexity; not warranted.
- **security.md Item 44 — HSM-backed key custody** — only fires for FedRAMP / regulated.
- **security.md Item 45 — BYOK** — consumer mobile accounts don't get customer-managed keys.

V1 gaps (re-stated): push notification security, IAP receipt validation, on-device storage encryption, deep-link security, certificate pinning, mobile-side build pipeline, mobile-side crash reporting, mobile-native E2E, mobile-native a11y audit. All deferred to V2 mobile.md role.

<!-- PROFILE COMPLETE -->

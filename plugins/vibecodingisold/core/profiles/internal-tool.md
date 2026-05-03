---
type: project-profile
profile: internal-tool
generated_at: 2026-05-02
mandatory_items_count: 184
approx_input_tokens: 8600
---

# Profile: Internal Tool / Admin Dashboard (Lower Availability Targets)

> A web application used only by employees / contractors of the building organization, never exposed to public internet end-users, with relaxed availability targets (99% acceptable, not 99.9%+), authentication via internal SSO/SAML/OIDC, and a smaller user count (typically <500 users). Examples: internal admin dashboards, ops back-office tools, customer-support consoles, internal analytics dashboards, internal forms / approval workflows. Excludes customer-facing portals (those are b2b-saas-web even when "B2B").
>
> Critical principle: "internal" does NOT mean "unsafe". Most security items still apply. The relaxations are operational (multi-region, status page, canary releases) not security.
>
> **Worked example:** [examples/internal-tool-example.md](../../examples/internal-tool-example.md) — OpsConsole (fictional internal admin console for 250-employee SaaS Lattica, mid-SOC-2). 8 explicit operational skips with ADR-numbers; security stays full.

## Active roles (with weighting)

- **Architect:** standard — most patterns apply but at lower scale (single region, simpler tenancy);  build-vs-buy boundaries less critical because vendor switching cost is low.
- **Backend:** standard — same patterns; rate-limiting per identity is less attack-driven, more accidental-DoS-defense.
- **Database:** critical — backup discipline + audit columns + GDPR delete still applies in full; PgBouncer is necessary even for small tools.
- **Security:** critical — internal != trusted. Authorization, audit log, secret management all apply. SSO (Item 2 PKCE relaxed for internal IdP), MFA enforced via IdP.
- **DevOps:** standard — most items apply; multi-region (Item 40), canary (Item 39), status page (Item 53), WAF (Item 30) often skipped.
- **SRE:** standard — SLOs apply but at relaxed targets; quarterly DR drill (Item 38) still applies; on-call (Item 44) often replaced by business-hours support.
- **QA:** standard — same backend test pyramid; lower load-test rigor (qa Item 32).

## Mandatory items (filtered)

### Architect (24 items active — fewer Conditionals trigger)

- **architect.md Item 1 — Stateless service tier:** Mandatory
  - Even small internal tools need rolling deploys.
- **architect.md Item 2 — UUID v7 primary keys:** Mandatory
- **architect.md Item 3 — Multi-tenant model decided Day 1:** Mandatory
  - "Tenant" may be department or business unit; isolation discipline still applies even when tenants are internal.
- **architect.md Item 4 — Repository pattern:** Mandatory
- **architect.md Item 5 — Hexagonal layout:** Mandatory
- **architect.md Item 6 — Configuration via env vars validated at startup:** Mandatory
- **architect.md Item 7 — Pure-core / impure-shell:** Mandatory
- **architect.md Item 8 — Idempotency as architectural commitment:** Mandatory
  - Internal users double-click too; admin-action idempotency still matters.
- **architect.md Item 9 — API versioning strategy committed Day 1:** Mandatory
  - Internal API consumers (other internal services) need versioning even more than external (you control them but rolling them all simultaneously is hard).
- **architect.md Item 10 — Backward-compatibility contract:** Mandatory
- **architect.md Item 11 — Bounded contexts mapped before code:** Mandatory
- **architect.md Item 12 — Sync vs async boundary:** Mandatory
- **architect.md Item 13 — Transactional outbox:** Mandatory
- **architect.md Item 14 — Vendor-agnostic adapter for object storage:** Mandatory
- **architect.md Item 15 — No shared database between bounded contexts:** Mandatory
- **architect.md Item 16 — API style decided per surface:** Mandatory
- **architect.md Item 17 — Read/write separation marker:** Mandatory
- **architect.md Item 18 — Caching at repository boundary:** Mandatory
- **architect.md Item 19 — Region-aware data model:** Mandatory
  - GDPR data residency still applies even when users are internal.
- **architect.md Item 20 — Domain error taxonomy:** Mandatory
- **architect.md Item 21 — Bulkhead pattern:** Mandatory
- **architect.md Item 22 — Circuit breaker on every outbound call:** Mandatory
- **architect.md Item 23 — Build-vs-buy: authentication is bought:** Mandatory
  - Internal SSO via Okta / Auth0 / Azure AD / Google Workspace; never homebrew.
- **architect.md Item 25 — Build-vs-buy: email/SMS/push behind a single `Notifier` port:** Mandatory
  - Internal notification (Slack / Teams / email) goes through the port.
- **architect.md Item 26 — Job queue contract:** Mandatory
- **architect.md Item 27 — Schema-defined contracts at every boundary:** Mandatory
- **architect.md Item 28 — ADR discipline:** Mandatory
  - Internal tools accumulate decisions even faster because they evolve to match business processes.
- **architect.md Item 29 — Configuration tier:** Mandatory
- **architect.md Item 39 — Kill-switch / runtime feature-flag commitment:** Mandatory
  - Internal tools used in production operations need kill switches too — "feature broke ops workflow" is a P1.
- **architect.md Item 32 — Multi-region active-active:** Conditional — typically does NOT fire (single region acceptable; 99% availability ≠ multi-region requirement)
- **architect.md Item 30 — Workflow / saga engine:** Conditional-trigger:long-running-multi-step (typically does not fire for simple internal tools; fires for approval workflows)
- **architect.md Item 36 — Service mesh:** F&D
- **architect.md Item 37 — Per-tenant database isolation:** F&D — typically does NOT fire
- **architect.md Item 24 — Build-vs-buy: payments:** Skip — internal tools rarely process payments.

### Backend (29 items active)

- **backend.md Item 1 — Idempotency-Key on every state-changing route:** Mandatory
- **backend.md Item 2 — Schema validation at boundary:** Mandatory
- **backend.md Item 3 — Per-call timeout:** Mandatory
- **backend.md Item 4 — Retries with capped exponential backoff and full jitter:** Mandatory
- **backend.md Item 5 — Cursor-based pagination:** Mandatory
- **backend.md Item 6 — Hard cap on page size and result-set size:** Mandatory
  - Internal tools often have "export everything" buttons; hard cap prevents OOM.
- **backend.md Item 7 — Filter, sort, projection allowlist:** Mandatory
- **backend.md Item 8 — Consistent response envelope:** Mandatory
- **backend.md Item 9 — RFC 9457 Problem Details:** Mandatory
- **backend.md Item 10 — Strict 4xx vs 5xx discipline:** Mandatory
- **backend.md Item 11 — Rate limiting at the API edge:** Mandatory
  - Less attack-driven, more accidental-DoS-defense (rogue script, runaway report).
- **backend.md Item 12 — Webhook receivers:** Mandatory (when relevant — e.g., GitHub webhooks for ops automation)
- **backend.md Item 13 — Inline-vs-async work threshold:** Mandatory
- **backend.md Item 14 — Optimistic locking with version columns:** Mandatory
- **backend.md Item 15 — URL-prefix versioning + Deprecation/Sunset headers:** Mandatory
- **backend.md Item 16 — Request-ID / Trace-ID propagation:** Mandatory
- **backend.md Item 17 — Graceful shutdown on SIGTERM:** Mandatory
- **backend.md Item 18 — Liveness vs readiness probes:** Mandatory
- **backend.md Item 19 — Per-vendor adapter:** Mandatory
- **backend.md Item 20 — Bulk operations:** Mandatory
- **backend.md Item 21 — N+1 prevention via DataLoader:** Mandatory
- **backend.md Item 22 — Pre-signed URL uploads:** Mandatory
- **backend.md Item 23 — Body size limits per route:** Mandatory
- **backend.md Item 24 — Request-deadline propagation:** Mandatory
- **backend.md Item 25 — Content-Type / Accept enforcement:** Mandatory
- **backend.md Item 26 — Retry budgets:** Mandatory
- **backend.md Item 27 — Slow-client / connection-level limits:** Mandatory
- **backend.md Item 38 — ReDoS protection:** Mandatory
- **backend.md Item 39 — Tenant-scoped cache keys:** Mandatory (when tenancy applies)
- **backend.md Item 28 — Circuit breaker on external dependencies:** Conditional-trigger:multiple-external-deps (often fires for internal tools that integrate with multiple vendor APIs)
- **backend.md Item 30 — Outbound webhook delivery system:** Conditional — typically does NOT fire for internal tools
- **backend.md Item 31 — Long-running async pattern (202 + status):** Conditional-trigger:expensive-operations (fires for report generation, bulk export)
- **backend.md Item 33 — Cache-Control + ETag for read-heavy idempotent endpoints:** Conditional — typically does NOT fire (internal users tolerate fresh data, no CDN)
- **backend.md Item 32 — Streaming responses:** Conditional — typically does NOT fire
- **backend.md Item 36 — Backpressure / load shedding:** F&D — typically does NOT fire
- **backend.md Item 37 — Per-tenant bulkhead:** F&D — typically does NOT fire
- **backend.md Item 40 — Read-after-write consistency token:** Conditional-trigger:read-replicas-in-use (typically does not fire for small internal tool)

### Database (33 items active)

- **database.md Items 1–33 (full Mandatory set):** Mandatory
  - All Postgres discipline applies. Internal tool ≠ unsafe data. Backup, audit columns, RLS, PITR, lock-timeout, XID-wraparound monitoring all still apply.
- **database.md Item C5 — Autovacuum tuning:** Conditional-trigger:per-table-bloat-persists (typically does not fire at small scale)
- **database.md Item C6 — pg_partman automation:** Conditional-trigger:partitioning-active (typically does not fire)
- **database.md Item C2 — Sharding:** Conditional — typically does NOT fire (small scale)
- **database.md Item C7 — Break-glass database access procedure:** Conditional-trigger:PII-or-compliance (often fires for internal tools handling customer data)
- **database.md Item C3 — Multi-region replicas:** Conditional — typically does NOT fire
- **database.md Item C4 — Logical replication for major-version upgrades:** Conditional — typically does NOT fire
- **database.md Item 20 — Read replicas:** Mandatory at small scale becomes optional. If single-shard saturates, add replica; otherwise, skip.

### Security (37 items active — internal != unsafe)

- **security.md Items 1–34 (full Mandatory set):** Mandatory
  - Note: Item 2 (OAuth 2.1 PKCE) is satisfied by your IdP (Okta/Auth0/Azure AD/Google Workspace) implementing it on your behalf — you consume an OIDC flow that is PKCE-protected, you don't homebrew it. Same effect.
- **security.md Item 5 — Server-side authorization on every protected request:** Mandatory
  - Internal users still need authorization checks. Frontend-route-guards are not authorization regardless of audience.
- **security.md Item 6 — Object-level authorization (BOLA / IDOR prevention):** Mandatory
  - Insider threat is a real threat model. `/api/users/123/payroll` must check whether caller is HR.
- **security.md Item 7 — Function-level authorization at the route layer:** Mandatory
- **security.md Item 8 — Multi-tenant isolation server-side:** Mandatory (when tenancy applies)
- **security.md Item 25 — Structured logging with PII/secret redaction:** Mandatory
  - Internal-tool logs go to centralized log aggregator; PII redaction still required.
- **security.md Item 27 — Append-only audit log for security events:** Mandatory
  - HIGHER-EMPHASIS for internal tools: insider abuse, accidental data exposure, mistaken bulk-update — audit log is your ONLY post-mortem source.
- **security.md Item 32 — Data classification at the schema level:** Mandatory
- **security.md Item 33 — Encryption at rest for sensitive data:** Mandatory
- **security.md Item 34 — MFA support:** Mandatory
  - Enforced via IdP (Okta/Azure AD); internal-tool side just trusts the IdP-asserted authentication-level claim.
- **security.md Item 19 — No secrets in repo:** Mandatory
- **security.md Item 20 — Secrets loaded from secret manager at runtime:** Mandatory
- **security.md Item 21 — Security headers:** Mandatory
- **security.md Item 22 — CORS allowlist:** Mandatory
- **security.md Item 23 — File upload validation:** Mandatory
- **security.md Item 24 — Image processing via library bindings:** Mandatory
- **security.md Item 26 — Error handling (generic 500 to client):** Mandatory
- **security.md Item 28 — API rate limiting per identity:** Mandatory
  - Per-internal-user; runaway script defense.
- **security.md Item 29 — Webhook signature verification:** Mandatory (when receiving webhooks)
- **security.md Item 30 — Dependency vulnerability scanning in CI with severity gate:** Mandatory
- **security.md Item 31 — Lockfile discipline:** Mandatory
- **security.md Item 47 — CSRF protection for cookie-authenticated endpoints:** Mandatory
- **security.md Item 48 — HTTP request smuggling, host-header, cache-key hardening:** Mandatory
- **security.md Item 50 — DMARC + SPF + DKIM:** Mandatory
  - Internal-system-generated email still needs SPF/DKIM/DMARC for deliverability.
- **security.md Item 52 — Test-data PII hygiene:** Mandatory
- **security.md Item 4 — Login rate limiting:** Mandatory (delegated to IdP, but verify IdP has it)
- **security.md Item 1 — Argon2id password hashing:** Mandatory ONLY if internal-tool stores own passwords; usually delegated to IdP — flag-and-defer in that case.
- **security.md Item 2 — OAuth 2.1 with PKCE:** Mandatory — but satisfied by IdP-side. Internal-tool acts as OIDC relying-party.
- **security.md Item 3 — Session cookie attributes:** Mandatory
- **security.md Item 9–18 (input validation, injection prevention, JWT, CSPRNG, password reset):** Mandatory
- **security.md Item 38 — WebAuthn / passkeys for high-value accounts:** Conditional-trigger:high-privilege-roles (often fires for internal admin tools — IdP-side enforcement)
- **security.md Item 40 — GDPR data export and deletion endpoints:** Conditional-trigger:EU-employee-data (often fires for internal HR tools)
- **security.md Item 41 — Cookie consent and pre-consent tracking blocking:** Conditional — typically does NOT fire for internal tools (no marketing cookies; employees not "data subjects" for analytics in the same way)
- **security.md Item 51 — Subresource Integrity:** Conditional-trigger:third-party-scripts-loaded
- **security.md Item 35 — NoSQL injection sanitization:** Conditional-trigger:document-store
- **security.md Item 36 — XML external-entity (XXE) hardening:** Conditional-trigger:XML-parsing (sometimes fires for internal tools that ingest vendor XML feeds)
- **security.md Item 37 — mTLS between internal services:** Conditional-trigger:zero-trust
- **security.md Item 39 — License scanning:** Conditional-trigger:proprietary-distribution (typically not for internal-only)
- **security.md Item 46 — HIBP compromised-password check:** Conditional-trigger:internal-tool-stores-own-passwords (typically delegated to IdP)
- **security.md Item 49 — Prompt injection / LLM input-output handling:** Conditional-trigger:LLM-on-user-path
- **security.md Item 42 — Third-party penetration test:** F&D — flips Mandatory before SOC 2 / handling customer data via internal tool
- **security.md Item 43 — Public bug-bounty program:** F&D — typically does NOT fire (no public attack surface)
- **security.md Item 44 — HSM-backed key custody:** F&D
- **security.md Item 45 — BYOK:** F&D

### DevOps (35 items active — multi-region, canary, status page, WAF often skipped)

- **devops.md Items 1–9 (CI/CD foundation):** Mandatory
- **devops.md Items 10–11 (image scan + signing):** Mandatory
- **devops.md Items 12–17 (runtime hardening + zero-downtime):** Mandatory
- **devops.md Item 18 — Tested rollback under 60 seconds:** Mandatory
- **devops.md Item 19 — Database migrations decoupled from app deploy:** Mandatory
- **devops.md Items 20–24 (env parity + IaC + secrets):** Mandatory
- **devops.md Item 25 — Automated, encrypted, off-region database backups:** Mandatory
  - Even internal tools — data loss is data loss.
- **devops.md Item 26 — Quarterly backup-restore drills:** Mandatory
- **devops.md Item 27 — Private subnets for compute:** Mandatory
  - Internal tool typically NOT exposed to public internet at all — VPN-fronted or private VPC ingress only.
- **devops.md Item 28 — TLS termination at edge with auto-renewal:** Mandatory
- **devops.md Item 29 — Domain registry-lock:** Mandatory
- **devops.md Item 31 — Dependency vulnerability scanning + automated update PRs:** Mandatory
- **devops.md Item 32 — SBOM:** Mandatory
- **devops.md Item 33 — 12-factor configuration:** Mandatory
- **devops.md Item 34 — Cost alerts + budget guardrails:** Mandatory
  - Even small tools can accidentally generate $10k bills (runaway analytics query).
- **devops.md Item 35 — Separate cloud accounts per environment:** Mandatory
- **devops.md Item 36 — VPC Flow Logs, CloudTrail:** Mandatory
- **devops.md Item 37 — No `:latest` tag in production:** Mandatory
- **devops.md Item 49 — Feature-flag rollout mechanics:** Mandatory
- **devops.md Item 50 — DSN / connection-string hygiene:** Mandatory
- **devops.md Item 51 — Pinned third-party GitHub Actions:** Mandatory
- **devops.md Item 52 — Domain registrar lock + auto-renewal + TLS auto-renewal monitoring:** Mandatory
- **devops.md Item 30 — WAF + provider-managed DDoS:** Conditional — typically does NOT fire for VPN-fronted internal tools (no public exposure to defend)
- **devops.md Item 38 — Pod anti-affinity / topology-spread:** Conditional — typically does NOT fire (single AZ acceptable for internal tools at 99% target)
- **devops.md Item 39 — Canary releases with automated rollback signal:** Conditional — typically does NOT fire (small user base, blast radius small, blue/green rollback sufficient)
- **devops.md Item 40 — Multi-region active-passive failover:** Conditional — typically does NOT fire (single region acceptable for 99% target)
- **devops.md Item 41 — Drift detection:** Conditional-trigger:multi-engineer-team (often fires)
- **devops.md Item 42 — Anonymized prod-shape staging data refresh:** Conditional-trigger:integration-bugs (sometimes fires for complex internal tools)
- **devops.md Item 43 — Off-cloud backup copy:** Conditional-trigger:single-cloud-blast-radius-concern (often skipped for internal tools — but flag if internal tool holds critical operational state)
- **devops.md Item 44 — Ephemeral preview environments per PR:** Conditional-trigger:design-review-friction
- **devops.md Item 45 — License scanning:** Conditional-trigger:proprietary-distribution (typically not for internal-only)
- **devops.md Item 53 — Out-of-band status page:** Conditional — typically does NOT fire (internal Slack alert sufficient; no external customer audience to communicate to)
- **devops.md Item 46 — Service mesh:** F&D
- **devops.md Item 47 — GitOps:** F&D
- **devops.md Item 48 — Progressive delivery platform:** F&D

### SRE (38 items active — relaxed targets)

- **sre.md Items 1–34 (Mandatory set):** Mandatory
  - All apply but at relaxed thresholds. SLO target may be 99% (not 99.9%); error budget is 1% (~7h/month) which is generous.
- **sre.md Item 47 — Region-staggered config and control-plane rollout:** Mandatory
- **sre.md Item 17 — Symptom-based alerts (user impact):** Mandatory
  - Even relaxed: pager goes off when ops users can't perform their work, not when CPU > 80%.
- **sre.md Item 22 — Incident command structure:** Mandatory
  - Even at small scale, ICS prevents chaos when ops-team-blocking incident hits during a customer escalation.
- **sre.md Item 24 — Blameless postmortem with action-item tracker:** Mandatory
- **sre.md Item 38 — Quarterly DR drill against actual backup restore:** Conditional — fires immediately if internal tool is mission-critical for ops
- **sre.md Item 39 — Cost anomaly alerts:** Conditional-trigger:cloud-spend-≥-$1k/mo (often fires)
- **sre.md Item 40 — Real-User Monitoring (RUM):** Conditional — typically does NOT fire (internal users tolerate slower frontends; no SEO concern)
- **sre.md Item 41 — Source maps uploaded:** Conditional-trigger:Sentry-or-equivalent
- **sre.md Item 42 — Quarterly capacity planning:** Conditional — typically does NOT fire (small predictable user base)
- **sre.md Item 35 — Deterministic log sampling:** Conditional — typically does NOT fire (low log volume)
- **sre.md Item 36 — Tail-based trace sampling:** Conditional — typically does NOT fire
- **sre.md Item 37 — Continuous synthetic load:** Conditional — typically does NOT fire
- **sre.md Item 46 — Observability stack independence:** Conditional — typically does NOT fire (less cascade risk)
- **sre.md Item 43 — Chaos engineering program:** F&D — typically does NOT fire
- **sre.md Item 44 — Pager rotation infrastructure beyond solo founder:** F&D — typically REPLACED by business-hours support; pager only if internal tool is mission-critical
- **sre.md Item 45 — Documented on-call compensation policy:** F&D — same trigger as 44

### QA (28 items active — backward-compat / load-test relaxed)

- **qa.md Items 1–28 (Mandatory set):** Mandatory
- **qa.md Item 40 — Test-data PII hygiene enforcement:** Mandatory
  - Internal tools often handle production data; PII hygiene in test fixtures still mandatory.
- **qa.md Item 27 — Accessibility assertions in component + E2E tests via axe-core:** Mandatory
  - Internal-tool a11y is required by ADA in many jurisdictions for employer-provided tools; baseline axe-core gate.
- **qa.md Item 30 — Backward-compatibility test for every public-API schema change:** Conditional-trigger:internal-API-with-multiple-consumers (often fires for shared internal services)
- **qa.md Item 32 — Load testing pre-launch + smoke load:** Conditional — typically RELAXED (smaller user base, lower load expectations); smoke-test for catastrophic regression sufficient
- **qa.md Item 33 — DAST baseline scan:** Conditional-trigger:internal-tool-handles-customer-data + compliance-program (often fires for internal tools touching customer data)
- **qa.md Item 34 — Consumer-driven contract tests:** Conditional-trigger:≥2-independently-deployed-services (sometimes fires)
- **qa.md Item 35 — Synthetic monitors:** Conditional — typically does NOT fire
- **qa.md Item 29 — Anonymization pipeline:** Conditional-trigger:prod-shape-data-needed (often fires)
- **qa.md Item 31 — Visual regression testing:** Conditional — typically does NOT fire (internal users don't care about pixel-level UI)
- **qa.md Item 36 — Keyboard navigation + screen-reader audit:** Conditional-trigger:WCAG-contracted-or-ADA-employer-obligation (often fires)
- **qa.md Item 37 — Mutation testing:** F&D
- **qa.md Item 38 — Chaos engineering (cross-reference):** F&D
- **qa.md Item 39 — Quarterly rollback drill (cross-reference):** F&D — flips Mandatory if internal tool is mission-critical for ops

## Conditional items NOT triggered for this profile

- **architect.md Item 31 — Sharding strategy:** Small scale; trigger doesn't fire.
- **architect.md Item 32 — Multi-region active-active:** 99% target acceptable on single region.
- **architect.md Item 33 — CQRS:** Read/write divergence rare at small scale.
- **architect.md Item 34 — GraphQL gateway:** Single internal frontend.
- **architect.md Item 35 — Event sourcing:** Audit trigger doesn't usually warrant.
- **backend.md Item 30 — Outbound webhook delivery system:** Internal consumers typically don't consume webhooks.
- **backend.md Item 32 — Streaming responses:** Rare for internal tools.
- **backend.md Item 33 — Cache-Control + ETag:** Internal users tolerate fresh data without CDN.
- **backend.md Item 36 — Backpressure / load shedding:** Small predictable load.
- **backend.md Item 37 — Per-tenant bulkhead:** Tenancy if any is simple.
- **backend.md Item 40 — Read-after-write consistency token:** No replicas at small scale.
- **security.md Item 41 — Cookie consent:** No marketing cookies on internal tools.
- **security.md Item 43 — Public bug-bounty:** No public attack surface.
- **security.md Item 44 — HSM-backed key custody:** Not regulated.
- **security.md Item 45 — BYOK:** Internal tool, no external customer to give keys to.
- **devops.md Item 30 — WAF + DDoS:** VPN-fronted internal tools have no public surface.
- **devops.md Item 38 — Pod anti-affinity / topology-spread:** Single AZ acceptable.
- **devops.md Item 39 — Canary releases:** Small user base; blue/green rollback sufficient.
- **devops.md Item 40 — Multi-region active-passive:** Single region acceptable.
- **devops.md Item 53 — Out-of-band status page:** Internal Slack notification sufficient.
- **sre.md Item 35–37, 40, 42, 46 — Sampling, RUM, synthetic load, capacity:** All optional at relaxed targets.
- **sre.md Item 44, 45 — Pager rotation, on-call comp:** Replaced by business-hours support unless mission-critical.
- **qa.md Item 31 — Visual regression:** Internal users don't care.
- **qa.md Item 32 — Load testing:** Relaxed to smoke-only.
- **qa.md Item 35 — Synthetic monitors:** Optional.

## Profile-specific emphasis

**"Internal" does not mean "unsafe".** The single biggest mistake LLM-generated internal tools make is treating internal == trusted. Insider threat is a real threat model: disgruntled-employee, mistaken-bulk-update, account-takeover-of-an-employee-by-external-attacker (which has happened in every major breach class for the past decade). Authorization (security Items 5+6+7), audit log (Item 27), encryption at rest (Item 33), MFA-via-IdP (Item 34), parameterized queries (Item 10) all still apply in full. The relaxations are operational, not security.

**Operational relaxations are explicit, not implicit.** Multi-region (architect 32, devops 40), canary releases (devops 39), status page (devops 53), WAF (devops 30), RUM (sre 40), continuous synthetic load (sre 37), pager rotation (sre 44+45) are operational items appropriate for 99.9%+ availability. At the 99% target acceptable for internal tools, they are over-engineering. Skipping them is the right call — but skipping them MUST be a deliberate decision documented in an ADR (architect Item 28), not an oversight.

**Audit log is your only post-mortem source.** Internal tools see human bulk-actions: "delete all rows where X", "update all customers in segment Y", "export all data for tenant Z". When something goes wrong, the audit log is your only path to "who did what when". security Item 27 (append-only audit log) is HIGHEST-EMPHASIS for this profile. Insider abuse, accidental bulk-mistake, regulatory request — all reduce to "show me the audit trail for user X between dates Y and Z".

**SSO via IdP satisfies most auth items by reference.** Items 1 (password hashing), 2 (OAuth 2.1 + PKCE), 4 (login rate limiting), 34 (MFA), 46 (HIBP) are all delegated to your IdP (Okta / Auth0 / Azure AD / Google Workspace). Internal-tool side just acts as an OIDC relying-party. This is correct — never homebrew auth for internal tools — but verify your IdP actually implements the items.

**Highest-leverage items for this profile:** security Item 6 (BOLA — insider threat), security Item 27 (audit log), database Item 21+22+33 (backup discipline + custody separation), security Item 8 + database Item 10 (RLS for departmental tenancy), security Item 28 (rate limiting per identity — runaway script defense).

## Skip / not-applicable items

- **architect.md Item 24 — Build-vs-buy: payments** — internal tools rarely process payments.
- **architect.md Item 35 — Event sourcing** — V2 complexity.
- **backend.md Item 30 — Outbound webhook delivery system** — internal consumers don't consume.
- **backend.md Item 32 — Streaming responses** — rare for internal tools.
- **security.md Item 41 — Cookie consent** — no marketing tracking on internal tools.
- **security.md Item 43 — Public bug-bounty** — no public attack surface.
- **security.md Item 44 — HSM-backed key custody** — not typically regulated.
- **security.md Item 45 — BYOK** — internal tool, no external customer.
- **devops.md Item 30 — WAF + DDoS** — VPN-fronted internal tools.
- **devops.md Item 39 — Canary releases** — small user base; blue/green sufficient.
- **devops.md Item 40 — Multi-region failover** — single region acceptable at 99%.
- **devops.md Item 53 — Out-of-band status page** — Slack notification sufficient for internal audience.
- **sre.md Item 40 — RUM** — internal users don't impact SEO/conversion.
- **sre.md Item 44+45 — Pager rotation + on-call comp** — replaced by business-hours support unless mission-critical.

<!-- PROFILE COMPLETE -->

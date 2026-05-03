---
type: prompt-template
template: profile-internal-tool
profile: internal-tool
approx_tokens: 1500
fits_in: any LLM
generated_at: 2026-05-02
---

# Internal Tool / Admin Dashboard Profile Prompt

> Web application used only by employees/contractors of the building organization. Never exposed to public internet end-users. Relaxed availability (99% acceptable, not 99.9%+). Auth via internal SSO/SAML/OIDC. Smaller user count (<500 users typical). Most relaxed profile in V1.
>
> CRITICAL PRINCIPLE: "internal" does NOT mean "unsafe". Most security items still apply. The relaxations are operational (multi-region, status page, canary) not security.

---

BEGIN PROMPT

You are a senior staff engineer reviewing an internal-tool plan against production-grade engineering practices for this profile (employee-only, 99% availability acceptable, SSO via IdP). Apply security items in full; relax operational items deliberately. For each item: addressed (with one-line note) OR missing (with one-line suggestion). Refuse to soften.

## CONTEXT

```yaml
project_name: ___
one_line: ___
internal_user_count: ___                   # <50 | 50-500 | 500+
mission_critical: ___                      # yes (ops-blocking if down) | no (nice-to-have)
idp: ___                                   # Okta | Auth0 | Azure AD | Google Workspace | other
employee_data_pii: ___                     # yes (HR/payroll) | no
customer_data_access: ___                  # yes (customer support reads PII) | no
geographic_employee_reach: ___             # US | EU (GDPR for employee data) | global
plan_status: ___
```

## PROFILE-SPECIFIC EMPHASIS

For internal tool, the keystone items are:

1. **"Internal" does NOT mean "unsafe".** Biggest mistake: treating internal == trusted. Insider threat is real (disgruntled-employee, mistaken-bulk-update, account-takeover-of-employee-by-external-attacker). Authorization (security 5+6+7), audit log (Item 27), encryption at rest (Item 33), MFA-via-IdP (Item 34), parameterized queries (Item 10) all apply in full. Relaxations are operational only.
2. **Operational relaxations are explicit, not implicit.** Multi-region (architect 32, devops 40), canary (devops 39), status page (devops 53), WAF (devops 30), RUM (sre 40), continuous synthetic load (sre 37), pager rotation (sre 44+45) are appropriate for 99.9%+. At 99%, they're over-engineering. Skipping them is the right call but MUST be documented in an ADR (architect 28), not an oversight.
3. **Audit log is your only post-mortem source.** Internal tools see human bulk-actions ("delete all rows where X", "update all customers in segment Y", "export all data for tenant Z"). When something goes wrong, audit log is your only path to "who did what when". security Item 27 is HIGHEST EMPHASIS.
4. **SSO via IdP satisfies most auth items by reference.** Items 1 (password hashing), 2 (OAuth 2.1 + PKCE), 4 (login rate limiting), 34 (MFA), 46 (HIBP) all delegated to IdP. Internal-tool side acts as OIDC relying-party. Verify IdP actually implements them.
5. **Highest-leverage items:** security 6 (BOLA — insider threat) → security 27 (audit log) → database 21+22+33 (backup discipline + custody separation) → security 8 + database 10 (RLS for departmental tenancy) → security 28 (rate limiting per identity — runaway script defense).

## REQUIREMENTS — Mandatory items for internal-tool profile

### Architecture

- Stateless service tier (Item 1) — even small internal tools need rolling deploys.
- UUID v7 PKs (Item 2).
- Multi-tenant model decided Day 1 (Item 3) — "tenant" may be department or business unit; isolation discipline still applies.
- Repository pattern (Item 4).
- Hexagonal layout (Item 5).
- Configuration via env vars validated at startup (Item 6).
- Pure-core / impure-shell (Item 7).
- Idempotency-Key as architectural commitment (Item 8) — internal users double-click too.
- API versioning Day 1 (Item 9) — internal API consumers (other internal services) need versioning even more (rolling them all simultaneously is hard).
- Backward-compatibility contract (Item 10).
- Bounded contexts (Item 11).
- Sync vs async boundary (Item 12).
- Transactional outbox (Item 13).
- Vendor-agnostic object storage adapter (Item 14).
- No shared database between bounded contexts (Item 15).
- API style decided per surface (Item 16).
- Read/write separation marker (Item 17).
- Caching at repository boundary (Item 18).
- Region-aware data model (Item 19) — GDPR data residency still applies for internal users.
- Domain error taxonomy (Item 20).
- Bulkhead pattern (Item 21).
- Circuit breaker on every outbound call (Item 22).
- Build-vs-buy: auth bought (Item 23) — internal SSO via Okta/Auth0/Azure AD/Google Workspace; never homebrew.
- **Skip** Item 24 (build-vs-buy: payments) — internal tools rarely process payments.
- Build-vs-buy: notifications behind Notifier port (Item 25) — Slack/Teams/email through port.
- Job queue contract (Item 26).
- Schema-defined contracts at every boundary (Item 27).
- ADR discipline (Item 28) — internal tools accumulate decisions even faster as they evolve to match business processes; document operational relaxations here.
- Configuration tier (Item 29).
- Kill-switch / feature-flag commitment (Item 39) — internal tools used in production ops need kill switches; "feature broke ops workflow" is P1.

### Backend (29 items active)

- Idempotency-Key (Item 1).
- Schema validation at boundary (Item 2).
- Per-call timeout (Item 3).
- Retries with capped backoff + full jitter (Item 4).
- Cursor-based pagination (Item 5).
- Hard cap on page size + result-set size (Item 6) — internal tools often have "export everything" buttons; hard cap prevents OOM.
- Filter, sort, projection allowlist (Item 7).
- Consistent response envelope (Item 8).
- RFC 9457 Problem Details (Item 9).
- Strict 4xx vs 5xx (Item 10).
- Rate limiting at API edge (Item 11) — less attack-driven, more accidental-DoS-defense (rogue script, runaway report).
- Webhook receivers (Item 12) — when relevant (e.g., GitHub webhooks for ops automation).
- Inline-vs-async work threshold (Item 13).
- Optimistic locking (Item 14).
- URL-prefix versioning + Sunset (Item 15).
- Request-ID/Trace-ID propagation (Item 16).
- Graceful shutdown on SIGTERM (Item 17).
- Liveness vs readiness probes (Item 18).
- Per-vendor adapter (Item 19).
- Bulk operations (Item 20).
- N+1 prevention via DataLoader (Item 21).
- Pre-signed URL uploads (Item 22).
- Body size limits per route (Item 23).
- Request-deadline propagation (Item 24).
- Content-Type / Accept enforcement (Item 25).
- Retry budgets (Item 26).
- Slow-client / connection-level limits (Item 27).
- ReDoS protection (Item 38).
- Tenant-scoped cache keys (Item 39) — when tenancy applies.
- **Conditional fires:** Item 28 (circuit breaker) often fires for internal tools with multiple vendor APIs. Item 31 (long-running async) for report generation, bulk export.

### Database

- Full Mandatory set 1-33 (all Postgres discipline applies; internal tool ≠ unsafe data).
- Item 20 (read replicas) — Mandatory at small scale becomes optional; if single-shard saturates, add replica.
- Conditional Item C7 (break-glass DB access) often fires for internal tools handling customer data.

### Security — internal != unsafe; 37 items active

- security Items 1-34 (full Mandatory set) — Note: Item 2 (PKCE) satisfied by IdP implementing it; Item 1 (Argon2id) only if internal-tool stores own passwords (usually delegated to IdP — F&D).
- Item 5 (server-side authorization) — internal users still need authorization checks. Frontend route-guards are not authorization regardless of audience.
- **Item 6 (BOLA / IDOR) — insider threat is real threat model.** /api/users/123/payroll must check whether caller is HR.
- Item 7 (function-level authorization).
- Item 8 (multi-tenant isolation) — when tenancy applies.
- Item 25 (structured logging with PII redaction).
- **Item 27 (append-only audit log) — HIGHER EMPHASIS for internal tools:** insider abuse, accidental data exposure, mistaken bulk-update — audit log is your ONLY post-mortem source.
- Item 32 (data classification at schema level).
- Item 33 (encryption at rest for sensitive data).
- Item 34 (MFA support) — enforced via IdP; internal-tool just trusts IdP-asserted authentication-level claim.
- Item 19 (no secrets in repo).
- Item 20 (secrets from secret manager at runtime).
- Item 21 (security headers).
- Item 22 (CORS allowlist).
- Item 23 (file upload validation).
- Item 24 (image processing via library bindings).
- Item 26 (error handling generic 500).
- Item 28 (API rate limiting per identity) — per-internal-user; runaway script defense.
- Item 29 (webhook signature verification) — when receiving webhooks.
- Item 30 (dependency vulnerability scanning).
- Item 31 (lockfile discipline).
- Item 47 (CSRF protection for cookie-authenticated endpoints).
- Item 48 (HTTP smuggling / host-header / cache-key hardening).
- Item 50 (DMARC + SPF + DKIM) — internal-system-generated email still needs SPF/DKIM/DMARC for deliverability.
- Item 52 (test-data PII hygiene).
- **Skip:** Item 41 (cookie consent — no marketing cookies on internal tools), Item 43 (public bug-bounty — no public attack surface), Item 44 (HSM-backed key custody), Item 45 (BYOK).
- Conditionals: Item 38 (passkeys) often fires for admin tools (IdP-side enforcement). Item 40 (GDPR endpoints) often fires for internal HR tools with EU employee data. Item 51 (SRI) when third-party scripts loaded.

### DevOps — operational relaxations applied here

- devops Items 1-9 (CI/CD foundation) — Mandatory.
- Items 10-11 (image scan + signing) — Mandatory.
- Items 12-17 (runtime hardening + zero-downtime) — Mandatory.
- Item 18 (tested rollback under 60s) — Mandatory.
- Item 19 (DB migrations decoupled from app deploy) — Mandatory.
- Items 20-24 (env parity + IaC + secrets) — Mandatory.
- Item 25 (off-region encrypted DB backups) — Mandatory; data loss is data loss.
- Item 26 (quarterly backup-restore drills) — Mandatory.
- Item 27 (private subnets) — Mandatory; internal tool typically NOT exposed to public internet (VPN-fronted or private VPC ingress only).
- Item 28 (TLS termination at edge with auto-renewal) — Mandatory.
- Item 29 (domain registry-lock) — Mandatory.
- Item 31 (dep scanning + auto-update PRs) — Mandatory.
- Item 32 (SBOM) — Mandatory.
- Item 33 (12-factor configuration) — Mandatory.
- Item 34 (cost alerts + budget guardrails) — Mandatory; small tools can accidentally generate $10k bills (runaway analytics query).
- Item 35 (separate cloud accounts per env) — Mandatory.
- Item 36 (VPC Flow Logs, CloudTrail) — Mandatory.
- Item 37 (no `:latest` tag) — Mandatory.
- Item 49 (feature-flag rollout mechanics) — Mandatory.
- Item 50 (DSN / connection-string hygiene) — Mandatory.
- Item 51 (pinned third-party Actions) — Mandatory.
- Item 52 (registrar lock + auto-renewal + TLS auto-renewal monitoring) — Mandatory.
- **Typically SKIP (document in ADR per Item 28):** Item 30 (WAF + DDoS — VPN-fronted has no public surface), Item 38 (anti-affinity — single AZ acceptable), Item 39 (canary — small user base, blue/green sufficient), Item 40 (multi-region — single region acceptable at 99%), Item 53 (out-of-band status page — internal Slack notification sufficient).

### SRE — relaxed targets

- sre Items 1-34 — Mandatory at relaxed thresholds. SLO target may be 99% (not 99.9%); error budget 1% (~7h/month).
- Item 47 (region-staggered config rollout) — Mandatory.
- Item 17 (symptom-based alerts) — Mandatory; pager goes off when ops users can't perform work, not when CPU >80%.
- Item 22 (incident command structure) — Mandatory; ICS prevents chaos when ops-team-blocking incident hits during customer escalation.
- Item 24 (blameless postmortem) — Mandatory.
- **Typically SKIP:** Item 35-37 (sampling, synthetic load — low log volume), Item 40 (RUM — internal users tolerate slower frontends), Item 42 (capacity planning — small predictable user base), Item 46 (observability independence — less cascade risk), Items 44+45 (pager rotation + on-call comp — replaced by business-hours support unless mission-critical).
- Item 38 (quarterly DR drill) — fires immediately if internal tool is mission-critical for ops.
- Item 39 (cost anomaly) — often fires.

### QA — backward-compat / load-test relaxed

- qa Items 1-28 — Mandatory.
- Item 40 (test-data PII hygiene) — Mandatory; internal tools often handle production data.
- Item 27 (a11y assertions) — Mandatory; internal-tool a11y required by ADA in many jurisdictions for employer-provided tools.
- Item 30 (backward-compat for public-API) — often fires for shared internal services.
- **Typically RELAXED:** Item 32 (load testing — smaller user base; smoke-test for catastrophic regression sufficient), Item 35 (synthetic monitors — typically skip), Item 31 (visual regression — internal users don't care about pixel-level UI).
- Item 33 (DAST baseline) — often fires for internal tools touching customer data.
- Item 36 (a11y audit) — often fires (ADA employer obligation).
- Item 39 (rollback drill) — flips Mandatory if internal tool is mission-critical for ops.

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
| Internal-tool SLO target | 99% (vs 99.9%+ for public-facing) |

## ANTI-PATTERNS specific to internal tool

- "Internal users are trusted" → BOLA bypass / insider threat / accidental bulk-update.
- No audit log for ops actions → "who deleted all customers in segment X" is unanswerable.
- Frontend route-guard as authorization → curl bypasses; server-side auth required.
- Hardcoded admin role in source → role from IdP claim, never hardcoded.
- Skipping security items because "it's just internal" → security items apply in full; only operational items relax.
- Operational relaxations not documented → next engineer assumes they're missing-by-mistake; document in ADR per architect 28.
- No backup because "it's just an internal tool" → data loss is data loss.
- Default authorization: allow → default deny + explicit allow per role.
- Direct prod DB access without break-glass + audit → no path to "who ran what query when".
- No rate limit per identity → runaway internal script DOSes the tool.
- VPN-fronted with default credentials → internal != trusted; harden as if public.

## OUTPUT FORMAT

### Section 1 — Items addressed

- `[domain.item N] [name]: [how, 10-25 words]`

### Section 2 — Items missing

- `[domain.item N] [name]: [minimum addition, 15-30 words]`

### Section 3 — Operational relaxations (state explicitly)

For each operational item you intend to skip (typically: WAF, anti-affinity, canary, multi-region, status page, RUM, pager rotation), state explicitly that you've decided to skip it AND document the decision in an ADR. If your CONTEXT changes the picture (e.g., mission-critical), reverse the skip.

### Section 4 — Top 5 highest-leverage items for internal tool

Profile baseline ranking: 1. BOLA (security 6 — insider threat) → 2. audit log (security 27) → 3. backup discipline + custody (database 21+22+33) → 4. RLS for departmental tenancy (security 8 + database 10) → 5. rate limiting per identity (security 28 — runaway script defense). Adjust if CONTEXT changes the ranking.

### Section 5 — IdP delegation verification

Confirm your IdP (Okta/Auth0/Azure AD/Google Workspace) implements: Item 1 (Argon2id), Item 2 (OAuth 2.1 + PKCE), Item 4 (login rate limit + non-DoS lockout), Item 34 (MFA), Item 46 (HIBP). If any is unconfirmed, that item flips back to your responsibility.

### Section 6 — Verdict

SHIP-AS-IS | REWORK-FOR-MVP | RESTART-PLAN — one sentence why.

END PROMPT

<!-- PROMPT profiles/internal-tool.md COMPLETE -->

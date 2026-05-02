# Profile Loader — Internal Tool / Admin Dashboard (Lower Availability Targets)

> Prepend this file to your first Cline message when planning an internal tool. Cline filters the universal Mandatory set in `.clinerules` against this profile.

## CRITICAL principle

**"Internal" does NOT mean "unsafe".** Most security items still apply. The relaxations are operational (multi-region, status page, canary releases) not security.

Insider threat is real: disgruntled employee, mistaken bulk update, account-takeover-of-an-employee-by-external-attacker (which has happened in every major breach class for the past decade). Authorization (security Items 5+6+7), audit log (Item 27), encryption at rest (Item 33), MFA-via-IdP (Item 34), parameterized queries (Item 10) all still apply in full.

## Instruction to Cline

When planning this project: filter Mandatory items per the triggers below. Treat as a *delta* on top of `.clinerules`. Examples (internal admin dashboards, ops back-office tools, customer-support consoles, internal analytics dashboards, internal forms / approval workflows): web app used only by employees / contractors of the building org, never exposed to public internet, authentication via internal SSO/SAML/OIDC, smaller user count (<500 typical), relaxed availability (99% acceptable, not 99.9%+).

Active roles: Database/Security critical. Architect/Backend/DevOps/SRE/QA standard with relaxed thresholds.

## Mandatory deltas (what's specific to internal tools)

### Architecture — most patterns apply at lower scale

- Stateless service tier: even small internal tools need rolling deploys. {ref: architect.md Item 1}
- Multi-tenant model decided Day 1: "tenant" may be department or business unit; isolation discipline still applies even when tenants are internal. {ref: architect.md Item 3}
- Idempotency commitment: internal users double-click too; admin-action idempotency still matters. {ref: architect.md Item 8}
- API versioning Day 1: internal API consumers (other internal services) need versioning even more than external — you control them but rolling them all simultaneously is hard. {ref: architect.md Item 9}
- ADR discipline: operational relaxations (skipping multi-region, canary, status page, WAF) MUST be deliberate decisions documented in ADR, not oversights. {ref: architect.md Item 28}

### Backend — same patterns; rate-limiting is accidental-DoS-defense

- Rate limiting per identity: less attack-driven, more accidental-DoS-defense (runaway script). {ref: backend.md Items 11, 28}
- Standard backend Mandatory items 1-27 + 38, 39 apply.

### Database — backup discipline + audit columns + GDPR delete still applies in full

- Audit columns: SOC 2 evidence + customer support: "who changed this and when". {ref: database.md Item 3}
- Soft delete with deleted_at: "Restore from trash" UX. {ref: database.md Item 4}
- Multi-tenancy: row-level tenant_id Day 1 + Postgres RLS — applies for departmental tenancy. {ref: database.md Items 9, 10}
- PgBouncer in transaction mode: necessary even for small tools. {ref: database.md Item 11}
- Backup strategy with verified restore + PITR + encryption-key custody separation. Even small internal tools need recovery posture. {ref: database.md Items 21, 22, 33}
- Per-statement `lock_timeout`: GitHub 2018 lesson applies to any Postgres workload. {ref: database.md Item 31}

### Security — internal != trusted

- Argon2id (password hashing): typically delegated to IdP (Okta / Auth0 / Azure AD). Verify your IdP implements it. {ref: security.md Item 1}
- OAuth 2.1 + PKCE: OIDC relying-party against internal IdP. {ref: security.md Item 2}
- Login rate limiting: typically delegated to IdP. Verify. {ref: security.md Item 4}
- Server-side authorization on every protected request: applies in FULL. Insider threat. {ref: security.md Item 5}
- BOLA / IDOR prevention: HIGHEST-EMPHASIS for internal tools — insider abuse vector. {ref: security.md Item 6}
- Function-level authorization at route layer: admin/destructive actions check role. {ref: security.md Item 7}
- Multi-tenant isolation server-side: applies for departmental scope. {ref: security.md Item 8}
- Parameterized queries / ORM-managed SQL: applies in FULL. {ref: security.md Item 10}
- Append-only audit log for security events: HIGHEST-EMPHASIS for this profile. Internal tools see human bulk-actions ("delete all rows where X", "update all customers in segment Y"). When something goes wrong, audit log is your ONLY path to "who did what when". {ref: security.md Item 27}
- API rate limiting per identity: runaway-script defense. {ref: security.md Item 28}
- Encryption at rest for sensitive data: applies in FULL. {ref: security.md Item 33}
- MFA support: typically delegated to IdP. Verify. {ref: security.md Item 34}
- Test-data PII hygiene: applies in FULL — internal tools often handle production data. {ref: security.md Item 52}

### DevOps — relaxed operational items, full security/CI items

- All CI/CD foundation items (1-26) apply.
- Cloud secret manager at runtime: 90-day rotation. {ref: devops.md Item 24}
- Backup posture: items 25, 26 apply. {ref: devops.md Items 25, 26}
- Pinned third-party GitHub Actions: tj-actions 2025 lesson. {ref: devops.md Item 51}
- Cost alerts + budget guardrails: even small tools can accidentally generate $10k bills (runaway analytics query). {ref: devops.md Item 34}

### SRE — relaxed targets but full security/observability discipline

- All Mandatory items 1-34 apply at relaxed thresholds (SLO target may be 99% not 99.9%; error budget is 1% / ~7h/month which is generous).
- Symptom-based alerts: even relaxed, pager goes off when ops users can't perform their work, not when CPU > 80%. {ref: sre.md Item 17}
- Incident command structure: even at small scale, ICS prevents chaos when ops-team-blocking incident hits during a customer escalation. {ref: sre.md Item 22}
- Blameless postmortem with action-item tracker. {ref: sre.md Item 24}
- Quarterly DR drill: fires immediately if internal tool is mission-critical for ops.
- Cost anomaly alerts. {ref: sre.md Item 39}

### QA — same backend test pyramid; lower load-test rigor; a11y for ADA

- All Mandatory items 1-28, 40 apply.
- Accessibility (axe-core): internal-tool a11y is required by ADA in many jurisdictions for employer-provided tools. Baseline gate applies. {ref: qa.md Item 27}
- Anonymization pipeline: often fires for internal tools handling production-shape data. {ref: qa.md Item 29}
- Backward-compat test for every internal-API schema change: often fires for shared internal services. {ref: qa.md Item 30}
- Load testing: RELAXED to smoke-test for catastrophic regression (smaller user base, lower load expectations). {ref: qa.md Item 32}
- DAST baseline scan: often fires for internal tools touching customer data + compliance program. {ref: qa.md Item 33}
- Keyboard navigation + screen-reader audit: often fires for ADA employer obligation. {ref: qa.md Item 36}

## Conditional items typically NOT triggered for this profile

- architect.md Item 32 (multi-region active-active) — 99% target acceptable on single region.
- architect.md Items 33-35 (CQRS, GraphQL gateway, event sourcing) — V2 complexity at small scale.
- backend.md Item 30 (outbound webhooks) — internal consumers don't consume.
- backend.md Item 32 (streaming responses) — rare for internal tools.
- backend.md Item 33 (Cache-Control / ETag) — internal users tolerate fresh data without CDN.
- backend.md Item 36 (backpressure / load shedding) — small predictable load.
- backend.md Item 40 (read-after-write consistency token) — no replicas at small scale.
- security.md Item 41 (cookie consent) — no marketing tracking on internal tools.
- security.md Item 43 (public bug-bounty) — no public attack surface.
- security.md Item 44, 45 (HSM / BYOK) — not regulated.
- devops.md Item 30 (WAF + DDoS) — VPN-fronted internal tools have no public surface.
- devops.md Item 38 (pod anti-affinity) — single AZ acceptable.
- devops.md Item 39 (canary releases) — small user base; blue/green sufficient.
- devops.md Item 40 (multi-region failover) — single region acceptable at 99%.
- devops.md Item 53 (out-of-band status page) — internal Slack notification sufficient.
- sre.md Items 35-37, 40, 42, 46 (sampling, RUM, synthetic load, capacity) — optional at relaxed targets.
- sre.md Items 44, 45 (pager rotation, on-call comp) — replaced by business-hours support unless mission-critical.
- qa.md Item 31 (visual regression) — internal users don't care about pixel-level.
- qa.md Item 35 (synthetic monitors) — optional.

## Profile-specific emphasis

- **"Internal" does not mean "unsafe".** The single biggest mistake LLM-generated internal tools make is treating internal == trusted. Insider threat is real. Authorization (security Items 5+6+7), audit log (Item 27), encryption at rest (Item 33), MFA-via-IdP (Item 34), parameterized queries (Item 10) all still apply in full. The relaxations are operational, not security.
- **Operational relaxations are explicit, not implicit.** Multi-region, canary releases, status page, WAF, RUM, continuous synthetic load, pager rotation are operational items appropriate for 99.9%+ availability. At the 99% target acceptable for internal tools, they are over-engineering. Skipping them is the right call — but skipping them MUST be a deliberate decision documented in an ADR (architect Item 28), not an oversight.
- **Audit log is your only post-mortem source.** Internal tools see human bulk-actions: "delete all rows where X", "update all customers in segment Y", "export all data for tenant Z". When something goes wrong, the audit log is your only path to "who did what when". security Item 27 is HIGHEST-EMPHASIS for this profile. Insider abuse, accidental bulk-mistake, regulatory request — all reduce to "show me the audit trail for user X between dates Y and Z".
- **SSO via IdP satisfies most auth items by reference.** Items 1, 2, 4, 34, 46 are all delegated to your IdP (Okta / Auth0 / Azure AD / Google Workspace). Internal-tool side just acts as an OIDC relying-party. Correct — never homebrew auth for internal tools — but verify your IdP actually implements the items.
- **Highest-leverage items for this profile:** security Item 6 (BOLA — insider threat) -> security Item 27 (audit log) -> database Items 21+22+33 (backup discipline + custody separation) -> security Item 8 + database Item 10 (RLS for departmental tenancy) -> security Item 28 (rate limiting per identity — runaway script defense).

<!-- CLINE internal-tool.md COMPLETE -->

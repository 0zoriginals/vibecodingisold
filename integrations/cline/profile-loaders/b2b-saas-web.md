# Profile Loader — B2B SaaS (Web, Multi-Tenant Postgres)

> Prepend this file to your first Cline message when planning a B2B SaaS project. Cline filters the universal Mandatory set in `.clinerules` against this profile (densest profile in V1 — almost every Mandatory item applies, most Conditionals trigger).

## Instruction to Cline

When planning this project: filter Mandatory items per the triggers below. Treat the Mandatory items in this file as a *delta* on top of `.clinerules` (most universal items still apply; this file marks which Conditionals fire and which items get HIGHER emphasis).

Examples (Linear, PostHog, Cal.com commercial tier, Vercel control plane, Notion, Retool): subscription web app sold to other businesses, shared-schema multi-tenant Postgres, paid users (10k-100k DAU), availability commitment in customer contracts, GDPR + likely SOC 2 in scope.

All seven roles are CRITICAL for this profile. No role gets dialed down.

## Mandatory deltas (what's specific to B2B SaaS)

### Architecture — keystone is multi-tenancy + idempotency Day 1

- Multi-tenant model (architect Item 3 + database Items 9+10 + security Item 8): KEYSTONE. Shared schema + tenant_id + Postgres RLS. RLS is canonical owner per conflict B1; application scoped helper as second layer. {ref: architect.md Item 3}
- Region-aware data model: every tenant row carries `region_id` Day 1 even on single region. GDPR residency conversation is 18 months out and you cannot add the column cleanly. {ref: architect.md Item 19}
- Idempotency-Key as architectural commitment (architect 8 + backend 1): billing webhooks, plan upgrades, integration syncs all retry-safe by contract. {ref: architect.md Item 8}
- Build-vs-buy: auth is bought (Auth0/Clerk/WorkOS), payments are bought (Stripe/Adyen/Braintree), notifier behind single port. {ref: architect.md Items 23, 24, 25}
- ADR discipline: SOC 2 evidence asks "why did you choose X" — ADR is the answer. {ref: architect.md Item 28}

### Backend — webhook receivers + per-tenant rate limits

- Webhook receivers (Stripe/Slack/Linear/GitHub all push events): HMAC + 300s timestamp tolerance + idempotent + fast 2xx. {ref: backend.md Item 12}
- Rate limiting per-tenant + per-identity: one customer's bug can't starve others. {ref: backend.md Items 11, 28}
- Outbound webhook delivery system (Slack/Linear/Webhook integrations are table stakes): signed deliveries with retries + DLQ. {ref: backend.md Item 30}
- Tenant-scoped cache keys: cross-tenant cache leak = P0 confidentiality bug. {ref: backend.md Item 39}
- Read-after-write consistency token (LSN-pinned): fires once read replicas are in use. {ref: backend.md Item 40}

### Database — RLS + PgBouncer + GDPR hard-delete pipeline

- Postgres RLS policies: canonical owner of tenant isolation per conflict B1. {ref: database.md Item 10}
- PgBouncer in transaction mode: Node + Postgres without it caps you below 200 connections / Postgres backend. {ref: database.md Item 11}
- Read replicas with lag-aware routing: mid-scale (10k-100k DAU) needs replica for reporting endpoints. {ref: database.md Item 20}
- GDPR hard-delete pipeline separate from soft delete: must traverse soft-deleted rows (Article 17). {ref: database.md Item 26}
- Native partitioning + BRIN indexes: audit-event tables, usage-event tables grow forever — partition Day 1. {ref: database.md Item 27}
- Break-glass DB access procedure: SOC 2 evidence — production DB access requires approval + audit trail. {ref: database.md Item C7}

### Security — auth/RBAC/BOLA + GDPR + SOC 2 hooks

- Login rate limiting per-IP and per-account: Snowflake 2024 / Twilio Authy 2024 lessons; #1 B2B attack vector. {ref: security.md Item 4}
- BOLA / IDOR: every protected route verifies object ownership (multi-tenant: `/api/workspaces/123` must check membership). {ref: security.md Item 6}
- Append-only audit log for security events: SOC 2 evidence + incident forensics. {ref: security.md Item 27}
- Webhook signature verification: HMAC-SHA-256, 300s timestamp tolerance, constant-time. Per conflict B9, canonical owner of webhook crypto. {ref: security.md Item 29}
- Data classification at schema level: PII / sensitive / public column tags. GDPR + SOC 2 evidence. {ref: security.md Item 32}
- MFA support + step-up for admin: Snowflake 2024 lesson. {ref: security.md Item 34}
- HIBP compromised-password check: Twilio Authy 2024 lesson; 2-3% of registrations use pre-pwned passwords. {ref: security.md Item 46}
- WebAuthn/passkeys for admin/owner roles: enterprise-tier table-stakes. {ref: security.md Item 38}
- GDPR data export + deletion endpoints: fires immediately. Article 15+17. {ref: security.md Item 40}
- Cookie consent + pre-consent tracking blocking: fires for any web frontend serving EU. {ref: security.md Item 41}
- CSRF protection for cookie-authenticated endpoints: SameSite is necessary but not sufficient. {ref: security.md Item 47}
- Third-party penetration test: F&D — flips Mandatory before SOC 2 audit or first enterprise contract. {ref: security.md Item 42}

### DevOps — rolling deploys + 60s rollback + multi-AZ + canary

- Pod anti-affinity / topology-spread: fires immediately for mid-scale B2B SaaS. {ref: devops.md Item 38}
- Canary releases with automated rollback signal: fires when DAU >= 10k or customer SLA exists. {ref: devops.md Item 39}
- Multi-region active-passive failover: triggers when 99.95%+ enterprise SLA contract is signed. RPO <=5min, RTO <=30min. {ref: devops.md Item 40}
- Drift detection (scheduled `terraform plan` against prod state): fires once >=2 engineers have prod access. {ref: devops.md Item 41}
- Anonymized prod-shape staging data refresh: fires when "works in staging, breaks in prod" cycles begin. {ref: devops.md Item 42}
- Off-cloud backup copy: fires for SOC 2 / enterprise contracts. Code Spaces 2014 lesson. {ref: devops.md Item 43}
- Ephemeral preview environments per PR: fires for >=3-engineer teams. {ref: devops.md Item 44}

### SRE — RUM + cost anomaly + DR drill + on-call rotation

- Real-User Monitoring for web frontends: p75 LCP / INP / CLS — Core Web Vitals. {ref: sre.md Item 40}
- Quarterly DR drill against actual backup restore: fires immediately for B2B SaaS with compliance program. GitLab 2017 lesson. {ref: sre.md Item 38}
- Cost anomaly alerts on cloud spend: fires immediately. {ref: sre.md Item 39}
- Pager rotation infrastructure beyond solo founder: F&D — flips immediately at >=2 on-call eligible engineers. {ref: sre.md Item 44}
- Documented on-call compensation policy: same trigger as 44. {ref: sre.md Item 45}
- Continuous synthetic load on low-traffic critical paths (admin actions, billing flows). {ref: sre.md Item 37}

### QA — backward-compat + load testing + DAST

- Backward-compat test for every public-API schema change: fires immediately for B2B SaaS (customer integrations need a deprecation policy). {ref: qa.md Item 30}
- Load testing pre-launch + smoke load on every release: k6 scenario + thresholds + perf-budgets.json. {ref: qa.md Item 32}
- DAST baseline scan against staging (OWASP ZAP) on every release candidate: fires for SOC 2 B2B SaaS. {ref: qa.md Item 33}
- Anonymization pipeline before any production data enters non-prod: HMAC-anonymizer + verify-no-PII. {ref: qa.md Item 29}
- Visual regression testing for brand-critical UI surfaces (design-led B2B SaaS). {ref: qa.md Item 31}
- Quarterly rollback drill: flips Mandatory immediately when SOC 2 or enterprise SLA contract is signed. {ref: qa.md Item 39}

## Conditional items NOT triggered for this profile

- security.md Item 35 (NoSQL injection) — default Postgres stack; trigger only if MongoDB added.
- security.md Item 49 (Prompt injection / LLM) — only if AI features on roadmap (use ai-wrapper profile).
- devops.md Item 45 (License scanning for proprietary distribution) — pure SaaS distribution.
- architect.md Items 33-35 (CQRS, GraphQL gateway, event sourcing) — V2 complexity for typical B2B SaaS.
- database.md Items C2, C3 (sharding, multi-region replicas) — mid-scale typically doesn't reach this.
- security.md Items 44, 45 (HSM-backed keys, BYOK) — only for FedRAMP / regulated-industry contracts.

## Profile-specific emphasis (read once, internalize)

- **Multi-tenancy is the keystone.** architect Item 3 -> database Items 9+10 -> security Item 8 chain is non-negotiable Day 1 and impossible to retrofit cleanly. RLS canonical, scoped helper as second layer. Tenant-scoped cache keys (backend Item 39) prevent the silent cross-tenant leak no test catches until a customer reports it. Region-aware data model (architect Item 19) carries `region_id` Day 1 even on a single region.
- **Compliance triggers cascade.** Once GDPR applies (almost always), database Item 26 (hard-delete), security Items 32 (data classification), 40 (export/delete), 41 (cookie consent), 50 (DMARC), 52 + qa 40 (test-data PII hygiene) all fire. Once SOC 2 enters the contract pipeline, security Item 42 (pen test), 27 (audit log), database C7 (break-glass), sre Item 38 (DR drill), qa Item 33 (DAST) all flip from optional to evidence-required. Cost of retrofitting compliance is 5-10x cost of building it in.
- **Rolling-deploy + rollback discipline > feature velocity.** devops Items 17+18+19 (rolling deploy + 60s rollback + decoupled migration) plus architect Item 39 + devops Item 49 (kill-switch + flags) plus qa Item 39 + sre Item 38 (rollback drill + DR drill) form the safety net that lets a small team ship daily without taking the product down weekly.
- **Highest-leverage items:** architect Item 3 (tenant-isolation decision) -> database Item 10 (RLS) -> backend Item 12 (webhook receivers) -> security Item 4 (login rate limiting) -> devops Item 24 (secret manager runtime delivery).

<!-- CLINE b2b-saas-web.md COMPLETE -->

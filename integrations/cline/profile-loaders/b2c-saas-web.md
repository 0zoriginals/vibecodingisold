# Profile Loader — B2C SaaS (Web, Many Users with Low ARPU)

> Prepend this file to your first Cline message when planning a consumer-facing web product. Cline filters the universal Mandatory set in `.clinerules` against this profile.

## Instruction to Cline

When planning this project: filter Mandatory items per the triggers below. Treat as a *delta* on top of `.clinerules` — universal items still apply; this file marks which Conditionals fire, which items get HIGHER emphasis, and which can be deferred.

Examples (Spotify, Duolingo, Strava consumer tier, Headspace, Notion free tier, Figma free tier, Substack readers): consumer-facing web app, large user base (100k-millions), low ARPU (free tier or $5-30/mo), single-tenant-per-account, marketing-site CDN concerns, **high abuse surface (signup spam, credential stuffing, scraping)**.

Active roles: Architect/Backend/Database/Security/DevOps/SRE all critical. QA is standard.

## Mandatory deltas (what's specific to B2C SaaS)

### Architecture — auto-scale + idempotency for double-tap mobile-web

- Stateless service tier: required for autoscaling against viral spikes. {ref: architect.md Item 1}
- UUID v7 PKs: auto-increment leaks user-count to anyone scraping the public API. {ref: architect.md Item 2}
- Idempotency commitment: "Pay" / "Subscribe" / "Cancel" actions are double-tap-prone in mobile-web. {ref: architect.md Item 8}
- Vendor-agnostic adapter for object storage: user-generated content uploads. {ref: architect.md Item 14}
- Caching at repository boundary: high read:write ratio on B2C; caching is the leverage point. {ref: architect.md Item 18}

### Backend — rate limiting per identity is the keystone defense

- Rate limiting at API edge per identity + per IP: the keystone defense against credential stuffing, comment spam, scraping. {ref: backend.md Items 11, 28}
- Slow-client / connection-level limits: Slowloris defense matters more on B2C (public exposure). {ref: backend.md Item 27}
- Cache-Control + ETag for read-heavy idempotent endpoints: triggers immediately for B2C (CDN-backed feed, profile pages). {ref: backend.md Item 33}
- Tenant-scoped cache keys (per-account scoping): cross-account leakage is still a P0. {ref: backend.md Item 39}
- ReDoS protection: B2C user input is adversarial by default. {ref: backend.md Item 38}

### Database — high write rate + GDPR + partitioning

- High-write-rate posture: PgBouncer + read replicas Day 1 (Item 11 + 20). {ref: database.md Items 11, 20}
- GDPR hard-delete pipeline separate from soft delete: Article 17. {ref: database.md Item 26}
- Native partitioning + BRIN for time-series: usage-event tables grow forever. {ref: database.md Item 27}
- pg_partman automation once partitioning is active. {ref: database.md Item C6}
- Hot-row avoidance via bucketed counters: per-user counters become hot rows fast. {ref: database.md Item 25}

### Security — pwned-password is the highest-leverage anti-fraud control

- HIBP compromised-password check on register/reset: HIGHEST-LEVERAGE anti-fraud control for B2C — 2-3% of consumer registrations use pre-compromised passwords. Snowflake 2024 / Twilio Authy 2024 lessons. {ref: security.md Item 46}
- Login rate limiting per-IP and per-account with non-DoS lockout. {ref: security.md Item 4}
- API rate limiting per identity: bot defense. {ref: security.md Item 28}
- File upload validation: avatar/photo uploads with magic-byte + size limit + isolated storage. {ref: security.md Item 23}
- Image processing via library bindings (sharp/libvips); never shell to ImageMagick. ImageTragick lesson. {ref: security.md Item 24}
- CSRF protection for cookie-authenticated endpoints: public-internet origin diversity is high; SameSite alone insufficient. {ref: security.md Item 47}
- HTTP request smuggling, host-header, cache-key hardening: CDN-fronted = cache-poisoning higher risk than B2B. {ref: security.md Item 48}
- DMARC + SPF + DKIM: transactional emails (verify, reset, receipt) need authentication for deliverability. {ref: security.md Item 50}
- Subresource Integrity: B2C frontends ship lots of third-party scripts. Polyfill.io 2024 lesson. {ref: security.md Item 51}
- WebAuthn/passkeys for high-value accounts: Apple/Google passkeys are increasingly default consumer expectation. {ref: security.md Item 38}
- GDPR data export + deletion endpoints: fires immediately for global B2C. {ref: security.md Item 40}
- Cookie consent + pre-consent tracking blocking: GDPR + ePrivacy; CNIL/Meta 2022 fines. {ref: security.md Item 41}

### DevOps — WAF + cost guardrails + multi-region

- WAF + provider-managed DDoS: B2C signup endpoints get attacked daily. {ref: devops.md Item 30}
- Cost alerts + budget guardrails: viral spike = $50k surprise bill if no guardrails. {ref: devops.md Item 34}
- Pod anti-affinity / topology-spread: fires immediately. {ref: devops.md Item 38}
- Canary releases with automated rollback signal: fires immediately for any growing B2C. {ref: devops.md Item 39}
- Multi-region active-passive failover: fires for global B2C product. {ref: devops.md Item 40}
- Tested rollback under 60 seconds: viral feature backfire = need fast rollback. {ref: devops.md Item 18}

### SRE — RUM + log/trace sampling + cost anomaly + on-call

- RUM (Real-User Monitoring) for web frontends: HIGHEST-EMPHASIS Conditional for B2C. p75 LCP / INP / CLS directly correlate with consumer retention and SEO ranking. {ref: sre.md Item 40}
- Source maps uploaded for symbolicated client errors. {ref: sre.md Item 41}
- Deterministic log sampling + tail-based trace sampling: fires immediately at high DAU (multi-thousand-dollar/month observability spend). {ref: sre.md Items 35, 36}
- Cost anomaly alerts on cloud spend: fires immediately. {ref: sre.md Item 39}
- Quarterly capacity planning: fires for high-DAU B2C with viral peaks. {ref: sre.md Item 42}
- Continuous synthetic load on low-traffic critical paths (password-reset, payment, refund). {ref: sre.md Item 37}
- Pager rotation infrastructure beyond solo founder: F&D — flips immediately for any B2C with paying users. {ref: sre.md Item 44}

### QA — visual regression + load testing + a11y

- Visual regression testing for brand-critical UI: HIGHER emphasis than B2B (design IS the product). {ref: qa.md Item 31}
- Load testing pre-launch + smoke load on every release: fires immediately. {ref: qa.md Item 32}
- DAST baseline scan: fires for B2C with GDPR scope. {ref: qa.md Item 33}
- Synthetic monitors: fires for password-reset / payment paths. {ref: qa.md Item 35}
- Anonymization pipeline: fires for B2C with diverse user data. {ref: qa.md Item 29}
- Accessibility (axe-core) in component + E2E tests: WCAG matters for both compliance and conversion. {ref: qa.md Item 27}

## Conditional items NOT triggered for this profile

- architect.md Items 33-35 (CQRS, GraphQL gateway, event sourcing) — typical B2C doesn't reach.
- backend.md Item 30 (outbound webhooks) — consumers don't consume webhooks unless creator/developer plan exists.
- backend.md Item 37 (per-tenant bulkhead) — per-account concurrency isolation unusual in B2C.
- security.md Item 35 (NoSQL injection) — Postgres default; trigger only with document store.
- security.md Item 37 (mTLS internal) — typically F&D for B2C.
- security.md Items 44, 45 (HSM-backed keys, BYOK) — typically don't fire for B2C.

## Profile-specific emphasis

- **Abuse surface dominates the threat model.** B2C faces public-internet attackers daily: credential stuffing (Item 4 + 46 — pwned-password is highest-leverage anti-fraud control), comment spam (Item 28 rate limiting), scraping (Item 11 + edge WAF), bot signups (Items 4 + 28 + WAF Item 30). Investing in security Items 4 + 28 + 46 + WAF + bot-defense returns 100x in reduced abuse handling cost compared to retrofit.
- **Frontend performance is a retention metric.** sre Item 40 (RUM) is Mandatory-by-trigger here. Source-map upload (Item 41), visual regression (qa Item 31), a11y (qa 27 + 36) all see higher emphasis than B2B because the product IS the frontend.
- **Cost variance is the operational risk.** Viral spike = $50k surprise bill if cost guardrails (devops Item 34 + sre Item 39) are missing. High DAU pushes log/trace volume into multi-thousand-dollar/month territory: sre Items 35+36 (sampling) trigger immediately. Cache + ETag + cursor pagination (backend 33+5+6) buy 3-10x more headroom per dollar than scaling compute.
- **Highest-leverage items:** security Item 46 (HIBP) -> security Item 4 (login rate limit) -> sre Item 40 (RUM) -> devops Item 30 (WAF/DDoS) -> devops Item 34 (cost guardrails).

<!-- CLINE b2c-saas-web.md COMPLETE -->

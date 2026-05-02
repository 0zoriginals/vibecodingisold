# Source Tier Index — vibecodingisold

> **Canonical classification of source quality.**
> Every item in every role file must cite ≥2 Tier-1 sources. Tier-2 may supplement but never replace.
> Tier-3 and below are forbidden.

---

## Tier 1 — Primary Operator Sources (always acceptable)

These are sources written by senior engineers who solved the problem in production at scale.

### Engineering organizations
- **AWS Builders Library** — `https://aws.amazon.com/builders-library/`
  - Primary patterns: Timeouts, retries, backoff, caching, distributed locks, queue design, health checks
- **Google SRE Book + SRE Workbook** — `https://sre.google/books/`
  - Primary patterns: SLOs, error budgets, incident response, observability, on-call
- **Stripe Engineering Blog** — `https://stripe.com/blog/engineering`
  - Primary patterns: API design, idempotency, payment systems, webhooks, observability
- **GitHub Engineering Blog** — `https://github.blog/category/engineering/`
  - Primary patterns: Git infrastructure, MySQL at scale, API rate limiting, DDoS, deploy systems
- **Discord Engineering Blog** — `https://discord.com/blog/engineering-and-infrastructure`
  - Primary patterns: Real-time messaging, Cassandra/ScyllaDB, Elixir patterns, voice/video infra
- **Cloudflare Blog** — `https://blog.cloudflare.com/`
  - Primary patterns: DDoS, edge computing, TLS, DNS, security incidents
- **Netflix TechBlog** — `https://netflixtechblog.com/`
  - Primary patterns: Chaos engineering, microservices, fault tolerance, A/B testing infra
- **Uber Engineering** — `https://www.uber.com/blog/engineering/`
  - Primary patterns: Geo systems, Cadence/Temporal, distributed systems
- **Airbnb Engineering** — `https://medium.com/airbnb-engineering`
  - Primary patterns: Search, payments, data infrastructure
- **Meta / Facebook Engineering** — `https://engineering.fb.com/`
  - Primary patterns: Caching, CDN, MySQL forks, mobile infrastructure
- **Shopify Engineering** — `https://shopify.engineering/`
  - Primary patterns: E-commerce scale, Rails, Black Friday infra, sharding
- **Notion Engineering** — `https://www.notion.so/blog/topic/tech`
  - Primary patterns: Postgres sharding, real-time collaboration, blocks model
- **Figma Engineering** — `https://www.figma.com/blog/engineering/`
  - Primary patterns: Multiplayer architecture, vector graphics, performance
- **Linear Engineering** — `https://linear.app/blog`
  - Primary patterns: Local-first sync, real-time data, performance
- **Spotify Engineering** — `https://engineering.atspotify.com/`
  - Primary patterns: Squad model, microservices, audio infra, data platforms

### Standards & specifications
- **OWASP Application Security Verification Standard (ASVS)** — current version 4.0+
  - `https://owasp.org/www-project-application-security-verification-standard/`
- **OWASP Mobile Application Security Verification Standard (MASVS)** — current
  - `https://mas.owasp.org/MASVS/`
- **OWASP API Security Top 10** — current version
  - `https://owasp.org/www-project-api-security/`
- **CIS Benchmarks** — for AWS, Azure, GCP, Kubernetes, Docker, Linux distros
  - `https://www.cisecurity.org/cis-benchmarks/`
- **NIST 800-53** (security controls), **NIST 800-63B** (digital identity)
- **RFC documents** (HTTP semantics, OAuth 2.1, JWT BCP, etc.)
- **PostgreSQL official documentation** — `https://www.postgresql.org/docs/`
- **CNCF Project documentation** for Kubernetes, Prometheus, Envoy, etcd

### Senior-engineer reference texts (chapter-citable)
- **Kleppmann "Designing Data-Intensive Applications"** (2017, with errata)
  - Cite as: "DDIA Ch. N, Section X"
- **Site Reliability Engineering** (Beyer et al., 2016) — citable chapters
- **The Site Reliability Workbook** (Beyer et al., 2018)
- **Database Internals** (Petrov, 2019) — for storage internals
- **The Twelve-Factor App** — `https://12factor.net/`

### Primary postmortems & incident retrospectives
- **AWS post-event summaries** — `https://aws.amazon.com/premiumsupport/technology/pes/`
- **Cloudflare incident reports** (in their blog, tagged Incident)
- **GitHub status incident reports** — historical archive
- **Stripe post-incident posts**
- **Roblox 73-hour outage post-mortem** (October 2021)
- **Knight Capital Group incident** (2012) — cited via SEC filings + academic analyses
- **GitLab database incident** (2017) — `https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/`

---

## Tier 2 — Supplementary (may add to Tier-1, not replace)

Useful for context, secondary citations, framing — but cannot stand alone as the primary citation for a Mandatory Item.

- **Martin Fowler's blog** — patterns vocabulary
- **Brandur Leclair's blog** (Postgres-focused) — `https://brandur.org/`
- **High Scalability** — aggregator of architecture postmortems — `http://highscalability.com/`
- **Microsoft Azure Architecture Center** — `https://learn.microsoft.com/en-us/azure/architecture/`
- **Google Cloud Architecture Framework** — `https://cloud.google.com/architecture/framework`
- **Apple Human Interface Guidelines** (for Mobile profile)
- **Google Play Quality Guidelines** (for Mobile profile)
- **Conference talks (recorded):** StrangeLoop, GOTO, InfoQ, KubeCon, P99 Conf
- **`github.com/donnemartin/system-design-primer`** — for vocabulary anchoring
- **OWASP Cheat Sheet Series** — quick references

---

## Tier 3 — Forbidden as primary, may inform

Background reading only. Never cite as primary source.

- Generic Medium articles
- Dev.to posts
- StackOverflow answers
- Reddit threads
- Twitter/X threads
- Personal blog posts without operational context
- Bootcamp / YouTube tutorials

---

## Tier 4 — Forbidden entirely

- AI-generated listicles ("10 best practices for ...")
- SEO-optimized content farms
- Vendor whitepapers without independent validation
- Marketing-driven "definitive guides" from observability/security vendors

---

## Citation format

When citing in an item's Sources field, use this exact format:

```
- AWS Builders Library: "Timeouts, retries, and backoff with jitter" — https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/ — Tier 1
- Stripe Engineering: "Designing robust APIs" — https://stripe.com/blog/idempotency — Tier 1
- DDIA Ch. 5 (Replication) — Tier 1
```

Required fields per citation:
- Source name
- Title (in quotes)
- URL (where applicable; book chapters omit URL)
- Tier classification

---

## Anti-hallucination protocol

Before citing any URL, the worker MUST:
1. Confirm the URL pattern is consistent with the source's known structure (e.g., AWS Builders Library URLs follow `aws.amazon.com/builders-library/<slug>/`)
2. Confirm the title quoted is plausible for the source (don't invent titles)
3. If unsure: prefer citing the source's parent index page rather than fabricating a specific article URL

Quality gate at Phase 2 will spot-check 5-10 URLs per worker output. Any halluzinated URL = entire output goes back for re-citation.

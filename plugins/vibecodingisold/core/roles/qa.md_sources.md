# Sources — QA / Test Engineer

> Flat list of every source cited in `qa.md`, with tier classification.
> Per `_shared/source-tier-index.md`: every Mandatory item cites ≥2 Tier-1 sources; no Tier-2/3/4 source stands alone as primary.

---

## Senior-engineer reference texts

- **Software Engineering at Google** (Winters, Manshreck, Wright; O'Reilly 2020)
  Cited chapters: Ch. 10 "Documentation", Ch. 11 "Testing Overview", Ch. 12 "Unit Testing", Ch. 13 "Test Doubles", Ch. 14 "Larger Testing".
  Tier 1.
- **Designing Data-Intensive Applications** (Kleppmann, 2017)
  Cited chapters: Ch. 4 "Encoding and Evolution", Ch. 7 "Transactions", Ch. 8 "The Trouble with Distributed Systems".
  Tier 1.
- **The Twelve-Factor App** — <https://12factor.net/>
  Specific factors cited: § X "Dev/prod parity", § XI "Logs", § XII "Admin processes".
  Tier 1.

## Google engineering

- **Google SRE Book** — <https://sre.google/sre-book/>
  Cited chapters: Ch. 6 "Monitoring Distributed Systems" — <https://sre.google/sre-book/monitoring-distributed-systems/> ;
  Ch. 16 "Tracking Outages" ;
  Ch. 17 "Testing for Reliability" — <https://sre.google/sre-book/testing-reliability/> ;
  Ch. 21 "Handling Overload" — <https://sre.google/sre-book/handling-overload/> ;
  Ch. 26 "Data Integrity" — <https://sre.google/sre-book/data-integrity/> ;
  Ch. 31 "Communication and Collaboration" ;
  Ch. 33 "Lessons Learned from Other Industries".
  Tier 1.
- **Google SRE Workbook** — <https://sre.google/workbook/>
  Cited chapters: Ch. 4 "Monitoring" — <https://sre.google/workbook/monitoring/> ;
  Ch. 5 "Reducing Toil" — <https://sre.google/workbook/eliminating-toil/> ;
  Ch. 16 + Ch. 17 "Managing Load" — <https://sre.google/workbook/managing-load/>.
  Tier 1.
- **Google Testing Blog** — <https://testing.googleblog.com/>
  Specific posts cited:
  - "Hermetic Servers" (Chaitali Narla, Diego Salas, 2012) — <https://testing.googleblog.com/2012/10/hermetic-servers.html>
  - "Testing on the Toilet: Don't Overuse Mocks" (Andrew Trenk, 2013) — <https://testing.googleblog.com/2013/05/testing-on-toilet-dont-overuse-mocks.html>
  - "Testing on the Toilet: Effective Testing / Test Behavior, Not Implementation" (Andrew Trenk, 2014) — <https://testing.googleblog.com/2014/04/testing-on-toilet-effective-testing.html>
  - "Testing on the Toilet: Fake Your Way to Better Tests" (Pavel Šavara, 2014) — <https://testing.googleblog.com/2014/05/testing-on-toilet-fake-your-way-to.html>
  - "Just Say No to More End-to-End Tests" (Mike Wacker, 2015) — <https://testing.googleblog.com/2015/04/just-say-no-to-more-end-to-end-tests.html>
  - "Flaky Tests at Google and How We Mitigate Them" (Atif Memon, John Micco, 2016) — <https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html>
  - "Where do our flaky tests come from?" (John Micco, 2017) — <https://testing.googleblog.com/2017/04/where-do-our-flaky-tests-come-from.html>
  - "Testing on the Toilet: Cleanly Create Test Data" (Ben Yu, 2018) — <https://testing.googleblog.com/2018/02/testing-on-toilet-cleanly-create-test.html>
  - "Code Health: Test Behavior, Not Implementation" (Andrew Trenk, 2018) — <https://testing.googleblog.com/2018/01/code-health-test-behavior-not.html>
  - "Code Coverage Best Practices" (Carlos Arguelles, Marko Ivanković, Adam Bender, 2020) — <https://testing.googleblog.com/2020/08/code-coverage-best-practices.html>
  - "Code Health: Too many comments on your code" (linked as part of the Code Health series; specific URL referenced) — <https://testing.googleblog.com/2017/06/code-health-too-many-comments-on-your.html>
  Tier 1.

## AWS

- **AWS Builders Library** — <https://aws.amazon.com/builders-library/>
  Specific articles cited:
  - "Going faster with continuous delivery" — <https://aws.amazon.com/builders-library/going-faster-with-continuous-delivery/>
  - "Reliability, constant work, and a good cup of coffee" — <https://aws.amazon.com/builders-library/reliability-and-constant-work/>
  - "Implementing health checks" — <https://aws.amazon.com/builders-library/implementing-health-checks/>
  - "Avoiding fallback in distributed systems" — <https://aws.amazon.com/builders-library/avoiding-fallback-in-distributed-systems/>
  - "Caching challenges and strategies" — <https://aws.amazon.com/builders-library/caching-challenges-and-strategies/>
  - "Making retries safe with idempotent APIs" — <https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-apis/>
  - "Ensuring rollback safety during deployments" — <https://aws.amazon.com/builders-library/ensuring-rollback-safety-during-deployments/>
  - "Workload isolation using shuffle-sharding" — <https://aws.amazon.com/builders-library/workload-isolation-using-shuffle-sharding/>
  Tier 1.

## Stripe

- **Stripe Engineering Blog** — <https://stripe.com/blog/engineering>
  - "Designing robust APIs / idempotency" — <https://stripe.com/blog/idempotency>
  Tier 1.
- **Stripe Documentation: API Versioning** — <https://stripe.com/docs/api/versioning>
  Tier 1.

## GitHub

- **GitHub Engineering Blog** — <https://github.blog/category/engineering/>
  Series referenced: "Improving GitHub secret scanning", "Move fast and fix things".
  Tier 1.
- **GitHub Documentation: REST API Versioning** — <https://docs.github.com/en/rest/overview/api-versions>
  Tier 1.

## Netflix

- **Netflix TechBlog** — <https://netflixtechblog.com/>
  - "The Netflix Simian Army" — <https://netflixtechblog.com/the-netflix-simian-army-16e57fbab116>
  - "Chaos Engineering — Upgraded" — <https://netflixtechblog.com/chaos-engineering-upgraded-878d341f15fa>
  Tier 1.
  Note: previously cited from Item 38 (chaos engineering); after 2026-05-02 Item 38 is a cross-reference to sre.md Items 43+47, where these citations are canonical. Retained here for historical reference and because Item 38's cross-ref stub still names them.

## OWASP

- **OWASP Top 10 2021** — <https://owasp.org/Top10/>
  - A03 Injection — <https://owasp.org/Top10/A03_2021-Injection/>
  - A05 Security Misconfiguration — <https://owasp.org/Top10/A05_2021-Security_Misconfiguration/>
  - A06 Vulnerable and Outdated Components — <https://owasp.org/Top10/A06_2021-Vulnerable_and_Outdated_Components/>
  Tier 1.
- **OWASP API Security Top 10 2023** — <https://owasp.org/API-Security/editions/2023/en/0xa9-improper-inventory-management/>
  - API09 Improper Inventory Management
  Tier 1.
- **OWASP Application Security Verification Standard (ASVS) 4.0.3** — <https://owasp.org/www-project-application-security-verification-standard/>
  Verification requirements cited: V2.10 (Service Authentication), V8.3 (Sensitive Private Data), V14.1 (Build), V14.2 (Dependency), V14.3 (Build).
  Tier 1.
- **OWASP Web Security Testing Guide (WSTG)** — <https://owasp.org/www-project-web-security-testing-guide/>
  Tier 1.
- **OWASP Cheat Sheet: SQL Injection Prevention** — <https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html>
  Tier 1.
- **OWASP ZAP Documentation** — <https://www.zaproxy.org/docs/>
  Tier 1.

## NIST

- **NIST SP 800-115 "Technical Guide to Information Security Testing and Assessment"** — <https://csrc.nist.gov/publications/detail/sp/800-115/final>
  Tier 1.
- **NIST SP 800-122 "Guide to Protecting the Confidentiality of PII"** — <https://csrc.nist.gov/publications/detail/sp/800-122/final>
  Tier 1.
- **NIST SP 800-188 "Trustworthy Email"** — <https://csrc.nist.gov/publications/detail/sp/800-188/final>
  Tier 1. Cited by Item 40 (test-data PII hygiene enforcement) as a reference for email-pattern handling discipline.
- **NIST SP 800-218 "Secure Software Development Framework"** — <https://csrc.nist.gov/publications/detail/sp/800-218/final>
  Tier 1.

## W3C

- **W3C Web Content Accessibility Guidelines (WCAG) 2.1** — <https://www.w3.org/TR/WCAG21/>
  Tier 1.
- **W3C WAI-ARIA Authoring Practices Guide** — <https://www.w3.org/WAI/ARIA/apg/>
  Tier 1.
- **W3C CSS Specifications** — <https://www.w3.org/Style/CSS/specs.en.html>
  Tier 1.

## RFC / IETF

- **RFC 8594 — The Sunset HTTP Header Field** — <https://www.rfc-editor.org/rfc/rfc8594>
  Tier 1.

## Database / standards

- **PostgreSQL Documentation** — <https://www.postgresql.org/docs/16/>
  Specific sections cited:
  - Server Setup and Operation — <https://www.postgresql.org/docs/16/runtime.html>
  - Concurrency Control (Ch. 13) — <https://www.postgresql.org/docs/16/mvcc.html>
  - Transaction Isolation — <https://www.postgresql.org/docs/16/transaction-iso.html>
  - INSERT ... ON CONFLICT — <https://www.postgresql.org/docs/16/sql-insert.html>
  - TRUNCATE — <https://www.postgresql.org/docs/16/sql-truncate.html>
  - Regression Tests — <https://www.postgresql.org/docs/16/regress.html>
  Tier 1.

## Standards / specifications (other)

- **OpenAPI Specification 3.1** — <https://spec.openapis.org/oas/v3.1.0>
  Tier 1.

## Other primary postmortems

- **GitLab Database Outage Postmortem (2017-01-31)** — <https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/>
  Tier 1.
- **Roblox 73-hour outage post-mortem (October 2021)** — <https://corp.roblox.com/newsroom/2022/01/roblox-return-to-service-10-28-10-31-2021>
  Tier 1.

## Regulatory references

- **GDPR Art. 4(5) (Definitions — Pseudonymisation)** — <https://gdpr-info.eu/art-4-gdpr/>
  Tier 1. Cited by Item 40 (test-data PII hygiene enforcement) as the legal definition of pseudonymisation.
- **GDPR Art. 32 (Security of Processing)** — <https://gdpr-info.eu/art-32-gdpr/>
  Tier 1.
- **PCI DSS v4.0** (Req. 6.4.3, Req. 11.3) — <https://www.pcisecuritystandards.org/>
  Tier 1.
- **ITI VPAT 2.4 (Voluntary Product Accessibility Template)** — <https://www.itic.org/policy/accessibility/vpat>
  Tier 1.

## Vendor / project-primary documentation

These are primary source docs from the project that built the named tool. Treated as Tier 1 for the technical specifics they document, consistent with the precedent set in `architect.md`, `backend.md`, `database.md`, and `security.md` (which cite Postgres, AWS, GitHub, MongoDB, Node.js, Redis, etc. vendor docs as Tier-1 for tool-specific behavior).

- **Microsoft Playwright Documentation** — <https://playwright.dev/docs/>
  Specific pages cited: best-practices, actionability/auto-waiting, page object models, test-snapshots.
  Tier 1.
- **Grafana k6 Documentation** — <https://grafana.com/docs/k6/latest/>
  Tier 1.
- **Stryker Mutator Documentation** — <https://stryker-mutator.io/docs/>
  Tier 1.
- **gitleaks Project Documentation** — <https://github.com/gitleaks/gitleaks>
  Tier 1.
- **Semgrep Documentation** — <https://semgrep.dev/docs/>
  Tier 1.
- **OSV-Scanner / OSV.dev (Google open-source vulnerability database)** — <https://osv.dev/>
  Tier 1.
- **Pact Documentation** — <https://docs.pact.io/>
  Tier 1.
- **axe-core Documentation (Deque)** — <https://github.com/dequelabs/axe-core>
  Tier 1.

## Citation summary

| Source category | Count of items citing | Notes |
|---|---|---|
| Software Engineering at Google | 16 | Ch. 11/12/13/14 are the principal references |
| Google SRE Book / Workbook | 9 | Testing Reliability, Handling Overload, Data Integrity, Monitoring |
| Google Testing Blog | 11 | Pyramid origin, mocks, flake, code health, coverage |
| AWS Builders Library | 7 | CD, retries, rollback, fallback, health |
| OWASP (Top 10 / API / ASVS / Cheat Sheets / WSTG / ZAP) | 8 | Security-test integration items |
| W3C (WCAG/WAI-ARIA/CSS) | 3 | a11y items |
| NIST (SP 800-115 / 800-122 / 800-188 / 800-218) | 4 | Security-test compliance items; 800-188 added with Item 40 |
| Postgres documentation | 5 | Concurrency, isolation, ON CONFLICT, TRUNCATE, regress |
| Microsoft Playwright docs | 4 | E2E items |
| The Twelve-Factor App | 3 | Dev/prod parity, logs, admin |
| DDIA | 4 | Encoding/evolution, transactions, distributed clocks |
| Stripe Engineering / Docs | 4 | API design, idempotency, versioning |
| GitHub Engineering / Docs | 3 | API versioning, secret scanning |
| Netflix TechBlog | 2 | Chaos engineering |
| Postmortems (GitLab 2017, Roblox 2021) | 3 | Real-world failure citations |
| Regulatory (GDPR Art. 4 + Art. 32, PCI DSS, VPAT) | 5 | Conditional items + Item 40 (test-data PII hygiene) cites Art. 4(5) |
| Vendor / project-primary tool docs | 8 | Item-specific tool references |

Every Mandatory item cites ≥2 Tier-1 sources from this list. No item relies on a Tier-2/3/4 source as primary citation.

## Anti-hallucination note

URL patterns used follow the project conventions documented in `_shared/source-tier-index.md`:

- AWS Builders Library: `aws.amazon.com/builders-library/<slug>/`
- Google SRE Book: `sre.google/sre-book/<slug>/` ; SRE Workbook: `sre.google/workbook/<slug>/`
- Google Testing Blog: `testing.googleblog.com/YYYY/MM/<slug>.html`
- Stripe blog: `stripe.com/blog/<slug>` ; Stripe docs: `stripe.com/docs/<path>`
- GitHub blog: `github.blog/category/engineering/` (parent) ; docs: `docs.github.com/<path>`
- OWASP Top 10: `owasp.org/Top10/A0X_2021-<Slug>/`
- OWASP API Top 10: `owasp.org/API-Security/editions/2023/en/0xa<X>-<slug>/`
- OWASP ASVS / WSTG / ZAP: parent index used (no fabricated section URLs)
- RFC: `www.rfc-editor.org/rfc/rfcNNNN`
- NIST: `csrc.nist.gov/publications/detail/sp/<doc>/final`
- Postgres docs: `www.postgresql.org/docs/16/<page>.html`
- W3C: `www.w3.org/TR/<spec>/` or `www.w3.org/WAI/<path>/`
- GDPR: `gdpr-info.eu/art-N-gdpr/`
- Vendor / project tools: each tool's documented canonical URL (playwright.dev, grafana.com/docs/k6, stryker-mutator.io, github.com/gitleaks, semgrep.dev, osv.dev, docs.pact.io, github.com/dequelabs/axe-core)

Where uncertainty existed about a deep-permalink URL, the parent index page was cited in preference to fabricating a specific article URL.

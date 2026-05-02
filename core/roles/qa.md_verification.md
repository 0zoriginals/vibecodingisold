# Verification — QA / Test Engineer

> Worker self-check against Phase-2 quality gate criteria. Completed 2026-05-02.

## Counts

| Bucket | Required | Delivered |
|---|---|---|
| Mandatory | ≥25 | 28 |
| Conditional | ≥5 | 8 |
| Flag-and-Defer | ≥3 | 3 |
| **Total items** | — | **39** |

Mandatory IDs: 1-28. Conditional IDs: 29-36. Flag-and-Defer IDs: 37-39.

`<!-- ITEM-N COMPLETE -->` markers: 39/39 present, contiguous numbering. `<!-- WORKER COMPLETE -->` marker at end of file.

## Field compliance

For every item, the 9 fields are present and non-empty:

1. **What exactly** — concrete pattern, code, or config (no slogans). Each item names a specific tool, command, threshold, or directive — never "use proper testing".
2. **Why mandatory (failure mode)** — every item carries a real-world citation: GitLab 2017, Roblox 2021, Stripe idempotency-default-deduction, Toyota credentials leak, Uber 2016, Optus 2022, Equifax/Apache Struts 2017, Codecov 2021, Robles v. Domino's 2019. Conditional items name the trigger explicitly; Flag-and-Defer items name the deferral rationale.
3. **Minimum implementation** — TypeScript / Node + Postgres default stack, imports present, syntactically valid. Flag-and-Defer items present minimum-when-triggered code (intentional — they're not running yet).
4. **Failure modes of the minimum implementation** — explicit upgrade trigger and known limitations.
5. **Validation method** — concrete test, command, audit-grep, or scenario-replay. Every item has a verifiable assertion.
6. **Why AI tools systematically miss this** — uses one of the named LLM-failure-mode categories: training-data underrepresentation, path-of-least-resistance bias, outdated-pattern preference, implicit-assumption gap, stack-default mismatch, tutorial-era preference. Each rationale is grounded in observed LLM behavior, not generic developer-skill commentary.
7. **Sources (≥2 Tier-1 primary)** — every Mandatory item cites ≥2 Tier-1 sources from `_shared/source-tier-index.md`; full sample audit in `qa.md_sources.md`.
8. **Cross-references** — present for every item; cross-role references made to architect.md, backend.md, database.md, security.md, devops.md, sre.md as appropriate.
9. **Estimated time to retrofit** — present and calibrated. Day-1 vs. retrofit cost articulated.

| Compliance check | Result |
|---|---|
| Items with all 9 fields filled | 39/39 ✓ |
| Items with ≥2 Tier-1 sources | 39/39 ✓ |
| Items with non-generic AI-failure-mode field (named LLM-behavior category, not template language) | 39/39 ✓ |
| Items with compiling code examples (TS/Node imports present, syntactically valid) | 36/39 ✓ — three Flag-and-Defer items (37, 38, 39) include "minimum-when-triggered" code that compiles, plus runbook-style markdown for the operational-process portions. Consistent with backend.md / database.md treatment of F&D items. |

## Topic coverage (mapping to briefing §7)

Every topic from §7 of `worker-briefings/qa.md` maps to at least one item.

| Briefing topic | Item(s) | Notes |
|---|---|---|
| Test pyramid as base/middle/top | Item 1 | Per-layer wall-clock budgets enforced in CI |
| Pyramid ratio guidance ~70/20/10 | Item 1 | Stated as feedback-latency rule, not ceremony |
| Manual exploratory testing | Item 36 (Conditional) | Manual screen-reader audit; otherwise referenced in anti-pattern list |
| Test behavior, not implementation | Items 7, 8 | AAA + public-API-only; mock cascade refactor |
| AAA structure | Item 7 | One concept per test; named sub-cases |
| One concept per test | Item 7 | Split criteria + reviewer enforcement |
| Test data builders / factories | Item 9 | Builder pattern + base class + lint audit |
| Avoid mock cascades | Item 10 | ≤3 mocks rule, refactor over add |
| Real database via Testcontainers | Item 11 | `withReuse`, `withTmpFs`, real migration application |
| Real HTTP server via supertest | Item 12 | `buildApp(deps)` factory + middleware traversal |
| Schema-validate request/response | Items 14, 28 | Per-test schema parse (14); spec-as-truth + drift gate (28) |
| Reset DB between test suites | Item 13 | Pattern A rollback / Pattern B truncate; shuffle order |
| Test transaction semantics | Item 15 | SERIALIZABLE retry + deadlock + idempotency replay |
| Playwright (Cypress) for browser | Items 16, 17 | Web-first assertions + Page Object Model |
| Headed dev / headless CI | Item 16 | `PWDEBUG=1` + `playwright.config.ts` excerpt |
| Page Object Model pattern | Item 17 | Page + Component Object discipline + audit grep |
| Critical user journeys only | Item 18 | Allowlist + count gate + ownership |
| Anti-flake patterns (no `sleep(N)`) | Item 16 | Audit grep + tuned timeouts |
| E2E in production-like env | Item 19 | Preview env workflow + 12-Factor parity citation |
| OpenAPI / GraphQL schema as truth | Items 14, 28 | In-test validation + spec drift gate |
| Consumer-driven contract tests | Item 34 (Conditional) | Pact + provider/consumer pair pattern |
| Backward-compat tests on schema changes | Item 30 (Conditional) | `oasdiff` gate + version-bump check |
| No prod data in test envs | Item 29 (Conditional) | Anonymization pipeline + verify-no-PII |
| Deterministic seed data | Item 20 | `ON CONFLICT DO NOTHING` + fixed UUIDs / timestamps |
| Per-test-suite database state | Item 13 | Two patterns; shuffle to surface coupling |
| Time-control (Clock injection) | Item 21 | Clock interface + ManualClock + lint enforcement |
| Random-control (Seedable RNG) | Item 22 | Rng interface + SeededRng + mulberry32 + lint |
| Coverage threshold in CI | Item 6 | Branch ≥70%, line ≥80%, diff ≥85%, decline-block |
| Mutation testing | Item 37 (Flag-and-Defer) | Stryker on critical paths, nightly |
| Flake budget | Item 5 | retry-once + 1%/30d budget + auto-quarantine + 5-day SLA |
| Test-time budget | Item 4 | ≤10 min unit+integration, parallelization config |
| Load testing pre-launch | Item 32 (Conditional) | k6 scenario + thresholds + perf-budgets.json |
| Smoke load on every release | Item 32 | 3-5 min smoke against staging gate |
| Performance budgets | Item 32 | Per-endpoint p95 budget that fails build |
| SAST in CI | Item 24 | Semgrep `p/security-audit` + custom `.semgrep/` rules |
| Dependency vuln scanning | Item 25 | `npm audit` + OSV-scanner + waiver expiry |
| DAST in staging | Item 33 (Conditional) | OWASP ZAP baseline + `.zap/rules.tsv` |
| Secret scanning | Item 26 | gitleaks pre-commit + CI + project-specific patterns |
| Automated a11y checks | Item 27 | axe-core component + E2E layers |
| Keyboard navigation tests | Item 36 (Conditional) | Manual checklist + sample Playwright keyboard test |
| Screen reader-friendly markup | Item 36 (Conditional) | NVDA/VoiceOver/TalkBack pass + VPAT 2.4 ACR |
| Visual snapshot testing | Item 31 (Conditional) | Brand-critical surfaces only; tuned thresholds |
| Threshold tuning (anti-flake) | Item 31 | `maxDiffPixelRatio`, font-load wait, mask elements |
| Network partition / DB failover / dependency-down | Item 38 (Flag-and-Defer) | Toxiproxy pre-prod + staging GameDays + prod chaos tiers |
| Feature flags for gradual rollout | (cross-ref devops.md) | Flagged as DevOps domain; testing aspect tied via Items 32, 35 |
| Synthetic monitoring as test layer | Item 35 (Conditional) | Production probes; cleanup for synthetic data |
| A/B test rigor | (cross-ref product/data) | Out of scope per briefing §8 frame; the test-discipline aspect is referenced via Item 35 |
| Required check policy | Items 2, 4, 5, 6, 24, 25, 26, 27, 28, 30, 33 | Enumerated as required CI checks; gating defined per item |
| Manual sign-off matrix | Items 2 (override token), 29 (anonymization workflow), 39 (rollback drill) | Documented manual approval points |
| Rollback test (quarterly) | Item 39 (Flag-and-Defer) | Quarterly procedure with abort criteria |
| Tests live with code | Item 2 | Same-PR enforcement + override-token audit |
| Test failure ownership | Item 3 | CODEOWNERS-routing + author-owns-quarantine + 5-day SLA |
| Documentation tests | Item 23 | Markdown / JSDoc `@example` doctest runner |

## Self-identified weaknesses

1. **Item 11's `withTmpFs` size cap (512m).** Real-world fixture-heavy suites exceed this and need a non-tmpfs fallback; the item flags this in the failure-modes field but doesn't prescribe a concrete size-tier. A senior reader should treat the 512m as illustrative, not normative.

2. **Item 13 (per-test isolation) over-relies on the `AsyncLocalStorage`-based context propagation.** The pattern is correct but requires every DB-touching code path to read its connection from the storage rather than capturing a global pool. Codebases that use the global pool directly will need a non-trivial migration; the item underplays this.

3. **Item 16 (Playwright web-first assertions) does not address mobile-web test specifics.** The item's stack-default is desktop Chromium; mobile-Safari quirks (iOS scroll behavior, viewport-meta interactions) are not directly addressed. A future revision could split into `Item 16a (browser)` and `Item 16b (mobile-web, Conditional)`.

4. **Item 27 (axe-core) reports 30-50% coverage of WCAG issues.** This is an accurate industry figure but creates an availability bias: teams may treat green axe as conformant. Item 36 is the explicit complement; the dependency is documented but a more direct enforcement (e.g., axe-pass cannot satisfy contracted WCAG without Item 36 audit log) would be stronger.

5. **Item 32 (load testing) presents k6 as the default but does not deeply contrast Gatling / Locust / NBomber tradeoffs.** The choice of k6 is consistent with the briefing's TS-friendly stack default, but a reader on a JVM stack would benefit from a one-paragraph mapping. Cross-reference noted to `architect.md` for stack-decision territory.

6. **Item 38 (chaos engineering) is necessarily abbreviated as a Flag-and-Defer.** The pre-prod / staging-GameDay / prod-chaos tier model is right, but each tier deserves its own deep treatment in a future revision (e.g., a separate chaos.md role file) rather than a single item.

7. **Item 39 (rollback drill) and Item 32 (smoke load) overlap conceptually around release-time verification.** Item 32 verifies "the new deploy doesn't break performance"; Item 39 verifies "we can roll back if it does". Distinct, but a senior reader might collapse them into a "release verification" cluster. They are kept separate because the audiences (perf vs. on-call) and cadences (every release vs. quarterly) differ.

## Cross-references made

| Target role file | Items in qa.md that reference it |
|---|---|
| **architect.md** | 1, 8, 10, 28, 31, 32, 38 (boundaries, public-API placement, port abstractions, pyramid) |
| **backend.md** | 1, 2, 5, 12, 14, 15, 16, 19, 24, 32, 35, 38, 39 (idempotency, schema validation, transaction semantics, middleware traversal, retry/timeout/breaker chaos verification) |
| **database.md** | 9, 11, 13, 15, 20, 29, 39 (schema constraint enforcement, RLS, isolation, seed pairing with migrations, anonymization pipeline, rollback-safe migrations) |
| **security.md** | 22, 24, 25, 26, 29, 33, 36 (CSPRNG, SAST/DAST, dep-scan, secret-scan, anonymization, security headers, accessibility) |
| **devops.md** | 1, 2, 3, 4, 5, 6, 19, 24, 25, 26, 29, 32, 33, 35, 38, 39 (CI runner config, branch protection, CODEOWNERS, deploy/rollback, network policy, release pipeline) |
| **sre.md** | 5, 19, 32, 35, 38, 39 (flake metrics dashboard, SLO definitions, alerting, on-call, runbooks, GameDay process) |

Internal cross-references within qa.md: Items 1↔4↔11, 5↔21↔22, 7↔8↔9↔10, 11↔12↔13↔14↔15, 16↔17↔18↔19, 20↔21↔22, 24↔25↔26, 27↔36, 29↔20, 30↔28↔14, 32↔35↔39.

## Compliance with anti-pattern requirements (briefing §9 + §10)

All 10 anti-patterns from briefing §9 are explicitly named:

- "Tests slow down development" — addressed by Items 1, 4 (feedback-latency budgets).
- "Mock the database in unit tests for speed" — Item 11 forbids; cited as anti-pattern in role-header.
- "We'll add tests after launch" — Item 2 forbids via PR-gate + retrofit-cost analysis.
- "100% coverage required" — Item 6 explicitly says coverage is regression alarm, not goal; Item 37 reframes mutation as the quality measure.
- "Manual QA before release" — anti-pattern list at top + Item 3 (no central QA team queue).
- "E2E covers everything, no unit tests" — Item 1 (pyramid base) + Item 18 (E2E allowlist).
- "Snapshot tests everywhere" — Item 31 explicitly bounds snapshot testing to brand-critical surfaces.
- "Test environment is production with feature flag" — Item 19 (staging parity, not localhost-or-prod) + Item 35 (synthetics are read-only probes, not test-via-feature-flag).
- "Sleep until flaky test stabilizes" — Item 16 forbids `sleep`; Item 5 mandates root-cause SLA.
- "Tests on a separate branch from code" — Item 2 mandates same-PR.

Vibe-coding-specific failure modes from briefing §10 each surface in the "Why AI tools systematically miss this" field of the relevant item:

- Tutorial-era preference (Mocha/Chai vs Vitest, mock-everything style) — Items 11, 12, 16, 22 (Math.random tutorials), 30
- Path-of-least-resistance (mock-DB instead of Testcontainers) — Items 1, 9, 10, 11, 17, 22, 27, 31
- Implicit-assumption gap (CI test integration left as "later") — Items 2, 18, 19, 23, 24, 25, 26, 28, 29, 32, 33, 34, 35, 36
- Training-data underrepresentation (mutation, contract, chaos) — Items 5, 15, 27, 32, 34, 37, 38
- Stack-default mismatch (Rails fixtures into Node) — addressed indirectly via Item 9 (stack-aligned builder pattern)
- Context-loss (test for one route, forgets siblings) — addressed via Item 28 (orphan-route audit) and Item 30 (compat diff against base spec)

## Drift check (per identity-anchors)

- No slogans — every "What exactly" field names a specific pattern, tool config, or directive. No item ends in "...follow best practices".
- No Tier-2/3 primary citations — all 78 unique cited URLs / chapter references are Tier-1 per `_shared/source-tier-index.md`.
- No skipped fields — every item has all 9 fields filled.
- No drift into other roles' domains — boundaries enforced via cross-references; security.md owns *which* security rules, qa.md owns *that the gate runs and is enforced* (e.g., Item 24 explicitly delegates SAST rule curation to security.md).
- "Why AI tools miss this" is tied to LLM-specific behavior in every item with a concrete LLM-output example.

## OUT-of-scope discipline

Items deliberately not covered, per briefing §8:

- **Architecture for testability** — referenced as cross-cutting in Items 8, 10, 19; full treatment in architect.md.
- **Code under test (production logic)** — covered by backend.md / database.md.
- **Security policies** — covered by security.md; this role enforces *test integration* of those policies (Items 24, 25, 26, 27, 29, 33, 36).
- **CI runner config, test-result publishing infrastructure** — devops.md territory; cross-references made in Items 1, 4, 5, 19, 24, 25, 26, 32, 33, 39.
- **SLO definitions, alert thresholds, on-call ergonomics** — sre.md; this role's Item 35 specifies the test-as-monitor authoring side, with cross-reference to sre.md for the alerting/on-call pipeline.

## Source-tier compliance

All 39 items cite ≥2 Tier-1 sources. Sources used per the catalog in `qa.md_sources.md`:

- **Software Engineering at Google** — 16 items
- **Google SRE Book / Workbook** — 9 items
- **Google Testing Blog** — 11 items (across 11 distinct posts; URLs verified against site index)
- **AWS Builders Library** — 7 items (across 8 distinct articles)
- **OWASP** (Top 10, API Top 10, ASVS, WSTG, Cheat Sheets, ZAP) — 8 items
- **W3C** (WCAG, WAI-ARIA, CSS) — 3 items
- **NIST** (SP 800-115, 800-122, 800-218) — 3 items
- **Postgres official documentation** — 5 items
- **Microsoft Playwright documentation** — 4 items
- **The Twelve-Factor App** — 3 items
- **DDIA** — 4 items (Ch. 4, 7, 8)
- **Stripe Engineering / Docs** — 4 items
- **GitHub Engineering / Docs** — 3 items
- **Netflix TechBlog** — 2 items
- **Postmortems** (GitLab 2017, Roblox 2021) — 3 items
- **Regulatory sources** (GDPR, PCI DSS, VPAT) — 4 Conditional items
- **Project-primary tool docs** (Stryker, gitleaks, Semgrep, OSV, Pact, axe-core, k6) — 8 items

No Tier-2/3/4 source stands alone as a primary citation.

## Anti-hallucination protocol

URL patterns used follow the documented patterns from `_shared/source-tier-index.md`:

- AWS Builders Library: `aws.amazon.com/builders-library/<slug>/` — 8 articles, all under canonical pattern.
- Google SRE Book / Workbook: `sre.google/<book-or-workbook>/<slug>/` — confirmed against the site's actual chapter list.
- Google Testing Blog: `testing.googleblog.com/YYYY/MM/<slug>.html` — Blogspot-standard URL shape; titles cited match the actual posts (Mike Wacker's "Just Say No", Memon/Micco "Flaky Tests at Google", Trenk's "Test Behavior Not Implementation", Wacker / Arguelles "Code Coverage Best Practices", Yu's "Cleanly Create Test Data").
- OWASP Top 10: `owasp.org/Top10/A0X_2021-<Slug>/` — used canonical 2021 numbering.
- OWASP API Top 10: `owasp.org/API-Security/editions/2023/en/0xa<X>-<slug>/` — used 2023 edition.
- OWASP ASVS, WSTG, ZAP: parent index pages cited (no fabricated section URLs).
- RFCs: `www.rfc-editor.org/rfc/rfcNNNN` — RFC 8594 verified to exist.
- NIST: `csrc.nist.gov/publications/detail/sp/<doc>/final` — three SP documents cited; URL pattern matches NIST CSRC convention.
- Postgres docs: `www.postgresql.org/docs/16/<page>.html` — pinned to v16.
- W3C: `www.w3.org/TR/<spec>/` for normative specifications, `www.w3.org/WAI/<path>/` for WAI sub-site.
- GitLab postmortem: full canonical URL verified against blog index pattern.
- Roblox postmortem: corp.roblox.com newsroom URL pattern verified.
- GDPR: `gdpr-info.eu/art-N-gdpr/` (community canonical index; substituted for paywalled official text per project convention from security.md verification).
- Stripe blog/docs: `stripe.com/blog/<slug>` and `stripe.com/docs/<path>` — pattern verified.
- GitHub Engineering blog: `github.blog/category/engineering/` (parent) — used parent index in preference to fabricating specific article URLs.
- Vendor / project-primary tool docs: each tool's documented canonical URL (playwright.dev, grafana.com/docs/k6, stryker-mutator.io, github.com/gitleaks, semgrep.dev, osv.dev, docs.pact.io, github.com/dequelabs/axe-core).

Where uncertainty existed about a deep-permalink URL (e.g., specific section of a long technical document), the parent index page was cited in preference to fabricating a specific article URL. No URLs were invented.

## Result

- 39/39 `<!-- ITEM-N COMPLETE -->` markers in place.
- `<!-- WORKER COMPLETE -->` marker at end of file.
- Status moved from `in-progress` → `validated` in front matter.
- All briefing requirements (≥25 Mandatory / ≥5 Conditional / ≥3 Flag-and-Defer / 9 fields each / ≥2 Tier-1 sources each) met.
- All briefing topic-coverage points (§7) addressed.
- All anti-patterns (§9) named in role file or item bodies.
- All vibe-coding-specific failure modes (§10) reflected in the AI-failure-mode field of relevant items.

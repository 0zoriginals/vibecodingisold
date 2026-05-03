<p align="center">
  <img src="assets/4-stage-pipeline.svg" alt="vibecodingisold sits between Stage 1 (Context Engineering) and Stage 3 (Planning) of the 4-stage AI-coding pipeline" width="900">
</p>

<h1 align="center">vibecodingisold</h1>

<p align="center">
  <strong>Pre-planning knowledge injection for AI-coded projects.</strong><br>
  314 senior-engineering items across 7 roles, filtered through 6 project profiles, distributed via 5 tool integrations.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="MIT License"></a>
  <a href="CODE_OF_CONDUCT.md"><img src="https://img.shields.io/badge/Code%20of%20Conduct-Contributor%20Covenant%202.1-purple.svg" alt="Code of Conduct"></a>
  <a href="SECURITY.md"><img src="https://img.shields.io/badge/Security-policy-red.svg" alt="Security Policy"></a>
  <a href="https://github.com/0zoriginals"><img src="https://img.shields.io/badge/maintained%20by-%400zoriginals-black.svg" alt="Maintained by @0zoriginals"></a>
  <a href="ROADMAP.md"><img src="https://img.shields.io/badge/version-1.0.0-green.svg" alt="V1.0.0"></a>
  <a href="core/PLAN-REQUIREMENTS.template.md"><img src="https://img.shields.io/badge/mandatory_items-314-blueviolet.svg" alt="314 items"></a>
</p>

<!-- TODO: hero gif — 15-25s screencap of `/vibecodingisold:init` producing a plan with idempotency, RLS, and audit-log items the user did not type. Place at `assets/hero.gif`. Storyboard in `assets/hero-gif-storyboard.md`. V1.x fix. -->

---

## Why this exists

Two years into the AI-coding era, the same scaffold ships to production over and over. Auto-increment integer primary keys. JWT in browser localStorage. `.env` files committed to the repo. No idempotency on payment endpoints. No `tenant_id` column ("we'll multi-tenant later"). No rate limit on `/login`. No structured logs, no PII redaction, no trace propagation. No staging environment, no IaC, no rollback plan. Mocked tests that pass while the real DB migration takes the database offline.

Each defect is forgivable in isolation. Stacked, they're a six-week rebuild that the founder will do under time pressure when a paying customer reports a double-charge or an auditor asks for the audit log.

The diagnosis: AI-coding tools generate code well. They do not generate **the right requirements**. Senior engineers don't catch these defects because they write better prompts; they catch them because they bring seven different roles' worth of mental checklists to the design conversation. AI tools don't have those checklists, and the user usually doesn't either. `vibecodingisold` is the layer that closes the gap — it front-loads the missing 314 items as planning context **before** code is written, so the AI's plan accounts for them from Day 1.

Three specific historical postmortems anchor the bet:

- **Knight Capital lost $440M in 45 minutes** because they shipped without a runtime kill switch. (Architect Item 39 — kill-switch / runtime feature-flag commitment.)
- **Cloudflare went down globally for 30 minutes** in 2019 because one regex had no resource limit. (Backend Item 38 — ReDoS / catastrophic-backtracking protection.)
- **GitLab almost lost everything in 2017** because all 5 backup mechanisms had silently failed. (Database Item 21 + DevOps Item 26 — verified-restore drill.)

Each of those is a single item in the canonical source. There are 311 more. We refuse to wait for the postmortem to learn what was missing.

---

## What's in the box

- **314 Mandatory / Conditional / Flag-and-Defer items** across 7 senior-engineering roles (architect, backend, database, security, devops, sre, qa)
- **6 project profiles** that filter the relevant subset (b2b-saas-web 264, b2c-saas-web 248, marketplace 246, ai-wrapper 230, mobile-app 220, internal-tool 184)
- **6 worked examples** — one per profile, all fictional products, all end-to-end (Step 1 — Step 7)
- **5 tool integrations** — Cursor, Claude Code Skill, Cline, Aider, plain prompt-templates
- **Claude Code plugin** with `/vibecodingisold:init`, `/vibecodingisold:audit`, `/vibecodingisold:profile` slash-commands
- **8 binding Numerical Contracts** (Idempotency-Key TTL, liveness timeout, terminationGracePeriodSeconds floor, webhook timestamp tolerance, vuln-scan severity gate, secret rotation cadence, RPO/RTO floors)
- **Methodology doc** explaining how the knowledge base was built (Brain-Worker-Hybrid pattern)
- **6 machine-checkable validators** that gate every change in CI

---

## Quick start (Claude Code plugin)

One marketplace add, one install, one command:

```
/plugin marketplace add 0zoriginals/vibecodingisold
/plugin install vibecodingisold@vibecodingisold
/vibecodingisold:init
```

That generates `PLAN-REQUIREMENTS.md` for your detected project profile in your project root. Feed it to your planning agent (`/gsd:plan-phase`, Cursor `/plan`, Cline, Aider, or any LLM chat).

Three commands available after install:

```
/vibecodingisold:init                          # auto-detect profile, write PLAN-REQUIREMENTS.md
/vibecodingisold:init --profile b2b-saas-web   # explicit profile
/vibecodingisold:audit                         # gap-report on existing plan (read-only)
/vibecodingisold:profile                       # diagnostic — resolve profile without writing
```

Verify install: `plugins/vibecodingisold/scripts/smoke-test.ps1` (Windows) or `plugins/vibecodingisold/scripts/smoke-test.sh` (POSIX).

### Alternative install paths

<details>
<summary><strong>Claude Code — Skill only (legacy, no plugin)</strong></summary>

If you don't want to install the plugin, the standalone skill still works:

```bash
ln -s /path/to/vibecodingisold/integrations/claude-code-skill ~/.claude/skills/vibecodingisold
```

See `integrations/claude-code-skill/README.md` for the manual install path.
</details>

<details>
<summary><strong>Cursor</strong></summary>

```bash
cp -r integrations/cursor/.cursor /path/to/your/project/
cp integrations/cursor/.cursorrules /path/to/your/project/
```

Cursor auto-applies the rules during plan and code mode. See `integrations/cursor/README.md` for the per-rule frontmatter conventions.
</details>

<details>
<summary><strong>Cline (VS Code)</strong></summary>

```bash
cp integrations/cline/.clinerules /path/to/your/project/
```

Or paste `integrations/cline/custom-instructions.md` into Cline's settings pane for cross-project defaults.
</details>

<details>
<summary><strong>Aider</strong></summary>

```bash
cp integrations/aider/CONVENTIONS.md /path/to/your/project/
```

Aider auto-loads `CONVENTIONS.md` from the project root on every session. No further config.
</details>

<details>
<summary><strong>Plain prompt (any LLM)</strong></summary>

Copy `integrations/prompt-templates/init-requirements-compact.md` (~5k tokens, fits anywhere) or `init-requirements-full.md` (full surface) into ChatGPT, Claude.ai, Gemini, Perplexity, or any chat UI as system context. Profile-filtered slices for each project type live in the same directory.
</details>

<details>
<summary><strong>Just Markdown</strong></summary>

Read `core/PLAN-REQUIREMENTS.template.md` directly. Fill in the Context Profile block at the top. Paste into your planning tool of choice. The 118 KB master template fits in any modern context window.
</details>

---

## Worked examples

| Profile | Example | Fictional product |
|---|---|---|
| `b2b-saas-web` | [HiringDesk](examples/b2b-saas-example.md) | Multi-tenant ATS for HR teams |
| `b2c-saas-web` | [PantryPal](examples/b2c-saas-web-example.md) | Consumer recipe organizer with pantry tracking |
| `marketplace` | [BoardSwap](examples/marketplace-example.md) | P2P board game rental marketplace, Stripe Connect with escrow |
| `ai-wrapper` | [CaseLens](examples/ai-wrapper-example.md) | Legal-brief summarization copilot, RAG over CourtListener |
| `mobile-app` | [ShelfTrack](examples/mobile-app-example.md) | B2C mobile inventory app, React Native, on-device LLM |
| `internal-tool` | [OpsConsole](examples/internal-tool-example.md) | Internal admin console, SOC 2 in scope |

Each example is end-to-end (Step 1 — Step 7). See [examples/README.md](examples/README.md) for the index, why-fictional rationale, and reading order.

---

## How items are structured

Every Mandatory item carries 9 fields. Excerpt from `core/roles/backend.md` Item 1:

```markdown
### Item 1 — Idempotency-Key header on every state-changing route

Category: Mandatory
Triggers when: always

1. What exactly:
Every POST/PUT/PATCH/DELETE route accepts an `Idempotency-Key:
<client-generated-uuid>` request header. The server persists, keyed on
`(tenant_id, key_hash, route_hash)`, the response status, response headers
(allow-listed), response body, and a SHA-256 of the request body. TTL: 24
hours minimum. On a second request with the same key:
- Same body hash → return the stored status + body verbatim, with header
  `Idempotent-Replay: true`.
- Different body hash → 409 Conflict + Problem Details
  `type=urn:problem:idempotency-conflict`.
- In-flight (entry exists, response empty) → 409 Conflict
  `type=urn:problem:idempotency-in-progress`.

2. Why mandatory (failure mode):
Network retries from mobile clients, browser-tab-double-clicks, queue
re-deliveries. Without an Idempotency-Key contract, the second delivery
charges the customer twice / creates a duplicate order / re-emits a
notification. Stripe shipped Idempotency-Key in 2014 specifically because
the failure mode is universal, not Stripe-specific.

[3-7: minimum implementation, validation, why AI tools miss this,
        triggers, anti-patterns]

8. Sources:
- Stripe Engineering: "Designing robust and predictable APIs with
  idempotency" (Brandur Leach, 2017) — primary
- IETF RFC 9457 §4 (Problem Details for HTTP APIs)

9. Cross-references:
- architect.md Item 8 (Idempotency as architectural commitment)
- security.md Item 29 (HMAC verification on inbound webhooks)
```

The 9-field structure is the load-bearing innovation. Items 2 (failure mode), 5 (why AI tools miss it), and 8 (sources) are the fields that don't exist in any single canonical reference (OWASP, 12-Factor, AWS Well-Architected) and that turn the item from "rule" into "context that changes the LLM's plan output."

---

## Honest about what V1 doesn't cover

V1 ships with named gaps rather than pretending to cover everything. V1.1 closes them based on dogfooding feedback. They are documented inline in the relevant profile files and worked examples — the honesty is the point.

- **4 marketplace gaps** flagged in `marketplace.md`: trust & safety / fraud, escrow state machine + payout splits, two-sided rating + reputation, search ranking + matching
- **5 ai-wrapper gaps** flagged in `ai-wrapper.md`: LLM cost monitoring per user/tenant, RAG indices security, output safety filters, evaluation harness, prompt-version registry
- **5 mobile-app gaps** flagged in `mobile-app.md`: push notifications, App Store / Play Store policy hooks, on-device storage encryption, deep links / Universal Links, certificate pinning + attestation
- **No UX-Designer role.** Conversion-rate optimization, accessibility-beyond-axe-baseline, design-system specs, information architecture — out of scope for V1
- **No Compliance-Officer role.** HIPAA + PCI-DSS data hooks are present; the formal audit-prep workflow (evidence collection, control mapping, vendor-management) is V2
- **ASVS 4.0.3 references in `core/roles/security.md`.** ASVS 5.0 was published May 2025; section numbers shifted in some chapters. Recalibration to v5.0 is V1.x — items remain valid as ASVS 4.0 anchors, only the section labels change
- **Empirical-validation pipeline is V2.** V1 is validated through dogfooding on the maintainer's own client-delivery work plus adversarial-review subagents inside the build session. Reference projects with measurable outcomes are V2

See [ROADMAP.md](ROADMAP.md) for the V1.x and V2 plan.

---

## Roadmap

See [ROADMAP.md](ROADMAP.md). High-level: V1.0 ship, V1.x close named gaps (14 named V1-gap-closures + ASVS 5.0 refresh), V2 add Mobile-Engineer / UI-Designer / Data-Engineer / AI-Engineer / Compliance / Cost-Engineering roles plus profile splits.

---

## Used by

Public release is fresh (2026-05-03). As real users adopt vibecodingisold and want to be listed, they get added here. If you're using it in production and want to be listed, [open a PR](CONTRIBUTING.md) adding your project to this section.

No fake "Trusted by Stripe / Vercel / Linear" logos. Honesty first — the rest of the repo is built on the same principle.

---

## Quality gates (CI)

Every PR gates on these validators. The gate is fast (<60s per job) and fails the PR loudly when something drifts:

- **`validate-items.py`** — every item parses cleanly into the 9-field universal template (or the documented Flag-and-Defer 8-field template-B), references one of the seven AI-failure-mode categories from `core/anti-patterns.md`, cites at least 2 Tier-1 sources from the source-tier index
- **`validate-numerical-contracts.py`** — the 8 binding numbers appear verbatim in every role file the canonical table in `core/_conflict-resolutions.md` says they must
- **`validate-cross-references.py`** — every `<role>.md Item N` reference in any role file or in `core/_cross-references.md` resolves to an actual item (no stale links after rename)
- **`validate-plugin-sync.py`** — the canonical `core/` and the vendored `plugins/vibecodingisold/core/` are byte-identical
- **`validate-plugin-fresh-install.sh`** — the plugin tree, copied into a fresh temp directory, runs its own smoke-test cleanly with 0 errors and 0 warnings (this is the CI-gated form on `ubuntu-latest`; a `.ps1` sibling is shipped for local Windows-developer parity but not yet wired into CI)
- **`smoke-test.sh`** + `.ps1` — POSIX + Windows in-place plugin verification (the `.sh` runs in CI; the `.ps1` is for local Windows verification)

Three workflows wire these into GitHub Actions: `quality-gates.yml`, `markdown-lint.yml`, `json-validate.yml`. Contributors can run the same validators locally before pushing — see [CONTRIBUTING.md](CONTRIBUTING.md). The schema `.github/schemas/item.schema.json` is the canonical Item shape for any tool that wants to consume `core/` programmatically.

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Quick path for adding items: read [.planning/MAINTAINER-GUIDE.md](.planning/MAINTAINER-GUIDE.md) and the [item template](.planning/worker-briefings/_shared/item-template.md). The bar is "≥2 Tier-1 primary sources" and "passes the 9-field structure." Pull requests must update `core/` (canonical source) and every affected `integrations/<tool>/` in the same PR — CI catches drift.

We want three kinds of contributions in priority order:

1. **Gap reports.** "I shipped using `vibecodingisold` and item X was missing — here's the postmortem of what broke." File as a GitHub issue with the `gap-report` label. These get prioritized over feature requests for at least the first month post-launch.
2. **Profile additions.** "I want a new profile (e.g., `iot-device`, `developer-tool-cli`, `chrome-extension`)" — open a discussion first; new profiles touch every integration.
3. **Item additions** with Tier-1 source pairs. PRs welcome.

---

## Code of conduct, security, support

- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) — Contributor Covenant 2.1
- [SECURITY.md](SECURITY.md) — vulnerability disclosure path
- [SUPPORT.md](SUPPORT.md) — community channels and best-effort response policy

---

## Methodology

The build process itself uses a **Brain-Worker Hybrid** orchestration pattern. Documented in [methodology/brain-worker-orchestration.md](methodology/brain-worker-orchestration.md) (962 lines).

The pattern, in one paragraph: one Opus session as **Brain** (plans, briefs, reviews, consolidates — never executes); seven `claude --dangerously-skip-permissions` Sonnet terminals as **Tiefe-Research-Worker** (one per role, parallel, self-contained prompts); **Adversarial-Review subagents** inside the Brain session (each worker output gets challenged by a different model perspective before acceptance); **Synthesis subagents** (final consolidation across roles, conflict resolution, profile-derivation); **Distribution subagents** (re-render canonical content into each tool's native config format). Total wall-clock for V1: 7 phases, ~25 hours.

The same pattern works for any large multi-phase content build (technical handbooks, compliance documentation, training material, knowledge bases). Read the doc.

---

## Acknowledgements

The 314 items consolidate work from many people. The most directly cited:

- **Marc Brooker, David R. MacIver, Becky Weiss, and the AWS Builders Library authors** — durability, distributed-systems, and SRE patterns
- **Betsy Beyer, Chris Jones, Jennifer Petoff, Niall Murphy, and the Google SRE Book / Workbook authors** — SLI/SLO/error-budget framing, multi-window burn-rate alerts
- **Brandur Leach (Stripe Engineering)** — Idempotency-Key, transactional outbox, webhook receiver patterns
- **Martin Kleppmann** — distributed locking critique (fencing tokens), data-systems framing from "Designing Data-Intensive Applications"
- **James Kettle, Albinowax, and the PortSwigger research team** — HTTP request smuggling, host-header attacks, web-cache-deception
- **The OWASP project** — ASVS, Top 10, Cheat Sheet Series, MASVS (citing 4.0; V1.x will fold in 5.0)
- **The SLSA / OpenSSF teams** — supply-chain integrity, provenance attestation, image-signing patterns
- **Adam Hodowany, Jeremy Edberg, and the postmortem-blogger community** — making real-world failure visible at the level of detail this project relies on
- **Tom Wilkie (RED metrics) and Brendan Gregg (USE metrics)** — observability framing
- **Adrian Cockcroft, Werner Vogels, and the Netflix / Amazon engineering blog corpus** — circuit breakers, bulkheads, anti-fragility patterns

We did not invent any of the underlying patterns. We organized them, paired them with Tier-1 citations, added the LLM-failure-mode field, filtered them by project profile, and distributed them as tool-specific integrations. If you contributed to a cited source and your name is missing, [open a PR](CONTRIBUTING.md).

---

## Project meta

- **Maintained by:** [@0zoriginals](https://github.com/0zoriginals) (Yusuf Can Öz) — solo maintainer, best-effort response, community PRs welcome
- **License:** [MIT](LICENSE)
- **Build methodology:** [Brain-Worker-Hybrid pattern](methodology/brain-worker-orchestration.md), 7 phases, ~25h wall-clock
- **Repo size:** ~7 MB, 314 items, 6 profiles, 50 integration files, 6 worked examples
- **Changelog:** [CHANGELOG.md](CHANGELOG.md)
- **CI:** every PR gates on item-template validation, numerical-contracts alignment, cross-reference resolution, plugin sync, smoke-test, fresh-install

<!-- LAUNCH README.md COMPLETE -->

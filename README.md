# vibecodingisold

> **The missing step between Context Engineering and AI Planning.**
> 314 senior-engineering Mandatory Items injected before any AI tool plans your build.

<!-- TODO: hero gif — 15-25s screencap of `/vibecodingisold init b2b-saas-web` producing a plan with idempotency, RLS, and audit-log items the user did not type. Place at `assets/hero.gif`. V1.1 fix. -->

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![V1](https://img.shields.io/badge/version-1.0.0-green.svg)](.planning/ROADMAP.md)
[![Items](https://img.shields.io/badge/mandatory_items-314-blueviolet.svg)](core/PLAN-REQUIREMENTS.template.md)
[![Roles](https://img.shields.io/badge/roles-7-orange.svg)](core/roles/)
[![Profiles](https://img.shields.io/badge/profiles-6-yellow.svg)](core/profiles/)

---

## Why this exists

Two years into the AI-coding era, the same scaffold ships to production over and over. Auto-increment integer primary keys. JWT in browser localStorage. `.env` files committed to the repo. No idempotency on payment endpoints. No `tenant_id` column ("we'll multi-tenant later"). No rate limit on `/login`. No structured logs, no PII redaction, no trace propagation. No staging environment, no IaC, no rollback plan. Mocked tests that pass while the real DB migration takes the database offline.

Each defect is forgivable in isolation. Stacked, they're a six-week rebuild that the founder will do under time pressure when a paying customer reports a double-charge or an auditor asks for the audit log.

The diagnosis: AI-coding tools generate code well. They do not generate **the right requirements**. Senior engineers don't catch these defects because they write better prompts; they catch them because they bring seven different roles' worth of mental checklists to the design conversation. AI tools don't have those checklists, and the user usually doesn't either.

`vibecodingisold` is the layer that closes the gap. Three specific historical postmortems anchor the bet:

- **Knight Capital lost $440M in 45 minutes** because they shipped without a runtime kill switch. (Architect Item 39 — kill-switch / runtime feature-flag commitment.)
- **Cloudflare went down globally for 30 minutes** in 2019 because one regex had no resource limit. (Backend Item 38 — ReDoS / catastrophic-backtracking protection.)
- **GitLab almost lost everything in 2017** because all 5 backup mechanisms had silently failed. (Database Item 21 + DevOps Item 26 — verified-restore drill.)

Each of those is a single item in the canonical source. There are 311 more.

We refuse to wait for the postmortem to learn what was missing.

---

## What this is (and what it is not)

| **It IS** | **It IS NOT** |
|---|---|
| A pre-planning knowledge injection layer | A coding agent |
| Stage 2 of a 4-stage pipeline | A planning tool (we feed planning tools, we don't replace them) |
| 314 Mandatory items across 7 senior-engineering roles | A linter / static analyzer (we work *before* code is written) |
| 6 project profiles, 184–264 items per project | A code-review tool |
| Tool-agnostic — works with Cursor, Claude Code, Cline, Aider, ChatGPT, plain Markdown | A "rules pack" with single-file opinions |
| MIT-licensed, free forever | A waitlist or pre-launch-product placeholder |

---

## The 4-stage pipeline

```
┌──────────────────┐   ┌──────────────────┐   ┌──────────────────┐   ┌──────────────────┐
│  1. CONTEXT      │ → │  2. vibecoding-  │ → │  3. PLANNING     │ → │  4. EXECUTION    │
│  ENGINEERING     │   │     isold        │   │                  │   │                  │
│                  │   │                  │   │                  │   │                  │
│  WHAT to build?  │   │  WHAT MUST be    │   │  HOW to build?   │   │  Build it.       │
│  For whom?       │   │  in the plan?    │   │  (Phases, Tasks, │   │                  │
│  Which stack?    │   │  (Senior team    │   │   Architecture)  │   │                  │
│  Which scale?    │   │   requirements)  │   │                  │   │                  │
└──────────────────┘   └──────────────────┘   └──────────────────┘   └──────────────────┘
   PRD / Vision Doc   →   PLAN-REQUIREMENTS   →   Tech Plan          →   Code
   User Stories           .md (universal)         (any AI tool)
   Tech Stack             + Cursor Rules
   Constraints            + Claude Code Skill
                          + Cline Rules
                          + Aider Conventions
                          + Plain Prompt Template
```

We sit between *context* (what you're building) and *plan* (how it gets built) and ensure your plan covers what a senior team would have demanded. We don't replace your planning tool. We feed it.

---

## Quick start

Pick the integration that matches the tool you're already using. All of them deliver the same canonical content from `core/`.

### Cursor

```bash
cp -r integrations/cursor/.cursor /path/to/your/project/
cp integrations/cursor/.cursorrules /path/to/your/project/
```

Cursor auto-applies the rules during plan and code mode. See `integrations/cursor/README.md` for the per-rule frontmatter conventions.

### Claude Code

```bash
ln -s /path/to/vibecodingisold/integrations/claude-code-skill ~/.claude/skills/vibecodingisold
```

Then in any Claude Code session:

```
/vibecodingisold init b2b-saas-web      # load profile-filtered items
/vibecodingisold role security          # load one role on demand
/vibecodingisold audit                  # gap-check an existing plan/codebase
```

See `integrations/claude-code-skill/README.md` for command reference.

### Cline (VS Code)

```bash
cp integrations/cline/.clinerules /path/to/your/project/
```

Or paste `integrations/cline/custom-instructions.md` into Cline's settings pane for cross-project defaults.

### Aider

```bash
cp integrations/aider/CONVENTIONS.md /path/to/your/project/
```

Aider auto-loads `CONVENTIONS.md` from the project root on every session. No further config.

### Plain prompt (any LLM)

Copy `integrations/prompt-templates/init-requirements.md` into ChatGPT, Claude.ai, Gemini, Perplexity, or any chat UI as system context. Profile-filtered slices for each project type live in the same directory.

### Just Markdown

Read `core/PLAN-REQUIREMENTS.template.md` directly. Fill in the Context Profile block at the top. Paste into your planning tool of choice. The 64KB master template fits in any modern context window.

---

## What's inside

| Surface | Count | Where |
|---|---|---|
| Mandatory items | 314 | `core/roles/*.md` + `core/PLAN-REQUIREMENTS.template.md` |
| Senior-engineering roles | 7 | `core/roles/{architect,backend,database,security,devops,sre,qa}.md` |
| Project profiles | 6 | `core/profiles/{b2b-saas-web,b2c-saas-web,mobile-app,ai-wrapper,marketplace,internal-tool}.md` |
| Tool integrations | 5 | `integrations/{cursor,claude-code-skill,cline,aider,prompt-templates}/` |
| Tier-1 primary citations | ~970 | Distributed across role files; ≥2 per item |
| Cross-cutting anti-patterns | 58 | `core/anti-patterns.md` |
| Worked examples | 2 | `examples/{b2b-saas-example,mobile-app-example}.md` |
| Methodology | 1 | `~/.claude/methodology/brain-worker-orchestration.md` (link in repo) |

Items are filtered by project profile to a relevant subset:

| Profile | Active items | Notes |
|---|---|---|
| B2B SaaS Web | 264 | Densest — multi-tenancy + GDPR + SOC2 cascade triggers most items |
| Marketplace | ~250 | Multi-sided complexity adds payments, dispute, identity items |
| B2C SaaS Web | ~240 | Lighter compliance, scale concerns dominate |
| AI Wrapper | ~210 | LLM-on-user-path triggers prompt-injection, cost-budget, etc. |
| Internal Tool | ~200 | Auth + audit-log heavy, scale and SLO discipline lighter |
| Mobile App | ~184 | Backend half applies; 5 mobile-specific gaps flagged for V2 |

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
Scope is per-tenant (never global; collisions across tenants would leak
data). Keys are opaque strings — never derive the response from them.

2. Why mandatory (failure mode):
Network retries from mobile clients, browser-tab-double-clicks, queue
re-deliveries. Without an Idempotency-Key contract, the second delivery
charges the customer twice / creates a duplicate order / re-emits a
notification. Stripe shipped Idempotency-Key in 2014 specifically because
the failure mode is universal, not Stripe-specific.

3. Minimum implementation:
[~50 lines of TypeScript Express middleware showing key validation,
tenant-scoped storage, body-hash comparison, conflict response, in-flight
detection, and TTL handling.]

4. Validation:
Integration test: send the same POST twice with the same key → second
response carries `Idempotent-Replay: true` header and identical body.
Integration test: send the same key with a different body → 409 with
`urn:problem:idempotency-conflict` type.

5. Why AI tools miss this:
Underrepresentation in training data (RFC headers like Idempotency-Key are
rare in tutorials) + path-of-least-resistance bias (the middleware is
~50 lines, the no-op alternative is zero lines). LLMs default to "just
retry the call" without the contract.

6. Triggers (when this item activates):
Always. Mandatory for every project type that exposes a state-changing API.

7. Anti-patterns:
- Storing the key but not the body hash (wrong: same key + different body
  is a programming error, must 409 not silently replay).
- Storing globally instead of per-tenant (wrong: tenant A and tenant B can
  collide on a UUID; tenant A reads tenant B's response body).
- TTL <24h (wrong: mobile clients retry over hours of background time).

8. Sources:
- Stripe Engineering: "Designing robust and predictable APIs with
  idempotency" (Brandur Leach, 2017) — primary
- IETF RFC 9457 §4 (Problem Details for HTTP APIs, error response shape)
- IETF draft-ietf-httpapi-idempotency-key-header-06

9. Cross-references:
- architect.md Item 8 (Idempotency as architectural commitment)
- security.md Item 29 (HMAC verification on inbound webhooks — the
  webhook-receiver flavor of the same pattern)
```

The 9-field structure is the load-bearing innovation. Items 2 (failure mode), 5 (why AI tools miss it), and 8 (sources) are the fields that don't exist in any single canonical reference (OWASP, 12-Factor, AWS Well-Architected) and that turn the item from "rule" into "context that changes the LLM's plan output."

---

## Worked examples

Two end-to-end demos showing what a plan generated with `vibecodingisold` looks like vs. without:

- **`examples/b2b-saas-example.md`** — fictional HR-tech B2B SaaS "HiringDesk" (the dense case, ~264 items active, ~95% V1 fit). Shows the Context Profile fill, the 11-phase plan that Claude Code produced, and the ~110-item delta vs. a vanilla "build me a SaaS" prompt.
- **`examples/mobile-app-example.md`** — fictional B2C mobile inventory app "ShelfTrack" (the partial case, ~184 items active, ~85% V1 fit, 5 mobile-specific gaps named honestly).

Read the B2B SaaS example first if you want the full demo. Read the mobile example after to see how V1 handles the cases where it doesn't yet have a dedicated role.

---

## Known V1 gaps (we're transparent)

V1 is shipping with named gaps rather than pretending to cover everything. V2 will close them.

- **No Mobile-Engineer role.** The `mobile-app` profile flags 5 gaps inline (push notification security, App Store / Play Store policy hooks, on-device storage security, deep-links / Universal Links, certificate pinning + attestation). The mobile example walks them in detail.
- **No ML-Engineer role for AI products.** The `ai-wrapper` profile triggers the LLM input/output handling item (security 49) and the prompt-injection defense pattern, but does not cover model evaluation harnesses, fine-tuning pipelines, RAG-architecture-specific items, or token-cost SRE patterns beyond the basic budget alarm. Plan for ~5 gaps to be filled manually.
- **No UX-Designer role.** Conversion-rate optimization, accessibility-beyond-axe-baseline, design-system specs, information architecture — all out of scope for V1. The QA role's accessibility item (Item 27) is a baseline; serious WCAG conformance (Item 36) triggers as Conditional but isn't paired with design-side guidance.
- **No Compliance-Officer role.** HIPAA + PCI-DSS hooks are present in the security role (data classification, encryption-at-rest, key custody), but the formal audit-prep workflow (evidence collection, control mapping, vendor-management programs) is V2.
- **ASVS 4.0 references throughout `core/roles/security.md`.** ASVS 5.0 has been the recommended version for some time; the section-number drift is real. V1.x will fold in 5.0 — risk-managed deferral, not denial.
- **Empirical-validation pipeline is V2.** V1 is validated through dogfooding on Yusuf's own client-delivery work (Orion). Reference projects with measurable outcomes are V2.
- **Senior-engineer pre-launch reviews are V2.** V1 used adversarial-review subagents inside the Brain session (good signal-to-noise but not equivalent to a named senior eng signing off).

We list V2 plans named, but launched honestly.

---

## License

MIT — see `LICENSE`. Use freely. Fork freely. If you find gaps, contribute them back.

---

## Contributing

We want three kinds of contributions in priority order:

1. **Gap reports.** "I shipped a SaaS using `vibecodingisold` and item X was missing — here's the postmortem of what broke." File as a GitHub issue with the `gap-report` label. These get prioritized over feature requests for at least the first month post-launch.
2. **Profile additions.** "I want a new profile (e.g., `iot-device`, `developer-tool-cli`, `chrome-extension`)" — open a discussion first; new profiles touch every integration.
3. **Item additions** with Tier-1 source pairs. PRs welcome; the bar is "≥2 Tier-1 primary sources" and "passes the 9-field structure."

Pull requests must update `core/` (canonical source) and every affected `integrations/<tool>/` in the same PR. CI does not yet enforce this — reviewers do.

---

## Methodology

The build process itself uses a **Brain-Worker Hybrid** orchestration pattern. Documented in `~/.claude/methodology/brain-worker-orchestration.md` (or `C:\Users\SYusu\Desktop\brain-worker-orchestration.md` on the build machine; an OSS-friendly copy lives in the repo's `methodology/` directory if present).

The pattern, in one paragraph: one Opus session as **Brain** (plans, briefs, reviews, consolidates — never executes); seven `claude --dangerously-skip-permissions` Sonnet terminals as **Tiefe-Research-Worker** (one per role, parallel, self-contained prompts); **Adversarial-Review subagents** inside the Brain session (each worker output gets challenged by a different model perspective before acceptance); **Synthesis subagents** (final consolidation across roles, conflict resolution, profile-derivation); **Distribution subagents** (re-render canonical content into each tool's native config format). Total wall-clock time for V1: roughly 3 weeks of Brain-time plus ~80 worker-terminal-hours running in parallel.

The same pattern works for any large multi-phase content build (technical handbooks, compliance documentation, training material, knowledge bases). Read the doc.

---

## Acknowledgements

The 314 items consolidate work from many people. The most directly-cited:

- **Marc Brooker, David R. MacIver, Becky Weiss, and the AWS Builders Library authors** — durability, distributed-systems, and SRE patterns.
- **Betsy Beyer, Chris Jones, Jennifer Petoff, Niall Murphy, and the Google SRE Book / Workbook authors** — SLI/SLO/error-budget framing, multi-window burn-rate alerts.
- **Brandur Leach (Stripe Engineering)** — Idempotency-Key, transactional outbox, webhook receiver patterns.
- **Martin Kleppmann** — distributed locking critique (fencing tokens), data-systems framing from "Designing Data-Intensive Applications."
- **James Kettle, Albinowax, and the PortSwigger research team** — HTTP request smuggling, host-header attacks, web-cache-deception.
- **The OWASP project** — ASVS, Top 10, Cheat Sheet Series, MASVS. (Citing 4.0; V1.x will fold in 5.0.)
- **The SLSA / OpenSSF teams** — supply-chain integrity, provenance attestation, image-signing patterns.
- **Adam Hodowany, Jeremy Edberg, and the postmortem-blogger community** — making real-world failure visible at the level of detail this project relies on.
- **Tom Wilkie (RED metrics) and Brendan Gregg (USE metrics)** — observability framing.
- **Adrian Cockcroft, Werner Vogels, and the Netflix / Amazon engineering blog corpus** — circuit breakers, bulkheads, anti-fragility patterns.

Honest about which work this consolidates: we did not invent any of the underlying patterns. We organized them, paired them with Tier-1 citations, added the LLM-failure-mode field, filtered them by project profile, and distributed them as tool-specific integrations. The credit for the patterns themselves belongs to the people above and to the broader engineering community whose postmortems make the failure modes visible.

If you contributed to a cited source and your name is missing, open a PR.

<!-- LAUNCH README.md COMPLETE -->

# Roadmap — vibecodingisold V1

Build follows the Brain-Worker Hybrid pattern. See `C:\Users\SYusu\Desktop\brain-worker-orchestration.md` for the methodology.

---

## Phase 0 — Foundation (Brain inline)

**Status:** in progress (this is what we are doing now)
**Estimated effort:** 30-60 min Brain
**User effort:** none

Deliverables:
- [x] Repo skeleton + `git init` + MIT license
- [x] `README.md` with 4-stage pipeline pitch
- [x] `.planning/PROJECT.md` with locked decisions
- [x] `.planning/ROADMAP.md` (this file)
- [ ] `.planning/worker-briefings/_shared/item-template.md` — universal item format with 9 fields
- [ ] `.planning/worker-briefings/_shared/source-tier-index.md` — Tier-1/2/3 source list
- [ ] `.planning/worker-briefings/_shared/identity-anchors.md` — senior-identity prompt patterns
- [ ] `.planning/worker-briefings/architect.md`
- [ ] `.planning/worker-briefings/backend.md`
- [ ] `.planning/worker-briefings/database.md`
- [ ] `.planning/worker-briefings/security.md`
- [ ] `.planning/worker-briefings/devops.md`
- [ ] `.planning/worker-briefings/sre.md`
- [ ] `.planning/worker-briefings/qa.md`
- [ ] `.gitignore` + initial commit

Exit criteria: All 7 worker-briefings exist, are self-contained, reference identical shared templates, and have unambiguous stop conditions.

---

## Phase 1 — Tiefe-Recherche (Terminal-Workers)

**Status:** blocked by Phase 0
**Estimated effort:** 3-8h per worker, parallel
**User effort:** ~10 min terminal setup

Yusuf opens 7 PowerShell windows. In each:
```powershell
cd C:\Users\SYusu\Desktop\REPOS\vibecodingisold
claude --dangerously-skip-permissions
```
First prompt to each worker: `Read .planning/worker-briefings/<role>.md and execute it exactly.`

Workers run autonomously, write incrementally to `core/roles/<role>.md`, write parallel `_verification.md` and `_sources.md`.

**Parallel-safe set (5 workers in first wave):**
- W1: Architect
- W2: Backend
- W3: Database
- W4: Security
- W5: DevOps

**Sequential-after set (2 workers in second wave):**
- W6: SRE — depends on Backend + DevOps outputs (cross-references)
- W7: QA — depends on Backend output (test contracts)

Wave 1 → Wave 2 with Brain-review gate in between.

**Exit criteria:** All 7 outputs pass Phase 2 quality gates.

---

## Phase 2 — Brain-Review (Brain inline)

**Status:** blocked by Phase 1
**Estimated effort:** 1-2h Brain
**User effort:** "alle fertig" signal

Quality gates (each must pass per worker output):
1. Format gate — all 9 fields filled, markdown valid, resume-markers present
2. Volume gate — ≥25 items, mandatory + conditional split documented
3. Source gate — ≥2 Tier-1 sources per item, sample URLs reachable, no hallucinated citations
4. Depth gate — items are specific (code-pattern level), not slogans
5. Cross-worker consistency — no conflicting items, identical template usage
6. AI-failure-mode field — present and non-generic on every item

Pass → mark `status: validated` in role file frontmatter.
Fail → write re-brief file, Yusuf restarts that single worker.

---

## Phase 3 — Adversarial-Review (Subagent)

**Status:** blocked by Phase 2
**Estimated effort:** 2-4h Subagent
**User effort:** none

Single Subagent reads all 7 validated outputs + anti-patterns. Produces `core/_adversarial-gaps.md`:
- Missing items suggested by recent (2020-2026) postmortems at Stripe, GitHub, Cloudflare, Discord, Roblox, Notion, Figma, Linear
- Cross-role conflicts requiring Brain decision
- Items potentially in wrong role file
- Halluzinated citations caught via spot-checks

---

## Phase 4 — Synthesis (Subagent)

**Status:** blocked by Phase 3
**Estimated effort:** 2-3h Subagent
**User effort:** none

Single Subagent consumes all validated outputs + adversarial gaps. Produces:
- `core/PLAN-REQUIREMENTS.template.md` — master artifact, the canonical output users consume
- `core/_cross-references.md` — index of items that depend on or reference each other
- `core/profiles/<type>.md` — per-project-type filtered subsets (6 profiles)
- `core/anti-patterns.md` — cross-cutting AI-failure patterns

---

## Phase 5 — Distribution-Layer (4 Subagents parallel)

**Status:** blocked by Phase 4
**Estimated effort:** 1-2h per subagent, 4 in parallel
**User effort:** none

Tool-specific format conversions of the canonical Markdown source:

- **W11a:** Claude Code Skill (`integrations/claude-code-skill/`)
- **W11b:** Cursor Rules (`integrations/cursor/.cursor/rules/*.mdc` + `.cursorrules`)
- **W11c:** Cline Custom Instructions (`integrations/cline/`)
- **W11d:** Aider Conventions + Plain Prompt Templates (`integrations/aider/` + `integrations/prompt-templates/`)

---

## Phase 6 — Launch-Assets (Subagent)

**Status:** blocked by Phase 5
**Estimated effort:** 3-4h Subagent
**User effort:** review + go-decision

- Hero README polish with demo GIF script
- 2 worked examples (`examples/b2b-saas-example.md`, `examples/mobile-app-example.md`)
- Quick-start under 5 min for each tool
- HN launch post draft
- Reddit launch posts (r/SaaS, r/ClaudeAI, r/cursor, r/IndieHackers)
- X / LinkedIn thread drafts
- 5 prepared response templates for common HN comments

---

## Post-Launch — Self-Dogfooding Loop (continuous)

While using the skill on real Yusuf projects (Orion deliverables, AA-V2 phases):
- Track gaps in `gaps.md` per project
- Weekly review: top gaps → V1.x updates
- Per update: short changelog post (X / LinkedIn) → free distribution
- Target: V1.5 in ~3 months with empirically validated additions

---

## Stretch Goals (V2)

Not part of V1 launch:
- UI/UX Designer role
- ML / Data Engineer roles
- Compliance / Legal / Finance roles
- B2B SaaS vs B2C SaaS profile split refinement
- Empirical validation pipeline (5 reference projects, automated audit tools)
- Senior-engineer paid review round
- Multi-language stack examples (Python, Go, Rust)
- Cost-engineering role (cloud cost optimization)

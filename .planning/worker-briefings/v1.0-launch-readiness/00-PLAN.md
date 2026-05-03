---
type: phase-plan
phase: V1.0-Launch-Readiness (Phase A)
created: 2026-05-03
revised: 2026-05-03 (sequence change — Phase A runs FIRST, Eigennutzung AFTER push)
status: ready-to-execute (Welle-1 Briefings finalisierbar jetzt, Welle 2/3 nach Welle-1 Quality-Gate)
estimated_total: 20-25h Brain-Worker-Hybrid (3 Wellen)
trigger: Yusuf-GO für Welle 1
---

# Phase A — Launch-Readiness Polish

> **Goal:** vibecodingisold V1.0 von "substantieller Inhalt mit 1k-Star-Drumherum" auf "30k-Star-Trajectory-bereit" heben.
> **Sequenz:** Phase A komplett → Codex-Adversarial-Review → `gh repo create` → Yusuf testet als externer Customer (Sandbox + uncarry + AA parallel).
> **Anti-Pattern:** push first, polish later. Wir machen polish first.

---

## Was wir liefern (Acceptance — alle 10 Items aus Brain-Audit)

| # | Item | Welle | Owner | Acceptance |
|---|---|---|---|---|
| 1 | CI/CD Pipeline (5 Workflows) | 1 | Worker A | PR-block on item-template-violation, contract-drift, cross-ref-bruch, smoke-test-fail, fresh-install-fail |
| 2 | JSON-Schema für Items + Validator | 1 | Worker A | machine-checkable 9-field requirement, runs in CI |
| 3 | Numerical-Contracts-Aligner-Script | 1 | Worker A | greppt alle Files, fail wenn Drift, runs in CI |
| 4 | Cross-Reference-Checker | 1 | Worker A | parsed `_cross-references.md`, validates targets exist |
| 5 | Repo-Hygiene-Files (6) | 1 | Worker B | CODE_OF_CONDUCT, SECURITY, SUPPORT, FUNDING.yml, CODEOWNERS, dependabot.yml, labeler.yml |
| 6 | 4 fehlende Worked Examples | 2 | Workers C/D/E/F (parallel) | b2c-saas, marketplace, ai-wrapper, internal-tool — Stil wie b2b-saas-example.md, jeder mit Before/After-Demo |
| 7 | Hero-Visual + Repo-Visualisierungen | 3 | Yusuf (Manual) + Worker G | hero.gif/mp4 (15-25s), 4-stage-pipeline als SVG/Mermaid, item-density-treemap |
| 8 | Docs-Site (mkdocs-material auf GH Pages) | 3 | Worker H | minimal site mit README + Plugin + Examples + Roadmap, deployable, dark-mode-default |
| 9 | Plugin-Tiefe — `vibecodingisold-auditor` Subagent | 3 | Worker I | `/vibecodingisold:audit` läuft als Subagent (Token-isoliert), Hooks-Stub für später |
| 10 | README-Redesign + Public Roadmap + Token-Budget-Header + Idempotency-Spec | 3 | Worker J | Hero-first, "Used by"-Honesty, Roadmap im Repo-Root, Token-Counts pro Profile-Datei dokumentiert |

Plus zwei Quality-Gates (sequenziell):
- **Gate 1** nach Welle 1: alle CI-Workflows laufen grün gegen den existing repo (kein Cheating — falls real Drift gefunden, fixen vor Welle 2)
- **Gate 2** nach Welle 3: Adversarial Codex-Review des kompletten polished Repos vor `gh repo create`

---

## 3-Wellen-Sequenz

### Welle 1 — Quality-Enforcement-Layer (parallel, ~6h Wall-Clock)

**Ziel:** alles was wir versprechen wird maschinell enforct.

Workers A + B parallel. Briefings:
- `welle-1-worker-a-ci-and-validators.md` — 5 GitHub Actions Workflows + JSON-Schema + 3 Validator-Scripts (item-template, numerical-contracts, cross-references)
- `welle-1-worker-b-repo-hygiene.md` — 6 Standard-OSS-Files

**Quality-Gate Welle 1:** alle CI-Workflows grün, alle 3 Validators clean auf existing repo. Falls Drift gefunden → Welle 1.5 (Brain inline fixt drift) bevor Welle 2.

### Welle 2 — Content-Completeness (parallel, ~12-16h Wall-Clock — 4 Workers)

**Ziel:** kein Profile bleibt ohne worked example. Total Coverage: 6/6.

Workers C/D/E/F parallel, eines pro fehlendes Profile:
- `welle-2-worker-c-b2c-saas-example.md`
- `welle-2-worker-d-marketplace-example.md`
- `welle-2-worker-e-ai-wrapper-example.md`
- `welle-2-worker-f-internal-tool-example.md`

Jeder Worker: fictional product, 2-3k Words, gleiche Struktur wie `examples/b2b-saas-example.md`, plus NEU: Before/After Block (raw AI-Plan ohne uns vs. AI-Plan mit unserem PLAN-REQUIREMENTS.md). Optional: Screencap-Snippet falls Worker Browser-Tools hat.

**Synthesis nach Welle 2:** Brain inline merged alle 4 in `examples/README.md` Index, plus cross-link von jedem Profile-File zu seinem Example.

### Welle 3 — Presentation + Trust + Plugin-Tiefe (parallel, ~6h Wall-Clock)

**Ziel:** der erste Klick muss die Promise einlösen.

Workers G/H/I/J parallel:
- `welle-3-worker-g-visuals.md` — SVG-redesign der 4-stage-pipeline (kein ASCII), item-density-treemap, README-Hero-GIF-Spec (Yusuf führt Capture aus, Worker liefert Storyboard + Tool-Anleitung)
- `welle-3-worker-h-docs-site.md` — mkdocs-material setup, .github/workflows/docs-deploy.yml, content-pull aus README + Examples + Plugin-Docs
- `welle-3-worker-i-plugin-deep.md` — `vibecodingisold-auditor` Subagent extrahieren aus `/vibecodingisold:audit`, plus Hook-Stub für `pre-/gsd:plan-phase` Auto-Triggering
- `welle-3-worker-j-readme-and-meta.md` — README-Redesign (Hero-first, "Used by"-Honesty-Section, Maintainer-Bio mit Track-Record), Public ROADMAP.md im Root, Token-Budget-Header in jeder profile.md, Idempotency-Spec in SKILL.md, Update-Path V1.0→V1.0.1 dokumentiert

**Quality-Gate Welle 3 (Adversarial):**
1. Re-run alle CI-Validators
2. `/codex:rescue` adversarial review auf gesamtes Repo
3. `/gap-hunter:gap-hunt-validate` falls Pattern matcht (großer Multi-Surface-Change)

Bei sauberen Reviews → push-ready.

---

## Worker-Briefing-Convention

Jeder Welle-N-Worker-X-Briefing folgt dem Template aus existing `.planning/worker-briefings/_shared/` (siehe Phase-1-Worker-Briefings als Referenz). Pflichtfelder:
- Self-contained Context (Worker hat NICHTS außer Briefing + Repo)
- Konkrete Acceptance-Criteria (machine-checkable wo möglich)
- Stop-Conditions
- Quality-Gate-Hooks (welche CI-Workflows müssen grün sein nach diesem Worker)
- Resume-Marker am Ende (`<!-- WELLE-N-WORKER-X COMPLETE -->`)

---

## Post-Push Eigennutzung (Customer-Path-Validation)

NACH Phase A komplett + Public Push: Yusuf testet als externer Customer mit fresh `gh marketplace add` install:
- Sandbox-Projekt (clean-room, neutraler Use-Case — z.B. fictional German B2B SaaS)
- uncarry (existing project, real-world stress test)
- AutomationArchitect (multi-project Founder-Workflow)

Test-Protokoll: `.planning/eigennutzung-test-v1.0.md`. Findings → V1.0.1 Hotfix-Decision-Tree:
- 0 critical bugs → V1.0 stable, V1.1 als Roadmap-Item
- 1-2 critical bugs → V1.0.1 Hotfix-Release innerhalb 48h
- 3+ critical bugs → V1.0.1 als Re-Architect-Decision, Push-Repo temporär als Beta markieren

---

## Was NICHT in Phase A enthalten ist (V1.1+)

Aus Brain-Audit, deferred:
- MCP-Server für Knowledge-Query (V1.1)
- Discord Server + GitHub Discussions Curation (Week 1 post-launch, nicht pre-launch)
- All-Contributors Bot (V1.1, sobald 3+ external Contributors)
- "Used by"-Showcase mit echten Logos (V1.1, nach 5+ verified user adoptions)
- Multi-language Docs DE/ES/JP (V2)
- Conference-Submissions (V2)

---

## Stop-Conditions für Phase A selbst

- Welle 1 CI-Validators finden >5 Numerical-Contract-Drifts oder >10 Cross-Reference-Bruchstellen → STOPP, Brain inline assess ob V1.0 inhaltlich noch ship-fähig oder ob Re-Validation der existing 314 Items nötig ist
- Welle 2 Worker liefern Examples mit <Tier-1-Source-Compliance → wie bei Phase 3.5 Re-Brief, max 2 Iterations dann Worker disqualifiziert
- Welle 3 Adversarial-Review findet Architectural-Issue (z.B. Plugin-Distribution-Modell falsch) → Phase A pausieren, V1.0 Re-Architecture-Decision vor Push

---
type: live-state
last_updated: 2026-05-04
maintained_by: brain-terminal
update_cadence: every Yusuf-touch + every external PR/issue
---

# Live State — vibecodingisold

> Diese Datei ist die zweite Lese nach `CLAUDE.md` für jeden Brain-Session-Start.
> Sie ist KURZ (<200 Zeilen) und reflektiert nur den aktuellen Stand. Längere Analysen gehören in eigene Files in `.planning/`.

---

## Versionsstand

- **Current Version:** **V1.0.0 PUBLIC LIVE** — Repo public unter https://github.com/0zoriginals/vibecodingisold (push am 2026-05-03 Abend), Docs unter https://0zoriginals.github.io/vibecodingisold/
- **Last Commit:** `1e1d738` — `ci: fix pages-deploy + markdown-lint failures from initial public push`
- **Phase Status:** **Phase A komplett DONE + public push DONE + CI grün.** Nächste Phase: Schritt 4 der Brain-Empfehlung = 3-Subjekt-Customer-Test (Sandbox + uncarry + AutomationArchitect parallel).
- **Repo Size:** ~7 MB, ~150 Files (incl. plugins/vibecodingisold/, .github/, validators, docs/, agents/, hooks/), 14 Commits public
- **Active Workflow:** Post-Launch — Customer-Test (3 Subjekte parallel) + V1.x-Pipeline-Definition aus Eigennutzungs-Daten

### Quality-Gate-Status (alle Validators + CI 2026-05-04 verified)

| Validator | Status (lokal) | Status (CI) |
|---|---|---|
| Item Validator (9-Felder + Item-Type) | 314/314 valid (0 invalid, 2 stub) | ✅ Quality Gates 15s |
| Numerical Contracts (8 Verträge) | All aligned | ✅ |
| Cross-References | All 314 items resolve | ✅ |
| Plugin-Sync (canonical ↔ vendored) | 34/34 byte-identical | ✅ |
| Plugin Smoke-Test (bash 7-checks) | 0 errors / 0 warnings | ✅ |
| Plugin Fresh-Install (bash) | 0 errors / 0 warnings | ✅ |
| Markdown lint (markdownlint-cli2) | 0 errors / 129 files | ✅ 22s |
| GH-Pages Deploy | n/a | ✅ Site live, 25s |
| JSON Validate | n/a | ✅ 15s |

---

## Was zuletzt passiert ist

**2026-05-03 (Phase A komplett + Public Push + CI):**

- **Welle 1 (CI/CD + Validators):** 6 Validators (item, numerical-contracts, cross-references, plugin-sync, plugin-smoke-test, plugin-fresh-install). JSON-Schema Draft 2020-12. 4 GH Workflows (quality-gates, markdown-lint, json-validate, labeler). Repo-Hygiene (SECURITY/SUPPORT/CODE_OF_CONDUCT/CODEOWNERS/dependabot/FUNDING/labels-Katalog).
- **Welle 1.5 (Schema-Decision):** Item-Type-Field (`technical | process-class | flag-and-defer-class`) — 7 Items markiert (security 42-45, database C5/F1/F2). 314/314 valid.
- **Welle 2 (4 worked examples):** PantryPal/B2C, BoardSwap/marketplace, CaseLens/AI-wrapper, OpsConsole/internal-tool. examples/README.md index. 6 profile cross-links.
- **Welle 3 (Visuals + Docs + Plugin-Depth + README):** 4-stage-pipeline.svg, item-density treemap, hero-gif storyboard. mkdocs-material site (16 pages, indigo, GH-Pages-Deploy). Plugin: agents/vibecodingisold-auditor.md + hooks/pre-plan-phase.md. README hero-first redesign. ROADMAP.md at repo root. Token-budget headers on profiles.
- **Codex-Adversarial-Review:** 8 Findings (2 BLOCKER, 4 HIGH, 2 MEDIUM) — alle 8 closed in commit `24fdba0`.
- **Atomic Commit Phase A:** `24fdba0` — `phase A: launch-readiness — schema fix + 4 worked examples + visuals + docs-site + plugin depth + codex hardening` (106 files).
- **Public Push:** Repo erstellt via MCP plugin (`gh auth status` zeigte alten cached Namen `0zoriginalss-ux`, GitHub-API verifizierte aktuellen Login = `0zoriginals`). `git push -u origin main` 24fdba0 → origin/main.
- **Initial CI failures:** Pages-deploy (cache:pip ohne deps-file) + markdown-lint (MD028 in 7 profile-files + MD029 in init-requirements-full.md). Beide gefixt in `1e1d738` — docs/requirements.txt als single-source-of-truth, MD029 disabled mit Begründung, MD028-blockquotes joined mit `>`-continuation, markdownlint --fix Pass auto-fixed MD031/MD032/MD034 across ~90 files.
- **CI grün auf 1e1d738:** 4/4 Workflows success (Quality Gates 15s, JSON 15s, Markdown lint 22s, Pages deploy 25s).
- **GH-Pages aktiviert** via `gh api -X POST repos/.../pages` — Site live unter https://0zoriginals.github.io/vibecodingisold/
- **Repo-Settings:** 10 Topics (ai-coding, claude-code, cursor, aider, prompt-engineering, senior-engineering, mit-license, owasp-asvs, plan-first, context-engineering), Issues + Discussions enabled, Homepage = Docs-Site URL.
- **5 personal Thread-Posts** für X/LinkedIn/Reddit drafted on demand (nicht als Files committed).

**Yusuf-Direktive (2026-05-03):** "Stabil bauen, halbe Sachen verboten, sauberer goldener Faden." → drove Phase-A-Sequenz, Codex-Pass, alle 8 Findings fixen statt deferren, atomic commit, dann public push.

**Phasen 0-7 (Historie):** Build-Wall-Clock ~25 Stunden mit Brain-Worker-Hybrid. Phase-7 Closeout fixte: 18 GitHub-Handle-Placeholders auf `0zoriginals` normiert, Methodology-Doc ins Repo kopiert, Profile-Item-Counts aligniert, ASVS-4.0-vs-5.0-Wording aligniert.

---

## Open Items post-Launch (sequenziell)

Phase A + Public Push komplett DONE 2026-05-03. Aktuell: Post-Launch.

**Brain-Empfehlung (priorisiert):**

1. **3-Subjekt-Customer-Test** — Sandbox (leeres Verzeichnis, fresh marketplace add) + uncarry (existing Stage-1) + AutomationArchitect (existing Stage-1). 3 separate Claude-Code-Terminals. Goldener Real-Test ob das Plugin wie versprochen funktioniert.
2. **Launch-Posts veröffentlichen** — 5 Personal-Thread-Drafts existieren in dieser Session (X/LinkedIn/HN/Reddit-r-ClaudeAI/Reddit-r-IndieHackers). Tue-Thu 9-11am Eastern timing per `launch-posts/launch-checklist.md`. Yusuf entscheidet Reihenfolge + Timing.
3. **Comment-Watch erste 4h post-HN** — `launch-posts/comment-response-templates.md` als Archetypen.
4. **Eigennutzungs-Daten** sammeln in `.planning/gaps.md` während Customer-Test läuft → V1.1-Pipeline füllen.

**Phasen 0-A (Historie):**

| Phase | Status | Items |
|---|---|---|
| Phasen 0-7 (Initial Build) | ✅ closed | ~25h Wall-Clock, Brain-Worker-Hybrid, 314 items, 6 profiles, 5 integrations, methodology doc |
| Phase A Welle 1 (CI/CD + Validators + Hygiene) | ✅ closed | 6 Validators + JSON-Schema + 4 Workflows + 9 Hygiene-Files |
| Phase A Welle 1.5 (Schema-Decision) | ✅ closed | Item-Type-Schema, 314/314 valid |
| Phase A Welle 2 (4 worked examples + synthesis) | ✅ closed | 4 examples + examples/README.md index + 6 profile cross-links |
| Phase A Welle 3 (Visuals + Docs + Plugin-Depth + README) | ✅ closed | 4 Worker outputs all integrated |
| Phase A Codex-Adversarial-Review | ✅ closed | 8 Findings (2 BLOCKER + 4 HIGH + 2 MEDIUM) all fixed |
| Phase A Atomic Commit + Public Push | ✅ closed | `24fdba0` + `1e1d738` (CI fix) live on origin/main |
| GH-Pages + Repo-Settings | ✅ closed | Site live, 10 Topics, Issues + Discussions enabled |

---

## Eigennutzung-Tracking (Dogfooding-Loop)

Yusuf nutzt `vibecodingisold` parallel auf Orion-Kunden + AA-V2.

- **Tracking-File:** `.planning/gaps.md` (Yusuf füllt manuell)
- **Format:** pro Projekt eine Section mit "Items that fired", "Items missing", "Items that misfired"
- **Review-Cadence:** wöchentlich → die schwerwiegendsten Lücken werden V1.1-Material
- **Per V1.1-Update:** kurzer Changelog-Post auf X/LinkedIn ("After using my own skill on Project X, I found 3 missing items — added in v1.1")

Wenn Yusuf in einer Session sagt "schau in gaps.md" oder "Eigennutzung-Status" → diese Datei lesen.

---

## V1.1-Pipeline (offen)

Stand jetzt **leer** — wird gefüllt sobald Eigennutzung Daten produziert.

Vermutlich wahrscheinlichste V1.1-Items (basierend auf Adversarial-Review-Defer-Liste):
- ASVS 4.0 → 5.0 Section-Number-Refresh in security.md
- Mobile-Engineer-Rolle (V2 ist eigentlicher Slot, aber ggf. V1.x für Push/Cert-Pinning)
- LLM-Cost-Monitoring-Item für ai-wrapper Profil
- Bessere Demo-GIF wenn V1.0-Launch-GIF unzureichend

---

## V2-Pipeline (deferred)

Aus PROJECT.md "Out of scope for V1":
- UI/UX-Designer Rolle
- ML / Data-Engineer Rollen
- Compliance / Legal / Finance Rollen
- B2B-vs-B2C-SaaS-Profile feiner splitten
- Empirische Validation-Pipeline (5 Reference-Projects + Audit-Tools)
- Senior-Engineer-Paid-Review-Round
- Multi-language Stack-Examples (Python, Go, Rust)
- Cost-Engineering-Rolle

V2 startet frühestens nach V1.1 mit Eigennutzung-Validierung.

---

## Bekannte Defects / Acknowledged Gaps

Aus `_adversarial-gaps.md` und Phase-7-Closeout:

- **ASVS 4.0.3 statt 5.0** — V1.x-Refresh geplant, ehrlich in README "Known V1 gaps" + security.md ASVS-version-note dokumentiert
- **IETF Idempotency-Key-Draft expired** — wird ggf. zum RFC, dann Citation-Update
- **Roblox-URL hat 301-Redirect** — funktioniert, Synthesis V1.x kann auf canonical URL umstellen
- **Mobile-app Profil hat 5 V1-Gaps** flagged inline (Push, App-Store, On-Device-Encryption, Deep-Links, Cert-Pinning)
- **AI-wrapper Profil hat 5 V1-Gaps** flagged inline (LLM-Cost-Monitoring, RAG-Security, Output-Filters, Eval-Harness, Prompt-Registry)
- **Marketplace Profil hat 4 V1-Gaps** flagged inline (Trust&Safety, Escrow-Statemachine, Rating, Search-Match)

Diese Gaps sind in den jeweiligen Profile-Files und im README explizit benannt — keine Verschleierung.

---

## Recent Decisions (last 8)

1. **Public Push via MCP plugin nach Auth-Verify** (2026-05-03) — `gh auth status` zeigte alten cached Namen `0zoriginalss-ux`, GitHub-API-Verify (`gh api user`) bestätigte aktueller Login = `0zoriginals` (Account-Rename, gleicher Account). Push 24fdba0 → origin/main.
2. **Codex-Adversarial-Pass vor Push, alle 8 Findings fixen** (2026-05-03) — Stability-First "halbe Sachen verboten". Aufwand ~60min für 2 BLOCKER + 4 HIGH + 2 MEDIUM. Resultat: ship-clean atomic commit.
3. **CI-Failures sofort fixen post-push** (2026-05-03) — Pages-deploy + markdown-lint failures nach initial push. Kein Defer. Fixed in `1e1d738`, alle 4 CI grün.
4. **MD029 disablen statt 50+ Items umnummerieren** (2026-05-03) — prompt-template-Slices preserven canonical Item-IDs als List-Prefixes (37, 38, 46, 43, ...) by design. Comment in workflow + local config. Nicht "fix", sondern "format-feature anerkannt".
5. **Schema-Decision Process-Class-Exception** (2026-05-03) — statt 7 Items zu fixen oder Schema lockern: Item-Type-Field als first-class. 314/314 valid ohne Quality-Gate-Verlust.
6. **Pfad α (Launch jetzt + parallele Eigennutzung)** statt Pfad β (4-6 Wochen warten) — User-Wahl 2026-05-02
7. **Methodology ins Repo kopieren** statt extern referenzieren — Closeout-Subagent Decision für OSS-Cleanness
8. **6 Project-Profiles, nicht 4 oder 8** — Cap basierend auf Markt-Coverage vs Maintenance-Aufwand

---

## Sub-Agents Status

Keine laufen aktuell. Build-Phase ist abgeschlossen; in der Maintenance-Phase werden Subagents nur für gezielte Tasks gestartet (Re-Briefs, Single-Item-Adds).

---

## Wenn STATE.md veraltet wirkt

- `git log --oneline -10` für jüngste Commits
- `git status` für offene Changes
- `.planning/MAINTAINER-GUIDE.md` für Workflows die State produzieren

Brain-Terminal-Disziplin: **Diese Datei updaten** wenn ein Touch passiert. Ein veraltetes STATE.md ist schlechter als kein STATE.md.

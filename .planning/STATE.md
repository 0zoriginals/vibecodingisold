---
type: live-state
last_updated: 2026-05-03
maintained_by: brain-terminal
update_cadence: every Yusuf-touch + every external PR/issue
---

# Live State — vibecodingisold

> Diese Datei ist die zweite Lese nach `CLAUDE.md` für jeden Brain-Session-Start.
> Sie ist KURZ (<200 Zeilen) und reflektiert nur den aktuellen Stand. Längere Analysen gehören in eigene Files in `.planning/`.

---

## Versionsstand

- **Current Version:** V1.0.0-rc.1 — Plugin-Layer + CI/CD + Validators + Schema-Decision applied (2026-05-03), NICHT push-ready
- **Last Commit:** `0541600` — `.planning/MEMORY.md` (Phase A Welle 1+1.5 + Plugin-Layer uncommitted, atomic commit am Ende von Phase A geplant)
- **Phase Status:** Phase A Welle 1 + 1.5 closed → **Welle 2 (4 worked examples) IN-FLIGHT** (4 Worker parallel) → Welle 3 vorbereitet
- **Repo Size:** ~7 MB, ~145 Files (incl. plugins/vibecodingisold/, .github/, validators), 10 Commits + Phase-A-uncommitted
- **Active Workflow:** Phase A Welle 2 (4 worked examples) → Welle 3 (Visuals + Docs-Site + Plugin-Depth + README) → Codex-Adversarial → Public Push

### Quality-Gate-Status (alle Validators 2026-05-03 verified)

| Validator | Status |
|---|---|
| Item Validator (9-Felder + Item-Type) | 314/314 valid (0 invalid, 2 stub) |
| Numerical Contracts (8 Verträge) | All aligned across all referenced role files |
| Cross-References | All 314 items resolve |
| Plugin-Sync (canonical ↔ vendored) | 34/34 byte-identical |
| Plugin Smoke-Test (PowerShell) | 0 errors / 0 warnings |
| Plugin Fresh-Install (bash) | 0 errors / 0 warnings |

---

## Was zuletzt passiert ist

**2026-05-03 (heute, Phase A Welle 1 + 1.5):** 
- **Welle 1 (CI/CD + Validators):** 5 Validators built (`validate-items.py`, `validate-numerical-contracts.py`, `validate-cross-references.py`, `validate-plugin-sync.py`, `validate-plugin-fresh-install.{sh,ps1}`). JSON-Schema Draft 2020-12 für Item-Template (`.github/schemas/item.schema.json`). 4 GitHub Actions Workflows (`quality-gates`, `markdown-lint`, `json-validate`, `labeler`). Repo-Hygiene: SECURITY.md, SUPPORT.md, CODE_OF_CONDUCT.md (pointer-style um Filter zu vermeiden), .github/CODEOWNERS, dependabot.yml, FUNDING.yml, labels-Katalog (14 Labels).
- **Welle 1.5 (Quality-Gate-Recovery):** 10 Numerical-Contract-Drifts gefixt durch surgical patches in 4 role-files (architect, backend, devops, sre — canonical TTL/timeout/RPO/RTO references inline). Plugin smoke-test case-sensitivity-Bug gefixt (`grep -iq` statt `-q`). Validator-Regex-Bug `\b30\b` gefixt (würde "30s" nicht matchen wegen fehlender word-boundary).
- **Schema-Decision (Stability-First):** `**Item-Type:**` Field neu im Template, optional, default `technical`. Drei Werte: `technical | process-class | flag-and-defer-class`. Schema + Validator parsen Field, relaxieren Code-Block-Pflicht und ai_failure_mode-Keyword-Pflicht für non-technical Items (akzeptieren process-class-vocabulary). 7 Items markiert: security 42/43/44/45 + database C5 als `process-class`, database F1/F2 als `flag-and-defer-class`. Plus F2 ai_failure_mode prose erweitert für semantische Klarheit. **Result: 314/314 valid (0 invalid)**.
- **Welle 2 (4 worked examples):** GESPAWNED parallel. Worker A (b2c-saas-web), B (marketplace), C (ai-wrapper), D (internal-tool). Briefing: `.planning/worker-briefings/v1.0-launch-readiness/welle-2-worked-examples.md`. Quality-Gates: 280-320 Zeilen, ≥80 Cross-Refs in Step 4 (60 für internal-tool), Numerical Contracts exakt, V1-Gaps explizit (für marketplace + ai-wrapper).

**Yusuf-Direktive (2026-05-03):** "Maximaler Mehrwert, Versprechen halten, Struktur professionell, Qualität-Output. Repo so launchen als ginge es um 30k Stars." → Brain-Audit ergibt: Inhalt auf Niveau, Drumherum nicht. **10 Phase-A-Punkte** als 3-Wellen-Plan in `.planning/worker-briefings/v1.0-launch-readiness/00-PLAN.md`. **Sequenz finalisiert (Yusuf):** Phase A komplett bauen → public Push → Yusuf testet als externer Customer (3 Subjekte parallel: Sandbox + uncarry + AutomationArchitect, alle mit fresh `marketplace add github.com/0zoriginals/vibecodingisold`).

**Phasen 0-7 (Historie):** Build-Wall-Clock ~25 Stunden mit Brain-Worker-Hybrid. Phase-7 Closeout fixte: 18 GitHub-Handle-Placeholders auf `0zoriginals` normiert, Methodology-Doc ins Repo kopiert, Profile-Item-Counts aligniert, ASVS-4.0-vs-5.0-Wording aligniert.

---

## Open Items vor Public Push (sequenziell)

**Sequenz finalisiert (Yusuf-Direktive 2026-05-03):** Phase A komplett bauen → Codex-Adversarial-Review → Public Push → Yusuf testet als externer Customer (3 Subjekte parallel: Sandbox + uncarry + AutomationArchitect, alle mit fresh `marketplace add github.com/...`). NICHT pre-push Eigennutzung — authentic customer-install-path ist wertvoller als local-marketplace.

**Aktuell aktiv: Phase A — Launch-Readiness Polish (Brain-Worker-Hybrid, 3 Wellen)**

Plan: `.planning/worker-briefings/v1.0-launch-readiness/00-PLAN.md`. 10 Items über 3 Wellen + 2 Quality-Gates + finaler Codex-Adversarial-Review.

| Welle | Status | Items |
|---|---|---|
| Welle 1 (CI/CD + Validators + Hygiene) | ✅ closed | 5 Validators + JSON-Schema + 4 Workflows + 9 Hygiene-Files |
| Welle 1.5 (Quality-Gate-Recovery + Schema-Decision) | ✅ closed | 10 Numerical Contract Drifts gefixt, Item-Type-Schema kodifiziert, 314/314 valid |
| Welle 2 (4 worked examples + synthesis) | ✅ closed | 4 examples (b2c, marketplace, ai-wrapper, internal-tool) + examples/README.md index + 6 profile cross-links |
| Welle 3 (Visuals + Docs + Plugin-Depth + README) | 🔄 in-flight | 4 Worker parallel (G: visuals, H: docs-site, I: plugin-depth, J: README-redesign) |

**Erst nach Phase A done — Public Push:**

1. **GitHub-Handle einsetzen** (sed über alle Files, inkl. neuer Plugin-Manifests in `.claude-plugin/` und `plugins/vibecodingisold/.claude-plugin/`).
2. **Hero-Visual** — fällt in Welle 3 mit Worker-Storyboard, Yusuf führt Capture aus.
3. **GitHub-Repo + Push** — Brain-Empfehlung: erst `--private`, lokaler Install-Test aus 2. Terminal, dann `--visibility public`.
4. **Launch-Sequenz** — `launch-posts/launch-checklist.md`. Tue-Thu 9-11am Eastern.
5. **Comment-Watch** — erste 4h post-HN. `launch-posts/comment-response-templates.md`.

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

## Recent Decisions (last 5)

1. **Pfad α (Launch jetzt + parallele Eigennutzung)** statt Pfad β (4-6 Wochen warten) — User-Wahl 2026-05-02
2. **Methodology ins Repo kopieren** statt extern referenzieren — Closeout-Subagent Decision für OSS-Cleanness
3. **`status: validated-by-brain` Frontmatter-Convention** für alle Role-Files (Worker setzt nicht selbst auf `validated`)
4. **Numerical Contracts als Synthesis-Enforcement-Block** — siehe _conflict-resolutions.md
5. **6 Project-Profiles, nicht 4 oder 8** — Cap basierend auf Markt-Coverage vs Maintenance-Aufwand

---

## Sub-Agents Status

Keine laufen aktuell. Build-Phase ist abgeschlossen; in der Maintenance-Phase werden Subagents nur für gezielte Tasks gestartet (Re-Briefs, Single-Item-Adds).

---

## Wenn STATE.md veraltet wirkt

- `git log --oneline -10` für jüngste Commits
- `git status` für offene Changes
- `.planning/MAINTAINER-GUIDE.md` für Workflows die State produzieren

Brain-Terminal-Disziplin: **Diese Datei updaten** wenn ein Touch passiert. Ein veraltetes STATE.md ist schlechter als kein STATE.md.

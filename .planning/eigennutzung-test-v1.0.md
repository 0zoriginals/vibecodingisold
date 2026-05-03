---
type: dogfooding-protocol
created: 2026-05-03
revised: 2026-05-03 (sequence change — runs AFTER Phase A + public push, not before)
target_version: V1.0.0 (post-launch, fresh customer install path)
status: ready-to-execute AFTER Phase A complete and gh repo create executed
estimated_duration: 90-120 min total (Sandbox + uncarry + AA parallel)
---

# Eigennutzung-Test V1.0 — Protokoll

> **Zweck:** Plugin gegen drei Test-Subjekte als "externer Customer" validieren NACH Public-Push.
> Findings landen in `gaps.md` und steuern V1.0.1 Hotfix-Release-Entscheidung.
> **Authentic install path** — `/plugin marketplace add github.com/<handle>/vibecodingisold` (real public install, nicht local-marketplace).

---

## Test-Subjekte (3 parallel)

| Projekt | Pfad | Vermuteter Profile | Test-Modus | Customer-Persona |
|---|---|---|---|---|
| **Sandbox** (NEU) | `C:\Users\SYusu\Desktop\vcio-sandbox\` (anlegen) | TBD je nach Sandbox-Case | `init` Greenfield | Frischer User der erstes Mal das Plugin entdeckt |
| **uncarry** | `C:\Users\SYusu\Desktop\uncarry-project\` | mobile-app oder b2c-saas-web | `init` + `audit` (Phase 7 läuft, Plan existiert) | Existing-Project-User der mid-build validiert |
| **AutomationArchitect** | `C:\Users\SYusu\Desktop\REPOS\AutomationArchitect\` | internal-tool oder ai-wrapper | `init` oder `audit` je nach State | Founder mit Multi-Project-Setup |

Tests laufen in **3 separaten Claude Code Terminals**, alle mit fresh `/plugin install` von Public-GitHub-URL.

**Sandbox-Setup (Brain bereitet vor in eigener Subroutine):** wenn Yusuf Sandbox-Case spezifiziert (z.B. "fictional B2B SaaS, German payments, GDPR-heavy"), Brain legt PROJECT.md skeleton + README-Stub an damit Plugin Stage-1-Anti-Pattern-Guard sauber durchläuft. Sandbox dient als clean-room Validierung ohne Confounding aus realen Projekten.

---

## Pre-Flight (einmalig, im Brain-Terminal)

Smoke-Test im Plugin-Repo bestätigen — ist bereits 0/0 (heute 2026-05-03), aber neu prüfen falls Edits zwischen Test-Sessions:

```powershell
& C:\Users\SYusu\Desktop\REPOS\vibecodingisold\plugins\vibecodingisold\scripts\smoke-test.ps1
```

Erwartung: `0 errors, 0 warnings`. Bei Failures: NICHT testen — erst fixen.

---

## Install-Pfad — Authentic Customer Path

**Voraussetzung:** Phase A komplett, `gh repo create` ausgeführt, Repo öffentlich (oder mind. Yusuf hat Push-Access via SSH-Key).

In JEDEM der 3 Projekt-Terminals:

```
/plugin marketplace add github.com/<HANDLE>/vibecodingisold
/plugin install vibecodingisold@vibecodingisold
```

Verifikation: `/plugin list` zeigt `vibecodingisold@vibecodingisold` mit Version `1.0.0`.

**Loggen pro Test:**
- Time-to-install (Sekunden vom marketplace-add bis "installed" message)
- Cache-Pfad nach Install (`~/.claude/plugins/cache/vibecodingisold/vibecodingisold/1.0.0/`)
- Erste Friction-Erfahrung: was ist unklar? was hätte ein README an dieser Stelle erklären müssen?

**Wenn Install scheitert** (network, marketplace.json malformed, plugin.json malformed): das ist **CRITICAL FINDING** — Phase A hat versagt. STOP alle Tests, Brain-Terminal eskalieren, V1.0.1 Hotfix vor weiteren Tests.

---

## Test-Sequenz pro Projekt (5 Steps, ~30 min)

### Step 1 — Smoke-Test im Plugin-Cache
```
> Run scripts/smoke-test.ps1 from the installed vibecodingisold plugin
```
**Acceptance:** 0 errors, 0 warnings.
**Wenn fail:** Install-Pfad-Problem oder Vendoring-Drift. In gaps.md unter Test-Setup notieren.

### Step 2 — Profile-Resolution (Diagnostic, no write)
```
/vibecodingisold:profile
```
**Acceptance:** Auto-resolved Profile mit ≥3 triggering signals UND korrektem Match.
**Was loggen:**
- Welches Profile vorgeschlagen?
- Welche Signale fired (Quote die exakte Output-Zeilen)?
- Stimmt es? Falls nein: was hätte richtig sein müssen + welcher Signal hätte erkannt werden müssen?
- Subjektive Confidence: 1-5

### Step 3 — Init (Generate PLAN-REQUIREMENTS.md)
```
/vibecodingisold:init --profile <resolved-from-step-2>
```
**Acceptance:** `PLAN-REQUIREMENTS.md` im Projekt-Root, alle Frontmatter-Felder gefüllt, alle 8 Numerical Contracts present.
**Was loggen:**
- Time-to-output (Sekunden vom Befehl bis Datei geschrieben)
- File-Size der generierten PLAN-REQUIREMENTS.md
- Erste subjektive Bewertung der ersten 50 Zeilen — was ist gut, was wirkt generisch, was fehlt
- Anti-Pattern-Guard: hat er Stage 1 evidence richtig erkannt (PROJECT.md / README.md)?
- Mindestens 3 konkrete Items zitieren die du SOFORT in deinem Projekt umsetzen würdest
- Mindestens 1 Item das offensichtlich nicht passt für dein Projekt (false-positive Mandatory)

### Step 4 — Audit (gegen existing plan, falls vorhanden)
```
/vibecodingisold:audit
```
Falls kein PLAN.md/PLAN-REQUIREMENTS.md vor Step 3 existierte: Audit gegen den eben generierten PLAN-REQUIREMENTS.md ist sinnlos → Step 4 skip + im Log vermerken.

Falls existing plan da war: Audit-Report sollte `PLAN-REQUIREMENTS.audit.md` schreiben.
**Acceptance:** Coverage-Summary + Numerical-Contracts-Compliance-Tabelle + Misaligned/Missing-Sektionen present.
**Was loggen:**
- Wieviele Items als "missing" klassifiziert? Stimmt das aus deinem Insider-Wissen?
- Wieviele "misaligned"? Beispiel-Misalignment zitieren.
- Falls Numerical-Contract-Misalignment gefunden: ist es real?
- Subjektive Wertung: würdest du den Audit-Report einem Mitgründer schicken?

### Step 5 — Idempotency-Check
```
/vibecodingisold:init --profile <same-as-step-3>
```
**Acceptance:** Tool fragt vor Overwrite ODER schreibt neue Version mit klarem Diff/Versioning.
**Was loggen:**
- Was passiert? (overwrite silent / fragt / verweigert)
- Stimmt das mit dem dokumentierten Verhalten in SKILL.md überein?

---

## Logging-Format

Findings landen in `.planning/gaps.md` unter den vorbereiteten Sektionen.

Pro Projekt EINE Section, Format aus gaps.md verwenden, plus zusätzliche Felder für diesen Test:

```markdown
## [Projekt-Name] — 2026-05-03 Eigennutzung-Test V1.0
**Profile used:** ...
**Stack:** ...
**Phase / Scope:** ...
**Install-Path used:** [marketplace-add | symlink | manual]
**Total test duration:** X min

### Step-by-step results
**Step 1 (smoke-test):** PASS / FAIL — details
**Step 2 (profile):** PASS / FAIL — vorgeschlagenes Profile, signals, confidence
**Step 3 (init):** PASS / FAIL — time-to-output, file-size, ≥3 useful items, ≥1 false-positive
**Step 4 (audit):** PASS / SKIP / FAIL — coverage stats, misalignments
**Step 5 (idempotency):** PASS / FAIL — observed behavior

### Items that fired and saved time
- ...

### Items I needed but couldn't find
- ...

### Items that misfired (false-positive Mandatory)
- ...

### Profile-level observations
- ...

### Plugin-UX observations (NEW for this test)
- Anything friction-y about install / commands / output / handoff
- Anything misleading or surprising in the SKILL.md instructions vs actual behavior

### Bugs blocking V1 launch
- (if any — sortiert by severity)

### Total items actually applied to the project
- ~N out of profile's M
```

---

## Stop-Conditions

**STOP testing immediately und in Brain-Terminal eskalieren wenn:**

- Plugin install fundamentally fails for both projects (architectural blocker)
- Anti-Pattern-Guard fires falsely auf einem Projekt mit klar präsentem PROJECT.md
- Numerical-Contracts werden im Output verändert oder weggelassen (Trust-Bust)
- Audit ÜBERSCHREIBT eine existing PLAN.md (Daten-Verlust-Risk — sofort STOP, niemals release)

Bei diesen Stop-Conditions: Testing pause, Brain-Terminal liest gaps.md, fixt Plugin, dann Yusuf wiederholt nur den fehlgeschlagenen Test.

---

## Nach beiden Tests

Yusuf in Brain-Terminal: `gaps.md aktualisiert, Phase A starten` (oder ähnlich) — Brain liest die zwei Sektionen, kombiniert mit dem unabhängigen Audit aus dem vorigen Brain-Output, und startet Phase-A-Welle-1 (Quality-Enforcement) als erste Priorität.

Brain-Empfehlung für Phase-A-Trigger: **starte Phase A erst wenn beide Tests done UND ≤2 Stop-Conditions getriggert wurden**. Bei 3+ Stop-Conditions: Plugin-Architektur überdenken, Phase A verschieben.

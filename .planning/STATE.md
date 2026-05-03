---
type: live-state
last_updated: 2026-05-02
maintained_by: brain-terminal
update_cadence: every Yusuf-touch + every external PR/issue
---

# Live State — vibecodingisold

> Diese Datei ist die zweite Lese nach `CLAUDE.md` für jeden Brain-Session-Start.
> Sie ist KURZ (<200 Zeilen) und reflektiert nur den aktuellen Stand. Längere Analysen gehören in eigene Files in `.planning/`.

---

## Versionsstand

- **Current Version:** V1.0.0 — Release-Candidate (push-ready, noch nicht public)
- **Last Commit:** `687d23a` — phase 7: pre-launch closeout
- **Phase Status:** Build complete; Launch-Day pending Yusufs Manual-Steps
- **Repo Size:** 5.6 MB, 108 Markdown/MDC Files, 10 Commits

---

## Was zuletzt passiert ist

Phasen 0-7 alle complete. Build-Wall-Clock ~25 Stunden mit Brain-Worker-Hybrid. Letzter Phase-7 Closeout fixte: 18 GitHub-Handle-Placeholders auf `YOUR-GH-HANDLE` normiert, Methodology-Doc ins Repo kopiert (`methodology/brain-worker-orchestration.md`), Profile-Item-Counts in README + mobile-app-example gegen Frontmatter-Truth aligniert (mobile war 184, ist 220), ASVS-4.0-vs-5.0-Wording in security.md + README + comment-templates aligniert.

---

## Open Items vor Public Push (Yusuf-Manual)

1. **GitHub-Handle einsetzen** — siehe `launch-posts/_PLACEHOLDER-REPLACEMENT.md`. PowerShell-Command:
   ```powershell
   $handle = "deinhandle"
   Get-ChildItem -Recurse -Include *.md,*.mdc | ForEach-Object {
     (Get-Content $_) -replace 'YOUR-GH-HANDLE', $handle | Set-Content $_
   }
   ```
   Verify mit `Select-String -Path "**/*.md" -Pattern "YOUR-GH-HANDLE"` (muss leer sein).

2. **Demo-GIF aufnehmen** — 15-25s Screencap, save zu `assets/hero.gif`. README hat TODO-Marker oben. Empfohlenes Tool: ScreenToGif (Windows). Inhalt: Cursor öffnet, lädt `.cursorrules`, User fragt "plan a B2B SaaS for HR teams", Cursor erwähnt Idempotency/RLS/Audit-Log die der User nicht getippt hat.

3. **GitHub-Repo + Push:**
   ```powershell
   gh repo create vibecodingisold --public --source . --description "The missing step between Context Engineering and AI Planning."
   git push -u origin main
   git tag -a v1.0.0 -m "V1.0 — initial public release"
   git push --tags
   ```

4. **Launch-Sequenz** — `launch-posts/launch-checklist.md`. Tue-Thu 9-11am Eastern, HN zuerst, 60min warten, X-Thread, LinkedIn, Reddits gestaffelt.

5. **Comment-Watch** — erste 4h post-HN sind kritisch. `launch-posts/comment-response-templates.md` hat 5 vorgefertigte Antworten.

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

# Maintainer Guide — vibecodingisold

> **Cookbook für jede typische Maintenance-Aufgabe.**
> Brain-Terminal liest diese Datei wenn Yusuf eine Aufgabe nennt, die in diese Patterns fällt.
> Externe Maintainer (V2+) lesen sie als Onboarding.

---

## Inhalt

1. Bug in einem Item fixen
2. Neues Item hinzufügen
3. Item entfernen / deprecaten
4. Numerical Contract ändern
5. Quelle / Citation aktualisieren
6. Neue Rolle hinzufügen (V2-Pattern)
7. Neues Project-Profile hinzufügen
8. Profile-Filter aktualisieren
9. Integration aktualisieren (Cursor / Claude Code / Cline / Aider / Prompt)
10. Master-Template regenerieren
11. Adversarial-Review einer Änderung
12. Versioning / Tagging / Changelog
13. Issue-Triage
14. PR-Review
15. V1.x-Patch-Release-Workflow
16. V2-Major-Release-Workflow

---

## 1. Bug in einem Item fixen

**Trigger:** Yusuf oder externer User meldet ein Item-Problem (falsche Quelle, kompiliert nicht, falsche Fail-Story, halluziniertes URL).

**Schritte:**
1. Identifiziere die Role-File (`core/roles/<role>.md`) und Item-Nummer
2. Lies das Item komplett, lies seine Cross-References
3. Lies die Sources — verifiziere ob die Beschwerde stimmt
4. Wenn Bug bestätigt:
   - Edit das Item in der Role-File (alle 9 Felder berücksichtigen)
   - Wenn Numerical-Contract betroffen → siehe Workflow 4
   - Wenn Quellen geändert → updaten in `<role>.md_sources.md`
   - Cross-References (`_cross-references.md`) prüfen ob betroffen
   - Profile-Files prüfen — wenn das Item dort gelistet ist, dort auch nachziehen
   - PLAN-REQUIREMENTS.template.md → wenn nur Item-Body geändert: nicht regenerieren, nur die 3-Zeilen-Summary patchen falls grobe Verschiebung. Wenn major Change: siehe Workflow 10.
   - Integrations prüfen — `.cursorrules` / `.clinerules` / `CONVENTIONS.md` haben oft komprimierte Versionen → propagieren

5. Verify mit `git diff` dass Numerical Contracts nicht versehentlich gebrochen sind
6. Commit mit Format: `fix(<role>): <item N> — <kurze Beschreibung>`

**Beispiel-Commit:**
```
fix(security): Item 1 — Argon2id memoryCost from 19456 to 46080

OWASP ASVS 5.0 raised the recommended memoryCost; older value was
no longer aligned with v5.0 baseline. Re-anchored to ASVS V6.4.1.

Sources updated. No numerical-contract or cross-reference impact.
```

---

## 2. Neues Item hinzufügen

**Trigger:** Adversarial-Review oder Eigennutzung-Gap zeigt neue Lücke.

**Decision:** Mandatory / Conditional / Flag-and-Defer? Trigger? Welcher Role-File?

**Pattern:**
- Wenn 1 neues Item → inline append durch Brain
- Wenn 3+ neue Items in 1 Role → Subagent (Re-Brief-Pattern aus Phase 3.5)
- Wenn 5+ Items über mehrere Roles → Wave (mehrere Subagents parallel + Adversarial-Review)

**Schritte:**
1. Item-Number-Vergabe: nächste freie Sequenz in der Role-File (Mandatory hat numerische IDs, Conditional `C<N>`, Flag-and-Defer `F<N>` — siehe database.md als Beispiel)
2. 9-Felder-Template aus `.planning/worker-briefings/_shared/item-template.md` befolgen
3. ≥2 Tier-1-Quellen aus `.planning/worker-briefings/_shared/source-tier-index.md`
4. AI-failure-mode-Feld muss LLM-spezifisch sein (eine der 7 Kategorien aus `anti-patterns.md`)
5. Resume-Marker `<!-- ITEM-N COMPLETE -->`
6. Frontmatter-Counts updaten (`items_total`, `mandatory_count`, etc.)
7. `<role>.md_sources.md` updaten
8. `_cross-references.md` updaten falls Item Cross-Refs hat
9. Profile-Files prüfen — gehört das Item in welche Profile?
10. Integrations: für jede der 5, prüfen ob das Item dort einziehen sollte (high-leverage = ja, niche = nein)
11. PLAN-REQUIREMENTS.template.md: 3-Zeilen-Summary in der entsprechenden Role-Section einfügen
12. Commit: `feat(<role>): item N — <name>`

---

## 3. Item entfernen / deprecaten

**Trigger:** Item ist redundant geworden, falsch, oder durch besseren Item ersetzt.

**Wichtig:** Items werden NICHT physisch entfernt (würde alle Item-Nummern verschieben → Cross-Reference-Hölle). Stattdessen:

- Heading bleibt: `### Item N — [Name] (DEPRECATED in V1.x)`
- Body wird zu einem Cross-Reference-Stub:
  ```
  **DEPRECATED 2026-05-15.** This item was replaced by Item M / merged into Item K.
  See [other item] for current guidance.
  
  <!-- ITEM-N DEPRECATED -->
  ```
- Frontmatter-Counts bleiben unverändert (deprecated zählt noch)
- In Profile-Files: das Item entfernen aus aktiven Listen
- In Integrations: das Item entfernen aus Rules/Conventions
- In PLAN-REQUIREMENTS.template.md: Summary durch Deprecation-Notice ersetzen

Genau dieses Pattern wurde in qa.md Items 38+39 angewendet (Cross-Reference-Stubs).

---

## 4. Numerical Contract ändern

**Trigger:** Eine der 8 Numerical Contracts (siehe `_conflict-resolutions.md`) muss geändert werden.

**Hoch-Risiko-Workflow:**
1. **PRÜFEN:** ist die Änderung wirklich nötig? Numerical Contracts wurden Brain-side decided, Änderung sollte echte Begründung haben (RFC-Update, neue Tier-1-Quelle, gemessene Production-Realität).
2. Edit `_conflict-resolutions.md` zuerst — die Tabelle ist die Source-of-Truth
3. Grep über alle Files nach dem alten Wert: `grep -rn "<old-value>" core/ integrations/`
4. Edit jede Stelle. Pflicht: alle Files in der Contracts-Tabelle.
5. Verify: `grep -rn "<old-value>"` muss leer sein (außer in `_conflict-resolutions.md`-History wenn explizit dokumentiert)
6. Commit mit Format: `contract: <name> from <old> to <new>`

---

## 5. Quelle / Citation aktualisieren

**Trigger:** URL ist 404, paywall changed, Quelle wurde gemoved.

**Schritte:**
1. Verify mit WebFetch dass die alte URL wirklich tot ist
2. Finde die ersetzende URL — entweder canonical URL der gleichen Quelle, oder gleichwertige Tier-1-Quelle
3. Edit alle Vorkommen in der Role-File (auch wenn das Item sie mehrfach zitiert)
4. Edit `<role>.md_sources.md`
5. Wenn die Quelle in mehreren Role-Files zitiert ist, alle updaten
6. Commit: `cite(<role>): replace dead URL — <source name>`

**Hard Rule:** Niemals eine tote URL halluzinieren-fixen. Wenn keine ersetzende Quelle gefunden wird → das Item flagged für Brain-Review.

---

## 6. Neue Rolle hinzufügen (V2-Pattern)

**Trigger:** V2-Build, neue Senior-Engineering-Rolle gewünscht (Mobile-Engineer, ML-Engineer, UX-Designer, Compliance-Officer, Cost-Engineer).

**Pattern:** Phase-1-Wiederholung aus dem Original-Build.

1. Brain schreibt Worker-Briefing in `.planning/worker-briefings/<role>.md` (siehe existierende 7 als Template)
2. Identity-Anchor in `_shared/identity-anchors.md` ergänzen
3. Source-Tier-Index ggf. erweitern wenn neue Tier-1-Quellen relevant
4. Yusuf startet Terminal mit `claude --dangerously-skip-permissions`, lädt das Briefing
5. Worker produziert `core/roles/<role>.md` + `<role>.md_sources.md` + `<role>.md_verification.md`
6. Brain-Quality-Gate-Review wie Phase 2
7. Adversarial-Review-Subagent für die neue Rolle
8. Profile-Files updaten — welche Profile aktivieren die neue Rolle?
9. Master-Template regenerieren (Workflow 10)
10. Integrations updaten — pro Tool eine neue Section
11. Major-Version-Bump (V2.0.0)

---

## 7. Neues Project-Profile hinzufügen

**Trigger:** User-Feedback zeigt einen unter-served Project-Type.

**Schritte:**
1. Brief-Subagent mit Profile-Template (analog zu existierenden 6 in `core/profiles/`)
2. Subagent filtert die 314 Items basierend auf Profile-spezifischen Triggers
3. Subagent dokumentiert "Conditional NOT triggered" Section ehrlich
4. Brain-Review: ist die Filter-Logik konsistent mit anderen Profilen?
5. Master-Template + Integrations updaten — neue Profile-Option in Quickstart, in Cursor-Profile-Loaders, etc.
6. Minor-Version-Bump (V1.1.0)

---

## 8. Profile-Filter aktualisieren

**Trigger:** Ein Item wurde geändert und muss in andere/zusätzliche Profile aufgenommen werden, ODER ein Profile-Trigger hat sich geändert.

**Schritte:**
1. Identifiziere alle betroffenen Profile-Files
2. In jedem: Item-Eintrag hinzufügen/entfernen aus aktiver Liste
3. `mandatory_items_count` Frontmatter updaten
4. README-Tabelle prüfen ob Counts konsistent
5. PLAN-REQUIREMENTS.template.md: Profile-spezifische Sections (falls vorhanden) updaten
6. Commit: `profile(<name>): adjust filter for item <ref>`

---

## 9. Integration aktualisieren

**Trigger:** Tool-Format-Update (z.B. Cursor wechselt von `.cursorrules` zu nur `.cursor/rules/*.mdc`), oder ein Item wurde geändert das in einer Integration-Distillation auftaucht.

**Pro Tool unterschiedlich:**

### Cursor
- Edit `integrations/cursor/.cursorrules` (legacy) UND betroffene `.mdc` Files unter `integrations/cursor/.cursor/rules/`
- Frontmatter der `.mdc` Files prüfen
- README updaten falls Format-Change

### Claude Code Skill
- `integrations/claude-code-skill/SKILL.md` — Frontmatter-Description ist API zur Skill-Discovery, sehr vorsichtig ändern
- Templates in `templates/` — `${VAR}` Platzhalter beibehalten

### Cline
- `.clinerules` UND `custom-instructions.md` separat updaten
- `profile-loaders/` × 6 prüfen

### Aider
- `CONVENTIONS.md` (universal) UND `profile-variants/CONVENTIONS-<type>.md` × 6
- `aider-prompts/` ist mostly stable, selten ändern

### Plain Prompt
- `init-requirements-compact.md` — flagship, vorsichtig
- `init-requirements-full.md` — automatisch synced wenn Master-Template regeneriert
- `profiles/` × 6 + `audit-existing-spec.md` + `quick-check.md` separat

**Faustregel:** kleine Item-Updates → inline. Große Format-Migrations → Subagent.

---

## 10. Master-Template regenerieren

**Trigger:** Substantielle Änderung in Role-Files (≥10 Items neu/geändert) oder strukturelle Änderung.

**Pattern:** Phase-4-Pattern wiederholen.

1. Subagent mit Briefing analog zu Phase 4 Part 2
2. Input: alle 7 Role-Files + `_conflict-resolutions.md` + `_cross-references.md` + `anti-patterns.md`
3. Output: neue `core/PLAN-REQUIREMENTS.template.md`
4. Inkrementelles Schreiben PFLICHT (Watchdog-Risk)
5. Brain-Review: Item-Count-Verification (counts müssen Role-File-Counts entsprechen)
6. Profile-Files NICHT regenerieren — die haben eigene Source-of-Truth-Logik

---

## 11. Adversarial-Review einer Änderung

**Trigger:** V1.x-Wave mit ≥3 neuen Items, oder bei jeder V2-Phase.

**Pattern:** Phase-3-Pattern.

1. Subagent mit Briefing analog zum ursprünglichen `core/_adversarial-gaps.md` Job
2. Output: gaps + conflicts + misplacements + citation-checks
3. Brain decides: welche Findings → Re-Briefs, welche → akzeptierbare Gaps in Roadmap

---

## 12. Versioning / Tagging / Changelog

**Schema:** SemVer.
- **Patch (V1.0.X):** Bug-Fixes in Items, Quellen-Updates, Format-Polish, Citation-Refresh
- **Minor (V1.X.0):** Neue Items, neue Profile, neue Integrations, V2-Roadmap-Items die früher landen
- **Major (V2.0.0):** Neue Rollen, breaking changes in Item-Format, Master-Template-Restructure

**Tagging:**
```bash
git tag -a v1.0.1 -m "V1.0.1 — citation refresh + ASVS 5.0 alignment"
git push --tags
```

**Changelog:** `CHANGELOG.md` (TODO: für V1.1 anlegen, derzeit nicht im Repo). Format: keep-a-changelog.com.

**Pro Version: Launch-Post zu X/LinkedIn/Reddit** mit dem dokumentierten Cadence aus `launch-posts/post-launch-cadence.md`.

---

## 13. Issue-Triage

**Klassifikation pro Issue:**

| Type | Action | Time-Budget |
|---|---|---|
| Bug in Item-Body | Workflow 1 | 1-3h |
| Halluzinierte / dead URL | Workflow 5 | 30min |
| Vorgeschlagenes neues Item | Workflow 2 (wenn akzeptiert) | 2-4h |
| Vorgeschlagene neue Profile | V1.x oder V2 (Roadmap-Decision) | Diskussion |
| Vorgeschlagene neue Rolle | V2 (Workflow 6) | Diskussion |
| "Why not OWASP/12-Factor?" | Stock-Antwort aus `launch-posts/comment-response-templates.md` Archetype B | 5min |
| "This is too much" | Stock-Antwort Archetype C | 5min |
| Tool-Integration-Bug | Workflow 9 | 1-2h |
| Out-of-Scope | Gracious-decline, Pointer auf Roadmap | 5min |

**Anti-Patterns bei Issue-Response:**
- Defensive posturing
- Verleugnung des Bugs
- Versprechen zu fixen ohne Time-Budget
- Stock-Antwort einfügen ohne dass sie wirklich passt

---

## 14. PR-Review

**Quality-Gates für externe PRs:**

1. **Format:** 9-Felder-Template eingehalten?
2. **Quellen:** ≥2 Tier-1, keine halluzinierten URLs (Spot-Check)
3. **AI-failure-mode:** LLM-spezifisch, nicht generic?
4. **Cross-References:** mit anderen Items konsistent?
5. **Numerical Contracts:** nicht versehentlich gebrochen?
6. **Profile-Files:** falls Item-Add, in welche Profile gehört es?
7. **Integration-Propagation:** falls high-leverage Item, in `.cursorrules` / `CONVENTIONS.md` propagiert?
8. **Test:** Code-Beispiel kompiliert?

**Bei Fail:** PR-Comment mit konkreter Fix-Anweisung, nicht selbst nachbessern (würde dem Contributor das Lernen rauben).

---

## 15. V1.x-Patch-Release-Workflow

**Trigger:** Sammlung an Patches/kleinen Items hat sich akkumuliert (typisch alle 4-8 Wochen).

1. Open Items aus `STATE.md` durchgehen
2. `gaps.md` (Eigennutzung) konsolidieren — was ist V1.x-Material?
3. Mini-Wave: 2-4 Patches als Subagents oder inline
4. Adversarial-Review wenn ≥3 substantive Items
5. Master-Template regenerieren wenn nötig
6. Integrations propagieren
7. CHANGELOG-Eintrag
8. Tag `v1.0.X`, push
9. Mini-Launch-Post (X-Thread + LinkedIn) — kurz, "v1.X is out, here's what changed"

---

## 16. V2-Major-Release-Workflow

**Trigger:** Feature-Größe erreicht (neue Rolle ODER fundamentaler Restructure).

**Phase-Plan analog zum V1-Build aber kleiner:**

1. **V2 Foundation:** PROJECT-V2.md, ROADMAP-V2.md, neue Worker-Briefings für neue Rollen
2. **V2 Tiefe-Recherche:** Terminal-Worker pro neuer Rolle
3. **V2 Brain-Review** + Adversarial
4. **V2 Synthesis:** Master-Template komplett regenerieren, Profile-Files updaten oder splitten
5. **V2 Distribution:** alle 5 Integrations updaten
6. **V2 Migration-Doku:** für V1-User die upgraden
7. **V2 Launch-Wave:** neuer HN-Post, neue Reddit-Welle

V2-Build wird vermutlich 30-50% kleiner als V1 (Foundation existiert, Methodologie eingespielt).

---

## Wenn ein Workflow hier nicht passt

Brain entscheidet ad-hoc, dokumentiert die Entscheidung in `_decisions.md` (anlegen wenn nicht existiert), erweitert dieses Cookbook beim nächsten ähnlichen Task.

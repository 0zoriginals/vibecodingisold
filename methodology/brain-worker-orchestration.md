# Brain-Worker Orchestration für AI-Coding Projekte

> **Eine universelle Methodik für maximalen Output bei komplexen Multi-Phase-Software-Tasks**
>
> Zielgruppe: Entwickler, Founder und Teams, die mit AI-Coding-Tools (Claude Code, Cursor, Cline, Aider, etc.) Projekte bauen, deren Umfang ein einzelnes Chat-Window sprengt — Research-Projekte, Multi-Rollen-Knowledge-Bases, große Refactors, Migration-Audits, Production-Readiness-Reviews.
>
> Diese Datei ist standalone lesbar und Skill-konvertierbar. Sie erklärt nicht ein konkretes Projekt, sondern das **Pattern**.

---

## 0. TL;DR

Komplexe AI-Coding-Tasks, die in einem einzelnen Chat-Fenster nicht qualitativ erledigt werden können (zu viel Context, zu viele parallele Sub-Tasks, zu hohe Token-Konzentration), werden in eine **Brain-Worker-Architektur** zerlegt:

- **Brain** (1 Hauptterminal, immer der stärkste verfügbare Reasoning-Modus, z. B. Opus): denkt, plant, briefed Worker, reviewt Outputs, konsolidiert. **Schreibt selbst keinen Production-Output**.
- **Worker** (mehrere Terminals oder Subagents): bekommen je ein **self-contained Briefing**, arbeiten autonom mit `--dangerously-skip-permissions` (oder Subagent-Permission-Inheritance), liefern strukturierte Markdown-Artefakte zurück.

Drei Architektur-Pfade existieren (Pure Subagent, Hybrid, Pure Terminal). **Hybrid ist Default** für Tasks mit Multi-Rollen-Tiefe.

Die Methodik steht oder fällt mit:

1. **Rigide Worker-Briefings** (identisches Template, harte Mindest-Anforderungen)
2. **Inkrementelles Schreiben** (Worker schreiben Output-Files inkrementell, nicht erst am Ende)
3. **Quality-Gates** (vor Akzeptanz: Format, Vollzähligkeit, Quellen, Verifikation)
4. **Resume-Marker** (Recovery bei Worker-Crash ohne Re-Run-from-Scratch)
5. **Brain-Review zwischen Phasen** (kein Vermischen von noch-nicht-validierten Outputs in nachfolgende Phasen)

---

## 1. Das Problem, das diese Methodik löst

### 1.1 Symptom-Ebene

Jeder kennt diese Failure-Modes bei AI-Coding-Tools mit komplexen Tasks:

- **Context-Window-Erschöpfung mitten im Task** — Modell vergisst frühere Anforderungen
- **Output-Qualitäts-Drift** — Item 1 ist exzellent recherchiert, Item 30 ist generisch
- **Halluzinierte Quellen** — wenn das Modell unter Druck Tokens sparen will
- **Schlecht parallelisierte Arbeit** — zwei Sub-Tasks, die unabhängig sind, laufen sequentiell und brauchen 2× so lange
- **Verlust bei Crash** — eine Stunde Arbeit weg, weil Session abgestürzt ist
- **Inkonsistente Outputs zwischen Sub-Tasks** — Rolle A hat 30 Items im Format X, Rolle B hat 12 in Format Y

### 1.2 Ursachen-Ebene

Diese Symptome haben **drei strukturelle Ursachen**:

1. **Token-Konzentration:** Ein einzelner Modell-Run muss gleichzeitig planen, recherchieren, schreiben, reviewen — die Rolle des PMs und des Engineers gleichzeitig. Das ist kognitiv überladen, selbst für Frontier-Modelle.

2. **Fehlende Briefing-Disziplin:** AI-Tools werden mit schwammigen Prompts gefüttert ("recherchiere Production-Readiness"). Ohne rigide Format-Anforderungen drift der Output naturgemäß.

3. **Fehlende Recovery-Architektur:** Wenn ein Sub-Task crasht oder schlecht ausfällt, gibt es kein "lies den letzten Sicherheitsstand und mache dort weiter" — typisch wird from-scratch neu gestartet, was Tokens verbrennt und User frustriert.

### 1.3 Die Lösung in einem Satz

**Trenne das Denken (Brain) vom Tun (Worker), gib jedem Worker ein präzises Briefing mit identischem Output-Format, lass Worker inkrementell in Files schreiben, und reviewe vor Phasen-Übergang.**

---

## 2. Kern-Konzept: Brain vs. Worker

### 2.1 Brain — die Rolle

Das Brain-Terminal ist der **Architekt und Reviewer**. Es hat folgende Aufgaben:

- **Strategie & Scope:** Was wird gebaut? Welche Phasen? Welche Worker?
- **Briefing-Erstellung:** Jeder Worker bekommt ein Markdown-File mit präzisen Anweisungen.
- **Worker-Orchestrierung:** Welche Worker laufen parallel? Welche sequentiell? Welche Abhängigkeiten?
- **Quality-Gates:** Worker-Output gegen Mindest-Standards prüfen, bevor er in nachfolgende Phasen fließt.
- **Konflikt-Resolution:** Wenn zwei Worker widersprüchliche Ergebnisse liefern → Brain entscheidet.
- **Konsolidierung:** Final Synthesis aller Worker-Outputs in das Master-Artefakt.

**Was das Brain NIE tut:**

- Production-Code schreiben
- Tiefe Recherche selbst durchführen (gehört zu Workern)
- Detail-Implementation (gehört zu Workern)

Grund: Wenn das Brain selbst Tiefe-Arbeit macht, ist sein Context-Window erschöpft, und es kann nicht mehr sauber konsolidieren oder Konflikte erkennen. Brain hält sein Context-Window **clean für strategische Entscheidungen**.

### 2.2 Worker — die Rolle

Ein Worker ist eine **isolierte AI-Instanz** mit folgenden Eigenschaften:

- Eigenes Context-Window (typisch 200k-1M, je nach Modell und Setup)
- Eigene Tool-Verfügbarkeit (Read, Write, Edit, Bash, WebSearch, WebFetch, etc.)
- **Self-contained Briefing:** Worker liest nur sein Briefing-File und kennt sonst keinen Conversation-State
- Schreibt sein Output-Artefakt direkt an einen vorgegebenen Pfad
- Liefert am Ende einen kurzen Status-Report zurück, **nicht den vollen Output**

**Worker können sein:**

- Ein **separates Terminal-Fenster** mit `claude --dangerously-skip-permissions` (oder Cursor Composer in Agent-Mode, Cline-Session, etc.)
- Ein **Subagent-Call** innerhalb der Brain-Session (z. B. Claude Code's `Agent`-Tool)

Beide sind valid; sie haben unterschiedliche Trade-offs (siehe Abschnitt 3).

### 2.3 Warum die Trennung kritisch ist

Drei Gründe, warum Brain und Worker getrennte Context-Windows haben müssen:

1. **Context-Hygiene:** Ein Worker, der eine Rolle (z. B. "Security Engineer Mandatory Items") tief recherchiert, verbrennt 500k-1M Tokens. Wenn das im Brain-Context passieren würde, hätte das Brain keinen Platz mehr für die anderen 6 Rollen plus Konsolidierung.

2. **Isolation von Drift:** Wenn Worker A halluziniert oder driftet, kontaminiert das nicht Worker B. Bei Single-Window-Arbeit kontaminieren falsche Annahmen aus früherem Output spätere Tasks.

3. **Parallelität:** Mehrere Worker können gleichzeitig laufen, wenn sie unabhängig sind. Single-Window kann nur sequentiell.

---

## 3. Drei Architektur-Pfade

### 3.1 Pfad A — Pure Subagent

**Setup:** Brain-Session startet alle Worker als Subagent-Calls innerhalb der eigenen Session (z. B. `Agent`-Tool in Claude Code). Subagents schreiben Files, Brain reviewt, alles in einer Session.

**Stärken:**

- **Stabilität:** Wenn Subagent failt, restartet Brain ihn sofort mit Re-Brief, kein User-Eingriff nötig.
- **Konsistenz:** Alle Subagents laufen mit identischen Tool-Defaults, identischer Permission-Mode, gleichem Modell.
- **Aufwand:** User muss nur "ja, starte" sagen.
- **Realtime-Quality-Gates:** Brain sieht Output direkt nach Subagent-Ende, kann sofort Re-Brief auslösen.

**Schwächen:**

- **Begrenzte Tiefe pro Worker:** Subagent-Context-Window typisch ~200k, davon viel für Briefing/Tools weg. Effektiv 100-150k für Recherche — knapp für tiefe Multi-Quellen-Recherche.
- **Worker-Timeout-Risk:** Subagents haben implizite Zeit-Limits (typisch 5-30 Min). Lange Recherche bricht ab.
- **Crash-Pattern:** Wenn Brain-Session crasht, sind laufende Subagents weg, ihr Zwischenstand auch (außer sie haben in Files geschrieben).
- **Token-Konzentration:** Alle Tokens laufen über das Brain-Konto. Hohe Spike-Last.

**Wann Pfad A optimal ist:**

- Tasks mit kurzen, deterministischen Sub-Steps (Konsolidierung, Format-Konvertierung, Adversarial-Review nach Existing-Outputs)
- Wenn User keinen manuellen Aufwand investieren will
- Wenn Recovery-Latenz wichtiger ist als Output-Tiefe

### 3.2 Pfad B — Hybrid (Empfohlener Default)

**Setup:**

- **Brain:** macht Foundation-Arbeit selbst inline (Repo-Setup, Templates, Briefing-Files)
- **Tiefe-Research-Phasen:** echte separate Terminal-Worker mit `--dangerously-skip-permissions`
- **Konsolidierungs-/Adversarial-/Integrations-Phasen:** Subagents (kürzer, deterministischer)

**Stärken:**

- **Maximale Output-Tiefe:** Jeder Tiefe-Worker nutzt sein volles Context-Window für einen einzigen Task
- **Crash-Resilienz:** Worker-Outputs liegen in Files, Brain-Session-Crash ist nicht-kritisch
- **Token-Verteilung:** Worker haben eigene Token-Budgets, Brain trägt nur Konsolidierung
- **Echtes `--dangerously-skip-permissions`:** Worker laufen mit voller Autonomie ohne Permission-Prompts

**Schwächen:**

- **Konsistenz-Risk:** Verschiedene Terminals können verschiedene Modelle, CLAUDE.md-States oder Settings haben → Drift
- **Setup-Aufwand:** User muss N Terminal-Fenster öffnen und starten (5-10 Min)
- **Review-Latenz:** Brain reviewt erst nach "alle fertig"-Signal, nicht in Echtzeit

**Wann Pfad B optimal ist:**

- Multi-Rollen-Knowledge-Bases (jede Rolle braucht echte Recherche-Tiefe)
- Long-Running-Recherche (mehrere Stunden pro Sub-Task)
- Wenn maximaler Output-Wert das oberste Ziel ist
- Wenn Token-Verteilung über mehrere Konten/Sessions hilfreich ist

### 3.3 Pfad C — Pure Terminal

**Setup:** Alles läuft in separaten Terminals. User orchestriert manuell. Brain ist nur Konsolidierungs-Schicht ganz am Ende.

**Stärken:**

- **Maximale Token-Verteilung**
- **Maximale Worker-Autonomie**
- **Brain-Crash hat null Impact**

**Schwächen:**

- **Hoher User-Aufwand:** alle Phasen-Übergänge manuell
- **Keine Inter-Phasen-Quality-Gates:** Sammel-Review am Ende, viele Re-Briefs gleichzeitig
- **Konsistenz-Risk maximal**

**Wann Pfad C optimal ist:**

- Wenn der User selbst Senior genug ist, die Quality-Gates manuell zu fahren
- Wenn das Projekt wirklich unabhängige Streams hat, die nicht aufeinander aufbauen
- Selten optimal — meist ist Hybrid besser

### 3.4 Entscheidungs-Heuristik

```
Frage 1: Brauchen die einzelnen Sub-Tasks tiefe Recherche (>30 Min, >500k Tokens)?
  → Ja: Pfad B oder C (kein Subagent-Pfad)
  → Nein: Pfad A reicht

Frage 2: Sind die Sub-Tasks parallelisierbar (>3 unabhängige Streams)?
  → Ja: Pfad B oder A (parallel-fähig)
  → Nein: Single-Stream reicht, vielleicht ohne Worker

Frage 3: Hat der User Zeit/Bereitschaft, Terminals manuell zu starten?
  → Nein: Pfad A
  → Ja, einmalig: Pfad B
  → Ja, kontinuierlich: Pfad C möglich

Default: Pfad B
```

---

## 4. Hybrid-Pattern im Detail

Nachfolgend der vollständige Hybrid-Workflow als Referenz-Implementation. Andere Pfade leiten sich daraus ab.

### 4.1 Phasen-Stack

```
┌─────────────────────────────────────────────────────────────┐
│ Phase 0: Foundation (Brain inline)                          │
│ - Repo-Setup, Lizenz, Skelett-Struktur                      │
│ - Item-Template (Pflichtfelder pro Output-Einheit)          │
│ - Quellen-Tier-Index                                        │
│ - Profil-Taxonomie                                          │
│ - Worker-Briefings (eines pro Tiefe-Worker)                 │
│ → Brain-Aufwand: 30-60 Min                                  │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ Phase 1: Tiefe-Recherche (N Terminal-Worker parallel)       │
│ - Jeder Worker recherchiert eine Rolle/Domain/Modul         │
│ - Schreibt inkrementell in vorgegebene Datei                │
│ - Pflicht-Felder pro Item, Mindest-Quellen-Anzahl           │
│ - Selbst-Verifikation am Ende                               │
│ → Worker-Aufwand: 3-8h pro Worker                           │
│ → User-Aufwand: 5-10 Min Terminal-Setup                     │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ Phase 2: Brain-Review (Brain inline)                        │
│ - Quality-Gates auf jeden Worker-Output                     │
│ - Re-Brief-Files für gefailte Worker                        │
│ → Brain-Aufwand: 1-2h                                       │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ Phase 3: Adversarial-Review (1 Subagent)                    │
│ - Konsumiert alle validierten Worker-Outputs                │
│ - Sucht Lücken, Konflikte, falsche Zitate                   │
│ - Output: gaps.md → wird in Phase 4 eingearbeitet           │
│ → Subagent-Aufwand: 2-4h                                    │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ Phase 4: Synthesis (1 Subagent)                             │
│ - Konsolidiert alle Outputs + Adversarial-Gaps              │
│ - Erstellt Master-Artefakt + Cross-Reference-Index          │
│ → Subagent-Aufwand: 2-3h                                    │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ Phase 5: Distribution-Layer (4-8 Subagents parallel)        │
│ - Tool-spezifische Formate (Cursor-Rules, Cline, Aider, …)  │
│ - Beispiele, Quick-Starts                                   │
│ → Subagent-Aufwand: 1-2h pro Format                         │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ Phase 6: Launch-Assets (1 Subagent)                         │
│ - README, Demo, Marketing-Drafts                            │
│ → Subagent-Aufwand: 3-4h                                    │
└─────────────────────────────────────────────────────────────┘
```

### 4.2 Wann ein Worker Terminal vs. Subagent ist

| Phase | Charakteristik | Worker-Type |
|---|---|---|
| 0 — Foundation | Schreibarbeit, kein Recherche-Tiefe nötig | Brain inline |
| 1 — Tiefe-Recherche | Multi-Stunden, Multi-Quellen, Tiefe-Tokens | **Terminal** |
| 2 — Review | Lese & Bewerte, wenig Tokens | Brain inline |
| 3 — Adversarial | Cross-Check, kürzer, deterministisch | Subagent |
| 4 — Synthesis | Konsolidierung, Format-Konvertierung | Subagent |
| 5 — Distribution | Tool-spezifische Re-Formatierung | Subagent (parallel) |
| 6 — Launch | Marketing/Doku | Subagent |

**Faustregel:** Wenn ein Worker mehr als 30 Min oder mehr als 300k Recherche-Tokens braucht → Terminal. Sonst → Subagent.

---

## 5. Worker-Briefing — universelles Template

Jeder Worker bekommt **eine** Markdown-Datei. Diese Datei muss self-contained sein — der Worker kennt keinen Conversation-State außer dem, was im Briefing steht.

### 5.1 Pflicht-Sektionen jedes Briefings

```markdown
# Worker-Briefing: [WORKER-NAME / DOMAIN]

## Identity
Du bist [konkrete Senior-Rolle, z. B. "Senior Database Architect mit 15 Jahren Erfahrung
in Postgres, MySQL und verteilten Systemen, Production-Background bei Stripe-Tier-Companies"].
Du bist KEIN generalistischer AI-Assistent. Du bewegst dich nur in deiner Domain.

## Mission
[Ein-Satz-Mission, was dieser Worker liefern muss.]

## Output-File
Du schreibst alle Outputs in: `[absoluter Pfad]`
Erstelle die Datei sofort am Anfang. Schreibe inkrementell, nicht erst am Ende.

## Output-Format (verbindlich)
[Exaktes Markdown-Template, das jedes Output-Item haben muss. Siehe 5.2]

## Mindest-Anforderungen
- Mindestens [N] Items
- Pro Item ALLE Pflicht-Felder gefüllt
- Pro Item mindestens [M] Tier-1-Quellen
- Inkrementelles Schreiben (Item-für-Item, nicht Batch am Ende)
- Nach jedem Item: Resume-Marker `<!-- ITEM-N COMPLETE -->`

## Erlaubte Quellen (Tier-1)
[Konkrete Liste — Engineering-Blogs, Standards, Bücher. Siehe Quellen-Tier-Index]

## Verbotene Quellen
- Generische Medium-Artikel
- Vendor-Whitepapers ohne unabhängige Validierung
- Reddit/HN-Kommentare als Primärquelle
- Andere AI-generierte Listicles
- Tutorials von Bootcamps

## Anti-Patterns die du vermeiden musst
[Domänen-spezifisch — was driftet bei dieser Art Output typisch ab]

## Self-Verification (Pflicht am Ende)
Schreibe parallel `[output-file]_verification.md` mit:
- Anzahl Items
- Pro Item: Format-Compliance (alle Pflichtfelder gefüllt? Ja/Nein)
- Pro Item: Quellen-Anzahl
- Identifizierte Schwächen / wo du dir unsicher warst

## Quellen-Logging (Pflicht parallel)
Schreibe parallel `[output-file]_sources.md` mit:
- Jede zitierte URL einmalig gelistet
- Pro Quelle: Welcher Tier, welche Items zitieren sie

## Resume-Mechanismus
Wenn du in einer Datei mit `<!-- ITEM-N COMPLETE -->` Markern an einer Stelle aufsetzen
sollst, lies die Datei, finde den letzten Marker, fahre dort fort. Schreibe nichts neu,
was bereits steht.

## Stop-Condition
Du bist fertig wenn:
- Mindest-Anzahl Items erreicht
- Verifikations-Datei geschrieben
- Quellen-Datei geschrieben
- Letzte Zeile der Output-Datei: `<!-- WORKER COMPLETE -->`

Liefere am Ende einen kurzen Status-Report (≤200 Wörter): wie viele Items,
welche Quellen-Tiefe, welche Schwächen.
```

### 5.2 Item-Template (universell, anpassbar pro Domain)

```markdown
### [Item-Name]

**Was genau:** [Konkretes Pattern, Code-Snippet, Konfig — kein Schlagwort]

**Warum mandatory:** [Failure-Mode wenn weggelassen, mit konkretem Beispiel oder Postmortem]

**Mindest-Implementation:**
\`\`\`[language]
[Lauffähiger Code-Block oder Konfig-Snippet]
\`\`\`

**Failure-Modes der Mindest-Lösung:** [Wann bricht sie? Trigger zum Upgrade]

**Validierung:** [Konkreter Test-Case, Tool, Befehl, mit dem man verifiziert dass es wirkt]

**[Domain-spezifischer Failure-Mode]:** [Z. B. "Warum AI-Tools dies systematisch missen"]

**Quellen:**
- [Quelle 1 mit URL, Tier]
- [Quelle 2 mit URL, Tier]
- [Quelle 3 mit URL, Tier]

<!-- ITEM-N COMPLETE -->
```

### 5.3 Beispiel — gefülltes Briefing-File (Auszug)

```markdown
# Worker-Briefing: Database-Architect

## Identity
Du bist Senior Database Architect mit 15 Jahren Production-Erfahrung in Postgres,
MySQL, und verteilten Datenbanken. Du hast bei mindestens einem Series-B+ SaaS-Unternehmen
Schema-Migrations für 100M+ Row-Tabellen ohne Downtime durchgeführt. Du bewegst dich
ausschließlich in der Database-Domain — kein Frontend, kein Marketing, kein Generic-AI.

## Mission
Erstelle eine vollständige Liste der Mandatory-Items, die jeder Production-SaaS am
Database-Layer von Tag 1 implementieren muss, damit das Produkt skalierbar bleibt
und nicht in 6-12 Monaten gerefactored werden muss.

## Output-File
`<repo-root>/core/roles/database.md`

## Output-Format (verbindlich)
[wie in 5.2]

## Mindest-Anforderungen
- Mindestens 25 Mandatory-Items
- Mindestens 3 Conditional-Items (mit klarem Trigger)
- Pro Item alle 7 Felder gefüllt
- Pro Item mindestens 2 Tier-1-Quellen
- Code-Beispiele in TypeScript/Node + SQL/Postgres als Default-Stack
- Inkrementelles Schreiben

## Erlaubte Quellen (Tier-1)
- AWS Builders Library (insbesondere Caching, Sharding, Replication)
- Google SRE Book (insbesondere Ch. 22, 23, 26)
- Postgres-Dokumentation (offiziell)
- Engineering-Blogs: Stripe, GitHub, Discord, Notion, Figma, Linear, Shopify
- "Designing Data-Intensive Applications" (Kleppmann) Kapitel-Referenzen
- Official Drizzle / Prisma / TypeORM Docs für Migration-Patterns
- Brandur Leclair Blog (Postgres-Patterns)

## Verbotene Quellen
[Standard-Liste]

## Anti-Patterns die du vermeiden musst
- Vage Items wie "use indexes" — was genau, an welchen Stellen, mit welcher Strategie?
- Items die nur bei Big-Tech relevant sind — wir bauen für 1k-100k User Tier
- Code-Beispiele ohne lauffähige Imports/Setup
- Quellen-Mix aus Tier 4-5 ohne Tier-1-Anchor

## Self-Verification
[Standard-Anforderung]

## Quellen-Logging
[Standard-Anforderung]

## Stop-Condition
[Standard-Anforderung]
```

---

## 6. Quality-Gates — was Brain prüft, bevor ein Output akzeptiert wird

Quality-Gates sind nicht-verhandelbar. Wenn ein Worker-Output ein Gate nicht passiert, geht er **zurück an den Worker** mit einer konkreten Fix-Anweisung. Niemals einfach durchwinken oder selbst nachbessern — sonst etabliert sich Schlampigkeit.

### 6.1 Format-Gate

- Alle Pflicht-Felder pro Item gefüllt? (binär — fehlen Felder, fail)
- Korrekte Markdown-Syntax (Code-Blöcke geschlossen, Header-Hierarchie konsistent)?
- Resume-Marker nach jedem Item gesetzt?
- Verifikations- und Quellen-Datei vorhanden?

### 6.2 Vollzähligkeits-Gate

- Mindest-Item-Anzahl erreicht?
- Wenn drunter: explizite Lücken-Begründung im Output? (silent skip = fail)
- Mindest-Quellen-Anzahl pro Item erreicht?

### 6.3 Quellen-Validitäts-Gate

- Stichprobe von 5-10 Items: existieren die zitierten URLs noch?
- Stichprobe: Tier der Quelle korrekt klassifiziert?
- Mindest-Anteil Tier-1-Quellen erreicht (typisch ≥70 %)?
- Keine halluzinierten Quellen (Stichprobe-Test: zitierter Postmortem-URL existiert wirklich)?

### 6.4 Tiefe-Gate

- Sind die Items spezifisch oder schwammig?
  - Schwammig: "Use proper authentication" → fail
  - Spezifisch: "Use OAuth 2.1 PKCE flow with refresh-token rotation, store refresh tokens HttpOnly+Secure+SameSite=Strict, enforce 7-day max idle and 90-day absolute lifetime" → pass
- Sind Code-Beispiele lauffähig (Syntax-Check, Imports vorhanden)?
- Sind Failure-Modes konkret (mit Postmortem-Referenz oder $/User-Impact wo möglich)?

### 6.5 Konsistenz-Gate (cross-worker)

- Verwenden alle Worker dasselbe Item-Template?
- Sind Tier-Klassifikationen über Worker hinweg konsistent?
- Gibt es Konflikte zwischen Workern (z. B. Worker A sagt "X mandatory", Worker B sagt "X anti-pattern")?

### 6.6 Domain-Spezifisches Gate (für Vibe-Coding-Knowledge-Bases)

- Hat jedes Item ein "warum AI-Tools dies systematisch missen"-Feld?
- Ist das Failure-Mode-Feld nicht generic, sondern AI-Tool-spezifisch?

### 6.7 Re-Brief-Pattern

Wenn ein Gate fehlschlägt:

```markdown
# Re-Brief für [Worker-Name]

## Was fehlgeschlagen ist
[Konkrete Liste — welches Gate, an welchen Items]

## Was du jetzt tun musst
1. Lies dein bestehendes Output-File `[Pfad]`
2. Identifiziere die Items mit Marker [Liste der Item-Nummern]
3. Behebe die folgenden Probleme:
   - [Problem 1 spezifisch]
   - [Problem 2 spezifisch]
4. Setze in jedem reparierten Item den Marker `<!-- ITEM-N FIXED -->` zusätzlich zum COMPLETE-Marker
5. Aktualisiere die Verifikations-Datei

## Was du NICHT tun darfst
- Items von vorne neu schreiben, die bereits valid waren
- Format ändern für andere Items
- Schwammiger werden, um die Mindest-Anzahl zu halten
```

---

## 7. Stabilitäts-Mechanismen

Diese Mechanismen sind in jedem Briefing eingebaut. Sie sind die Differenz zwischen "schöne Idee" und "robuster Workflow".

### 7.1 Inkrementelles Schreiben

Worker MUSS jedes fertige Item sofort an die Output-Datei anhängen, nicht erst am Ende einen großen Block schreiben. Grund: Bei Crash, Timeout oder OOM ist alles bereits Geschriebene erhalten.

**Implementation im Briefing:**
> "Nach jedem fertigen Item: schreibe es sofort als Append an die Output-Datei. Setze danach den Resume-Marker. Erst dann fange das nächste Item an."

### 7.2 Resume-Marker

Nach jedem fertigen Item: `<!-- ITEM-N COMPLETE -->`. Bei Re-Start des Workers: das Briefing instruiert ihn, die Datei zu lesen, den letzten Marker zu finden, und dort fortzufahren.

**Effekt:** Ein bei Item 23 gecrashter Worker wird mit "lies dein Output, fahre nach letztem Marker fort" neugestartet — verbrennt nicht 23 Items neu.

### 7.3 Self-Verification

Worker schreibt parallel zur Output-Datei eine `_verification.md`, in der er **selbst** seine Compliance prüft. Macht Brain-Review effizienter — Brain prüft die Verifikation, nicht jedes Item einzeln.

**Implementation:**

```markdown
# Verification — [Worker-Name]
- Items total: 27 (Mindest: 25) ✓
- Items mit allen Feldern: 27/27 ✓
- Items mit ≥2 Quellen: 27/27 ✓
- Items mit Code-Beispiel: 27/27 ✓
- Schwächen ich selbst sehe:
  - Item 14 hat nur 2 Quellen, beide aus AWS Builders Library —
    nicht ideale Diversity, aber Item ist solide
  - Item 22 (Sharding) ist tief, aber ich habe keinen Postmortem
    für die spezifische Failure-Mode finden können — habe stattdessen
    Stripe Engineering Blog Post zum Allgemeinfall zitiert
```

Brain liest das zuerst — wenn Worker selbst Schwächen flaggt, ist das ehrlich; wenn Verifikation perfekt aussieht und Stichprobe Lücken zeigt, hat Worker geluxt → Re-Brief.

### 7.4 Quellen-Logging

Parallele `_sources.md`-Datei. Jede URL einmal. Macht es trivial, die Quellen-Validität zu prüfen (z. B. mit einem einfachen Script: alle URLs HEAD-requesten, 200er-Rate prüfen).

### 7.5 Crash-Recovery-Protokoll

Wenn Brain bemerkt, dass ein Worker nicht mehr weiterarbeitet (Timeout, kein neuer Marker seit X Min):

1. Brain liest Worker-Output-Datei
2. Brain identifiziert letzten Marker
3. Brain schreibt `[worker]_resume.md` mit:
   - "Du bist Worker X. Lies dein bestehendes Output `[Pfad]`. Letzter Marker: ITEM-N. Fahre ab Item N+1 fort. Anforderungen unverändert: [Briefing-Inhalt]."
4. User startet Worker mit dieser Resume-Datei neu

**Wichtig:** Resume-Briefing muss alle Original-Anforderungen enthalten (Format, Mindest-Anzahl, Quellen). Sonst driftet Worker.

### 7.6 Timeout-Schutz für Subagents

Bei Subagent-Pfaden: das Briefing instruiert "wenn du merkst, du läufst gegen Zeit-Limit, schreibe eine `_partial.md` mit Status, statt unvollständigen Output zu liefern". Brain kann dann mit Resume-Briefing fortsetzen.

### 7.7 Idempotenz von Re-Brief

Re-Briefs müssen idempotent sein: ein Worker, der zweimal denselben Re-Brief bekommt, produziert nicht doppelten Output, sondern erkennt seinen Stand und macht nur fehlende Arbeit. Dafür: Re-Brief verweist immer auf konkrete Item-Nummern, nicht "alles neu".

---

## 8. Failure-Modes & Recovery

Liste der typischen Failure-Modes und ihrer Recovery-Patterns.

### 8.1 Worker liefert zu wenig Items

- **Symptom:** 18 Items statt geforderter 25
- **Diagnose:** Worker hat zu früh aufgehört, oder Mindest-Anforderung nicht im Briefing-Frontmatter scharf genug
- **Recovery:** Re-Brief mit "ergänze 7 weitere Items mit Fokus auf [Lücke X, Y, Z]". Bestehende 18 nicht anfassen.

### 8.2 Worker halluziniert Quellen

- **Symptom:** Stichprobe zeigt: zitierter URL liefert 404, oder Inhalt der Quelle deckt Item nicht
- **Diagnose:** Worker hat unter Zeit-Druck Quellen erfunden
- **Recovery:** Re-Brief mit konkreten Item-Nummern, "verifiziere und ersetze Quellen". Plus Tightening: in zukünftigen Briefings expliziter Hinweis "halluzinierte Quellen sind sofortiger Output-Reject"

### 8.3 Worker driftet in Output-Format

- **Symptom:** Item 1-15 im 7-Felder-Format, Item 16-25 nur 4 Felder
- **Diagnose:** Context-Window-Erschöpfung, Worker fasst sich kürzer um Tokens zu sparen
- **Recovery:** Re-Brief mit konkreten Item-Nummern, "vervollständige fehlende Felder". Diagnose-Frage: war das Briefing zu lang? Wenn ja: in zukünftigen Briefings das Item-Template als separate Datei referenzieren statt inline-duplizieren

### 8.4 Worker-Output ist generisch / schwammig

- **Symptom:** Items wie "Use proper logging", "Configure firewall correctly"
- **Diagnose:** Worker hat sich nicht in Senior-Identity geankert
- **Recovery:** Re-Brief mit Identity-Verstärkung ("Du bist Senior X. Ein Generalist würde 'use proper logging' schreiben. Du schreibst 'use structured JSON logs with trace-id propagation, ship to OpenSearch with 30-day retention, alert on log-level=error rate >0.5% over 5min window'.")

### 8.5 Brain-Session crasht während Subagents laufen

- **Symptom:** Session weg, Subagent-Status unbekannt
- **Diagnose:** Subagents haben keinen User-Side-State
- **Recovery:** User startet neue Brain-Session, Brain liest Worker-Output-Files, identifiziert wo abgebrochen, neue Subagents für offene Tasks. Wichtig: Subagents schreiben **immer** in Files, niemals nur in Conversation-Output.

### 8.6 Zwei Worker liefern widersprüchliche Items

- **Symptom:** Worker A (Security) sagt "X mandatory", Worker B (DevOps) sagt "X anti-pattern"
- **Diagnose:** Domain-Grenzen unklar im Taxonomy-File, oder echte fachliche Spannung
- **Recovery:** Brain-Entscheidung. Konflikt explizit in `_conflicts.md` dokumentieren, mit Rationale wer recht hat. Adversarial-Phase soll solche Konflikte gezielt suchen.

### 8.7 Quality-Gate-Loop (Worker failt mehrfach)

- **Symptom:** 3× Re-Brief, immer noch Probleme
- **Diagnose:** Briefing ist strukturell unklar, oder Modell-Fit ist falsch
- **Recovery:** Stop. Brain analysiert das Briefing-File auf Schwächen. Möglich: Briefing in 2 kleinere Worker splitten. Oder anderes Modell für diesen Worker verwenden (z. B. Opus statt Sonnet bei besonders nuancierten Domains).

### 8.8 Tokens-Budget erschöpft mid-Phase

- **Symptom:** User sieht Rate-Limit oder Quota-Wall
- **Diagnose:** Token-Konzentration zu hoch
- **Recovery:** Pause. Brain wechselt von Subagent-Pfad auf Terminal-Pfad für nachfolgende Worker (verteilt Token-Last auf andere Sessions/Konten). Falls weitere Phasen anstehen: warten auf Reset oder externe Worker.

---

## 9. Konkretes Workflow-Beispiel — End-to-End

Beispiel: **Production-Readiness-Knowledge-Base mit 7 Engineering-Rollen**.

### Schritt 1 — Brain plant (Brain inline, ~30 Min)

Brain schreibt:

```
.planning/
├── PROJECT.md                          # Scope, Ziel, Deliverables
├── ROADMAP.md                          # 6 Phasen mit Deliverables
├── worker-briefings/
│   ├── architect.md                    # Briefing für Worker 1
│   ├── backend.md                      # Briefing für Worker 2
│   ├── database.md                     # Briefing für Worker 3
│   ├── security.md                     # Briefing für Worker 4
│   ├── devops.md                       # Briefing für Worker 5
│   ├── sre.md                          # Briefing für Worker 6
│   ├── qa.md                           # Briefing für Worker 7
│   └── _shared/
│       ├── item-template.md            # universelles Item-Format
│       ├── source-tier-index.md        # Tier-1/2/3-Quellen-Liste
│       └── identity-anchors.md         # Senior-Identity-Pattern
core/
├── roles/                              # Output-Verzeichnis
└── profiles/                           # Project-Type-Profile
```

### Schritt 2 — User startet Terminals (User-Aufwand, ~10 Min)

```powershell
# Terminal 1
cd <repo-root>
claude --dangerously-skip-permissions
> "Lies .planning/worker-briefings/architect.md und führe es exakt aus."

# Terminal 2-7: gleiches Pattern für andere Rollen
```

### Schritt 3 — Worker arbeiten (~3-8h, parallel)

Jeder Worker:

1. Liest sein Briefing
2. Liest `_shared/item-template.md` und `_shared/source-tier-index.md`
3. Erstellt Output-Datei mit Header
4. Recherchiert Item für Item
5. Schreibt jedes Item inkrementell mit Resume-Marker
6. Schreibt parallel `_sources.md`
7. Am Ende: schreibt `_verification.md` und `<!-- WORKER COMPLETE -->`

### Schritt 4 — User signalisiert "alle fertig"

User checkt nicht jeden Output, nur Existenz der `_verification.md` für jeden Worker. Wenn alle 7 da sind: "@brain alle 7 fertig".

### Schritt 5 — Brain reviewt (~1-2h)

Brain durchläuft Quality-Gates für jeden Worker:

1. Liest jeweils `_verification.md` zuerst
2. Stichproben-Test auf 3-5 Items pro Worker (Format, Quellen-Validität, Tiefe)
3. Cross-Worker-Konsistenz-Check
4. Bei Pass: `core/roles/<role>.md` als final markieren (z. B. via Frontmatter `status: validated`)
5. Bei Fail: Re-Brief-Datei schreiben, User startet entsprechenden Worker neu

### Schritt 6 — Adversarial (Subagent, ~3h)

Brain startet Subagent mit Briefing:
> "Du bist Adversarial-Reviewer. Konsumiere alle 7 Worker-Outputs. Suche: (a) fehlende Mandatory-Items, die Postmortems der letzten 5 Jahre suggerieren wären; (b) widersprüchliche Items zwischen Workern; (c) Items die im falschen Worker stehen sollten. Output: gaps.md."

### Schritt 7 — Synthesis (Subagent, ~2h)

Subagent mit Briefing:
> "Konsumiere alle 7 validierten Outputs + gaps.md. Erstelle (a) Master-Artefakt PLAN-REQUIREMENTS.template.md, (b) Cross-Reference-Index, (c) Profile-Specific Subsets pro Project-Type."

### Schritt 8 — Distribution (4 Subagents parallel, ~2h)

4 Subagents parallel:

- Cursor-Rules-Konvertierung
- Cline-Custom-Instructions-Konvertierung
- Aider-CONVENTIONS-Konvertierung
- Plain-Prompt-Templates

### Schritt 9 — Launch-Assets (Subagent, ~3h)

Final Subagent: README, Demo-GIF-Script, Marketing-Drafts.

**Total Wall-Clock:** 2-4 Tage bei aggressiver Parallelisierung.
**Total Brain-Aufwand:** ~3-4 Stunden (Foundation, Reviews, Konsolidierung).
**Total User-Aufwand:** ~30 Min (Terminal-Starts, "fertig"-Signale).

---

## 10. Anti-Patterns

Alle diese habe ich (oder andere Brain-Sessions) schon mal gemacht. Sie killen den Workflow.

### 10.1 Schwammige Briefings

**Pattern:** "Recherchiere Mandatory-Items für Security."
**Problem:** Worker driftet, Output ist generic.
**Fix:** Briefing mit rigidem Identity-Anker, Mindest-Item-Anzahl, Pflicht-Felder, Quellen-Tier, Anti-Patterns.

### 10.2 Brain macht Recherche selbst

**Pattern:** Brain hat "kurz" eine Sub-Recherche selbst gemacht.
**Problem:** Brain-Context-Window verbrannt, kann nicht mehr sauber konsolidieren.
**Fix:** Disziplin. Brain delegiert IMMER tiefe Recherche.

### 10.3 Worker schreibt erst am Ende

**Pattern:** Worker schreibt 3 Stunden lang, dann großer Output-Block.
**Problem:** Crash = alles weg.
**Fix:** Briefing zwingt inkrementelles Schreiben.

### 10.4 Quality-Gate übersprungen

**Pattern:** Brain sieht Output schaut OK aus, leitet weiter.
**Problem:** Lücken propagieren in nachfolgende Phasen, Synthesizer baut auf falschem Material.
**Fix:** Gates sind nicht-verhandelbar.

### 10.5 Zu viele Worker parallel

**Pattern:** 12 Worker gleichzeitig.
**Problem:** Brain kann 12 nicht reviewen, User kann 12 nicht orchestrieren.
**Fix:** Max 5-7 parallel. Wenn mehr nötig: in Wellen.

### 10.6 Worker-Briefings ohne Stop-Condition

**Pattern:** "Schreibe so viel du kannst."
**Problem:** Worker schreibt bis Token-Limit, Output unvollständig oder driftet am Ende.
**Fix:** Klare Stop-Condition (Mindest-Anzahl + Verifikation + COMPLETE-Marker).

### 10.7 Konfliktauflösung im Synthesizer

**Pattern:** Synthesizer entscheidet still, welcher Worker recht hat, wenn sie sich widersprechen.
**Problem:** Verloren geht die Diagnose: war es Domain-Grenzen-Problem oder echter fachlicher Konflikt?
**Fix:** Adversarial-Phase identifiziert Konflikte explizit, Brain entscheidet, Synthesizer dokumentiert.

### 10.8 README zuerst

**Pattern:** Brain schreibt schönen README zu Anfang.
**Problem:** README ist Marketing für etwas, das noch nicht existiert. Bias des Pitches drift in Inhalt.
**Fix:** README zuletzt, basierend auf was tatsächlich entstanden ist.

### 10.9 Single-Tool-Lock-In

**Pattern:** Output ist nur als Claude-Code-Skill nutzbar.
**Problem:** Halbiert Reichweite.
**Fix:** Tool-agnostische Markdown-Source-of-Truth, Tool-spezifische Layer obendrauf.

### 10.10 Ignorieren der Quellen-Disziplin

**Pattern:** Worker zitiert Reddit/Medium großzügig.
**Problem:** Output verliert Glaubwürdigkeit beim Senior-Reviewer.
**Fix:** Tier-1-Quellen-Liste im Briefing, Mindest-Quellen-Anzahl, Adversarial-Check auf Halluzinationen.

---

## 11. Konvertierung in einen wiederverwendbaren Skill

Diese Methodik ist Skill-konvertierbar. Im Folgenden: wie das geht für verschiedene Tool-Ökosysteme.

### 11.1 Claude Code Skill

Verzeichnis-Struktur:

```
.claude/skills/brain-worker-orchestration/
├── SKILL.md                            # Skill-Manifest
├── methodology.md                      # diese Datei (oder Pointer)
├── templates/
│   ├── worker-briefing.template.md
│   ├── item.template.md
│   ├── verification.template.md
│   └── re-brief.template.md
└── examples/
    ├── 7-roles-knowledge-base.md       # voll ausgearbeitetes Beispiel
    └── multi-module-refactor.md
```

`SKILL.md` Frontmatter:

```yaml
---
name: brain-worker-orchestration
description: Use when starting a complex multi-phase task that needs Brain-Worker
  separation — research projects with 5+ parallel sub-tasks, multi-role knowledge
  bases, large refactors, production-readiness audits. Sets up the phase architecture,
  briefing files, and quality gates.
---
```

Skill-Body:

1. Liest aktuelles Project-Scope
2. Schlägt Worker-Aufteilung vor (basierend auf Heuristik aus Abschnitt 3.4)
3. Generiert Briefing-Files in `.planning/worker-briefings/`
4. Generiert Quality-Gate-Checkliste für Brain-Review
5. Stellt Resume- und Re-Brief-Templates bereit

### 11.2 Cursor Rule

`.cursor/rules/brain-worker-orchestration.mdc`:

```markdown
---
description: Brain-Worker pattern for complex multi-phase tasks
globs: .planning/**, worker-briefings/**
alwaysApply: false
---

When user starts a complex task requiring multiple parallel sub-tasks
(>3 independent streams, >2 hours total work), apply Brain-Worker pattern:
[Embedded methodology summary + briefing template]
```

### 11.3 Cline Custom Instructions

In `.clinerules`:

```
[gleiche Embedded-Summary + Templates wie Cursor-Variante]
```

### 11.4 Aider Conventions

In `CONVENTIONS.md` im Projekt-Root:

```
For multi-phase work: split into Brain (planning) and Worker (execution) sessions.
Use template at templates/worker-briefing.template.md.
Apply quality gates from templates/quality-gates.md before phase transitions.
```

### 11.5 Plain-Prompt-Template (für jeden anderen LLM)

Eine `prompt-templates/start-brain-worker.md` mit copy-paste-ready Prompt:

```
You are a Brain orchestrator. Apply the Brain-Worker pattern to the following task:

[USER PASTES TASK]

Output:
1. Phase architecture (what runs sequential vs parallel)
2. Worker count recommendation
3. Briefing file content for each worker
4. Quality gates for each phase transition
5. Recovery patterns for typical failures
```

---

## 12. Anpassungs-Guide — Wann skaliert man die Methodik wie?

Die Methodik skaliert mit Task-Größe. Drei Kalibrierungs-Stufen:

### 12.1 Klein (1-3 Sub-Tasks, <2h Wall-Clock)

**Empfehlung:** Brain-Worker-Overhead nicht nötig. Inline arbeiten oder maximal 1-2 Subagents.

### 12.2 Mittel (3-7 Sub-Tasks, 2-12h Wall-Clock)

**Empfehlung:** Pfad A (Pure Subagent). Briefings als Inline-Prompts. Quality-Gates light (manuell pro Output).

### 12.3 Groß (7+ Sub-Tasks, >12h Wall-Clock, Multi-Domain-Tiefe)

**Empfehlung:** Pfad B (Hybrid). Volle Methodik wie in dieser Datei beschrieben.

### 12.4 Sehr groß (Multi-Tag, mehrere Domain-Experten-Outputs)

**Empfehlung:** Pfad B mit Phase-Splits. Ggf. mehrere Brain-Sessions über Tage hinweg, mit Vault/Markdown-Files als persistentem State.

### 12.5 Adaptierungs-Dimensionen

Die Methodik bleibt gleich, einzelne Dimensionen passen sich an:

| Dimension | Klein | Mittel | Groß | Sehr groß |
|---|---|---|---|---|
| Mindest-Items pro Worker | 5-10 | 10-20 | 20-30 | 30+ |
| Mindest-Quellen pro Item | 1 | 2 | 2-3 | 3+ |
| Adversarial-Phase | optional | optional | Pflicht | Pflicht |
| Self-Verification | optional | empfohlen | Pflicht | Pflicht |
| Cross-Reference-Index | nein | optional | Pflicht | Pflicht |
| Quellen-Logging | optional | empfohlen | Pflicht | Pflicht |
| Brain-Review zwischen Phasen | optional | empfohlen | Pflicht | Pflicht |

---

## 13. Praktische Tipps aus Erfahrung

### 13.1 Modell-Wahl pro Worker

- **Brain:** stärkstes verfügbares Reasoning-Modell (Opus, GPT-5-Reasoning, etc.)
- **Tiefe-Research-Worker:** stärkstes Modell mit Web-Tools, lange Context-Windows
- **Konsolidierungs-Subagents:** mittleres Modell reicht (Sonnet/Haiku-class) — Aufgabe ist deterministisch

### 13.2 Token-Budget-Management

- Worker-Briefings KURZ halten (<3000 Tokens), aber präzise
- Item-Templates als separate Datei, nicht inline duplizieren
- Worker-Output-Reports sind **Status**, nicht **Inhalt** — Inhalt ist in Files

### 13.3 Vault-Integration (wenn vorhanden)

- Output-Files in versioniertem Repo, nicht nur auf Desktop
- Briefing-Files auch versioniert — sie sind Teil der Methode
- Sessions zwischen Tagen: Brain liest Vault-State, statt Conversation-Memory zu erfordern

### 13.4 User-Aufmerksamkeit ökonomisch nutzen

- User soll nicht jeden Worker-Output lesen müssen
- User-Touch-Points: Terminal-Setup (1×), "fertig"-Signal (1× pro Phase), Final-Review (1× am Ende)
- Brain trägt die Detail-Last

### 13.5 Wenn ein Worker-Pfad scheitert

- **Nicht** denselben Pfad mit gleichem Briefing 3× neustarten
- Nach 2× Fail: Briefing analysieren, ggf. splitten, ggf. anderes Modell

### 13.6 Konsolidierungs-Hygiene

- Synthesizer nimmt **nur validierte** Worker-Outputs als Input
- Wenn ein Worker nicht durchs Gate kommt, wird er **nicht** in Synthesis eingebunden — eher Synthesis pausiert

### 13.7 Beispiel-Driven Briefings

- Wenn möglich, einem Worker ein Beispiel-Item im perfekten Format mitgeben (1-2 Stück)
- Worker hat dann konkretes Vorbild, nicht abstrakte Felder-Liste
- Achtung: das Beispiel sollte aus einer anderen Domain sein, damit Worker es nicht copy-pasted

---

## 14. Zusammenfassung — die wichtigsten Take-aways

1. **Brain ≠ Worker.** Trenne strategisches Denken von tiefer Ausführung. Brain reviewt, Worker tut.

2. **Hybrid (Pfad B) ist Default.** Foundation und Konsolidierung als Brain-Inline / Subagent. Tiefe Recherche als echte Terminal-Worker mit `--dangerously-skip-permissions`.

3. **Briefings sind das wichtigste Artefakt.** Rigide, identisches Format, harte Mindest-Anforderungen, klare Stop-Condition.

4. **Inkrementelles Schreiben mit Resume-Markern.** Crashes verlieren keine Stunde Arbeit.

5. **Quality-Gates sind nicht-verhandelbar.** Schlechter Output geht zurück zum Worker, nie durchgewinkt.

6. **Self-Verification + Quellen-Logging.** Worker prüft sich selbst, Brain stichprobt.

7. **Multi-Tool-Distribution von Tag 1.** Tool-agnostische Markdown-Source, Tool-spezifische Layer.

8. **Anti-Patterns kennen.** Schwammige Briefings, Brain macht Recherche, Single-Tool-Lock-In — alle killen Output.

9. **Skill-Konvertierung erst am Ende.** Wenn die Methodik auf einem realen Projekt validiert wurde, nicht vorher.

10. **User-Aufmerksamkeit ist die knappste Ressource.** Methodik so designen, dass User nur 3 Touch-Points pro Phase hat.

---

## 15. Glossar

- **Brain:** Hauptterminal/Hauptsession, denkt, plant, reviewt. Kein Production-Output.
- **Worker:** Isolierte AI-Instanz mit self-contained Briefing. Liefert strukturiertes Artefakt.
- **Subagent:** Worker, der innerhalb der Brain-Session als API-Call läuft.
- **Terminal-Worker:** Worker, der in separatem Shell-Fenster mit eigener AI-CLI-Instanz läuft.
- **Briefing:** Markdown-File, das einem Worker self-contained sagt, was er tun soll, in welchem Format, mit welchen Quellen, mit welchen Stop-Conditions.
- **Item:** Eine Output-Einheit innerhalb eines Worker-Outputs (z. B. ein Mandatory-Requirement, ein Pattern, ein Code-Beispiel).
- **Resume-Marker:** Kommentar in Output-Datei (`<!-- ITEM-N COMPLETE -->`), der Recovery nach Crash erlaubt.
- **Quality-Gate:** Verifikations-Prüfung an Phasen-Übergang. Output passiert Gate oder geht zurück an Worker.
- **Re-Brief:** Sekundäres Briefing nach Quality-Gate-Fail, das konkrete Fix-Anweisungen enthält.
- **Tier-1-Quelle:** Primärquelle hoher Glaubwürdigkeit (z. B. AWS Builders Library, Google SRE Book, Engineering-Blog von $1B+ Company).
- **Adversarial-Phase:** Review-Phase, in der ein dedizierter Worker gezielt nach Lücken/Fehlern in vorhandenem Output sucht.
- **Synthesis-Phase:** Konsolidierung aller validierten Worker-Outputs in das Master-Artefakt.
- **Distribution-Layer:** Tool-spezifische Re-Formatierung des Master-Artefakts (Cursor-Rules, Cline-Config, etc.).

---

## 16. Lizenz / Wiederverwendung

Diese Datei ist als methodische Referenz frei wiederverwendbar. Keine Attribution-Pflicht, keine Lizenz-Restriktion. Wenn du die Methodik in einem Open-Source-Skill nutzt, wäre ein Hinweis auf "Brain-Worker-Orchestration-Pattern" sympathisch, aber nicht erforderlich.

Stand: 2026-05-02. Lebende Datei — wenn du in der Anwendung Schwächen findest, ergänze sie hier oder forke und passe an.

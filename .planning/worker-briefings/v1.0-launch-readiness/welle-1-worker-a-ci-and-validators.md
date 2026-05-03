---
worker: Welle-1 / Worker-A
phase: V1.0 Launch-Readiness
created: 2026-05-03
estimated_duration: 4-6h
mode: subagent-suitable (single surface, deterministic output)
spawning_recommendation: Brain spawnt via Agent tool, subagent_type=general-purpose
parallelisable_with: welle-1-worker-b-repo-hygiene.md
---

# Welle-1 / Worker-A — CI/CD Pipeline + JSON-Schema + Validator-Scripts

## Self-Contained Context

Du arbeitest am Repo `C:\Users\SYusu\Desktop\REPOS\vibecodingisold` (kannst auch via gh-CLI nach Push agieren, aber JETZT noch lokal). Das ist die V1.0 Launch-Readiness-Phase. Bisher gibt es **keine maschinelle Quality-Enforcement** — wir versprechen 9-Felder-Item-Template, 8 binding Numerical Contracts, Tier-1-Sources-Compliance, aber niemand prüft das. Bei externer PR ist Drift garantiert.

Dein Job ist die komplette Quality-Enforcement-Schicht. Zwei Komponenten: (a) JSON-Schema + Validator-Scripts die lokal laufen, (b) GitHub Actions Workflows die diese Validators bei jedem PR auslösen.

Du bist Worker-A in Welle 1. Worker-B macht parallel die Repo-Hygiene-Files (CODE_OF_CONDUCT etc.) — das überschneidet sich nicht mit deiner Arbeit.

## Repo-Struktur (was du wissen musst)

```
core/
├── roles/{architect,backend,database,security,devops,sre,qa}.md  # 314 Items, 9-Felder-Template
├── profiles/*.md                                                  # 6 gefilterte Subsets
├── PLAN-REQUIREMENTS.template.md                                  # Master-Aggregat
├── _conflict-resolutions.md                                       # 8 Numerical Contracts (BINDING)
└── _cross-references.md                                           # Item-Dependencies
plugins/vibecodingisold/
├── core/                                                          # Vendored Mirror von /core
└── scripts/{smoke-test,sync-core}.{ps1,sh}
.planning/worker-briefings/_shared/
├── item-template.md                                               # 9-Felder-Spec (READ DAS)
└── source-tier-index.md                                           # Tier-1/2/3 Source-Index
```

## Was du baust

### 1. JSON-Schema für Item-Format

Datei: `.github/schemas/item.schema.json`

JSON-Schema (Draft 2020-12) das ein einzelnes Item validiert. Items sind Markdown, daher braucht das Schema einen Pre-Parser. Pragmatischer Ansatz: parse Markdown-Items via Regex/AST in eine intermediate JSON-Struktur, dann JSON-Schema-validiere.

Erwartete Felder pro Item (alle 9 required):
1. `what_exactly` (string, min 50 chars, no slogans-detector via verbotene Wörter "use proper", "do it right", "follow best practices")
2. `why_mandatory` (string, min 80 chars, MUST contain at least one URL or year-citation)
3. `minimum_implementation` (string, min 30 chars, MUST be inside fenced code block in source)
4. `failure_modes` (string, min 50 chars)
5. `validation_method` (string, min 30 chars, MUST contain concrete command/test, not slogan)
6. `ai_failure_mode` (string, min 30 chars, must reference one of the 7 categories from `core/anti-patterns.md`)
7. `sources` (array, min 2 items, each with URL + tier 1/2/3, validated against `source-tier-index.md`)
8. `cross_references` (array, items must reference existing item IDs)
9. `time_to_retrofit` (string, must match regex like `\d+\s*(hour|day|week|quarter|month)s?` or "minutes" allowed)

Plus item-level metadata:
- `category` (enum: "Mandatory" | "Conditional" | "Flag-and-Defer")
- `triggers_when` (string — required if category != Mandatory; "always" if Mandatory)
- `resume_marker` (string, must match `<!-- ITEM-N COMPLETE -->`)

### 2. Validator-Scripts

#### `.github/scripts/validate-items.py` (Python 3.11+)

Liest jede `core/roles/*.md`, parsed jedes Item via Markdown-Regex (Item-Header `### [Item N — ...]`), extrahiert die 9 Felder, validiert gegen das JSON-Schema. Output:
- Exit 0 wenn alle Items valid
- Exit 1 mit grouped report (per role, per item, per missing-field) wenn Failures

Beispiel-Output:
```
Item validation report
======================

core/roles/architect.md
  ✓ Item 1 — Multi-tenancy decision
  ✗ Item 17 — API versioning
    - Field 6 (ai_failure_mode): "AI tools forget this" is too generic. Must reference one of: schema-cargo-cult, recency-bias, surface-pattern-matching, missing-non-functional-deps, optimistic-error-handling, validation-blindness, abstraction-overreach
  ✗ Item 23 — Webhook delivery
    - Field 7 (sources): only 1 source provided (minimum 2)
    - Field 8 (cross_references): "backend.md Item 99" does not exist

Summary: 312 valid / 2 invalid / 314 total
Exit code: 1
```

Pure Python, no external deps beyond stdlib + `jsonschema` package.

#### `.github/scripts/validate-numerical-contracts.py`

Liest `core/_conflict-resolutions.md` und extrahiert die 8 Numerical Contracts (Tabellen-Parser). Für jeden Contract:
1. Liest die "Files where it must align" Spalte
2. Greppt jede gelistete File für den Contract-Wert
3. Wenn Drift gefunden: report Welcher File hat welchen Wert vs. canonical

Acceptance: Exit 0 wenn alle 8 Contracts in allen referenzierten Files verbatim alignment haben.

#### `.github/scripts/validate-cross-references.py`

Liest `core/_cross-references.md` und alle `core/roles/*.md` Items. Für jede Cross-Reference (Field 8 jedes Items + jede Zeile in `_cross-references.md`):
1. Parse Reference-Format `<role>.md Item N` oder `Item N ↔ Item M`
2. Validate target existiert (role file existiert + Item N existiert in dieser file)
3. Wenn broken reference: report Source + broken Target

Exit 0 wenn alle Cross-Refs auflösbar.

#### `.github/scripts/validate-plugin-sync.py`

Vergleicht `core/` (root) vs `plugins/vibecodingisold/core/` (vendored). Für jede File:
- File-Hash diff
- Wenn drift: report welche Files differieren

Acceptance: Exit 0 wenn beide Trees byte-identisch. Wenn nicht: hint user to run `plugins/vibecodingisold/scripts/sync-core.sh`.

#### `.github/scripts/validate-plugin-fresh-install.sh` (POSIX) + `.ps1` (Windows)

Simuliert clean install:
1. Mache temp-Folder
2. Copy `plugins/vibecodingisold/` rein
3. Run `scripts/smoke-test.sh` aus dem temp-Folder
4. Acceptance: 0 errors, 0 warnings

### 3. GitHub Actions Workflows

Datei: `.github/workflows/quality-gates.yml`

```yaml
name: Quality Gates
on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
jobs:
  item-template:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install jsonschema
      - run: python .github/scripts/validate-items.py
  numerical-contracts:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: python .github/scripts/validate-numerical-contracts.py
  cross-references:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: python .github/scripts/validate-cross-references.py
  plugin-sync:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: python .github/scripts/validate-plugin-sync.py
  plugin-smoke:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: bash plugins/vibecodingisold/scripts/smoke-test.sh
  plugin-fresh-install:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: bash .github/scripts/validate-plugin-fresh-install.sh
```

Plus separate Workflow `.github/workflows/markdown-lint.yml` mit `markdownlint-cli2` für basic Markdown-Hygiene (line-length-warning level only, kein hard-fail damit Examples flexibel bleiben).

Plus separate Workflow `.github/workflows/json-validate.yml` für die zwei Plugin-Manifests + alle JSON-Schema-Files: validate JSON syntactical correctness.

## Acceptance-Criteria

- [ ] Datei `.github/schemas/item.schema.json` existiert, JSON-Schema-Draft-2020-12 valid
- [ ] 5 Validator-Scripts unter `.github/scripts/` (validate-items.py, validate-numerical-contracts.py, validate-cross-references.py, validate-plugin-sync.py, validate-plugin-fresh-install.{sh,ps1})
- [ ] 3 Workflows unter `.github/workflows/` (quality-gates.yml, markdown-lint.yml, json-validate.yml)
- [ ] Lokaler Run von `python .github/scripts/validate-items.py` läuft auf existing repo durch (oder produziert handlbare Liste an Findings die Brain dann vor Welle-2-Start fixt)
- [ ] Lokaler Run von `python .github/scripts/validate-numerical-contracts.py` läuft durch
- [ ] Lokaler Run von `python .github/scripts/validate-cross-references.py` läuft durch
- [ ] Lokaler Run von `python .github/scripts/validate-plugin-sync.py` läuft durch (sollte clean sein, vendoring ist heute frisch)
- [ ] Lokaler Run von `bash plugins/vibecodingisold/scripts/smoke-test.sh` 0/0 (heute schon der Fall)
- [ ] README ergänzt unter "Quality Gates" Sektion: kurze Erklärung was die CI prüft + wie Contributors lokal validieren

## Stop-Conditions

- Wenn `validate-items.py` mehr als 30 Items als invalid klassifiziert → STOP, eskalation zu Brain. Entweder das Schema ist zu strikt oder die existing Items haben echte Drift. Brain entscheidet vor Fix.
- Wenn `validate-numerical-contracts.py` mehr als 3 echte Drifts findet → STOP, das ist Pre-Push-Blocker, Brain inline assess vor Welle 2.
- Wenn JSON-Schema-Authoring zu komplex wird (Markdown-zu-JSON-Parsing fragil): pragmatischer Fallback ist regex-basierter Validator ohne JSON-Schema, mit gleichem Output-Contract. Resume-Marker: dokumentiere die Decision.

## Ressourcen

- Item-Template-Spec: `.planning/worker-briefings/_shared/item-template.md` (READ vollständig vor Schema-Authoring)
- Source-Tier-Index: `.planning/worker-briefings/_shared/source-tier-index.md` (für Field-7-Validation)
- Anti-Patterns-Kategorien: `core/anti-patterns.md` (für Field-6-Validation)
- Numerical Contracts: `core/_conflict-resolutions.md` Tabelle "Numerical Contracts" (für validate-numerical-contracts.py)
- Existing Items zum Stress-Testing: `core/roles/architect.md` (39 Items, gut strukturiert), `core/roles/backend.md` (40 Items)

## Resume-Marker

Wenn fertig: schreibe am Ende deiner Antwort `<!-- WELLE-1-WORKER-A COMPLETE -->`. Brain-Terminal liest das als Quality-Gate-Trigger.

<!-- WELLE-1-WORKER-A BRIEFING COMPLETE -->

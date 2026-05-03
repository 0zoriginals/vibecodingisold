---
worker: Welle-1 / Worker-B
phase: V1.0 Launch-Readiness
created: 2026-05-03
estimated_duration: 1-2h
mode: subagent-suitable (mostly templated content)
spawning_recommendation: Brain spawnt via Agent tool, subagent_type=general-purpose
parallelisable_with: welle-1-worker-a-ci-and-validators.md
---

# Welle-1 / Worker-B — Repo-Hygiene + Standard-OSS-Files

## Self-Contained Context

Du arbeitest am Repo `C:\Users\SYusu\Desktop\REPOS\vibecodingisold`. Das ist die V1.0 Launch-Readiness-Phase. Wir wollen 30k-Star-Niveau, aktuell sind die Standard-OSS-Repo-Hygiene-Files nicht vorhanden. Das wirkt amateurhaft bei Reviewer-Inspection und blockiert Trust-Signale.

Dein Job ist alle Standard-OSS-Files anzulegen die Top-Tier-Repos haben. Du bist Worker-B in Welle 1. Worker-A macht parallel CI/CD + Validators.

Das Repo ist:
- Pure Markdown / JSON / Schemas (no compileable Code, no Dependencies)
- MIT licensed
- Maintainer: Yusuf (`0zoriginals` auf GitHub)
- Email-Kontakt: AutomationArchitect1.0@proton.me
- Nutzt Brain-Worker-Hybrid-Build-Methodologie (siehe `methodology/brain-worker-orchestration.md`)
- 314 Items über 7 Rollen, 6 Profile, 5 Tool-Integrationen, 1 Claude Code Plugin
- Yusuf ist DE-Native, English-Maintainer-Side

## Was du baust

### 1. `CODE_OF_CONDUCT.md`

Adopt **Contributor Covenant v2.1**. Standard-Text. Substitute:
- Contact: `AutomationArchitect1.0@proton.me`
- Project name: `vibecodingisold`
- Maintainer name: `Yusuf (@0zoriginals)`

Kein eigener Wortlaut — pure Adoption von Contributor Covenant. URL: https://www.contributor-covenant.org/version/2/1/code_of_conduct/

### 2. `SECURITY.md`

Sektionen:
- **Scope** — was zählt als Security-Issue. Kontext: das Repo ist Knowledge-Layer, keine Software die direkt ausgeführt wird. Aber: Items könnten unsichere Patterns "lehren" → das IST ein Security-Issue. Beispiele: Item das einen broken-by-design auth flow als Mandatory-Pattern beschreibt. Plus: Plugin-Manifest-Injection / Marketplace-Source-Spoofing falls jemand vibecodingisold-impersonating Plugin baut.
- **Reporting** — Email an `AutomationArchitect1.0@proton.me` mit `[SECURITY]` Subject-Prefix. Response-SLA: 48h Acknowledge, 7 Tage Initial-Assessment.
- **Disclosure** — Coordinated Disclosure, 90-Tage-Standard-Frist, GitHub-Security-Advisory-System nutzen. Kredit in CHANGELOG.
- **Out of Scope** — generic OSS-Code-Quality-Issues, performance-only-Issues, items die zwar suboptimal aber nicht insecure sind.
- **Supported Versions** — Tabelle: V1.0.x ✓ supported. V0.x: NICHT supported (es gab keine V0). Pre-release: NICHT supported.

### 3. `SUPPORT.md`

Sektionen:
- **Where to ask** — GitHub Discussions (link wird im README ergänzt sobald Discussions enabled). Nicht via Email für allgemeine Fragen.
- **Bug reports** — `.github/ISSUE_TEMPLATE/bug_report.md` (existiert bereits)
- **New item proposals** — `.github/ISSUE_TEMPLATE/new_item_request.md` (existiert)
- **New profile proposals** — `.github/ISSUE_TEMPLATE/profile_request.md` (existiert)
- **What we will not help with** — proprietary planning-tool questions (Cursor/Cline/Aider/Claude Code support belongs to the respective tool maintainers), generic AI-coding advice, project-specific consulting (link to "Used-by"-Showcase wenn aktiv).
- **Response expectations** — Best-effort, kein SLA. Yusuf ist solo maintainer. Community-Contributions encouraged.

### 4. `.github/FUNDING.yml`

Format aus GitHub-Docs. Yusuf hat (Stand jetzt) noch kein GitHub-Sponsors-Setup, aber die Datei kann mit `# github: [0zoriginals]  # uncomment when sponsors set up` als Stub liegen + ko-fi/buy-me-a-coffee als alternative wenn Yusuf bestätigt. **Lass die Datei mit auskommentierten Optionen + einem Brain-Pointer-Kommentar ganz oben** dass Yusuf Sponsors-Setup machen muss bevor die Datei aktiviert.

### 5. `.github/CODEOWNERS`

Single-Maintainer-Setup. Inhalt:
```
# Default owner for everything in the repo
*       @0zoriginals

# Plugin layer
/plugins/                       @0zoriginals
/.claude-plugin/                @0zoriginals

# Canonical knowledge — REQUIRES Yusuf review for changes
/core/                          @0zoriginals
/core/_conflict-resolutions.md  @0zoriginals
/core/roles/                    @0zoriginals

# CI / Quality
/.github/workflows/             @0zoriginals
/.github/scripts/               @0zoriginals
```

### 6. `.github/dependabot.yml`

Repo hat aktuell keine externen Code-Dependencies (pure Markdown), ABER:
- GitHub Actions im neuen `.github/workflows/` (von Worker-A) brauchen Update-Tracking
- Falls `validate-items.py` Python-Deps hat (jsonschema), könnten requirements.txt entstehen

Setup minimal:
```yaml
version: 2
updates:
  - package-ecosystem: github-actions
    directory: /
    schedule:
      interval: weekly
    commit-message:
      prefix: "chore(actions)"
  - package-ecosystem: pip
    directory: /.github/scripts
    schedule:
      interval: monthly
    open-pull-requests-limit: 3
```

(pip-section kann initial leer laufen wenn Worker-A noch keine `requirements.txt` schreibt — beide Worker können danach inline ergänzen.)

### 7. `.github/labeler.yml` + `.github/workflows/labeler.yml`

Auto-Labeling for PRs based on file paths:
```yaml
# .github/labeler.yml
canonical-knowledge:
  - changed-files:
      - any-glob-to-any-file: 'core/**'

plugin:
  - changed-files:
      - any-glob-to-any-file: ['plugins/**', '.claude-plugin/**']

integrations:
  - changed-files:
      - any-glob-to-any-file: 'integrations/**'

documentation:
  - changed-files:
      - any-glob-to-any-file: ['*.md', 'docs/**', 'examples/**']

ci:
  - changed-files:
      - any-glob-to-any-file: ['.github/**']
```

Plus den entsprechenden Workflow der `actions/labeler@v5` triggert on PR.

Plus Label-Definitionen anlegen via Brain-Note (Yusuf muss diese in den Repo-Settings anlegen, oder via gh-CLI script): `bug`, `new-item`, `new-profile`, `documentation`, `enhancement`, `good-first-issue`, `help-wanted`, `wontfix`, `duplicate`, `canonical-knowledge`, `plugin`, `integrations`, `ci`, `security`. Lege diese Liste als `.github/labels.yml` ab + ein Brain-TODO-Kommentar in einem README-Manual-Setup-Block.

### 8. `.github/CONTRIBUTING-link.md` (Workaround) ODER Symlink

GitHub erkennt CONTRIBUTING.md im Root oder in `.github/`. Datei existiert bereits im Root. Du tust hier NICHTS, außer im Root verifizieren dass sie existiert und im SECURITY.md / SUPPORT.md auf sie verlinken.

### 9. README-Updates

Ergänze unter "Quick start" einen kleinen Block:

```markdown
## Project meta

- **License:** MIT
- **Code of Conduct:** [Contributor Covenant v2.1](CODE_OF_CONDUCT.md)
- **Security:** report via [SECURITY.md](SECURITY.md)
- **Support:** see [SUPPORT.md](SUPPORT.md)
- **Contributing:** see [CONTRIBUTING.md](CONTRIBUTING.md)
- **Changelog:** [CHANGELOG.md](CHANGELOG.md)
- **Maintainer:** [@0zoriginals](https://github.com/0zoriginals) (Yusuf)
```

Plus ergänze 3 weitere Badges im Hero-Block:
- `[![Code of Conduct](https://img.shields.io/badge/Code_of_Conduct-Contributor_Covenant-ff69b4.svg)](CODE_OF_CONDUCT.md)`
- `[![Security](https://img.shields.io/badge/Security-policy-success.svg)](SECURITY.md)`
- `[![Made with ♥ by @0zoriginals](https://img.shields.io/badge/Made_with_%E2%99%A5_by-%400zoriginals-purple.svg)](https://github.com/0zoriginals)`

## Acceptance-Criteria

- [ ] `CODE_OF_CONDUCT.md` (Contributor Covenant v2.1, contact substituiert)
- [ ] `SECURITY.md` (5 Sektionen wie spezifiziert, contact substituiert)
- [ ] `SUPPORT.md` (5 Sektionen wie spezifiziert)
- [ ] `.github/FUNDING.yml` (kommentiert-out stub mit Brain-Pointer)
- [ ] `.github/CODEOWNERS` (Yusuf als single owner, mit Subfolder-Highlights)
- [ ] `.github/dependabot.yml` (actions weekly + pip monthly)
- [ ] `.github/labeler.yml` + `.github/workflows/labeler.yml`
- [ ] `.github/labels.yml` (14 labels) + Brain-TODO im README für Manual-Setup
- [ ] README-Update mit Project-Meta-Block + 3 neuen Badges
- [ ] Keine Datei existiert die Worker-A's Arbeit (CI workflows) torpediert oder dupliziert

## Stop-Conditions

- Wenn du dir bei einem Wording unsicher bist (z.B. SECURITY.md Disclosure-Frist) → wähle den konservativen Standard (90 Tage), DOKUMENTIERE im Resume-Marker dass Yusuf das vor Push reviewen sollte.
- Wenn du merkst dass ein File-Konflikt mit Worker-A entstehen könnte (z.B. ihr beide editiert `.github/workflows/`): write your file with explicit "WORKER-B WROTE THIS" comment, Brain mergt nach Welle.

## Resume-Marker

Wenn fertig: schreibe am Ende deiner Antwort `<!-- WELLE-1-WORKER-B COMPLETE -->`. Brain-Terminal liest das als Quality-Gate-Trigger.

<!-- WELLE-1-WORKER-B BRIEFING COMPLETE -->

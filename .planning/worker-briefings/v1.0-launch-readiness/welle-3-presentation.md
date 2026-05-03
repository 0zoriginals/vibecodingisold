# Welle 3 — Presentation + Trust + Plugin-Depth

**Status:** Welle 1 + 1.5 + 2 closed. 314/314 items valid, 6 worked examples, all validators green, plugin tree byte-identical.

## Mission

Der erste Klick muss die Promise einlösen. Welle 3 macht 4 Layer:

1. **Visuals (Worker G)** — SVG der 4-stage-pipeline statt ASCII, item-density-treemap, README hero-GIF storyboard für Yusuf
2. **Docs-Site (Worker H)** — mkdocs-material auf GitHub Pages, dark-mode default, content aus README + examples + plugin docs
3. **Plugin-Depth (Worker I)** — `vibecodingisold-auditor` subagent als token-isolated audit pass, plus hooks-stub für `pre-/gsd:plan-phase` auto-triggering
4. **README-Redesign + Public Roadmap (Worker J)** — hero-first README, "used by"-honesty section, public ROADMAP.md, token-budget-headers in jedem profile.md

## Worker-Aufteilung

4 parallele Worker. Jeder ist self-contained, hat KEINE cross-references zu anderen Welle-3-Workers, läuft komplett unabhängig.

## Quality-Gates (vor Welle-3-Closure)

1. Re-run alle 6 Validators (Item, Cross-Refs, Numerical Contracts, Plugin-Sync, Plugin smoke-test, Plugin fresh-install) — alle müssen grün bleiben
2. Brain liest jeden Worker-Output gegen sein Quality-Gate
3. Brain re-vendoriert plugin/core falls canonical core/ touched wurde
4. Brain commitet alles als atomic commit am Ende von Phase A

## Was NICHT in Welle 3 enthalten ist

- Hero-GIF Capture — Worker G liefert nur Storyboard + Tool-Anleitung; Yusuf führt Capture aus (manuell, persönliche Demo)
- mkdocs serve testing — Worker H liefert config + content; Brain prüft Datei-Validität, Yusuf testet lokal vor public push
- Subagent-Live-Test — Worker I liefert subagent-Definition; echter Test ist Eigennutzung post-push

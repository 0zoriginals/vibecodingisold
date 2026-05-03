# Welle 2 — Worked Examples für die 4 fehlenden Profile

**Status:** Welle 1 + 1.5 closed. Foundation rock-solid (314/314 items valid, 6/6 Validators grün, plugin tree byte-identical, Numerical Contracts aligned).

## Mission

`vibecodingisold` verspricht 6 worked examples (eines pro Profil). Wir haben 2 (b2b-saas, mobile-app). Welle 2 schließt die Lücke mit den 4 fehlenden:

1. **b2c-saas-web** — consumer-facing web mit hoher abuse-surface
2. **marketplace** — zwei-seitige Plattform mit Payments (4 V1 gaps)
3. **ai-wrapper** — LLM als Core-Produkt (5 V1 gaps)
4. **internal-tool** — Employee-only admin tool (184 items, kleinster Profil)

## Worker-Aufteilung

4 parallele Worker, je ein Beispiel. Jeder Worker:
- Liest seine Profil-Datei (`core/profiles/<profile>.md`) vollständig
- Liest die zwei vorhandenen Examples zur Stilreferenz (`examples/b2b-saas-example.md` für dichte Profile ohne V1-Gaps, `examples/mobile-app-example.md` für Profile mit V1-Gaps und "honest about limits"-Framing)
- Erfindet ein konkretes, plausibles fiktives Produkt im Profil-Genre
- Schreibt das Beispiel nach Step-1-bis-7-Schema des B2B-Beispiels, mit Profile-spezifischen Anpassungen

## Format (verbindlich)

Wie `examples/b2b-saas-example.md`:

```
# Worked Example — <ProductName> (<Profile-Display>)

[1-Absatz-Hook — wann ist dieses Beispiel die richtige Lektüre?]

## The product

[1 Absatz: was ist das Produkt, an wen, wie monetarisiert, welcher Stack, welche Region, welche Compliance, welche Team-Größe.]

## Step 1 — Filling the Context Profile

```yaml
project_name: ...
project_type: <profile-id>
primary_stack: ...
data_store: ...
deployment_target: ...
expected_scale: ...
compliance: ...
auth_model: ...
multi_region: ...
mobile_companion: ...
llm_integration: ...
```

## Step 2 — Activating the <profile-id> profile

[Profile-Karte: wie viele Items aktiviert, welche keystones, welche V1-gaps oder explizit-skipped Items.]

## Step 3 — Feeding the AI tool

[3-5 Schritte: welche Slash-Commands der Founder ausführt, welche planning-Files entstehen.]

## Step 4 — The plan AI produced (with vibecodingisold)

[8-12 Phasen, je 5-15 Bullet-Points mit dichten **(role.md Item N)** Cross-Refs. Das ist die fleischige Mitte des Beispiels.]

## Step 5 — What's missing (and why that's the point)

[Vanilla-Plan vs vibecodingisold-Plan. Konkrete Delta-Bilanz: "Auth: 14 items added", "DB: 22 items added", etc.]

## Step 6 — What the user still has to fill in

[Was vibecodingisold NICHT macht: Vendor-Wahl innerhalb buy-buckets, spezifische SLO-Zahlen, Domain-Modell, UI/UX, etc.]

## Step 7 — What V1.1 should add for <product> specifically

[2-4 V1.1-Kandidaten basierend auf Dogfooding des fiktiven Produkts. Ehrlich über Profile-Lücken.]

<!-- LAUNCH <profile>-example.md COMPLETE -->
```

Für Profile mit V1-Gaps (marketplace, ai-wrapper) zusätzlich nach Step 2 oder als Step 5b einen "Honest about V1 gaps" Block einfügen wie `mobile-app-example.md` Zeilen 35-40 — die Profile haben diese Gaps explizit dokumentiert; das Beispiel muss das transparent machen.

## Quality-Gates (vor Worker-Ende)

1. **Length**: 250-320 Zeilen (B2B-Beispiel hat 311, Mobile-Beispiel 209 — Welle-2-Examples sollen näher an 280-310 liegen, mit Mobile-style "honest gaps" wo zutreffend)
2. **Cross-Refs density**: Step 4 (the plan) muss ≥80 echte Item-Cross-Refs in `(role.md Item N)`-Notation enthalten. Fake-Refs (Item 999) sind verboten — alle müssen in core/roles/ existieren.
3. **Step 5 delta-Bilanz** muss konkrete Zahlen nennen ("Auth: 12 items added", "DB: 18 items added" etc.) — keine Schwafelei.
4. **Honesty in Step 7**: V1-Gaps und V1.1-Kandidaten müssen real sein, nicht erfunden. Profile mit dokumentierten V1-Gaps (marketplace, ai-wrapper) müssen die in Step 7 explizit aufgreifen.
5. **Resume-Marker** am Ende: `<!-- LAUNCH <profile>-example.md COMPLETE -->`
6. **Voice & Tone**: dieselben Stilkonventionen wie B2B-Beispiel — sachlich-direkt, konkrete Zahlen, citations-via-cross-ref-numbers, kein Hype, kein Corporate-Speak.

## Datei-Konventionen

- Output-Pfad: `examples/<profile>-example.md` (genau diese Pfade — die README verlinkt sie)
- Encoding: UTF-8
- Line endings: LF (das Repo-Default)
- Keine emojis
- Markdown-Code-Fences mit Sprach-Tag (`yaml`, `typescript`, `sql`, `bash`)

## Was NICHT zu tun ist

- Items oder Pfade halluzinieren — wenn unsicher, grep in core/roles/ vorm Schreiben
- Numerical Contracts widersprechen (Idempotency-Key TTL=24h, Liveness <2s, etc. siehe `core/_conflict-resolutions.md`)
- Profile-Items "übersehen" die in der Profil-Datei als V1-Gap markiert sind — die Beispiele müssen Gaps EXPLIZIT thematisieren
- Generische "use proper auth"-Slogans — alles muss konkret sein wie im B2B-Beispiel

## Welle-2-Closure-Kriterien (Brain-Side)

Nach allen 4 Worker-Outputs:
1. Brain liest alle 4 Examples
2. Brain prüft Cross-Refs gegen core/roles/ (grep, nicht visual)
3. Brain prüft Numerical-Contract-Konsistenz
4. Brain prüft Length + Quality-Bar
5. Brain commitet alle 4 als atomic commit "phase A welle 2: 4 worked examples for b2c-saas-web, marketplace, ai-wrapper, internal-tool"

Weiter zu Welle 3 (Visuals + Docs-Site + Plugin-Depth + README-Redesign) erst nach Welle 2 closed.

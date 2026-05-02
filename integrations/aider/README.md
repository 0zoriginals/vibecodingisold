---
type: integration-readme
tool: aider
generated_at: 2026-05-02
---

# vibecodingisold for Aider

> Inject senior-engineering Mandatory Items into every Aider session — without re-pasting them on every prompt.

## What Aider's CONVENTIONS.md does

Aider supports a project-level conventions file. When present in the working directory (or referenced via `--read CONVENTIONS.md`), Aider treats the file as a persistent system-style instruction and re-sends it on every chat turn alongside the file map and your prompt. The model therefore sees the conventions on **every** request, not only the first.

This is the strongest hook Aider exposes for "cross-cutting requirements every change must respect." It is the right place to put anti-pattern guardrails, numerical contracts, and Mandatory items the model would otherwise forget mid-session.

## Three-step install

1. **Copy** one of the `CONVENTIONS.md` files from this folder into the root of your project repo.
   - Default: copy `CONVENTIONS.md` (the universal compact version).
   - If you know your project type, prefer the matching `profile-variants/CONVENTIONS-<type>.md` and rename it to `CONVENTIONS.md`. Profile variants drop items that don't apply and add Conditional items that always trigger for that type — fewer tokens, sharper focus.
2. **Pick a profile variant** (optional but recommended):
   - `b2b-saas-web` — multi-tenant Postgres SaaS with paying business customers, GDPR/SOC 2 in scope.
   - `b2c-saas-web` — high-DAU consumer web app, low ARPU, abuse surface, RUM matters.
   - `mobile-app` — backend portion only; API versioning + Sunset headers are non-negotiable.
   - `ai-wrapper` — LLM on the user path; prompt injection + streaming + LLM-cost runaway.
   - `marketplace` — multi-sided platform with payments, escrow/payout, two-sided BOLA surface.
   - `internal-tool` — employee-only, lower availability targets — but security items still apply.
3. **Optionally** add `/read CONVENTIONS.md` (or pass `--read CONVENTIONS.md`) to your first session command. Aider auto-loads `CONVENTIONS.md` from the working directory when present, but the explicit `/read` makes the load visible in the chat log and survives `clear`.

After install, your first prompt should anchor the file:

> "Apply CONVENTIONS.md as the senior-engineering review standard for everything in this repo. Before drafting code, list every Mandatory item from CONVENTIONS.md that applies to this change."

## Trade-offs unique to Aider

- **Every-turn cost.** Aider re-sends `CONVENTIONS.md` on every turn. A 30 KB conventions file at 0.30 USD / 1M input tokens costs ~0.0024 USD per turn — small per turn, real over a long session. The universal file in this folder is sized to ~12-15 KB; profile variants stay under 18 KB. Don't paste the full 314-item master template — use the compact distillation.
- **No selective loading.** Aider does not split conventions by file path the way Cursor's `.mdc` rules do. Pick one variant for the whole repo. If your repo contains both a B2B SaaS backend and a marketing site, use `b2b-saas-web` and accept the marginal noise.
- **Brevity matters more than completeness.** A model that re-reads 60 short bullets every turn behaves better than one that re-reads 314 detailed entries. The compact format below is deliberate.

## Format used in every CONVENTIONS file

```
- [name] ([category]): [what — one short clause]. [why — one short clause]. (src: <role>.md#N)
```

The trailing `(src: ...)` lets the model cite the source role file when you ask "why does this rule say X?", which keeps the chain-of-trust visible without expanding the file size.

## Reusable prompt templates

`aider-prompts/` contains three prompt fragments you can `/read` into a session for one-off tasks:

- `init-spec.md` — generate a `PLAN.md` that addresses every Mandatory item before any code.
- `audit-spec.md` — diff an existing `PLAN.md` against `CONVENTIONS.md` and produce a gap list.
- `pre-implementation-check.md` — for a single feature, list which Mandatory items apply and how each will be honored.

## Worked example

`example-session.md` shows a real session log: load CONVENTIONS, ask Aider to plan a feature, watch it cite items by name and refuse the LLM-default anti-patterns.

## Where the items come from

The compact bullets in `CONVENTIONS.md` and `profile-variants/CONVENTIONS-<type>.md` are filtered from the master template at `core/PLAN-REQUIREMENTS.template.md` (314 items, 7 roles) plus the cross-cutting list at `core/anti-patterns.md` (58 patterns AI tools produce by default). For profile-specific filter rationale (which Conditional items fire for which project type, and why), read the matching `core/profiles/<type>.md`. Those long-form files are the ground truth — the Aider CONVENTIONS files are a token-budget-aware projection.

<!-- AIDER README COMPLETE -->

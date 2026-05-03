---
description: Generate PLAN-REQUIREMENTS.md for this project — profile-filtered against the 314-item knowledge base. Run BEFORE any AI planning tool sees the repo.
argument-hint: [--profile <type>] [--stack <stack>]
---

You are launching the **init flow** of vibecodingisold — the canonical Stage-2 entry point.

## What `init` runs

A single skill invocation that produces ONE artefact: `PLAN-REQUIREMENTS.md` in the project root, populated with the profile-filtered Mandatory items, Conditional items active for this profile, the 8 binding Numerical Contracts, and cross-references to the canonical role files.

Total runtime: 2–5 minutes (depends on whether profile is auto-detected or asked).

## Pre-flight (mandatory)

1. **Stage 1 evidence required.** A `PROJECT.md`, `README.md`, or `.planning/PROJECT.md` MUST exist in the project root with at least Mission, Target users, and Stack. If missing, refuse — print the STOP message from `skills/vibecodingisold/SKILL.md` (Anti-pattern guard section).
2. **Profile must resolve.** Either passed as `--profile <type>`, or auto-detected from project context, or interactively asked via `templates/profile-detection.template.md` (5 questions). Refuse to write `PLAN-REQUIREMENTS.md` with an ambiguous profile.
3. **No existing `PLAN-REQUIREMENTS.md` overwrite without confirmation.** If the file exists in the project root, ask the user before overwriting. Suggest `/vibecodingisold:audit` instead.

## Steps to execute

1. Invoke the `vibecodingisold` skill at `${CLAUDE_PLUGIN_ROOT}/skills/vibecodingisold/SKILL.md`.
2. Read project context per skill workflow Step 1.
3. Resolve profile per skill workflow Step 2 (passed arg → context-inferred → interactive 5-question fallback).
4. Read `${CLAUDE_PLUGIN_ROOT}/core/profiles/<resolved-profile>.md` for the filtered Mandatory list.
5. Read `${CLAUDE_PLUGIN_ROOT}/core/_conflict-resolutions.md` for the 8 Numerical Contracts (BINDING — copy verbatim).
6. Generate `PLAN-REQUIREMENTS.md` in the project root using `${CLAUDE_PLUGIN_ROOT}/skills/vibecodingisold/templates/init-output.template.md`.
7. Print the handoff message from `${CLAUDE_PLUGIN_ROOT}/skills/vibecodingisold/templates/handoff-message.template.md`.

## Quality gates after generation

Validate before declaring success:

- Output file exists at `<project-root>/PLAN-REQUIREMENTS.md`.
- Frontmatter contains all 10 Context Profile fields (no unfilled `${VAR}` placeholders).
- All Numerical Contracts present and verbatim from `core/_conflict-resolutions.md`.
- Profile-filtered Mandatory items count matches the count documented in `core/profiles/<profile>.md` header.
- Cross-references to `core/roles/<role>.md` use plugin-relative paths.

If any check fails: re-run once with stricter prompting. If still failing: hard-fail with clear log entry, do not silently proceed.

## Post-run handoff

Surface to the user:

- Path to `PLAN-REQUIREMENTS.md`.
- The next-step command for their planning tool (from handoff template — `/gsd:plan-phase`, Cursor, Cline, Aider, plain LLM).
- The 8 Numerical Contracts as a quick-reference block.
- When to re-run init (compliance event triggered, multi-region entered scope, first enterprise tenant signed, LLM moved onto user path).

## Anti-patterns to avoid

- Do **not** generate `PLAN-REQUIREMENTS.md` if Stage 1 evidence is missing. Refuse and print STOP.
- Do **not** infer a profile from a single signal. Ambiguous → ask the 5 questions.
- Do **not** modify the Numerical Contracts. They are binding across all 7 roles and must align verbatim.
- Do **not** silently overwrite an existing `PLAN-REQUIREMENTS.md`. Confirm or suggest `/vibecodingisold:audit`.
- Do **not** drop Conditional items — list them with their trigger condition so the planning tool knows what would activate them.

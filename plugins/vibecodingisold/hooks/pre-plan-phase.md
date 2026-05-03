# Hook: pre-/gsd:plan-phase

> **Status: STUB / not yet wired.** This file documents the intent of a hook that will fire `vibecodingisold-auditor` before `/gsd:plan-phase` runs, once the Claude Code plugin hooks API stabilizes for this pattern.

## Intent

When the user runs `/gsd:plan-phase` (or any planning slash-command from the GSD workflow), and a `.planning/vibecodingisold-profile.txt` exists in the project, automatically invoke `vibecodingisold-auditor` against the current plan first. The audit findings inform the planning agent before it starts producing the new phase plan.

## Trigger conditions

- Slash-command matches: `/gsd:plan-phase` or `/gsd:plan-milestone-gaps`
- Project has `.planning/vibecodingisold-profile.txt`
- Project has either `PLAN-REQUIREMENTS.md` or `.planning/PLAN-REQUIREMENTS.md`
- The audit has not been run in the last 24 hours (cache marker in `.planning/.vibecodingisold-audit-last-run`)

## Behavior

1. Hook fires before the slash-command's primary agent runs
2. Hook spawns `vibecodingisold-auditor` subagent (token-isolated)
3. Auditor produces audit report
4. Audit report is injected as context-message to the primary agent
5. Primary agent decides whether to address audit findings in the new phase plan

## Why this is a stub today

- Claude Code's hooks API around plugin-spawned subagents is still evolving (as of V1.0 release date 2026-05-03)
- The auditor itself runs fine via direct invocation: user runs `/vibecodingisold:audit` then `/gsd:plan-phase`
- Auto-trigger is a UX-improvement not a correctness requirement

## V1.x roadmap

When the hooks API supports plugin-spawned subagents with context injection, this stub becomes a real hook. Tracking issue: TBD post-V1.0 release.

## Manual workaround today

Users who want the audit-before-plan flow today can chain commands: `/vibecodingisold:audit && /gsd:plan-phase`. The audit report appears in conversation history and the planning agent picks it up via context.

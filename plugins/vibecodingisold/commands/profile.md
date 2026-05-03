---
description: Resolve which project profile fits this repo. No file output — just prints the resolved profile, the trigger evidence, and the next-step command.
argument-hint: [--explain]
---

You are launching the **profile-resolution flow** of vibecodingisold — diagnostic only, no writes.

## What `profile` runs

Walks the user through profile detection without generating any output file. Useful for two cases:

1. The user wants to confirm which profile applies before committing to `/vibecodingisold:init`.
2. The user is debugging a `PLAN-REQUIREMENTS.md` they suspect was generated against the wrong profile.

Total runtime: 1–2 minutes.

## Steps to execute

1. Read project context per `skills/vibecodingisold/SKILL.md` workflow Step 1 (`PROJECT.md`, `README.md`, `.planning/PROJECT.md`).
2. Try to auto-resolve a profile from the context. Track which signals fired (e.g., "B2B" keyword, "Postgres" stack, "EU customers" → GDPR, "mobile" mentioned, "internal" mentioned).
3. If auto-resolve produces a single confident match: print it with the trigger evidence.
4. If ambiguous or no match: walk through `${CLAUDE_PLUGIN_ROOT}/skills/vibecodingisold/templates/profile-detection.template.md` (5 questions interactively).
5. Print the resolved profile, mandatory item count for that profile, and the `/vibecodingisold:init --profile <resolved>` command the user can run next.

## Output format (no file written)

```
Profile resolution for <project-name>
─────────────────────────────────────
Resolved profile: <profile>
Confidence: <auto | interactive>
Mandatory items in scope: NNN
Conditional items active: NN
Conditional items deferred: NN

Triggering signals:
  - <signal 1>: <evidence>
  - <signal 2>: <evidence>
  ...

Next step:
  /vibecodingisold:init --profile <profile>

Or if `--explain` was passed:
  See ${CLAUDE_PLUGIN_ROOT}/core/profiles/<profile>.md for the full filtered list.
```

## When to use vs. `init`

- Use `profile` when you want to verify the choice before generating output.
- Use `init` directly when you already know the profile.
- Use `audit` when you want to check an existing plan against the profile.

## Anti-patterns to avoid

- Do **not** write any file. This command is diagnostic only.
- Do **not** print profile choice without listing the triggering signals — the user needs to be able to challenge the resolution.
- Do **not** auto-resolve if confidence is low. Ambiguous → fall through to interactive.

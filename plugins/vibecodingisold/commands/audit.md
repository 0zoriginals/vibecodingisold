---
description: Diff an existing PLAN.md or PLAN-REQUIREMENTS.md against the profile-filtered Mandatory list. Outputs a gap report — does NOT overwrite the existing file.
argument-hint: [--profile <type>] [--target <path>]
---

You are launching the **audit flow** of vibecodingisold — gap-report mode.

## What `audit` runs

Reads an existing project plan or requirements file, diffs it against the profile-filtered Mandatory list from the canonical knowledge base, and produces a gap report. **Does not overwrite anything.** Designed for projects already underway that want to validate spec coverage before the next milestone.

Total runtime: 2–5 minutes.

## Pre-flight (mandatory)

1. **Target file must exist.** Look for, in this order: `--target <path>` (if passed), `PLAN-REQUIREMENTS.md`, `PLAN.md`, `.planning/PLAN.md`, `docs/PLAN.md`. Refuse if none found.
2. **Profile must resolve.** Same logic as `init` — passed arg → context-inferred → 5-question interactive.
3. **Stage 1 evidence required.** Same `PROJECT.md` / `README.md` check as `init`.

## Steps to execute

1. Invoke the `vibecodingisold` skill at `${CLAUDE_PLUGIN_ROOT}/skills/vibecodingisold/SKILL.md` in audit-mode.
2. Read the target plan file.
3. Read `${CLAUDE_PLUGIN_ROOT}/core/profiles/<resolved-profile>.md` for the canonical Mandatory list for this profile.
4. Read `${CLAUDE_PLUGIN_ROOT}/core/_conflict-resolutions.md` for the 8 Numerical Contracts.
5. Cross-reference each Mandatory item against the target plan:
   - **Present and aligned** — item appears in plan with consistent values
   - **Present but misaligned** — item appears but contradicts canonical (e.g., webhook tolerance set to 600s instead of 300s)
   - **Missing** — item not addressed in plan
   - **Out-of-scope deferral** — item explicitly deferred with documented trigger
6. Write the audit report to `<project-root>/PLAN-REQUIREMENTS.audit.md`. Do NOT touch the target file.

## Audit report structure

```markdown
# vibecodingisold Audit — <project-name>

Profile: <profile>
Target file: <path>
Audited: <ISO-date>

## Coverage summary
- Total Mandatory items in profile: NNN
- Present and aligned: NNN
- Present but misaligned: NNN  ← REVIEW
- Missing: NNN                  ← BLOCKERS
- Deferred with trigger: NNN

## Numerical Contracts compliance
| Contract | Canonical | In plan | Status |
|---|---|---|---|
... 8 rows ...

## Misaligned items (review needed)
... table with: item ID | role | canonical value | plan value | impact ...

## Missing items (blockers before next milestone)
... grouped by role, ordered by retrofit cost (high → low) ...

## Deferred items (acceptable if trigger documented)
... list with trigger condition ...
```

## Quality gates

- Output file `PLAN-REQUIREMENTS.audit.md` exists in project root.
- All 8 Numerical Contracts present in the compliance table.
- Misaligned and Missing sections each cite the canonical source file (`core/roles/<role>.md` Item N).
- No silent overwrites — verify target file mtime is unchanged after audit.

## Post-run handoff

Surface to the user:

- Path to audit report.
- Top 3 highest-retrofit-cost Missing items.
- Any Numerical Contract misalignment (these are binding — surface prominently).
- Recommendation: rerun `/vibecodingisold:init` after fixing Misaligned + Missing, OR continue with documented deferrals.

## Anti-patterns to avoid

- Do **not** overwrite the target file under any circumstances. Audit is read-only on the source plan.
- Do **not** report "all good" if Numerical Contracts are misaligned — they are binding.
- Do **not** classify Missing items as "low priority" without checking the role file's "Estimated time to retrofit" field.

# Contributing to vibecodingisold

Thanks for considering a contribution. This project is a knowledge-injection layer, not a typical code library, so contribution conventions are stricter than usual — every change touches the canonical knowledge that downstream users rely on for production decisions.

## What we accept

- **Bug fixes to existing items** — wrong source citation, broken cross-reference, misaligned Numerical Contract, typo in code example.
- **New items proposed for V1.1+** — must follow the 9-field item template and cite ≥2 Tier-1 primary sources.
- **New profile proposals for V2** — must include the trigger logic, the Mandatory subset filter, and at least one worked example.
- **Integration improvements** — bug fixes to existing integrations under `integrations/`, or proposals for new tool integrations.
- **Plugin improvements** — bug fixes to commands, skill, or smoke-test under `plugins/vibecodingisold/`.

## What we do NOT accept (without prior discussion via issue)

- Items without Tier-1 sources or without the 9-field template filled.
- Changes to Numerical Contracts (`core/_conflict-resolutions.md`) — these are binding across all roles. Open an issue first.
- Direct edits to `core/PLAN-REQUIREMENTS.template.md` — it is regenerated from role files. Edit the source role file instead.
- Changes that break the source-of-truth hierarchy (see below).

## Source-of-truth hierarchy

When in doubt about which file to edit:

1. `core/_conflict-resolutions.md` — Brain decisions, BINDING. Numerical Contracts are non-negotiable.
2. `core/roles/<role>.md` — canonical item definitions. All other files are derivatives.
3. `core/PLAN-REQUIREMENTS.template.md` — Master aggregate. If it diverges from a role file, the role file wins.
4. `core/profiles/*.md` — filtered subsets. Must stay consistent with role files.
5. `integrations/*` — tool-specific re-formats. Acceptable lag behind role files.
6. `plugins/vibecodingisold/core/*` — vendored copy of root `core/`. **Always sync via `scripts/sync-core.ps1` or `.sh`** — never edit directly.

## How to fix an item

1. Edit the canonical role file under `core/roles/<role>.md`.
2. Check `core/_cross-references.md` — propagate to dependent items if needed.
3. Check the 8 Numerical Contracts table in `core/_conflict-resolutions.md` — if your change touches one of those values, update every file it appears in.
4. Re-generate or patch `core/PLAN-REQUIREMENTS.template.md` to reflect the change.
5. Re-generate or patch any affected `core/profiles/<profile>.md`.
6. Re-vendor the plugin core: `plugins/vibecodingisold/scripts/sync-core.ps1` (Windows) or `sync-core.sh` (POSIX).
7. Run `plugins/vibecodingisold/scripts/smoke-test.ps1` (or `.sh`) to verify nothing is broken.
8. Open a PR with one logical change per commit. Use Conventional Commits format.

## Item template (for new items)

Every item MUST contain all 9 fields:

1. **What exactly** — concrete pattern, no slogans.
2. **Why mandatory** — failure mode + real-world citation (postmortem, incident report, public CVE).
3. **Minimum implementation** — compileable code in the default stack (TypeScript+Node + Postgres) unless the item is stack-specific.
4. **Failure modes of the minimum implementation** — what breaks if the minimum is shipped naively.
5. **Validation method** — concrete test or command that proves the item is implemented correctly.
6. **Why AI tools systematically miss this** — LLM-behavior-specific category (one of the 7 in `core/anti-patterns.md`).
7. **Sources** — ≥2 Tier-1 primary sources from `.planning/worker-briefings/_shared/source-tier-index.md`.
8. **Cross-references** — other items this depends on or implies.
9. **Estimated time to retrofit** — hours/days/weeks/quarters if you wait until production to add it.

## Plugin development workflow

When changing anything under `plugins/vibecodingisold/`:

1. Edit the source files (commands, SKILL.md, scripts).
2. If you touched anything that consumes `core/` files, run `sync-core.ps1` or `.sh`.
3. Run `smoke-test.ps1` or `.sh` — it should pass with 0 errors.
4. Test the install locally: `/plugin uninstall vibecodingisold@vibecodingisold` → `/plugin install vibecodingisold@vibecodingisold`.
5. Verify a slash command works in a real project terminal.

## Reporting bugs

Use the issue templates in `.github/ISSUE_TEMPLATE/`:

- **bug_report.md** — broken behavior, wrong source, misaligned contract.
- **new_item_request.md** — proposing a new Mandatory item.
- **profile_request.md** — proposing a new project-type profile.

For security-sensitive issues (e.g., a Mandatory item teaches an insecure pattern), email instead of opening a public issue.

## License

By contributing, you agree your contribution is licensed under MIT.

<!-- VCIO CONTRIBUTING.md COMPLETE -->

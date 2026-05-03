## What does this PR change?

Describe the change in 2–3 sentences. Cite which files and which items are affected.

## Source-of-truth checklist

If this PR touches canonical knowledge, confirm the propagation chain:

- [ ] Edited the canonical role file under `core/roles/<role>.md`
- [ ] Checked `core/_cross-references.md` for dependent items
- [ ] If a Numerical Contract changed: updated every file it appears in (see contracts table in `core/_conflict-resolutions.md`)
- [ ] Updated `core/PLAN-REQUIREMENTS.template.md` if needed
- [ ] Updated affected `core/profiles/<profile>.md`
- [ ] Updated affected files under `integrations/`
- [ ] Re-vendored plugin core: ran `plugins/vibecodingisold/scripts/sync-core.ps1` or `.sh`
- [ ] Smoke-test passes: `plugins/vibecodingisold/scripts/smoke-test.ps1` or `.sh`

## Item template compliance (if adding/editing an item)

- [ ] All 9 fields filled
- [ ] ≥2 Tier-1 primary sources cited
- [ ] AI-failure-mode field is specific (not generic)
- [ ] Validation method is a concrete test or command, not a slogan

## License

- [ ] I confirm this contribution is licensed under MIT.

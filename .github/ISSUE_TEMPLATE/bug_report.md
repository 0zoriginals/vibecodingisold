---
name: Bug report
about: Report a wrong source, broken cross-reference, or misaligned Numerical Contract
title: "[bug] "
labels: bug
---

## Where is the bug?

- Role file: `core/roles/<role>.md` Item N
- OR profile file: `core/profiles/<profile>.md`
- OR plugin file: `plugins/vibecodingisold/...`
- OR integration: `integrations/<tool>/...`

## What is wrong?

A clear, specific description. Quote the exact text that is incorrect.

## What is the correct version?

Cite the canonical source if known (e.g., updated spec URL, postmortem URL, CVE).

## Impact

- [ ] Blocks production decisions
- [ ] Misleads users into insecure pattern
- [ ] Cosmetic / documentation only

## Numerical Contract impact?

If this bug touches one of the 8 Numerical Contracts in `core/_conflict-resolutions.md`, list which one and which other files need updating in lockstep.

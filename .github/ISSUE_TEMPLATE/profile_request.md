---
name: New profile proposal
about: Propose a new project-type profile for V2
title: "[profile] "
labels: new-profile
---

## Profile name

Suggest a kebab-case name (e.g., `iot-firmware`, `data-pipeline`, `desktop-app`).

## Why isn't an existing profile sufficient?

The 6 V1 profiles are: `b2b-saas-web`, `b2c-saas-web`, `marketplace`, `ai-wrapper`, `mobile-app`, `internal-tool`.

Explain which existing profile is closest and which item subset it gets wrong for your use case.

## Profile signature

What signals identify a project as fitting this profile?

- Stack hints:
- Compliance hints:
- Deployment target hints:
- Scale hints:
- Other:

## Mandatory subset

Walk through the 7 roles and indicate which items from each role are Mandatory for this profile, which become Conditional, and which can be Flag-and-Defer.

(Reference the role files: `core/roles/architect.md` through `core/roles/qa.md`.)

## Additional items needed?

If this profile requires items that don't yet exist in the canonical knowledge, open separate `new_item_request.md` issues and link them here.

## Worked example

Provide a brief worked example (fictional product) that fits this profile, similar in shape to `examples/b2b-saas-example.md` or `examples/mobile-app-example.md`.

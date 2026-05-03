---
name: New item proposal
about: Propose a new Mandatory / Conditional / Flag-and-Defer item for V1.1+
title: "[item] "
labels: new-item
---

## Which role does this belong to?

- [ ] architect
- [ ] backend
- [ ] database
- [ ] security
- [ ] devops
- [ ] sre
- [ ] qa

## Item draft (must fill all 9 fields)

**1. What exactly** — concrete pattern, no slogans.

**2. Why mandatory** — failure mode + real-world citation (postmortem, incident, CVE with URL).

**3. Minimum implementation** — compileable code (default stack TypeScript+Node + Postgres unless stack-specific).

**4. Failure modes of the minimum implementation** — what breaks if shipped naively.

**5. Validation method** — concrete test or command.

**6. Why AI tools systematically miss this** — which LLM-behavior category from `core/anti-patterns.md`.

**7. Sources** — ≥2 Tier-1 primary sources.

**8. Cross-references** — other items this depends on or implies.

**9. Estimated time to retrofit** — hours/days/weeks/quarters.

## Profile applicability

For which of the 6 profiles is this item Mandatory? Conditional? Flag-and-Defer?

- b2b-saas-web: M / C / F / N
- b2c-saas-web: M / C / F / N
- marketplace: M / C / F / N
- ai-wrapper: M / C / F / N
- mobile-app: M / C / F / N
- internal-tool: M / C / F / N

## Why isn't this covered by an existing item?

Cite which items you've checked and why they don't cover this gap.

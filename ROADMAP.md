# Roadmap

> Public roadmap for vibecodingisold. Subject to change based on dogfooding feedback and user adoption signals.

## V1.0 (current — 2026-05-03)

Shipped. 314 items, 6 profiles, 6 worked examples, 5 tool integrations, Claude Code plugin, 6 CI validators.

See [CHANGELOG.md](CHANGELOG.md) for the full V1.0 inventory.

## V1.x — close named V1 gaps (target: Q3 2026)

Driven by dogfooding feedback (`.planning/gaps.md` log) plus the gaps the V1 profiles already flag inline:

- ASVS 4.0.3 → 5.0 section-number refresh in `core/roles/security.md` (low-effort, high-value)
- LLM cost monitoring per user/tenant item (closes ai-wrapper gap 1)
- RAG indices security model item (closes ai-wrapper gap 2)
- Output safety filters item (closes ai-wrapper gap 3, sharpens security 49)
- LLM evaluation harness item (closes ai-wrapper gap 4)
- Prompt-version registry item (closes ai-wrapper gap 5)
- Trust & safety item bundle for marketplace (closes marketplace gap 1)
- Escrow / payout / split state machine items for marketplace (closes marketplace gap 2)
- Two-sided rating + reputation items for marketplace (closes marketplace gap 3)
- Search ranking + matching item for marketplace (closes marketplace gap 4)
- Push notifications item for mobile (closes mobile gap 1)
- App Store / Play Store policy hooks item for mobile (closes mobile gap 2)
- On-device storage encryption item for mobile (closes mobile gap 3)
- Deep links / Universal Links item for mobile (closes mobile gap 4)
- Certificate pinning + attestation item for mobile (closes mobile gap 5)

V1.x increments ship as 1.0.X minor releases when item-add-ready. No fixed schedule — quality-gated.

## V2 — new roles + new profiles (target: Q1 2027)

Triggered by V1.x stabilization plus 5+ verified user adoptions.

- **Mobile-Engineer role** — full mobile-platform-specific items (currently flagged as gaps in mobile-app profile)
- **UI/UX-Designer role** — design system, accessibility-beyond-axe, information architecture, dark-mode discipline
- **Data-Engineer role** — pipeline patterns, schema evolution for analytics, data quality SLOs
- **Compliance/Legal role** — SOC 2 evidence chain, GDPR/CCPA execution playbooks, sub-processor management
- **Cost-Engineering role** — unit economics, FinOps patterns, multi-cloud cost arbitrage
- **AI-Engineer role** — full LLM-product items (currently flagged as gaps in ai-wrapper profile)
- **Profile splits:** B2B-SaaS may split into "early-stage" vs "enterprise-ready"; b2c into "subscription" vs "ad-supported"
- **Multi-language stack examples:** Python, Go, Rust alongside the TypeScript/Node default

## Out of scope (not planned)

- UI/UX scaffolding (we are knowledge, not codegen)
- Specific vendor recommendations (we say "buy X-class"; we don't pick the vendor)
- Marketing / sales / pricing (engineering knowledge only)
- Multi-language docs (English only Day 1; community translations welcome but not maintained)
- Conference circuit / paid talks (not a business)

## How items get added or changed

See [.planning/MAINTAINER-GUIDE.md](.planning/MAINTAINER-GUIDE.md). Quick path:

1. **New item:** re-brief pattern (single Subagent + 9-field template + ≥2 Tier-1 sources + AI-failure-mode category)
2. **Item edit:** edit the role file, propagate to profiles + integrations + plugin vendoring, run all 6 CI validators
3. **Numerical contract change:** edit `core/_conflict-resolutions.md` first, then propagate to every referenced role file — `validate-numerical-contracts.py` catches drift

## Decision principles

- **Stability-First:** halbe Sachen verboten. Items ship complete or not at all.
- **Honesty over completeness:** V1 gaps are flagged inline, not hidden.
- **Tier-1 sources only:** every item cites ≥2 Tier-1 primary sources. No "best practice" without citation.
- **Maintainable by one person:** the maintenance burden of an item must justify its inclusion.

## Influence

If you have a strong case for a V1.x or V2 item, [open an issue](https://github.com/0zoriginals/vibecodingisold/issues) with:

- the failure mode the item prevents (with real-world citation)
- a sketch of the 9-field template
- which profile(s) it applies to
- whether it's Mandatory / Conditional / Flag-and-Defer

We won't add items just because they sound smart. We add items that have a measurable failure mode and a fix-pattern that AI tools systematically miss.

<!-- ROADMAP.md V1.0 LAUNCH COMPLETE -->

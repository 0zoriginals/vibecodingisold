# Worked Examples

Six end-to-end walkthroughs — one per project profile — showing exactly how the 314-item knowledge base changes the plan an AI tool produces. Each example uses a fictional product to make the difference concrete and citable.

If you read only one, read **`b2b-saas-example.md`** (HiringDesk). It is the densest case (no V1 gaps to honestly flag, full 264-item profile activation), and the Step 5 delta-bilanz is the cleanest demonstration of "what `vibecodingisold` adds that a vanilla AI plan would have skipped."

---

## Index

| Profile | Example | Fictional product | Profile-specific lens |
|---|---|---|---|
| `b2b-saas-web` | [b2b-saas-example.md](b2b-saas-example.md) | **HiringDesk** — multi-tenant ATS for HR teams, Stripe billing, GDPR, internal LLM resume-parsing | Densest case, no V1 gaps to flag |
| `b2c-saas-web` | [b2c-saas-web-example.md](b2c-saas-web-example.md) | **PantryPal** — consumer recipe organizer with pantry tracking, freemium, Stripe consumer billing | Anti-abuse cluster + CDN/WAF + RUM as elevated concerns |
| `marketplace` | [marketplace-example.md](marketplace-example.md) | **BoardSwap** — peer-to-peer board game rental marketplace, Stripe Connect with escrow | 4 V1 gaps honestly flagged: trust&safety, escrow state machine, two-sided rating, search ranking |
| `ai-wrapper` | [ai-wrapper-example.md](ai-wrapper-example.md) | **CaseLens** — legal-brief summarization copilot, RAG over CourtListener + firm briefs | 5 V1 gaps honestly flagged: cost monitoring, RAG security, output filters, eval harness, prompt registry |
| `mobile-app` | [mobile-app-example.md](mobile-app-example.md) | **ShelfTrack** — B2C mobile inventory app, React Native, on-device LLM recipe suggestion | 5 V1 gaps honestly flagged: push, app-store, on-device encryption, deep links, cert pinning |
| `internal-tool` | [internal-tool-example.md](internal-tool-example.md) | **OpsConsole** — internal admin console for fictional 250-employee SaaS Lattica, SOC 2 in scope | "Internal does NOT mean unsafe": 184 items, 8 explicit operational skips with ADR-numbers, security stays full |

---

## How to read these

Each example follows the same Step 1 — Step 7 structure:

1. **Step 1** — Filling the Context Profile (the YAML block that anchors the rest)
2. **Step 2** — Activating the profile (which items light up, which are skipped/deferred and why)
3. **Step 2b** — *Honest about V1 gaps* (only for marketplace, ai-wrapper, mobile-app — profiles with documented gaps)
4. **Step 3** — Feeding the AI tool (the slash-command sequence)
5. **Step 4** — The plan AI produced (10-12 phases dense with item cross-references)
6. **Step 5** — What's missing (delta bilanz: vanilla AI plan vs vibecodingisold-augmented plan, with item counts per category)
7. **Step 6** — What the user still has to fill in (vendor choices, SLO numbers, domain modeling, UI/UX, marketing — explicitly out of scope)
8. **Step 7** — What V1.1 should add (dogfooding-driven candidates specific to that example's product)

The cross-references in Step 4 use the format `(role.md Item N)` or the abbreviated `(**role N**)` — both point at the same canonical item in `core/roles/<role>.md`. Every reference is verified to exist; we do not cite items that aren't there.

---

## Why fictional products?

The examples teach the *pattern*, not a specific stack. Real products have specific business models, specific compliance regimes, specific scale constraints — none of which generalize. Fictional products let us pin the example to a plausible scenario without committing to a particular real company's choices.

Each fictional product is realistic enough that you can map your own product onto it: HiringDesk is structurally any B2B SaaS with Stripe + GDPR + per-tenant data; CaseLens is structurally any RAG product with multi-tenant document isolation; OpsConsole is structurally any internal tool with production data access.

---

## What these examples are NOT

- **Not a tutorial.** They show the output, not the keystrokes. For setup, see the root [README.md](../README.md).
- **Not a substitute for reading the role files.** They illustrate the items in context, but the canonical specification lives in `core/roles/<role>.md`.
- **Not exhaustive.** Each example references 80-140 items. The full 314 are in the role files.
- **Not endorsements of specific vendors.** When an example picks Hetzner, Stripe, Anthropic, Okta, etc. — those are illustrative concrete choices, not recommendations. Vendor selection is in Step 6 of every example as a founder-decision.

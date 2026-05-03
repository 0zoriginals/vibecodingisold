---
type: documentation
template: usage-guide
generated_at: 2026-05-02
---

# Usage Guide — Choosing the right prompt template

> Decision tree for picking the right prompt for your situation.

## Decision tree

```
Do you already have a written plan/spec/PRD?
├── YES → audit-existing-spec.md
│
└── NO → Do you know what your project type is?
    ├── YES + want max coverage + have long-context model
    │       → init-requirements-full.md
    ├── YES + want focused, profile-specific audit
    │       → profiles/<your-project-type>.md
    ├── NO  + want broad audit
    │       → init-requirements-compact.md
    └── ANY + just want a 60-second sanity check
            → quick-check.md
```

## Detailed scenarios

### "I have a project idea, no plan yet"

Use `init-requirements-compact.md` (or your profile's prompt in `profiles/`). It will produce a checklist of what your plan needs to address, organized by what's already addressed (Section 1) vs what's missing (Section 2), with the top-5 highest-leverage items called out (Section 4). Treat the response as a first-draft plan you then iterate on.

### "I have a draft plan, want it checked"

Use `audit-existing-spec.md`. Paste your full plan into the placeholder. The model will hunt for evidence of each Mandatory item, classify gaps by retrofit cost, and tell you which gaps must be fixed before any code, which before MVP launch, and which can wait. The retrofit-cost classification is the key output — it tells you WHEN to fix each gap.

### "Quick gut-check"

Use `quick-check.md`. Twenty most-critical items, YES/NO/PARTIAL response, three worst gaps called out, single-word verdict. Designed for "I'm about to commit to this plan, anything obviously broken?" moments. ~60 seconds round-trip.

### "I have a huge context window, want maximum coverage"

Use `init-requirements-full.md`. All 314 items, full anti-pattern catalog, full numerical contracts, full profile descriptions. Only fits in:

- Claude (Sonnet 4.6, Opus 4.7, any 200k+ context window)
- GPT-5 reasoning / GPT-4.1 long context
- Gemini 1.5 Pro / Gemini 2.0+
- Local models with 128k+ context (Llama 3.1 70B, etc.)

Avoid for: ChatGPT free tier, Claude.ai free tier, Gemini free, any 8k-context local model.

### "I know my project type, want a focused audit"

Use `profiles/<your-type>.md`. Six profiles available:

| Profile | Best for | Approx tokens |
|---|---|---|
| `b2b-saas-web` | Subscription web app sold to businesses; multi-tenant Postgres; SOC 2/GDPR; ~10k–100k DAU. Examples: Linear, PostHog, Notion. | ~2,800 |
| `b2c-saas-web` | Consumer-facing web app; many users low ARPU; high abuse surface; GDPR. Examples: Spotify, Duolingo, Strava. | ~2,400 |
| `mobile-app` | Mobile-first product (iOS/Android/RN/Flutter) with web-callable backend. Backend portion only — V1 gaps flagged inline. | ~2,000 |
| `ai-wrapper` | LLM as core product feature; prompt injection / cost runaway / streaming UX dominate. V1 gaps flagged inline. | ~2,000 |
| `marketplace` | Multi-sided platform with payments (Stripe Connect / Adyen MarketPay). V1 gaps for trust&safety / escrow / matching. | ~2,200 |
| `internal-tool` | Internal admin/ops dashboard; relaxed availability (99%); SSO via IdP. Most relaxed profile. | ~1,500 |

The profile prompts are SHORTER than the universal compact prompt because they exclude items that don't apply to your profile. They also call out profile-specific emphasis (highest-leverage items) that the universal prompt doesn't.

## Rules for ALL prompts

- The CONTEXT block at the top is mandatory. The prompt won't produce useful output without your project specifics filled in.
- Reply must follow the OUTPUT FORMAT specified in the prompt. If the model deviates, push back: "Re-format strictly per the OUTPUT FORMAT in my prompt."
- If the model adds Disclaimers, Notes-from-the-AI, or "I hope this helps" padding, ignore. The signal is in the structured sections.
- Numerical contracts are CANONICAL. If your plan or the model's response disagrees with them, the contract value wins (these are derived from cross-role synthesis and break things if they drift).

## When to escalate to a real audit

These prompts are pre-planning gates. They don't replace:

- A real third-party penetration test (security Item 42) — required before SOC 2 audit or first enterprise contract.
- A real code review by a senior engineer for compliance-critical paths (payment flows, auth flows, GDPR endpoints).
- Adversarial review by a second LLM (e.g., Codex / GPT-5) for the highest-stakes paths.
- Static security analysis tools (SAST: Semgrep, CodeQL, SonarQube; dep-scan: Snyk, Trivy) that run continuously in CI.

These prompts give you the planning-time defense. The runtime defense is a separate layer.

## When the prompts disagree with each other

The compact and full versions are derived from the same source (`core/PLAN-REQUIREMENTS.template.md`). Profile prompts FILTER the same source by project type. If you see a contradiction:

1. Check the source file `core/PLAN-REQUIREMENTS.template.md` for the canonical statement.
2. Check `core/_conflict-resolutions.md` for any documented conflict resolution.
3. The numerical contracts table in `init-requirements-full.md` is canonical for any number-valued item.

If you find a real contradiction, file an issue against the vibecodingisold repo — the synthesis pipeline treats numerical drift as a failure gate, so it should not happen.

## Combining prompts

Yes, you can run multiple prompts on the same project:

- **`profiles/<type>.md` then `audit-existing-spec.md`**: Use the profile prompt to draft a plan, then iterate, then audit the iterated plan with audit-existing-spec.
- **`quick-check.md` after every plan iteration**: Cheap re-check after each major plan revision.
- **`init-requirements-full.md` as a "pre-implementation" gate**: Before scaffolding code, run the full version on your final plan.

The prompts are stateless — each is self-contained. There is no required order.

<!-- PROMPT usage-guide.md COMPLETE -->

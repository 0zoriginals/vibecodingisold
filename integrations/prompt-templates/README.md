---
type: integration-readme
integration: prompt-templates
generated_at: 2026-05-02
generated_by: distribution-subagent
files: 12
---

# Plain-Prompt Templates — vibecodingisold

> Tool-agnostic copy-paste prompts. Works with ChatGPT, Claude.ai, Gemini, local models — anything that accepts free-form text. No CLI, no extension, no skill required.

## What these templates are

Each file in this directory is a self-contained prompt. You paste it into your LLM chat UI, fill in the project context block, and the model returns an audit of your plan against senior-engineering-grade Mandatory items distilled from `core/PLAN-REQUIREMENTS.template.md` (314 items across 7 roles: architect, backend, database, security, devops, sre, qa).

There are no external dependencies. The prompt carries the rules with it.

## Three usage patterns

**(a) Compact prompt — `init-requirements-compact.md`.** ~10-15 KB, ~80 most-critical items in 1-line each. Fits comfortably in any chat UI context window (ChatGPT free, Claude.ai free, Gemini, local 8k-context models). Use when you want a fast cross-cutting audit and you can tolerate "the most important 80, not all 314". This is the flagship template.

**(b) Full prompt — `init-requirements-full.md`.** ~50-80 KB, all 314 items + full anti-pattern catalog + numerical contracts. Only fits in 1M-context Claude Opus, 200k-context GPT-5, or similar long-context models. Use when you want maximum coverage and your model can hold it.

**(c) Profile-only prompt — `profiles/<your-project-type>.md`.** ~5-8 KB each. Pre-filtered to your project type so you skip the irrelevant items. Use when you know your project type and want the most-targeted audit. Six profiles: b2b-saas-web, b2c-saas-web, mobile-app, ai-wrapper, marketplace, internal-tool.

## Token-budget guidance per pattern

| Template | Approx tokens | Works in |
|---|---|---|
| `quick-check.md` | ~700 | Any model, any context window |
| `init-requirements-compact.md` | ~3,500 | Any model with ≥8k context |
| `audit-existing-spec.md` | ~3,200 + your plan | Any model with ≥8k context (size depends on plan length) |
| `profiles/internal-tool.md` | ~1,500 | Any model |
| `profiles/mobile-app.md` | ~2,000 | Any model |
| `profiles/ai-wrapper.md` | ~2,000 | Any model |
| `profiles/marketplace.md` | ~2,200 | Any model |
| `profiles/b2c-saas-web.md` | ~2,400 | Any model |
| `profiles/b2b-saas-web.md` | ~2,800 | Any model |
| `init-requirements-full.md` | ~22,000 | Claude (any 200k+ context), GPT-5, Gemini 1.5 Pro |

(Token estimates are 4 chars/token rule-of-thumb; actual values vary by tokenizer. Add ~500-2,000 tokens for the LLM's response.)

## Which file to use when

See `usage-guide.md` for the decision tree. Short version:

- "I have a project idea, no plan yet" → `init-requirements-compact.md` or `profiles/<type>.md`
- "I have a draft plan, want it audited" → `audit-existing-spec.md`
- "Quick gut-check, ~60 seconds" → `quick-check.md`
- "Long-context model available, want maximum coverage" → `init-requirements-full.md`

## How to use any prompt

1. Copy the entire file contents.
2. Paste into your LLM chat UI as a single message.
3. The CONTEXT block at the top has placeholders — replace with your project specifics (5-10 lines).
4. Send.
5. The LLM responds in the format the prompt specifies (typically: items addressed, items missing, conditional items to consider, top-N highest-leverage additions).

## Why these prompts work

LLMs default to the most popular pattern in their training corpus, which is dominated by 2018-era bootcamp tutorials. Production-grade defenses (Idempotency-Key headers, Argon2id, RLS, lock_timeout, transactional outbox, region-aware data models, fencing tokens on distributed locks) are correct but underrepresented vs simpler-and-broken alternatives. Without explicit forbidding, the LLM ships the popular wrong answer.

These prompts work by giving the LLM the negative cases — "do this, not that" — before it starts planning, so it cannot fall into the default. See `core/anti-patterns.md` for the cross-cutting catalog of patterns this catches.

## Files in this directory

- `README.md` — this file
- `init-requirements-compact.md` — flagship ~80-item universal prompt
- `init-requirements-full.md` — long-context-model variant with all 314 items
- `audit-existing-spec.md` — for users with an existing plan
- `quick-check.md` — 60-second gut-check, ~20 items
- `usage-guide.md` — decision tree for choosing a template
- `profiles/b2b-saas-web.md` — B2B SaaS profile-filtered prompt
- `profiles/b2c-saas-web.md` — B2C SaaS profile-filtered prompt
- `profiles/mobile-app.md` — Mobile app + backend profile-filtered prompt
- `profiles/ai-wrapper.md` — LLM-product profile-filtered prompt
- `profiles/marketplace.md` — Multi-sided platform profile-filtered prompt
- `profiles/internal-tool.md` — Internal admin tool profile-filtered prompt

<!-- PROMPT README.md COMPLETE -->

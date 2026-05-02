---
name: vibecodingisold
status: active
created: 2026-05-02
owner: Yusuf Can Öz
license: MIT
---

# Project: vibecodingisold

## Mission (one sentence)
Bridge the gap between Context Engineering and AI Planning by injecting senior-engineering-grade Mandatory Requirements into project context before any AI tool starts planning a build.

## Position in the AI-coding pipeline
Stage 2 of 4: Context → **vibecodingisold** → Planning → Execution.

We are NOT:
- A coding agent
- A planning tool
- A linter / static analyzer
- A code-review tool

We ARE:
- A pre-planning knowledge injection layer
- Tool-agnostic Markdown source of truth
- Optional tool-specific distribution layers (Cursor, Cline, Aider, Claude Code skill, plain prompt template)

## Target users
- Solo founders shipping AI-generated SaaS
- Indie hackers / vibe-coders without senior engineering background
- Small teams using AI-coding tools for production builds
- Agencies delivering AI-built products to clients (Orion-style)

## Success criteria for V1
1. **Content depth:** 7 roles × ≥25 Mandatory Items each = ≥175 items
2. **Citation discipline:** Every item has ≥2 Tier-1 primary sources
3. **AI-failure-mode field:** Every item explains *why AI tools miss it*
4. **Tool coverage:** 4 distribution layers (Claude Code, Cursor, Cline, Aider) + plain Markdown + plain prompt
5. **Project-type coverage:** 6 profiles (B2B SaaS, B2C SaaS, Mobile, AI Wrapper, Marketplace, Internal Tool)
6. **Adversarial-validated:** Every output passed through Adversarial-Review phase before Synthesis
7. **Self-dogfooded:** Used on at least one real Yusuf project before public launch

## Out of scope for V1
- UI/UX design system specs (separate role, V2)
- ML/Data Engineering roles (V2 — only AI Wrapper profile in V1)
- Mobile-platform-specific items beyond cross-platform basics
- Compliance / Legal / Finance roles (V2)
- Empirical validation pipeline with reference projects (V2 — V1 uses real Yusuf-project usage as validation)
- Senior-engineer pre-launch reviews (V2)

## Strategic frame
Public OSS launch with goal of becoming the canonical pre-planning layer for AI-coding. Realistic star target: 1k-3k in 6 months, 5k-10k in 12 months with weekly maintenance.

Side benefit: serves as quality gate for Yusuf's own client deliverables (Orion). Acts as marketing asset positioning Yusuf as the "AI-coding done right" expert.

## Build approach
Brain-Worker Orchestration (Hybrid path). See `~/.claude/methodology/brain-worker-orchestration.md` or `C:\Users\SYusu\Desktop\brain-worker-orchestration.md`.

- Brain (this Claude session, Opus): plans, briefs, reviews, consolidates.
- Tiefe-Research-Worker (separate Terminals): one per role, `claude --dangerously-skip-permissions`.
- Adversarial / Synthesis / Distribution / Launch: Subagents within Brain session.

## Key decisions locked in
- **Name:** vibecodingisold
- **License:** MIT
- **Default code stack for examples:** TypeScript / Node + Postgres
- **Path:** C:\Users\SYusu\Desktop\REPOS\vibecodingisold
- **Item template:** 9 mandatory fields per item (see `_shared/item-template.md`)
- **Source standard:** ≥2 Tier-1 primary sources per item, halluzinated sources = output reject
- **Distribution layers:** Markdown (canonical) + Cursor + Cline + Aider + Claude Code Skill + plain prompt
- **GSD is optional:** product works for any planning tool, GSD is one of many

## Owner / Communication
Yusuf orchestrates Worker-Terminals. Brain (Claude) handles all internal subagent work and consolidation. Yusuf's touchpoints per phase: ~3 (terminal start, "all done" signal, final review).

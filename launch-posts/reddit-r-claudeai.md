# Reddit /r/ClaudeAI (and /r/cursor cross-post) — Launch Post

Submitted to /r/ClaudeAI on Day 3. Cross-posted to /r/cursor with a tweaked
intro the same day. Audience is Claude Code / Cursor power users who care
about the skill format, integration mechanics, and orchestration patterns.

---

**Title (/r/ClaudeAI):**
```
Released vibecodingisold — a Claude Code skill that injects 314 senior-engineering items into your project context before any /plan invocation
```

**Title (/r/cursor variant):**
```
Released vibecodingisold — Cursor rules pack with 314 senior-engineering items. Drop into .cursor/rules/ and Cursor enforces them during plan + code mode.
```

**Body** (~370 words, /r/ClaudeAI version):

```
Just released this and figured this subreddit would be the right audience.

vibecodingisold is a tool-agnostic Markdown knowledge base that closes the
gap between context-engineering and AI-planning. Specifically: 314 mandatory
senior-engineering items (idempotency, RLS, audit logs, kill switches, ReDoS
protection, etc.) that an AI tool will not add to your spec unless you tell
it to. Stage 2 of a 4-stage pipeline:

Context Engineering → vibecodingisold → AI Planning → Execution

For the Claude Code crowd specifically, the skill lives at
integrations/claude-code-skill/. Symlink it into ~/.claude/skills/vibecodingisold
and the following commands become available:

  /vibecodingisold init [profile]
    Loads the profile-filtered slice (b2b-saas-web, b2c-saas-web, mobile-app,
    ai-wrapper, marketplace, internal-tool) into the current session as a
    pre-planning brief.

  /vibecodingisold role [name]
    Loads a single role's items on demand (architect | backend | database |
    security | devops | sre | qa). Use when you want to deep-dive on one
    aspect without paying for all 314 items in context.

  /vibecodingisold audit
    Compares an existing plan / spec / codebase summary against the 314-item
    set and outputs a gap list ranked by retrofit cost.

The token-efficient model is the on-demand role loading. Instead of paying
for the full 314-item context every turn, you load the architect role for
the architecture phase, swap to the backend role for the API design phase,
and so on. The master template (PLAN-REQUIREMENTS.template.md) is ~64KB —
fits any modern context window if you do want to load everything once.

GSD users — the skill plays well with /gsd:plan-phase. Invoke
/vibecodingisold init [profile] before the planning prompt fires; the items
become part of the planning context the same way GSD's other planning
artefacts do. No hooks needed.

Honest about V1 limits: no Mobile-Engineer role yet (mobile profile flags 5
gaps), no ML-Engineer role for AI-product builders, no UX-Designer role,
no Compliance-Officer role. ASVS 4.0 not 5.0 — V1.x will catch up.

Methodology meta: built using Brain-Worker Hybrid orchestration. One Opus
session orchestrating, seven dangerously-skip-permissions Sonnet research
worker terminals (one per role), then synthesis and adversarial-review
subagents inside the Brain session. Doc in the repo if anyone wants the
pattern for their own multi-phase content build.

Repo: https://github.com/YOUR-GH-HANDLE/vibecodingisold
B2B-SaaS worked example: https://github.com/YOUR-GH-HANDLE/vibecodingisold/blob/main/examples/b2b-saas-example.md

MIT-licensed. Looking for skill-format feedback specifically — what
commands would you want that aren't there yet?
```

---

## Notes on the submission

**Title strategy.** /r/ClaudeAI rewards specificity about Claude Code mechanics. Leading with "Claude Code skill that injects 314 ... before any /plan invocation" tells the reader exactly what the artefact is and where it plugs in. The /r/cursor variant pivots to Cursor-rules-pack framing because that subreddit cares about integrations as `.cursor/rules/` files.

**Body opening.** "Tool-agnostic Markdown knowledge base" up front, then "for the Claude Code crowd specifically" — this prevents the predictable comment "but does it work with Cursor too?" by establishing scope before drilling into Claude-specific details.

**Token-efficiency callout.** This is the most important paragraph for /r/ClaudeAI. Power users on this subreddit obsess over context-window economics. Explaining the on-demand role-loading model up front pre-empts the "isn't 314 items going to blow my budget?" objection.

**GSD mention.** Brief, integrated, not a hard sell. Many /r/ClaudeAI readers use GSD; mentioning compatibility costs nothing and earns goodwill from the GSD-curious. Do not over-explain GSD itself — that's a different audience.

**Methodology meta.** /r/ClaudeAI has a strong subset of users interested in Claude orchestration patterns, especially anything involving `--dangerously-skip-permissions` parallel terminals. This paragraph is bait for that subset and tends to drive the highest-engagement comments.

**Closing CTA.** "Skill-format feedback specifically — what commands would you want that aren't there yet?" is the differentiated ask. Generic "what do you think" gets generic responses. Asking for command-design input from a power-user audience tends to surface 2–3 genuinely good V1.1 candidates.

**What NOT to include:**
- Cross-references to the Hacker News or LinkedIn launches. Cross-platform amplification language reads as performative.
- Sycophancy toward Anthropic ("Claude is amazing for this"). The audience knows; flattery degrades signal.
- Comparisons to other skills by name (don't say "unlike skill X..."). Naming peers in a launch post is hostile.

**Cross-post mechanics.** /r/cursor tolerates the same content with a Cursor-framed intro and the second title variant. Wait 4–6 hours between the two posts. Reposting identical bodies same-hour gets flagged on both subreddits.

<!-- LAUNCH reddit-r-claudeai.md COMPLETE -->

# X (Twitter) Launch Thread

12 tweets. Each <=280 characters. Posted as a single thread, ~30–60 seconds apart so the algorithm reads it as cohesive. Pinned to profile for 7 days post-launch.

---

**1/12** (266 chars)

```
Knight Capital lost $440M in 45 minutes because they shipped without a runtime
kill switch.

Cloudflare went down globally for 30 minutes because one regex had no resource
limit.

GitLab almost lost everything in 2017 because all 5 backup mechanisms had
silently failed.
```

**2/12** (270 chars)

```
Each of those is a senior-engineering item that AI coding tools — Cursor,
Claude Code, Cline, Aider, Copilot — won't add to your spec unless you tell
them to.

I shipped vibecodingisold to close that gap. 314 Mandatory items, 7 roles,
6 project profiles. MIT-licensed.
```

**3/12** (276 chars)

```
The position: Stage 2 of a 4-stage AI-coding pipeline.

Context Engineering → vibecodingisold → AI Planning → Execution

It is not a coding agent.
It is not a planning tool.
It is not a linter.

It feeds your planning tool the requirements your senior team would have demanded.
```

**4/12** (272 chars)

```
What's in the 314 items, by role:

Software Architect — 39
Backend — 33
Database — 37
Security — 44
DevOps — 49
SRE — 44
QA — 37

Each item: concrete pattern, failure-mode story, copy-paste minimum
implementation, validation method, why-AI-misses-it field, ≥2 Tier-1 citations.
```

**5/12** (266 chars)

```
Three items the AI tools never add unless you ask:

Idempotency-Key on every state-changing endpoint.
- 24h TTL
- SHA-256 body hash
- 409 Problem Details on conflict
- 60s in-flight reaper

Stripe-grade. Retrofitting later means re-auditing every consumer's retry path.
```

**6/12** (273 chars)

```
Region-aware data model from Day 1.

Every tenant row carries region_id, even when single-region.

Why now: GDPR data-residency conversation comes 18 months in. Backfilling the
column means rewriting every query that touches PII and replaying every
migration. Add it Day 1.
```

**7/12** (266 chars)

```
ReDoS protection on user-input regex.

Use RE2 or equivalent (linear-time matcher). Cap regex execution time at
100ms.

Cloudflare 2019: one regex with no resource limit took the entire CDN down for
30 minutes. The fix is one library swap. The cost of skipping it is global.
```

**8/12** (271 chars)

```
How to use it depends on your stack:

Cursor → drop .cursor/rules/*.mdc into the repo.
Claude Code → install as a skill, invoke /vibecodingisold init [profile].
Cline → .clinerules at repo root.
Aider → CONVENTIONS.md at repo root.
ChatGPT → paste the prompt template.
```

**9/12** (266 chars)

```
For tools without a config convention: paste core/PLAN-REQUIREMENTS.template.md
into the system prompt. 314 items, 64KB, fits in any modern context window.

Profile-filtered slices for B2B SaaS, B2C SaaS, mobile, AI-wrapper,
marketplace, internal tool. 184–264 items each.
```

**10/12** (273 chars)

```
Honest about V1 gaps:

- No Mobile-Engineer role (mobile profile flags 5 gaps inline)
- No ML-Engineer role for AI products
- No UX-Designer role (CRO content)
- No Compliance-Officer role (HIPAA/PCI hooks present, audit prep deferred)
- ASVS 4.0 not 5.0 — V1.x will catch up
```

**11/12** (264 chars)

```
Repo: github.com/0zoriginals/vibecodingisold
B2B-SaaS worked example: github.com/0zoriginals/vibecodingisold/blob/main/examples/b2b-saas-example.md

Looking for: which items are overstated, which obvious ones are missing,
which postmortems I cited wrong. Reply or open an issue.
```

**12/12** (267 chars)

```
Methodology meta:

Built with the Brain-Worker Hybrid pattern. One Opus session orchestrating,
seven Sonnet research workers in parallel terminals (one per role), synthesis
subagents, adversarial review subagents.

Same pattern works for any multi-phase content build. Doc in repo.
```

---

## Notes on the thread

**Tweet 1 hook.** Three concrete postmortems, each readable in 4 seconds. No setup, no "in this thread we'll cover." On X, the first tweet is the algorithm's signal. If readers don't bookmark/RT in the first 30 minutes, the thread dies. Knight Capital + Cloudflare + GitLab is the densest hook available.

**Tweet 2 = name + frame.** Project name does not appear until tweet 2. The audience opts in based on the hook, not the brand.

**Tweet 3 = positioning by negation.** "Is not a coding agent / planning tool / linter" pre-empts the misread. This is the single highest-leverage tweet for the on-X audience: senior engineers who've been burned by overlapping tool categories.

**Tweets 5–7 = three concrete items.** Each item is self-contained — a reader who scrolls into the middle of the thread can still get value. This is X engagement strategy: many people read 1 tweet from the middle, not the whole thread.

**Tweet 11 = ask.** "Which items are overstated, which obvious ones are missing" inverts the launch dynamic. You're not selling; you're asking for review. High-credibility users (named senior engs, OSS maintainers) respond to this kind of CTA much more often than to "what do you think."

**Tweet 12 = methodology bait.** The Brain-Worker mention is for a specific subset of the X audience that obsesses over LLM-orchestration patterns. They're high-engagement and high-share. Including this as the closing tweet adds 10–20% to thread reach for ~free.

**What NOT to do:**

- Don't number the tweets in-text ("1/", "2/" etc.) — X auto-renders thread position. The numbering above is for your reference.
- Don't include images in the launch thread unless one of them is the demo GIF. Stock illustrations or memes signal low effort.
- Don't tag people. Tagging unrelated influencers is spam. Tagging actual contributors is fine but only if they consented.
- Don't quote-tweet your own thread later in the day to "boost it." X's algorithm penalizes self-amplification.

<!-- LAUNCH x-thread.md COMPLETE -->

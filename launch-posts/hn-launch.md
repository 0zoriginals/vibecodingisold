# Hacker News — Show HN submission

**Title** (76 chars, fits HN's 80-char hard limit):
```
Show HN: vibecodingisold – 314 senior-engineering items for AI-built code
```

**URL:** `https://github.com/YOUR-GH-HANDLE/vibecodingisold`

**Body** (582 words):

```
Hi HN,

I built vibecodingisold to close the gap I kept hitting with AI-coding tools:
they generate code well, they don't generate the right requirements. The result is
the production scaffold everyone has now seen ten times — auto-increment primary
keys, no idempotency on payment endpoints, JWT in localStorage, .env in the repo,
no rate limit on /login, no tenant_id column because "we'll multi-tenant later."
Each is a multi-day-to-multi-week retrofit. Stacked, they're a rewrite.

The bet is this: the failure mode is not generation, it's *what's missing from
the spec the LLM is given*. Senior engineers don't catch these because they
write better prompts; they catch them because they bring 7 different roles'
worth of mental checklists to the design conversation. AI tools don't have
those checklists, and the user usually doesn't either.

vibecodingisold is the missing pre-planning step. 314 Mandatory items spanning 7
roles (Software Architect, Backend, Database, Security, DevOps, SRE, QA), each
with: a concrete pattern, a failure-mode story with a real-world citation, a
copy-paste minimum implementation, a validation method, and a note on why AI
tools systematically miss it. Filtered into 6 project profiles (B2B SaaS, B2C
SaaS, mobile, AI-wrapper, marketplace, internal tool) so you can inject 184–264
relevant items instead of all 314.

It sits at Stage 2 of a 4-stage pipeline:
Context Engineering → vibecodingisold → AI Planning → Execution.
We don't replace your planning tool. We feed it. Cursor, Claude Code, Cline,
Aider, ChatGPT, plain Markdown — pick your poison; the integrations layer
distributes the same canonical content into each.

A few of the items, picked at random so you can sniff for hype:
- "Idempotency-Key as architectural commitment" — RFC-grade key format, 24h TTL,
  409 Problem Details on conflict, 60s in-flight reaper. Cited from Stripe's
  engineering blog. Knight Capital lost $440M in 45 minutes for the absence of
  the related kill-switch pattern (architect Item 39).
- "Region-aware data model from Day 1" — every tenant row carries region_id,
  even when single-region, because backfilling later requires rewriting every
  query and every PII record.
- "ReDoS protection on user-input regex" — RE2 or equivalent. Cloudflare went
  down globally for 30 minutes in 2019 because one regex had no resource limit.

Honest about V1 limits: no Mobile-Engineer role yet (the mobile profile flags 5
gaps explicitly), no ML-Engineer role for AI products, no UX-Designer role, no
Compliance-Officer role. ASVS 4.0 not 5.0 — V1.x will catch up. We don't pretend
the 314 items are complete; we list what V2 adds.

How it was built: Brain-Worker Hybrid orchestration. One Opus session as Brain,
seven dangerously-skip-permissions Sonnet terminals as research workers (one per
role), then synthesis subagents and adversarial review subagents inside the
Brain session. The methodology is documented in the repo. Roughly the same
pattern can apply to any large multi-phase content build.

Repo: https://github.com/YOUR-GH-HANDLE/vibecodingisold
Worked B2B-SaaS example: https://github.com/YOUR-GH-HANDLE/vibecodingisold/blob/main/examples/b2b-saas-example.md
MIT-licensed.

Looking for feedback from anyone who's shipped AI-built code in production.
Specifically: which items are overstated, which obvious ones are missing, and
which of the cited postmortems are misread. The V1.1 backlog is open; gap
reports get prioritized over feature requests for at least the first month.
```

---

## Notes on the submission

**Title strategy.** "Show HN: vibecodingisold" is the project name doing the work. The em-dash + quantified claim ("314 senior-engineering items for AI-built code") is the second hook. No adjectives. No "revolutionary." HN's title parser strips marketing language and so do its readers.

**Body opening.** "Hi HN" is conventional and ungimmicky. Leading with the felt pain ("the production scaffold everyone has now seen ten times") establishes shared experience without claiming superiority.

**Citations placed up front.** Knight Capital + Cloudflare are the two most recognizable postmortems on HN; mentioning them by name signals you've done the reading. Anyone who hasn't heard of those is probably not the target audience for this launch.

**Honesty paragraph.** "Honest about V1 limits" pre-empts the most common comment archetype ("it's incomplete"). Disclosing the gap before it's pointed out earns trust; defending against it after the fact looks defensive.

**Methodology paragraph.** Mentioning Brain-Worker Hybrid + dangerously-skip-permissions is bait for the methodology-curious crowd, who are typically high-engagement on HN and will boost the post. It also pre-empts "did you really build this in 2 weeks" suspicion by sketching the approach.

**Closing CTA.** "Gap reports get prioritized over feature requests for at least the first month" is the move. It's specific, it commits to maintenance, it inverts the usual launch dynamic where every comment gets treated as a feature request.

**What NOT to include in the body:**
- Star counts or download numbers from the build phase.
- Comparisons to competitor tools by name (mentioning OWASP / 12-Factor by name is fine; mentioning specific OSS projects is hostile).
- Personal-branding language ("I'm a senior engineer at...").
- Emojis. HN strips them; readers think less of you.
- Any link other than the repo, the example, and the methodology doc. Three links is the working maximum.

<!-- LAUNCH hn-launch.md COMPLETE -->

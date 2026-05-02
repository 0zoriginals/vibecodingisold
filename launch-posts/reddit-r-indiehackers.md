# Reddit /r/indiehackers — Launch Post

Submitted to /r/indiehackers on Day 4 of the launch. Founder-tool angle:
indie hackers care about velocity-without-rebuild, time-to-revenue, and
not blowing up post-launch. ~310 words.

---

**Title:**
```
I shipped a free tool that prevents your AI-built SaaS from needing a $30k post-launch security retrofit
```

**Body:**

```
Indie hacker context: I've watched too many of us ship fast with Cursor or
Claude Code, get to revenue, then hit a wall when the first compliance ask
or security incident arrives. The wall isn't "feature debt" — features are
forgivable. The wall is the architectural debt that AI tools quietly bake
into the scaffold:

- Auto-increment integer PKs (kills your sharding path the day you grow)
- No idempotency on payment endpoints (Stripe retries = double charges)
- JWT in localStorage (one XSS bug = full account takeover, every session)
- No tenant_id column ("we'll multi-tenant later" = full schema rewrite)
- No rate limit on /login (credential stuffing arrives within month one of
  any successful launch)

Each one is forgivable in isolation. Stacked, they're a 2–6 week rebuild
that you'll do under time pressure when a customer or auditor finds it.

vibecodingisold is the layer I built to fix this at the source. 314
mandatory senior-engineering items get injected into your AI tool's
context *before* it plans the build. The AI generates code that addresses
them, instead of generating clean-looking code that quietly omits them.

It's MIT-licensed, free forever, no waitlist, no upsell. Works with Cursor,
Claude Code, Cline, Aider, ChatGPT, plain Markdown. Six project profiles
(B2B SaaS, B2C SaaS, mobile, AI-wrapper, marketplace, internal tool) so
you only inject the relevant 184–264 items, not all 314.

Honest V1 limits: no mobile-engineer role yet (mobile profile flags 5 gaps
inline). No ML-engineer role for AI-product builders. No UX/CRO role.
ASVS 4.0 references not 5.0. Shipping V1 honest beats shipping V1
pretending to cover everything.

Repo: https://github.com/YOUR-GH-HANDLE/vibecodingisold
B2B-SaaS worked example: https://github.com/YOUR-GH-HANDLE/vibecodingisold/blob/main/examples/b2b-saas-example.md

If you've shipped AI-built code, I'd love to hear which item from this
list you wish you'd had before you started. Reply or open an issue.
```

---

## Notes on the submission

**Title strategy.** "Free tool that prevents a $30k post-launch security retrofit" is the indie-hacker math. The dollar figure makes the value-prop concrete; "free tool" pre-empts the "what's the catch" reflex. Avoid hyperbole in the number — $30k is realistic for a small-team retrofit (2 engineers × 3 weeks × $4–6k/wk).

**Opening framing.** "Architectural debt vs feature debt" is the indie-hacker mental model. Features are forgivable because the team can iterate; architecture is the rebuild that derails the next 2 quarters. Naming this distinction up front earns trust from the audience that has lived it.

**Concrete defect list.** Same five items as the /r/SaaS post but tighter framing — each line ends with the indie-hacker-relevant consequence (sharding-path, double charges, account takeover, schema rewrite, credential stuffing). Indie hackers process bullet lists fast; the consequences need to be in the bullet, not the explanation.

**"No waitlist, no upsell" line.** Indie hackers are saturated with "join the waitlist for v0.1 of my tool" launches. Explicitly saying "no waitlist, no upsell" pre-empts the cynicism and signals genuine OSS intent.

**Profile-filtering math.** Same as the /r/SaaS post — concrete item counts per profile reassures the reader that 314 is not a wall of context.

**Closing CTA.** "Which item from this list you wish you'd had" is the indie-hacker version of the ask. The audience is heavy on "I learned this the hard way" stories and that framing surfaces them.

**What NOT to include:**
- Star counts, GitHub-traffic numbers, or "trending on HN" type cross-platform crowing. /r/indiehackers users actively downvote it.
- Founder-cred language ("I'm a senior engineer at ..."). The subreddit prefers practitioner framing over title framing.
- Explicit pricing-tier language ("the free tier covers..."). MIT-licensed forever is the entire pitch; introducing tier language muddies it.

**Posting time.** /r/indiehackers is most active Tue–Thu, 14:00–17:00 UTC (reaches both EU end-of-workday and US-East mid-morning). Avoid weekends — the subreddit goes quiet.

**Engagement protocol.** /r/indiehackers expects the poster to respond personally to every comment in the first 6 hours. Generic responses ("thanks!") get downvoted; specific responses ("which AI tool were you using when you hit that?") get upvoted and continue the thread.

<!-- LAUNCH reddit-r-indiehackers.md COMPLETE -->

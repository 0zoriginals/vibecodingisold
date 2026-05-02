# Reddit /r/SaaS — Launch Post

Submission posted to /r/SaaS on Day 2 of the launch (24h after Show HN).
Title-case title (subreddit convention). ~430 words body.

---

**Title:**
```
I Built a 314-Item Senior-Engineering Checklist Specifically for AI-Generated SaaS. Here's Why You'll Want It Before Your Next Build.
```

**Body:**

```
Quick context — I've been on the agency side helping founders ship AI-built
SaaS for the last 18 months. The pattern I keep watching is brutal.

Founder ships an MVP using Cursor or Claude Code. Looks great in demo. Three
months later, the first paying customer reports a double-charge. Investigation
shows: no idempotency on the payment endpoint, so when Stripe retried a
webhook the customer got billed twice. The fix touches every billing route,
the consumer's retry logic, the database schema, and the customer-comms
template explaining the refund. Two weeks of work to fix. Two weeks of trust
to rebuild.

This is one of about a dozen "AI scaffold" defects that have become
predictable. Auto-increment integer primary keys (kills sharding the moment
you grow). JWT in localStorage (XSS = account takeover). No tenant_id column
("we'll multi-tenant later" = full schema rewrite). No rate limit on /login
(credential stuffing within the first month of any successful launch). Each
one looks small in isolation. Stacked, they're a rewrite.

I built vibecodingisold to close this gap. It's a 314-item checklist of
senior-engineering requirements that you inject into your AI tool's context
*before* it plans your build. Not after. The whole point is the requirements
are in the spec, so the AI generates code that addresses them, instead of
generating clean-looking code that quietly omits them.

Seven roles covered: Software Architect, Backend, Database, Security, DevOps,
SRE, QA. Six project profiles, so the relevant slice for a B2B SaaS is 264
items, for a mobile app it's 220, for an internal admin tool it's 184. You
don't have to read all 314.

Tool-agnostic. Works with Cursor, Claude Code, Cline, Aider, ChatGPT, plain
Markdown — the integrations layer is in the repo with one-line install for
each.

MIT license. Free forever. No premium tier (yet — V2 might add a managed
update channel for teams that want auto-sync, but the content stays free).

The honest version: V1 has gaps. No mobile-engineer role yet (the mobile
profile flags 5 gaps inline). No ML-engineer role for AI-product builders.
No UX/CRO role. ASVS 4.0 references not 5.0. I'd rather ship V1 with the
gaps named than ship a V1 that pretends to cover everything.

Repo: https://github.com/YOUR-GH-HANDLE/vibecodingisold
Worked B2B-SaaS example: https://github.com/YOUR-GH-HANDLE/vibecodingisold/blob/main/examples/b2b-saas-example.md

Three asks if you have time:

1. Use it on your next project, even partially. Tell me what hit and what
   missed.
2. If you've shipped AI-built code in production already, tell me which
   item from the list is one you would have added if you'd had it.
3. If you think the whole approach is wrong, tell me why. Adversarial
   feedback right now is more useful than encouragement.

Happy to answer questions in the comments.
```

---

## Notes on the submission

**Title.** r/SaaS allows long titles and the engagement model rewards specificity. "314-item" + "specifically for AI-generated SaaS" + "before your next build" is three pieces of substance in the title; one of them will catch a scroller.

**Opening.** "Agency side helping founders ship AI-built SaaS" is the credibility line. r/SaaS has a high quotient of solo founders who are skeptical of consultants — leading with "I watched founders fall into this pattern" rather than "I am a senior engineer at..." is the right tone.

**Concrete defect story.** The Stripe double-charge story is the most-shared category of pain on r/SaaS. Anyone who's processed payments has either lived this or watched it happen. The story does the work the bullet list can't.

**Profile-filtering callout.** "B2B SaaS = 264 items, mobile = 220, internal tool = 184" pre-empts the most likely r/SaaS objection ("314 items is too much"). r/SaaS readers respect quantified claims; the explicit profile-counts make the project look real.

**No premium-tier-coming language as a hard sell.** The "V2 might add managed updates" line is calibrated — it acknowledges the question without setting up an upsell. r/SaaS readers smell pre-launch waitlist plays from a mile away.

**Three asks.** The third ask ("tell me why I'm wrong") is the rare-and-effective r/SaaS move. Most launch posts on the subreddit are sycophancy bait; explicitly inviting disagreement is differentiating and tends to bring out the high-quality commenters.

**What NOT to include:**
- Any mention of "Show HN went well" — cross-platform crowing is hostile on Reddit.
- Star counts. r/SaaS readers reflexively distrust them.
- Calls to action like "follow me on Twitter" — bans the post on most subreddits including r/SaaS.

**Engagement protocol.** Reddit's algorithm rewards comment density in the first 2 hours. Reply to every comment within 30 minutes during the launch window. The mod team in r/SaaS is reasonable but enforcing — read the rules sidebar before posting and link to the launch in the comments only if asked.

<!-- LAUNCH reddit-r-saas.md COMPLETE -->

# Post-Launch Cadence — First Two Weeks

The launch is the easy part. The first two weeks decide whether vibecodingisold becomes a project people remember in three months or another OSS-tool that peaked at 800 stars and went quiet.

---

## Day 1 (launch day)

**Posture:** Present, responsive, low-emotional. You are answering reviewer questions, not selling.

- Respond to every HN comment within 4 hours of it appearing. Top-level comments first; then thread depth.
- Respond on GitHub: stars are nice, issues are gold. The first 5 issues on a launched repo set the project's reputation for engagement. Triage same-day even if you can't fix same-day.
- Watch X mentions. Anyone with >5k followers who quotes the thread → respond and offer to chat in DMs about their use case.
- Track the HN front-page rank every 30 minutes. Front-page sub-100 typically holds for 6–10 hours. After it falls off, traffic decays ~80% per 12-hour interval. Plan accordingly: most of your engagement happens in the first 18 hours.
- **Do not** post on Reddit yet. Same-day cross-posting reads as astroturf and the second post inherits the suspicion. Wait until Day 2.
- **Do not** push code changes to the repo unless they fix a factual error someone publicly identified. Late-night README edits during the live HN thread look defensive.
- End the day with a 200-word note to yourself: what surprised me, what hit harder than expected, what fell flat. Don't publish it; you'll use it on Day 5.

## Day 2

**Posture:** Reddit + sustained HN engagement.

- Post r/SaaS submission from `launch-posts/reddit-r-saas.md`. r/SaaS subscribers wake up to it. Engage in the comments — Reddit weights post-author replies heavily.
- Continue HN responses. The thread is still active 24h post-submission if it cracked the front page; ignore it after T+48h regardless.
- Open issues on the repo for every legitimate gap a HN commenter pointed out. Tag them `feedback/launch-week`. This is your V1.1 backlog.
- If a high-credibility person engaged (named senior eng at a known company, OSS maintainer with following), DM them directly thanking and offering a chat. The launch-week conversation is the cheapest user research you'll ever get.

## Day 3

**Posture:** r/ClaudeAI + maintenance.

- Post r/ClaudeAI / r/cursor submissions from `launch-posts/reddit-r-claudeai.md`. Different audience — they care about the skill format and Claude Code integration, lead with that angle.
- Triage GitHub issues. Close the trivial ones (typos, broken links) with quick PRs. Acknowledge the larger ones with "tracked, planned for V1.1, here's the trade-off we're considering."
- If anyone has filed a substantive PR by now, review it within 24 hours. Slow PR review is the #1 killer of OSS contributor momentum.

## Day 4

**Posture:** r/IndieHackers + first dogfooding.

- Post r/IndieHackers submission from `launch-posts/reddit-r-indiehackers.md`. Founder-tool angle.
- Start dogfooding vibecodingisold on a real Yusuf project that's mid-build. Note every friction point. Note every place where the spec was unclear. Note every item that the AI tool ignored despite being included. Take screenshots.
- Begin drafting a "Lessons from V1, after a week of real use" post (publish on Day 6 or 7).

## Day 5

**Posture:** Synthesis.

- Read your Day 1 note again. Read every HN, Reddit, GitHub comment with a clear head.
- Categorize feedback into:
  - **Real gaps** that V1.1 must address (likely: missing role, missing profile, missing item, broken citation).
  - **Style / tone feedback** (someone hated the tagline, someone wanted more emojis, someone wanted fewer) — note but don't react yet.
  - **Misunderstandings** (people who thought it was a coding agent, people who thought it was a linter) — these are README failures. The README needs to be even clearer about what this is NOT.
  - **Fundamental disagreements** (someone who thinks 314 items is the wrong number, someone who thinks profiles are the wrong abstraction) — interesting, not actionable for V1.1, file as `feedback/v2-discussion`.
- Plan V1.1 scope: should be 5–10 small items, 1–2 weeks of work, not a major release. The signal you want to send: "this project ships."

## Day 6 — "Lessons from V1" post

- Publish a 1200–1800 word post on whatever blog you control (personal site, dev.to, Hashnode, Substack — pick the one with your existing audience). Title format: "I built a 314-item knowledge base for AI-coding. Here's what a week of real use taught me."
- Structure: what worked, what surprised me, what broke, what V1.1 will fix, what V2 is now reconsidering.
- Cross-post the link on HN as a comment in the original Show HN thread (not as a new submission). On X as a follow-up tweet to the launch thread. On LinkedIn as a follow-up post.
- This is your second wave of attention. Often performs as well as or better than the launch itself, because the audience now includes people who skipped the original launch but recognize the project name.

## Day 7 — Quiet day

- No new posts. No new launches. Triage GitHub issues, respond to PRs, write code.
- Watch the metrics: stars, traffic, GitHub clones, issues opened/closed. Establish the baseline weekly cadence.
- If a single piece of content is still bringing significant traffic (HN replay, a high-engagement Reddit post, a Twitter quote-tweet from someone influential), make a note. That's where Week 2's attention should concentrate.

## Week 2 — V1.1 release

- Ship V1.1 by end of Week 2 with the 5–10 items from Day 5's gap list. Tag `v1.1.0`. Update CHANGELOG.
- Announce: short X post, short LinkedIn post, comment in the original HN thread, GitHub release notes.
- Specifically NOT: another Show HN. Show HN is one shot per project. Re-launching as Show HN is a fast way to permanent flag.
- Specifically NOT: another r/SaaS post in the same week. Frequency-cap yourself to one Reddit post per subreddit per 30 days.

## Metrics to watch (and what they actually mean)

| Metric | Good signal | Misleading signal |
|---|---|---|
| GitHub stars | Sustained 5–20/day after Week 1 | Day-1 spike that decays to zero |
| Issues opened | 1–3 substantive issues per week | Zero issues = nobody is using it deeply |
| PRs from non-author | Even one in the first 30 days is huge | Zero PRs is normal for a content-heavy repo |
| HN comment depth | Threads going 4+ levels deep | Top-level comments only = nobody is engaging |
| Mentions of "I tried this" | 1+ per week | Mentions of "interesting, will try later" don't count |
| Inbound speaking / podcast asks | Even one is a strong signal | Zero is fine for V1 |

## What to ignore

- Star count as a vanity metric beyond Week 1. The first-week spike is signal-poor; the steady state is what matters.
- Negative HN comments that are pure dismissal without substance ("just use OWASP", "this is bloat", "I don't see the point"). Acknowledge if substantive, ignore if not. The HN front page surfaces every flavor of opinion; not all of it is useful.
- The temptation to "respond to the criticism" with a long blog post in Week 1. Wait until Week 2 minimum, by which point most of the critics have moved on and you can respond from a calm position with V1.1 already shipped.

## Retrospective (end of Week 2)

Write yourself a private retrospective. 800–1200 words. Cover:

- What did the launch teach me about the audience that I didn't know on Day 0?
- Which V1 design decisions did the audience validate? Which did they reject?
- What's the single most important V1.x change I now believe in?
- What's the single most important V2 question I now have an answer to?
- What's the cost-per-star (in hours) of this launch? Is OSS the right distribution channel for this content, or should V1.1 also have a paid distribution layer (e.g., Cursor pack on the Cursor marketplace, Pro tier for managed updates)?

The retrospective is for you, not the public. Keep it honest.

<!-- LAUNCH post-launch-cadence.md COMPLETE -->

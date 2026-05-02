# Pre-Launch Checklist

Walk this top-to-bottom in order. Do not skip the dry-run reads — you only get one Show HN. Estimated time: 90 minutes if everything is already prepared, 4 hours if you discover something rotten.

---

## T-24h — Repo hygiene

- [ ] `LICENSE` file present at repo root, MIT, contains the year and owner name correctly.
- [ ] `README.md` is the launch-grade version (not the build-time placeholder).
- [ ] No `TODO`, `FIXME`, `XXX`, `HACK`, or `<!-- placeholder -->` strings in any file under `core/`, `integrations/`, `examples/`, or `README.md`. Grep before you push.
- [ ] No internal Vault paths (`C:\Second-Brain`, `C:\Users\SYusu`) leaked into any file outside `.planning/`.
- [ ] `.planning/` is gitignored OR the `.planning/` content is intentionally public. Decide before you push.
- [ ] All files end with their respective `<!-- ... COMPLETE -->` markers. The synthesis pipeline relies on them; reviewers may notice their absence.
- [ ] `git log` reads cleanly. Squash any "wip", "fix typo", "asdf" commits before push. Reviewers click "history" within the first 30 seconds.
- [ ] Tag the launch commit: `git tag -a v1.0.0 -m "vibecodingisold V1"` then `git push --tags`.

## T-24h — URL and citation sanity

- [ ] One last full scan for hallucinated URLs in `core/roles/*.md`. Specifically: anything pointing at `aws.amazon.com/builders-library/`, `cloud.google.com/architecture/framework`, `learn.microsoft.com/`, RFC numbers, OWASP cheat sheets, IETF drafts. The hallucination class to fear most: Cloudflare blog posts that read plausible but 404. If a URL doesn't load now, it won't load when a reader checks it five minutes after launch.
- [ ] `acknowledgements` section names real people whose work you cite. No invented names.
- [ ] If you cite a postmortem (Knight Capital, GitLab 2017, GitHub 2018, Cloudflare 2019/2022, Datadog 2023, tj-actions 2025), the link in the relevant role file resolves to the actual postmortem page.

## T-24h — Demo asset

- [ ] Demo GIF or screen recording produced. 15–25 seconds. Shows: open `/vibecodingisold init b2b-saas-web` → AI generates 8 phases that obviously contain idempotency / RLS / audit log items the user did not type. Hosted on GitHub repo (use `assets/` directory) or imgur. **Note:** if no demo asset exists at launch, README still works but engagement drops ~30%. Acceptable trade-off if the alternative is delaying launch a week.
- [ ] If no demo, leave a clear `<!-- TODO: hero gif -->` comment at the top of `README.md` for V1.1.

## T-24h — Social account warmup

- [ ] **HN account is at least 6 months old with non-zero karma and prior comments.** A new account posting Show HN with a polished README looks like astroturf and gets flagged. If your only HN account is brand new, ask a longer-tenured friend to submit on your behalf and respond from your own warm account in the comments.
- [ ] Twitter/X account has a coherent bio + pinned tweet. Your handle will be clicked.
- [ ] LinkedIn profile is up-to-date — at minimum the headline matches the launch positioning ("AI-coding done right" / "Senior eng requirements for AI-built code").
- [ ] Reddit account is age-gated for r/SaaS, r/IndieHackers, r/ClaudeAI (each has different minimums; r/ClaudeAI is permissive, r/SaaS requires a few weeks of activity).

## T-1h — Final reads

- [ ] Read `README.md` end-to-end, out loud. Time it. If it takes >4 minutes, cut.
- [ ] Read `examples/b2b-saas-example.md` end-to-end. Make sure the "without vibecodingisold" comparison is obviously different from the "with vibecodingisold" version. If a reader can't see the diff in 10 seconds, the demo fails.
- [ ] Open `launch-posts/hn-launch.md`. Title is under 80 chars. Body is under 600 words. No marketing adjectives ("revolutionary", "game-changing", "best-in-class") — HN strips them on sight.
- [ ] Open `launch-posts/comment-response-templates.md`. Re-read each archetype. Internalize, don't memorize. The point is to recognize the comment shape, then respond from substance, not from a script.

## T-0 — Submission window

**Sweet spot:** Tuesday, Wednesday, or Thursday, 9:00–11:00 AM US-Eastern (13:00–15:00 UTC). Mondays and Fridays underperform on HN. Avoid US holidays. Avoid the 2 hours before/after a major news event (Apple keynote, Fed announcement) — your post will be buried.

**Sequence (do not parallelize — 60 min cooldowns matter):**

1. **T+0:** Submit Show HN. Title: "Show HN: vibecodingisold — 314 senior-engineering Mandatory Items for AI-built projects". Use the body from `launch-posts/hn-launch.md`. URL: GitHub repo. Submit, do not edit after submission (HN treats edited submissions as new and re-throttles them).
2. **T+5 min:** Post the first comment yourself, framing the methodology / inviting feedback. This bumps the post into "active discussion" sort and signals you're present.
3. **T+30 min:** If the post has cleared the new-page (rank <=30 on /newest), tweet the thread from `launch-posts/x-thread.md`. If still buried, hold the X thread.
4. **T+60 min:** Post the LinkedIn long-form from `launch-posts/linkedin-post.md`.
5. **T+24h:** Post r/SaaS submission from `launch-posts/reddit-r-saas.md`. **Not the same day as HN** — same-day cross-posting reads as astroturf and both communities downvote.
6. **T+48h:** Post r/ClaudeAI submission. Use a different angle (skill format + GSD integration) — copy-paste cross-posting also gets flagged.
7. **T+72h:** Post r/IndieHackers submission.

## First 4 hours after HN — response protocol

- [ ] Refresh HN comment view every 5 minutes for the first hour, every 15 minutes for the next 3 hours.
- [ ] Respond to **every** top-level comment within 60 minutes of it appearing. Even one-liner thank-yous on substantive comments. The HN ranking algorithm weighs poster engagement.
- [ ] Use `comment-response-templates.md` as scaffolding, not script. Customize wording per comment.
- [ ] If a comment thread starts to drift hostile, stay professional. Concede valid points; defend defensible ones with evidence; do not delete or hide anything.
- [ ] If you spot a real bug or gap in the README that a commenter found, file an issue against your own repo immediately. Public-facing bug-tracking signals seriousness.

## Post-launch (first 24h)

- [ ] Watch GitHub: stars, forks, issues, PRs.
- [ ] Reply to GitHub issues within 4 hours during waking hours.
- [ ] Track inbound traffic source (HN referer header in your repo's GitHub Insights tab).
- [ ] Save screenshots of HN ranking + GitHub star graph at T+4h, T+12h, T+24h. You will want them for the post-launch retrospective.

## Things to NOT do during launch window

- **Do not** edit the README in response to early feedback unless it's a factual error. Wait until T+48h, batch the changes, push them with a CHANGELOG entry.
- **Do not** ask friends to upvote on HN. The HN voting-ring detection is the most aggressive in tech and has killed launches that might otherwise have succeeded.
- **Do not** announce on multiple channels in the same hour. Sequenced launch reads as deliberate; simultaneous launch reads as desperate.
- **Do not** respond to negative comments emotionally. The post-launch retrospective will tell you which critiques had merit; the live thread will not.

<!-- LAUNCH launch-checklist.md COMPLETE -->

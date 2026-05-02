# Comment-Response Templates

Five prepared templates for the predictable Hacker News and Reddit comment archetypes. Use these as scaffolding, not script. The point is to recognize the comment shape inside the first 5 seconds, then respond from substance — not from a memorized line.

The principle behind every response: **concede valid points first, defend defensible ones second, never be defensive, never delete or hide a comment.** The audience is reading your responses to calibrate whether you're a serious maintainer or a thin-skinned promoter. They forgive being wrong. They do not forgive being evasive.

---

## Archetype A — "This is just $best-practices-website-X with extra steps"

**Why it appears.** Senior engineers reflexively pattern-match new content against the canonical references they already know. OWASP, 12-Factor, AWS Well-Architected, Google SRE Book — these are the comparison anchors. The commenter is not necessarily hostile; they're testing whether you've thought about positioning vs prior art.

**Form it usually takes.**
> "This is basically OWASP ASVS + 12-Factor App + the Google SRE Book in a single file. What's the actual differentiator?"

**Response template:**

```
Fair pattern-match — those three (plus AWS Builders Library, the SLSA spec,
and Brandur's Stripe engineering posts) are the foundational sources for
~70% of the items. The differentiator is in three places, none of which
those sources do directly:

1. Per-item AI-failure-mode field. Every item names *why an LLM systematically
   omits it* (training-data underrepresentation, path-of-least-resistance bias,
   tutorial-era preference, etc.). That field doesn't exist in OWASP or
   12-Factor because they're written for human teams; the LLM-failure analysis
   is what makes the item useful as pre-planning context.

2. Profile filtering. ASVS has 280+ items across L1/L2/L3; you cannot ship a
   B2B SaaS with all 280 active. The 6 profiles here filter to 184–264
   relevant items per project type, with explicit "skip / not-applicable"
   sections explaining what was dropped and why.

3. Distribution as tool integrations. ASVS is a PDF. We ship Cursor rules,
   a Claude Code skill, a Cline rules file, an Aider conventions file, and
   plain-prompt templates — same content, ready to paste into the tool that's
   already in front of you.

OWASP itself shows up in the Acknowledgements section. We're consolidating
across seven sources, not replacing any of them.
```

---

## Archetype B — "Why not just paste OWASP / 12-Factor / Well-Architected directly?"

**Why it appears.** This is the more skeptical cousin of Archetype A. The commenter has read the canonical sources and is asking why a derived work should exist at all. Often comes from a defensive maintainer of an open standard who feels their work is being repackaged.

**Form it usually takes.**
> "I don't see what this adds over telling Claude to follow ASVS. The ASVS PDF is freely available. Why a separate project?"

**Response template:**

```
Tried that. Two specific failures with the "paste the canonical doc" approach:

First: ASVS is 280+ items, OWASP Cheat Sheets are ~80 docs, 12-Factor is 12
sections, the SRE Book is 500+ pages, AWS Builders Library is dozens of
articles. No single one of those is sufficient for shipping a B2B SaaS, and
the union doesn't fit in any context window. You end up curating manually
every project — which is the work this project does once.

Second: each canonical source is written for a human reading at design-review
time. The 9-field item structure here (What / Why-mandatory / Min-implementation
/ Validation / AI-failure-mode / Triggers / Anti-patterns / Sources / Cross-
refs) is designed for an LLM consuming it as planning context. The "AI-
failure-mode" field in particular doesn't exist in any of the canonical
sources — it explains *why an LLM trained on tutorial code will skip this
item*, which is the field that actually changes the LLM's output.

Third (less central): integrations. We ship Cursor rules, Claude Code skill,
Cline config, Aider conventions, plain-prompt templates. Same content, lower
friction to actually use.

If you'd rather paste ASVS directly, that's a legitimate workflow. The repo
links to ASVS in the Acknowledgements; we're not trying to replace it.
```

---

## Archetype C — "This is too much / cognitive overload"

**Why it appears.** A different reader, often a solo founder or junior dev, sees "314 items" and bounces. The criticism is real even when the framing is unfair — 314 items is a lot, and the project's job is to reduce that to the relevant subset.

**Form it usually takes.**
> "314 items is way too much. Nobody is going to read this before starting a project."

**Response template:**

```
Agreed that 314 is too much for a single planning session. Two things
already mitigate this:

1. Profile filtering. The 6 project profiles each filter to the relevant
   subset:
     - B2B SaaS: 264 items (the densest profile)
     - B2C SaaS: ~240 items
     - Mobile app: ~184 items
     - AI wrapper: ~210 items
     - Marketplace: ~250 items
     - Internal tool: ~200 items
   You inject the profile, not the full set.

2. quick-check.md exists at the repo root — 20 items, the highest-leverage
   subset that catches ~80% of the AI-scaffold defects. Use that as the
   1-minute version; expand to the profile when you have a 30-minute
   planning session.

For the Claude Code skill specifically, role-by-role on-demand loading
means you pay for one role's items per planning turn (~30–50 items), not
all 314. Architect role for the architecture phase, Backend role for the
API design phase, etc.

The full 314 is the source of truth, not the recommended reading order.
The README probably needs to be clearer about this — flagging that as a
V1.1 fix.
```

---

## Archetype D — "ASVS 4.0 is outdated, why not 5.0?"

**Why it appears.** A specific class of security-pedant commenter who is correct about the version drift but wants to know if you know it too. Acknowledging the gap honestly defuses the criticism; defending the choice digs the hole deeper.

**Form it usually takes.**
> "You're citing ASVS 4.0 throughout the security role. ASVS 5.0 has been the recommended version since [date]. Why the lag?"

**Response template:**

```
You're right. ASVS 5.0 sections were re-numbered, the password-hashing
section in particular moved (V2.4 → V6.4 in 5.0), and a few items have new
guidance.

The honest reason: V1's research workers ran during a window when ASVS 4.0
was still the dominant reference in postmortem and tutorial corpora.
Switching to 5.0 mid-build would have invalidated about 30 cited sections
across security.md and required re-pairing every citation. We risk-managed
it: V1 ships with 4.0 references explicitly noted in the methodology doc,
V1.x will fold in 5.0 with section-number drift handled in a single PR.

If you want the V1.1 ASVS-5.0 update prioritised, open an issue and I'll
move it to top of the V1.1 backlog. Realistic timeline: 2 weeks.
```

---

## Archetype E — "How is this different from generic AI rules files?"

**Why it appears.** The reader has seen one of the many "awesome-cursor-rules" or "claude-code-rules" repos floating around GitHub and is asking why this isn't another entry in that pile. Often a fair question because surface-level it does look similar.

**Form it usually takes.**
> "Isn't this just another cursor rules pack? There are like 20 of these on GitHub. What's the differentiator?"

**Response template:**

```
Three structural differences from the typical "rules pack":

1. Content vs file. A rules pack is one or two files of opinions ("use TS",
   "prefer functional", "no var"). This is 314 individually-structured
   items, each with a failure-mode story, a real-world citation, a copy-
   paste implementation, and a validation method. The rules pack tells the
   AI what to prefer; this tells the AI *what to plan for that the user
   didn't ask about*.

2. Citations vs assertions. Every item carries ≥2 Tier-1 primary sources
   (RFCs, vendor engineering blogs, postmortems, OWASP/SLSA/12-Factor
   specs). When the AI cites the requirement, it cites the source. When
   you challenge a requirement, the source is in the file.

3. Tool-agnostic content + tool-specific distribution. The 314 items live
   in core/ as canonical Markdown. The integrations layer (Cursor,
   Claude Code, Cline, Aider, plain prompt) re-distributes the same
   content into each tool's native config format. If you only want a
   Cursor rules file, integrations/cursor/ has one — but it was generated
   from the same source, so it stays in sync with the canonical content.

If you want a single rules file: integrations/cursor/.cursorrules works
standalone. If you want the source-of-truth: core/PLAN-REQUIREMENTS.template.md.
The repo's README has the decision tree.
```

---

## Meta — when in doubt

Three rules that override every template:

1. **If a commenter is right, say so.** "You're right — that's a real gap, V1.1 will address it" is the strongest possible response. It costs nothing and earns disproportionate trust.

2. **If a commenter is wrong but in good faith, address the substance not the framing.** They are usually pattern-matching from limited information. A 60-word clarification is worth more than a 600-word defense.

3. **If a commenter is in bad faith, respond once with substance and then disengage.** The audience is reading the exchange to calibrate you, not the troll. One substantive reply demonstrates you engaged. A second one looks weak.

Avoid these phrases at all times:

- "Great question!" / "Excellent point!" — sycophancy on HN gets muted instantly.
- "We're working on it!" — performative-busy language without substance.
- "The vision is..." / "Our mission is..." — corporate-deck language.
- "Stay tuned!" — implies you don't have an answer, weakens the post.
- "I'd love to learn more about your use case!" — escapes the question; respond to the substance, then ask the follow-up.

<!-- LAUNCH comment-response-templates.md COMPLETE -->

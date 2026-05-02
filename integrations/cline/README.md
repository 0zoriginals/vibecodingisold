# vibecodingisold — Cline Integration

> Pre-planning knowledge injection for Cline. Forces senior-engineering Mandatory Items into Cline's plan/act loop *before* it scaffolds your project — so the resulting code does not need a 6-week security/architecture retrofit.

## What this is

vibecodingisold is **Stage 2 of 4** in the AI-coding pipeline: `Context → vibecodingisold → Planning → Execution`. We don't write code; we constrain *what plans Cline is allowed to produce*.

This integration ships three artifacts:

1. **`.clinerules`** — project-level rules Cline auto-loads from your repo root. Compact distillation of the ~314 universal Mandatory items + the 8 numerical contracts + universal anti-patterns. ~15-20 KB.
2. **`custom-instructions.md`** — global Custom Instructions block you paste into Cline's settings UI once. Applies to every Cline session across every project. ~5 KB.
3. **`profile-loaders/`** — six per-profile primers (b2b-saas-web, b2c-saas-web, mobile-app, ai-wrapper, marketplace, internal-tool). Prepend the matching one before planning a project of that type to filter the Mandatory set down to what fires.

## Two install paths — when to use which

### Path A — Project-level (`.clinerules`) — RECOMMENDED for any new repo

Copy `.clinerules` from this directory into your **project root**. Cline auto-loads it and applies its rules to every plan/act request inside that repo. Best when:

- You are building one specific project type (use a `profile-loaders/` file in addition).
- You want the rule set scoped to *this* repo so other side projects use looser rules or none.
- You are working in a team — `.clinerules` is committed to git and applies to everyone who clones.

### Path B — Global Custom Instructions

Open Cline's settings → Custom Instructions → paste the contents of `custom-instructions.md`. Applies globally across every project. Best when:

- You want a baseline that always fires, regardless of which folder you opened.
- You work across many small repos and don't want to copy `.clinerules` into each one.
- You want the lighter ~5 KB version (global instructions are sent on every prompt — context cost compounds).

**Use both for maximum coverage:** Custom Instructions provide always-on baseline; `.clinerules` adds project-specific depth + the full numerical contracts.

## How to invoke

Once installed, Cline reads the rules automatically. To activate planning behavior:

1. Open Cline in your project. (If using `.clinerules`, confirm Cline announced it loaded the file — recent Cline versions show this in the system message.)
2. *(Optional but recommended)* Drop the matching profile-loader into your first message: e.g. `[Use rules from profile-loaders/b2b-saas-web.md]` followed by your project description.
3. Ask Cline to plan the project. Cline must then:
   - Ask 3-5 clarifying questions about Context Profile fields (project type, stack, scale, compliance, multi-region, auth model, mobile, LLM).
   - Produce a plan that addresses every Mandatory item that applies to the profile, OR explicitly justifies skipping it.
   - Refuse to start scaffolding until you confirm the plan.

If Cline tries to skip planning and jump straight to code, push back and reference the `.clinerules` line: *"the plan-before-code rule says you must produce the Mandatory-item plan first."*

## Files in this directory

```
integrations/cline/
├── README.md                       (this file)
├── .clinerules                     (project-level — copy to repo root)
├── custom-instructions.md          (global — paste into Cline settings)
├── profile-loaders/
│   ├── b2b-saas-web.md
│   ├── b2c-saas-web.md
│   ├── mobile-app.md
│   ├── ai-wrapper.md
│   ├── marketplace.md
│   └── internal-tool.md
└── example-session.md              (worked example — read once for the workflow)
```

## When the rules file is in conflict with what you actually want

The Mandatory items are senior-engineering defaults for **production** systems. If you are throwing together a one-day prototype that nobody will pay for and nobody will operate, override explicitly: tell Cline *"this is throwaway, skip the production-grade Mandatory items, but do still warn me about anti-pattern cascades."* Don't silently disable the rules — make the trade-off visible.

## Source of truth

Everything here is distilled from `core/PLAN-REQUIREMENTS.template.md` (the canonical 314-item master). When the master changes, regenerate these files. Do not hand-edit the items in `.clinerules` against the master — they will drift.

<!-- CLINE README.md COMPLETE -->

# vibecodingisold — Claude Code Skill

Pre-planning knowledge injection for AI-coded projects. Stage 2 of the 4-stage AI-coding pipeline (Context → **vibecodingisold** → Planning → Execution).

This skill produces a `PLAN-REQUIREMENTS.md` for your project, profile-filtered against the canonical 314-item knowledge base, before any AI planning tool sees the project. The result: the plan it generates does not need a multi-week rewrite to make production-grade.

## Install

### Per-project install (recommended for trying the skill)

Copy this directory into your project's `.claude/skills/`:

```powershell
# From the vibecodingisold repo root:
Copy-Item -Recurse `
  .\integrations\claude-code-skill `
  <your-project-root>\.claude\skills\vibecodingisold
```

```bash
# POSIX equivalent:
cp -r ./integrations/claude-code-skill <your-project-root>/.claude/skills/vibecodingisold
```

You also need the canonical knowledge files. Either:

- **Option A (recommended for solo founders):** clone vibecodingisold once and symlink:

  ```powershell
  New-Item -ItemType SymbolicLink `
    -Path "<your-project>\.claude\skills\vibecodingisold\core" `
    -Target "C:\path\to\vibecodingisold\core"
  ```

- **Option B (vendoring):** copy the `core/` directory into the skill folder. Updates require re-copying.

### Global install (recommended for power users running multiple projects)

Copy into your global Claude Code skills directory:

```powershell
# Windows
Copy-Item -Recurse `
  .\integrations\claude-code-skill `
  $env:USERPROFILE\.claude\skills\vibecodingisold
```

```bash
# POSIX
cp -r ./integrations/claude-code-skill ~/.claude/skills/vibecodingisold
```

Then symlink the canonical knowledge:

```powershell
New-Item -ItemType SymbolicLink `
  -Path "$env:USERPROFILE\.claude\skills\vibecodingisold\core" `
  -Target "C:\path\to\vibecodingisold\core"
```

Restart Claude Code. The skill should appear in `/skills` listing.

## Invoke

In Claude Code, the skill auto-discovers when its description matches your context. To trigger explicitly, name the skill:

```
Use the vibecodingisold skill to set up plan requirements for this project.
```

Or pass arguments directly:

```
/vibecodingisold --profile b2b-saas-web --stack typescript+node
```

To audit an existing partial spec:

```
/vibecodingisold --audit
```

## Example session transcript

```
> I'm starting a new B2B SaaS, multi-tenant Postgres,
> TypeScript+Node. EU customers expected.
> Set me up before I let Claude Code start planning.

[Skill: vibecodingisold]

Reading project context... found PROJECT.md.
Detected profile signals:
  - Who pays: businesses (B2B)
  - Stack: TypeScript + Postgres
  - Compliance: GDPR (EU customers)
  - Multi-region: not yet
  - LLM central: no

Resolved profile: b2b-saas-web
Compliance overlay: GDPR triggers fired.

Loading core/profiles/b2b-saas-web.md...
  Mandatory items in scope: 264 (filtered from 314 master)
  Conditional items active: 18
  Conditional items deferred: 9 (triggers documented)

Writing PLAN-REQUIREMENTS.md to project root.

Anti-pattern guard: PASSED
  - PROJECT.md exists with Mission + Target users + Stack
  - Profile resolved unambiguously

Done. PLAN-REQUIREMENTS.md ready.

Next step:
  Run /gsd:plan-phase — it reads PLAN-REQUIREMENTS.md automatically.

Numerical contracts to remember:
  - Idempotency-Key TTL: 24h
  - Webhook timestamp tolerance: 300s
  - Secret rotation cadence: 90d

When to re-run this skill:
  - When SOC 2 enters pipeline (security 42, sre 38, qa 33 flip)
  - When first enterprise tenant signs (architect 37, backend 37 flip)
  - When multi-region enters scope (architect 32, devops 40 flip)
```

## What the skill does NOT do

- It does not plan the implementation (that's Stage 3 — your planning tool).
- It does not write code (that's Stage 4 — execution).
- It does not lint or audit existing code (use Semgrep / Snyk / Codex review).
- It does not replace context engineering (Stage 1 — PRD, vision, target users).

It produces ONE artifact: `PLAN-REQUIREMENTS.md`, profile-filtered, ready to feed downstream.

## Anti-pattern guard

The skill refuses to plan blind. If your project lacks a `PROJECT.md` / `README.md` with Mission + Target users + Stack, the skill outputs a STOP message instructing you to complete Stage 1 first. This is intentional. Planning without context produces hallucinated requirements.

## Updating

When upstream `core/PLAN-REQUIREMENTS.template.md` or `core/profiles/*.md` change, the skill picks up the changes on the next invocation (Option A — symlinked). For Option B (vendored), re-copy `core/` into the skill folder.

## Files in this skill

```
integrations/claude-code-skill/
├── SKILL.md                              # Manifest + workflow + anti-pattern guard
├── README.md                             # This file
└── templates/
    ├── init-output.template.md           # Master output structure
    ├── profile-detection.template.md     # 5-question questionnaire + mapping
    └── handoff-message.template.md       # Post-run handoff to Stage 3
```

## Related distribution layers

vibecodingisold ships the same canonical knowledge through multiple distribution layers in `integrations/`:

- **Cursor:** `.cursor/rules/*.mdc` (planned)
- **Cline:** custom-instructions paste block (planned)
- **Aider:** `CONVENTIONS.md` (planned)
- **Plain prompt:** copy/paste template (planned)

Pick the layer that matches your tooling. The canonical Markdown source in `core/` is identical across all layers.

## License

MIT.

## Reporting issues

This skill is part of the vibecodingisold project (V1, May 2026). Issues at the upstream repo.

<!-- CC-SKILL README.md COMPLETE -->

# vibecodingisold — Integrations

Tool-specific distribution layers built on top of the canonical Markdown source in `core/`. The canonical source is the truth; the integrations are convenience.

If your tool is not listed here, fall back to `core/PLAN-REQUIREMENTS.template.md` and paste it directly. Nothing in this directory contains content that is not derivable from `core/`.

---

## Decision tree: which integration should I use?

Pick the first match — top to bottom:

- I use **Cursor** → `integrations/cursor/`
- I use **Claude Code** → `integrations/claude-code-skill/`
- I use **Cline** (VS Code extension) → `integrations/cline/`
- I use **Aider** (terminal pair-programmer) → `integrations/aider/`
- I use **ChatGPT / Claude.ai / Gemini / Perplexity / any chat UI** → `integrations/prompt-templates/`
- I use **none of the above** → `core/PLAN-REQUIREMENTS.template.md` directly (paste into your tool)
- I want to **read the source role files** → `core/roles/`
- I want to **audit an existing project plan** → `integrations/prompt-templates/audit-existing-spec.md`

If you use more than one tool, install more than one integration. They do not conflict — each lives in its own tool's namespace.

---

## What each integration provides

| Integration | Location | Install (1-line) | Best for |
|---|---|---|---|
| Cursor | `cursor/` | Copy `.cursorrules` and `.cursor/rules/*.mdc` into your project root | Heavy IDE-integrated workflow, plan + code in one tool |
| Claude Code | `claude-code-skill/` | Symlink `claude-code-skill/` into `~/.claude/skills/vibecodingisold`, then invoke `/vibecodingisold init [profile]` | Skill-based invocation, GSD users, on-demand role loading |
| Cline | `cline/` | Copy `.clinerules` to project root OR paste `custom-instructions.md` into Cline settings | VS Code Cline workflow, plan-then-act mode |
| Aider | `aider/` | Copy `CONVENTIONS.md` to project root (Aider auto-loads it) or pass `--read CONVENTIONS.md` | Pair-programming with terminal Aider, git-commit-per-edit flow |
| Prompt templates | `prompt-templates/` | Copy any `.md` into your chat UI's context or system prompt | Tool-agnostic, lowest friction, works with any LLM |

### Tool-specific notes

- **Cursor** uses both legacy `.cursorrules` (single file) and the newer `.cursor/rules/*.mdc` (per-rule files with frontmatter). Both are shipped — Cursor picks the modern path automatically when present.
- **Claude Code** skill exposes commands (`init`, `audit`, `role`) so you load the relevant role's items on demand instead of the full 314-item set every turn. Lowest token footprint per request.
- **Cline** has two install paths because Cline supports both project-level `.clinerules` and a settings-pane custom-instructions field. Project-level wins for team sharing; settings-pane wins for cross-project defaults.
- **Aider** is the simplest: drop one Markdown file in the repo root, Aider picks it up on every session. No config, no commands.
- **Prompt templates** are profile-filtered slices of `core/PLAN-REQUIREMENTS.template.md`, sized to fit a 32k–128k context budget without truncation.

---

## Common tasks across all integrations

### Apply to a NEW project

1. Identify your project profile: `b2b-saas-web` | `b2c-saas-web` | `mobile-app` | `ai-wrapper` | `marketplace` | `internal-tool`.
2. Pick the profile-filtered version from your chosen integration where available; otherwise use the universal version.
3. Inject the requirements into your tool's context **before** any planning prompt fires.
4. For every Mandatory item, the AI must produce a concrete plan step or explicitly justify why the item does not apply.
5. For every Conditional / Flag-and-Defer item, the AI must check the trigger and either include it or document the deferral with the trigger condition the team will watch for.

### Apply to an EXISTING project (audit)

1. Use `integrations/prompt-templates/audit-existing-spec.md` (or the equivalent invocation in your tool — e.g., `/vibecodingisold audit` for Claude Code).
2. Feed it your existing plan / spec / codebase summary.
3. It compares against the 314-item set, flags gaps, and ranks them by retrofit cost (cheap-now vs expensive-later).
4. The output is a gap list you can triage into your backlog.

### Update vibecodingisold periodically

1. `git pull` in your local clone of `vibecodingisold`.
2. Re-copy integration files into your projects (or sync via your dotfiles / a script).
3. Re-run audit on existing plans to surface new items added since your last sync.

The canonical source is versioned (see `version:` in the frontmatter of `core/PLAN-REQUIREMENTS.template.md`); pin to a version if reproducibility matters.

---

## Versioning

vibecodingisold **V1.0** = 314 Mandatory / Conditional / Flag-and-Defer items across 7 senior-engineering roles (Software Architect, Backend, Database, Security, DevOps, SRE, QA).

**V1.x** updates fold in real-world feedback from the dogfooding loop — typically additions to existing roles, sharper trigger conditions, replaced citations.

**V2** adds new roles: Mobile Engineer, ML / Data Engineer, Compliance / Legal, UX-Design Engineer. V2 also adds the empirical-validation pipeline (reference projects) and senior-engineer pre-launch reviews.

Integrations carry the same version as the `core/` they were generated from. Mismatched versions are allowed but not recommended — the integration may reference items that no longer exist or miss items that were added.

---

## Trade-offs of integrations vs raw Markdown

Direct paste of `core/PLAN-REQUIREMENTS.template.md` is always an option. Integrations exist because:

- They reduce token footprint per request (filtered + compressed for the specific tool's context model).
- They embed sensible defaults for the tool's invocation patterns (Cursor's rule-frontmatter, Claude Code's skill commands, Aider's auto-load convention).
- They keep up with tool-specific format changes — e.g., Cursor's switch from `.cursorrules` to `.cursor/rules/*.mdc`, Cline's settings-pane custom-instructions field.

**The trade-off:** integrations may lag the canonical source by minor versions, and the profile filtering may drop an item you actually need. For the most current and complete content, fall back to `core/`. If an integration disagrees with `core/`, `core/` wins — file an issue.

---

## Contributing

Bug reports, gap reports, and PRs welcome.

- **Found a missing item** the canonical source should cover → open an issue against `core/` first; integrations get regenerated from `core/`.
- **Found a tool-specific bug** (e.g., Cursor rule format broken) → open an issue against the specific `integrations/<tool>/` directory.
- **Want a new project profile** (e.g., `iot-device`, `developer-tool-cli`) → open a discussion first; new profiles touch every integration.
- **Want a new integration** for a tool not listed here (Continue, Aider variants, JetBrains AI, etc.) → open a discussion; the bar is "active user base + stable config format".

PR checklist: every change to `core/` is reflected in every affected integration in the same PR. CI does not yet enforce this — reviewers do.

---

## License

MIT — see `/LICENSE` at the repo root.

<!-- INTEGRATIONS-INDEX COMPLETE -->

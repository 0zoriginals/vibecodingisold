# vibecodingisold for Cursor

Senior-engineering Mandatory Items injected into every Cursor chat and inline edit, so the AI plans and writes code that does not need a multi-week rewrite to ship to production.

## What this is

A Cursor-native distribution of the [vibecodingisold](../..) knowledge base. Two formats are included so Cursor uses whichever it prefers:

- **`.cursorrules`** — legacy single-file format, still honored by Cursor and broadly compatible.
- **`.cursor/rules/*.mdc`** — modern Project Rules format with frontmatter (`description`, `globs`, `alwaysApply`). Each file scopes itself to the right paths so the rules only fire where they apply.

The `.mdc` files are intentionally tight (each entry is ~1-3 lines: what + why + source). Cursor truncates rules aggressively when context fills up; brevity is a feature, not a constraint. The full reasoning lives in the role files under `core/roles/` for when you need to dig deeper.

## 3-step install

1. **Copy the files into your project root.** From the repo root of the project you want to apply this to, run:

   ```bash
   cp /path/to/vibecodingisold/integrations/cursor/.cursorrules ./
   cp -r /path/to/vibecodingisold/integrations/cursor/.cursor ./
   ```

   You should now have `.cursorrules` and `.cursor/rules/*.mdc` at the project root. Both can coexist; Cursor will use whichever it prefers in a given context.

2. **Choose your profile.** Open `.cursor/rules/00-core-mandatory.mdc` and update the comment at the top of the file with your project profile (`b2b-saas-web`, `b2c-saas-web`, `mobile-app`, `ai-wrapper`, `marketplace`, or `internal-tool`). Some Conditional items are profile-gated; the comment is what tells the AI which ones to apply. If you don't know your profile, leave it as `b2b-saas-web` — it is the densest profile, and erring on the side of more rules is safer than fewer.

3. **(Optional) Paste the master template into Cursor's docs context.** For deep planning sessions, attach `core/PLAN-REQUIREMENTS.template.md` (118 KB) via Cursor's `@Docs` feature. The `.mdc` files are summaries; the master template has the full "what + why + trigger + source" detail per item. Use this when you are about to scaffold a new service, design a schema, or plan a milestone — not for routine inline edits.

## How to invoke

Once installed, Cursor applies the rules automatically based on the `globs` and `alwaysApply` fields in each `.mdc`:

- **`00-core-mandatory.mdc`** and **`40-security.mdc`** are `alwaysApply: true` — they fire in every chat and inline edit.
- The other files (`10-architecture`, `20-backend`, `30-database`, `50-devops`, `60-sre`, `70-testing`) only fire when you touch matching paths (e.g., `**/api/**` triggers backend rules, `**/migrations/**` triggers database rules).

To explicitly invoke the full rule set in a planning chat, type:

```
@vibecodingisold plan this feature: <your feature here>
```

or reference a specific layer:

```
@.cursor/rules/30-database.mdc design the schema for orders + line items
```

For best results in planning chats, attach the master template via `@Docs` (see step 3 above) and ask the AI to walk through the Mandatory items relevant to the feature, marking each as "addressed", "deferred with trigger", or "not applicable for this profile".

## Trade-offs vs paste-into-prompt

| Approach | Pros | Cons |
|---|---|---|
| **`.cursorrules` + `.mdc` (this dir)** | Auto-applied, scoped by globs, persists across sessions, no per-prompt token cost in Cursor's view | Cursor truncates aggressively under context pressure — the tightest summaries survive but nuance gets dropped |
| **Paste master template into prompt** | Full nuance, full source citations, full trigger conditions | Burns ~30k tokens per prompt; no glob scoping; you have to remember to paste it |
| **Both (recommended for planning)** | Auto-applied baseline plus full detail when you need it | Slightly more setup; the `@Docs` attachment is per-chat, not persistent |

The `.cursorrules` + `.mdc` approach is the right default. Reach for the master template when the cost of getting it wrong is high (schema design, auth flow, payment integration, billing logic, multi-tenant boundaries) — those are the cases where the extra context pays for itself ten times over.

## What's in each file

| File | Always-on? | Scope |
|---|---|---|
| `.cursorrules` | yes (legacy fallback) | all files |
| `.cursor/rules/00-core-mandatory.mdc` | yes | all code files |
| `.cursor/rules/10-architecture.mdc` | no | all files (read on planning prompts) |
| `.cursor/rules/20-backend.mdc` | no | API / server / route / handler files |
| `.cursor/rules/30-database.mdc` | no | DB / schema / migration / SQL files |
| `.cursor/rules/40-security.mdc` | yes | all files |
| `.cursor/rules/50-devops.mdc` | no | CI / Docker / Terraform / YAML files |
| `.cursor/rules/60-sre.mdc` | no | observability / metrics / logging / tracing files |
| `.cursor/rules/70-testing.mdc` | no | test files |

## Updating

These rules are generated from `core/PLAN-REQUIREMENTS.template.md` (118 KB master template) and `core/anti-patterns.md` (cross-cutting AI failure modes). When the canonical knowledge base updates, re-run the Cursor distribution generator (or copy the new files manually). Treat your local edits as overrides — the regen process replaces these files wholesale.

## Source

The canonical knowledge base lives in `core/roles/*.md` (architect, backend, database, security, devops, sre, qa) with full sources, verifications, AI-failure-mode notes, and trigger conditions per item. Every rule in this directory cites its source role file and item number — chase any rule back to the canonical doc when you need the why-now reasoning, the cited postmortem, or the exact threshold.

<!-- CURSOR README COMPLETE -->

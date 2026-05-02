# vibecodingisold — Handoff

`PLAN-REQUIREMENTS.md` written to `${OUTPUT_PATH}`.

**Profile applied:** `${PROFILE}`
**Mandatory items in scope:** ${MANDATORY_COUNT}
**Conditional items active:** ${CONDITIONAL_ACTIVE_COUNT}
**Conditional items deferred (with documented triggers):** ${CONDITIONAL_DEFERRED_COUNT}

---

## Stage 3 — Hand the file to your planning tool

Pick the row that matches your stack:

| Tool | Command |
|---|---|
| Claude Code + GSD | `/gsd:plan-phase` (auto-reads `PLAN-REQUIREMENTS.md` at repo root) |
| Cursor | Drop into `.cursor/rules/plan-requirements.mdc` with `alwaysApply: true`, then `/plan` in chat |
| Cline | Settings → Custom Instructions → "Add file to context" → `PLAN-REQUIREMENTS.md`, then ask Cline to plan |
| Aider | `/add PLAN-REQUIREMENTS.md` then prompt: "Plan the next phase against PLAN-REQUIREMENTS.md" |
| Plain LLM | Copy the **Context Profile** + the **Mandatory Items** section into your prompt |

## What the planning tool must do with this file

For every Mandatory item it must:

1. Produce a concrete plan step that addresses it, OR
2. Explicitly justify why the item does not apply.

Silent omission = failure. If the planning output skips items without justification, reject the plan and re-prompt.

## Numerical Contracts — copy exactly

These values appear in `PLAN-REQUIREMENTS.md` and MUST appear with identical values in the plan, code, and infra config:

- Idempotency-Key TTL: **24 hours**
- Idempotency-Key body-hash: **SHA-256**
- Liveness handler timeout: **< 2 seconds**
- terminationGracePeriodSeconds floor: **30s**
- preStop sleep: **5s**
- Webhook timestamp tolerance: **300 seconds**
- Vuln-scan severity gate: **HIGH+CRITICAL with available fix = BLOCK merge**
- Secret rotation cadence: **90 days**

Drift between any of these values across systems is a synthesis failure — surfaces as cross-system bugs (replay-window mismatch, mass restart on liveness blip, retry-amplification cascade).

## When to re-run this skill

Re-invoke vibecodingisold when:

- Compliance posture changes (EU customer signs, SOC 2 enters pipeline, payment cards now stored)
- Scale tier crosses a threshold (1k → 10k DAU, 10k → 100k DAU, single-region → multi-region)
- LLM moves from internal-only to user-facing (or vice versa)
- New milestone (M2, M3) — re-evaluate Conditional triggers
- An incident exposes an item the original plan missed (audit gap → add to PLAN-REQUIREMENTS.md → re-plan)

## Stage 4 — Execution

Once the planning tool has produced a plan that addresses every Mandatory item, the planning tool drives execution. vibecodingisold's job is done. The plan itself is now the source of truth — keep it under version control and update `PLAN-REQUIREMENTS.md` when the profile changes.

## Anti-patterns guard reminder

`core/anti-patterns.md` catalogs 58 cross-cutting patterns AI tools produce by default. Three documented cascades (Express tutorial scaffold, Stripe webhook integration, migration-that-took-down-the-database) show how individual misses chain into multi-week rewrites. Reference the cascade docs when reviewing the plan — if any cascade is partially mitigated but not fully closed, that's a gap.

<!-- CC-SKILL handoff-message.template.md COMPLETE -->

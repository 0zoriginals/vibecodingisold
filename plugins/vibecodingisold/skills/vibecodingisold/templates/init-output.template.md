---
project: ${PROJECT_NAME}
profile: ${PROFILE}
generated_at: ${DATE}
generator: vibecodingisold v1.0
source_template: core/PLAN-REQUIREMENTS.template.md
source_profile: core/profiles/${PROFILE}.md
---

# Plan Requirements — ${PROJECT_NAME}

> Read this file BEFORE planning the implementation.
> The Mandatory items below derive from senior-engineering practices distilled
> across 7 roles (architect, backend, database, security, devops, sre, qa).
> Skip them at retrofit cost — every item exists because retrofitting it later
> ranges from days to multi-quarter rewrites.

## Context Profile

```yaml
project_name: ${PROJECT_NAME}
project_type: ${PROFILE}
primary_stack: ${PRIMARY_STACK}
data_store: ${DATA_STORE}
deployment_target: ${DEPLOYMENT_TARGET}
expected_scale: ${EXPECTED_SCALE}
compliance: ${COMPLIANCE}
auth_model: ${AUTH_MODEL}
multi_region: ${MULTI_REGION}
mobile_companion: ${MOBILE_COMPANION}
llm_integration: ${LLM_INTEGRATION}
```

## How the AI planning tool must use this file

For every Mandatory item below:

1. Produce a concrete plan step that addresses it, OR
2. Explicitly justify why the item does not apply to this project.

Silent omission is a failure mode. The plan must reference each Mandatory item by domain + number.

For every Conditional item:

1. Check the trigger condition against the Context Profile.
2. If triggered → treat as Mandatory.
3. If not triggered → document the trigger the team will watch for and where the deferred work goes (backlog, M2, M3).

For every Numerical Contract: copy the exact value into the plan. Drift between plan and contract is a synthesis failure that surfaces as cross-system bugs (idempotency replay window mismatch, liveness probe timing out, secret rotation gap).

## Mandatory Items (filtered for ${PROFILE})

${PROFILE_FILTERED_MANDATORY_ITEMS}

> Each item above is sourced from one of the 7 role files. The heading shows
> the source `<role>.md Item N` — read the full item in the source role file
> when planning that area.

## Conditional Items active for this profile

${PROFILE_FILTERED_CONDITIONAL_ITEMS}

## Conditional Items NOT triggered for this profile (deferred)

${PROFILE_DEFERRED_ITEMS}

> The triggers above are the conditions under which a deferred item flips to
> Mandatory. Document each trigger in your roadmap so the team knows when to
> revisit (typically: enterprise-tier signed, multi-region required, EU traffic,
> SOC 2 audit scheduled, log volume cost pressure, ≥2 on-call engineers).

## Numerical Contracts (must match exactly across all systems)

| # | Concept | Canonical value | Affected layers |
|---|---|---|---|
| 1 | Idempotency-Key TTL | 24 hours minimum | API gateway, route handlers, key store |
| 2 | Idempotency-Key body-hash algorithm | SHA-256 | Route middleware |
| 3 | Liveness handler timeout | < 2 seconds | App health endpoint, orchestrator probe config |
| 4 | terminationGracePeriodSeconds floor | 30s (= app shutdown 20s + 10s buffer) | App SIGTERM handler, K8s/orchestrator manifest |
| 5 | preStop sleep (LB deregistration grace) | 5 seconds | Pod lifecycle hook |
| 6 | Webhook timestamp tolerance | 300 seconds (5 min) | Webhook receivers, signature verification |
| 7 | Vuln-scan severity gate | HIGH+CRITICAL with available fix = BLOCK merge | CI pipeline, branch protection |
| 8 | Secret rotation cadence | 90 days (DB creds, API keys, webhook signing secrets) | Secret manager policy, runbook |

For multi-region profiles, also:

| # | Concept | Canonical value | Affected layers |
|---|---|---|---|
| 9 | Active-passive RPO/RTO floor | RPO ≤ 5 min, RTO ≤ 30 min | DB replication, failover runbook |
| 10 | Active-active RPO/RTO floor | RPO < 1 min, RTO ≤ 5 min | Multi-region writers, conflict resolution |

## Highest-leverage items for ${PROFILE}

${PROFILE_LEVERAGE_ITEMS}

> If you only have time to address five Mandatory items in the first sprint,
> these five are the ones with the worst retrofit cost.

## Profile-specific emphasis

${PROFILE_EMPHASIS_NOTES}

## Why AI tools systematically miss these items

See `core/anti-patterns.md` for the 58 cross-cutting patterns and the 3 documented cascades (Express tutorial scaffold, Stripe webhook integration, migration-that-took-down-the-database). The patterns matter more than the individual misses — every AI-generated SaaS scaffold typically chains 4–6 of these into a defect that requires multi-week rewrites to fix.

## Suggested next step

Feed this file into your planning tool:

- **Claude Code + GSD:** `/gsd:plan-phase` reads this automatically when present at repo root.
- **Cursor:** drop into `.cursor/rules/plan-requirements.mdc` with `alwaysApply: true`, OR paste into chat as `@PLAN-REQUIREMENTS.md`.
- **Cline:** add via "Add file to context", then instruct Cline: "Plan against PLAN-REQUIREMENTS.md."
- **Aider:** `/add PLAN-REQUIREMENTS.md` then reference it in your prompt: "Follow PLAN-REQUIREMENTS.md for all planning and code."
- **Plain LLM (ChatGPT, Gemini, local model):** copy the Context Profile + the Mandatory Items section into your context window before asking for a plan.

## Audit checklist (before merging the plan)

- [ ] Every Mandatory item has a plan step OR a justified non-applicability note
- [ ] Every Conditional item has a trigger documented in the roadmap
- [ ] Every Numerical Contract value matches across all referenced layers
- [ ] Highest-leverage items are addressed in the first sprint, not deferred to M2
- [ ] Cross-references to source role files are linked in the plan for deep-dive

<!-- CC-SKILL init-output.template.md COMPLETE -->

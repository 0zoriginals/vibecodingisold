# Aider prompt: audit-spec

Use this prompt to audit an existing `PLAN.md` (or other planning document) against `CONVENTIONS.md` and produce a gap list. Run this when joining an existing project, before a milestone review, or whenever you suspect the plan has drifted from the senior-engineering bar.

---

You have access to two files in this repository:

1. `CONVENTIONS.md` — the senior-engineering Mandatory Items every change in this repo must respect.
2. `PLAN.md` (or another planning document the user names) — the existing plan / spec / roadmap.

Your task is to produce a single new file at the repo root: `AUDIT.md`. Do NOT modify `PLAN.md` — only read it.

**Audit procedure (do this in order):**

1. Read `CONVENTIONS.md` end-to-end. Identify every Mandatory item, every numerical contract, and every anti-pattern.
2. Read `PLAN.md` end-to-end.
3. For each Mandatory item in `CONVENTIONS.md`, classify the plan's coverage:
   - **Addressed-correctly:** the plan addresses the item and the approach matches the item's intent. Quote the relevant `PLAN.md` section.
   - **Addressed-incorrectly:** the plan addresses the item but the approach is wrong (e.g., plan says "rate limit per IP" — but item requires per-identity). Quote both and explain the gap.
   - **Justified-skip:** the plan explicitly states this item does not apply, and the reason is sound for the project profile. Quote the justification.
   - **Unjustified-skip:** the plan does not address the item and provides no justification, OR the justification is invalid (e.g., "we'll add it later", "low priority", "out of scope for V1" without explaining why).
   - **Silently-missing:** the item is not mentioned anywhere in the plan.
4. For each numerical contract in `CONVENTIONS.md`, scan `PLAN.md` for any value that mentions the same concept. Flag any drift (e.g., plan says "Idempotency-Key TTL = 12h", contract requires "24h minimum").
5. For each anti-pattern in `CONVENTIONS.md`, scan `PLAN.md` for any code-path or design that matches. Flag matches.
6. For each Conditional item in `CONVENTIONS.md`, evaluate whether its trigger fires given what `PLAN.md` describes. Flag any Conditional whose trigger fires but which is not addressed.

**Structure of `AUDIT.md`:**

```
# AUDIT — PLAN.md vs CONVENTIONS.md
generated_at: <date>
profile_inferred: <profile name>
total_mandatory_items: <N>
addressed_correctly: <count>
addressed_incorrectly: <count>
justified_skip: <count>
unjustified_skip: <count>
silently_missing: <count>
numerical_contract_drifts: <count>
anti_pattern_matches: <count>
conditional_triggers_fired_but_not_addressed: <count>

## Critical gaps (fix before next milestone)
1. <Item name + source tag>: <one-sentence gap>. Suggested remediation: <one sentence>.
2. ...

## Numerical-contract drifts
1. <Concept>: PLAN says <value>, CONVENTIONS requires <value>. Source: <citation>.
...

## Anti-pattern matches in PLAN
1. <Anti-pattern name>: matched at <PLAN.md section>. Compliant alternative: <citation>.
...

## Conditional triggers fired but not addressed
1. <Item name + source tag>: trigger <condition> fires because <reason from PLAN>. Decision needed: include now or defer-with-watch?
...

## Justified skips reviewed
- <Item name>: skip justification "<quote>" — VALID / INVALID. <one-sentence note>.
...

## Suggested next steps
1. <Highest-priority remediation>
2. <Next-priority>
3. ...
```

**Hard rules:**

- Do NOT modify `PLAN.md`. The audit is read-only.
- Do NOT generate code.
- Quote `PLAN.md` directly for every "Addressed-incorrectly" or "Anti-pattern match" finding — the project owner needs to verify your interpretation.
- If `CONVENTIONS.md` and `PLAN.md` disagree on a value, treat `CONVENTIONS.md` as authoritative and flag the drift.
- Be specific. "Insufficient observability" is not a finding. "sre.md#10 RED metrics not addressed for the /api/checkout endpoint described in PLAN.md §4.2" is a finding.

**Output sequence:**

1. One-screen executive summary (the count line + the top 3 critical gaps).
2. (Wait for the user to acknowledge.)
3. Full `AUDIT.md` to disk.

<!-- AIDER audit-spec.md COMPLETE -->

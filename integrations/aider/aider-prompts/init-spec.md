# Aider prompt: init-spec

Use this prompt at the start of a project to make Aider produce a `PLAN.md` that addresses every Mandatory item from `CONVENTIONS.md`. Copy-paste into Aider, or `/read aider-prompts/init-spec.md` in an active session.

---

You have access to two files in this repository:

1. `CONVENTIONS.md` — the senior-engineering Mandatory Items every change in this repo must respect.
2. The user's PRD or requirements document (the user will name it after this prompt — examples: `PRD.md`, `requirements.md`, `docs/spec.md`, or pasted directly into chat).

Your task is to produce a single new file at the repo root: `PLAN.md`.

**Hard requirements for `PLAN.md`:**

1. The plan must address every Mandatory item from `CONVENTIONS.md`. For each Mandatory item, do exactly one of:
   - **Address it:** state which phase/component implements it, and how. Cite the item by its source tag (e.g., "(architect.md#3)").
   - **Justify skipping it:** state the explicit reason it does not apply to this PRD. "We'll add it later" is not a valid justification. Acceptable reasons: "no public API surface", "no multi-tenant model — single-user-per-deployment", "no payments — no PCI surface", etc.

2. The plan must surface every Conditional item from `CONVENTIONS.md` whose trigger fires for this PRD. For each, decide: include now (and explain how) or document the deferral with the explicit trigger condition the team will watch for.

3. The plan must respect every numerical contract in the table at the top of `CONVENTIONS.md`. Do not propose values that drift from these (e.g., do not suggest a 12h Idempotency-Key TTL — the contract is 24h minimum).

4. The plan must explicitly forbid every anti-pattern listed at the bottom of `CONVENTIONS.md` for the relevant code paths. If the PRD describes a pattern that matches an anti-pattern, name the anti-pattern and propose the compliant alternative.

5. Structure the plan in phases. Each phase has:
   - **Goal:** one sentence.
   - **Mandatory items addressed:** bulleted list with citations.
   - **Conditional items triggered:** bulleted list with triggers.
   - **Deliverables:** what files / endpoints / migrations / configs ship.
   - **Verification:** how we'll know it's done correctly (tests, manual QA, observability metric).

6. Do NOT generate any code yet. The plan is the deliverable.

7. Before writing `PLAN.md`, output a one-screen summary of:
   - Which profile from `CONVENTIONS.md` (or which profile-variant if a `vibecodingisold-profile-<type>.md` is present) you matched the PRD to, and why.
   - Which Mandatory items will require justified skips (with reasons).
   - Which Conditional triggers fired.

Wait for the user to confirm the summary before writing `PLAN.md`.

**Output sequence:**

1. Profile match + skip-justifications + Conditional-trigger summary (one screen).
2. (Wait for "go" from the user.)
3. Full `PLAN.md` to disk.
4. A 5-line completion report: total Mandatory items addressed, total justified skips, total Conditional triggers fired, total phases, and the next recommended Aider session prompt (suggest `pre-implementation-check.md` for the first phase).

<!-- AIDER init-spec.md COMPLETE -->

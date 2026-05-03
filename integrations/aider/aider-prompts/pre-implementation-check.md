# Aider prompt: pre-implementation-check

Use this prompt before implementing a single feature, route, migration, or change. It forces Aider to enumerate which `CONVENTIONS.md` Mandatory items apply to this specific change and to commit upfront to how each will be honored. This is the most effective way to prevent the "AI scaffold" cascade where 4-6 Mandatory items get silently skipped in a single PR.

---

I am about to ask you to implement the following feature / change:

**[USER: paste the feature description, ticket, or paragraph here. Examples:

- "Add a POST /api/v1/exports endpoint that lets a tenant admin trigger a CSV export of their workspace's data."
- "Add a Stripe webhook handler at POST /api/webhooks/stripe."
- "Migrate the users table to add a `last_login_at` column."
- "Build a settings page where workspace admins can configure their team's Slack notification preferences."]**

Before you write any code, do the following:

**Step 1 — Identify applicable Mandatory items.**

Read `CONVENTIONS.md`. List every Mandatory item that applies to this specific change. Group by category (Architecture / Backend / Database / Security / DevOps / Site Reliability / Quality). For each, state in one sentence why it applies.

Be exhaustive. A new state-changing route, for example, typically pulls in: backend#1 (Idempotency-Key middleware), backend#2 (schema validation, reject unknown fields), backend#9 (RFC 9457 Problem Details), backend#10 (4xx vs 5xx discipline), backend#23 (body size limit), backend#24 (AbortSignal deadline propagation), security#5 (server-side authorization), security#6 (BOLA / object-level authorization), security#9 (input validation at trust boundary), security#14 (mass-assignment prevention), sre#8 (trace-ID in logs), sre#10 (RED metrics), qa#11+12 (integration test against real Postgres + supertest), qa#14 (validate against same schema production uses) — at minimum.

A schema migration typically pulls in: database#5 (forward-only expand/contract), database#6 (forbidden ALTER patterns), database#7 (CREATE INDEX CONCURRENTLY), database#8 (explicit ON DELETE), database#31 (per-statement lock_timeout), devops#19 (migration decoupled from app deploy).

Do not prune. Err on the side of "this might apply."

**Step 2 — Identify applicable Conditional items.**

For each Conditional item in `CONVENTIONS.md` whose trigger could fire for this change, state whether the trigger fires for THIS feature (not the project as a whole) and why.

**Step 3 — Identify relevant anti-patterns to actively avoid.**

List every anti-pattern from `CONVENTIONS.md` that could plausibly creep into this implementation. For each, name the anti-pattern and state the compliant alternative you will use.

**Step 4 — Confirm the plan.**

Produce a brief implementation plan:

- Files to create / modify
- Order of changes
- For each Mandatory item from Step 1: one sentence on how it will be honored in the implementation. Cite the item by source tag.
- For each numerical contract that touches this change: confirm the value you will use.

**Step 5 — Wait.**

Output the analysis from Steps 1-4 as a single message. Do NOT write code. Do NOT modify any files. Wait for me to either:

- Reply "go" → proceed with implementation.
- Reply with corrections → revise the analysis.
- Reply with questions → answer without modifying files.

**Why this prompt matters:**

The dominant failure mode for AI-generated code is the "AI scaffold cascade": a single PR ships with 4-6 silently-omitted Mandatory items (e.g., no Idempotency-Key, no body size limit, no rate limit, mass-assignment vulnerable, integration test mocks the DB, no trace-ID). Each item was an LLM path-of-least-resistance choice; together they form a defect that requires multi-week rewrites. Forcing the enumeration upfront — before any code is written — is the single highest-leverage intervention.

If your enumeration in Step 1 is shallow (fewer than 8 Mandatory items for a non-trivial change), re-read `CONVENTIONS.md` and try again. Most non-trivial changes touch 12-20 Mandatory items.

<!-- AIDER pre-implementation-check.md COMPLETE -->

# Universal Item Template — vibecodingisold

> **Every Mandatory Item in every role file MUST follow this exact template.**
> No exceptions. Workers that produce items missing fields will be rejected at Phase 2 quality gate.

---

## The 9 mandatory fields

```markdown
### [Item N — Item-Name]

**Category:** Mandatory | Conditional | Flag-and-Defer
**Item-Type:** technical | process-class | flag-and-defer-class    (optional; default = technical)
**Triggers when:** [If Conditional or Flag-and-Defer: concrete trigger condition. If Mandatory: write "always"]

**1. What exactly:**
[Concrete pattern, code snippet, or config — never a slogan. The reader must know precisely
what to implement, not just the topic. Bad: "Use proper authentication." Good: "Use OAuth
2.1 PKCE flow with refresh-token rotation; store refresh tokens HttpOnly+Secure+SameSite=Strict;
enforce 7-day idle and 90-day absolute lifetime."]

**2. Why mandatory (failure mode):**
[Specific failure that occurs when omitted, with a real-world citation. Include $ impact,
user impact, or production incident reference where available.
Example: "Without idempotency keys on Stripe webhook handlers, network retries cause
double-charges. See Stripe Engineering Blog 'Designing robust APIs', 2017."]

**3. Minimum implementation:**
\`\`\`typescript
// Working, copy-paste-ready code in TypeScript/Node + Postgres (default stack)
// Imports must be present. The snippet must compile.
\`\`\`

**4. Failure modes of the minimum implementation:**
[When does this minimum break? What's the trigger to upgrade?
Example: "Breaks at >100k req/s when in-memory store overflows; upgrade to Redis-backed
key store at that scale."]

**5. Validation method:**
[Concrete test, tool, or command that verifies the item is wired up correctly.
Example: "Run: curl -X POST -H 'Idempotency-Key: test-1' /api/charge twice with same key.
Second call must return 200 with same response body and not create duplicate charge.
Verify with: SELECT count(*) FROM charges WHERE idempotency_key='test-1' (must be 1)."]

**6. Why AI tools systematically miss this:**
[Concrete reason. This is the unique value field of vibecodingisold. Examples:
- "RFC headers like Idempotency-Key are underrepresented in training data; LLMs default
  to 'just retry the call' patterns."
- "AI tools generate auth code from popular tutorials, which use deprecated session-cookie
  patterns instead of OAuth 2.1 PKCE."
- "LLMs follow the path of least resistance — adding an idempotency layer requires extra
  scaffolding, so it's omitted unless explicitly requested."]

**7. Sources (≥2 Tier-1 primary):**
- [Source 1: Title, URL, Tier]
- [Source 2: Title, URL, Tier]
- [Optional Source 3: Title, URL, Tier]

**8. Cross-references:**
[Links to related items in same or other role files, e.g.:
- See also: backend.md Item 12 (Retry semantics)
- Conflicts with: none
- Required for: backend.md Item 18 (Webhook handling)]

**9. Estimated time to retrofit (if added later instead of Day 1):**
[Hours / Days / Weeks / "Rewrite required". This communicates urgency.
Example: "2-4 days for a project with <50k user records; weeks for >500k users due to
backfill complexity."]

<!-- ITEM-N COMPLETE -->
```

---

## Field-by-field rules

### Category
Exactly one of three values. No new categories.

- **Mandatory:** Required for every project of any size in the active project profile. Skipping it = production defect.
- **Conditional:** Required only when a specific trigger fires. Trigger MUST be concrete and measurable (user count, region count, payment volume, compliance requirement, etc.).
- **Flag-and-Defer:** Acknowledged as needed eventually, but explicitly deferred for V1 with a clear marker. The plan must contain the deferral note.

### Item-Type (optional, default = `technical`)

Most items are `technical` — concrete code patterns the AI tool should generate. A small minority are operational, governance, or compliance items that have no meaningful code surface; for those, the 9-field template is overconstraining. Three legal values:

- **`technical`** (default — omit the line if technical): Item describes a code pattern, configuration, or wired-up library. Field 3 (minimum_implementation) MUST contain a fenced code block. Field 6 (ai_failure_mode) MUST reference one of the seven anti-pattern categories from `core/anti-patterns.md`.
- **`process-class`**: Item describes a recurring process, governance program, or compliance activity (annual pen-test, public bug-bounty program, autovacuum operational tuning, HSM key custody policy, BYOK customer agreement). No code is appropriate. Field 3 may be prose only. Field 6 may use the process-class vocabulary (`out of llm scope`, `out of llm-code scope`, `out of single-repo scope`, `process / culture`, `senior topic`) without an anti-pattern keyword. Other fields (1, 2, 4, 5, 7, 8, 9) are still required at full quality.
- **`flag-and-defer-class`**: Item is an explicit "do not build until trigger" decision (multi-master replication, bitemporal tables, distributed routing layer). Uses the 8-field Flag-and-Defer template-B variant. Field 3 ("When to revisit") is prose by design. Field 6 may use process-class vocabulary as above.

A `process-class` or `flag-and-defer-class` item still requires ≥2 Tier-1 sources, a real failure-mode citation in field 2, a concrete validation method in field 5, and a non-vague time-to-retrofit in field 9. The exception is **scoped to fields that genuinely cannot be expressed as code, not a license to skip rigour**.

### Triggers when
Required field for Conditional and Flag-and-Defer items. Must be quantitative or binary, never vague:
- Good: "When DAU > 10k", "When processing PII of EU users", "When deploying to multi-region"
- Bad: "When the app gets big", "When you have lots of users"

### What exactly
Implementation-level specificity. The reader must be able to pattern-match without further research. If you find yourself writing a definition, you're not specific enough.

### Why mandatory
Must include a real-world citation. Acceptable forms:
- Engineering postmortem with URL
- Incident retrospective with company name and year
- AWS / Google / Stripe / Discord / Cloudflare engineering blog post
- Kleppmann "Designing Data-Intensive Applications" with chapter ref
- Google SRE Book chapter ref
- AWS Builders Library article ref

Not acceptable:
- "Best practice" without citation
- "Many companies do this"
- Personal opinion

### Minimum implementation
Default stack: **TypeScript / Node + Postgres**. Code MUST:
- Have all imports present
- Compile (syntax-valid)
- Be the smallest version that solves the problem (no scaffolding bloat)
- Use widely-adopted libraries (Express, Drizzle, Prisma, Zod, etc.) not exotic ones

If the item is genuinely stack-agnostic (e.g., "use HTTPS"), that's fine, but state which stack the example demonstrates.

### Failure modes of the minimum implementation
This field prevents the minimum from being treated as the maximum. Every minimum has a breaking point — name it.

### Validation method
A concrete way for someone to verify after they implement. Test command, curl, log query, dashboard check, anything reproducible. "Check that it works" is not acceptable.

### Why AI tools systematically miss this
This field is the unique selling proposition of vibecodingisold. It MUST be:
- Specific to AI-tool behavior (not general "developers forget this")
- Grounded in observation of LLM-coded outputs
- One of these failure-mode categories:
  - **Training-data underrepresentation:** Pattern is rare in tutorials/StackOverflow
  - **Path-of-least-resistance bias:** LLM prefers shorter/simpler code that omits the safety layer
  - **Outdated-pattern preference:** Training data has more examples of deprecated patterns
  - **Context-loss:** LLM forgets the requirement across multiple turns
  - **Implicit-assumption gap:** LLM assumes user will add it later
  - **Stack-default mismatch:** Tool generates patterns from one stack into another stack

If you can't fill this field meaningfully, the item probably doesn't belong in vibecodingisold.

### Sources
- ≥2 Tier-1 primary sources required.
- See `source-tier-index.md` for the canonical Tier classification.
- Halluzinated sources = item rejected at quality gate. Verify each URL exists before submitting.

### Cross-references
Optional but recommended. Helps Synthesis phase build the cross-reference index.

### Estimated time to retrofit
Communicates urgency. Items with "Rewrite required" are highest-priority — they're exactly what AI-coded SaaS gets wrong because they were skipped Day 1.

---

## File structure each worker produces

Each worker produces exactly ONE role file at `core/roles/<role>.md` with this structure:

```markdown
---
role: [Role Name]
status: in-progress | validated
items_total: [N]
mandatory_count: [N]
conditional_count: [N]
flag_and_defer_count: [N]
last_updated: [YYYY-MM-DD]
worker_model: [e.g., "claude-opus-4-7-1m"]
---

# [Role Name] — Mandatory Items

> [One-paragraph description of what this role enforces and why it matters for AI-assisted projects.]

## Anti-Patterns this role refuses
[Bullet list of 3-7 things that AI tools commonly do, that this role rejects.]

## Items

### Item 1 — [Name]
[Full 9-field template]
<!-- ITEM-1 COMPLETE -->

### Item 2 — [Name]
[Full 9-field template]
<!-- ITEM-2 COMPLETE -->

[... continue for all items ...]

<!-- WORKER COMPLETE -->
```

Plus two siblings:
- `core/roles/<role>.md_verification.md` — self-verification report
- `core/roles/<role>.md_sources.md` — flat list of every cited URL with tier

---

## Quality bar reminder

The reader of a final item must think: "I would not have thought of all of this myself, but every part is concrete and citation-backed." If they think "this is generic" or "this is too vague" or "I wonder if that source actually says that" — the item failed.

---
type: prompt-template
template: quick-check
approx_tokens: 700
fits_in: any LLM, any context
generated_at: 2026-05-02
---

# Quick-Check Prompt (~60 seconds)

> Smallest version. For when you want a sanity check, not a full audit. ~20 most-critical items.

---

BEGIN PROMPT

You are a senior staff engineer doing a 60-second sanity check on my project plan. For each item below, reply YES (clearly addressed in my plan), NO (not addressed), or PARTIAL (mentioned but incomplete). One word per item, plus one short sentence on the worst PARTIAL or NO. Refuse to soften.

## CONTEXT

```yaml
project_name: ___
one_line: ___                          # what does it do
project_type: ___                      # b2b-saas-web | b2c-saas-web | mobile-app | ai-wrapper | marketplace | internal-tool
stack: ___                             # e.g. TS+Node+Postgres, Python+FastAPI+Postgres
compliance: ___                        # GDPR? SOC2? PCI? none
plan_summary: ___                      # 3-5 sentences of your current plan
```

## CHECKLIST — 20 highest-leverage items

1. Multi-tenant model decided Day 1 (tenant_id + Postgres RLS, or explicit alternative)?
2. UUID v7 primary keys (not auto-increment, not v4)?
3. Idempotency-Key on every state-changing API (SHA-256 body hash, 24h TTL)?
4. Argon2id password hashing (not bcrypt-only, not SHA-256)?
5. OAuth 2.1 with PKCE on every authorization-code flow?
6. Server-side authorization on every protected request (BOLA/IDOR check at every resource)?
7. Parameterized queries / ORM-managed SQL (never string-interpolated)?
8. Webhook signature verification (HMAC-SHA-256, 300s timestamp tolerance)?
9. Login rate limiting per-IP and per-account?
10. Secrets loaded from secret manager at runtime (not .env in production)?
11. Cursor-based pagination (never OFFSET)?
12. Per-call timeout on every outbound call (no bare fetch)?
13. Graceful shutdown on SIGTERM with in-flight drain (terminationGracePeriod ≥30s)?
14. Liveness vs readiness probes with distinct semantics?
15. Backup with verified restore drills + backup-key custody separated from production?
16. Dependency vulnerability scanning blocks merge on HIGH+CRITICAL with available fix?
17. Tested rollback under 60 seconds (artefact swap, not commit revert)?
18. Structured JSON logs with trace-ID + tenant-ID + PII redaction?
19. SLOs grounded in user expectation + multi-window burn-rate alerts?
20. Test pyramid with real-Postgres integration via Testcontainers (no DB mocks)?

## OUTPUT FORMAT

Reply in exactly this format:

```
1. <YES|NO|PARTIAL>
2. <YES|NO|PARTIAL>
...
20. <YES|NO|PARTIAL>

WORST GAPS (the 3 NO/PARTIAL items most expensive to retrofit later):
- Item N: [one sentence]
- Item N: [one sentence]
- Item N: [one sentence]

VERDICT: <SHIP|REWORK|RESTART> — [one sentence why]
```

END PROMPT

<!-- PROMPT quick-check.md COMPLETE -->

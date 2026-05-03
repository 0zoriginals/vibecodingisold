---
phase: 3.5
type: conflict-resolutions
authored_by: brain (claude-opus-4-7-1m)
authored_at: 2026-05-02
purpose: Brain decisions on the 9 cross-role conflicts identified in
  _adversarial-gaps.md Section B. These decisions are inputs for both
  Phase 3.5 (gap-filling subagents) and Phase 4 (synthesis).
---

# Conflict Resolutions — vibecodingisold V1

> Brain-side decisions on canonical ownership and numerical alignment.
> Each decision names: (a) which role owns the *what*, (b) which roles
> own the *how* / *where*, (c) the numerical contracts that must match
> across files. Synthesis enforces these alignments mechanically.

---

## B1 — RLS as primary tenant-isolation control

**Decision:** RLS is mandatory for shared-schema-Postgres. The "scoped query helper alone" path is ONLY acceptable for non-Postgres datastores.

**Canonical owner:** database.md Item 10 (RLS implementation contract)

**Cross-references:**

- architect.md Item 3 → cross-ref to database.md Item 10 + security.md Item 8
- security.md Item 8 → rewritten in Phase 3.5 to "RLS *and* application-scoped helper as defense in depth (Postgres profile); scoped helper alone (Conditional, non-Postgres datastore)"

**Phase 3.5 action:** security.md Item 8 patched (gap-filler instructed to update field-1).

---

## B2 — Idempotency-Key ownership (architect vs backend)

**Decision:** Architect = the *commitment* and *data shape* (key format, TTL, body-hash semantics). Backend = the *middleware implementation* and storage path.

**Canonical numbers (must match in both files):**

- TTL: 24 hours minimum
- Key format: 8-128 chars, charset `[A-Za-z0-9_-]`
- Body-hash algorithm: SHA-256
- Conflict response: 409 Problem-Details `urn:problem:idempotency-conflict`
- In-flight detection: 60-second reaper for entries with NULL response status

**Phase 3.5 action:** Synthesis-time verification only. No worker change required (both files already align — verified in spot-check Item 1 of each).

---

## B3 — Probes (3-way ownership)

**Decision:**

- **SRE Item 26+27** owns the *contract* (semantic distinction: liveness = process alive, readiness = ready to serve, startup = grace for slow boot)
- **Backend Item 18** owns the *handler shape* (what each endpoint checks)
- **DevOps Item 14** owns the *manifest tuning* (timeoutSeconds, periodSeconds, failureThreshold)

**Canonical numbers (must match):**

- Liveness handler timeout: <2s (handler must respond quickly)
- Liveness probe orchestrator timeout: ≥3s, period 10s, failureThreshold 3
- Readiness handler timeout: <2s
- Readiness probe period: 5s, failureThreshold 2
- Startup probe failureThreshold × period ≥ 60s for slow-boot apps

**Phase 3.5 action:** None for workers. Synthesis aligns numbers if any drift.

---

## B4 — Graceful shutdown (backend vs devops)

**Decision:**

- **Backend Item 17** owns the *handler* (SIGTERM listener, in-flight drain, connection close).
- **DevOps Item 15** owns the *manifest* (terminationGracePeriodSeconds, preStop hook).

**Canonical numerical contract:**

- `terminationGracePeriodSeconds ≥ app.shutdownTimeout + 10s`
- App default `shutdownTimeout`: 20s
- Therefore `terminationGracePeriodSeconds` default: 30s minimum
- preStop sleep: 5s (load-balancer deregistration grace)

**Phase 3.5 action:** Synthesis-time verification only.

---

## B5 — Vulnerability scanning (4 places)

**Decision:**

- **security.md Item 30** = canonical severity-gate policy (the *what* and *threshold*)
- **devops.md Item 10** = image/container scanning *implementation* (Trivy/Grype in pipeline)
- **devops.md Item 31** = automated update PR operations (Renovate/Dependabot config) — NOT a gate
- **qa.md Item 25** = merge-gate enforcement (the same policy as security.md Item 30, but enforced at PR level)

**Canonical severity-gate policy:**

- HIGH+CRITICAL with available fix: BLOCK merge
- CRITICAL without fix: BLOCK merge until exception ticket created with 14-day SLA
- MEDIUM with fix: open auto-PR (Renovate/Dependabot)
- LOW: tracked but non-blocking

**Phase 3.5 action:** Gap-fillers verify cross-references. Synthesis aligns thresholds.

---

## B6 — Secret management (devops vs security)

**Decision:**

- **security.md Items 19+20** own the *what* (no plaintext anywhere, rotation policy, scanning)
- **devops.md Item 24** owns the *delivery mechanism* (IAM role / OIDC for fetch, boot-time injection, never bake into image)

**Canonical rotation policy:**

- Database credentials: 90 days
- API keys (external services): 90 days
- Webhook signing secrets: 90 days, with grace-period dual-validation during rotation
- TLS certificates: automated via ACME, expire-2-week alarm
- OIDC tokens: short-lived (1h), no rotation needed

**Phase 3.5 action:** Synthesis enforces the rotation policy is named exactly once (in security.md).

---

## B7 — License scanning (security vs devops)

**Decision:** Both items remain.

- **security.md Item 39** = legal-risk framing (GPL/AGPL contamination, attribution requirements)
- **devops.md Item 45** = pipeline-gate enforcement (SPDX scan in CI), references security Item 39 for the *why*

**Phase 3.5 action:** Cross-reference only.

---

## B8 — Multi-region failover (architect vs devops)

**Decision:** Active-passive is the cheaper default; active-active is the stronger trigger.

- **architect.md Item 32** = active-active *Conditional* with trigger: "when global write latency requires regional writes OR when regulatory data sovereignty mandates regional isolation"
- **devops.md Item 40** = active-passive failover infrastructure as the default Conditional with trigger: "when 99.95%+ availability is committed in a customer SLA"

**Canonical RPO/RTO targets per profile:**

- Active-passive default: RPO ≤ 5min, RTO ≤ 30min
- Active-active: RPO < 1min, RTO ≤ 5min (but conflict-resolution policy mandatory)

**Phase 3.5 action:** Synthesis aligns the trigger statements between the two items.

---

## B9 — Webhook idempotency (backend vs security)

**Decision:**

- **security.md Item 29** = signature-verification crypto contract (HMAC-SHA-256, timestamp tolerance, constant-time compare)
- **backend.md Item 12** = receiver-handler pattern (idempotent processing, fast 2xx, replay window, queue-and-acknowledge)

**Canonical timestamp tolerance:** 5 minutes (300 seconds). Both files must state the same value.

**Phase 3.5 action:** Synthesis-time verification only.

---

## Misplacement Resolutions (from Section C of adversarial review)

### C2 — Chaos engineering (qa Item 38 → sre Item 43)

**Decision:** Fold qa.md Item 38 into a one-line cross-reference pointing to sre.md Item 43. Chaos engineering is operational, not pre-merge testing.

**Phase 3.5 action:** qa.md gap-filler instructed to convert Item 38 into a cross-reference stub.

### C3 — Rollback drill (qa Item 39 → devops Item 18 + sre Item 38)

**Decision:** Same — convert qa.md Item 39 into a cross-reference stub pointing to devops.md Item 18 (60s rollback) and sre.md Item 38 (DR drill).

### C5 — Load testing (qa Item 32 vs sre Item 30)

**Decision:** Split cleanly:

- **sre.md Item 30** = before-launch capacity model with realistic-traffic emphasis
- **qa.md Item 32** = smoke-load CI gate on every release with performance budget assertion

Both keep, but synthesis verifies the budget threshold is stated in qa.md only (not duplicated in sre.md).

### C4 / C7 — License scanning + image signing

Cross-references only, no item moves.

### C8 — Slow-client limits (backend Item 27 + devops Item 30)

Both keep, cross-reference each other.

---

## Numerical contracts that must align across files (synthesis enforcement)

The following numbers appear in multiple role files and must be identical:

| Concept | Canonical value | Files |
|---|---|---|
| Idempotency-Key TTL | 24 hours | architect Item 8, backend Item 1 |
| Liveness handler timeout | <2s | backend Item 18, devops Item 14, sre Item 26 |
| terminationGracePeriodSeconds floor | 30s | backend Item 17, devops Item 15 |
| Webhook timestamp tolerance | 300s (5 min) | backend Item 12, security Item 29 |
| Vuln-scan HIGH+CRITICAL gate | BLOCK with available fix | devops Item 10, security Item 30, qa Item 25 |
| Secret rotation cadence | 90 days (DB creds, API keys, webhooks) | security Items 19+20, devops Item 24 |
| Active-passive RPO/RTO floor | 5min / 30min | architect Item 32, devops Item 40 |
| Active-active RPO/RTO floor | <1min / 5min | architect Item 32, devops Item 40 |

Synthesis MUST verify these numbers match. Drift = fail gate.

---

## Open questions deferred to Phase 4

- ASVS 4.0 → 5.0 version refresh: 40 references in security.md. Section numbers have shifted between versions. Decision deferred to synthesis with option to leave as 4.0.3 (most stable as of late 2025) and add a frontmatter note that v5.0 is published.
- Whether to absorb gap A19 (test-data PII hygiene) as a single item or split between security.md (the policy) and qa.md (the enforcement). Recommendation: security owns the policy item, qa cross-references in its anonymization item.

<!-- CONFLICT RESOLUTIONS COMPLETE -->

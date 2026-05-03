---
role: Site Reliability Engineer
status: validated-by-brain
items_total: 47
mandatory_count: 35
conditional_count: 9
flag_and_defer_count: 3
last_updated: 2026-05-02
worker_model: claude-opus-4-7-1m
---

# Site Reliability Engineer — Mandatory Items

> This role enforces the observability, SLO, alerting, incident-response and operability discipline that AI-assisted projects systematically skip. The pattern that breaks AI-coded SaaS is not "they had no logs" — it is "they had `console.log("user logged in")` instead of structured JSON, no trace-IDs to correlate across services, alerts that fired on `CPU > 80%` instead of user-facing latency, and an SLO of 99.99% picked because it sounded professional but engineered against nothing measurable." Every item below replaces a tutorial-era observability default with a Day-1 production default. Scope is exclusively the operability layer: SLO definition, error-budget policy, structured logging content, metrics taxonomy, distributed tracing, alerting policy, dashboards, incident command, postmortem culture, on-call ergonomics, synthetic monitoring, error tracking, and operational drills. Application code that emits these signals belongs to `backend.md`; CI/CD pipelines and infrastructure-side observability provisioning belong to `devops.md`; security event logging belongs to `security.md`. Cross-references are explicit where boundaries touch.

## Anti-Patterns this role refuses

- "We'll add monitoring after launch" — first incident has no diagnostic data, MTTR is whatever the on-call's git-blame stamina can sustain.
- "Alert on CPU > 80%" — symptom-blind, fires before user impact and dies in noise; SRE Book Ch.6 has been refusing this since 2016.
- "All alerts are P1" — alert fatigue, real ones missed; the cost of one false P1 is weeks of suppressed alert hygiene.
- "Logs are our primary debugging tool" — without trace-ID correlation, cross-service debugging at 3am is archaeology, not engineering.
- "99.99% uptime because that sounds good" — engineering for an unmeasured target, error budget never computed, freeze policy never triggers.
- "Status page updated manually" — you forget during the incident; users find out via Twitter; trust dies in the gap.
- "Single dashboard with 100 graphs" — nobody can read it during crisis; the dashboard is a museum, not a tool.
- "Tracing only when there's a problem" — too late; you can't retroactively instrument a request that already failed.
- "The postmortem says someone made a mistake" — non-blameless culture means nobody surfaces problems, the next incident is bigger.
- "Run a chaos test in prod with no preparation" — chaos is not recklessness; an unprepared game day is itself the incident.
- "`console.log` everywhere, we'll switch to structured logs later" — `later` arrives during the incident; regex-grepping unstructured text at volume is a career-shortener.
- "We use Datadog, so we have observability" — vendor purchase ≠ instrumentation; an empty Datadog account costs the same as a full one.

## Items

### Item 1 — Define SLIs as ratios over valid events per critical user journey

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Identify the ≤5 Critical User Journeys (CUJs) of the product (e.g., sign-up, login, create-resource, payment, primary-read). For each CUJ, define Service Level Indicators as a ratio: `SLI = good_events / valid_events`. Minimum SLIs per CUJ: (a) availability — `SLI = count(status<500) / count(status≠499 AND not pre-auth)`; (b) latency — `SLI = count(duration<threshold) / count(valid_requests)` with threshold derived from CUJ (e.g., 200ms for read, 1s for checkout). SLIs are computed from server-side instrumentation (HTTP middleware), not from synthetic probes alone, and are encoded as Prometheus recording rules so they exist as a queryable signal independent of any dashboard.

**2. Why mandatory (failure mode):**
Without ratio-form SLIs over valid events, you cannot compute SLO compliance over a window — every "uptime" claim becomes a hand-wave. Aggregate uptime from a status page is not an SLI: it includes invalid traffic (404s, pre-auth 401s, client aborts) that distort the signal in both directions. Stripe Engineering's published reliability work explicitly attributes their per-API SLI taxonomy to this distinction: a journey-scoped ratio shows that "sign-up is degraded while checkout is fine," which a single uptime gauge buries. Without journey-scoped SLIs, the freeze-policy in Item 3 has no input data and the multi-burn-rate alerts in Item 4 cannot be expressed.

**3. Minimum implementation:**

```typescript
// src/observability/sli.ts — Stack: Express + prom-client
import client from 'prom-client';

export const httpRequestsTotal = new client.Counter({
  name: 'http_requests_total',
  help: 'HTTP requests by route, method, status, journey',
  labelNames: ['route', 'method', 'status_class', 'journey'] as const,
});

export const httpRequestDurationSeconds = new client.Histogram({
  name: 'http_request_duration_seconds',
  help: 'Server-side request duration',
  labelNames: ['route', 'method', 'journey'] as const,
  buckets: [0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10],
});

// HTTP middleware tags every request with the CUJ it belongs to (or 'other').
export function sliMiddleware(req, res, next) {
  const start = process.hrtime.bigint();
  res.on('finish', () => {
    const journey = req.cuj ?? 'other';
    const route = req.route?.path ?? 'unmatched';
    const statusClass = `${Math.floor(res.statusCode / 100)}xx`;
    const seconds = Number(process.hrtime.bigint() - start) / 1e9;
    httpRequestsTotal.inc({ route, method: req.method, status_class: statusClass, journey });
    httpRequestDurationSeconds.observe({ route, method: req.method, journey }, seconds);
  });
  next();
}
```

```yaml
# prometheus/rules/sli.yml — recording rules expose SLI ratios for SLO eval
groups:
- name: sli
  rules:
  - record: sli:checkout:availability:ratio_5m
    expr: |
      sum(rate(http_requests_total{journey="checkout",status_class!="5xx"}[5m]))
      /
      sum(rate(http_requests_total{journey="checkout"}[5m]))
  - record: sli:checkout:latency_under_1s:ratio_5m
    expr: |
      sum(rate(http_request_duration_seconds_bucket{journey="checkout",le="1"}[5m]))
      /
      sum(rate(http_request_duration_seconds_count{journey="checkout"}[5m]))
```

**4. Failure modes of the minimum implementation:**
SLI from server-side metric misses outages where the user can't reach the server (CDN, DNS, edge) — pair with synthetic probes (Item 32) for client-perspective signal. `journey` label cardinality stays bounded only as long as someone gates new journey values on review; an autocompleted `req.cuj = req.path` regression explodes cardinality (cross-ref Item 13). Latency SLI computed from a histogram is bucket-bound — picking 1s bucket when the real CUJ threshold is 800ms produces a misleadingly compliant SLI; revisit buckets quarterly per CUJ.

**5. Validation method:**
`curl http://localhost:9090/api/v1/query?query=sli:checkout:availability:ratio_5m` must return a value in `[0, 1]`. Negative test: stop the database, generate 50 checkout requests, observe the ratio drop visibly. Per-CUJ test: `for j in checkout signup login; do curl ".../query?query=sli:${j}:availability:ratio_5m"; done` — every declared CUJ must return a sample (no silent missing journeys).

**6. Why AI tools systematically miss this:**
Training-data underrepresentation: the SLO-as-ratio formulation is rare in tutorials, which conflate "uptime monitoring" with "ping a /health endpoint and chart green/red". LLMs trained on observability blog posts produce dashboards-and-alerts code without the upstream SLI definition that makes downstream alerts meaningful. The result is a Prometheus deployment where dashboards exist but `sli:*:ratio_*` recording rules do not — you can graph latency but cannot answer "are we meeting our SLO."

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Workbook Ch. 2 ("Implementing SLOs") — Tier 1
- Site Reliability Engineering Book Ch. 4 ("Service Level Objectives") — Tier 1
- Stripe Engineering: "Online migrations at scale" (uses per-journey SLI framing) — <https://stripe.com/blog/online-migrations> — Tier 1
- Google SRE Workbook: "Implementing SLOs" — <https://sre.google/workbook/implementing-slos/> — Tier 1

**8. Cross-references:**

- See also: backend.md (HTTP error semantics that feed `status_class`), Item 4 (burn-rate alert consumes these recording rules), Item 13 (cardinality discipline on `journey` label), Item 32 (synthetic probes for client-side SLI complement).
- Required for: Items 2, 3, 4, 5, 17, 29 (every SLO-derived item depends on these recording rules existing).

**9. Estimated time to retrofit (if added later instead of Day 1):**
3-5 days for a small Express service with clean route definitions. 2-4 weeks for a multi-service product where journey labels must be threaded through async queues and worker code (cross-ref Item 16); the political work of agreeing what counts as a "good event" with product owners is often the slow part.

<!-- ITEM-1 COMPLETE -->

### Item 2 — SLO targets grounded in user expectation, not arbitrary 99.99%

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
For each SLI from Item 1, set an SLO target that is justified by either (a) measured historical performance over the last 28 days minus a stretch increment, or (b) explicit user-tolerance research / contractual SLA, never by "what sounds professional". Default targets for an early-stage paid SaaS without contractual obligation: availability 99.5%–99.9%; latency p95 1s for interactive routes, 5s for batch. Window is 28 days rolling — matches typical user awareness window. Each additional "nine" of availability above 99.9% requires the entire dependency chain to operate at one nine higher (math: a service depending on three external SLOs at 99.9% can target at most ~99.7%); document the dependency math in the SLO file. Forbidden: 99.99% as the default first SLO.

**2. Why mandatory (failure mode):**
SRE Workbook Ch. 2 explicitly warns against "aspirational SLOs" — targets above measured baseline immediately exhaust error budget on routine deploys, training the team to ignore the alerts that follow. The cost of one extra "nine" above 99.9% is roughly an order of magnitude in infrastructure spend (multi-region, redundant dependencies, autonomous failover); a free-tier feature priced at "we'll get to it" cannot afford 99.99%. Conversely, an SLO set below user tolerance (e.g., 95% on payment) burns trust the first time it's "compliant but broken". The target is an engineering input, not a marketing output.

**3. Minimum implementation:**

```yaml
# slos/checkout.yaml — OpenSLO format, generates Prometheus rules via Sloth
apiVersion: openslo/v1
kind: SLO
metadata:
  name: checkout-availability
  displayName: Checkout availability
  labels:
    team: payments
spec:
  service: checkout
  description: |
    Fraction of checkout-create requests that return non-5xx.
    Rationale: 99.5% target = 1 budget exhaustion / quarter at current
    deploy cadence. Raising to 99.9% requires multi-AZ DB (Item 38)
    + reduced deploy-rollback time (devops.md Item 18).
  budgetingMethod: Occurrences
  timeWindow:
  - duration: 28d
    isRolling: true
  objectives:
  - displayName: 99.5% availability
    target: 0.995
    sliRef: sli:checkout:availability:ratio_5m
- name: checkout-latency-p95-1s
  spec:
    objectives:
    - target: 0.99    # 99% of requests under 1s — chosen from CUJ user-research
      displayName: p95 < 1s
```

```typescript
// scripts/check-slo-realism.ts — fail CI if SLO target > current 28d compliance
import { query } from './prom-client.js';
const target = 0.995;
const observed = Number((await query('avg_over_time(sli:checkout:availability:ratio_5m[28d])')));
if (observed < target) {
  console.error(`SLO target ${target} exceeds 28d observed ${observed.toFixed(4)} — aspirational, will burn budget on routine deploys.`);
  process.exit(1);
}
```

**4. Failure modes of the minimum implementation:**
A 28d rolling window obscures regressions in week 1 — pair with a 1d/7d secondary view. Targets set against historical baseline lock in past mistakes (e.g., a flaky deploy pipeline) as "normal" — schedule annual SLO renegotiation against user research, not just trailing data. Per-region or per-tenant variance can hide behind a global SLO; if any single tenant's experience is materially worse, split the SLO (cross-ref Item 5).

**5. Validation method:**
`grep -r "target:" slos/ | awk '{print $NF}' | sort -u` — no value should be `0.9999` for a service without contractual 99.99% SLA. Run `npm run check-slo-realism` against staging Prometheus — must pass. Negative test: temporarily set `target: 0.999` on a service with 99.5% observed compliance; the realism check must fail CI.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: when asked "set up an SLO", LLMs default to the single most-cited round number from training data — 99.99% — because tutorial blog posts use it as the example. The trade-off math (cost of each nine, dependency multiplication, error-budget consequence) is subtle and stack-specific, so it gets dropped. The result is a service with a 99.99% target on a single-AZ Postgres deployment whose underlying reliability tops out at ~99.6%.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Workbook Ch. 2 ("Implementing SLOs") — Tier 1
- Site Reliability Engineering Book Ch. 4 ("Service Level Objectives") — Tier 1
- Google SRE Workbook: "The Art of SLOs" — <https://sre.google/workbook/art-of-slos/> — Tier 1
- OpenSLO Specification — <https://github.com/OpenSLO/OpenSLO> — Tier 1

**8. Cross-references:**

- See also: Item 1 (SLI ratios), Item 3 (error budget computed from this target), Item 5 (SLO catalog).
- Conflicts with: marketing SLA promises that pre-date measurement.
- Required for: Item 4 (burn-rate alert thresholds derive from `1 - target`).

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 days to write the SLO documents. Weeks-to-months of negotiation if a marketing-set 99.99% commitment exists in customer contracts and engineering needs to walk it back; that conversation is the actual work.

<!-- ITEM-2 COMPLETE -->

### Item 3 — Error-budget policy with codified freeze rules

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Document an Error-Budget Policy in the repo (`docs/error-budget-policy.md`) covering: (a) error-budget formula `EB = (1 - SLO_target) × window`; (b) burn-rate response matrix — at 50% budget burn within 25% of window, freeze non-essential changes; at 100% burn, only reliability work until window resets; (c) named accountable parties — who declares the freeze, who lifts it, escalation if disputed; (d) exemption process — what counts as "essential" during freeze. Policy is signed by engineering lead AND product lead — both signatures required, because the policy commits product to deferring features when budget is exhausted.

**2. Why mandatory (failure mode):**
SRE Workbook Ch. 4 documents the central failure of budget-less reliability work: without a pre-agreed policy, every burn-down becomes a per-incident negotiation between "ship the feature" and "stabilize", and product wins every time because reliability work has no scheduled slot. The policy is the *only* thing that converts a number on a dashboard into product-prioritization input. Companies that adopted SLOs without an explicit freeze policy (Google's own early adoption, documented in Workbook Ch. 4) saw SLO compliance drift downward over 12-18 months because alerts fired but nobody paused features.

**3. Minimum implementation:**

```markdown
# docs/error-budget-policy.md
## Active SLOs and budget
| SLO | Target | 28d budget | Today's burn |
|---|---|---|---|
| checkout-availability | 99.5% | 3h 21m of downtime | (computed) |
| checkout-latency-p95-1s | 99% | (computed) | (computed) |

## Burn-rate response matrix
| Window burn | Action | Decided by | Communicated via |
|---|---|---|---|
| <50% | Normal velocity | n/a | n/a |
| 50-99% | Warning ticket; reliability work top of next sprint | EM | #eng-leads |
| 100%+ | FREEZE: only reliability + sec-critical changes merge | EM + PM | All-hands + status page |

## Exemption: "P0 customer-blocking" — must include named customer + revenue impact;
## requires CEO sign-off; logged in INCIDENT_LOG.md.
## Lifted when: budget recovers to 50%+ remaining, OR window rolls over.
```

```yaml
# prometheus/rules/error_budget.yml — exposes burn rate as a metric usable in alerts
- record: slo:checkout:budget_remaining
  expr: |
    1 - (
      (1 - sli:checkout:availability:ratio_28d)
      / (1 - 0.995)
    )
- alert: ErrorBudgetWarning
  expr: slo:checkout:budget_remaining < 0.5
  for: 1h
  labels: { severity: ticket }
  annotations:
    summary: "Checkout error budget at {{ $value | humanizePercentage }}"
    runbook_url: "https://runbooks.example.com/error-budget-warning"
```

**4. Failure modes of the minimum implementation:**
Policy on paper without enforcement is theatre — pair with a status-page badge or Slack pin showing current budget so the conversation is unavoidable. "Reliability work" undefined gives product a loophole ("our feature work IS reliability"); maintain a separate reliability-backlog and the freeze must drain *that* backlog. CEO-override exemption normalizes to "every quarter is an exemption" — track exemption frequency and review at quarterly business review.

**5. Validation method:**
Confirm both signatures present on `docs/error-budget-policy.md`. Run a tabletop exercise: simulate a 100% burn scenario and ask "who calls freeze, when does it lift, what gets through" — answers must come from the document, not improv. Verify alerting rule fires: artificially set budget to 0.4 in a staging Prometheus, confirm `ErrorBudgetWarning` lands in the configured channel.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs treat policy/process artifacts as "human paperwork, not code", so they generate the alerting rule without the surrounding policy document, owner sign-off, or freeze workflow. The result is an alert that fires for months while engineers click "acknowledge" because no agreed action follows.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Workbook Ch. 4 ("SLO Engineering Case Studies", error budget policy) — Tier 1
- Site Reliability Engineering Book Ch. 3 ("Embracing Risk") — Tier 1
- Google SRE Workbook: "Implementing SLOs" — <https://sre.google/workbook/implementing-slos/> — Tier 1

**8. Cross-references:**

- See also: Item 2 (target), Item 4 (burn-rate alert), devops.md (deploy freeze enforcement at CI level).
- Required for: Item 4 (alerts route to the freeze workflow this policy defines).

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 week to draft and circulate. 1-3 months to embed culturally — the first time the policy triggers a freeze on a launch-week feature is the real test, and the political fallout decides whether the policy survives.

<!-- ITEM-3 COMPLETE -->

### Item 4 — Multi-window multi-burn-rate alerts on every SLO

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Per SLO, configure two alert pairs: (a) **fast burn** — `burn_rate × short_window > X` AND `burn_rate × long_window > X` — pages on-call when 5% of monthly budget is consumed in 1h (typical: 14.4× burn rate over 1h AND over 5m); (b) **slow burn** — opens a ticket when 10% of monthly budget consumed in 6h (typical: 6× burn rate over 6h AND over 30m). Both windows required to suppress single-window flap. Single-threshold "5 minutes over 99%" alerts are forbidden — they false-page on transient blips and miss slow degradations.

**2. Why mandatory (failure mode):**
SRE Workbook Ch. 5 derives the multi-window multi-burn-rate scheme as the optimal trade-off between detection time, false-positive rate, and reset time. Single-window threshold alerts have one of: (a) too short → false-pages; (b) too long → real outages detected after damage; (c) symmetric → both. Without burn-rate alerts an SLO is decoration. The 14.4 / 6 numbers are derived: at 14.4× normal-burn over 1 hour, you've consumed 1h × 14.4 / (28d × 24h) ≈ 2.1% of budget, the threshold at which a P0 page is justified.

**3. Minimum implementation:**

```yaml
# prometheus/rules/slo_alerts.yml
groups:
- name: slo-burn-rate
  rules:
  # Fast burn: 14.4x rate sustained over 1h AND 5m window — pages on-call
  - alert: CheckoutAvailabilityFastBurn
    expr: |
      (
        (1 - sli:checkout:availability:ratio_1h) > (14.4 * (1 - 0.995))
      ) and (
        (1 - sli:checkout:availability:ratio_5m) > (14.4 * (1 - 0.995))
      )
    for: 2m
    labels: { severity: page, slo: checkout-availability }
    annotations:
      summary: "Checkout availability burning budget at 14.4x"
      description: "{{ $value | humanizePercentage }} error rate; budget exhausts in <2h"
      runbook_url: "https://runbooks.example.com/checkout-availability"

  # Slow burn: 6x rate over 6h AND 30m — opens ticket
  - alert: CheckoutAvailabilitySlowBurn
    expr: |
      (
        (1 - sli:checkout:availability:ratio_6h) > (6 * (1 - 0.995))
      ) and (
        (1 - sli:checkout:availability:ratio_30m) > (6 * (1 - 0.995))
      )
    for: 15m
    labels: { severity: ticket, slo: checkout-availability }
    annotations:
      runbook_url: "https://runbooks.example.com/checkout-availability"
```

**4. Failure modes of the minimum implementation:**
Recording-rule windows (`ratio_1h`, `ratio_5m` etc.) must exist for every SLI in Item 1 — missing one silently disables the alert. Hard-coded `0.995` in the expression duplicates the SLO target — if the SLO is raised, both the SLO config and the alert rule must change in lockstep; codify via a Sloth/OpenSLO generator that emits both. At very low traffic (<1 req/s) the ratio is dominated by single failures and false-pages; gate alert on `rate(http_requests_total[5m]) > 0.1`.

**5. Validation method:**
Inject 100% errors for 5 minutes against checkout in staging — fast-burn alert must fire within 7 minutes of injection. Inject 6× normal error rate for 35 minutes — slow-burn alert must fire as a ticket. `promtool check rules prometheus/rules/slo_alerts.yml` must pass. Verify Alertmanager routing: `severity: page` reaches the on-call channel; `severity: ticket` reaches the team backlog.

**6. Why AI tools systematically miss this:**
Training-data underrepresentation: multi-window multi-burn-rate alerting was published in the 2018 SRE Workbook (Ch. 5) but is rare in pre-2020 tutorials, which dominate training data. Asked for a "Prometheus alert on error rate", LLMs reach for `rate(http_5xx[5m]) > 0.01`, the single-threshold pattern that Workbook Ch. 5 explicitly refutes. The math derivation (14.4, 6) is also rarely shown, so even when an LLM produces a multi-window alert, the constants are picked from a single example post and don't match the SLO target.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Workbook Ch. 5 ("Alerting on SLOs") — Tier 1
- Google SRE Workbook: "Alerting on SLOs" — <https://sre.google/workbook/alerting-on-slos/> — Tier 1
- Prometheus Documentation: "Alerting Rules" — <https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/> — Tier 1

**8. Cross-references:**

- See also: Item 1 (SLIs), Item 3 (freeze policy consuming these alerts), Item 17 (symptom-based principle), Item 18 (runbook_url).
- Required for: Item 19 (severity tiers), Item 29 (SLO dashboard panels).

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-3 days per SLO using a generator (Sloth, slo-generator). Weeks if alerts must be manually deduped against existing single-threshold rules — disabling the old rules without bridging coverage produces a silent gap; runbook for the migration is mandatory.

<!-- ITEM-4 COMPLETE -->

### Item 5 — SLO catalog with named owners and quarterly review cadence

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
A single repo file `docs/slo-catalog.md` (or `slos/README.md`) lists every SLO with: name, owner team, business rationale (one sentence), current 28d compliance, target, last reviewed date, retire-when condition. Each SLO has a CODEOWNERS entry. Quarterly review meeting reviews every SLO: was the target right, did the freeze policy fire, was the freeze respected, retire SLOs whose CUJ no longer exists. Output of review committed to the catalog.

**2. Why mandatory (failure mode):**
SRE Workbook Ch. 2 documents that orphan SLOs go stale within 6 months — targets become irrelevant when the underlying CUJ changes (UI rewrite, new payment provider) and nobody updates them. The result is alerts firing against a target that no longer represents user experience, which trains the team to ignore them. Without named ownership, the question "should we still have this SLO?" has no answer. The catalog is the audit trail that lets a new on-call engineer answer "what is this alert about" in <60 seconds.

**3. Minimum implementation:**

```markdown
# docs/slo-catalog.md
| SLO | Owner | Target | Current 28d | Last Review | Retire When |
|---|---|---|---|---|---|
| checkout-availability | @payments-team | 99.5% | 99.62% | 2026-04-15 | Checkout deprecated |
| checkout-latency-p95-1s | @payments-team | 99% | 98.74% (⚠ at risk) | 2026-04-15 | Checkout deprecated |
| signup-availability | @growth-team | 99.0% | 99.81% | 2026-04-15 | Signup unified with login |
| login-availability | @platform-team | 99.9% | 99.94% | 2026-04-15 | n/a |

## Review cadence
- Quarterly all-SLO review: first Tuesday of each quarter, 1h
- Outputs: target adjustments (PR), new SLOs proposed, SLOs retired

## Adding a new SLO
1. PR adds entry to this catalog AND `slos/<name>.yaml` (Item 2)
2. CODEOWNERS for `slos/<name>.yaml` set to owning team
3. Recording rules (Item 1) AND alerts (Item 4) ship in same PR
```

```text
# .github/CODEOWNERS — paths that must have an owner reviewer
slos/checkout-*.yaml @org/payments-team
slos/signup-*.yaml @org/growth-team
slos/*.yaml @org/sre-team   # fallback owner for review
```

**4. Failure modes of the minimum implementation:**
"Current 28d" column drifts if it's manually maintained — replace with a CI job that queries Prometheus weekly and PRs the update. Quarterly cadence is too slow if product cycle is monthly — match cadence to product cycle. CODEOWNERS team must have ≥2 active members; single-owner SLOs go silent on PTO.

**5. Validation method:**
`ls slos/*.yaml | wc -l` must equal row count of catalog (every YAML has a row, every row has a YAML). For each file, verify `git log --since='6 months' slos/<file>` shows at least one commit (review or update). Tabletop: pick a random SLO, ask the named owner what the target is and why — they must know without looking.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs generate the alert YAML when asked but treat the catalog/ownership/review as "human governance, out of scope". The catalog is also the kind of cross-cutting artifact that doesn't show up in any one tutorial — it's emergent from running multiple SLOs over time, so it's underrepresented in training data.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Workbook Ch. 2 ("Implementing SLOs") — Tier 1
- Site Reliability Engineering Book Ch. 4 ("Service Level Objectives") — Tier 1
- Google SRE Workbook: "SLO Engineering Case Studies" — <https://sre.google/workbook/slo-engineering-case-studies/> — Tier 1

**8. Cross-references:**

- See also: Items 1, 2, 3, 4 (the catalog indexes them), devops.md Item 1 (CODEOWNERS).
- Required for: Item 19 (severity tiers reference SLO names from this catalog).

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-3 days to compile the initial catalog. Each subsequent quarterly review: 1-2h prep + 1h meeting per ~10 SLOs.

<!-- ITEM-5 COMPLETE -->

### Item 6 — Structured single-line JSON logs only (no `console.log` strings)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
All logs emit single-line JSON via a structured logger (pino, winston, bunyan; pino is the Node default by performance). Baseline fields on every line: `timestamp` (ISO-8601 with timezone, default UTC), `level` (numeric or string), `service`, `version` (git SHA or semver), `env`, `message`, plus contextual fields (route, user-id, tenant-id, trace-id — see Items 8, 9). Forbidden in production code: `console.log`, `console.error`, multi-line stack traces emitted as raw text, string interpolation of structured data into the message body (`log.info(\`user ${id} did ${thing}\`)` — fields collapse into the message and become unqueryable). Lint rule blocks `console.*` in committed source.

**2. Why mandatory (failure mode):**
SRE Book Ch. 16 ("Tracking Outages") documents that unstructured logs at production volume require regex parsing in the query path, which is 10-100× more expensive than indexed JSON-field queries; the cost differential drives teams to "we'll keep 1 day of logs" decisions that then bite during multi-day incident reconstruction. AWS Builders Library "Instrumenting distributed systems for operational visibility" specifies single-line JSON as the operational standard precisely because grep on multi-line records loses field semantics across line boundaries. A common AI-coded failure mode: the first incident reveals that `console.log` strings are the only signal, the team spends 6 hours grep-ing during the outage, and then commits to "we'll fix logs after this" — the same promise as the previous incident.

**3. Minimum implementation:**

```typescript
// src/observability/logger.ts — Stack: pino
import pino from 'pino';

export const logger = pino({
  level: process.env.LOG_LEVEL ?? 'info',
  base: {
    service: 'api',
    version: process.env.GIT_SHA ?? 'dev',
    env: process.env.NODE_ENV ?? 'dev',
  },
  formatters: {
    level: (label) => ({ level: label }),  // emit "level":"info" not "level":30
  },
  timestamp: pino.stdTimeFunctions.isoTime,
  redact: {
    paths: ['req.headers.authorization', 'req.headers.cookie', '*.password', '*.email'],
    censor: '[REDACTED]',
  },
});

// usage — fields go in the object, message stays static
logger.info({ userId, tenantId, route: '/checkout' }, 'checkout requested');
logger.error({ err, orderId }, 'checkout failed');  // pino auto-serializes Error to {type, message, stack}
```

```javascript
// .eslintrc.cjs — block console.* in committed code
module.exports = {
  rules: {
    'no-console': ['error', { allow: [] }],   // allow nothing
  },
  overrides: [
    { files: ['scripts/**', '*.config.*'], rules: { 'no-console': 'off' } },
  ],
};
```

**4. Failure modes of the minimum implementation:**
Pino at >50k log-lines/s saturates the JSON-serializer thread on a single-core VM; switch to `pino.transport({ target: 'pino/file', options: { destination: 1, sync: false } })` and pipe to a sidecar collector. Static `message` discipline degrades over time as engineers paste in `${dynamic}` strings — a CI lint check that scans for template-literal arguments to `logger.*` catches it. JSON-formatted logs fail human-readability in `tail -f` during local dev — pair with `pino-pretty` only outside of production (`NODE_ENV !== 'production'`).

**5. Validation method:**
`docker logs <container> --tail 100 | jq -r '.message' >/dev/null` must succeed without parse errors on every line (any non-JSON line breaks the pipeline). `git grep -nE 'console\\.(log|error|warn|info)' src/` must return zero results. Negative test: temporarily add a `console.log("test")` in a feature branch — CI must reject the PR.

**6. Why AI tools systematically miss this:**
Tutorial-era preference: the overwhelming majority of Node tutorials in training data use `console.log` as the sole logging mechanism — it's the path-of-least-resistance default for "show me a running server in 20 lines". LLMs generate `console.log("user ${id} logged in")` instinctively because that's what 90% of their training examples do. The transition to structured logging is a project-level decision LLMs don't make unless explicitly instructed.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Engineering Book Ch. 16 ("Tracking Outages") — Tier 1
- AWS Builders Library: "Instrumenting distributed systems for operational visibility" — <https://aws.amazon.com/builders-library/instrumenting-distributed-systems-for-operational-visibility/> — Tier 1
- NIST SP 800-92 ("Guide to Computer Security Log Management") §3 — <https://csrc.nist.gov/pubs/sp/800/92/final> — Tier 1

**8. Cross-references:**

- See also: backend.md (request/response logging middleware), Item 7 (level discipline), Item 8 (trace-id), Item 9 (PII redaction), security.md (auth event logging).
- Required for: Items 7, 8, 9 (all assume the structured logger exists).

**9. Estimated time to retrofit (if added later instead of Day 1):**
3-7 days for a small Node service: replace `console.*`, install logger, add lint, fix CI. 2-4 weeks for a multi-service codebase with 1000+ `console.log` sites and downstream parsers tuned to the old format.

<!-- ITEM-6 COMPLETE -->

### Item 7 — Log-level policy with disciplined semantics

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Document level semantics in `docs/logging.md` and enforce via lint:

- **TRACE** — per-call instrumentation, dev-only, never enabled in prod.
- **DEBUG** — code path debugging, off in prod by default; can be toggled per-tenant for incident triage via feature flag.
- **INFO** — durable state changes (deploy started, user signed up, payment captured); the audit trail.
- **WARN** — recovered errors (retried HTTP call, fallback path taken); not user-impacting yet.
- **ERROR** — handled exception that affected a request (5xx returned, transaction rolled back); on-call may investigate but not paged automatically.
- **FATAL** — process is exiting; downstream alerting rule (process restart count) catches this, the log is for forensics.
Production default: INFO. Logs are diagnostic, not the primary alert source — alerts come from metrics (Items 10-14). Per-module log-level overrides are configurable at runtime via env or signal.

**2. Why mandatory (failure mode):**
Without a written policy, `ERROR` becomes the default level for any caught exception (including ones the code recovered from), which floods log-based alerting with noise and trains the team to ignore real errors. Conversely, `INFO` becomes the dumping ground for `DEBUG`-level chatter, blowing up storage cost (cross-ref Item 34). NIST SP 800-92 §4 specifies that log records must be classifiable by severity to enable retention/access tiering — without a policy, the classification is per-developer and inconsistent within hours of a new hire.

**3. Minimum implementation:**

```typescript
// docs/logging.md is the authoritative document; lint enforces a subset:
// .eslintrc.cjs — custom rule that flags 'logger.error' on a known recoverable path
{
  rules: {
    // catch logger.error called from inside a try/catch that returns a fallback
    'no-restricted-syntax': ['error', {
      selector: "TryStatement > BlockStatement CallExpression[callee.object.name='logger'][callee.property.name='error']",
      message: 'Caught error that recovers should log at WARN, not ERROR. ERROR = request impacted.',
    }],
  },
}
```

```typescript
// src/observability/logger.ts — runtime level override per module
import pino from 'pino';
const baseLogger = pino({ level: process.env.LOG_LEVEL ?? 'info' });

export function loggerFor(module: string) {
  return baseLogger.child({ module }, {
    level: process.env[`LOG_LEVEL_${module.toUpperCase()}`] ?? baseLogger.level,
  });
}

// SIGUSR2 toggles DEBUG globally for live triage; reverts after 10 min
process.on('SIGUSR2', () => {
  baseLogger.level = baseLogger.level === 'debug' ? 'info' : 'debug';
  setTimeout(() => { baseLogger.level = 'info'; }, 10 * 60_000);
});
```

**4. Failure modes of the minimum implementation:**
Lint rule above is heuristic — it catches the common case but a developer who returns from a different scope can bypass it; supplement with quarterly review of top-N error log emitters. SIGUSR2 toggle on a single instance leaves you debugging via signal across an autoscaling group; replace with a feature flag (Item under devops.md). Per-module env-var overrides require redeploy; cache the runtime config to allow flag-driven changes without restart.

**5. Validation method:**
Search top-100 ERROR-level log emitters in the last 30 days; confirm each one corresponds to a request that failed with a 5xx (cross-reference with `http_requests_total{status_class="5xx"}` from Item 10). Mismatches indicate misclassified errors. `LOG_LEVEL=debug npm test` runs the test suite and confirms DEBUG logs appear; `LOG_LEVEL=info npm test` confirms they don't.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: LLMs generate `try { ... } catch (err) { logger.error(err); throw err; }` as a copy-paste idiom because it appears in tens of thousands of tutorial repos. The taxonomy of "is this WARN (recovered) or ERROR (request impacted)" requires per-call analysis the model doesn't perform unless explicitly directed. The result is an `error_count` metric where 90% of "errors" are recovered retries — every alert based on it is noise.

**7. Sources (≥2 Tier-1 primary):**

- NIST SP 800-92 ("Guide to Computer Security Log Management") §4 — <https://csrc.nist.gov/pubs/sp/800/92/final> — Tier 1
- Site Reliability Engineering Book Ch. 16 ("Tracking Outages") — Tier 1
- AWS Builders Library: "Instrumenting distributed systems for operational visibility" — <https://aws.amazon.com/builders-library/instrumenting-distributed-systems-for-operational-visibility/> — Tier 1

**8. Cross-references:**

- See also: Item 6 (structured logger), Item 14 (logs vs metrics for alerts), Item 34 (retention).
- Required for: Item 21 (no-action no-alert; metric-driven, not log-driven).

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 days to write the policy. 1-3 weeks to reclassify existing log statements in a codebase with 500+ log sites.

<!-- ITEM-7 COMPLETE -->

### Item 8 — Trace-ID and span-ID injected into every log line

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
HTTP middleware extracts (or generates) the trace context from incoming `traceparent` (W3C Trace Context), creates a request-scoped span, and binds the trace-id + span-id to a logger child instance for the request lifetime. Every log line emitted during the request handler includes `trace_id` and `span_id` fields. Async work (queue jobs, scheduled tasks) restores the parent trace context from the message envelope before logging. Forbidden: emitting logs from a request handler that lack trace-id (e.g., logging from a global event emitter that doesn't carry context).

**2. Why mandatory (failure mode):**
Without trace-id correlation, debugging a multi-service incident requires reconstructing the call graph from timestamps, which is unreliable across clock-skewed nodes and impossible across asynchronous boundaries. AWS Builders Library "Instrumenting distributed systems" attributes a 5-10× MTTR reduction to mandatory request-id propagation; their internal `X-Amzn-Trace-Id` predates W3C Trace Context for this reason. The W3C Trace Context (recommendation since 2020) is the cross-language, cross-vendor standard — sticking to it means logs from a Node service and a Python worker correlate without custom glue.

**3. Minimum implementation:**

```typescript
// src/observability/tracing.ts — initialize OTel BEFORE other imports
import { NodeSDK } from '@opentelemetry/sdk-node';
import { getNodeAutoInstrumentations } from '@opentelemetry/auto-instrumentations-node';
import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-http';

new NodeSDK({
  traceExporter: new OTLPTraceExporter({ url: process.env.OTEL_EXPORTER_OTLP_ENDPOINT }),
  instrumentations: [getNodeAutoInstrumentations()],
}).start();
```

```typescript
// src/observability/logger.ts — bind trace context to every log line
import { context, trace } from '@opentelemetry/api';
import pino from 'pino';

export const logger = pino({
  level: process.env.LOG_LEVEL ?? 'info',
  mixin() {
    const span = trace.getSpan(context.active());
    if (!span) return {};
    const sc = span.spanContext();
    return { trace_id: sc.traceId, span_id: sc.spanId };
  },
});
```

```typescript
// src/middleware/request-context.ts — works for HTTP and queue consumers alike
import { context, trace } from '@opentelemetry/api';
const tracer = trace.getTracer('api');

export function tracedHandler(name: string, handler: Function) {
  return (...args: any[]) =>
    tracer.startActiveSpan(name, async (span) => {
      try { return await handler(...args); }
      catch (err) { span.recordException(err); throw err; }
      finally { span.end(); }
    });
}
```

**4. Failure modes of the minimum implementation:**
Auto-instrumentations cover http/express/pg/redis but NOT custom in-memory event emitters or worker_threads — manually wrap with `tracedHandler`. Queue consumers (Item 16) must restore context from the message header before invoking the logger; `mixin()` returns empty `{}` when run outside a span which produces logs without trace-id silently. Sampling at the OTel exporter (Item 36) means the span exists in-process but no trace exists at the backend for sampled-out requests — the trace_id in the log still works as a correlation key across services even if the trace itself isn't queryable.

**5. Validation method:**
`docker logs <api> --tail 100 | jq -r '.trace_id' | grep -v '^null$' | wc -l` must equal log-line count for any 1-min window of live traffic. Cross-service test: trigger a request that calls service B from service A; both services' logs for that request must share the same `trace_id`. Negative test: log from a global setInterval — expect `trace_id` absent (acceptable for non-request logs) but never a request-scoped log without it.

**6. Why AI tools systematically miss this:**
Context-loss: LLMs add the OTel SDK initialization and the logger initialization in separate turns, but don't wire the logger's `mixin` to read the active span — the two systems exist side by side without integration. The user gets logs and traces but no correlation, and the failure is invisible until the first cross-service incident.

**7. Sources (≥2 Tier-1 primary):**

- W3C Trace Context Recommendation — <https://www.w3.org/TR/trace-context/> — Tier 1
- AWS Builders Library: "Instrumenting distributed systems for operational visibility" — <https://aws.amazon.com/builders-library/instrumenting-distributed-systems-for-operational-visibility/> — Tier 1
- OpenTelemetry Specification — <https://opentelemetry.io/docs/specs/otel/> — Tier 1
- Site Reliability Engineering Book Ch. 16 ("Tracking Outages") — Tier 1

**8. Cross-references:**

- See also: Item 6 (structured logger), Item 15 (OTel SDK), Item 16 (queue propagation).
- Required for: Item 33 (Sentry consumes trace-id for cross-event correlation).

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-4 days for a Node monolith. 2-6 weeks for a polyglot fleet — every language needs its OTel SDK wired AND its logging library taught to emit the trace fields; queue producers/consumers across languages must agree on the message-envelope schema (Item 16).

<!-- ITEM-8 COMPLETE -->

### Item 9 — Tenant-ID + user-ID in business logs with codified PII redaction

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
For every log line emitted inside a request handler in a multi-tenant product, the request middleware injects `tenant_id` and `user_id` (UUIDs, never emails or human-readable names) from the authenticated session/JWT. PII fields are redacted at the logger boundary using a deny-list AND an allow-list discipline: deny-list covers `email`, `phone`, `name`, `address`, `card_number`, `cvv`, `ssn`, `dob`, `ip` (or `ip` is hashed with a per-day salt); allow-list reserved for explicitly safe fields (UUIDs, route templates, status codes). When a new field is added to a log call, CI lints it against the allow-list; new fields default to redacted until reviewed.

**2. Why mandatory (failure mode):**
GDPR Art. 5(1)(c) (data minimization) and Art. 17 (right to erasure) impose that personal data in logs be (a) the minimum needed for the operational purpose, and (b) deletable on subject request. An email in a log line creates an erasure obligation across every backup and cold-storage tier; a UUID does not. OWASP ASVS V8 ("Logging and Error Handling") explicitly forbids logging credentials, session tokens, and PII without redaction. The 2018 Twitter incident (passwords logged in plaintext to internal logs, disclosed publicly) illustrates the failure: well-meaning developers logged the request body during debugging, the log retention policy kept the data 30 days, and the breach was the disclosure obligation, not the log itself.

**3. Minimum implementation:**

```typescript
// src/middleware/log-context.ts
import { logger } from '../observability/logger.js';
export function logContext(req, res, next) {
  req.log = logger.child({
    tenant_id: req.auth?.tenantId ?? 'anonymous',
    user_id: req.auth?.userId ?? 'anonymous',
    route: req.route?.path ?? 'unmatched',
  });
  next();
}
```

```typescript
// src/observability/logger.ts — pino redact config
import pino from 'pino';
import crypto from 'node:crypto';

const HASH_SALT = process.env.LOG_HASH_SALT_DAILY!;  // rotated daily
const hashIp = (ip: string) =>
  crypto.createHmac('sha256', HASH_SALT).update(ip).digest('hex').slice(0, 16);

export const logger = pino({
  redact: {
    paths: [
      '*.password', '*.token', '*.secret', '*.authorization',
      '*.email', '*.phone', '*.name', '*.address',
      '*.card_number', '*.cvv', '*.ssn', '*.dob',
      'req.headers.authorization', 'req.headers.cookie',
      'req.body.password', 'req.body.token',
    ],
    censor: '[REDACTED]',
  },
  serializers: {
    req: (req) => ({
      method: req.method,
      route: req.route?.path,
      ip_hash: req.ip ? hashIp(req.ip) : undefined,
    }),
  },
});
```

```typescript
// scripts/lint-log-fields.ts — CI: every logger.info({...}, ...) field must be in allow-list
const ALLOWED = new Set(['tenant_id','user_id','route','method','status','duration_ms','order_id','trace_id','span_id','module']);
// AST-walk src/, find all logger.* calls, collect object keys, fail on any not in ALLOWED
```

**4. Failure modes of the minimum implementation:**
Pino redact paths are static — a nested `req.body.user.email` may bypass `*.email` depending on glob support; verify with explicit nested patterns. Hash-with-daily-salt for IPs prevents long-term correlation but not same-day correlation, which is usually acceptable for incident triage; for stricter regimes use per-tenant salts. Allow-list lint catches new fields but not value content (a developer who logs `note: req.body.note` where `note` happens to contain an email body is still leaking) — pair with sampled output review.

**5. Validation method:**
`grep -nE '(email|phone|password|cvv)' /var/log/app/*.log | head` must return only `[REDACTED]` lines. Inject a synthetic `email: 'test@x.com'` field in a staging log call; confirm output shows `[REDACTED]`. GDPR-style erasure test: given a `user_id`, `jq 'select(.user_id == "<uuid>")' < log.jsonl` finds the matching lines for deletion (UUID is the deletion key, not email). Confirm `LOG_HASH_SALT_DAILY` rotates via cron and old logs cannot be re-correlated to the same IP after rotation.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs generate `logger.info({ email, password })` because logging the entire request body is a common debugging idiom in tutorials. Redaction is project-policy that doesn't appear in single-file examples. The compliance link (GDPR Art. 17, Art. 5(1)(c)) is also rarely cited in observability tutorials, so the model doesn't surface the consequence even when prompted about logging PII.

**7. Sources (≥2 Tier-1 primary):**

- OWASP Application Security Verification Standard 4.0 §V8 ("Logging and Error Handling") — <https://owasp.org/www-project-application-security-verification-standard/> — Tier 1
- NIST SP 800-92 ("Guide to Computer Security Log Management") §4-§5 — <https://csrc.nist.gov/pubs/sp/800/92/final> — Tier 1
- GDPR Article 5(1)(c) and Article 17 — <https://gdpr-info.eu/art-5-gdpr/> — Tier 1

**8. Cross-references:**

- See also: security.md (auth event log content), Item 34 (retention enforces erasure window), backend.md (request-body validation that gates what reaches the log).
- Required for: Item 34 (retention policy depends on PII classification).

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 week for a small service. Multiple weeks if existing log stores already contain PII — backfill cleanup requires re-processing cold storage, a process that is itself error-prone (you can leak by mishandling the cleanup job's logs); plan for legal review.

<!-- ITEM-9 COMPLETE -->

### Item 10 — RED metrics (Rate, Errors, Duration) for every service

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every service exposes a `/metrics` Prometheus endpoint with at minimum: (a) **Rate** — `http_requests_total{route, method, status_class, journey}` counter; (b) **Errors** — derivable from the same counter filtered to `status_class="5xx"` plus a `business_errors_total{type, journey}` counter for non-HTTP-error business failures (declined payments, validation failures the user cares about); (c) **Duration** — `http_request_duration_seconds` histogram with explicit buckets (Item 12). Auto-emitted by HTTP middleware so route handlers don't have to remember. RED is the SLI substrate from Item 1 and the input to the four-golden-signals dashboard from Item 28.

**2. Why mandatory (failure mode):**
SRE Book Ch. 6 ("Monitoring Distributed Systems") names the four golden signals — Latency, Traffic, Errors, Saturation. RED is L+T+E for serving services; Saturation comes from USE (Item 11) for resources. Without RED metrics, the SLOs in Items 1-2 cannot be computed, and the burn-rate alerts in Item 4 have no input. RED is the lowest common denominator that lets every service answer the on-call question "is it the user-facing request or the underlying resource?". A service that exposes only logs and no metrics will burn an entire incident on log-grepping just to get the error rate.

**3. Minimum implementation:**

```typescript
// src/observability/metrics.ts — Stack: prom-client
import client from 'prom-client';
client.collectDefaultMetrics({ prefix: 'nodejs_' });   // process metrics

export const httpRequestsTotal = new client.Counter({
  name: 'http_requests_total',
  help: 'HTTP requests by route, method, status class, journey',
  labelNames: ['route','method','status_class','journey'] as const,
});
export const httpRequestDuration = new client.Histogram({
  name: 'http_request_duration_seconds',
  help: 'Request duration seconds',
  labelNames: ['route','method','journey'] as const,
  buckets: [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10],
});
export const businessErrorsTotal = new client.Counter({
  name: 'business_errors_total',
  help: 'Business-level errors not reflected in HTTP status',
  labelNames: ['type','journey'] as const,
});

// src/middleware/metrics.ts
export function metricsMiddleware(req, res, next) {
  const start = process.hrtime.bigint();
  res.on('finish', () => {
    const seconds = Number(process.hrtime.bigint() - start) / 1e9;
    const labels = {
      route: req.route?.path ?? 'unmatched',
      method: req.method,
      status_class: `${Math.floor(res.statusCode / 100)}xx`,
      journey: req.cuj ?? 'other',
    };
    httpRequestsTotal.inc(labels);
    httpRequestDuration.observe(
      { route: labels.route, method: labels.method, journey: labels.journey },
      seconds,
    );
  });
  next();
}

// src/server.ts
app.get('/metrics', async (_req, res) => {
  res.set('Content-Type', client.register.contentType);
  res.end(await client.register.metrics());
});
```

```yaml
# k8s/podmonitor.yml — Prometheus Operator
apiVersion: monitoring.coreos.com/v1
kind: PodMonitor
metadata: { name: api }
spec:
  selector: { matchLabels: { app: api } }
  podMetricsEndpoints:
    - port: http
      path: /metrics
      interval: 15s
```

**4. Failure modes of the minimum implementation:**
`route: req.route?.path ?? 'unmatched'` collapses every 404 into a single label value, but if a malicious client probes random URLs it inflates `unmatched` traffic and skews error rate; ensure 404s are excluded from SLO denominators (Item 1 already filters `status_class!="4xx"` for valid_events). `business_errors_total` requires explicit emission from handler code — the middleware can't infer it; document a checklist per CUJ. Histogram bucket choice is critical (Item 12) — a poor choice produces SLI-incompatible metrics.

**5. Validation method:**
`curl http://localhost:3000/metrics | grep -E '^http_requests_total|^http_request_duration_seconds'` must show entries with the four labels. Generate 100 requests, then `curl /metrics | grep http_requests_total | awk '{s+=$NF} END {print s}'` must equal 100 (allowing for race with the in-flight scrape). Prometheus target: `up{job="api"} == 1` confirms scrape is healthy.

**6. Why AI tools systematically miss this:**
Stack-default mismatch: LLMs writing Node servers default to "logging tells you what happened" rather than the metrics-first model — Rails and Django ecosystems have stronger tutorial coverage of full metric pipelines, while Node tutorials more often stop at logging. Asked for "monitoring for an Express app", LLMs reach for `express-status-monitor` (a UI dashboard with no Prometheus exposition) instead of `prom-client`. The result is an `/admin/status` HTML page nobody can scrape.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Engineering Book Ch. 6 ("Monitoring Distributed Systems") — Tier 1
- Prometheus Documentation: "Instrumentation" — <https://prometheus.io/docs/practices/instrumentation/> — Tier 1
- AWS Builders Library: "Instrumenting distributed systems for operational visibility" — <https://aws.amazon.com/builders-library/instrumenting-distributed-systems-for-operational-visibility/> — Tier 1
- CNCF Prometheus Documentation: "Naming" — <https://prometheus.io/docs/practices/naming/> — Tier 1

**8. Cross-references:**

- See also: Items 1, 11, 12, 13, 28; backend.md (route definitions feed `route` label).
- Required for: Items 1, 4, 17, 28, 29.

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-4 days for a small Express service. 1-2 weeks for a fleet — every service needs middleware wiring; some legacy framework choices (raw `http`, koa with a different middleware shape) need their own integration.

<!-- ITEM-10 COMPLETE -->

### Item 11 — USE metrics (Utilization, Saturation, Errors) for every resource

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
For every shared resource the service depends on (CPU, memory, disk, network bandwidth, database connection pool, queue depth, file descriptors, thread pool), expose three metrics: **Utilization** (% busy), **Saturation** (queued/waiting work, e.g., `pg_pool_waiting_clients`, `runqueue_length`), and **Errors** (resource-level errors: pool exhaustions, timeouts, OOMs). Host metrics from `node_exporter`; container metrics from cAdvisor; pool metrics from the driver (`pg-pool` events, HikariCP metrics) wired into Prometheus. Saturation is the predictive signal — utilization can stay near 100% indefinitely if saturation is zero, but rising saturation predicts queueing-induced latency well before utilization peaks.

**2. Why mandatory (failure mode):**
SRE Book Ch. 6 ("Monitoring Distributed Systems") introduces saturation as one of the four golden signals; without it, you see the symptom (high latency, errors) but not the cause (resource queueing). The classic AI-coded failure: a Postgres-pool-exhausted incident where `http_request_duration` p99 spikes, every metric except pool saturation looks fine, and the on-call spends 40 minutes adding logging before realizing the pool was the bottleneck. AWS Builders Library "Avoiding insurmountable queue backlogs" makes the same point in the queue-depth context — saturation drives load-shedding decisions; absent saturation, load shedding fires too late.

**3. Minimum implementation:**

```typescript
// src/observability/pool-metrics.ts — Stack: pg-pool
import { Pool } from 'pg';
import client from 'prom-client';

const pool = new Pool({ /* ... */ });

new client.Gauge({
  name: 'pg_pool_total_clients',
  help: 'pg pool total clients',
  collect() { this.set(pool.totalCount); },
});
new client.Gauge({
  name: 'pg_pool_idle_clients',
  help: 'pg pool idle clients',
  collect() { this.set(pool.idleCount); },
});
new client.Gauge({
  name: 'pg_pool_waiting_clients',     // saturation signal
  help: 'pg pool clients waiting for a connection',
  collect() { this.set(pool.waitingCount); },
});
new client.Counter({
  name: 'pg_pool_checkout_errors_total',
  help: 'pg pool checkout failures (timeout, etc.)',
  labelNames: ['reason'] as const,
});
```

```yaml
# k8s/scrape.yml — node_exporter + cAdvisor for host/container USE metrics
apiVersion: v1
kind: ServiceMonitor
metadata: { name: node-exporter }
spec:
  endpoints: [{ port: metrics, interval: 30s }]
# Cluster scrapes node_exporter for cpu_seconds_total, memory_MemAvailable_bytes,
# disk_io_time_seconds_total, node_load1 (saturation proxy), filefd_allocated etc.
```

```yaml
# Recording rules: derive utilization/saturation from raw counters
- record: instance:cpu_utilization
  expr: 1 - rate(node_cpu_seconds_total{mode="idle"}[2m])
- record: instance:cpu_saturation_runqueue
  expr: node_load1 / count(node_cpu_seconds_total{mode="idle"}) by (instance)
```

**4. Failure modes of the minimum implementation:**
Pool gauges read at scrape time (15s interval) miss sub-15s spikes — supplement with `pg_pool_checkout_errors_total` counter that captures the spike even if not visible on the gauge. Container CPU "utilization" via cAdvisor measures CFS quota usage, not absolute usage — a pod throttled at 80% can be CPU-saturated; expose `container_cpu_cfs_throttled_seconds_total` as the saturation metric for k8s. Memory saturation: a process can be memory-pressured (high page faults, swap activity) before any limit is hit; track `node_vmstat_pgmajfault`.

**5. Validation method:**
Synthetic load: open 100 simultaneous DB connections against a pool sized for 20; `pg_pool_waiting_clients` must rise above zero within seconds, `pg_pool_checkout_errors_total{reason="timeout"}` must increment. `curl /metrics | grep -E 'pool_(total|idle|waiting)'` must show all three gauges. Cross-validate against `pg_stat_activity` (cross-ref database.md) — pool's view and DB's view must roughly agree.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs add request-side metrics (RED) when prompted "instrument my service" but rarely add resource-side (USE) metrics — those come from the operator perspective, which the model treats as out-of-scope. Connection-pool metrics specifically require knowing that pool libraries expose internals (`pool.waitingCount` for pg-pool) — this knowledge is buried in driver READMEs, not surfaced in tutorials. The result is that "monitoring is set up" but the first pool-exhaustion incident has zero direct signal.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Engineering Book Ch. 6 ("Monitoring Distributed Systems") — Tier 1
- AWS Builders Library: "Avoiding insurmountable queue backlogs in distributed systems" — <https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs-in-distributed-systems/> — Tier 1
- Prometheus node_exporter Documentation — <https://github.com/prometheus/node_exporter> — Tier 1
- DDIA Ch. 1 ("Reliable, Scalable, and Maintainable Applications") — Tier 1

**8. Cross-references:**

- See also: Item 10 (RED), Item 12 (histograms for queue-wait latency), database.md (pool sizing), devops.md Item 13 (resource limits).
- Required for: Item 17 (saturation as input to symptom-based alerts when user-facing).

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-3 days to wire pool metrics. 1-2 weeks for full host + container + pool coverage in a multi-service deployment.

<!-- ITEM-11 COMPLETE -->

### Item 12 — Histograms for latency, never averages

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Latency is exposed as a Prometheus `Histogram` (or `Summary` only when global aggregation isn't needed) with explicit buckets chosen from the CUJ's user-facing thresholds. Default buckets for an interactive HTTP API: `[0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10]` seconds. Quantiles (p50, p95, p99) are computed in the query layer with `histogram_quantile(0.99, sum by(le, route)(rate(http_request_duration_seconds_bucket[5m])))`. Forbidden: emitting `avg_response_time` or computing the average of pre-bucketed data; both lie about the tail.

**2. Why mandatory (failure mode):**
Gil Tene's "How NOT to measure latency" (cited in DDIA Ch. 1) demonstrates that the average of a fat-tailed latency distribution is consistently misleading — it can show 50ms while p99 is 5s. Users do not experience the average; they experience the tail every Nth request. SRE Book Ch. 6 mandates histograms because: (a) they are aggregable across instances (averages aren't), (b) they preserve the distribution at scrape time (summaries don't), (c) they enable `histogram_quantile` over arbitrary windows. The 2014 Twitter latency-incident family of postmortems repeatedly fingers averaged latency dashboards as the reason engineers didn't notice the tail until users complained.

**3. Minimum implementation:**

```typescript
// src/observability/metrics.ts — bucket choice matters
import client from 'prom-client';

export const httpRequestDuration = new client.Histogram({
  name: 'http_request_duration_seconds',
  help: 'HTTP request duration seconds',
  labelNames: ['route','method','journey'] as const,
  // Buckets cover the user-perceptible thresholds for this product.
  // Choose buckets denser around the SLO threshold (Item 2) — e.g., for 1s
  // SLO add 0.5/0.75/1.0/1.5/2.0 to discriminate the boundary.
  buckets: [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 0.75, 1, 1.5, 2.5, 5, 10],
});
```

```yaml
# Prometheus query examples
# p99 latency per route, last 5 min:
histogram_quantile(0.99,
  sum by(le, route) (rate(http_request_duration_seconds_bucket[5m]))
)

# % of requests under 1s (for an SLI ratio):
sum(rate(http_request_duration_seconds_bucket{le="1"}[5m]))
/
sum(rate(http_request_duration_seconds_count[5m]))
```

**4. Failure modes of the minimum implementation:**
Bucket choice is the trap — buckets too sparse around the SLO threshold give jumpy quantile values; buckets too dense explode storage. Validate by computing the same quantile from a sample of raw `duration_ms` values and comparing. Native histograms (Prometheus 2.40+) sidestep bucket choice but require client-library support and storage backend support — feasible from late 2024 onward. Cross-instance aggregation is only valid with histograms, not summaries — using `prom-client.Summary` instead of `Histogram` and then summing pre-aggregated quantiles produces statistically meaningless output.

**5. Validation method:**
Send 1000 requests with known artificial latency distribution (e.g., 990 at 50ms, 10 at 3s); confirm `histogram_quantile(0.99, ...)` is in the right bucket (between 1s and 2.5s with default buckets). `curl /metrics | grep http_request_duration_seconds_bucket | head` must show the explicit `le=` buckets. Negative test: a PR that introduces `avg(http_request_duration_seconds_sum / http_request_duration_seconds_count)` in a dashboard panel should be rejected at code review with a comment linking this item.

**6. Why AI tools systematically miss this:**
Tutorial-era preference: a huge fraction of monitoring blog posts in training data show "average response time" as the headline metric because it's the easy thing to compute. Even when LLMs use a histogram, default bucket choices come from the prom-client default `[0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10]` — fine for general use but not tuned for the product's SLO threshold. The skill of bucket-tuning is rare in tutorial form.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Engineering Book Ch. 6 ("Monitoring Distributed Systems") — Tier 1
- DDIA Ch. 1 ("Reliable, Scalable, and Maintainable Applications") — Tier 1
- Prometheus Documentation: "Histograms and summaries" — <https://prometheus.io/docs/practices/histograms/> — Tier 1

**8. Cross-references:**

- See also: Items 1, 10, 28; backend.md (where to instrument).
- Required for: Items 1, 4, 17, 28, 29.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 day to switch from Summary/avg to Histogram. 2-3 weeks to retune buckets across many services to match each CUJ's SLO threshold; old dashboards must be re-authored to use `histogram_quantile`.

<!-- ITEM-12 COMPLETE -->

### Item 13 — Cardinality budget per metric (no `user_id` as a label)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every metric has a documented cardinality budget — the maximum number of unique label-value combinations it may have. Default budget: ≤10k series per metric, ≤1M series per service. Forbidden labels on Prometheus metrics: `user_id`, `session_id`, `request_id`, `email`, `full_url` with query string, raw `error_message`. Acceptable: route templates (e.g., `/users/:id`), bounded enums (status class, method), tenant slug only when total tenants <1000. Cardinality budget is enforced via a Prometheus alert on `prometheus_tsdb_head_series` and via a CI lint that scans for known-bad label names.

**2. Why mandatory (failure mode):**
Prometheus stores each unique label combination as a separate time series; `user_id` as a label with 100k users × 5 routes × 4 methods = 2M series per metric, which OOMs Prometheus and makes Grafana queries time out. The Prometheus best-practices doc explicitly warns: "high cardinality is the most common reason a Prometheus server falls over." AWS-internal Cloudwatch metrics have cardinality limits because the same physics applies. Honeycomb's high-cardinality model exists to *intentionally* allow user_id as a dimension — but with a fundamentally different storage model and pricing; using Prometheus with Honeycomb-shaped labels is the worst of both worlds.

**3. Minimum implementation:**

```typescript
// src/observability/cardinality-lint.ts — CI script
import { Project } from 'ts-morph';
const FORBIDDEN = ['userId','user_id','sessionId','session_id','requestId','request_id','email','rawUrl','errorMessage'];
const project = new Project({ tsConfigFilePath: 'tsconfig.json' });
let violations = 0;
for (const sf of project.getSourceFiles('src/**/*.ts')) {
  sf.forEachDescendant((node) => {
    if (node.getKindName() !== 'CallExpression') return;
    const text = node.getText();
    if (!/\b(Counter|Gauge|Histogram|Summary)\b/.test(text)) return;
    for (const bad of FORBIDDEN) {
      if (text.includes(`'${bad}'`) || text.includes(`"${bad}"`)) {
        console.error(`${sf.getFilePath()}: forbidden label "${bad}"`);
        violations++;
      }
    }
  });
}
process.exit(violations ? 1 : 0);
```

```yaml
# prometheus/rules/cardinality.yml — alert when series count balloons
- alert: PrometheusCardinalityHigh
  expr: prometheus_tsdb_head_series > 1500000
  for: 10m
  labels: { severity: ticket }
  annotations:
    summary: "Prometheus head series at {{ $value }}"
    runbook_url: "https://runbooks.example.com/cardinality-explosion"

- alert: MetricCardinalityHigh
  expr: count by(__name__) ({__name__!=""}) > 10000
  for: 10m
  labels: { severity: ticket }
  annotations:
    description: "Metric {{ $labels.__name__ }} has {{ $value }} series"
    runbook_url: "https://runbooks.example.com/cardinality-explosion"
```

**4. Failure modes of the minimum implementation:**
AST lint catches literal label names but not dynamic `[fieldName]` constructions; supplement with a runtime check that compares observed cardinality at scrape time against a per-metric budget annotation. 10k threshold is a default — for genuinely high-traffic metrics you may need 50k; document the override per metric. Path templates require the framework to expose them (Express's `req.route?.path` works only for matched routes — unmatched routes go into a single `unmatched` bucket, which is the right behavior but limits forensic granularity for 404 patterns; use sampled access logs (Item 6) for that).

**5. Validation method:**
`promtool tsdb analyze /var/lib/prometheus | head -50` lists top metrics by cardinality — review weekly. Synthetic test: a feature branch that adds `userId` as a label must fail CI lint. After deploy, `count by(__name__) ({__name__=~"http_.*"})` for any HTTP metric must be <10k for a service with <100 routes.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs cheerfully suggest `metric.inc({ userId: req.user.id })` because the resulting query "errors per user" sounds useful — without considering that this is a non-recoverable Prometheus configuration error at scale. The cardinality-vs-utility trade-off is operator knowledge that only shows up in postmortems and best-practices docs, not in tutorials. The result is a metric that works fine in dev and OOMs the Prometheus pod 6 weeks into production.

**7. Sources (≥2 Tier-1 primary):**

- Prometheus Documentation: "Naming and labels" — <https://prometheus.io/docs/practices/naming/> — Tier 1
- Prometheus Documentation: "Instrumentation" (cardinality section) — <https://prometheus.io/docs/practices/instrumentation/> — Tier 1
- Site Reliability Engineering Book Ch. 6 ("Monitoring Distributed Systems") — Tier 1

**8. Cross-references:**

- See also: Items 10, 11; Item 9 (PII redaction overlaps with cardinality forbidden list).
- Required for: long-term Prometheus stability.

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-3 days to add CI lint and the cardinality alert. Days-to-weeks of cleanup if the live system already has a runaway label — once a high-cardinality metric exists, you can't easily delete the old series without a Prometheus restart and the historical query for those series breaks; consider a relabel_config drop and document the data loss.

<!-- ITEM-13 COMPLETE -->

### Item 14 — Business metrics emitted alongside technical metrics with anomaly detection

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Per CUJ, emit at least one business-level counter that reflects user-perceived success: `signups_total`, `payments_captured_total{currency}`, `messages_sent_total`, `tenant_active_events_total`. Independent of HTTP status — a 200 OK response that returned "card declined" is a business failure. Emit anomaly-detection alerts using `stddev_over_time` against a 7-day baseline (or a Prophet-style forecast for traffic with known weekly seasonality). Alert when the current rate is >3σ below the same-hour-last-week baseline for >15 minutes.

**2. Why mandatory (failure mode):**
SRE Book Ch. 6 makes the case that technical health metrics can stay green during a business outage: "the database returned 200 to the API, the API returned 200 to the client, and yet no payments processed for an hour because the Stripe webhook handler silently dropped events". Business metrics are the canary for these partial outages. Stripe Engineering's incident write-ups repeatedly cite business-metric anomaly alerts as the first signal in incidents where technical metrics never crossed thresholds. Without them, the first signal is a customer email — minutes-to-hours after impact began.

**3. Minimum implementation:**

```typescript
// src/observability/business-metrics.ts
import client from 'prom-client';

export const signupsTotal = new client.Counter({
  name: 'signups_total',
  help: 'Successful user signups',
  labelNames: ['method'] as const,   // bounded: email, oauth_google, oauth_github
});
export const paymentsCapturedTotal = new client.Counter({
  name: 'payments_captured_total',
  help: 'Successfully captured payments',
  labelNames: ['currency'] as const,  // bounded: USD, EUR, GBP, ...
});
export const paymentsFailedTotal = new client.Counter({
  name: 'payments_failed_total',
  help: 'Payment failures',
  labelNames: ['reason'] as const,    // bounded enum
});

// emit in the handler that completes the business action:
async function captureCharge(orderId: string, currency: string) {
  try {
    await stripe.charges.create({...});
    paymentsCapturedTotal.inc({ currency });
  } catch (err) {
    paymentsFailedTotal.inc({ reason: classifyStripeError(err) });
    throw err;
  }
}
```

```yaml
# prometheus/rules/business-anomaly.yml — anomaly vs same-hour-last-week
- record: business:signups:rate_5m
  expr: rate(signups_total[5m])
- record: business:signups:rate_5m_offset_7d
  expr: rate(signups_total[5m] offset 7d)

- alert: SignupsAnomalouslyLow
  expr: |
    (business:signups:rate_5m_offset_7d > 0.1)         # only when baseline isn't zero
    and
    (business:signups:rate_5m
      < (business:signups:rate_5m_offset_7d
         - 3 * stddev_over_time(business:signups:rate_5m_offset_7d[1h])))
  for: 15m
  labels: { severity: ticket }
  annotations:
    runbook_url: "https://runbooks.example.com/signup-rate-anomaly"
```

**4. Failure modes of the minimum implementation:**
Same-hour-last-week comparison fails on holidays (lower baseline → false anomaly the week after) and on growth (current rate consistently above last week → false positive in the other direction); supplement with a Prophet-style forecast for any business with strong growth or seasonality. `stddev_over_time` over 1h is too short to capture variance on low-volume metrics — for sub-1-event/min metrics, switch to Bayesian change-point detection or accept that 30-min windows are the best you'll get. Marketing campaigns, A/B tests, and product launches systematically alter business metrics — exempt during launch windows and document the pause in `INCIDENT_LOG.md`.

**5. Validation method:**
After a deploy, `curl /metrics | grep -E '^(signups_total|payments_)'` must show non-zero counters for any actively-used CUJ. Synthetic test: stop a downstream worker that emits `payments_captured_total`; the `SignupsAnomalouslyLow` (or equivalent for payments) alert must fire within 20 minutes during normal-traffic hours.

**6. Why AI tools systematically miss this:**
Stack-default mismatch: business metrics are emitted from feature-handler code (e.g., the checkout handler), but observability tutorials focus on framework-level (HTTP middleware) metrics. LLMs writing a checkout endpoint instinctively add `logger.info('payment captured')` rather than `paymentsCapturedTotal.inc()`. The model treats logs as the universal record and metrics as "infrastructure" — a separation of concerns that doesn't reflect operational reality.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Engineering Book Ch. 6 ("Monitoring Distributed Systems") — Tier 1
- Site Reliability Workbook Ch. 9 ("Incident Response") — Tier 1
- Stripe Engineering: "Designing robust APIs" — <https://stripe.com/blog/idempotency> — Tier 1

**8. Cross-references:**

- See also: Items 10, 17, 29; backend.md (handler is where business metrics are emitted).
- Required for: Item 17 (symptom-based alerts use business metrics as the user-impact signal).

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 week per major CUJ to identify the moment of business success, instrument it, and tune anomaly thresholds. Total 3-6 weeks for a typical SaaS with 4-6 CUJs.

<!-- ITEM-14 COMPLETE -->

### Item 15 — OpenTelemetry-instrumented services with auto + manual spans

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every service initializes the OpenTelemetry Node SDK (`@opentelemetry/sdk-node`) at process bootstrap, before any user code imports a library that needs to be instrumented. Auto-instrumentations (`@opentelemetry/auto-instrumentations-node`) cover http/express/fastify/pg/redis/kafkajs/amqplib by default. Manual spans wrap business operations (`tracer.startActiveSpan('checkout.charge', ...)`). Export protocol is OTLP over HTTP; backend may be Tempo, Jaeger, Honeycomb, Datadog — vendor-neutral by design. Resource attributes set: `service.name`, `service.version`, `deployment.environment`, `host.name`, conforming to OTel Resource Semantic Conventions.

**2. Why mandatory (failure mode):**
OpenTelemetry is the CNCF standard for vendor-neutral observability — without it, switching observability vendors costs full re-instrumentation, and the data produced by Datadog APM, New Relic, and self-hosted Tempo are incompatible at the schema level. The CNCF community (AWS, Google, Microsoft, Honeycomb, Splunk) converged on OTel specifically because vendor-specific agents created irreversible lock-in. SRE Book Ch. 6 stresses tracing as the third pillar after metrics and logs — without distributed tracing, latency tail diagnosis is correlation-by-timestamp guesswork.

**3. Minimum implementation:**

```typescript
// src/observability/tracing.ts — MUST be imported first in entry point
import { NodeSDK } from '@opentelemetry/sdk-node';
import { getNodeAutoInstrumentations } from '@opentelemetry/auto-instrumentations-node';
import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-http';
import { Resource } from '@opentelemetry/resources';
import { SemanticResourceAttributes } from '@opentelemetry/semantic-conventions';

const sdk = new NodeSDK({
  resource: new Resource({
    [SemanticResourceAttributes.SERVICE_NAME]: process.env.OTEL_SERVICE_NAME ?? 'api',
    [SemanticResourceAttributes.SERVICE_VERSION]: process.env.GIT_SHA ?? 'dev',
    [SemanticResourceAttributes.DEPLOYMENT_ENVIRONMENT]: process.env.NODE_ENV ?? 'dev',
  }),
  traceExporter: new OTLPTraceExporter({
    url: process.env.OTEL_EXPORTER_OTLP_ENDPOINT ?? 'http://otel-collector:4318/v1/traces',
  }),
  instrumentations: [getNodeAutoInstrumentations({
    '@opentelemetry/instrumentation-fs': { enabled: false },   // fs traces are noise
  })],
});

sdk.start();
process.on('SIGTERM', () => sdk.shutdown());
```

```typescript
// src/server.ts — entry point
import './observability/tracing.js';   // MUST be the first import
import express from 'express';
// ... rest of app
```

```typescript
// src/checkout/charge.ts — manual span around business op
import { trace, SpanStatusCode } from '@opentelemetry/api';
const tracer = trace.getTracer('checkout');

export async function chargeOrder(orderId: string) {
  return tracer.startActiveSpan('checkout.charge_order', async (span) => {
    span.setAttribute('order.id', orderId);
    try {
      const result = await stripeClient.charges.create({ ... });
      span.setAttribute('charge.id', result.id);
      return result;
    } catch (err) {
      span.recordException(err as Error);
      span.setStatus({ code: SpanStatusCode.ERROR });
      throw err;
    } finally {
      span.end();
    }
  });
}
```

**4. Failure modes of the minimum implementation:**
SDK must be initialized before any other module requires `http` or instrumented libraries — a misplaced import order silently disables auto-instrumentation. ESM vs CJS interop: under ESM, OTel auto-instrumentation requires `--experimental-loader=@opentelemetry/instrumentation/hook.mjs`; missing this and traces appear empty. Span attribute keys can become a cardinality explosion in trace storage backends — apply Item 13's discipline to span attributes too.

**5. Validation method:**
Generate one HTTP request to the service; verify in the trace backend (Tempo/Jaeger UI) that the trace has at least: an HTTP server span (auto), and any DB query spans below it (auto). Any service without traces in the backend within 5 minutes of deploy is mis-instrumented. Cross-validate that `trace_id` from logs (Item 8) matches a trace in the backend.

**6. Why AI tools systematically miss this:**
Training-data underrepresentation: OpenTelemetry's Node SDK API stabilized in 2022-2023, after most LLM training data was collected. LLMs more readily generate Datadog `dd-trace` or vendor-specific Sentry tracing because those have longer documentation history. The result is vendor-locked tracing, often paired with Prometheus-format metrics — a hybrid that costs more (two backend integrations) and breaks the unified trace-id/span-id model from Item 8.

**7. Sources (≥2 Tier-1 primary):**

- OpenTelemetry Specification — <https://opentelemetry.io/docs/specs/otel/> — Tier 1
- OpenTelemetry JavaScript SDK Documentation — <https://opentelemetry.io/docs/languages/js/> — Tier 1
- CNCF OpenTelemetry Project Page — <https://www.cncf.io/projects/opentelemetry/> — Tier 1
- AWS Builders Library: "Instrumenting distributed systems for operational visibility" — <https://aws.amazon.com/builders-library/instrumenting-distributed-systems-for-operational-visibility/> — Tier 1

**8. Cross-references:**

- See also: Items 8, 16, 36; backend.md (manual span placement around business operations).
- Required for: Items 8, 16, 17, 36.

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-3 days for a single Node service. 2-6 weeks for a polyglot fleet — every language SDK has its own initialization pattern; existing vendor SDKs (Datadog, NewRelic) must be removed or run side-by-side during migration; trace continuity across the migration is the hard part.

<!-- ITEM-15 COMPLETE -->

### Item 16 — W3C Trace Context propagation across HTTP and queue boundaries

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every HTTP client honors and forwards `traceparent` and `tracestate` headers per W3C Trace Context. Every message-queue producer serializes the active span context into the message envelope (e.g., `headers.traceparent` for AMQP, `MessageAttributes.traceparent` for SQS, `headers` for Kafka); every consumer extracts it before processing and resumes the trace via `context.with(...)`. OpenTelemetry's auto-instrumentation handles HTTP automatically; queue propagation requires explicit code on the producer and consumer sides for any queue not in the auto-instrumentation list. Forbidden: starting a "root" span at every queue consumer (breaks the trace at every async boundary).

**2. Why mandatory (failure mode):**
Without queue propagation, every async hop creates a new root trace and the original request's trace is broken — a checkout that fans out to 3 worker jobs becomes 4 disconnected traces, none of which can answer "why did this customer's checkout take 30 seconds?". W3C Trace Context (W3C Recommendation since Feb 2020) is the single cross-language, cross-vendor standard — adherence means a Node API → Python worker → Go scheduler chain produces a single trace without per-pair custom glue. AWS Builders Library "Instrumenting distributed systems" lists request-context propagation as the single highest-leverage observability investment.

**3. Minimum implementation:**

```typescript
// src/queue/producer.ts — RabbitMQ via amqplib
import amqp from 'amqplib';
import { context, propagation, trace } from '@opentelemetry/api';

export async function publish(queue: string, body: object) {
  const headers: Record<string,string> = {};
  propagation.inject(context.active(), headers);   // injects traceparent + tracestate
  await channel.sendToQueue(queue, Buffer.from(JSON.stringify(body)), { headers });
}
```

```typescript
// src/queue/consumer.ts — extract trace context before handler
import { context, propagation, trace } from '@opentelemetry/api';
const tracer = trace.getTracer('queue-consumer');

channel.consume(queue, (msg) => {
  if (!msg) return;
  const parentCtx = propagation.extract(context.active(), msg.properties.headers ?? {});
  context.with(parentCtx, () => {
    tracer.startActiveSpan(`queue.${queue}.consume`, async (span) => {
      span.setAttribute('messaging.system', 'rabbitmq');
      span.setAttribute('messaging.destination', queue);
      try {
        await handle(JSON.parse(msg.content.toString()));
        channel.ack(msg);
      } catch (err) {
        span.recordException(err as Error);
        channel.nack(msg, false, false);   // dead-letter
      } finally {
        span.end();
      }
    });
  });
}, { noAck: false });
```

```typescript
// HTTP fetch — global undici instrumentation handles it; for raw fetch:
import { context, propagation } from '@opentelemetry/api';
async function tracedFetch(url: string, init: RequestInit = {}) {
  const headers = new Headers(init.headers);
  propagation.inject(context.active(), headers, {
    set: (h, k, v) => (h as Headers).set(k, v),
  });
  return fetch(url, { ...init, headers });
}
```

**4. Failure modes of the minimum implementation:**
Cron / scheduled tasks have no upstream traceparent — start a fresh root span explicitly with a meaningful name (`cron.daily-billing.run`); don't pretend it's a continuation of something. Long-lived consumers can hold a span open across messages — always `span.end()` per message even on `nack`. Bridge libraries (BullMQ, Sidekiq) may not auto-propagate; check their OTel instrumentation status and supplement with manual injection. SQS message attributes have a 10-attribute limit — `traceparent` + `tracestate` consume two of them.

**5. Validation method:**
End-to-end test: fire one HTTP request that triggers a queue job that triggers a downstream HTTP call. In the trace backend, all three operations must appear as a single trace with parent-child links. Negative test: temporarily comment out `propagation.inject(...)` in the producer; the consumer span must show as orphan (root) — confirming the propagation was the only thing connecting them.

**6. Why AI tools systematically miss this:**
Context-loss: queue producer and consumer code is often in different files, often written in different turns. LLMs auto-instrument HTTP because the OTel HTTP middleware is built into auto-instrumentations, but queue propagation requires explicit calls in user code. The user gets a working queue and working tracing, but the two never link unless explicitly directed.

**7. Sources (≥2 Tier-1 primary):**

- W3C Trace Context Recommendation — <https://www.w3.org/TR/trace-context/> — Tier 1
- OpenTelemetry Semantic Conventions for Messaging — <https://opentelemetry.io/docs/specs/semconv/messaging/messaging-spans/> — Tier 1
- AWS Builders Library: "Instrumenting distributed systems for operational visibility" — <https://aws.amazon.com/builders-library/instrumenting-distributed-systems-for-operational-visibility/> — Tier 1

**8. Cross-references:**

- See also: Items 8, 15, 36; backend.md (queue producer/consumer handlers).
- Required for: Item 8 (logs across services share trace_id only when context propagates).

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 week for one queue type. 3-6 weeks for a multi-queue, multi-language environment — every queue/language pair needs its own propagation glue and tests.

<!-- ITEM-16 COMPLETE -->

### Item 17 — Symptom-based alerts (user impact), not cause-based (CPU/memory)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Page-severity alerts fire only on user-impact signals: SLO burn rate (Item 4), business-metric anomaly (Item 14), synthetic-probe failure from external (Item 32), elevated 5xx rate per CUJ. Cause-based metrics (CPU > 80%, memory > 90%, disk > 70%, pod restarts) belong on dashboards and ticket-severity alerts only — they help triage but don't justify waking someone up. The test for every page-severity alert: "Would a user notice this in the next 15 minutes?" If no, demote. Documented in `docs/alerting-policy.md`.

**2. Why mandatory (failure mode):**
SRE Book Ch. 6 ("Monitoring Distributed Systems") makes this the central principle: "Cause-based alerting wakes engineers for non-incidents. Symptom-based catches what users feel." A high-CPU alert that the autoscaler resolves in 90 seconds wakes the on-call to do nothing — the result is suppressed alert hygiene that masks real symptom alerts. The single highest-leverage change a team can make to alert-noise reduction is replacing cause-based with symptom-based.

**3. Minimum implementation:**

```yaml
# prometheus/rules/alerts-page.yml — symptom-based, page severity
- alert: CheckoutAvailabilityFastBurn       # SLO burn from Item 4
  # ... (see Item 4)

- alert: CheckoutHighErrorRate              # symptom — users see 5xx
  expr: |
    sum(rate(http_requests_total{journey="checkout",status_class="5xx"}[5m]))
    / sum(rate(http_requests_total{journey="checkout"}[5m]))
    > 0.05
  for: 5m
  labels: { severity: page }
  annotations:
    summary: "Checkout error rate {{ $value | humanizePercentage }}"
    runbook_url: "https://runbooks.example.com/checkout-error-rate"

- alert: SyntheticProbeFailingMultiRegion   # symptom — external probes can't reach us
  expr: probe_success{journey="checkout"} == 0
  for: 3m
  labels: { severity: page }
  annotations:
    runbook_url: "https://runbooks.example.com/synthetic-probe-failure"

# prometheus/rules/alerts-ticket.yml — cause-based, ticket severity
- alert: NodeCPUHighSustained
  expr: avg(instance:cpu_utilization) > 0.85
  for: 30m
  labels: { severity: ticket }   # NOT page; an autoscaler should handle, look at trends
  annotations:
    runbook_url: "https://runbooks.example.com/cpu-saturation-ticket"
```

```markdown
# docs/alerting-policy.md
## What earns a page (P0/P1)
1. SLO burn-rate alert (Item 4)
2. ≥5% 5xx rate on a CUJ for ≥5 min
3. External synthetic probe failing in ≥2 regions for ≥3 min
4. Business-metric anomaly (≥3σ below 7-day baseline) sustained ≥15 min
5. Data-loss risk (replication lag > 60s, backup job failed)

## Cause-based metrics belong on dashboards or ticket alerts
- CPU/memory/disk thresholds
- Pod restart count (unless restart loop within 2 min)
- Queue depth (unless backlog > N × p99 processing time → SLO at risk)
```

**4. Failure modes of the minimum implementation:**
At very low traffic, "5% error rate" can fire on 1 error in 20 requests — gate alerts on a minimum traffic threshold (`rate > 0.5 req/s`). Synthetic probes have their own failure modes (probe service outage) — multi-region requirement (`>=2 regions`) prevents single-probe blips. Demoting cause-based alerts to ticket-only requires that someone reviews tickets — without a process (Item 20), they pile up unread; pair with weekly triage.

**5. Validation method:**
Audit: list all page-severity alerts, verify each maps to one of the five categories in `alerting-policy.md`. Tabletop: pick a random page-severity alert, ask "what does the user experience when this fires?" — answer must be specific, not "the system is unhealthy". Production validation: track ack-and-no-action rate per alert (PagerDuty analytics) — any alert with >50% no-action acks gets reviewed in Item 20's quarterly cycle.

**6. Why AI tools systematically miss this:**
Tutorial-era preference: "Alert on CPU > 80%" is in every monitoring tutorial because it's the simplest example. The deeper symptom-vs-cause distinction is in the SRE Book — academic-feeling material that LLMs don't pull from when generating "set up alerts for my service". The result is a default-CPU-alert config that fires constantly, the on-call snoozes it permanently, and the real symptom alerts (when they're added later) get the same snooze treatment by reflex.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Engineering Book Ch. 6 ("Monitoring Distributed Systems") — Tier 1
- Site Reliability Workbook Ch. 5 ("Alerting on SLOs") — Tier 1
- Google SRE Workbook: "Alerting on SLOs" — <https://sre.google/workbook/alerting-on-slos/> — Tier 1

**8. Cross-references:**

- See also: Items 4, 14, 19, 20, 21, 32.
- Conflicts with: existing CPU/disk threshold alerts that need demotion.
- Required for: Items 19, 20, 21.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks to audit existing alerts and reclassify. Months culturally if the team has been trained on cause-based alerts — engineers will protest the demotion of "their" alerts; the policy document signed by leadership is the lever.

<!-- ITEM-17 COMPLETE -->

### Item 18 — Every alert has a runbook URL annotation

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every alert definition includes a `runbook_url` annotation pointing to a Markdown runbook with: (1) Symptom — what the alert means in user terms, (2) Immediate mitigation — first 5 minutes, (3) Investigation steps — what to check next, (4) Escalation path — when and who. Runbooks live in the repo (`runbooks/<alert_name>.md`) so they version with the alert. CI lint rejects PRs that add or modify a Prometheus alert without `runbook_url`, and rejects `runbook_url` values that don't resolve to an existing file in the runbooks directory.

**2. Why mandatory (failure mode):**
SRE Book Ch. 11 ("Being On-Call") documents the on-call ergonomics consequence: alerts without runbooks force the responder to invent triage at 3am, with the cognitive penalty of sleep deprivation. A documented runbook saves 5-30 minutes of MTTR per incident — not from telling the responder the answer (the answer is rarely in the runbook), but from getting them past "where do I even start". The runbook URL is also the smallest enforceable bit of "did the author finish their work" that CI can check.

**3. Minimum implementation:**

```yaml
# prometheus/rules/alerts-page.yml — runbook_url required on every alert
- alert: CheckoutHighErrorRate
  expr: |
    sum(rate(http_requests_total{journey="checkout",status_class="5xx"}[5m]))
    / sum(rate(http_requests_total{journey="checkout"}[5m])) > 0.05
  for: 5m
  labels: { severity: page }
  annotations:
    summary: "Checkout error rate {{ $value | humanizePercentage }}"
    runbook_url: "https://runbooks.example.com/checkout-error-rate"
```

```markdown
# runbooks/checkout-error-rate.md
## Symptom
Users see "something went wrong" or 500 errors when attempting checkout.
## Immediate mitigation (first 5 min)
1. Check recent deploys: `gh run list --workflow=deploy --limit=5`. If <30 min ago, consider rollback (devops.md Item 18).
2. Status page: confirm whether Stripe is reporting incidents — https://status.stripe.com.
3. Check `pg_pool_waiting_clients` (Item 11) — if rising, DB-pool exhaustion, restart 1 pod.
## Investigation
1. Trace one failing checkout: query `traces{trace_id="..."}` in Grafana. Look for first ERROR span.
2. Sample 10 recent ERROR-level logs: `logger.error` with `journey=checkout`. Identify common error code.
3. Check feature-flag state: `gh api ...` — recent flag flip?
## Escalation
- After 15 min: page secondary on-call.
- After 30 min: declare P0, IC structure (Item 22), open status-page incident (Item 23).
```

```typescript
// scripts/lint-runbooks.ts — CI: every alert has a resolvable runbook_url
import yaml from 'js-yaml'; import fs from 'node:fs'; import path from 'node:path';
const RUNBOOKS_DIR = 'runbooks';
let violations = 0;
for (const file of fs.readdirSync('prometheus/rules')) {
  const doc = yaml.load(fs.readFileSync(path.join('prometheus/rules', file), 'utf8')) as any;
  for (const group of doc.groups ?? [doc]) {
    for (const rule of group.rules ?? []) {
      if (!rule.alert) continue;
      const url = rule.annotations?.runbook_url;
      if (!url) { console.error(`${rule.alert}: no runbook_url`); violations++; continue; }
      const slug = url.split('/').pop()!;
      if (!fs.existsSync(path.join(RUNBOOKS_DIR, `${slug}.md`))) {
        console.error(`${rule.alert}: runbook ${slug}.md not found`); violations++;
      }
    }
  }
}
process.exit(violations ? 1 : 0);
```

**4. Failure modes of the minimum implementation:**
A runbook can exist and still be useless ("see logs" — circular). Mitigate via Item 31 (runbooks tested by non-author). External `runbooks.example.com` URL is fragile to domain changes; alternative is to point to the repo's GitHub Pages preview, which versions with the alert. Markdown-only runbooks are read-only; for runbooks that include "run this kubectl command" steps, consider an authenticated Just/Make recipe rather than asking the responder to copy commands at 3am.

**5. Validation method:**
`promtool check rules prometheus/rules/*.yml && npm run lint:runbooks` must pass in CI. Negative test: a feature branch that adds an alert without `runbook_url` must fail CI. Spot check: open 5 random runbooks, verify each has all four sections (symptom / immediate / investigation / escalation).

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs writing alert YAML treat the runbook as "documentation, not infrastructure" — a separate task. They generate `summary` and `description` but rarely `runbook_url`. The cross-cutting policy that "every alert needs a runbook" is operator knowledge.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Engineering Book Ch. 11 ("Being On-Call") — Tier 1
- Site Reliability Workbook Ch. 6 ("Eliminating Toil") — Tier 1
- Google SRE Workbook: "Eliminating Toil" — <https://sre.google/workbook/eliminating-toil/> — Tier 1

**8. Cross-references:**

- See also: Items 17, 19, 31; devops.md Item 1 (CI gates).
- Required for: Item 31.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 days to add the lint and require it on new alerts. 4-12 weeks to backfill runbooks for an existing fleet of 50+ alerts — and the backfill is half the value (writing forces the question "is this alert still right?" → many die in the process, which is the desired outcome).

<!-- ITEM-18 COMPLETE -->

### Item 19 — Severity tiers with response-time SLAs

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Three tiers, documented in `docs/incident-response.md`:

- **P0** — full outage of paid CUJ, data-loss risk, or security incident: ack ≤15 min, mitigate ≤30 min, page on-call + back-up + manager.
- **P1** — degraded paid CUJ (latency / partial outage), or full outage of free CUJ: ack ≤30 min, mitigate ≤2 h, page on-call.
- **P2** — limited impact (single tenant, edge feature), or chronic issue worth fixing this quarter: ack within business hours, ticket-only.
Severity is assigned at alert firing via the `severity` label and routed by Alertmanager. The IC (Item 22) may reclassify mid-incident; reclassification is logged.

**2. Why mandatory (failure mode):**
SRE Workbook Ch. 9 ("Incident Response") documents the failure mode of un-tiered alerts: every page is treated as P0, on-call burns out, and real P0s are lost in the noise of P2-shaped pages. Conversely, no-tier means the team has no language for "this is the bigger one" — escalation requires improvising in the moment. The response-time SLAs are also the input to on-call comp policy (Item 45) — without them, "on-call" is unbounded.

**3. Minimum implementation:**

```yaml
# alertmanager.yml — route by severity label set on alert rules
route:
  receiver: 'default'
  routes:
    - matchers: [ severity="page", priority=~"P0|P1" ]
      receiver: 'pagerduty-oncall'
      group_wait: 30s
      repeat_interval: 1h
    - matchers: [ severity="ticket" ]
      receiver: 'team-tickets'

receivers:
  - name: pagerduty-oncall
    pagerduty_configs:
      - service_key: '{{ $.PD_SERVICE_KEY }}'
        severity: '{{ .CommonLabels.priority | toLower }}'
  - name: team-tickets
    webhook_configs:
      - url: 'https://linear.app/api/...'
```

```yaml
# prometheus/rules/alerts-page.yml — every page-severity alert sets priority
- alert: CheckoutAvailabilityFastBurn
  # ...
  labels: { severity: page, priority: P0, slo: checkout-availability }
- alert: SignupAvailabilityFastBurn
  # ...
  labels: { severity: page, priority: P1, slo: signup-availability }
```

```markdown
# docs/incident-response.md (excerpt)
| Tier | Trigger examples | Ack | Mitigate | Who pages |
|---|---|---|---|---|
| P0 | Checkout 5xx >5% | 15m | 30m | Primary + secondary + manager |
| P1 | Latency p99 > 2× SLO threshold | 30m | 2h | Primary |
| P2 | Single tenant degraded; chronic | ≤24h | ≤7d | Ticket only |

Reclassification: IC may up- or down-grade mid-incident; logged in incident channel.
```

**4. Failure modes of the minimum implementation:**
Static priority labels age — a P1 today may deserve P0 once revenue tier grows; review during the quarterly Item 5 SLO review. Reclassification can become a habit-of-downgrade — track "started at P0, ended at P2" frequency to detect either accurate triage or learned helplessness. SLA times are wishes unless tracked — wire `time_to_ack` and `time_to_mitigate` per incident (Item 25).

**5. Validation method:**
`grep -nE 'severity:|priority:' prometheus/rules/*.yml` — every page-severity alert must have a priority label. Pager test: fire a synthetic alert tagged `severity=page, priority=P0`; primary, secondary, and manager pagers all ring within configured group_wait. P2 ticket: same test with `severity=ticket`; only Linear receives.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: LLMs label all alerts identically (`severity: critical`) because that's what most tutorial YAML examples do. The tier discrimination requires product knowledge ("checkout 5xx is P0; a single-tenant 5xx is P2") that the model has no way to infer from code alone.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Workbook Ch. 9 ("Incident Response") — Tier 1
- Site Reliability Engineering Book Ch. 14 ("Managing Incidents") — Tier 1
- Google SRE Workbook: "Incident Response" — <https://sre.google/workbook/incident-response/> — Tier 1

**8. Cross-references:**

- See also: Items 4, 17, 22, 25, 45.
- Required for: Items 22, 25, 45.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 week to draft and align. 1-2 weeks to retrofit `priority` labels across existing alerts.

<!-- ITEM-19 COMPLETE -->

### Item 20 — Quarterly alert review to kill noisy alerts

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Quarterly meeting (1h) reviews every alert that fired in the past 90 days. Per alert: ack-rate, no-action-ack rate, false-positive rate, mean time to mitigate. Decision per alert: keep / tune / merge / delete. Output committed to `docs/alert-review-YYYY-QN.md`. Alerts with >50% no-action-ack OR >30% false-positive rate are deleted or rewritten that quarter (no carry-over). Output also identifies coverage gaps — incidents in the quarter that no alert caught.

**2. Why mandatory (failure mode):**
SRE Book Ch. 11 documents the entropy of alert systems: without active pruning, alerts accumulate over years, noise grows, real alerts hide. Most teams discover their pager is 80% noise only when an engineer leaves and the institutional knowledge of "you can ignore that one" leaves with them. The quarterly review is the only mechanism that resists entropy. Without the review, even Items 17-19 degrade within a year as deploy-related alerts accrete.

**3. Minimum implementation:**

```typescript
// scripts/alert-review-extract.ts — pulls 90 days from PagerDuty + Alertmanager
import { fetch } from 'undici';
const since = new Date(Date.now() - 90*24*3600_000).toISOString();
const incidents = await pagerDutyClient.incidents.list({ since, statuses: ['resolved'] });
const stats = new Map<string, {fired: number; acked_no_action: number; mitigated_min: number[]}>();
for (const inc of incidents) {
  const alert = inc.title;
  const s = stats.get(alert) ?? { fired: 0, acked_no_action: 0, mitigated_min: [] };
  s.fired++;
  if (inc.resolution_note?.includes('no action')) s.acked_no_action++;
  s.mitigated_min.push((Date.parse(inc.resolved_at) - Date.parse(inc.created_at)) / 60_000);
  stats.set(alert, s);
}
console.log('| Alert | Fired | NoAction% | MTTM(min) |');
for (const [a, s] of stats) {
  console.log(`| ${a} | ${s.fired} | ${(100*s.acked_no_action/s.fired).toFixed(0)}% | ${median(s.mitigated_min).toFixed(0)} |`);
}
```

```markdown
# docs/alert-review-2026-Q2.md
## Decisions
| Alert | Fired | NoAction% | Decision | PR |
|---|---|---|---|---|
| NodeCPUHighSustained | 47 | 89% | DELETE — autoscaler resolves | #1234 |
| CheckoutHighErrorRate | 3 | 0% | KEEP | n/a |
| KafkaLagHigh | 22 | 64% | TUNE: threshold 5min→15min | #1235 |

## Coverage gaps
- 2026-04-08 incident (signup 5xx 8min) — no alert fired. Action: add SignupAvailabilityFastBurn (#1236).
```

**4. Failure modes of the minimum implementation:**
Acked-without-action data depends on responders writing meaningful resolution notes — inconsistent quality. Supplement with a brief survey to on-call after each shift ("any alerts that wasted your time?"). Quarterly cadence is too slow if alert volume is collapsing — accelerate to monthly during a noise-reduction sprint.

**5. Validation method:**
`docs/alert-review-*.md` exists for the most recent completed quarter. Spot-check 3 alerts deleted in the last review — confirm they're absent from Prometheus rules. Track noise-reduction metric over time: ratio of (no-action-acks / total acks) per quarter; should trend downward.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs build alerts but treat ongoing maintenance as out-of-scope. The review process is also data-driven (PagerDuty CSV exports, etc.) and tooling-specific, so generic tutorials don't capture it.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Engineering Book Ch. 11 ("Being On-Call") — Tier 1
- Site Reliability Workbook Ch. 6 ("Eliminating Toil") — Tier 1
- Google SRE Book: "Being On-Call" — <https://sre.google/sre-book/being-on-call/> — Tier 1

**8. Cross-references:**

- See also: Items 17, 18, 19; on-call ergonomics (Item 44).

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 quarterly review cycle (3 months) before noise reduction is visible. The first review is the longest (4-6h) because the backlog is large.

<!-- ITEM-20 COMPLETE -->

### Item 21 — No-action no-alert: informational signals belong on dashboards

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Test for every alert: "What would the responder do in the next 15 minutes?" If the answer is "nothing — just be aware", the alert is not an alert; promote it to a dashboard panel or weekly report. Self-resolving conditions (transient timeouts, autoscaler-handled spikes) get inhibition rules in Alertmanager so they don't page until they persist. Alerts that the team consistently acknowledges with no further action are killed via Item 20.

**2. Why mandatory (failure mode):**
SRE Book Ch. 11: "If an alert doesn't require an action, it shouldn't fire." Informational pages create the illusion of awareness while training the team to ignore the pager. The cost of the noise is real and compounds — every false page degrades the team's response to the next real one (alert fatigue is a documented phenomenon, not a metaphor). The same data on a dashboard preserves visibility without the cost.

**3. Minimum implementation:**

```yaml
# Alertmanager inhibition: suppress transient blips
inhibit_rules:
  - source_matchers: [alertname=DeployInProgress]
    target_matchers: [severity=page, slo!=""]
    equal: [service]
  # Don't page on burn during the 10-min deploy window — handled by progressive rollout

# Promote informational signal to dashboard, not alert
# (no Alertmanager rule; it's a Grafana panel)
```

```yaml
# Grafana dashboard panel "Background batch job lag" — informational only
{
  "type": "graph",
  "targets": [{ "expr": "kafka_consumer_lag_records{job=~\"batch.*\"}" }],
  "alert": null   # explicit: never alert from this panel
}
```

```markdown
# When evaluating a candidate alert
1. Imagine being woken at 3am by it. What would you DO in the next 15 min?
2. If the answer is "go back to sleep, the autoscaler will fix it" → not an alert.
3. If the answer is "ack and check in the morning" → ticket, not page.
4. If the answer is "open the runbook and execute" → page, with a real runbook (Item 18).
```

**4. Failure modes of the minimum implementation:**
"Just be aware" is sometimes load-bearing — informational alerts about, e.g., a backup job completion can be the only proof it ran. Replace with a heartbeat alert: "I expected a backup job to succeed every 24h; alert if I haven't seen one in 26h" — that's actionable. Inhibition rules can over-suppress if the matchers are too broad — test by simulating overlapping conditions in staging.

**5. Validation method:**
For every page-severity alert, write a one-line "what to do" answer. Anything ambiguous goes to ticket. Audit `severity=page` alert count after 1 quarter — should trend down or stable, not up.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: LLMs treat "more alerts = more visibility" as a positive — the framing that "noise is harmful" requires operational experience the model doesn't have.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Engineering Book Ch. 11 ("Being On-Call") — Tier 1
- Site Reliability Engineering Book Ch. 6 ("Monitoring Distributed Systems") — Tier 1

**8. Cross-references:**

- See also: Items 17, 18, 20, 28.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks alongside the first Item 20 review.

<!-- ITEM-21 COMPLETE -->

### Item 22 — Incident command structure with explicit IC / Comms / Ops roles

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Per P0/P1 incident: declare three roles within 5 minutes of declaration — **Incident Commander (IC)** owns coordination and decisions, never writes code during the incident; **Communications Lead** owns customer/internal comms (status page, Slack #status, customer email); **Ops Lead** (or Subject Matter Expert) owns the technical mitigation. For solo founder, IC + Comms collapse into one role but documented as a single role-holder with a checklist; for team incidents, the roles must be on different humans. ICS structure documented in `docs/incident-response.md`. A dedicated incident channel (`#inc-YYYY-MM-DD-summary`) is opened; first message names IC, Comms, Ops with handles.

**2. Why mandatory (failure mode):**
SRE Book Ch. 14 ("Managing Incidents") documents that incidents without ICS reliably degenerate into a single engineer simultaneously fixing the bug, drafting customer email, fielding manager pings, and updating the status page — doing all four poorly. The cost is measurable: unstructured incident response runs 2-3× longer than ICS-led response (Google's own metric, cited in Workbook Ch. 9). The discipline of "the IC doesn't type code" is counter-intuitive and widely violated; the rule exists because the IC must hold the global state and that state evaporates as soon as they context-switch into a terminal.

**3. Minimum implementation:**

```markdown
# docs/incident-response.md — ICS structure
## Roles (declared within 5 min of incident)
| Role | Responsibilities | Don't |
|---|---|---|
| Incident Commander (IC) | Coordinates response; decides scope/priority/escalation; tracks timeline | Write code |
| Comms | Status page (Item 23); customer email; internal Slack updates ≤15min cadence | Diagnose |
| Ops / SME | Technical mitigation; mute logs; revert; failover | Update status page |

## Incident channel template
1. `/incident open <summary>` (Slackbot opens #inc-YYYY-MM-DD-<slug>)
2. Pin the role assignment message:
   > IC: @yusuf | Comms: @lukas | Ops: @hira | Severity: P1 | Started: 21:14 UTC
3. Pin status-page incident link (Item 23) and current SLO budget burn dashboard link.
4. Append timeline entries: `21:14 detection`, `21:18 mitigation started`, `21:31 status page updated`, `21:46 mitigated`, `21:55 monitoring`.

## Solo founder mode
IC + Comms is one person; the checklist above is followed verbatim. The role separation
is preserved in the timeline ("21:18 IC: deploy rolled back; 21:20 Comms: status page
updated") so the postmortem (Item 24) can reconstruct the sequence.
```

```typescript
// scripts/incident-open.ts — Slack bot stub
async function incidentOpen(summary: string, severity: 'P0'|'P1') {
  const channel = await slack.conversations.create({ name: `inc-${dateSlug()}-${slug(summary)}` });
  const ic = oncallSchedule.primary();
  const comms = oncallSchedule.secondary();
  await slack.chat.postMessage({
    channel: channel.id,
    text: `IC: ${ic} | Comms: ${comms} | Ops: <fill in> | Severity: ${severity} | Started: ${new Date().toISOString()}`,
  });
  await pagerDuty.escalate(severity, [ic, comms]);
  await statusPage.openIncident({ severity, summary });   // Item 23
}
```

**4. Failure modes of the minimum implementation:**
A 2-engineer team can't always staff three roles — IC may also be Ops in extremis, but document the exception explicitly and call for help on the second role. ICS works only if the team has rehearsed; declaring an incident for the first time during a real P0 produces incident-response-shaped chaos. Solve via game days (Item 43, where applicable) and shadowing on every P2 incident as practice.

**5. Validation method:**
Tabletop: synthetic incident on a Tuesday at 14:00; declare via `/incident open`, verify channel created within 60s, all three roles named, status page incident opened, timeline kept. Real-incident validation: post-incident, the IC writes the timeline (Item 24); if the timeline has gaps >10 min, the role discipline broke.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: incident response is process, not code, and LLMs treat process as out-of-scope. The Slack bot template above is at the boundary — a useful artifact, but the ICS structure itself is a human discipline that has to be socialized.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Engineering Book Ch. 14 ("Managing Incidents") — Tier 1
- Site Reliability Workbook Ch. 9 ("Incident Response") — Tier 1
- Google SRE Workbook: "Incident Response" — <https://sre.google/workbook/incident-response/> — Tier 1
- FEMA ICS-100 (basis for tech industry adoption of ICS) — <https://training.fema.gov/is/courseoverview.aspx?code=IS-100.c> — Tier 1

**8. Cross-references:**

- See also: Items 19, 23, 24, 25; security.md (security incidents add CISO role).
- Required for: Items 23, 24.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 week to draft and socialize the policy. 1-3 incidents to actually internalize the role discipline; the first attempt under pressure usually has the IC also typing.

<!-- ITEM-22 COMPLETE -->

### Item 23 — Status page automation tied to alert state

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
A public-facing status page (Statuspage.io, Instatus, self-hosted Cachet, GitHub Pages with hand-written component file). Components reflect user-perceived services (Checkout, Login, API, Dashboard) — never internal services (Postgres, Redis). On a P0 or P1 alert firing for ≥3 minutes, an Alertmanager webhook automatically opens an incident on the status page with a "we're investigating" template; subsequent updates are posted manually by Comms (Item 22) at ≤15-minute cadence; resolution is automated when the alert resolves AND a 5-minute recovery window passes.

**2. Why mandatory (failure mode):**
Manually-updated status pages are forgotten during high-stress incidents. The 2014 "GitHub status page failed during the GitHub outage" pattern is recurrent across the industry. Users find out via Twitter, the trust delta vs an automated update is enormous, and the postmortem (Item 24) inevitably lists "status page was updated 47 minutes after impact" as an action item — quarter after quarter, until automation lands. SRE Book Ch. 14 emphasizes that customer communication during incidents is one of the highest-leverage levers for trust preservation.

**3. Minimum implementation:**

```yaml
# alertmanager.yml — webhook to status page automation
receivers:
  - name: status-page
    webhook_configs:
      - url: http://incident-bridge.internal/alertmanager
        send_resolved: true   # auto-resolve incident on alert resolved
route:
  routes:
    - matchers: [ severity="page", priority=~"P0|P1", auto_status_page!="false" ]
      receiver: status-page
      group_wait: 3m         # don't page on transient blips
      repeat_interval: 15m
```

```typescript
// services/incident-bridge/index.ts — Stack: Express + Statuspage API
import express from 'express';
const app = express();
app.use(express.json());
const PAGE_ID = process.env.STATUSPAGE_PAGE_ID!;
const TOKEN = process.env.STATUSPAGE_API_TOKEN!;
const componentMap: Record<string,string> = {
  'checkout-availability': 'cmpid_checkout',
  'login-availability': 'cmpid_login',
};

app.post('/alertmanager', async (req, res) => {
  for (const a of req.body.alerts ?? []) {
    const componentId = componentMap[a.labels.slo];
    if (!componentId) continue;
    if (a.status === 'firing') {
      await fetch(`https://api.statuspage.io/v1/pages/${PAGE_ID}/incidents`, {
        method: 'POST',
        headers: { 'Authorization': `OAuth ${TOKEN}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({
          incident: {
            name: `Investigating elevated errors in ${a.labels.slo}`,
            status: 'investigating',
            impact_override: a.labels.priority === 'P0' ? 'major' : 'minor',
            component_ids: [componentId],
            components: { [componentId]: 'partial_outage' },
            body: 'We are investigating reports of elevated error rates. Updates in 15 min.',
          },
        }),
      });
    } else if (a.status === 'resolved') {
      // close open incident for this slo, set component back to operational
    }
  }
  res.sendStatus(204);
});
```

**4. Failure modes of the minimum implementation:**
3-min `group_wait` delays the first status-page post — acceptable trade-off vs flapping but document it. Automated open without manual oversight can produce embarrassing posts ("investigating" when the issue was a single test alert that fired in staging) — `auto_status_page=false` label on synthetic/test alerts; require live alerts only. Multi-region incidents can fan out to multiple components; cap component changes per-minute to avoid status-page rate limits.

**5. Validation method:**
Fire a synthetic page-severity alert in staging targeting a test component; status page incident opens within 4 minutes. Resolve the alert; component returns to operational within 6 minutes. Public visibility test: from outside the corporate VPN, load the status page URL — it must render without auth.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs build alerting AND know that status pages exist, but the bridge between them is custom integration code that doesn't appear in any single tutorial. Without a prompt to wire it, the system has both pieces and they don't communicate.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Engineering Book Ch. 14 ("Managing Incidents") — Tier 1
- Site Reliability Workbook Ch. 9 ("Incident Response") — Tier 1
- GitHub Engineering: "Maintaining trust through transparency" — <https://github.blog/category/engineering/> — Tier 1
- Atlassian Statuspage API Documentation — <https://developer.statuspage.io/> — Tier 1 (vendor primary docs for the tool itself)

**8. Cross-references:**

- See also: Items 19, 22, 24.
- Required for: Item 22 (Comms uses the status page as the public surface).

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-4 days to wire the bridge for one provider. Weeks to retrofit the cultural muscle memory of "the status page is the source of truth" — until the team trusts the automation, they double-post manually, which causes its own contradictions.

<!-- ITEM-23 COMPLETE -->

### Item 24 — Blameless postmortem with action-item tracker

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every P0 and P1 incident gets a written postmortem within 7 days, using a fixed template: timeline, impact (users affected × duration), detection method, root cause(s) — explicitly plural and including contributing factors, what went well, what didn't, action items with named owners and tracking issues. Names of individuals are *not* in the postmortem ("the on-call engineer" not "Lukas"). Action items are not free text in the postmortem — they're tickets in the bug tracker, the postmortem references the ticket IDs. Postmortem is reviewed in a 30-min postmortem meeting; learnings shared org-wide.

**2. Why mandatory (failure mode):**
SRE Book Ch. 15 ("Postmortem Culture") and Etsy's "Blameless PostMortems" essay establish that naming individuals stops people from surfacing problems — the next person in their shoes covers up rather than disclose. The math is direct: a culture that punishes honest disclosure has fewer disclosures, which means less learning, which means more incidents. Action items in free text die ("we'll add monitoring" → no owner → no follow-through); only tracker-issue references survive the inevitable forgetting after the meeting. Many vibe-coded SaaS teams skip postmortems entirely because "it was just a deploy bug" — every incident has a learning, the bar is not "novel" but "happened".

**3. Minimum implementation:**

```markdown
# postmortems/2026-04-08-checkout-5xx.md
---
incident: 2026-04-08-checkout-5xx
severity: P1
duration: 21:14 UTC – 21:53 UTC (39 min)
users_affected: ~210 unique sessions, 27 failed checkouts ($4.3k revenue)
ic: oncall-primary-A
authors: oncall-primary-A, oncall-secondary-B
---

## Summary
Checkout returned 5xx for 39 minutes after a deploy that introduced a misconfigured Stripe API key environment variable in the staging→prod promotion. The on-call rolled back at 21:46.

## Timeline (UTC)
- 21:14 — deploy abc123 reaches prod; CheckoutHighErrorRate fires within 4 min.
- 21:18 — page acked.
- 21:22 — IC declared; #inc-2026-04-08-checkout-5xx opened.
- 21:25 — Stripe error logs identified; bad config suspected.
- 21:31 — status page updated.
- 21:46 — rollback to abc122 completed; error rate returned to baseline.
- 21:53 — incident closed.

## Impact
210 unique sessions saw the 5xx; 27 confirmed failed checkouts ($4.3k revenue lost; 3 customer support tickets).

## Root cause(s) — multiple, contributing
1. **Why did the bad config reach prod?** Promotion script copies env from staging without diffing against prod expectations.
2. **Why didn't pre-deploy CI catch it?** Smoke test for /checkout uses a different Stripe key in CI.
3. **Why did detection take 4 min?** Scrape interval (15s) + multi-window alert (Item 4) — within budget but on the slow end.

## What went well
- Page was respected; ack within 4 min.
- Rollback under 60s once decided (devops.md Item 18).
- Status page update arrived 17 min after detection (Item 23 automation worked).

## What didn't
- IC also typed during early triage; switched after 8 min.
- Customer support didn't have an internal note until minute 25.

## Action items
- [LIN-2031] Promotion script must diff env vars; fail on missing prod-specific keys. Owner: @platform.
- [LIN-2032] Add a CI smoke test that uses a prod-shaped (sandbox) Stripe key. Owner: @payments.
- [LIN-2033] Customer-support runbook: subscribe #status-page-feed in #support. Owner: @support-lead.
```

```typescript
// scripts/postmortem-lint.ts — CI: every postmortem references real tickets
import fs from 'node:fs';
const re = /\[(LIN-\d+|GH-\d+)\]/g;
for (const f of fs.readdirSync('postmortems').filter(f => f.endsWith('.md'))) {
  const body = fs.readFileSync(`postmortems/${f}`, 'utf8');
  const tickets = [...body.matchAll(re)].map(m => m[1]);
  if (tickets.length === 0) {
    console.error(`${f}: no tracker-issue references in action items`);
    process.exit(1);
  }
  // Optional: hit the tracker API to confirm tickets exist
}
```

**4. Failure modes of the minimum implementation:**
Action items go on a list and never get done — track them as a separate dashboard ("postmortem action items aged >30 days"); review monthly. Blamelessness is a stated value but engineers still feel called out — leadership tone in the postmortem meeting decides whether the next person discloses; the culture work is bigger than the template. Postmortems for "small" P1 incidents often skipped — explicit policy: every P0 and P1 gets one, no exceptions, even 5-line ones.

**5. Validation method:**
`ls postmortems/ | wc -l` ≥ count of P0+P1 in the same window. Spot-check three postmortems: each must have ≥2 action items with tracker-issue references; no individual names in root-cause text. Tracking dashboard: "open postmortem actions" should not grow unboundedly.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: postmortems are a process artifact, not code; LLMs treat them as documentation tasks at most and skip the cultural framing entirely. The template structure is also non-obvious — "what went well" is a section many AI-generated templates omit because failure analysis dominates the popular framing.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Engineering Book Ch. 15 ("Postmortem Culture: Learning from Failure") — Tier 1
- Site Reliability Workbook Ch. 10 ("Postmortem Culture: Learning from Failure") — Tier 1
- Google SRE Book: "Postmortem Culture" — <https://sre.google/sre-book/postmortem-culture/> — Tier 1

**8. Cross-references:**

- See also: Items 22, 25, 31; devops.md (deploy rollback as a frequent action item).
- Required for: Item 25 (TTD/TTM/TTR is computed from postmortem timelines).

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 week to draft template + tooling. Months culturally — the first time leadership doesn't punish a disclosure, the team learns the policy is real; until then, postmortems hedge and learn less.

<!-- ITEM-24 COMPLETE -->

### Item 25 — Time-to-detect, time-to-mitigate, time-to-resolve metrics per incident

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
For each P0/P1 incident, derive from the postmortem timeline (Item 24): **TTD** = first alert fired − first user impact; **TTM** = mitigation started − first alert fired; **TTR** = full resolution − first user impact. Captured in a structured incident DB (Notion/Linear/spreadsheet) with one row per incident. Quarterly trend report: median + p90 of each metric over time. Targets: P0 TTD < 5 min, TTM < 30 min; P1 TTD < 15 min, TTM < 2h. A trend that worsens triggers an investment review.

**2. Why mandatory (failure mode):**
SRE Workbook Ch. 9 names TTD/TTM/TTR as the leading indicators that connect observability investment to outcome. Without them, the case for investing in better alerts, tracing, or runbooks is anecdotal — "the last incident felt slow". With them, the case is "TTD has crept from 3 to 7 minutes over 4 quarters; we need to revisit alert tuning". Lacking these metrics is also why on-call hires can't quantify the on-call burden — the data simply doesn't exist.

**3. Minimum implementation:**

```yaml
# postmortems/2026-04-08-checkout-5xx.md frontmatter (extended)
---
incident: 2026-04-08-checkout-5xx
severity: P1
ttd_minutes: 4     # alert fired at 21:18; user impact began 21:14
ttm_minutes: 28    # mitigation (rollback) at 21:46; alert fired 21:18
ttr_minutes: 39    # closed 21:53; user impact began 21:14
---
```

```typescript
// scripts/incident-trends.ts — quarterly trend report
import fs from 'node:fs'; import yaml from 'js-yaml';
type Row = { date: string; severity: string; ttd: number; ttm: number; ttr: number };
const rows: Row[] = [];
for (const f of fs.readdirSync('postmortems').filter(f => f.endsWith('.md'))) {
  const fm = yaml.load(fs.readFileSync(`postmortems/${f}`, 'utf8').split('---')[1]) as any;
  rows.push({
    date: f.slice(0,10), severity: fm.severity,
    ttd: fm.ttd_minutes, ttm: fm.ttm_minutes, ttr: fm.ttr_minutes,
  });
}
const median = (xs: number[]) => xs.sort((a,b)=>a-b)[Math.floor(xs.length/2)];
const p90 = (xs: number[]) => xs.sort((a,b)=>a-b)[Math.floor(xs.length*0.9)];
for (const sev of ['P0','P1']) {
  const r = rows.filter(x => x.severity === sev);
  console.log(`${sev}: TTD median=${median(r.map(x=>x.ttd))} p90=${p90(r.map(x=>x.ttd))}`);
  console.log(`${sev}: TTM median=${median(r.map(x=>x.ttm))} p90=${p90(r.map(x=>x.ttm))}`);
}
```

```yaml
# Grafana dashboard: TTD/TTM/TTR over time
# x-axis: incident date; y-axis: minutes; series: TTD, TTM, TTR; severity facet
```

**4. Failure modes of the minimum implementation:**
TTD requires knowing "when user impact began" — for some incidents that's clear (deploy timestamp); for others (gradual degradation) it's an estimate, document the convention. Sample size on a small product is low (1-2 P0/quarter); look at multiple quarters before concluding a trend. Fix-it engineering work has a delay between investment and metric improvement — set 2-quarter expectation.

**5. Validation method:**
Every postmortem file has `ttd_minutes`, `ttm_minutes`, `ttr_minutes` in the frontmatter. Quarterly trend dashboard exists and is shown at the postmortem review meeting. Negative test: a postmortem PR without these fields fails CI lint.

**6. Why AI tools systematically miss this:**
Training-data underrepresentation: TTD/TTM/TTR are SRE-Workbook vocabulary, not popular-tutorial vocabulary. LLMs don't track them by default in postmortem templates because their templates come from an older era of "what happened" rather than "how fast did we respond".

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Workbook Ch. 9 ("Incident Response") — Tier 1
- Site Reliability Engineering Book Ch. 14 ("Managing Incidents") — Tier 1
- Google SRE Workbook: "Incident Response" — <https://sre.google/workbook/incident-response/> — Tier 1

**8. Cross-references:**

- See also: Items 22, 24; budget for SRE investment.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 day to update template; backfill of past postmortems (if desired) is 1h per incident.

<!-- ITEM-25 COMPLETE -->

### Item 26 — Liveness vs readiness probe separation

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Two distinct HTTP endpoints:

- **`/livez`** — "is the process alive and not deadlocked". No external dependency checks. Returns 200 if the event loop is running and no obvious deadlock. Failure → orchestrator restarts the pod.
- **`/readyz`** — "should I receive traffic right now". Checks: DB ping (timeout 1s), critical cache reachable, app finished warm-up. Failure → orchestrator removes pod from load balancer, but does not restart.
Combining them (a single `/health` that checks DB) creates a restart storm: when the DB blips, every pod fails health-check and gets killed, taking the cluster down faster than the DB blip would have. Probe handler timeout < orchestrator probe timeout (Item 27). Configured per `kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/`.

**Canonical handler-timeout contract (binding, `core/_conflict-resolutions.md`):** both liveness and readiness HANDLERS MUST respond in **<2s**. The orchestrator-side timeouts below (`timeoutSeconds: 3` for liveness, `2` for readiness) are wider; the handler itself must clear 2s every time.

**2. Why mandatory (failure mode):**
AWS Builders Library "Implementing health checks" documents the cascade: a single DB connectivity blip taken as "process is unhealthy" turns into orchestrator-driven mass restart, restarts pile on the recovering DB, and the 30-second DB blip becomes a 30-minute outage. The liveness/readiness separation is the single most-cited preventive measure for this class of failure. Kubernetes documentation explicitly warns against deep health checks in liveness probes — but every default tutorial example uses a single `/health` endpoint.

**3. Minimum implementation:**

```typescript
// src/health/index.ts — Stack: Express
import { Router } from 'express';
import { pool } from '../db.js';
import { redis } from '../cache.js';

const router = Router();

// Liveness: process alive? Cheap, no external deps.
router.get('/livez', (_req, res) => {
  res.status(200).json({ status: 'live', uptime: process.uptime() });
});

// Readiness: ready to serve traffic?
router.get('/readyz', async (_req, res) => {
  const checks: Record<string, 'ok' | string> = {};
  try {
    await Promise.race([
      pool.query('SELECT 1'),
      new Promise((_, rej) => setTimeout(() => rej(new Error('db timeout')), 1000)),
    ]);
    checks.db = 'ok';
  } catch (e) { checks.db = (e as Error).message; }
  try {
    await Promise.race([
      redis.ping(),
      new Promise((_, rej) => setTimeout(() => rej(new Error('redis timeout')), 500)),
    ]);
    checks.redis = 'ok';
  } catch (e) { checks.redis = (e as Error).message; }
  const ok = Object.values(checks).every(v => v === 'ok');
  res.status(ok ? 200 : 503).json({ status: ok ? 'ready' : 'not_ready', checks });
});

// Startup: distinct from liveness during initial warm-up (k8s startupProbe)
let warmedUp = false;
setTimeout(() => { warmedUp = true; }, 30_000);
router.get('/startupz', (_req, res) => {
  res.status(warmedUp ? 200 : 503).json({ warmedUp });
});

export default router;
```

```yaml
# k8s/deployment.yaml
spec:
  containers:
    - name: api
      livenessProbe:
        httpGet: { path: /livez, port: 3000 }
        periodSeconds: 10
        timeoutSeconds: 3
        failureThreshold: 3        # 30s grace before restart
      readinessProbe:
        httpGet: { path: /readyz, port: 3000 }
        periodSeconds: 5
        timeoutSeconds: 2
        failureThreshold: 2        # 10s grace before traffic removed
      startupProbe:
        httpGet: { path: /startupz, port: 3000 }
        periodSeconds: 5
        failureThreshold: 12       # 60s warm-up budget
```

**4. Failure modes of the minimum implementation:**
"DB ping" doesn't reflect query-path health — a corrupted index or hot-row contention can keep `SELECT 1` working while real queries hang; supplement with a sample real query for critical routes. `503` on `/readyz` removes a pod, but if all pods report not-ready simultaneously the load balancer has nothing — k8s default is to keep at least one (the "minReadySeconds" + PDB combo from devops.md Item 16); confirm. Timeouts must be < orchestrator probe timeout (Item 27).

**5. Validation method:**
`kubectl describe pod <api> | grep -E 'Liveness|Readiness'` shows distinct endpoints. Synthetic: stop the database, observe `/readyz` returns 503 within 1s, k8s removes the pod from service within 10s, but pod is NOT restarted. Restart the database, `/readyz` returns 200, pod returns to service. Cross-check that `livez` continued returning 200 throughout.

**6. Why AI tools systematically miss this:**
Tutorial-era preference: Hello-World tutorials use a single `/health` endpoint that "checks the DB to make sure everything works". This is the wrong pattern, but it's the most-cited pattern in training data. LLMs reproduce it by reflex. The cascade-failure consequence is invisible until the first DB blip in production.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Implementing health checks" — <https://aws.amazon.com/builders-library/implementing-health-checks/> — Tier 1
- Kubernetes Documentation: "Configure Liveness, Readiness and Startup Probes" — <https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/> — Tier 1
- Site Reliability Engineering Book Ch. 22 ("Addressing Cascading Failures") — Tier 1

**8. Cross-references:**

- See also: backend.md (probe handler implementation), devops.md Item 14 (probe configuration in k8s), Item 27 (timeouts).
- Required for: Item 27.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 days to split endpoints. Risk: changing the probe path while a deploy is running can cause cluster instability — coordinate the change in a low-traffic window.

<!-- ITEM-26 COMPLETE -->

### Item 27 — Health-check handler timeout strictly less than orchestrator probe timeout

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
The handler for `/livez` and `/readyz` enforces an internal timeout that is at least 1 second less than the orchestrator's `timeoutSeconds`. If the orchestrator probe is `timeoutSeconds: 3`, the handler aborts at 2s and returns a deterministic 503; if it's 2s, abort at 1.5s. Implemented via `AbortController` or `Promise.race` with an explicit timer. Why: when downstreams are slow, an orchestrator probe that times out reports failure — but the handler may have completed work just after; with the inner timeout, the handler returns a fast 503, the orchestrator sees a deterministic response, and behavior is predictable.

**2. Why mandatory (failure mode):**
AWS Builders Library "Implementing health checks" documents the failure: when DB or downstream slows, every health-check request piles up waiting; pods that would have been "ready in 100ms once the blip ends" are killed because their probe never returned anything. With the inner timeout, the probe always returns within bound, the orchestrator's behavior is predictable (200 = healthy, 503 = not healthy, never timeout), and recovery is faster.

**3. Minimum implementation:**

```typescript
// src/health/with-timeout.ts
export function withTimeout<T>(promise: Promise<T>, ms: number, label: string): Promise<T> {
  return Promise.race([
    promise,
    new Promise<T>((_, reject) =>
      setTimeout(() => reject(new Error(`${label} timeout ${ms}ms`)), ms),
    ),
  ]);
}
// In /readyz:
const PROBE_TIMEOUT_MS = 2_000;   // orchestrator timeoutSeconds: 3 → handler 2s
async function readyHandler(req, res) {
  try {
    await withTimeout(checkAll(), PROBE_TIMEOUT_MS, 'readyz');
    res.status(200).json({ status: 'ready' });
  } catch (e) {
    res.status(503).json({ status: 'not_ready', reason: (e as Error).message });
  }
}
```

```yaml
# k8s — confirm orchestrator gives the handler 1s+ headroom
readinessProbe:
  httpGet: { path: /readyz, port: 3000 }
  timeoutSeconds: 3       # handler's PROBE_TIMEOUT_MS = 2000 → 1s headroom
  periodSeconds: 5
```

**4. Failure modes of the minimum implementation:**
Tight inner timeout on a normally-slow downstream produces flapping readiness — diagnose via histogram of `/readyz` duration before tightening. Race condition: the inner timeout fires while DB query is mid-flight; subsequent connection pool entry is "in use" until the actual query returns, fork a connection-leak. Mitigate via signaling abort to pg via `query.cancel()`.

**5. Validation method:**
Histogram of `/readyz` response time should top out at `PROBE_TIMEOUT_MS + ε` — if it ever exceeds the orchestrator timeout, the inner timeout isn't working. Inject 5-second DB stall in staging; readiness must return 503 within 2s, pod removed from LB, recovery within 1 probe cycle after stall ends.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: probe handlers are written without timeouts because the orchestrator "has its own timeout". The cascade between handler-without-timeout and orchestrator-with-timeout is a subtle interaction LLMs don't model.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Implementing health checks" — <https://aws.amazon.com/builders-library/implementing-health-checks/> — Tier 1
- AWS Builders Library: "Timeouts, retries, and backoff with jitter" — <https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/> — Tier 1
- Kubernetes Documentation: "Configure Liveness, Readiness and Startup Probes" — <https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/> — Tier 1

**8. Cross-references:**

- See also: Items 26, devops.md Item 14.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 days, mostly testing.

<!-- ITEM-27 COMPLETE -->

### Item 28 — One dashboard per critical user journey, not per service

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
For each CUJ (Item 1), one Grafana dashboard organized around the user-perceived flow: top row Rate/Errors/Latency (RED — Item 10) for the journey; second row downstream dependencies (DB, cache, external API); third row business metrics (Item 14); deploy events overlaid as annotations on every panel. Dashboard URL bookmarked in `runbooks/`. Forbidden: a "single mega-dashboard" with 50+ panels that nobody can read during an incident.

**2. Why mandatory (failure mode):**
SRE Book Ch. 6: the first thing the on-call does when a CUJ-related alert fires is open the dashboard for that CUJ — if the dashboard is per-service, the responder must already know which service touches checkout, then open 4-6 dashboards and visually correlate. Per-CUJ dashboards collapse this into one click. Additionally, Google Cloud Architecture Framework's Operational Excellence pillar emphasizes user-journey-aligned observability as the single highest-leverage dashboard organization.

**3. Minimum implementation:**

```json
// grafana/dashboards/checkout.json (excerpt)
{
  "title": "CUJ — Checkout",
  "tags": ["cuj","checkout"],
  "panels": [
    {
      "title": "Rate (RPS)",
      "targets": [{
        "expr": "sum by(status_class)(rate(http_requests_total{journey=\"checkout\"}[1m]))"
      }]
    },
    {
      "title": "Error rate",
      "targets": [{
        "expr": "sum(rate(http_requests_total{journey=\"checkout\",status_class=\"5xx\"}[5m])) / sum(rate(http_requests_total{journey=\"checkout\"}[5m]))"
      }]
    },
    {
      "title": "Latency p50/p95/p99",
      "targets": [
        { "expr": "histogram_quantile(0.50, sum by(le)(rate(http_request_duration_seconds_bucket{journey=\"checkout\"}[5m])))" },
        { "expr": "histogram_quantile(0.95, sum by(le)(rate(http_request_duration_seconds_bucket{journey=\"checkout\"}[5m])))" },
        { "expr": "histogram_quantile(0.99, sum by(le)(rate(http_request_duration_seconds_bucket{journey=\"checkout\"}[5m])))" }
      ]
    },
    {
      "title": "Stripe latency p99",
      "targets": [{
        "expr": "histogram_quantile(0.99, sum by(le)(rate(stripe_call_duration_seconds_bucket{operation=\"charge\"}[5m])))"
      }]
    },
    {
      "title": "Payments captured/min",
      "targets": [{ "expr": "rate(payments_captured_total[1m])" }]
    },
    {
      "title": "DB pool waiting",
      "targets": [{ "expr": "pg_pool_waiting_clients" }]
    }
  ],
  "annotations": {
    "list": [{
      "name": "Deploys",
      "expr": "deploy_event{service=\"api\"}"
    }]
  }
}
```

**4. Failure modes of the minimum implementation:**
JSON dashboards drift if hand-edited in the UI then re-imported — manage via grafana-as-code (Grafonnet, Terraform) for review-able changes. Per-CUJ dashboard duplicates panels across journeys (same DB pool used by all) — accept the duplication for incident-time clarity. Mobile-only or API-only journeys may need different metrics; per-CUJ template variables (`$tenant`, `$region`) help.

**5. Validation method:**
Tabletop: open the dashboard for the CUJ behind a hypothetical alert; within 60 seconds the responder should be able to point to "the symptom is here, the suspected cause is here". A dashboard that requires scrolling past 6 panels to find the rate is too noisy.

**6. Why AI tools systematically miss this:**
Stack-default mismatch: LLMs generate dashboards organized by service ("api dashboard, db dashboard, cache dashboard") because that mirrors the file structure of the codebase. The user-journey orientation is a cross-cutting concern that doesn't have a single tutorial template.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Engineering Book Ch. 6 ("Monitoring Distributed Systems") — Tier 1
- Google Cloud Architecture Framework: "Operational Excellence" — <https://cloud.google.com/architecture/framework/operational-excellence> — Tier 1
- Site Reliability Workbook Ch. 4 ("SLO Engineering Case Studies") — Tier 1

**8. Cross-references:**

- See also: Items 1, 10, 12, 14; runbooks (Item 18 link to dashboards).

**9. Estimated time to retrofit (if added later instead of Day 1):**
3-5 days per CUJ.

<!-- ITEM-28 COMPLETE -->

### Item 29 — SLO dashboard with error-budget burn front-and-center

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Single dashboard `/d/slo-overview` showing every SLO from the Item 5 catalog: target, current 28-day compliance, 1h burn rate, 6h burn rate, error-budget remaining as percentage and as absolute downtime budget. Pinned in the on-call Slack channel; shown at the weekly status meeting; embedded into the freeze policy doc (Item 3). Color-coded: green > 50% budget remaining, yellow 25-50%, red < 25%.

**2. Why mandatory (failure mode):**
SRE Workbook Ch. 5 documents the cultural failure of SLOs without continuous visibility: error budget is a number on a config file, fires alerts that get acknowledged, but no one looks at the trend. By the time someone notices, budget is exhausted and the freeze policy (Item 3) lands on a launch week — political fight begins, usually lost. The dashboard is the antidote: budget burn is a constant ambient signal, not a discovered emergency.

**3. Minimum implementation:**

```yaml
# Recording rules for budget remaining (28d window)
- record: slo:checkout:availability:budget_remaining
  expr: |
    1 - (
      (1 - avg_over_time(sli:checkout:availability:ratio_5m[28d]))
      / (1 - 0.995)
    )
- record: slo:checkout:availability:burn_rate_1h
  expr: (1 - avg_over_time(sli:checkout:availability:ratio_5m[1h])) / (1 - 0.995)
- record: slo:checkout:availability:burn_rate_6h
  expr: (1 - avg_over_time(sli:checkout:availability:ratio_5m[6h])) / (1 - 0.995)
```

```json
// grafana/dashboards/slo-overview.json — one row per SLO
{
  "title": "SLO Overview",
  "panels": [
    {
      "title": "Checkout Availability",
      "type": "stat",
      "targets": [{ "expr": "slo:checkout:availability:budget_remaining" }],
      "fieldConfig": {
        "defaults": {
          "thresholds": {
            "steps": [
              { "color": "red", "value": null },
              { "color": "yellow", "value": 0.25 },
              { "color": "green", "value": 0.5 }
            ]
          },
          "unit": "percentunit"
        }
      }
    },
    { "title": "1h burn rate", "targets": [{ "expr": "slo:checkout:availability:burn_rate_1h" }] },
    { "title": "6h burn rate", "targets": [{ "expr": "slo:checkout:availability:burn_rate_6h" }] }
  ]
}
```

**4. Failure modes of the minimum implementation:**
A 28d rolling window doesn't show "today's badness" if last week was great — pair with a 24h panel for short-term visibility. Burn rate is unitless; non-engineers may not interpret "14.4× burn" — supplement with a "budget exhausts in: X hours" projection panel.

**5. Validation method:**
Open `/d/slo-overview`; every SLO from `docs/slo-catalog.md` (Item 5) has a row. Run a synthetic burn (artificial 5xx for 30 min) — budget panel must drop visibly within minutes.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs build alerts on burn rate (Item 4) and sometimes recording rules, but rarely the dashboard that surfaces the resulting metric continuously.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Workbook Ch. 5 ("Alerting on SLOs") — Tier 1
- Site Reliability Engineering Book Ch. 4 ("Service Level Objectives") — Tier 1
- Google SRE Workbook: "Implementing SLOs" — <https://sre.google/workbook/implementing-slos/> — Tier 1

**8. Cross-references:**

- See also: Items 1, 2, 3, 4, 5.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 days once recording rules exist.

<!-- ITEM-29 COMPLETE -->

### Item 30 — Load test against realistic traffic profile before launch

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Pre-launch (and at major architecture changes), a load test using k6 / Gatling / Locust runs against a staging environment matching production sizing, with a realistic traffic profile: mix of GET/POST per CUJ, real authentication (test accounts), realistic body sizes. Ramp from 25% expected peak to 200% peak; record error rate and p99 latency at each step; identify the cliff. Output: `docs/capacity-baseline-YYYY-MM.md` with the cliff RPS, the bottleneck identified (DB connections / CPU / network), and an action plan if cliff < 2× expected peak.

**2. Why mandatory (failure mode):**
AWS Builders Library "Caution with retries" documents the failure: launching without a load test means the first production traffic IS the load test, and the discovery happens during a customer-visible spike. SRE Book Ch. 30 is more direct: capacity planning is policy, not mechanism — autoscaling fires after the cliff, not before. Without the load-test cliff identified, the symptoms-vs-cause analysis during the first incident has nothing to compare to.

**3. Minimum implementation:**

```javascript
// loadtest/checkout.k6.js
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  stages: [
    { duration: '5m',  target: 50 },    // 25% of expected peak
    { duration: '5m',  target: 100 },
    { duration: '5m',  target: 200 },   // 100% of expected peak
    { duration: '5m',  target: 400 },   // 200% — find the cliff
    { duration: '5m',  target: 0 },
  ],
  thresholds: {
    'http_req_failed':  ['rate<0.01'],          // <1% errors at any step
    'http_req_duration{step:peak}': ['p(95)<1000'],
  },
};

const TEST_TOKEN = __ENV.TEST_BEARER;

export default function () {
  const res = http.post(
    `${__ENV.BASE}/api/checkout/intents`,
    JSON.stringify({ items: [{ sku: 'demo', qty: 1 }] }),
    { headers: { Authorization: `Bearer ${TEST_TOKEN}`, 'Content-Type': 'application/json' } },
  );
  check(res, { 'created': r => r.status === 201 });
  sleep(1);
}
```

```markdown
# docs/capacity-baseline-2026-05.md
## Stage-by-stage results
| RPS | Error rate | p95 latency | p99 latency | Bottleneck |
|---|---|---|---|---|
| 50 | 0.0% | 110ms | 180ms | none |
| 100 | 0.1% | 145ms | 240ms | none |
| 200 | 0.4% | 220ms | 480ms | DB CPU 60% |
| 400 | 7.2% | 1.8s | 4.5s | DB pool exhausted (Item 11), waiting count 50 |

## Cliff: ~280 RPS — DB pool is the limit.
## Action: raise pool size 25→50; rerun and verify cliff > 2× peak.
```

**4. Failure modes of the minimum implementation:**
Test against staging not matching prod sizing produces a misleading cliff — keep them isomorphic. Test data without realistic distribution (all hitting one tenant) hides per-tenant locks; randomize tenant selection. Synthetic traffic without real auth bypasses session middleware; use a real test JWT.

**5. Validation method:**
`k6 cloud loadtest/checkout.k6.js` (or `k6 run`) completes, thresholds either pass or are documented as known-failures with mitigation plan. Capacity baseline file exists, dated, and is referenced from `runbooks/`.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: load testing is "we'll do it before launch" — never gets scheduled. LLMs scaffolding a service skip the load-test step because no other tutorial includes it; they include a load-test only when prompted directly.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Caution with retries: a 'good' load test should also be a 'bad' one" (load-test framing within "Timeouts, retries, and backoff with jitter") — <https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/> — Tier 1
- Site Reliability Engineering Book Ch. 30 ("Communication and Collaboration in SRE") — Tier 1
- Google SRE Book: "Reliable Product Launches at Scale" — <https://sre.google/sre-book/reliable-product-launches/> — Tier 1

**8. Cross-references:**

- See also: Items 11, 17, 37; qa.md (test data shape).
- Required for: SLO target setting (Item 2 baseline).

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 week to write scenarios for one product. Days-to-weeks per major feature thereafter.

<!-- ITEM-30 COMPLETE -->

### Item 31 — Runbook validated by someone other than the author

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Each runbook from Item 18 is validated by a person other than its author within 30 days of creation. Validation = (a) read the runbook end-to-end without questions; (b) walk through the scenario in staging or against a chaos test; (c) commit a PR fixing any gaps. Validation is recorded in the runbook frontmatter (`validated_by:`, `validated_at:`). Runbooks without a validation entry older than 30 days are flagged in CI as stale.

**2. Why mandatory (failure mode):**
SRE Book Ch. 11 documents the consistent gap: an author's runbook contains implicit knowledge ("you obviously check the deploy first") that only surfaces when a stranger reads it at 3am. The author can never see their own gaps. Without validation, runbooks cargo-cult the form (4 sections, runbook_url annotation) without delivering the function (a stranger can execute it). The 30-day window prevents endless deferral.

**3. Minimum implementation:**

```markdown
# runbooks/checkout-error-rate.md
---
alert: CheckoutHighErrorRate
severity: P0
author: oncall-primary-A
validated_by: oncall-secondary-B
validated_at: 2026-04-22
---
## Symptom
...
```

```typescript
// scripts/lint-runbook-validation.ts
import fs from 'node:fs'; import yaml from 'js-yaml';
const STALE_DAYS = 30;
let violations = 0;
for (const f of fs.readdirSync('runbooks').filter(f => f.endsWith('.md'))) {
  const body = fs.readFileSync(`runbooks/${f}`, 'utf8');
  const fm = yaml.load(body.split('---')[1]) as any;
  if (!fm.validated_by || !fm.validated_at) {
    const created = fs.statSync(`runbooks/${f}`).birthtime;
    const ageDays = (Date.now() - created.getTime()) / 86400_000;
    if (ageDays > STALE_DAYS) {
      console.error(`${f}: not validated within ${STALE_DAYS} days`);
      violations++;
    }
  } else if (fm.author === fm.validated_by) {
    console.error(`${f}: validator must differ from author`);
    violations++;
  }
}
process.exit(violations ? 1 : 0);
```

**4. Failure modes of the minimum implementation:**
Validator says "looks good" without actually running through the scenario — pair validation with a real chaos exercise where possible (Item 43 trigger). On small teams (1-2 engineers), nobody is "other than the author" — accept rotating roles, or pair-review across companies in a peer group.

**5. Validation method:**
`npm run lint:runbook-validation` passes in CI. Spot-check: pick three runbooks with `validated_by` set; ask the named validator to recall the scenario — they should remember.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: the document is "complete" once the four sections are present; verification is process, not artifact. LLMs don't insert validator metadata because they don't model multi-author workflows.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Engineering Book Ch. 11 ("Being On-Call") — Tier 1
- Site Reliability Workbook Ch. 6 ("Eliminating Toil") — Tier 1
- Google SRE Workbook: "On-Call" — <https://sre.google/workbook/on-call/> — Tier 1

**8. Cross-references:**

- See also: Items 18, 43, 44.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 week to add lint. Backfill validations: 30-60 min per runbook.

<!-- ITEM-31 COMPLETE -->

### Item 32 — External multi-region synthetic probes for top user journeys

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Each top CUJ has an external synthetic probe running every 60 seconds from at least 2 geographic regions, executing a real signed-in flow against a known test tenant: load page, log in, perform the journey-defining action (create checkout, send message), verify HTTP 200 + a known body marker. Implemented via UptimeRobot, Pingdom, AWS CloudWatch Synthetics, or self-hosted blackbox_exporter. Failures from ≥2 regions for ≥3 minutes raise a P0/P1 page (Item 19). Test-tenant data is excluded from business metrics (Item 14 exemption label).

**2. Why mandatory (failure mode):**
SRE Book Ch. 6 distinguishes server-side metrics (which see only requests that reached the server) from client-perspective probes (which see DNS resolution, CDN, edge, TLS, the entire path). A DNS misconfiguration or a regional CDN outage looks fine from server-side metrics — every metric green, every alert quiet — while half your users see 5xx. Multi-region probes catch this class of "everything looks fine internally" failure that is otherwise discovered only by customer email.

**3. Minimum implementation:**

```yaml
# blackbox_exporter config — HTTP probe with auth + body match
modules:
  http_checkout_signedin:
    prober: http
    timeout: 10s
    http:
      method: POST
      headers:
        Authorization: 'Bearer ${TEST_PROBE_TOKEN}'
      body: '{"sku":"demo","qty":1}'
      fail_if_body_not_matches_regexp: ['"intent_id":"pi_'']
      valid_status_codes: [201]
      preferred_ip_protocol: ip4

# prometheus scrape from probes in each region
scrape_configs:
  - job_name: blackbox-eu
    metrics_path: /probe
    params: { module: [http_checkout_signedin] }
    static_configs:
      - targets: ['https://api.example.com/checkout/intents']
        labels: { region: 'eu-central' }
    relabel_configs:
      - source_labels: [__address__]
        target_label: __param_target
      - target_label: __address__
        replacement: 'blackbox-exporter-eu.svc:9115'
  - job_name: blackbox-us
    # ... same but blackbox-exporter-us
```

```yaml
# alert
- alert: SyntheticProbeFailingMultiRegion
  expr: |
    sum by(journey) (probe_success{job=~"blackbox-.*"} == 0) >= 2
  for: 3m
  labels: { severity: page, priority: P0 }
  annotations:
    runbook_url: "https://runbooks.example.com/synthetic-probe-failure"
```

**4. Failure modes of the minimum implementation:**
Synthetic probe credentials are long-lived secrets — rotate quarterly and store in secrets manager (cross-ref devops.md Item 24). Probe traffic pollutes business metrics if not filtered — set a dedicated test tenant and filter `tenant_id="probe"` from SLI ratios. Probe-account auth must not require human MFA — use service-account tokens.

**5. Validation method:**
`curl https://prometheus/api/v1/query?query=probe_success` — values exist for both regions. Negative test: revoke the probe token; both regions report `probe_success=0`; alert fires.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: external probing requires a public test endpoint, real credentials, and probe infrastructure that LLMs treat as "you'll set up Pingdom yourself". The Prometheus blackbox_exporter alternative is technical setup that doesn't appear in any single tutorial.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Engineering Book Ch. 6 ("Monitoring Distributed Systems") — Tier 1
- AWS Builders Library: "Instrumenting distributed systems for operational visibility" — <https://aws.amazon.com/builders-library/instrumenting-distributed-systems-for-operational-visibility/> — Tier 1
- Prometheus blackbox_exporter Documentation — <https://github.com/prometheus/blackbox_exporter> — Tier 1

**8. Cross-references:**

- See also: Items 17, 19, 23.
- Required for: Item 17 (multi-region symptom signal).

**9. Estimated time to retrofit (if added later instead of Day 1):**
3-5 days for one CUJ. 1-2 weeks per additional CUJ as test-data scaffolding accumulates.

<!-- ITEM-32 COMPLETE -->

### Item 33 — Centralized error aggregator with release + trace context

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Sentry (or Bugsnag / Honeybadger / Rollbar) integrated at process bootstrap and into HTTP error middleware. Every uncaught exception, unhandled promise rejection, and explicitly-captured error sent to the aggregator with: stack trace, environment, release tag (git SHA from Item 6), trace_id (from Item 8), tenant_id + user_id (UUIDs only, redacted PII). Configure release tracking so errors are linked to the deploy that introduced them. Sample rate 100% for errors; sub-sample only the lowest-severity informational events.

**2. Why mandatory (failure mode):**
Without a centralized aggregator, errors live in logs — greppable but un-grouped. One bad deploy that throws 1000 times generates 1000 individual log lines that look unrelated; in Sentry, the same situation is one issue with a `count=1000` and a clear regression-since-release annotation. Sentry's documented "issue grouping" reliably identifies "this is the same bug" using stack-trace fingerprints, which manual log analysis can't match. The release-correlation alone saves hours of "is this new or old".

**3. Minimum implementation:**

```typescript
// src/observability/sentry.ts — initialize before app code
import * as Sentry from '@sentry/node';

Sentry.init({
  dsn: process.env.SENTRY_DSN,
  environment: process.env.NODE_ENV ?? 'dev',
  release: process.env.GIT_SHA,
  tracesSampleRate: 0,            // we use OTel for traces (Item 15); Sentry only for errors
  beforeSend(event) {
    // Extra layer of PII scrub on top of the SDK's defaults (cross-ref Item 9)
    if (event.user?.email) event.user.email = '[REDACTED]';
    return event;
  },
});

// src/middleware/sentry-context.ts
export function sentryContext(req, _res, next) {
  Sentry.getCurrentScope().setUser({
    id: req.auth?.userId,            // UUID
  });
  Sentry.getCurrentScope().setTag('tenant_id', req.auth?.tenantId ?? 'anonymous');
  Sentry.getCurrentScope().setTag('journey', req.cuj ?? 'other');
  // Bind the OTel trace_id so Sentry events link to traces
  const traceId = trace.getActiveSpan()?.spanContext().traceId;
  if (traceId) Sentry.getCurrentScope().setTag('trace_id', traceId);
  next();
}

// src/server.ts
app.use(Sentry.Handlers.requestHandler());
app.use(sentryContext);
// ... routes ...
app.use(Sentry.Handlers.errorHandler());
```

```yaml
# .github/workflows/release.yml — upload release info on every deploy
- name: Notify Sentry of release
  run: |
    npx @sentry/cli releases new $GIT_SHA
    npx @sentry/cli releases set-commits $GIT_SHA --auto
    npx @sentry/cli releases finalize $GIT_SHA
    npx @sentry/cli releases deploys $GIT_SHA new --env production
  env:
    SENTRY_AUTH_TOKEN: ${{ secrets.SENTRY_AUTH_TOKEN }}
    SENTRY_ORG: example
    SENTRY_PROJECT: api
```

**4. Failure modes of the minimum implementation:**
Sentry's default PII scrubbing is permissive — confirm with a test event containing email/phone in the breadcrumbs. SDK auto-installed integrations enable Performance / Profiling that may double-instrument tracing — set `tracesSampleRate: 0` if OTel is the source of truth for traces. Quota on the Sentry plan can drop high-frequency events silently — alert on Sentry's own "events dropped" metric.

**5. Validation method:**
Throw a deliberate `Error('synthetic-test')` from a feature branch in staging; confirm appears in Sentry within 30s with the correct release tag and trace_id. Verify scrubbing: synthetic event with `user.email = 'test@x.com'` → Sentry shows `[REDACTED]`.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs assume the user "will set up Sentry later" and skip the integration entirely; alternatively they generate the SDK init but skip the release-tracking and trace-id scope binding that make Sentry actually correlated with the rest of observability. The result is a Sentry account full of issues with no link to deploys or traces.

**7. Sources (≥2 Tier-1 primary):**

- OWASP Application Security Verification Standard 4.0 §V8 (logging and error handling) — <https://owasp.org/www-project-application-security-verification-standard/> — Tier 1
- Site Reliability Engineering Book Ch. 16 ("Tracking Outages") — Tier 1
- Sentry Documentation: "Releases & Health" (vendor primary docs for the tool itself) — <https://docs.sentry.io/product/releases/> — Tier 1

**8. Cross-references:**

- See also: Items 8, 9, 15, 41.
- Required for: Item 41 (source maps).

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 days for the SDK + release pipeline.

<!-- ITEM-33 COMPLETE -->

### Item 34 — Log retention with PII expiration policy

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Tiered log retention codified in `docs/log-retention.md` and enforced by the logging stack: hot tier 14 days (queryable in Loki/Elasticsearch), warm tier 90 days (cold storage, slow query), delete >90 days unless under explicit legal hold. Lines containing user-tied identifiers (tenant_id, user_id, hashed IP) auto-expire at 30 days unless audit/security retention rules apply (security.md). Backups of log storage are also subject to retention. Documented mapping: log type → retention tier → legal basis.

**2. Why mandatory (failure mode):**
GDPR Art. 5(1)(e) ("storage limitation") requires that personal data be kept no longer than necessary for the operational purpose. Default-infinite log retention creates a continuous compliance liability — a subject-erasure request (Art. 17) requires deletion across hot, warm, and backup tiers, which is operationally hard if the policy was never designed for it. NIST SP 800-92 §6 specifies tiered retention as the standard pattern. Beyond compliance, undisciplined retention is also expensive (storage cost grows linearly with traffic).

**3. Minimum implementation:**

```yaml
# loki/config.yaml — Grafana Loki retention by tenant + label
limits_config:
  retention_period: 336h    # default 14 days for hot tier
  retention_stream:
    - selector: '{tier="warm"}'
      priority: 1
      period: 2160h         # 90 days
    - selector: '{has_user_id="true"}'
      priority: 2
      period: 720h          # 30 days for user-correlatable logs
compactor:
  retention_enabled: true
  compaction_interval: 10m
```

```typescript
// src/observability/logger.ts — tag user-correlatable logs
const userScopedLogger = logger.child({ has_user_id: 'true' });
// All logs emitted from request-handler middleware go through userScopedLogger;
// system logs (deploy, scheduled job) go through plain logger and inherit default 14d.
```

```yaml
# S3 lifecycle for cold/backup tier
{
  "Rules": [
    {
      "ID": "log-cold-90d",
      "Filter": { "Prefix": "logs/" },
      "Status": "Enabled",
      "Expiration": { "Days": 90 }
    },
    {
      "ID": "log-user-correlatable-30d",
      "Filter": { "Tag": { "Key": "has_user_id", "Value": "true" } },
      "Status": "Enabled",
      "Expiration": { "Days": 30 }
    }
  ]
}
```

```markdown
# docs/log-retention.md
| Log type | Hot | Warm | Cold | Legal basis | Owner |
|---|---|---|---|---|---|
| Request access logs | 14d | 90d | 0 | Art.6(1)(f) legitimate interest (operations) | SRE |
| Auth events (security) | 14d | 365d | 7y | Art.6(1)(c) legal obligation (audit) | Security |
| User-correlatable app logs | 14d | 30d | 0 | Art.5(1)(e) data minimization | SRE |
| System / deploy events | 14d | 90d | 0 | n/a (no PII) | SRE |
```

**4. Failure modes of the minimum implementation:**
Loki retention applies at compaction; immediate compliance for deletion requests requires a manual purge. Tagging accuracy depends on emit-side discipline (Item 9) — a user-correlatable log not tagged `has_user_id=true` outlives its policy; periodic audit. Backup tier (offsite, immutable) may not honor policy — make backup retention explicit in `docs/log-retention.md` and reconcile.

**5. Validation method:**
`logcli labels has_user_id` — `true` is a valid label value. After 31 days, `logcli query '{has_user_id="true"} |= "user_id=<test-uuid>"' --since=31d` returns no results (data was purged). GDPR test: ingest a synthetic line tagged with a known UUID, request deletion via the application's erasure endpoint, verify removal across tiers.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: retention is operations + legal, not application code; LLMs don't generate policy artifacts. The compliance link to Art.5(1)(e) is also absent from typical observability tutorials.

**7. Sources (≥2 Tier-1 primary):**

- GDPR Article 5(1)(e) ("storage limitation") + Article 17 ("right to erasure") — <https://gdpr-info.eu/art-5-gdpr/> — Tier 1
- NIST SP 800-92 ("Guide to Computer Security Log Management") §5-§6 — <https://csrc.nist.gov/pubs/sp/800/92/final> — Tier 1
- AWS Documentation: "Object Lifecycle Management" — <https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lifecycle-mgmt.html> — Tier 1

**8. Cross-references:**

- See also: Items 6, 9, 33; security.md (audit log retention exception); devops.md Item 25 (backup retention).

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 week to write policy + lifecycle rules. Backfill cleanup of historical PII-tagged logs is risky and slow — schedule with legal review.

<!-- ITEM-34 COMPLETE -->

### Item 35 — Deterministic log sampling for high-volume paths

**Category:** Conditional
**Triggers when:** any single endpoint sustains >100 req/s OR daily log volume exceeds 100GB.

**1. What exactly:**
Below the trigger, log every request at INFO. Above the trigger, sample INFO logs deterministically by hash of `trace_id`: 100% of ERROR-and-above, 10% of INFO for high-volume routes, 1% for explicit DEBUG. Sampling decision is consistent across services for the same trace (every span in the trace has the same sampling fate), achieved by hashing the trace_id with a fixed function. Forbidden: random per-call sampling — it breaks correlation across services.

**2. Why mandatory (failure mode):**
At >100 req/s on a single endpoint, full INFO logging dominates application CPU (JSON serialization is expensive) and storage cost grows past defensibility. AWS Builders Library "Instrumenting distributed systems" documents the deterministic-by-trace-id pattern as the standard solution: it preserves the cross-service correlation property (sampled-in trace shows up in all services' logs) while reducing volume. Random per-call sampling produces orphaned log lines from a multi-service request that you can't correlate.

**3. Minimum implementation:**

```typescript
// src/observability/sampling.ts
import { trace } from '@opentelemetry/api';
function sampleByTraceId(rate: number): boolean {
  const tid = trace.getActiveSpan()?.spanContext().traceId;
  if (!tid) return Math.random() < rate;   // fallback for non-traced contexts
  // Use last 8 hex chars as uniform random in [0,1)
  const hashFraction = parseInt(tid.slice(-8), 16) / 0xFFFFFFFF;
  return hashFraction < rate;
}

export const sampledLogger = logger.child({}, {
  level: 'info',
  hooks: {
    logMethod(args, method, level) {
      // Always emit ERROR and above; sample INFO
      if (level >= 50) return method.apply(this, args);
      const rate = process.env.LOG_SAMPLE_RATE ? Number(process.env.LOG_SAMPLE_RATE) : 0.1;
      if (sampleByTraceId(rate)) return method.apply(this, args);
    },
  },
});
```

**4. Failure modes of the minimum implementation:**
Per-route sample rate may be needed (don't sample auth events even at 1%); use a route allowlist that stays at 100%. Sampling decision depending on trace_id means non-traced background tasks fall to `Math.random()` — accept the looser correlation. Hash quality depends on trace_id randomness; OpenTelemetry IDs are random enough.

**5. Validation method:**
For a known trace, all log lines emitted across services either appear or don't appear consistently. Storage volume drops by approximately 1 - (sample_rate × INFO_share). `loki_distributor_received_bytes_total` reduction matches the projection.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: sampling is an operational concern raised when bills become painful, not Day-1 design. LLMs implement full logging then suggest "you can sample later" — by which time the production logger usage spreads across hundreds of files and changing the sampling shape is a large refactor.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Instrumenting distributed systems for operational visibility" — <https://aws.amazon.com/builders-library/instrumenting-distributed-systems-for-operational-visibility/> — Tier 1
- OpenTelemetry Specification: "Sampling" — <https://opentelemetry.io/docs/specs/otel/trace/sdk/#sampling> — Tier 1
- Site Reliability Engineering Book Ch. 16 ("Tracking Outages") — Tier 1

**8. Cross-references:**

- See also: Items 6, 8, 36.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 week, plus production validation that error and audit events stay 100%.

<!-- ITEM-35 COMPLETE -->

### Item 36 — Tail-based trace sampling with error-priority retention

**Category:** Conditional
**Triggers when:** trace volume cost exceeds 10% of observability budget OR vendor-traces ingest > 1B spans/month.

**1. What exactly:**
OpenTelemetry Collector deployed with the `tail_sampling` processor in front of the trace backend. Policies: 100% of traces with any error span, 100% of traces with duration > 2× CUJ SLO threshold, 100% of explicitly-marked critical paths (e.g., payment), random ≈1% of healthy traces. Buffering: collector holds 30-60s of spans per trace before deciding (memory tradeoff vs decision-window). Head-based sampling (deciding at root span before knowing the outcome) is forbidden because it drops the slow/error traces you need for diagnosis.

**2. Why mandatory (failure mode):**
At trace cost > 10% of observability spend, head-based 1% sampling drops 99% of all spans including the rare slow/error ones — exactly the data needed for incident diagnosis. Tail-based sampling at the collector level keeps the interesting traces and drops the boring ones. The OTel Collector's tail_sampling_processor is the standard implementation.

**3. Minimum implementation:**

```yaml
# otel-collector-config.yaml
receivers:
  otlp:
    protocols: { http: {}, grpc: {} }
processors:
  tail_sampling:
    decision_wait: 30s
    num_traces: 100000
    expected_new_traces_per_sec: 1000
    policies:
      - name: errors
        type: status_code
        status_code: { status_codes: [ERROR] }
      - name: slow
        type: latency
        latency: { threshold_ms: 2000 }
      - name: critical-path
        type: string_attribute
        string_attribute: { key: cuj, values: [checkout, payment] }
      - name: random-1pct
        type: probabilistic
        probabilistic: { sampling_percentage: 1 }
exporters:
  otlp/tempo:
    endpoint: tempo.observability.svc:4317
service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [tail_sampling]
      exporters: [otlp/tempo]
```

**4. Failure modes of the minimum implementation:**
30s decision_wait imposes memory pressure proportional to trace rate; size the collector accordingly. Cross-service traces with spans completing on different timelines may be partially sampled if a span arrives after the decision — set generous `num_traces` buffer. The `random-1pct` policy applied last is a safety net so healthy traces aren't 100% dropped (debugging "why is everything fast" needs samples).

**5. Validation method:**
After deploy, check error-trace retention: every trace with `status_code=ERROR` exists in the backend. Bill: trace ingestion volume decreases per the policy ratio while error coverage stays 100%.

**6. Why AI tools systematically miss this:**
Training-data underrepresentation: tail-based sampling at OTel Collector is a 2022+ feature; LLMs default to head-based `TraceIdRatioBased` because that's the older, more-cited sampler.

**7. Sources (≥2 Tier-1 primary):**

- OpenTelemetry Collector Documentation: "Tail Sampling Processor" — <https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/tailsamplingprocessor> — Tier 1
- OpenTelemetry Specification: "Sampling" — <https://opentelemetry.io/docs/specs/otel/trace/sdk/#sampling> — Tier 1
- AWS Builders Library: "Instrumenting distributed systems for operational visibility" — <https://aws.amazon.com/builders-library/instrumenting-distributed-systems-for-operational-visibility/> — Tier 1

**8. Cross-references:**

- See also: Items 15, 16, 35.

**9. Estimated time to retrofit (if added later instead of Day 1):**
3-5 days to deploy and tune; iterative sizing of collector resources.

<!-- ITEM-36 COMPLETE -->

### Item 37 — Continuous synthetic load in production

**Category:** Conditional
**Triggers when:** paying customers > 100 OR availability SLO ≥ 99.9% OR off-peak traffic regularly drops below detection threshold for the burn-rate alert (Item 4).

**1. What exactly:**
Constant low-rate synthetic traffic against critical CUJs at 1-5 req/min from a tagged synthetic source (header `X-Probe: true` and dedicated test tenant). Tagged so it's excluded from business metrics (Item 14) and SLI ratios (Item 1) — but its own success-rate is alerted on. Provides early-warning signal during low-traffic hours when real traffic is too sparse to make burn-rate alerts statistically meaningful.

**2. Why mandatory (failure mode):**
SRE Book Ch. 30: regression introduced at low-traffic hours (overnight deploy) may not be caught by burn-rate alerts because the denominator is too small for statistical significance. Continuous synthetic traffic gives a guaranteed minimum data rate so burn-rate alerts work even at 3am on a Sunday.

**3. Minimum implementation:**

```yaml
# k8s/cronjob-synthetic-load.yaml
apiVersion: batch/v1
kind: CronJob
metadata: { name: synthetic-load }
spec:
  schedule: "* * * * *"     # every minute
  jobTemplate:
    spec:
      template:
        spec:
          containers:
            - name: probe
              image: ghcr.io/example/synthetic-probe:1.2.0
              env:
                - { name: BASE, value: "https://api.example.com" }
                - { name: PROBE_TOKEN, valueFrom: { secretKeyRef: { name: probe, key: token } } }
              command: ["k6", "run", "/scripts/synthetic-prod.js", "--vus=2", "--duration=50s"]
          restartPolicy: OnFailure
```

```javascript
// synthetic-prod.js — every request adds X-Probe header for filtering
import http from 'k6/http';
export default function () {
  http.post(`${__ENV.BASE}/api/checkout/intents`,
    JSON.stringify({ items: [{ sku: 'probe', qty: 1 }] }),
    { headers: { 'X-Probe': 'true', 'Authorization': `Bearer ${__ENV.PROBE_TOKEN}` } });
}
```

**4. Failure modes of the minimum implementation:**
Synthetic traffic must not trigger real billing or downstream side effects — use Stripe test mode for the probe-tenant, idempotency keys to avoid storage bloat. Filter at SLI computation boundary (Item 1): `journey="checkout"` AND `tenant_id != "probe"`. Cost: 1 req/min × 60 × 24 = 1440/day per CUJ; reasonable.

**5. Validation method:**
At 03:00 local time, dashboard shows non-zero `http_requests_total{tenant_id="probe"}`. Synthetic dashboard panel shows constant rate. SLI ratio panel excludes probe traffic (verify by toggling filter).

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: continuous synthetic load is operations-side investment with no obvious code surface. LLMs implementing observability stop at metrics + alerts and don't suggest active probing.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Engineering Book Ch. 30 ("Communication and Collaboration in SRE", launch readiness) — Tier 1
- Site Reliability Engineering Book Ch. 6 ("Monitoring Distributed Systems") — Tier 1
- AWS Builders Library: "Instrumenting distributed systems for operational visibility" — <https://aws.amazon.com/builders-library/instrumenting-distributed-systems-for-operational-visibility/> — Tier 1

**8. Cross-references:**

- See also: Items 1, 4, 32.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 week.

<!-- ITEM-37 COMPLETE -->

### Item 38 — Quarterly DR drill against actual backup restore

**Category:** Conditional
**Triggers when:** product is paid AND RPO target < 24 hours OR data-loss blast radius covers > 100 customers.

**1. What exactly:**
Quarterly disaster-recovery drill: restore the most recent backup (DB + object storage) to an isolated environment; bring the application up against the restored data; verify a defined set of CUJs work end-to-end (sign-in, read, write); measure achieved RPO (data freshness) and RTO (time from "go" to working). Document outcome in `docs/dr-drill-YYYY-QN.md` with observed RPO/RTO vs target, gaps found, action items. Drill runs against backup taken in the last 24 hours, not a known-good fixture.

**2. Why mandatory (failure mode):**
GitLab's January 2017 incident is the canonical citation: five backup mechanisms ("we have rsync, snapshots, S3, …") were all broken in different ways, discovered only when needed; 6 hours of production data was lost. Untested backup is decoration. The drill is the only way to catch the gap before it costs you. AWS Backup documentation, RDS docs, and SRE Book Ch. 26 all converge on "if you haven't restored it, you don't have a backup."

**3. Minimum implementation:**

```bash
# scripts/dr-drill.sh — runs in an isolated AWS account / k8s namespace
set -euo pipefail
SNAPSHOT=$(aws rds describe-db-snapshots --db-instance-identifier prod-db \
  --query 'reverse(sort_by(DBSnapshots, &SnapshotCreateTime))[0].DBSnapshotIdentifier' --output text)
echo "Restoring snapshot $SNAPSHOT (taken $(date))"
aws rds restore-db-instance-from-db-snapshot \
  --db-instance-identifier dr-drill-$(date +%Y%m%d) \
  --db-snapshot-identifier "$SNAPSHOT" \
  --db-instance-class db.t3.medium

# Wait for available state
aws rds wait db-instance-available --db-instance-identifier dr-drill-$(date +%Y%m%d)

# Bring up app in dr-drill namespace pointing at restored DB
kubectl apply -f k8s/dr-drill/  -n dr-drill

# Smoke test the CUJs
k6 run loadtest/dr-drill-smoke.js --vus 1 --iterations 10

# Compute observed RPO/RTO; teardown
echo "Observed RPO: $(date -d @$(stat -c %Y snapshot) ... )"
kubectl delete namespace dr-drill
aws rds delete-db-instance --db-instance-identifier dr-drill-$(date +%Y%m%d) --skip-final-snapshot
```

```markdown
# docs/dr-drill-2026-Q2.md
## Outcome
- Observed RPO: 18 minutes (target: 1 hour) ✅
- Observed RTO: 47 minutes (target: 1 hour) ✅
- CUJs verified: signup, login, checkout, dashboard — all green
## Gaps
- Object-storage restore not exercised (out of scope this drill); next quarter
- Restored DB had no `.pgpass` for replication user — manual workaround documented in runbook
## Action items
- [LIN-2104] Include object storage in next quarter's drill
- [LIN-2105] Bake replication-user secret into restoration runbook
```

**4. Failure modes of the minimum implementation:**
Drill runs in an isolated environment that may diverge from prod over time — periodically refresh the dr-drill toolchain. Customer data restored to the drill environment is a compliance concern; either anonymize before restore (cross-ref devops.md Item 42) or treat the drill environment as production-grade. Cost: 1-2h of an engineer + cloud cost for the temporary instances; budget per quarter.

**5. Validation method:**
`docs/dr-drill-*.md` exists for the most recent quarter and observed RPO/RTO are within target. Negative test: deliberately corrupt a backup and confirm the drill catches it (run in non-production schedule).

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: backups are infrastructure that "we have" — testing them is operational discipline that LLMs don't model. The GitLab postmortem citation is also rare in tutorial training data.

**7. Sources (≥2 Tier-1 primary):**

- GitLab Engineering: "Postmortem of database outage of January 31" — <https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/> — Tier 1
- Site Reliability Engineering Book Ch. 26 ("Data Integrity: What You Read Is What You Wrote") — Tier 1
- AWS Documentation: "Restoring from a DB snapshot" — <https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_RestoreFromSnapshot.html> — Tier 1

**8. Cross-references:**

- See also: devops.md Items 25, 26, 43.

**9. Estimated time to retrofit (if added later instead of Day 1):**
2 weeks for the first drill (most goes into setting up the isolated env). 1-2 days per quarterly run thereafter.

<!-- ITEM-38 COMPLETE -->

### Item 39 — Cost anomaly alerts on cloud spend

**Category:** Conditional
**Triggers when:** monthly cloud spend > $1000 OR per-service spend tagging is feasible.

**1. What exactly:**
AWS Cost Anomaly Detection (or GCP Cost Recommender / Azure equivalent) configured to evaluate spend daily; alert on >20% deviation from 7-day baseline at the service tag level. Per-service cost attribution via mandatory `Service`, `Environment`, `Team` tags on every taggable resource (enforced by IaC policy from devops.md). Cost dashboard in Grafana or AWS Cost Explorer pinned alongside the operational dashboard.

**2. Why mandatory (failure mode):**
A forgotten `t3.xlarge` dev box, a runaway scrape loop ingesting petabytes, or a vendor-API misconfiguration burns months of budget silently before the next finance review surfaces it. Cost anomaly alerts catch the spike at day 1 instead of month 30. AWS Cost Anomaly Detection is purpose-built for this; setting it up takes an afternoon and pays for itself the first time it fires.

**3. Minimum implementation:**

```hcl
# terraform/cost-anomaly.tf
resource "aws_ce_anomaly_monitor" "service" {
  name              = "service-monitor"
  monitor_type      = "DIMENSIONAL"
  monitor_dimension = "SERVICE"
}
resource "aws_ce_anomaly_subscription" "high" {
  name      = "anomaly-high"
  frequency = "DAILY"
  monitor_arn_list = [aws_ce_anomaly_monitor.service.arn]
  threshold_expression {
    dimension {
      key           = "ANOMALY_TOTAL_IMPACT_PERCENTAGE"
      values        = ["20"]
      match_options = ["GREATER_THAN_OR_EQUAL"]
    }
  }
  subscriber {
    type    = "EMAIL"
    address = "sre-anomalies@example.com"
  }
}
```

```hcl
# Tag enforcement at infra level
resource "aws_organizations_policy" "tag_policy" {
  name = "require-service-tag"
  type = "TAG_POLICY"
  content = jsonencode({
    tags = {
      Service = { tag_key = "Service", enforced_for = { "@@assign" = ["ec2:instance","rds:db"] } }
      Environment = { tag_key = "Environment", enforced_for = { "@@assign" = ["ec2:instance","rds:db"] } }
    }
  })
}
```

**4. Failure modes of the minimum implementation:**
20% threshold may be too tight for low-spend categories (a $5 → $7 spike is 40% but trivial); add absolute-dollar floor. AWS Cost Anomaly Detection runs on processed billing data, ~24h latency; supplement with a real-time scraper alert on `aws_estimated_charges` if same-day signal is required.

**5. Validation method:**
`aws ce get-anomalies --date-interval 'StartDate=...,EndDate=...'` returns recent evaluations. Trigger a synthetic cost spike (run a temporary `c6i.4xlarge`); confirm alert within 24h.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: cost is finance-team-owned in LLM mental models; observability tutorials don't include billing alerts.

**7. Sources (≥2 Tier-1 primary):**

- AWS Documentation: "AWS Cost Anomaly Detection" — <https://docs.aws.amazon.com/cost-management/latest/userguide/manage-ad.html> — Tier 1
- AWS Well-Architected Framework — Cost Optimization Pillar — <https://docs.aws.amazon.com/wellarchitected/latest/cost-optimization-pillar/> — Tier 1
- Google Cloud Architecture Framework — Cost Optimization — <https://cloud.google.com/architecture/framework/cost-optimization> — Tier 1

**8. Cross-references:**

- See also: devops.md Items 34, 35.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 day for AWS-native; 2-3 days if tagging needs to be backfilled.

<!-- ITEM-39 COMPLETE -->

### Item 40 — Real-User Monitoring (RUM) for web frontends

**Category:** Conditional
**Triggers when:** product has a web frontend that real end-users load in browsers (i.e., not API-only product).

**1. What exactly:**
Instrument the frontend with a RUM SDK (Sentry Browser SDK, Datadog RUM, Cloudflare Web Analytics, or self-hosted via PerformanceObserver + beacon) capturing Web Vitals (LCP, INP, CLS), JavaScript errors, route changes, and client-perceived latency. Sample 10% of sessions; tag by app version, route, and (UUID, never email) user-id. Alert on Web Vital regression after deploy: LCP > 2.5s p75, INP > 200ms p75, CLS > 0.1 p75 (Google's "Good" thresholds).

**2. Why mandatory (failure mode):**
Backend SLOs can be 99.99% green while users experience a 5-second LCP because the frontend bundle ballooned, the CDN miss-rate climbed, or a third-party script blocked render. SRE-server-side metrics never see this. Web Vitals are also a Google search ranking signal — degradation has direct business impact beyond UX.

**3. Minimum implementation:**

```typescript
// src/web/rum.ts (browser entry — must run before user interaction)
import * as Sentry from '@sentry/browser';
import { onLCP, onINP, onCLS } from 'web-vitals/attribution';

Sentry.init({
  dsn: import.meta.env.VITE_SENTRY_DSN,
  environment: import.meta.env.MODE,
  release: import.meta.env.VITE_GIT_SHA,
  tracesSampleRate: 0.1,
  replaysSessionSampleRate: 0,
  replaysOnErrorSampleRate: 1.0,
  beforeSend(event) {
    if (event.user?.email) delete event.user.email;
    return event;
  },
});

const sendVital = (metric: { name: string; value: number; attribution?: any }) => {
  Sentry.metrics.distribution(`web_vital.${metric.name.toLowerCase()}`, metric.value, {
    tags: { route: location.pathname, release: import.meta.env.VITE_GIT_SHA },
  });
};
onLCP(sendVital);
onINP(sendVital);
onCLS(sendVital);
```

```yaml
# Alert on Web Vital regression after release
- alert: WebVitalLCPRegression
  expr: |
    histogram_quantile(0.75, sum by(le, route)(rate(web_vital_lcp_bucket[1h]))) > 2500
  for: 30m
  labels: { severity: ticket, slo: web-vitals }
  annotations:
    runbook_url: "https://runbooks.example.com/web-vital-regression"
```

**4. Failure modes of the minimum implementation:**
RUM-SDK bundle size has its own cost (Sentry Browser ~30KB gzipped); audit and only ship to production. Sampling 10% misses tail-end users; raise to 50% during a known regression window. Privacy: user-agent and IP carry indirect PII; verify SDK config drops them.

**5. Validation method:**
After a deploy, `web_vital_lcp_bucket` populated within 10 minutes. Open the page in a Lighthouse run; cross-check Lighthouse's LCP against the RUM histogram p75 — should be in the same range.

**6. Why AI tools systematically miss this:**
Stack-default mismatch: backend tutorials end at the server boundary; RUM is a frontend concern that doesn't appear in "set up monitoring for my Express app" prompts. The Web Vitals API specifically is recent-ish (2020+) and underrepresented in older tutorials.

**7. Sources (≥2 Tier-1 primary):**

- web.dev: "Web Vitals" (Google) — <https://web.dev/articles/vitals> — Tier 1
- Google Chrome DevRel: "Optimize Largest Contentful Paint" — <https://web.dev/articles/optimize-lcp> — Tier 1
- Sentry Documentation: "Browser SDK" — <https://docs.sentry.io/platforms/javascript/> — Tier 1 (vendor primary docs)

**8. Cross-references:**

- See also: Items 33, 41.

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-4 days.

<!-- ITEM-40 COMPLETE -->

### Item 41 — Source maps uploaded for symbolicated client errors

**Category:** Conditional
**Triggers when:** minified JavaScript bundle is deployed to web (i.e., almost any modern web app).

**1. What exactly:**
On each release, source maps are generated by the build tool (Vite/webpack/Rollup) and uploaded to the error aggregator (Sentry) via authenticated CLI/API as part of the release pipeline. Source maps are NOT served publicly — they are uploaded internally only. The aggregator uses them to symbolicate client-error stack traces back to original TypeScript/source. Build emits release identifier matching the deploy SHA so maps and errors correlate.

**2. Why mandatory (failure mode):**
Without sourcemaps, every browser error is `[anonymous] at app.bundle.js:1:32847` — useless for diagnosis. Public sourcemaps leak proprietary code; unupload sourcemaps make errors un-diagnosable. The middle path — upload-only-internal — is the standard.

**3. Minimum implementation:**

```typescript
// vite.config.ts — emit sourcemaps but not served
export default {
  build: {
    sourcemap: 'hidden',     // emit but don't reference in the bundle
  },
};
```

```yaml
# .github/workflows/release.yml
- name: Build
  run: pnpm run build
- name: Upload sourcemaps to Sentry (internal only)
  run: |
    npx @sentry/cli releases new $GIT_SHA
    npx @sentry/cli releases files $GIT_SHA upload-sourcemaps ./dist \
      --url-prefix '~/static/' --rewrite
    npx @sentry/cli releases finalize $GIT_SHA
  env:
    SENTRY_AUTH_TOKEN: ${{ secrets.SENTRY_AUTH_TOKEN }}
- name: Strip sourcemaps from deploy artifact
  run: find ./dist -name '*.map' -delete
- name: Deploy
  run: ./scripts/deploy.sh
```

**4. Failure modes of the minimum implementation:**
Forgetting the strip step exposes maps publicly; verify with `curl https://app.example.com/static/app.bundle.js.map` returns 404. Map upload requires the `SENTRY_AUTH_TOKEN` secret — rotate; do not log.

**5. Validation method:**
Trigger a synthetic client error from a production-built page; the Sentry stack frame should show original file path and line. Verify `curl -I https://app/static/*.map` returns 404 from production.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: build-tool sourcemap config is one switch, but the upload + strip pipeline is project-specific glue that LLMs don't generate without explicit prompting.

**7. Sources (≥2 Tier-1 primary):**

- Sentry Documentation: "Source Maps" — <https://docs.sentry.io/platforms/javascript/sourcemaps/> — Tier 1
- OWASP Application Security Verification Standard 4.0 §V14 (configuration) — <https://owasp.org/www-project-application-security-verification-standard/> — Tier 1
- Mozilla Developer Network: "Source maps" — <https://developer.mozilla.org/en-US/docs/Tools/Debugger/How_to/Use_a_source_map> — Tier 1

**8. Cross-references:**

- See also: Items 33, 40; devops.md Item 11 (release artefacts).

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 day.

<!-- ITEM-41 COMPLETE -->

### Item 42 — Quarterly capacity planning beyond reactive autoscaling

**Category:** Conditional
**Triggers when:** MAU > 100k OR cloud spend > $10k/mo OR strong growth trajectory (revenue or users) > 50% YoY.

**1. What exactly:**
Quarterly capacity-planning review: project demand 2 quarters out using linear extrapolation × product-roadmap delta multipliers; compare to current capacity baseline (Item 30); flag any service projected to exceed 70% utilization during the projection window. Plan for tail risks (Black Friday, viral launch, marketing-campaign spike). Output: `docs/capacity-plan-YYYY-QN.md` with: per-service projection, identified bottlenecks, planned capacity additions with lead time, and reservation-budget allocations (RIs, savings plans).

**2. Why mandatory (failure mode):**
SRE Book Ch. 18 ("Software Engineering in SRE") frames capacity planning as policy, not mechanism: autoscalers handle minute-by-minute fluctuation but cannot magic-create RDS instances at the AWS quota limit, cannot order new GPUs during a shortage, and cannot fix a sharding cliff that requires application-side rework. Quarterly planning catches these multi-week-lead-time issues. The cost of one missed Black Friday > years of capacity-planning effort.

**3. Minimum implementation:**

```markdown
# docs/capacity-plan-2026-Q3.md
## Projected demand (Q3 end)
- MAU: 180k (linear) × 1.4 (mobile launch July 15) = 252k
- Peak RPS: 800 (current) × 1.4 × 1.6 (launch traffic premium) = 1792
## Per-service projection
| Service | Current util @ peak | Projected @ peak | Action |
|---|---|---|---|
| API | 35% | 78% (>70% warn) | Scale + reserve 3-yr Compute Savings Plan; load-test (Item 30) at 1800 RPS |
| DB primary | 40% | 89% (CRITICAL) | Read-replica promotion plan + connection-pool resizing; budget Aurora I/O optimized |
| Stripe webhook handler | 22% | 31% | none |
## Lead-time-bound items
- AWS quota raise (RDS instance class db.r6g.4xlarge) — submit by Aug 1 (4-week lead)
- Cross-region read-replica setup — schedule Q3 Week 5 (2-week effort)
## Tail risk plan
- Soft-launch staged rollout (devops.md Item 18); cap free-tier signups behind feature flag during launch hour
```

**4. Failure modes of the minimum implementation:**
Linear extrapolation is wrong on inflection-point growth (viral curve, marketing) — multiply by named delta factors; document assumptions. Capacity plan that nobody reads or budget-owner approves is paper — circulate to product + finance.

**5. Validation method:**
`docs/capacity-plan-*.md` exists for the most recent quarter. After-the-fact: the actual peak RPS at quarter-end matches projection within 25%; large miss = revisit projection methodology.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: autoscaling is "the answer" in LLM training data; capacity planning beyond it is not part of typical observability tutorials.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Engineering Book Ch. 18 ("Software Engineering in SRE") — Tier 1
- Site Reliability Workbook Ch. 11 ("Managing Load") — Tier 1
- AWS Well-Architected Framework — Reliability Pillar — <https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/> — Tier 1

**8. Cross-references:**

- See also: Items 11, 17, 30.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 quarterly cycle (3 months).

<!-- ITEM-42 COMPLETE -->

### Item 43 — Chaos engineering program

**Category:** Flag-and-Defer
**Triggers when:** team size ≥ 3 engineers AND availability SLO ≥ 99.95% AND a dedicated reliability budget exists. Defer V1 with explicit deferral note in the roadmap.

**1. What exactly:**
A documented chaos-engineering practice: scheduled "game days" where the team injects controlled failure (kill instances, inject latency, drop dependency, partition network) to verify the system's recovery and the team's runbooks. Tooling: Chaos Toolkit / AWS Fault Injection Service / Gremlin / Litmus. Pre-flight checklist (announced in advance, blast radius bounded, rollback ready). Post-game-day learnings into action items (Item 24 process). Defer Day 1 because tool ROI < pre-launch risk under headcount/SLO threshold; flag in roadmap to revisit.

**2. Why mandatory eventually (failure mode):**
Netflix's Chaos Monkey (and the wider Simian Army) demonstrated that until you exercise failure deliberately, "we'll fail over to standby" is hope, not engineering. Most postmortems list a failure mode that was theoretically known but never verified — chaos engineering closes the gap. SRE Book Ch. 24 ("Distributed Periodic Scheduling with Cron") and the Principles of Chaos Engineering codify the discipline. Skipping it is correct early (cost > benefit at <100 users) but skipping it permanently is malpractice once the SLO target requires it.

**3. Minimum implementation:**

```yaml
# chaos-toolkit/experiment-checkout-db-failover.yaml
version: 1.0.0
title: Checkout survives DB primary failover
description: Validate that read replicas absorb traffic during primary unavailability
steady-state-hypothesis:
  title: Checkout succeeds at p95 < 1s
  probes:
    - type: probe
      name: checkout-success-rate
      provider:
        type: http
        url: https://staging.api/checkout/intents
      tolerance: { type: regex, pattern: '"intent_id"' }
method:
  - type: action
    name: failover-rds
    provider:
      type: python
      module: chaosaws.rds.actions
      func: failover_db_cluster
      arguments: { db_cluster_identifier: staging-aurora }
rollbacks: []   # failover is itself a recovery action
```

```markdown
# docs/game-day-2026-Q3.md (pre-flight)
## Hypothesis
Failover from primary to replica completes within 60s with <0.5% error rate.
## Blast radius
Staging only. Prod tenants: none.
## Communication
Announce in #eng 24h prior; live-tweet in #game-day during.
## Abort criteria
If error rate >5% or duration >5min, restore primary immediately.
## Roles
IC: @yusuf | Comms: @lukas | Ops: @hira (per Item 22 ICS)
## Action items
[filled post-experiment]
```

```markdown
## Roadmap deferral note (Day-1 placeholder)
**Chaos engineering — DEFERRED for V1**
Rationale: team < 3 engineers, SLO target 99.5% (Item 2) does not yet require
exercised-failure verification. Revisit when team ≥ 3 OR SLO ≥ 99.95%.
Tracker: GH-104 (open).
```

**4. Failure modes of the minimum implementation:**
Game day in production without preparation is itself an incident; staging-first is mandatory until the team has done 3-5 successful staging exercises. "Chaos in CI" is appealing but false-confidence — staging integration tests, not chaos. Tool ROI: Gremlin/Chaos Mesh have meaningful ongoing cost; small teams use AWS FIS or scripted kill-actions for free.

**5. Validation method:**
At trigger threshold, evidence of: (a) `chaos-toolkit/` directory with ≥1 experiment file; (b) `docs/game-day-*.md` for the most recent exercise; (c) action items from the exercise tracked. Until trigger fires, the deferral note in the roadmap is the artifact.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: chaos engineering is exotic; LLMs don't suggest it unless prompted. The deferral discipline (flagging-not-skipping) is also unusual — LLMs either include or exclude, not "include with a documented condition".

**7. Sources (≥2 Tier-1 primary):**

- Netflix TechBlog: "The Netflix Simian Army" — <https://netflixtechblog.com/the-netflix-simian-army-16e57fbab116> — Tier 1
- Site Reliability Engineering Book Ch. 24 ("Distributed Periodic Scheduling with Cron") + Ch. 17 ("Testing for Reliability") — Tier 1
- Principles of Chaos Engineering — <https://principlesofchaos.org/> — Tier 1

**8. Cross-references:**

- See also: Items 22, 24, 31, 38.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks to set up tooling and run the first staging exercise. Deferral itself is 30 min (the roadmap note).

<!-- ITEM-43 COMPLETE -->

### Item 44 — Pager rotation infrastructure beyond solo founder

**Category:** Flag-and-Defer
**Triggers when:** team size > 1 engineer with on-call expectation. Defer V1 (solo founder) with explicit fallback documented.

**1. What exactly:**
PagerDuty / Opsgenie / Grafana OnCall configured with: weekly rotation calendar, escalation policy (primary 15min ack → secondary 30min → manager), override mechanism (engineer-can-self-swap), holiday/PTO awareness, follow-the-sun routing if global. Defer V1 because solo founder rotation = "always you"; document the fallback (mobile push notification setup, weekend alert silence policy) until trigger.

**2. Why mandatory eventually (failure mode):**
Without scheduled rotation, "whoever notices first" creates burnout, no engineer can plan personal life, and the alert with no clear owner gets a delayed response. SRE Book Ch. 11 ("Being On-Call") frames the rotation as the foundation of sustainable on-call. The defer is correct for solo founders but becomes urgent the day the second engineer joins — without policy, the new hire is unfairly burned by undefined expectations.

**3. Minimum implementation:**

```hcl
# terraform/pagerduty.tf — once trigger fires
resource "pagerduty_schedule" "primary" {
  name      = "primary-on-call"
  time_zone = "Europe/Berlin"
  layer {
    name                         = "weekly"
    start                        = "2026-06-02T09:00:00+02:00"
    rotation_virtual_start       = "2026-06-02T09:00:00+02:00"
    rotation_turn_length_seconds = 604800   # 7 days
    users                        = [pagerduty_user.lukas.id, pagerduty_user.hira.id]
  }
}

resource "pagerduty_escalation_policy" "default" {
  name = "default"
  rule {
    escalation_delay_in_minutes = 15
    target { type = "schedule_reference"; id = pagerduty_schedule.primary.id }
  }
  rule {
    escalation_delay_in_minutes = 15
    target { type = "schedule_reference"; id = pagerduty_schedule.secondary.id }
  }
  rule {
    escalation_delay_in_minutes = 0
    target { type = "user_reference"; id = pagerduty_user.manager.id }
  }
}
```

```markdown
## Solo-founder fallback (V1, until trigger)
- Single PagerDuty user with mobile push + SMS.
- Weekend silence policy: P0 only pages; P1 ticket-only outside business hours.
- Documented in `docs/oncall-solo.md`. Revisit when second engineer joins.
```

**4. Failure modes of the minimum implementation:**
Single-region rotation creates time-zone burden; follow-the-sun requires 4+ engineers across zones. Override mechanism without governance becomes "I traded my whole rotation for shipping a feature" — limit consecutive overrides. Rotation calendar that ignores national holidays creates resentment.

**5. Validation method:**
Below trigger: `docs/oncall-solo.md` exists. At trigger: PagerDuty schedule covers the next 4 weeks, escalation policy includes secondary + manager, every primary engineer has confirmed mobile contact tested.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: pager infrastructure is HR/process, not code; LLMs treat as out-of-scope. Solo-founder fallback documentation is also a non-obvious artifact that wouldn't appear in a generic on-call tutorial.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Engineering Book Ch. 11 ("Being On-Call") — Tier 1
- Site Reliability Workbook Ch. 8 ("On-Call") — Tier 1
- Google SRE Book: "Being On-Call" — <https://sre.google/sre-book/being-on-call/> — Tier 1

**8. Cross-references:**

- See also: Items 19, 22, 45.

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-3 days at trigger time.

<!-- ITEM-44 COMPLETE -->

### Item 45 — Documented on-call compensation policy

**Category:** Flag-and-Defer
**Triggers when:** rotation includes ≥2 engineers AND incidents page outside business hours regularly. Defer V1 with placeholder policy.

**1. What exactly:**
Written policy in `docs/oncall-comp.md` covering: time-off-in-lieu OR cash stipend per shift; explicit recognition that off-hour incidents extend work into personal time and are compensated (recovery hours, overtime, fixed shift-pay); incident-time tracking (time spent paged) → quarterly comp adjustment; mention in employment contract or offer letter. Defer V1 because solo founder is the company; revisit at trigger.

**2. Why mandatory eventually (failure mode):**
SRE Book Ch. 11 documents that unpaid on-call breeds resentment and degrades alert hygiene over time — engineers silently suppress alerts they shouldn't because "I'm not getting paid for this anyway". Clear comp policy converts on-call from a hidden cost to a tracked one and signals the company values reliability work. The defer is appropriate while solo (you can't pay yourself extra meaningfully) but becomes urgent the moment the company has employees on rotation.

**3. Minimum implementation:**

```markdown
# docs/oncall-comp.md (post-trigger)
## Coverage
Engineers in the primary on-call rotation are compensated as follows:
| Shift | Comp | Notes |
|---|---|---|
| Weekday business hours (09:00–18:00 local) | None (regular work) | |
| Weekday off-hours (18:00–09:00) | €100/week shift premium | Paid even if no pages |
| Weekend (Fri 18:00 – Mon 09:00) | €250/week shift premium | |
| Page during off-hours | 1 hour TOIL per page acked + actual time spent (capped 4h/page) | |
| Holiday on rotation | Double the shift premium + day-in-lieu | |
## Tracking
- Incident-time tracked per Item 25 (TTM); shift premium auto-paid via payroll
- TOIL claimed in HR system within 30 days of incident
## Limits
- No engineer rotates more than 1 week in 4
- Quarterly review (Item 5 cycle): if any engineer's incident-time > 8h/quarter, rotation rebalanced

## Solo-founder placeholder (V1)
"Founder is on-call 24/7 by definition; no comp accounting until first hire."
```

**4. Failure modes of the minimum implementation:**
Cash-only comp can normalize off-hours work as "fine because I'm paid"; pair with TOIL so the company actively returns time. Comp without rotation balance ($X/week regardless of incident load) under-compensates a heavy week and over-compensates a quiet one — track per-incident time too.

**5. Validation method:**
At trigger: `docs/oncall-comp.md` exists, signed by founder + HR/legal. Until trigger: placeholder section in the same file. Cross-check that PagerDuty schedule (Item 44) and comp policy reference each other.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: HR policy is far outside LLM-generated SRE artifacts; the link between Item 25 (TTD/TTM tracking) and comp accounting is non-obvious.

**7. Sources (≥2 Tier-1 primary):**

- Site Reliability Engineering Book Ch. 11 ("Being On-Call") — Tier 1
- Site Reliability Workbook Ch. 8 ("On-Call") — Tier 1
- Google SRE Workbook: "On-Call" — <https://sre.google/workbook/on-call/> — Tier 1

**8. Cross-references:**

- See also: Items 22, 25, 44.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 days at trigger; legal/HR review may extend.

<!-- ITEM-45 COMPLETE -->

### Item 46 — Observability stack independence from observed system

**Category:** Conditional
**Triggers when:** the product crosses the threshold where the observability platform is itself critical infrastructure — typically post-Series-A scale, ≥3 production services, an on-call rotation that depends on alerts to know an outage exists, or any deployment of a self-hosted Prometheus/Loki/Tempo/Grafana stack used for paging. Below this threshold (solo founder running a single service against hosted Sentry + uptime probe), the requirement collapses into Item 32 (synthetic external probe).

**1. What exactly:**
The observability stack — log aggregation, metrics scraping, trace storage, alerting routes, paging — MUST NOT share a fate-domain with the systems it observes. Concretely forbidden dependencies, each of which has appeared in a published outage:

- Prometheus running inside the same Kubernetes cluster that Prometheus scrapes, with no out-of-cluster fallback for "is the cluster alive".
- Alertmanager routing pages through the same Consul / etcd / service-discovery cluster that the application services use; one Consul outage takes down both apps and the channel that would have paged on apps.
- Grafana / log-search UI authenticating through the same identity provider whose outage you are trying to diagnose.
- Hosted observability vendor reached only via the same egress NAT / VPN / load balancer as production traffic.

Required pattern: a separate observability domain — a different Kubernetes cluster, a different cloud account, or a hosted SaaS (Datadog / Grafana Cloud / Honeycomb) — with its own independent paging path (Slack-via-PagerDuty integration, SMS gateway, or email-to-SMS) that does not transit production network egress. Layered on top: an **independent dead-man's-switch** — a second-vendor uptime monitor (UptimeRobot / BetterStack / hosted Pingdom) that pings (a) the product's public health URL AND (b) the primary observability stack's own health URL, and pages a separate phone number if either goes silent for >5 minutes. The DMS is the meta-observer; without it, "the observability stack itself failed silently" is an undetectable class of incident.

Architecturally the question to answer at design time is: **list every component on the failure path between "user impact begins" and "on-call phone rings"; remove from that path every component that is also on the failure path of the product itself**. If the lists overlap, that overlap is the circular dependency.

**2. Why mandatory (failure mode):**
Roblox October 2021 (73-hour outage): the published return-to-service write-up documents that Consul was used both as service discovery for application traffic and as the discovery layer for the telemetry pipeline that would have surfaced the Consul degradation. When Consul went into a streaming-replication pathology, the team simultaneously lost (a) the production cluster and (b) the diagnostics that would have pinpointed Consul as the culprit, extending TTD by hours and forcing physical-console debugging. Roblox's published lesson — that observability must observe the system from outside the system's failure domain — generalizes to every co-tenant pattern: Prometheus on the cluster it scrapes, alerting through the load balancer that's failing, dashboards behind the SSO that's broken. Without this item, the on-call rotation has no signal during the worst incidents — exactly when signal matters most. Google SRE Book Ch. 11 frames this as "the alerting pipeline is itself a service with its own SLO"; SRE Book Ch. 3 ("Embracing Risk") names independent observation as a precondition for any meaningful availability claim.

**3. Minimum implementation:**

```yaml
# infra/observability-cluster/k8s-context.yaml — Stack: separate K8s cluster (own AWS account)
# Production runs in account 1111 region eu-central-1; observability runs in account 2222 region eu-west-1.
apiVersion: v1
kind: Namespace
metadata:
  name: observability
  labels:
    fate-domain: observability   # invariant: never set this label on a production workload
---
apiVersion: monitoring.coreos.com/v1
kind: Prometheus
metadata:
  name: external-prom
  namespace: observability
spec:
  externalLabels:
    cluster: observability-eu-west-1
    account: "2222"
  remoteWrite: []
  # Scrape production via cross-account VPC peering + IAM-signed federation endpoint.
  # Production cluster does NOT scrape itself for paging-grade metrics.
  additionalScrapeConfigs:
    name: prod-federate
    key: prod-federate.yaml
```

```hcl
# terraform/dead-mans-switch.tf — independent uptime vendor on a separate plane
# Vendor #1 = primary observability (Grafana Cloud); Vendor #2 = DMS (BetterStack).
# Two vendors, two phone numbers, two payment methods, two DNS providers.

resource "betterstack_monitor" "product_health" {
  monitor_type   = "expected_status_code"
  url            = "https://api.example.com/livez"   # public, unauth, fast
  required_keyword = "live"
  call           = true
  sms            = true
  check_frequency = 60
  request_timeout = 10
  recovery_period = 60
  paused         = false
  # Page the on-call's PERSONAL phone, not the corporate PagerDuty (which depends on prod SSO).
  policy_id      = betterstack_escalation_policy.dms_personal.id
}

resource "betterstack_monitor" "observability_health" {
  monitor_type    = "expected_status_code"
  url             = "https://grafana.example.com/api/health"   # the primary obs vendor's own health
  required_keyword = "ok"
  call            = true
  sms             = true
  check_frequency = 60
  policy_id       = betterstack_escalation_policy.dms_personal.id
}

# Heartbeat from production INTO BetterStack: if no ping for 5 min, DMS pages.
# This catches "everything looks fine externally but our heartbeat job died".
resource "betterstack_heartbeat" "prod_alive" {
  name              = "prod-alive-heartbeat"
  period            = 300         # expected every 5 min
  grace             = 60
  call              = true
  policy_id         = betterstack_escalation_policy.dms_personal.id
}
```

```yaml
# infra/prod/k8s/heartbeat-cron.yaml — runs IN production, pings DMS OUT
apiVersion: batch/v1
kind: CronJob
metadata:
  name: dms-heartbeat
  namespace: production
spec:
  schedule: "*/2 * * * *"   # every 2 min
  jobTemplate:
    spec:
      template:
        spec:
          restartPolicy: OnFailure
          containers:
          - name: heartbeat
            image: curlimages/curl:8.6.0
            command:
              - sh
              - -c
              - |
                # Egress through DEFAULT route (no VPN, no proxy that could share fate with prod).
                curl --max-time 10 -fsS "https://uptime.betterstack.com/api/v1/heartbeat/${HEARTBEAT_TOKEN}"
            env:
            - name: HEARTBEAT_TOKEN
              valueFrom:
                secretKeyRef:
                  name: betterstack
                  key: heartbeat-token
```

```typescript
// scripts/audit-fate-domain.ts — CI check: enforce no shared dependencies
// Reads infra/dependency-manifest.yaml; fails build if any production component appears in observability path.
import fs from 'node:fs';
import yaml from 'js-yaml';

type Component = { name: string; depends_on: string[]; fate_domain: 'production' | 'observability' };
type Manifest  = { components: Component[] };

const m = yaml.load(fs.readFileSync('infra/dependency-manifest.yaml', 'utf8')) as Manifest;
const byName = new Map(m.components.map(c => [c.name, c]));

function transitiveDeps(name: string, seen = new Set<string>()): Set<string> {
  if (seen.has(name)) return seen;
  seen.add(name);
  const c = byName.get(name);
  if (!c) return seen;
  for (const d of c.depends_on) transitiveDeps(d, seen);
  return seen;
}

const pagingPath = m.components.filter(c => c.name.startsWith('paging-') || c.name === 'alertmanager');
let violations = 0;
for (const p of pagingPath) {
  const deps = transitiveDeps(p.name);
  for (const dep of deps) {
    const c = byName.get(dep);
    if (c && c.fate_domain === 'production') {
      console.error(`VIOLATION: paging component '${p.name}' depends on production component '${dep}'`);
      violations++;
    }
  }
}
process.exit(violations === 0 ? 0 : 1);
```

**4. Failure modes of the minimum implementation:**

- The "separate cloud account" pattern shares fate at the cloud-provider level — an AWS-wide control-plane outage takes both. For paranoia at the next tier, the DMS vendor (BetterStack) MUST be on a different cloud than primary observability (Grafana Cloud on AWS → BetterStack on a non-AWS backbone); this gets you cross-provider independence.
- Heartbeat-cron-from-production catches "production is silent" but not "production is degraded but still emitting heartbeats". Pair with external synthetic probes (Item 32) on actual user journeys, not just `/livez`.
- Two-vendor cost roughly doubles (~€100-300/month combined for a small product). Below the trigger this is not justified; above the trigger it is cheap insurance against the class of incident where TTD becomes "until a customer tweets".
- DNS shared fate: if both vendors authenticate against the same DNS provider (e.g., both rely on Route53 NS records for the company domain), DNS outage breaks both. Use vendor-managed subdomains for status URLs.
- Personal-phone routing creates SPOF on a single human; document a backup-human contact, but accept that DMS routing is "wake the founder", not "wake the rotation" — its job is to detect that the rotation system itself died.

**5. Validation method:**

- **Static:** `npm run audit-fate-domain` (the script above) runs in CI on every change to `infra/dependency-manifest.yaml`; PRs that introduce a paging-path → production-component edge fail.
- **Dynamic game day:** quarterly drill — block all egress from the production cluster to the primary observability vendor for 10 minutes (e.g., NetworkPolicy egress deny on the namespace). Verify (a) DMS heartbeat-loss alert fires on the secondary phone within ≤6 minutes, (b) the on-call can still log in to the secondary observability surface (DMS dashboard) to confirm "production is alive but obs is blind". Document outcome in the postmortem-template incident DB even though it's a planned exercise.
- **Architectural review checklist:** at every new-service review, ask "if this service is degraded, will the alert that tells us it's degraded still get through?" — recorded in the architectural-decision record (ADR).

**6. Why AI tools systematically miss this:**
Implicit-assumption gap. LLM-generated observability stacks are deployed as a Helm chart into the same Kubernetes cluster as the application — that's the canonical README example for kube-prometheus-stack, and it's the path the LLM has the most training data for. The meta-dependency ("the alerting pipeline depends on the cluster it's alerting about") is invisible without an explicit prompt that names the failure mode, because the dependency is structural, not in the code. LLMs also default to single-vendor configurations (one PagerDuty integration, one uptime vendor) because tutorials show one vendor at a time; the dead-man's-switch idiom — second vendor, second phone, second payment method — is a senior-SRE pattern from postmortem-driven engineering, not a tutorial pattern. Finally, LLMs treat "observability" as an additive concern (more dashboards = better) rather than a directional one (independent observation domains > more visibility from inside).

**7. Sources (≥2 Tier-1 primary):**

- Roblox: "Roblox Return to Service 10/28-10/31 2021" (postmortem) — <https://blog.roblox.com/2022/01/roblox-return-to-service-10-28-10-31-2021/> — Tier 1
- Site Reliability Engineering Book Ch. 6 ("Monitoring Distributed Systems") — Tier 1
- Site Reliability Engineering Book Ch. 3 ("Embracing Risk") — Tier 1
- Site Reliability Engineering Book Ch. 11 ("Being On-Call") — Tier 1
- AWS Builders Library: "Static stability using Availability Zones" — <https://aws.amazon.com/builders-library/static-stability-using-availability-zones/> — Tier 1

**8. Cross-references:**

- See also: Items 4 (multi-burn-rate alerts — same alerting pipeline whose independence this item enforces), 17 (alert-runbook discipline), 22 (incident command structure — assumes alerts arrived), 26 (liveness/readiness — the `/livez` endpoint that DMS pings), 32 (external synthetic probes — partially overlaps; Item 32 is the within-vendor synthetic probe, this item is the second-vendor independence layer above it), 44 (pager rotation — the rotation depends on the channel this item protects).
- Cross-file: `architect.md` Item 21 (bulkheads — same blast-radius concept applied to dependencies between application services), `devops.md` Item 38 (anti-affinity / topology spread — physical-layer independence for the application; this item is its observability-layer counterpart).

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks at the trigger boundary. Provisioning a second cloud account + separate Kubernetes cluster + cross-account VPC peering + Prometheus federation is 3-5 days of platform work; setting up the second uptime vendor + heartbeat cron is a day; the CI dependency-manifest is a half-day. The longer tail is the **organizational** retrofit — getting the on-call rotation to trust the secondary phone, getting payments approved for the second vendor, documenting the runbook for "primary observability is down". Plan a dedicated 1-week sprint at the trigger; do not attempt to retrofit during an incident.

<!-- ITEM-46 COMPLETE -->

### Item 47 — Region-staggered config and control-plane rollout

**Category:** Mandatory
**Triggers when:** always (any deploy automation that touches more than one region, including for single-region products that have a DR region)

**1. What exactly:**
Any change classified as **control-plane** (config push, agent update, sidecar update, daemonset image bump, feature-flag default flip, IAM/policy change, DNS change, certificate rotation, systemd unit change on every host) MUST roll out region-by-region with bake time between regions. Forbidden: a single CI job that pushes the change to all regions in parallel, even if the change is "trivial" or "config-only". The discipline is policy-enforced in the deploy pipeline, not left to operator judgement.

Concrete parameters:

- **Region order:** smallest-blast-radius region first (e.g., a low-traffic DR region), highest-blast-radius region last; order is fixed and codified, not picked per-deploy.
- **Bake time per region:** ≥30 minutes OR ≥1 full short-window burn-rate alert window from Item 4 (whichever is longer). For high-risk classes (kernel module, systemd unit, host agent), bake ≥2 hours.
- **Automated rollback trigger:** during bake, if any SLO burn-rate alert fires (Item 4), if RED metrics (Item 10) regress beyond a defined threshold, or if error-tracker (Item 41) sees a new-issue spike — the deploy halts AND auto-reverts the regions already rolled, then pages on-call. Manual continuation requires explicit ack.
- **Definition of done per region:** a green health window (no alert) of the bake duration, AND a smoke probe (Item 32) executed against that region's public surface returns 200, AND error budget for that region's SLO has not burned more than X% during the window.

The **"control-plane" classification** is itself part of the contract: a list maintained in `deploy-policy.yaml` that names which artifact classes trigger staggered rollout. New artifact classes default to staggered. Application-code changes already follow per-pod canary (Item 38) and are NOT what this item adds — this item closes the gap that pure-config changes ("just an agent update") have historically bypassed canary because they were treated as low-risk.

**2. Why mandatory (failure mode):**
Datadog March 2023 multi-region outage (~26 hours partial impact, multiple AWS regions affected): a routine systemd update was pushed to host agents in five regions simultaneously, broke the network plane on those hosts, and took down significant portions of Datadog's own control plane in parallel. Datadog's published RCA explicitly names "the change was rolled out to multiple regions at once" as the proximate cause of the multi-region nature of the impact — single-region rollout would have produced a single-region outage, detected and contained in the first bake window. The same pattern repeats across the industry: AWS S3 February 2017 (us-east-1 input typo cascaded because debug tooling ran across all regions), Cloudflare July 2019 (regex pushed globally in seconds), Facebook October 2021 (BGP config push + DNS lockout). The shared root cause is "global push of a control-plane change without staggering".

The asymmetry of this item is the reason it's Mandatory rather than Conditional: the cost of staggering is **30-90 minutes of additional deploy latency for control-plane changes**; the cost of not staggering is a multi-region outage whose mean impact in the published incidents is in the hours. Google SRE Book Ch. 8 ("Release Engineering") names canary-then-progressive-rollout as the only acceptable default; AWS Builders Library "Going faster with continuous delivery" makes the same case. Single-region products still need this once they have a DR region — the day you fail over to DR after pushing a broken config there in parallel, "we have a DR region" is no longer true.

**3. Minimum implementation:**

```hcl
# .github/deploy-policy.yaml — checked into repo, enforced by CI
# Classes that REQUIRE staggered region rollout:
control_plane_artifacts:
  - name: agent-daemonset
    bake_minutes: 120                  # high risk (every host)
  - name: sidecar-image
    bake_minutes: 60
  - name: feature-flag-default
    bake_minutes: 30
  - name: iam-policy
    bake_minutes: 60
  - name: dns-record
    bake_minutes: 30
  - name: systemd-unit
    bake_minutes: 120                  # Datadog-class
  - name: kernel-module
    bake_minutes: 240
region_order:                          # fixed; ordered by ascending blast radius
  - eu-west-3        # DR region, low traffic
  - us-east-2        # secondary
  - eu-central-1     # primary
auto_rollback:
  on_burn_rate_alert: true             # any Item-4 alert during bake
  on_error_spike_pct: 50               # >50% increase in new Sentry issues
  on_red_regression_pct: 20            # latency p99 +20% or error-rate +20%
```

```hcl
# infra/deploy/region-rollout.tf — Terraform driver for staggered control-plane changes
# Used for: agent daemonsets, IAM/role config, sidecars. Application code uses Argo/Spinnaker canary instead.

variable "artifact_class" { type = string }
variable "artifact_version" { type = string }

locals {
  policy = yamldecode(file("${path.root}/../../.github/deploy-policy.yaml"))
  art    = [for a in local.policy.control_plane_artifacts : a if a.name == var.artifact_class][0]
  bake_s = local.art.bake_minutes * 60
  regions = local.policy.region_order
}

resource "null_resource" "stagger" {
  for_each = { for idx, r in local.regions : r => idx }

  triggers = {
    region          = each.key
    artifact_class  = var.artifact_class
    artifact_version = var.artifact_version
    sequence_index  = each.value
  }

  # depends_on chain: each region depends on the previous one's bake-complete signal
  provisioner "local-exec" {
    command = <<EOT
      set -euo pipefail
      ./scripts/wait-for-prior-bake.sh "${each.value}" "${var.artifact_class}-${var.artifact_version}"
      ./scripts/apply-to-region.sh    "${each.key}" "${var.artifact_class}" "${var.artifact_version}"
      ./scripts/bake-and-watch.sh     "${each.key}" "${local.bake_s}" "${var.artifact_class}-${var.artifact_version}"
    EOT
  }
}
```

```bash
#!/usr/bin/env bash
# scripts/bake-and-watch.sh — invoked per region; halts pipeline if SLO/RED degrades during bake
# Usage: bake-and-watch.sh <region> <bake-seconds> <deploy-id>
set -euo pipefail
REGION="$1"; BAKE_S="$2"; DEPLOY_ID="$3"
START=$(date +%s)
END=$(( START + BAKE_S ))

while [[ $(date +%s) -lt $END ]]; do
  # Query Prometheus federation in the observability cluster for this region's burn-rate alerts.
  FIRING=$(curl -fsS \
    "https://prom.observability.example.com/api/v1/alerts?filter=region=${REGION}" \
    | jq -r '.data.alerts[] | select(.state=="firing") | select(.labels.severity=="page") | .labels.alertname')
  if [[ -n "$FIRING" ]]; then
    echo "REGION=$REGION BURN-RATE ALERT FIRING: $FIRING"
    ./scripts/auto-rollback.sh "$REGION" "$DEPLOY_ID"
    ./scripts/page-oncall.sh   "auto-rollback triggered: $REGION / $DEPLOY_ID / $FIRING"
    exit 1
  fi
  # Check RED-metric regression (latency p99 / error rate) versus 1h baseline before deploy.
  REGRESSION=$(./scripts/red-regression-check.sh "$REGION" "$DEPLOY_ID")
  if [[ "$REGRESSION" == "fail" ]]; then
    echo "REGION=$REGION RED REGRESSION DETECTED"
    ./scripts/auto-rollback.sh "$REGION" "$DEPLOY_ID"
    ./scripts/page-oncall.sh   "auto-rollback triggered: $REGION / $DEPLOY_ID / RED regression"
    exit 1
  fi
  sleep 60
done

echo "REGION=$REGION bake complete after ${BAKE_S}s — pipeline may proceed"
```

```typescript
// scripts/red-regression-check.ts — invoked by bake-and-watch
// Compares current 5-min RED window for a region to the 1h-pre-deploy baseline.
import { execSync } from 'node:child_process';

const region = process.argv[2];
const deployId = process.argv[3];

function prom(query: string): number {
  const url = `https://prom.observability.example.com/api/v1/query?query=${encodeURIComponent(query)}`;
  const r = JSON.parse(execSync(`curl -fsS "${url}"`).toString());
  return parseFloat(r.data.result[0]?.value?.[1] ?? 'NaN');
}

const errBaseline = prom(`avg_over_time(rate(http_requests_total{region="${region}",status=~"5.."}[5m])[1h:5m] offset 1h)`);
const errCurrent  = prom(`rate(http_requests_total{region="${region}",status=~"5.."}[5m])`);
const latBaseline = prom(`avg_over_time(histogram_quantile(0.99, rate(http_request_duration_seconds_bucket{region="${region}"}[5m]))[1h:5m] offset 1h)`);
const latCurrent  = prom(`histogram_quantile(0.99, rate(http_request_duration_seconds_bucket{region="${region}"}[5m]))`);

const errRegression = errBaseline > 0 ? (errCurrent - errBaseline) / errBaseline : 0;
const latRegression = latBaseline > 0 ? (latCurrent - latBaseline) / latBaseline : 0;

if (errRegression > 0.20 || latRegression > 0.20) {
  console.log('fail');
  process.exit(0);
}
console.log('ok');
```

**4. Failure modes of the minimum implementation:**

- Fixed region order means the first region is **always** the canary — operators may stop watching it once "it always passes". Rotate the order quarterly OR add an explicit "canary region" tag whose definition is rotation-aware (Item 22 incident-command's rotation pattern applied to deploy ordering).
- Bake time of 30-120 minutes lengthens the deploy cycle materially; under launch pressure teams will be tempted to add an `--emergency` flag that bypasses staggering. If that flag must exist (rare: e.g., active P0 mitigation), require two-person approval AND it pages immediately on use. A bypass with no audit trail erodes the discipline within months.
- RED-regression detection uses a 1h-pre-deploy baseline; if the deploy itself shifts what "normal" looks like (e.g., a config that changes the latency profile of a hot path by design), the check produces false positives. Tag known-baseline-shift deploys explicitly, which forces a human ack instead of auto-rollback.
- Single-region products with no DR region get no benefit from this item; flag at architecture review when a DR region is added — this is exactly the moment the discipline needs to land.
- Auto-rollback assumes the rollback path itself is healthy. Rollback that requires the broken control-plane to function fails closed. Test rollback path quarterly as part of the chaos-engineering primitives in Item 43.

**5. Validation method:**

- **Static:** PR check — any deploy job in `.github/workflows/` that touches an artifact in `deploy-policy.yaml`'s `control_plane_artifacts` list MUST invoke the `region-rollout` Terraform module; CI lint enforces this.
- **Dynamic:** quarterly game day — push a deliberately broken config (e.g., a feature flag that 500s on a non-critical endpoint) through the staggered pipeline; verify (a) the first region's bake-and-watch detects the regression within ≤5 minutes, (b) auto-rollback runs to completion, (c) on-call is paged with the deploy-ID in the message, (d) subsequent regions never receive the bad config.
- **Audit trail:** every control-plane deploy produces a record `deploys/2026-04-08T14:22Z-<artifact>-<version>.json` containing per-region timestamps and bake-windows; PR-review of postmortems checks this record for any incident attributed to a config push.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias. LLM-generated deploy automation favors a single CI job that loops over a `regions:` list and applies in parallel — fewer lines of YAML, simpler dependency graph, looks "DRY". Staggering requires an explicit dependency chain between regions, a wait-step, a watch-step, and a rollback-step — roughly 3x the orchestration code. Without an explicit prompt naming the failure mode, the LLM optimizes for code length and clarity, exactly the inverse of what the production constraint requires. Compounding this: the LLM treats "config push" and "agent update" as low-risk because in tutorials they're usually demonstrated on a single host or single cluster — the multi-region blast-radius dimension is invisible in the training data. Training-data underrepresentation also affects the auto-rollback trigger: tying region progression to burn-rate alerts (Item 4) is multi-burn-rate-alert vocabulary that exists in the SRE Workbook but not in popular CI/CD tutorials, so the LLM's default progressive-delivery code does not include it.

**7. Sources (≥2 Tier-1 primary):**

- Datadog: "Datadog On March 8, 2023" / public RCA — <https://www.datadoghq.com/blog/2023-03-08-multiregion-infrastructure-connectivity-issue/> — Tier 1
- Site Reliability Engineering Book Ch. 8 ("Release Engineering") — Tier 1
- Site Reliability Workbook Ch. 16 ("Canarying Releases") — Tier 1
- AWS Builders Library: "Going faster with continuous delivery" — <https://aws.amazon.com/builders-library/going-faster-with-continuous-delivery/> — Tier 1
- AWS Builders Library: "Automating safe, hands-off deployments" — <https://aws.amazon.com/builders-library/automating-safe-hands-off-deployments/> — Tier 1

**8. Cross-references:**

- See also: Items 4 (multi-burn-rate alerts — supplies the auto-rollback trigger signal), 10 (RED metrics — supplies the regression-detection signal), 22 (incident command — auto-rollback pages on-call who then takes IC), 25 (TTD/TTM — measures whether bake-and-watch is fast enough), 32 (synthetic probes — independent confirmation that the post-rollout region is serving traffic), 41 (error tracker — supplies new-issue-spike signal), 43 (chaos / game day — quarterly rollback drill validates this item), 46 (observability stack independence — the metrics this item queries must themselves arrive even when the rollout is broken).
- Cross-file: `devops.md` Item 38 (canary deploy — application-code analogue; this item closes the gap for *config / agent / control-plane* changes that bypass app-code canary), `devops.md` Item 39 (progressive delivery / feature-flag rollout — overlaps for the feature-flag class; this item is more general), `architect.md` Item 32 (multi-region active-active — the topology this item makes safe to operate).
- Conflicts with: none. Compatible with `devops.md` canary policy; this item is the superset that includes non-application-code artifacts.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 week to author and roll out to existing pipelines for a small product (≤5 control-plane artifact classes, ≤3 regions); 2-4 weeks for a mid-size product with a wider artifact catalog. Retrofit cost rises sharply once "global push" is the operator habit — the technical change is straightforward, but breaking the cultural reflex of "just push it everywhere, it's just a config" requires a postmortem driving the change. Cheaper to land Day 1 of multi-region than after the first multi-region incident.

<!-- ITEM-47 COMPLETE -->

<!-- WORKER COMPLETE -->

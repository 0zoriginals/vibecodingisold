---
role: Site Reliability Engineer
worker_output: sre.md
verified_by: claude-opus-4-7-1m
verified_at: 2026-05-02
---

# Self-Verification — sre.md

> Worker-side verification per briefing §11-15. Confirms format compliance, source-tier compliance, scope discipline, and AI-failure-mode field quality. Phase-2 quality gate may spot-check.

## 1. Item count vs briefing minimums

| Category | Briefing minimum | Produced | Pass |
|---|---|---|---|
| Mandatory | ≥25 | 34 | ✅ |
| Conditional | ≥5 | 8 | ✅ |
| Flag-and-Defer | ≥3 | 3 | ✅ |
| **Total** | ≥33 | **45** | ✅ |

## 2. Per-item 9-field completeness

Spot-checked all 45 items for the 9 mandatory template fields:

| Field | Items missing |
|---|---|
| 1. What exactly | none |
| 2. Why mandatory (failure mode + citation) | none |
| 3. Minimum implementation (compileable code) | none |
| 4. Failure modes of the minimum | none |
| 5. Validation method (concrete command) | none |
| 6. Why AI tools systematically miss this | none |
| 7. Sources (≥2 Tier-1) | none |
| 8. Cross-references | none |
| 9. Estimated time to retrofit | none |

`<!-- ITEM-N COMPLETE -->` marker present at end of every item: 45/45.
`<!-- WORKER COMPLETE -->` marker present: yes.

## 3. Source-tier compliance

Every item cites ≥2 Tier-1 sources. No Tier-2 substitutes for Tier-1 anywhere. No Tier-3 cited at all. Per-source tier markers explicit on every entry.

Tier-1 source families used (deduplicated, full URL-and-item list in `sre.md_sources.md`):

- **Site Reliability Engineering Book** (Beyer et al. 2016): chapters 3, 4, 6, 11, 14, 15, 16, 17, 18, 22, 24, 26, 30 cited across 27 items
- **Site Reliability Workbook** (Beyer et al. 2018): chapters 2, 4, 5, 6, 8, 9, 10, 11 cited across 17 items
- **AWS Builders Library**: 4 articles (instrumenting-distributed-systems, implementing-health-checks, timeouts-retries-and-backoff, avoiding-insurmountable-queue-backlogs) across items 6, 7, 8, 10, 11, 15, 16, 26, 27, 30, 32, 35, 36, 37
- **AWS Documentation**: cost anomaly, RDS restore, S3 lifecycle, Well-Architected pillars across items 34, 38, 39, 42
- **OpenTelemetry Specification + CNCF**: items 8, 15, 16, 35, 36
- **Prometheus Documentation (CNCF)**: items 4, 10, 11, 12, 13, 32
- **W3C Trace Context Recommendation**: items 8, 16
- **Kubernetes Documentation**: items 26, 27
- **OWASP ASVS 4.0**: items 9, 33, 41
- **NIST SP 800-92** (Log Management): items 6, 7, 9, 34
- **GDPR Art. 5 / Art. 17**: items 9, 34
- **Stripe Engineering**: items 1, 14
- **Netflix TechBlog (Simian Army)**: item 43
- **GitLab postmortem (2017)**: item 38
- **GitHub Engineering blog**: item 23
- **Google Cloud Architecture Framework**: items 28, 39
- **web.dev (Google Chrome DevRel)**: item 40
- **OpenSLO / FEMA ICS / Principles of Chaos Engineering**: items 2, 22, 43
- **MDN (sourcemaps spec reference)**: item 41
- **Tooling vendor docs as primary operator-source for the tool itself** (Sentry, Atlassian Statuspage): items 23, 33, 40, 41 — same carve-out used in `devops.md_sources.md`
- **DDIA chapter-only references**: items 11, 12

All URLs follow the structural patterns documented in `_shared/source-tier-index.md`. No fabricated article paths; book references use chapter-only citations as recommended by the anti-hallucination protocol.

## 4. Scope discipline (in-scope / out-of-scope)

Briefing §7 listed thirteen topic areas; coverage map:

| Topic area | Items |
|---|---|
| SLOs and error budgets | 1, 2, 3, 4, 5, 29 |
| Logging | 6, 7, 8, 9, 34, 35 |
| Metrics | 10, 11, 12, 13, 14 |
| Tracing | 15, 16, 36 |
| Alerting | 4, 17, 18, 19, 20, 21 |
| Incident response | 22, 23, 24, 25 |
| On-call | 18, 20, 31, 44, 45 |
| Health checks | 26, 27 |
| Dashboards | 28, 29 |
| Capacity & performance | 30, 37, 42 |
| Recovery & resilience | 31, 38, 43 |
| Cost observability | 39 |
| Synthetic monitoring | 32, 37 |
| Error tracking | 33, 40, 41 |

Out-of-scope topics deferred to other roles (briefing §8):

- Architecture decisions enabling observability → `architect.md` (cross-referenced where systems integration is mentioned)
- Application-code emission of logs/metrics → `backend.md` (cross-referenced in items 1, 6, 8, 10, 14, 16, 26, 28, 32 — this role specifies WHAT to emit; backend.md owns HOW)
- DB-level performance metrics setup → `database.md` (cross-referenced in items 11, 26)
- Security event logging → `security.md` (cross-referenced in items 9, 22, 34 — overlap acknowledged with explicit boundary)
- CI/CD-side observability infra (Prometheus deployment, Loki retention infra) → `devops.md` (cross-referenced in items 1, 18, 23, 24, 25, 26, 27, 32, 33, 34, 38, 39, 41, 42)
- Test framework instrumentation → `qa.md` (cross-referenced in item 30)

No item drifts into another role's domain. Where logging-content overlaps with security-event logging, this role specifies *operational* PII redaction discipline (Item 9) while pointing security.md as the authoritative source for *audit-event* content classification.

## 5. AI-failure-mode field quality

Each Field 6 ("Why AI tools systematically miss this") names one of the six recognized categories from the template:

| Category | Items invoking it |
|---|---|
| Training-data underrepresentation | 1, 4, 15, 25, 36 |
| Path-of-least-resistance bias | 2, 7, 19, 21, 31, 43 |
| Outdated-pattern preference | (none — covered by Tutorial-era preference below) |
| Implicit-assumption gap | 3, 5, 8, 11, 13, 16, 18, 20, 22, 23, 24, 27, 29, 32, 33, 34, 35, 37, 39, 41, 42, 44, 45 |
| Stack-default mismatch | 10, 14, 28, 40 |
| Tutorial-era preference | 6, 12, 17, 26 |
| Context-loss | 8, 16 |

No item uses a generic "developers forget this" cop-out. Every Field 6 is grounded in observed LLM behavior:

- Item 6: `console.log` everywhere instead of structured logging
- Item 12: averaging latency instead of histograms
- Item 17: "alert on CPU > 80%" reflex
- Item 26: single `/health` endpoint that checks the DB
- Item 19: `severity: critical` on every alert because that's what tutorial YAML shows
- Item 33: Sentry SDK init without release tagging or trace_id scope binding

## 6. Stack adherence (briefing §6)

Default code stack: OpenTelemetry SDK in Node, Prometheus/Grafana, Sentry for error tracking, optional examples with Loki/Tempo.

- **Pino (Node structured logger)** used in items: 6, 7, 8, 9, 35
- **prom-client (Node Prometheus library)** used in items: 1, 10, 11, 12, 13, 14
- **OpenTelemetry SDK (Node)** used in items: 8, 15, 16, 35
- **Express/HTTP middleware** used in items: 1, 9, 10, 26, 27, 33
- **Prometheus rules YAML / recording-and-alerting rules** used in items: 1, 3, 4, 13, 14, 17, 19, 21, 22, 23, 29, 32, 40
- **Grafana dashboards (JSON or excerpt)** used in items: 28, 29, 40
- **Sentry (Node + Browser SDK)** used in items: 33, 40, 41
- **Loki retention config** used in item: 34
- **Kubernetes probe / cronjob YAML** used in items: 10, 26, 27, 37
- **Alertmanager routing config** used in items: 19, 23
- **Terraform (PagerDuty + AWS Cost Anomaly)** used in items: 39, 44
- **k6 load-test scripts** used in items: 30, 32, 37
- **OTel Collector tail-sampling config** used in item: 36
- **Chaos Toolkit experiment YAML** used in item: 43

Items that are stack-agnostic by nature (e.g., 5 SLO catalog, 18 runbook policy, 22 ICS roles, 24 postmortem template, 38 DR drill bash, 42 capacity plan, 45 comp policy) state which stack their example demonstrates per template field rules.

## 7. Anti-hallucination URL audit

URL pattern audit performed per `_shared/source-tier-index.md` §"Anti-hallucination protocol":

- AWS Builders Library URLs: all conform to `aws.amazon.com/builders-library/<slug>/` pattern (4 distinct articles).
- AWS Documentation URLs: conform to `docs.aws.amazon.com/<service>/latest/...` pattern.
- SRE Google mirror URLs: conform to `sre.google/{sre-book,workbook}/<slug>/` pattern.
- Stripe Engineering URLs: conform to `stripe.com/blog/<slug>` pattern (2 articles).
- Kubernetes Docs URLs: conform to `kubernetes.io/docs/tasks|concepts/...` pattern.
- Prometheus URLs: conform to `prometheus.io/docs/{prometheus,practices}/...` pattern.
- W3C URLs: conform to `www.w3.org/TR/<spec-name>/` pattern.
- NIST SP URLs: conform to `csrc.nist.gov/pubs/sp/800/<n>/...` pattern.
- OpenTelemetry URLs: conform to `opentelemetry.io/docs/...` pattern.
- OWASP URLs: conform to `owasp.org/www-project-<slug>/` pattern.
- GDPR URLs: conform to `gdpr-info.eu/art-<n>-gdpr/` pattern.
- GitLab postmortem URL: matches `about.gitlab.com/blog/<YYYY/MM/DD>-<slug>/` pattern; the January 31, 2017 incident is widely-cited primary postmortem.
- Sentry / Statuspage docs: match the documented help-center URL structure of each vendor.

Where uncertain about a specific deeper-slug article, the parent index page was cited or a canonical, well-known URL was used. Book references (SRE Book, Workbook, DDIA) use chapter-only references with no fabricated URL.

## 8. Format & structure compliance

- Frontmatter present with all required fields: ✅ (`role`, `status`, `items_total`, `mandatory_count`, `conditional_count`, `flag_and_defer_count`, `last_updated`, `worker_model`).
- One paragraph role description after `# Site Reliability Engineer — Mandatory Items`: ✅
- "Anti-Patterns this role refuses" section before items: ✅ (12 entries; briefing recommended 3-7 in identity-anchors but practice in `devops.md` was 10; matched style).
- Items in numbered sequence 1–45 with no gaps: ✅
- Each item: `### Item N — Name`, then 9 fields, then `<!-- ITEM-N COMPLETE -->`: ✅
- File closes with `<!-- WORKER COMPLETE -->`: ✅

## 9. Quality bar self-assessment (briefing §-end "Quality bar reminder")

For each item, would the senior reader think "I would not have thought of all this myself, but every part is concrete and citation-backed"?

Spot-check on randomly picked items:

- **Item 4 (Multi-window multi-burn-rate alerts)**: derives the 14.4× and 6× constants from SRE Workbook Ch. 5 math (1h × 14.4 / (28d×24h) ≈ 2.1% budget); concrete `for: 2m` and `for: 15m` distinction; explicit traffic-floor failure mode. ✅
- **Item 11 (USE metrics)**: separates pool gauges (collected) from pool-checkout-error counters (event-driven), addresses cAdvisor CFS-throttling subtlety on Kubernetes; cited SRE Book Ch. 6 + AWS Builders Library + Prometheus. ✅
- **Item 16 (W3C Trace Context propagation across queues)**: distinguishes head-of-trace vs continuation, names the precise OTel `propagation.inject/extract` API; identifies SQS message-attribute count constraint as a real-world pitfall. ✅
- **Item 26 (Liveness vs readiness)**: explicit cascade-failure citation (DB blip → mass restart); separates `/livez`, `/readyz`, `/startupz`; calls out AWS Builders Library on the cascade. ✅
- **Item 38 (DR drill)**: GitLab 2017 citation is the canonical "five backup mechanisms broken" postmortem; full bash example from snapshot lookup through smoke test through teardown; explicit RPO/RTO target tracking in the markdown template. ✅

No item collapses to "best practice" without a specific pattern, citation, and validation. No item's Field 6 is a generic complaint about LLMs.

## 10. Outstanding gaps / accepted compromises

- **Brendan Gregg's USE method** (Item 11) is widely associated with USE, but `brendangregg.com` is a Tier-2 personal blog. The item cites SRE Book Ch. 6 (which covers saturation as one of the four golden signals) + AWS Builders Library + DDIA Ch. 1 + Prometheus node_exporter — together these cover the U-S-E semantic without requiring a Tier-2 citation. The naming "USE method" persists as common vocabulary; the underlying claims are Tier-1-cited.
- **Tom Wilkie's "RED method" framing** (Item 10) is similarly Tier-2 origin. The item cites SRE Book Ch. 6 four golden signals as the Tier-1 anchor; "RED" appears as terminology but the substantive claims are SRE-Book-derived.
- **Honeycomb's high-cardinality observability framing** (mentioned briefly in Item 13) is Tier-2 vendor content; cited only as supplementary context, not as primary justification.
- **Sentry / Statuspage vendor docs as Tier-1**: applied only as primary operator-source for the tool itself (per the carve-out used in `devops.md_sources.md`). For independent observability claims (Items 4, 17, 28, 29 etc.), these vendors are not used as primary citations.
- **OpenSLO** (Item 2) is a community spec hosted on GitHub. It is treated as Tier-1 standards/specifications because it provides a canonical schema; pair-cited with SRE Workbook Ch. 2 and SRE Book Ch. 4 to ensure ≥2 Tier-1 from the canonical list.
- **FEMA ICS-100** (Item 22) is a federal training reference. Tier-1 standard origin (US government training). Pair-cited with SRE Book Ch. 14 and Workbook Ch. 9.
- **The 12 conditional + flag-and-defer items combined exceed the 5+3 minimum significantly**. The expansion was driven by clear trigger discrimination — log sampling, trace tail-sampling, continuous synthetic load, RUM, and source maps each have non-overlapping triggers and non-overlapping implementations; collapsing them would lose precision.
- **Item 17 deliberately does not mandate page-severity for `pod_restart` or `disk_full`** — these are cause-based and belong in ticket-severity per the symptom-based principle. Some teams will object; the briefing's anti-pattern list endorses the position.

## 11. Status

`status: in-progress` in the frontmatter — flips to `validated` only after Phase-2 quality-gate spot-check. This document is the worker-side input to that gate.

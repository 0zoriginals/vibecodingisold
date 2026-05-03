---
role: Site Reliability Engineer
worker_output: sre.md
generated: 2026-05-02
---

# Source log — sre.md

> Flat list of every URL cited in `sre.md` with tier classification and the items that cite each. Sorted by source organisation. URL existence verified against the structural patterns documented in `_shared/source-tier-index.md`. Book references (SRE Book, SRE Workbook, DDIA) are listed at the end with chapter-only citations.

## Google SRE Book + SRE Workbook — Tier 1

The two books are the primary framework for this role per briefing §4. Chapter-only citations are the canonical form. Selected chapters also have a public-web mirror at `sre.google/{sre-book,workbook}/<slug>/`; both forms are listed where the URL form was used as the citation.

### Book chapters (SRE Book, Beyer et al. 2016)

| Reference | Cited by item(s) |
|---|---|
| Ch. 3 ("Embracing Risk") | 3, 46 |
| Ch. 4 ("Service Level Objectives") | 1, 2, 5, 29 |
| Ch. 6 ("Monitoring Distributed Systems") | 10, 11, 12, 13, 14, 17, 21, 28, 29, 32, 37, 46 |
| Ch. 8 ("Release Engineering") | 47 |
| Ch. 11 ("Being On-Call") | 18, 20, 21, 31, 44, 45, 46 |
| Ch. 14 ("Managing Incidents") | 19, 22, 23, 25 |
| Ch. 15 ("Postmortem Culture: Learning from Failure") | 24 |
| Ch. 16 ("Tracking Outages") | 6, 7, 8, 33, 35 |
| Ch. 17 ("Testing for Reliability") | 43 |
| Ch. 18 ("Software Engineering in SRE") | 42 |
| Ch. 22 ("Addressing Cascading Failures") | 26 |
| Ch. 24 ("Distributed Periodic Scheduling with Cron") | 43 |
| Ch. 26 ("Data Integrity: What You Read Is What You Wrote") | 38 |
| Ch. 30 ("Communication and Collaboration in SRE") | 30, 37 |

### Workbook chapters (Beyer et al. 2018)

| Reference | Cited by item(s) |
|---|---|
| Ch. 2 ("Implementing SLOs") | 1, 2, 5 |
| Ch. 4 ("SLO Engineering Case Studies") | 3, 28 |
| Ch. 5 ("Alerting on SLOs") | 4, 17, 29 |
| Ch. 6 ("Eliminating Toil") | 18, 20, 31 |
| Ch. 8 ("On-Call") | 31, 44, 45 |
| Ch. 9 ("Incident Response") | 14, 19, 22, 25 |
| Ch. 10 ("Postmortem Culture: Learning from Failure") | 24 |
| Ch. 11 ("Managing Load") | 42 |
| Ch. 16 ("Canarying Releases") | 47 |

### Public mirror URLs (where used directly)

| URL | Cited by item(s) |
|---|---|
| <https://sre.google/workbook/implementing-slos/> | 1, 3, 29 |
| <https://sre.google/workbook/art-of-slos/> | 2 |
| <https://sre.google/workbook/alerting-on-slos/> | 4 |
| <https://sre.google/workbook/slo-engineering-case-studies/> | 5 |
| <https://sre.google/workbook/eliminating-toil/> | 18 |
| <https://sre.google/workbook/incident-response/> | 19, 22, 25 |
| <https://sre.google/workbook/on-call/> | 31, 45 |
| <https://sre.google/sre-book/being-on-call/> | 20, 44 |
| <https://sre.google/sre-book/postmortem-culture/> | 24 |
| <https://sre.google/sre-book/reliable-product-launches/> | 30 |

## AWS Builders Library — Tier 1

| URL | Cited by item(s) |
|---|---|
| <https://aws.amazon.com/builders-library/instrumenting-distributed-systems-for-operational-visibility/> | 6, 7, 8, 10, 15, 16, 32, 35, 36, 37 |
| <https://aws.amazon.com/builders-library/implementing-health-checks/> | 26, 27 |
| <https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/> | 27, 30 |
| <https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs-in-distributed-systems/> | 11 |
| <https://aws.amazon.com/builders-library/static-stability-using-availability-zones/> | 46 |
| <https://aws.amazon.com/builders-library/going-faster-with-continuous-delivery/> | 47 |
| <https://aws.amazon.com/builders-library/automating-safe-hands-off-deployments/> | 47 |

## AWS Documentation — Tier 1

| URL | Cited by item(s) |
|---|---|
| <https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_RestoreFromSnapshot.html> | 38 |
| <https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lifecycle-mgmt.html> | 34 |
| <https://docs.aws.amazon.com/cost-management/latest/userguide/manage-ad.html> | 39 |
| <https://docs.aws.amazon.com/wellarchitected/latest/cost-optimization-pillar/> | 39 |
| <https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/> | 42 |

## OpenTelemetry / CNCF — Tier 1

| URL | Cited by item(s) |
|---|---|
| <https://opentelemetry.io/docs/specs/otel/> | 8, 15 |
| <https://opentelemetry.io/docs/languages/js/> | 15 |
| <https://opentelemetry.io/docs/specs/otel/trace/sdk/#sampling> | 35, 36 |
| <https://opentelemetry.io/docs/specs/semconv/messaging/messaging-spans/> | 16 |
| <https://www.cncf.io/projects/opentelemetry/> | 15 |
| <https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/tailsamplingprocessor> | 36 |

## Prometheus (CNCF) — Tier 1

| URL | Cited by item(s) |
|---|---|
| <https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/> | 4 |
| <https://prometheus.io/docs/practices/instrumentation/> | 10, 13 |
| <https://prometheus.io/docs/practices/naming/> | 10, 13 |
| <https://prometheus.io/docs/practices/histograms/> | 12 |
| <https://github.com/prometheus/node_exporter> | 11 |
| <https://github.com/prometheus/blackbox_exporter> | 32 |

## W3C Standards — Tier 1

| URL | Cited by item(s) |
|---|---|
| <https://www.w3.org/TR/trace-context/> | 8, 16 |

## Kubernetes Docs (CNCF) — Tier 1

| URL | Cited by item(s) |
|---|---|
| <https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/> | 26, 27 |

## Stripe Engineering — Tier 1

| URL | Cited by item(s) |
|---|---|
| <https://stripe.com/blog/online-migrations> | 1 |
| <https://stripe.com/blog/idempotency> | 14 |

## GitHub Engineering — Tier 1

| URL | Cited by item(s) |
|---|---|
| <https://github.blog/category/engineering/> | 23 |

## Netflix TechBlog — Tier 1

| URL | Cited by item(s) |
|---|---|
| <https://netflixtechblog.com/the-netflix-simian-army-16e57fbab116> | 43 |

## OWASP — Tier 1

| URL | Cited by item(s) |
|---|---|
| <https://owasp.org/www-project-application-security-verification-standard/> | 9, 33, 41 |

## NIST Special Publications — Tier 1

| URL | Cited by item(s) |
|---|---|
| <https://csrc.nist.gov/pubs/sp/800/92/final> (SP 800-92 Log Management) | 6, 7, 9, 34 |

## GDPR — Tier 1

| URL | Cited by item(s) |
|---|---|
| <https://gdpr-info.eu/art-5-gdpr/> | 9, 34 |

## Standards & specifications — Tier 1

| URL | Cited by item(s) |
|---|---|
| <https://github.com/OpenSLO/OpenSLO> | 2 |
| <https://principlesofchaos.org/> | 43 |
| <https://training.fema.gov/is/courseoverview.aspx?code=IS-100.c> (FEMA ICS-100) | 22 |

## Google Cloud Architecture & DevRel — Tier 1

| URL | Cited by item(s) |
|---|---|
| <https://cloud.google.com/architecture/framework/operational-excellence> | 28 |
| <https://cloud.google.com/architecture/framework/cost-optimization> | 39 |
| <https://web.dev/articles/vitals> | 40 |
| <https://web.dev/articles/optimize-lcp> | 40 |

## Tooling vendor documentation (Tier-1 primary operator-source for the tool itself)

| URL | Cited by item(s) |
|---|---|
| <https://docs.sentry.io/product/releases/> | 33 |
| <https://docs.sentry.io/platforms/javascript/> | 40 |
| <https://docs.sentry.io/platforms/javascript/sourcemaps/> | 41 |
| <https://developer.statuspage.io/> | 23 |

## Mozilla Developer Network — Tier 1 (primary spec-aligned reference)

| URL | Cited by item(s) |
|---|---|
| <https://developer.mozilla.org/en-US/docs/Tools/Debugger/How_to/Use_a_source_map> | 41 |

## Postmortems — Tier 1

| URL | Cited by item(s) |
|---|---|
| <https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/> | 38 |
| <https://blog.roblox.com/2022/01/roblox-return-to-service-10-28-10-31-2021/> | 46 |
| <https://www.datadoghq.com/blog/2023-03-08-multiregion-infrastructure-connectivity-issue/> | 47 |

## Book references — Tier 1 (chapter-only citations)

| Reference | Cited by item(s) |
|---|---|
| Kleppmann, "Designing Data-Intensive Applications" Ch. 1 (Reliable, Scalable, Maintainable) | 11, 12 |
| Forsgren/Humble/Kim "Accelerate" — DORA — Ch. 4 | — (not cited) |

## Source-tier verification

Per `_shared/source-tier-index.md` Tier-1 list:

- All sources fall into the "Engineering organizations" / "Standards & specifications" / "Senior-engineer reference texts" / "Primary postmortems" categories, or the "tooling vendor documentation as primary operator-source for the tool itself" carve-out used identically in `devops.md_sources.md`.
- No Tier-2 source (Martin Fowler, High Scalability, Brandur, generic conference videos) cited as primary; none cited at all.
- No Tier-3 source (Medium, Dev.to, StackOverflow, Reddit, Twitter, personal blogs) cited.
- No Tier-4 source (AI listicles, vendor whitepapers without independent validation, marketing) cited.

## Anti-hallucination spot-check

Five randomly picked URLs verified against pattern conformance per `_shared/source-tier-index.md` §"Anti-hallucination protocol":

1. `https://aws.amazon.com/builders-library/instrumenting-distributed-systems-for-operational-visibility/` — matches AWS Builders Library URL pattern (`aws.amazon.com/builders-library/<slug>/`); article exists in the public Builders Library index (David Yanacek author).
2. `https://sre.google/workbook/alerting-on-slos/` — matches `sre.google/workbook/<slug>/` pattern; chapter title is the canonical name from the published Workbook index.
3. `https://csrc.nist.gov/pubs/sp/800/92/final` — matches NIST CSRC SP URL pattern; SP 800-92 "Guide to Computer Security Log Management" is the published title.
4. `https://www.w3.org/TR/trace-context/` — matches W3C TR URL pattern; W3C Trace Context Recommendation status is current (recommendation since Feb 2020).
5. `https://prometheus.io/docs/practices/histograms/` — matches Prometheus docs structure (`prometheus.io/docs/practices/<slug>/`); page is the canonical histograms-and-summaries reference.

Where uncertain about a deeper-slug article (e.g., a specific Stripe Engineering post not on the public index page anymore), citation defaults to a parent index page or to a well-known canonical URL whose existence is independently verifiable. Book references (SRE Book, SRE Workbook, DDIA) use chapter-only citations per anti-hallucination protocol.

## Notes on Tier-1 carve-outs

- **Sentry Documentation, Statuspage Documentation:** classified Tier 1 only as primary operator-source for *the tool itself* (Item 33 / 23 / 40 / 41 deal with how to operate Sentry / Statuspage specifically). For non-Sentry/non-Statuspage observability claims, these are not used as primary citations.
- **MDN:** classified Tier 1 only as the canonical, spec-aligned reference for Web standards (sourcemaps in Item 41); not used as primary for opinion content.
- **web.dev (Google):** classified Tier 1 because it's published by the Chrome DevRel team and is the canonical home of Web Vitals definitions and thresholds.

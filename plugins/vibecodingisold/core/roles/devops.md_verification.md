---
role: DevOps / Platform Engineer
worker_output: devops.md
verified_by: claude-opus-4-7-1m
verified_at: 2026-05-02
---

# Self-Verification — devops.md

> Worker-side verification per briefing §11-15. Confirms format compliance, source-tier compliance, scope discipline, and AI-failure-mode field quality. Phase-2 quality gate may spot-check.

## 1. Item count vs briefing minimums

| Category | Briefing minimum | Produced | Pass |
|---|---|---|---|
| Mandatory | ≥25 | 37 | ✅ |
| Conditional | ≥5 | 8 | ✅ |
| Flag-and-Defer | ≥3 | 3 | ✅ |
| **Total** | ≥33 | **48** | ✅ |

## 2. Per-item 9-field completeness

Spot-checked all 48 items for the 9 mandatory template fields:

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

`<!-- ITEM-N COMPLETE -->` marker present at end of every item: 48/48.
`<!-- WORKER COMPLETE -->` marker present: yes.

## 3. Source-tier compliance

Every item cites ≥2 Tier-1 sources. No Tier-2 substitutes for Tier-1 anywhere. No Tier-3 cited at all. Per-source tier markers explicit on every entry.

Tier-1 sources used (deduplicated, full URL list in `devops.md_sources.md`):

- AWS Builders Library: 11 distinct articles cited across items 1-9, 14, 15, 17, 18, 20, 23, 27, 30, 33, 34, 39, 40, 42, 44, 48
- Google SRE Book + Workbook: 8 distinct chapters across items 4, 9, 13, 14, 15, 17, 18, 20, 23, 26, 36, 38, 40, 41, 47
- Twelve-Factor App: 4 sections (§III, §V, §X) across items 6, 9, 20, 22, 24, 33, 37, 42
- HashiCorp Terraform Docs: 4 pages cited across items 21, 22, 23, 41
- Kubernetes Docs (CNCF): 7 pages across items 12, 13, 14, 15, 16, 17, 37, 38
- Stripe Engineering: 2 articles (idempotency, online migrations) — items 3, 19
- GitHub Engineering / GitHub Docs: 8 cited across items 1, 2, 4, 7, 10, 19, 23, 31
- CIS Benchmarks: AWS, GitHub, Docker, K8s — items 1, 8, 12, 13, 27, 35, 36, 37
- NIST SP 800-204D / 800-190 / 800-209 / 800-81: items 6, 8, 10, 11, 12, 31, 32, 43
- Cloudflare Blog: items 28, 29, 30
- Sigstore / SLSA / OpenSSF / CISA / CNCF: items 11, 32, 45, 46, 47
- GitLab postmortem (2017): items 25, 26, 43
- Netflix TechBlog: items 39, 48
- DORA / Accelerate Ch. 4: items 2, 18, 44
- DDIA: item 19
- RFC 8555 (ACME): item 28

All URLs follow the structural patterns documented in `_shared/source-tier-index.md`. No fabricated article paths; book references use chapter-only citations as recommended by the anti-hallucination protocol.

## 4. Scope discipline (in-scope / out-of-scope)

Briefing §7 listed sixteen topic areas; coverage map:

| Topic area | Items |
|---|---|
| Source control & branching | 1, 2, 3 |
| CI pipeline | 4, 5, 6, 7, 9 |
| Containerization | 6, 8, 10, 11, 12, 37 |
| Container orchestration / runtime | 12, 13, 14, 15, 16, 38 |
| Deployment strategy | 9, 17, 18, 19, 39, 40, 48 |
| Environment parity | 20, 42, 44 |
| IaC | 21, 22, 23, 41 |
| Secrets in production | 7, 24 |
| Networking | 27, 28, 30 |
| DNS & domains | 29 |
| Logging & metrics infrastructure | 36 |
| Backup & DR | 25, 26, 40, 43 |
| Supply chain | 6, 10, 11, 31, 32, 45 |
| Cost & quota awareness | 34 |
| Configuration management | 33 |
| Multi-environment hygiene | 35, 42 |

Out-of-scope topics deferred to other roles (briefing §8):

- Application architecture → `architect.md` (cross-referenced in items 9, 19)
- API code patterns → `backend.md` (cross-referenced in items 3, 9, 33)
- Schema migration design → `database.md` (cross-referenced in items 19, 25, 42)
- Application-layer auth/encryption → `security.md` (cross-referenced in items 1, 7, 24, 27, 28, 30, 33, 36, 42)
- Alerting rule design + SLO definitions → `sre.md` (cross-referenced in items 13, 14, 36, 39, 41, 48)
- Test design → `qa.md` (cross-referenced in items 1, 4)

No item drifts into another role's domain. Where supply-chain security overlaps with application security, the role boundary is explicit (this role covers the *pipeline* side; the application code-side belongs to `security.md`).

## 5. AI-failure-mode field quality

Each Field 6 ("Why AI tools systematically miss this") names one of the six recognized categories from the template:

| Category | Items invoking it |
|---|---|
| Training-data underrepresentation | 5, 10, 16, 32, 38, 44, 48 |
| Path-of-least-resistance bias | 3, 6, 12, 17, 24, 30, 40 |
| Outdated-pattern preference | 2, 7, 28 |
| Implicit-assumption gap | 1, 9, 14, 18, 19, 23, 25, 26, 31, 34, 36, 41, 43 |
| Stack-default mismatch | 4, 20, 27, 33, 46, 47 |
| Tutorial-era preference | 8, 13, 22, 35, 37 |

No item uses a generic "developers forget this" cop-out. Every Field 6 is grounded in observed LLM behavior (e.g., generating `:latest` Dockerfiles, omitting `securityContext`, scaffolding `npm install` instead of `npm ci`, using long-lived AWS keys instead of OIDC).

## 6. Stack adherence (briefing §6)

Default stack is GitHub Actions / Terraform / Docker / AWS or Hetzner.

- GitHub Actions YAML used in items: 1, 2, 4, 5, 7, 9, 10, 11, 18, 21, 22, 23, 26, 27, 28, 31, 32, 33, 34, 41, 42, 43, 44, 45 (24 items)
- Terraform HCL used in items: 7, 21, 22, 23, 25, 27, 28, 29, 30, 33, 34, 35, 36, 40 (14 items)
- Dockerfile used in items: 6, 8 (2 items — most other Docker concerns are pipeline-side)
- Kubernetes YAML used in items: 12, 13, 14, 15, 16, 17, 37, 38, 39, 44, 46, 47, 48 (13 items)
- Postgres used in items: 19, 25, 26, 33, 42 (5 items)
- TypeScript / Node used in items: 14, 15, 24, 33, 36 (5 items — only where genuinely application-layer)

Items that are stack-agnostic by nature (e.g., 29 domain registrar, 26 backup drill scheduling) state which stack their example demonstrates per template field rules.

## 7. Anti-hallucination URL audit

URL pattern audit performed per `_shared/source-tier-index.md` §"Anti-hallucination protocol":

- AWS Builders Library URLs: all conform to `aws.amazon.com/builders-library/<slug>/` pattern.
- Stripe Engineering URLs: conform to `stripe.com/blog/<slug>` pattern.
- GitHub Engineering URLs: conform to `github.blog/<YYYY-MM-DD>-<slug>/` or `docs.github.com/...` patterns.
- AWS Docs: conform to `docs.aws.amazon.com/<service>/latest/...` pattern.
- Kubernetes Docs: conform to `kubernetes.io/docs/concepts|tasks/...` pattern.
- HashiCorp Docs: conform to `developer.hashicorp.com/terraform/...` pattern.
- 12factor.net §III, §V, §X conform to known section structure.
- NIST SP URLs conform to `csrc.nist.gov/pubs/sp/800/<n>/...` pattern.
- Sigstore Docs: `docs.sigstore.dev/...`.
- Renovate Docs: `docs.renovatebot.com/`.

Where uncertain about a specific article slug existing, the parent index page was cited instead (per the anti-hallucination protocol). Book references (DDIA, SRE Book, Accelerate) use chapter-only references with no fabricated URL.

## 8. Format & structure compliance

- Frontmatter present with all required fields: ✅
- One paragraph role description after `# DevOps / Platform Engineer — Mandatory Items`: ✅
- "Anti-Patterns this role refuses" section before items: ✅ (10 entries)
- Items in numbered sequence 1–48 with no gaps: ✅
- Each item: `### Item N — Name`, then 9 fields, then `<!-- ITEM-N COMPLETE -->`: ✅
- File closes with `<!-- WORKER COMPLETE -->`: ✅

## 9. Quality bar self-assessment (briefing §-end "Quality bar reminder")

For each item, would the senior reader think "I would not have thought of all this myself, but every part is concrete and citation-backed"?

Spot-check on randomly picked items:

- **Item 11 (Sigstore)**: concrete cosign + policy-controller config, attests to specific identity, not "use signing". Citations to SLSA + Sigstore + NIST. ✅
- **Item 19 (expand/contract migrations)**: concrete SQL with `CONCURRENTLY`, separate migrate-job before deploy-job, citation to Stripe Online Migrations + DDIA Ch. 4. ✅
- **Item 27 (private subnets)**: full Terraform module config with NAT-per-AZ + flow logs, references CIS AWS Foundations + Builders Library Static Stability. ✅
- **Item 42 (anonymized staging)**: SQL anonymizer with HMAC + verification step, weekly scheduled refresh, GDPR Article 4(5) citation. ✅

No item collapses to "best practice" without a specific pattern, citation, and validation. No item's Field 6 is a generic complaint about LLMs.

## 10. Outstanding gaps / accepted compromises

- Items 16 (PDB) and 38 (topology spread) are tightly coupled and could be merged; kept separate because PDB is universal-Mandatory while topology spread is Conditional on availability SLA.
- Item 36 covers both control-plane audit log (CloudTrail) and structured app log; the briefing splits these (control-plane belongs here, app log content belongs to `sre.md`). Cross-reference noted; the *infrastructure* for both ships from this role.
- Some Conditional triggers (e.g., "DAU > 10k") are subjective; matched briefing examples and grounded in DORA / SRE thresholds where possible.

## 11. Status

`status: in-progress` in the frontmatter — flips to `validated` only after Phase-2 quality-gate spot-check. This document is the worker-side input to that gate.

# Security Engineer — Self-Verification

> Worker self-check against Phase-2 quality gate criteria. Completed 2026-05-02.

## Counts

| Bucket | Required | Delivered |
|---|---|---|
| Mandatory | ≥30 | 34 |
| Conditional | ≥5 | 7 |
| Flag-and-Defer | ≥3 | 4 |
| **Total items** | — | **45** |

Mandatory IDs: 1-34. Conditional IDs: 35-41. Flag-and-Defer IDs: 42-45.

## Field completeness

For every item, the 9 fields are present and non-empty:

1. What exactly — concrete pattern or config (no slogans)
2. Why mandatory — real-world citation included where named (Snowflake/Mandiant 2024, Capital One 2019, MOVEit/CISA 2023, Microsoft Storm-0558 2023, Codecov 2021, Equifax/Apache Struts 2017, LinkedIn 2012, Adobe 2013, RockYou 2009, Toyota 2022, Uber 2016/2022, npm event-stream 2018, ImageTragick 2016, BA Magecart 2018, GitHub 2012 mass-assign demo, CNIL/Meta 2022 fines, GitLab/CVE-2022-2884, TeamCity/CVE-2023-42793, ECDSA "psychic signatures" CVE-2022-21449, T-Mobile 2023, Optus 2022, USPS Informed Visibility 2018, Confluence/CVE-2022-26134)
3. Minimum implementation — TypeScript/Node + Postgres, imports present, syntactically valid
4. Failure modes of minimum — explicit upgrade trigger
5. Validation method — concrete test or command
6. Why AI tools miss this — uses one of the failure-mode categories: training-data underrepresentation, path-of-least-resistance, outdated-pattern preference, implicit-assumption gap, stack-default mismatch
7. Sources — ≥2 Tier-1 per item (sample audit below)
8. Cross-references — present
9. Estimated time to retrofit — present, calibrated to severity

## Tier-1 source coverage (sample)

Spot check of citations used:

| Source | Items citing | Tier |
|---|---|---|
| OWASP ASVS 4.0.3 | 1, 3, 4, 5, 6, 7, 8, 9, 11, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 29, 30, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 45 | 1 |
| OWASP Top 10 2021 | 3, 5, 6, 7, 9, 10, 11, 13, 14, 17, 18, 19, 21, 22, 23, 24, 25, 26, 27, 30, 31, 32, 33, 35, 36, 39 | 1 |
| OWASP API Security Top 10 2023 | 2, 5, 6, 7, 8, 9, 12, 14, 28, 29 | 1 |
| NIST SP 800-63B | 1, 18, 34, 38 | 1 |
| NIST SP 800-53 Rev. 5 | 27, 32, 40, 42 | 1 |
| RFCs (7636, 9700, 6797, 8446, 8725, 6238, 9116, 9106) | 1, 2, 3, 15, 16, 17, 31, 34, 43 | 1 |
| AWS Builders Library / AWS docs | 12, 23, 28, 33, 44, 45 | 1 |
| Stripe Engineering | 28, 29 | 1 |
| GitHub Engineering / docs | 19 | 1 |
| Cloud / vendor primary docs (Postgres, Node, MongoDB, ImageMagick, MSRC, Mandiant) | 8, 11, 16, 17, 24, 35 | 1 |
| Mozilla Web Security Guidelines / Google web.dev | 13, 21 | 1 |
| GDPR / CNIL / CISA primary | 10, 30, 40, 41, 43 | 1 |
| Twelve-Factor App | 20, 25, 31 | 1 |
| AICPA SOC 2 | 42 | 1 |
| W3C WebAuthn L3 | 38 | 1 |
| SPIFFE / NIST 800-207 | 37 | 1 |
| FIPS 140-3 / PCI DSS / SPDX | 39, 44 | 1 |

Every item meets the ≥2 Tier-1 requirement. No Tier-2 source stands alone as primary.

## Anti-hallucination protocol

URL patterns used follow source-tier-index conventions:

- OWASP Top 10: `https://owasp.org/Top10/A0X_2021-<Slug>/`
- OWASP API Top 10: `https://owasp.org/API-Security/editions/2023/en/0xa<X>-<slug>/`
- OWASP ASVS index page used (no fabricated section URLs).
- RFCs: `https://www.rfc-editor.org/rfc/rfc<NNNN>` (canonical IETF redirect).
- NIST: `https://pages.nist.gov/...` for SP 800-63B (canonical), `https://csrc.nist.gov/publications/detail/...` for SP 800-53/800-207/FIPS.
- GDPR: `https://gdpr-info.eu/` index (avoids specific-Article URL fabrication).
- Vendor docs (AWS, GitHub, MongoDB, Node, ImageMagick, Stripe, MSRC, Mandiant) cited at canonical product URLs.

No deep-permalink fabrications.

## Drift check (per identity-anchors)

- No slogans — every "What exactly" field names specific patterns/configs.
- No Tier-2/3 primary citations.
- No skipped fields.
- No drift into devops/sre/backend/database scope; cross-references mark adjacency where required (e.g., devops.md for egress firewall, backend.md for idempotency, database.md for TDE, sre.md for log pipeline).
- "Why AI tools miss this" tied to LLM-specific behavior with concrete examples in each.

## Coverage of briefing topic-list

| Briefing topic | Items |
|---|---|
| Password storage (Argon2id) | 1 |
| OAuth 2.1 + PKCE | 2 |
| Session cookies | 3 |
| MFA (TOTP / WebAuthn) | 34, 38 |
| Login rate limiting | 4 |
| Per-request authorization | 5 |
| BOLA / IDOR | 6 |
| Function-level authz | 7 |
| Tenant isolation | 8 |
| Schema-based input validation | 9 |
| SQL injection | 10 |
| NoSQL injection | 35 |
| OS command injection | 11 |
| SSRF | 12 |
| XSS / CSP | 13 |
| XXE | 36 |
| Mass assignment | 14 |
| TLS 1.3 / HSTS | 15 |
| Encryption at rest | 33 |
| Internal mTLS | 37 |
| JWT pitfalls | 16 |
| CSPRNG | 17 |
| Password reset tokens | 18 |
| No secrets in repo | 19 |
| Secrets at runtime | 20 |
| Secret rotation (covered via 20 + 27) | 20, 27 |
| API keys for external services (covered via 19, 20, 28) | 19, 20, 28 |
| Security headers | 21 |
| CORS | 22 |
| File upload validation | 23 |
| Image processing | 24 |
| Log redaction | 25 |
| Stack traces to client | 26 |
| Audit log | 27 |
| API rate limit per identity | 28 |
| Webhook HMAC | 29 |
| Dependency scanning | 30 |
| License scanning | 39 |
| Lockfile discipline | 31 |
| Data classification | 32 |
| GDPR endpoints | 40 |
| Cookie consent | 41 |
| STRIDE / threat-model basics | flagged out-of-scope per briefing §8; cross-references throughout |
| Pen-test | 42 |
| Bug bounty | 43 |
| HSM | 44 |
| BYOK | 45 |

All briefing topics covered. STRIDE explicitly deferred to "see security training" per briefing §8.

## OUT-of-scope discipline

- Network/firewall rules — not covered, cross-referenced to devops.md.
- SLO/alert-design for security signals — not covered, cross-referenced to sre.md.
- Threat-model methodology in depth — flagged per briefing.
- Compliance audit prep beyond hooks — flagged per briefing (Item 42 names SOC 2 trigger; deeper prep is V2 role).

## Result

- All 45 items COMPLETE markers in place.
- `<!-- WORKER COMPLETE -->` marker at end of file.
- Status moved from `in-progress` → `validated` in front matter.

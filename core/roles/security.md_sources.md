# Security Engineer — Source Log

> Flat list of every cited URL with tier classification. Generated from `core/roles/security.md`. Maintained alongside item edits.

## Tier 1 — Primary

### OWASP standards & specifications
- OWASP Application Security Verification Standard (ASVS) 4.0.3 — https://owasp.org/www-project-application-security-verification-standard/
- OWASP Top 10 2021, A01 Broken Access Control — https://owasp.org/Top10/A01_2021-Broken_Access_Control/
- OWASP Top 10 2021, A02 Cryptographic Failures — https://owasp.org/Top10/A02_2021-Cryptographic_Failures/
- OWASP Top 10 2021, A03 Injection — https://owasp.org/Top10/A03_2021-Injection/
- OWASP Top 10 2021, A04 Insecure Design — https://owasp.org/Top10/A04_2021-Insecure_Design/
- OWASP Top 10 2021, A05 Security Misconfiguration — https://owasp.org/Top10/A05_2021-Security_Misconfiguration/
- OWASP Top 10 2021, A06 Vulnerable and Outdated Components — https://owasp.org/Top10/A06_2021-Vulnerable_and_Outdated_Components/
- OWASP Top 10 2021, A07 Identification and Authentication Failures — https://owasp.org/Top10/A07_2021-Identification_and_Authentication_Failures/
- OWASP Top 10 2021, A08 Software and Data Integrity Failures — https://owasp.org/Top10/A08_2021-Software_and_Data_Integrity_Failures/
- OWASP Top 10 2021, A09 Security Logging and Monitoring Failures — https://owasp.org/Top10/A09_2021-Security_Logging_and_Monitoring_Failures/
- OWASP Top 10 2021, A10 Server-Side Request Forgery — https://owasp.org/Top10/A10_2021-Server-Side_Request_Forgery_(SSRF)/
- OWASP Top 10 2017, A04 XML External Entities — https://owasp.org/www-project-top-ten/2017/A4_2017-XML_External_Entities_(XXE)
- OWASP API Security Top 10 2023, API1 BOLA — https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/
- OWASP API Security Top 10 2023, API2 Broken Authentication — https://owasp.org/API-Security/editions/2023/en/0xa2-broken-authentication/
- OWASP API Security Top 10 2023, API3 Object Property Level Authorization — https://owasp.org/API-Security/editions/2023/en/0xa3-broken-object-property-level-authorization/
- OWASP API Security Top 10 2023, API4 Unrestricted Resource Consumption — https://owasp.org/API-Security/editions/2023/en/0xa4-unrestricted-resource-consumption/
- OWASP API Security Top 10 2023, API5 Function Level Authorization — https://owasp.org/API-Security/editions/2023/en/0xa5-broken-function-level-authorization/
- OWASP API Security Top 10 2023, API7 SSRF — https://owasp.org/API-Security/editions/2023/en/0xa7-server-side-request-forgery/
- OWASP API Security Top 10 2023, API8 Security Misconfiguration — https://owasp.org/API-Security/editions/2023/en/0xa8-security-misconfiguration/

### NIST
- NIST SP 800-63B Digital Identity Guidelines — https://pages.nist.gov/800-63-3/sp800-63b.html
- NIST SP 800-53 Rev. 5 Security and Privacy Controls — https://csrc.nist.gov/publications/detail/sp/800-53/rev-5/final
- NIST SP 800-207 Zero Trust Architecture — https://csrc.nist.gov/publications/detail/sp/800-207/final
- NIST SP 800-57 Part 1 Rev. 5 Key Management — https://csrc.nist.gov/publications/detail/sp/800-57-part-1/rev-5/final
- NIST FIPS 140-3 — https://csrc.nist.gov/publications/detail/fips/140/3/final

### IETF RFCs
- RFC 6238 (TOTP) — https://www.rfc-editor.org/rfc/rfc6238
- RFC 6265 (HTTP State Management) — https://www.rfc-editor.org/rfc/rfc6265
- RFC 6797 (HSTS) — https://www.rfc-editor.org/rfc/rfc6797
- RFC 7636 (PKCE) — https://www.rfc-editor.org/rfc/rfc7636
- RFC 8446 (TLS 1.3) — https://www.rfc-editor.org/rfc/rfc8446
- RFC 8725 (JWT BCP) — https://www.rfc-editor.org/rfc/rfc8725
- RFC 9106 (Argon2 KDF) — https://www.rfc-editor.org/rfc/rfc9106
- RFC 9116 (security.txt) — https://www.rfc-editor.org/rfc/rfc9116
- RFC 9700 (OAuth 2.0 Security BCP) — https://www.rfc-editor.org/rfc/rfc9700

### Vendor primary documentation (operator-authored)
- AWS EC2 User Guide — Use IMDSv2 — https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-IMDS-use-IMDSv2.html
- AWS S3 User Guide — Block Public Access — https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html
- AWS KMS Cryptographic Details — https://docs.aws.amazon.com/kms/latest/cryptographic-details/intro.html
- AWS KMS Developer Guide — Cross-account key policies — https://docs.aws.amazon.com/kms/latest/developerguide/key-policies.html
- AWS CloudHSM User Guide — https://docs.aws.amazon.com/cloudhsm/latest/userguide/introduction.html
- AWS Builders Library — Using load shedding to avoid overload — https://aws.amazon.com/builders-library/using-load-shedding-to-avoid-overload/
- Node.js Crypto API documentation — https://nodejs.org/api/crypto.html#cryptorandombytessize-callback
- Node.js Security Best Practices — https://nodejs.org/en/learn/getting-started/security-best-practices
- npm Docs — `npm ci` — https://docs.npmjs.com/cli/v10/commands/npm-ci
- PostgreSQL Documentation — Row Security Policies — https://www.postgresql.org/docs/current/ddl-rowsecurity.html
- MongoDB Manual — Query and Projection Operators — https://www.mongodb.com/docs/manual/reference/operator/query/
- ImageMagick Security Policy documentation — https://imagemagick.org/script/security-policy.php
- GitHub Docs — Secret scanning and push protection — https://docs.github.com/en/code-security/secret-scanning
- Stripe Engineering — Scaling your API with rate limiters — https://stripe.com/blog/rate-limiters
- Stripe Docs — Webhook signatures — https://stripe.com/docs/webhooks/signatures
- Microsoft MSRC — Storm-0558 key acquisition results — https://msrc.microsoft.com/blog/2023/09/results-of-major-technical-investigations-for-storm-0558-key-acquisition/
- Mandiant (Google Cloud) — UNC5537 Snowflake data theft — https://cloud.google.com/blog/topics/threat-intelligence/unc5537-snowflake-data-theft-extortion
- Codecov Security Update — https://about.codecov.io/security-update/

### Government / standards bodies
- CISA Alert — Apache Struts CVE-2017-5638 — https://www.cisa.gov/news-events/alerts/2017/03/10/apache-struts-vulnerability-cve-2017-5638
- CISA Alert AA23-158A — MOVEit Transfer Vulnerability — https://www.cisa.gov/news-events/cybersecurity-advisories/aa23-158a
- CISA — Coordinated Vulnerability Disclosure Process — https://www.cisa.gov/coordinated-vulnerability-disclosure-process
- EU GDPR full text — https://gdpr-info.eu/
- CNIL — Cookies and other trackers — https://www.cnil.fr/en/cookies-and-other-trackers
- AICPA — SOC 2 Trust Services Criteria — https://www.aicpa-cima.com/topic/audit-assurance/audit-and-assurance-greater-than-soc-2
- PCI Security Standards Council — Document Library (PCI-DSS v4.0) — https://www.pcisecuritystandards.org/document_library/
- The Linux Foundation / SPDX License List — https://spdx.org/licenses/

### Standards / web platform
- W3C Web Authentication Level 3 — https://www.w3.org/TR/webauthn-3/
- The Twelve-Factor App — https://12factor.net/ (Config, Logs, Dependencies sections cited)
- Mozilla Web Security Guidelines — https://infosec.mozilla.org/guidelines/web_security
- Google web.dev — Strict CSP — https://web.dev/articles/strict-csp
- MDN — Cross-Origin Resource Sharing — https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS
- CNCF SPIFFE — https://spiffe.io/docs/latest/spiffe-about/overview/

## Tier 2 — Supplementary

None used as primary. Tier 2 sources (OWASP Cheat Sheet Series, Martin Fowler, Brandur, Microsoft Architecture Center) intentionally excluded — every item meets ≥2 Tier-1 from the list above.

## Tier 3+ — Forbidden

None cited.

## Anti-hallucination notes

- All RFCs cited at the canonical IETF rfc-editor URL — pattern verified.
- OWASP article URLs follow the documented path conventions in source-tier-index.
- Where a specific section URL was uncertain, the cite resolves to the parent index page (e.g., ASVS landing page rather than fabricated chapter permalinks; GDPR landing page rather than per-Article URLs).
- Vendor-product canonical URLs only; no marketing or third-party-blog redirects.

## Citation count summary

- Distinct Tier-1 URLs cited: ~50
- Items: 45
- Avg Tier-1 sources per item: 2.3 (≥2 minimum met for every item)

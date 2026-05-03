# Item Density Across Roles and Profiles

> Visualizes how the 314 items distribute across the 7 senior-engineering roles and how each project profile activates a subset.

## By Role (314 items total)

```mermaid
pie showData title Items per Role (314 total)
    "Architect (39)" : 39
    "Backend (40)" : 40
    "Database (43)" : 43
    "Security (52)" : 52
    "DevOps (53)" : 53
    "SRE (47)" : 47
    "QA (40)" : 40
```

## By Profile (Mandatory items activated per project type)

```mermaid
xychart-beta
    title "Active items per Profile (out of 314 total)"
    x-axis ["b2b-saas-web", "b2c-saas-web", "marketplace", "ai-wrapper", "mobile-app", "internal-tool"]
    y-axis "Items active" 0 --> 280
    bar [264, 248, 246, 230, 220, 184]
```

## Coverage Matrix (rough share-of-total per role)

```mermaid
pie showData title Engineering-discipline coverage in vibecodingisold
    "Platform & Ops (DevOps + SRE = 100)" : 100
    "Application layer (Backend + Architect = 79)" : 79
    "Data layer (Database = 43)" : 43
    "Security surface (Security = 52)" : 52
    "Test discipline (QA = 40)" : 40
```

## What this shows

Security is the largest role (52 items) because the security surface in modern SaaS is the broadest engineering category — auth, authorization, input handling, cryptography, secret management, headers, file handling, logging, API security, dependencies, and privacy hooks all live here. DevOps is a close second (53 items) because the build-deploy-supply-chain layer has the most distinct knobs that AI tools default to "tutorial-mode" on (root containers, no scans, no signatures, no SBOM, 60-second-rollback at best).

The profile filter is what makes the 314-item asset usable in practice. B2B SaaS Web activates 264 items because multi-tenancy, GDPR, and SOC 2 cascade-trigger most of the security, database, and SRE items. Internal Tool activates only 184 because operations are relaxed (99% SLO acceptable, internal SSO, smaller user base) — but security stays close to full because internal tools still hold sensitive employee and customer data. Mobile App sits at 220 because the backend half of items applies fully, but five mobile-specific gaps (push-notification security, app-store policy hooks, on-device storage, deep-links, certificate-pinning) are flagged honestly as V1 gaps rather than papered over.

The shape of the distribution is the point: a senior team operating across Architect, Backend, Database, Security, DevOps, SRE, and QA brings roughly this weight of mental checklists to a planning session. AI tools ship 0 of these by default. `vibecodingisold` injects the relevant subset before any plan gets generated.

# Changelog

All notable changes to vibecodingisold will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] — 2026-05-03

### Added

- 314 Mandatory / Conditional / Flag-and-Defer items across 7 senior-engineering roles (architect, backend, database, security, devops, sre, qa).
- 6 project-type profiles (b2b-saas-web, b2c-saas-web, marketplace, ai-wrapper, mobile-app, internal-tool) with filtered Mandatory subsets.
- 5 tool-distribution layers (`integrations/`):
  - Cursor (`.cursor/rules/*.mdc`, 10 files)
  - Claude Code Skill (5 files)
  - Cline (10 files)
  - Aider (12 files)
  - Plain prompt templates (12 files, 3 sizes × 6 profiles + audit + usage guide)
- **Claude Code Plugin** (`.claude-plugin/marketplace.json` + `plugins/vibecodingisold/`):
  - Marketplace installable via `/plugin marketplace add <handle>/vibecodingisold`
  - Skill mirrored at `plugins/vibecodingisold/skills/vibecodingisold/`
  - Three slash commands: `/vibecodingisold:init`, `/vibecodingisold:audit`, `/vibecodingisold:profile`
  - Vendored canonical knowledge under `plugins/vibecodingisold/core/` (sync via `scripts/sync-core.ps1` / `.sh`)
  - Smoke-test scripts (`scripts/smoke-test.ps1` / `.sh`) for post-install verification
- 8 binding Numerical Contracts in `core/_conflict-resolutions.md` (idempotency TTL, liveness timeout, terminationGracePeriodSeconds floor, webhook timestamp tolerance, vuln-scan severity gate, secret rotation cadence, RPO/RTO floors).
- 9 cross-role conflicts resolved with rationale.
- 21 adversarial gaps surfaced and patched in Phase 3 review.
- 7 LLM-failure-mode categories, 58 anti-patterns documented in `core/anti-patterns.md`.
- 2 worked end-to-end examples (`examples/`): B2B SaaS (HiringDesk) and Mobile App (ShelfTrack).
- Pre-launch marketing assets (`launch-posts/`): HN, X, LinkedIn, Reddit drafts + comment-response templates + post-launch cadence plan.
- Methodology documentation (`methodology/brain-worker-orchestration.md`, 962 lines) — full walkthrough of the brain-worker hybrid build pattern.

### Notes

- License: MIT.
- The plugin's vendored `core/` MUST stay in sync with repo-root `core/`. Run `scripts/sync-core.ps1` (or `.sh`) after any edit to canonical files. CI will fail on drift.
- Numerical Contracts are binding across all 7 roles and all 6 profiles — never edit one without propagating to the others.

<!-- VCIO CHANGELOG.md COMPLETE -->

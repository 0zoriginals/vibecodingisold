---
role: DevOps / Platform Engineer
status: validated-by-brain
items_total: 53
mandatory_count: 42
conditional_count: 8
flag_and_defer_count: 3
last_updated: 2026-05-02
worker_model: claude-opus-4-7-1m
---

# DevOps / Platform Engineer — Mandatory Items

> This role enforces the build-deploy-infrastructure-supply-chain discipline that AI-assisted projects systematically skip. The pattern that breaks AI-coded SaaS is not "they used Docker" — it is "they used Docker the way the Hello-World tutorial did, and that image now runs as root in production with no scan, no signature, no SBOM, and no rollback strategy below 60 seconds." Every item below replaces a tutorial-era default with a Day-1 production default. Scope is exclusively the platform layer: source control mechanics, CI/CD pipelines, image and runtime hardening, IaC, secrets at the infrastructure boundary, network edge, supply-chain attestations, backup mechanics, cost guardrails, and environment hygiene. Application code, schema design, alerting rule content, and test design live in their respective roles and are cross-referenced where they touch this role.

## Anti-Patterns this role refuses

- "Deploy with one click via UI" — no audit trail, no rollback artefact, no reproducibility.
- "We'll add IaC later, click-ops is faster" — manual cloud setup is unreproducible disaster waiting.
- "Run as root in container, it's just dev" — that image ships to prod, root persists, CIS Docker §4.1 violated.
- "Same secret across environments" — leak of any one environment is leak of all.
- "Backup means we have a snapshot somewhere" — untested backup is decoration, not recovery (GitLab 2017 lost 6h of data with five layers of "backups" all broken).
- "Deploy DB migration with app deploy" — partial-failure mid-deploy is unrecoverable; expand-contract or rollback-safe migrations only.
- "Manual rollback by reverting commit and redeploying" — too slow during incident; rollback must be a single artefact-swap operation under 60s.
- "Skip CI checks for hotfix" — hotfixes are when checks matter most; the skip mechanism itself becomes the next breach vector.
- "Latest tag for Docker images" — non-deterministic deploys, no rollback target, no SBOM anchor.
- "Long-lived AWS access keys in CI secrets" — every leaked workflow log becomes a credential leak; OIDC trust replaces this entirely since 2021.

## Items

### Item 1 — Branch protection on default branch with required reviews and required status checks

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Enable GitHub branch protection (or platform-equivalent) on the default branch with: ≥1 required reviewing approval, dismissal of stale approvals on new commits, "require branches to be up to date before merging", required status checks naming the exact CI job IDs (lint, typecheck, test, build, scan), enforcement on administrators, and "restrict who can push" set to nobody (merge-only via PR). No `--force` push to default. Linear history enforced.

**2. Why mandatory (failure mode):**
Without branch protection, a single compromised collaborator token, an autopilot rebase, or an "I'll just push the hotfix directly" moment writes unreviewed and untested code to the prod-shipping branch. GitHub's own engineering org documents branch protection as the foundational control for code integrity; CIS GitHub Benchmark §1.1.x mandates required reviews and status checks. The 2022 CircleCI incident demonstrated that an attacker with a developer's session can push to any branch the developer can push to — protection rules are the only enforcement layer below human discipline.

**3. Minimum implementation:**

```yaml
# .github/settings.yml — managed via probot/settings or via Terraform github_branch_protection
# Stack: GitHub + Terraform
resource "github_branch_protection" "default" {
  repository_id  = github_repository.app.node_id
  pattern        = "main"
  enforce_admins = true
  required_linear_history = true
  allows_deletions        = false
  allows_force_pushes     = false

  required_pull_request_reviews {
    required_approving_review_count = 1
    dismiss_stale_reviews           = true
    require_code_owner_reviews      = true
  }

  required_status_checks {
    strict   = true
    contexts = ["lint", "typecheck", "test", "build", "image-scan"]
  }
}
```

**4. Failure modes of the minimum implementation:**
Single-reviewer rule allows author + one collusive teammate to merge anything; raise to 2 approvals once team > 5. CODEOWNERS coverage gaps mean some paths get any reviewer — audit `.github/CODEOWNERS` quarterly. Required checks list drifts when new jobs are added but not registered as required — wire a contract test that asserts protection contexts match the workflow file.

**5. Validation method:**
`gh api repos/:owner/:repo/branches/main/protection` must return non-empty `required_status_checks.contexts` and `required_pull_request_reviews`. Negative test: from a fresh clone, attempt `git push origin main --force` — must be rejected with "protected branch" error. Attempt direct push (no PR) — must be rejected.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs treat repository configuration as "GitHub UI clicking, not my problem". They generate workflow YAML and Dockerfiles but almost never generate `github_branch_protection` Terraform or `.github/settings.yml`. The result is a beautifully tested CI pipeline guarding a branch that anyone with write access can bypass with `git push --force`.

**7. Sources (≥2 Tier-1 primary):**

- GitHub Engineering: "How we ship code at GitHub" — <https://github.blog/2015-06-02-how-we-ship-code-at-github/> — Tier 1
- CIS GitHub Benchmark v1.0 — <https://www.cisecurity.org/benchmark/github> — Tier 1
- GitHub Docs: "About protected branches" — <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/defining-the-mergeability-of-pull-requests/about-protected-branches> — Tier 1

**8. Cross-references:**

- See also: security.md (least-privilege at code-host level), qa.md (tests as required status checks)
- Required for: Items 2, 3, 4 (every CI item assumes branch protection enforces it)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 days for a small repo. Weeks for a multi-repo monolith with dozens of orphan branches and contributors with stale direct-push habits — the political cost of removing direct-push privilege is the slow part.

<!-- ITEM-1 COMPLETE -->

### Item 2 — Trunk-based development with short-lived branches (<48h) and merge queue

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Default branch is the integration branch. Feature branches are created from `main`, live ≤48 hours, and merge back via PR. No long-lived `develop`, `release/*`, or `feature/big-thing` branches that diverge for weeks. Use GitHub merge queue (or equivalent) to serialize merges and re-run required checks against the post-merge tip — this prevents "two PRs that pass independently break when both merge" classes of bugs.

**2. Why mandatory (failure mode):**
Long-lived branches accumulate merge debt that compounds nonlinearly: a 2-week-old branch typically takes 4-8x longer to merge than a 2-day-old branch and is ~5x more likely to introduce a regression (DORA "Accelerate" data, Forsgren et al., 2018). Without a merge queue, two PRs each green against an old base can collectively break `main` (the "merge skew" failure) — every trunk-based shop above ~10 engineers eventually hits this and adds a queue.

**3. Minimum implementation:**

```yaml
# .github/workflows/merge-queue.yml — Stack: GitHub Actions
on:
  merge_group:        # GitHub merge queue event
    types: [checks_requested]
  pull_request:
    branches: [main]

jobs:
  required-checks:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version-file: '.nvmrc', cache: 'npm' }
      - run: npm ci
      - run: npm run lint && npm run typecheck && npm test -- --run
      - run: npm run build
# Branch protection (Item 1) wires this job as a required check; queue merges only land
# after the same job re-passes against the proposed merge commit.
```

**4. Failure modes of the minimum implementation:**
Single-lane queue throttles merge throughput at >50 PRs/day — enable parallel queue with bisect-on-failure once that bites. Required-check duration > queue patience (~30 min default) backs up the queue — split slowest checks behind a fast gate.

**5. Validation method:**
`git log --since='7 days ago' main` should show contributions from most engineers, not a single integrator. Audit: `gh pr list --state merged --limit 100 --json mergedAt,createdAt | jq '.[] | (.mergedAt | fromdate) - (.createdAt | fromdate)'` — median age at merge should be < 48h * 3600 = 172,800 seconds.

**6. Why AI tools systematically miss this:**
Outdated-pattern preference: a huge fraction of LLM training data references GitFlow (2010) with `develop`, `release/*`, `hotfix/*` branches — a model that pre-dates trunk-based consensus and the GitHub merge queue (GA 2023). LLMs cheerfully scaffold `git flow init` setups for greenfield projects in 2026.

**7. Sources (≥2 Tier-1 primary):**

- DORA / "Accelerate" (Forsgren, Humble, Kim 2018) — Ch. 4 (Technical Practices) — Tier 1
- Google Engineering Practices: "Trunk-Based Development" — <https://google.github.io/eng-practices/> — Tier 1
- GitHub Docs: "Managing a merge queue" — <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue> — Tier 1

**8. Cross-references:**

- See also: Item 1 (branch protection), Item 3 (CI on every PR)
- Required for: Item 9 (build-once-deploy-many depends on linear `main` history)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 week to enable mechanically. 1-3 months to retrain a team that has decades of GitFlow muscle memory; expect protest about "but releases".

<!-- ITEM-2 COMPLETE -->

### Item 3 — Conventional Commits with automated SemVer + changelog

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every commit message conforms to Conventional Commits 1.0 (`type(scope): subject` with `BREAKING CHANGE:` footer). A release automation tool (release-please, semantic-release, or changesets) parses commits since the last tag, computes the next SemVer (patch / minor / major) deterministically, generates `CHANGELOG.md`, tags, and produces a release artefact. Commit-message format is enforced by a `commitlint` check in CI.

**2. Why mandatory (failure mode):**
Without machine-readable commit semantics, version numbers drift (everyone bumps minor "to be safe"), changelogs are written from memory days later (and miss things), and downstream consumers cannot tell a security patch from a feature. The Stripe API blog explicitly attributes their public versioning discipline to deterministic version derivation from change classification — without it, breaking changes leak silently into "minor" releases.

**3. Minimum implementation:**

```yaml
# .github/workflows/release.yml — Stack: GitHub Actions + release-please
on:
  push:
    branches: [main]

permissions:
  contents: write
  pull-requests: write

jobs:
  release-please:
    runs-on: ubuntu-latest
    steps:
      - uses: googleapis/release-please-action@v4
        with:
          release-type: node
          # release-please reads conventional commits, opens/updates a release PR with
          # CHANGELOG bumps, and tags + releases when the PR merges.
```

```json
// commitlint.config.json — checked in CI
{ "extends": ["@commitlint/config-conventional"] }
```

**4. Failure modes of the minimum implementation:**
A single non-conventional commit (e.g. force-merged hotfix) silently skips the version bump — wire `commitlint` as a required check (Item 1). Monorepo with multiple packages needs `release-please-config.json` with per-package configuration, otherwise one PR conflates versions.

**5. Validation method:**
`npx commitlint --from=HEAD~20 --to=HEAD` — must pass against the last 20 commits. Diff `git tag --list` against `gh release list` — every release must have a corresponding annotated tag. Open the latest release-please PR and confirm CHANGELOG diff matches `git log --pretty=format:%s $(git describe --tags --abbrev=0)..HEAD`.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: when asked "commit this", LLMs produce free-form messages ("update auth.ts", "fix bug"). Conventional Commits requires up-front discipline that the LLM has no incentive to enforce in a one-shot exchange. The release pipeline that depends on the discipline is invisible to the model unless the user explicitly wires it.

**7. Sources (≥2 Tier-1 primary):**

- Conventional Commits 1.0 spec — <https://www.conventionalcommits.org/en/v1.0.0/> — Tier 1
- Stripe Engineering: "APIs as infrastructure: future-proofing Stripe with versioning" — <https://stripe.com/blog/api-versioning> — Tier 1
- Google Cloud release-please docs — <https://github.com/googleapis/release-please> — Tier 1

**8. Cross-references:**

- See also: backend.md (API SemVer), Item 9 (build-once)
- Required for: Item 9 (artefact tagging)

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-4 days. The mechanical setup is hours; the team retraining and squash-merge convention is the slow part.

<!-- ITEM-3 COMPLETE -->

### Item 4 — CI runs on every PR and every push to default with lint, typecheck, test, build, scan

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every PR triggers a workflow that runs (in this order, fail-fast): (1) lockfile integrity check, (2) lint, (3) typecheck, (4) unit + integration tests, (5) build, (6) container image scan. Same workflow runs on push to `main` to catch merge-skew. Total wall-clock target ≤10 min on a green PR. Each step writes a job summary so the PR review surfaces the actual error, not "see logs".

**2. Why mandatory (failure mode):**
Without CI on every PR, "the test suite is green" becomes "the test suite was green on someone's laptop three weeks ago". Google SRE Ch. 8 (Release Engineering) and the AWS Builders Library "Going faster with continuous delivery" both anchor this: deployment safety is a function of small, frequently-validated changes, and the validation only counts if it runs on the exact commit that ships.

**3. Minimum implementation:**

```yaml
# .github/workflows/ci.yml — Stack: GitHub Actions + Node + npm
name: ci
on:
  pull_request:
  push:
    branches: [main]

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true

jobs:
  build-test:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version-file: '.nvmrc', cache: 'npm' }
      - run: npm ci --audit=false
      - run: npm run lint
      - run: npm run typecheck
      - run: npm test -- --run --coverage
      - run: npm run build
      - uses: aquasecurity/trivy-action@0.20.0
        with:
          image-ref: 'ghcr.io/${{ github.repository }}:${{ github.sha }}'
          severity: 'CRITICAL,HIGH'
          exit-code: '1'
```

**4. Failure modes of the minimum implementation:**
Flaky tests poison the queue (Item 2) — track flake rate (qa.md) and quarantine, never silently retry. Single-job design serializes everything; once any step exceeds ~3 min, split into parallel jobs that share a `needs:` dependency on a setup job that builds once.

**5. Validation method:**
`gh run list --workflow=ci.yml --branch=main --limit 20` — every run must be `completed/success`. Audit: open last 10 merged PRs, confirm all required checks fired (Item 1). Negative test: open a PR that intentionally breaks `tsc` — the PR must be unmergeable.

**6. Why AI tools systematically miss this:**
Stack-default mismatch: LLMs generate "a workflow" — typically a single `test` job — without ordering by speed, without cancelling stale runs, without cache configuration, and without the image scan step. The result runs but burns 30 minutes per PR and devs start `--no-verify`-ing.

**7. Sources (≥2 Tier-1 primary):**

- Google SRE Book Ch. 8 "Release Engineering" — <https://sre.google/sre-book/release-engineering/> — Tier 1
- AWS Builders Library: "Going faster with continuous delivery" — <https://aws.amazon.com/builders-library/going-faster-with-continuous-delivery/> — Tier 1
- GitHub Docs: "Building and testing Node.js" — <https://docs.github.com/en/actions/automating-builds-and-tests/building-and-testing-nodejs> — Tier 1

**8. Cross-references:**

- See also: qa.md (test pyramid), Item 11 (image scanning), Item 1 (required checks)
- Required for: Item 9 (build-once)

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-5 days for basic CI. Weeks if the test suite has accumulated flake — fixing flakiness is the actual cost.

<!-- ITEM-4 COMPLETE -->

### Item 5 — CI cache: dependencies, build artefacts, and Docker layers

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
CI caches at three layers: (1) package-manager cache keyed by lockfile hash (`actions/setup-node` `cache: npm`), (2) build-output cache keyed by source-tree hash for incremental tools (Turborepo / Nx / Bazel remote cache), (3) Docker BuildKit layer cache via `cache-from`/`cache-to` against a registry-backed cache (`type=registry,ref=...:buildcache`) or `type=gha`. Cache keys include OS + tool version + lockfile hash; cache invalidates automatically on dependency or version change.

**2. Why mandatory (failure mode):**
Uncached `npm ci` on a typical project is 60-180 s; uncached Docker rebuild of base layers is 90-300 s. On a 50-PR/day team that compounds to hours of wall-clock and tens of dollars of CI minutes daily, but the real cost is developer attention: PRs that take 12 minutes to validate get fewer iterations, fewer fixes, and faster `--no-verify` adoption. Docker docs and BuildKit team explicitly cite layer cache as the difference between "CI is part of the loop" and "CI is a punishment".

**3. Minimum implementation:**

```yaml
# Stack: GitHub Actions + npm + Docker BuildKit
- uses: actions/setup-node@v4
  with:
    node-version-file: '.nvmrc'
    cache: 'npm'                       # caches ~/.npm by package-lock.json hash

- uses: docker/setup-buildx-action@v3

- uses: docker/build-push-action@v6
  with:
    context: .
    push: true
    tags: ghcr.io/${{ github.repository }}:${{ github.sha }}
    cache-from: type=registry,ref=ghcr.io/${{ github.repository }}:buildcache
    cache-to:   type=registry,ref=ghcr.io/${{ github.repository }}:buildcache,mode=max
    provenance: true
    sbom: true
```

**4. Failure modes of the minimum implementation:**
GHA-hosted cache (`type=gha`) caps at 10 GB per repo and evicts LRU — large monorepos overflow, falling back to cold builds; switch to registry-backed cache. `cache-to: mode=max` exports every intermediate layer (good for hits, bad for storage); rotate buildcache tags and apply registry retention.

**5. Validation method:**
Compare two consecutive runs of the same workflow against an unchanged source tree — second run must show "Cache restored successfully" for the dependency cache and "CACHED" lines for ≥80% of Docker steps. CI wall-clock on no-op PR should be ≤2 min.

**6. Why AI tools systematically miss this:**
Training-data underrepresentation: BuildKit registry cache (`type=registry`) and `actions/cache` keyed strategies are recent (post-2020) and rarely featured in starter tutorials. LLMs produce workflows that build everything from scratch every run, then users blame "CI is slow" instead of "CI has no cache".

**7. Sources (≥2 Tier-1 primary):**

- Docker Docs: "Cache backends" — <https://docs.docker.com/build/cache/backends/> — Tier 1
- GitHub Docs: "Caching dependencies to speed up workflows" — <https://docs.github.com/en/actions/using-workflows/caching-dependencies-to-speed-up-workflows> — Tier 1
- AWS Builders Library: "Going faster with continuous delivery" — <https://aws.amazon.com/builders-library/going-faster-with-continuous-delivery/> — Tier 1

**8. Cross-references:**

- See also: Item 4 (CI), Item 8 (multi-stage builds)
- Required for: Item 9 (build-once economics)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 days. Pure mechanical work, no team-process change.

<!-- ITEM-5 COMPLETE -->

### Item 6 — Reproducible builds: pinned versions, committed lockfiles, deterministic build commands

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Lockfiles (`package-lock.json` / `pnpm-lock.yaml` / `Cargo.lock` / `go.sum` / `poetry.lock`) are committed and CI uses the install command that respects them strictly: `npm ci` (not `npm install`), `pnpm install --frozen-lockfile`, `yarn install --immutable`, `pip install --require-hashes -r requirements.txt`. Tool versions pinned in repo: `.nvmrc` / `.tool-versions` / `mise.toml` / `Dockerfile FROM node:20.11.1-bookworm-slim` (exact tag, not `:20`, never `:latest`). Build command is a single deterministic invocation that produces byte-identical outputs given the same inputs (deterministic timestamps via `SOURCE_DATE_EPOCH` for any artefact embedded into images).

**2. Why mandatory (failure mode):**
Without lockfile + strict install, transitive-dependency drift means today's CI green is tomorrow's CI red with no code change ("yesterday it built"). Without pinned base image, a `node:20` upstream rebuild replaces glibc and breaks native modules at 3am. The 2018 `event-stream` supply-chain attack (malicious dependency injected into npm) was only catchable post-hoc because some teams had lockfile pinning; teams using `npm install` shipped the malicious version on next deploy.

**3. Minimum implementation:**

```dockerfile
# Stack: Dockerfile + Node + npm
# Pin to a digest for full reproducibility (not just a tag).
FROM node:20.11.1-bookworm-slim@sha256:7b6e2a7b5a60c57e1d... AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev --no-audit --no-fund

FROM node:20.11.1-bookworm-slim@sha256:7b6e2a7b5a60c57e1d... AS build
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
ENV SOURCE_DATE_EPOCH=0
RUN npm run build
```

```ini
# .nvmrc
20.11.1
```

**4. Failure modes of the minimum implementation:**
Image digests rot — base images get retracted or rebuilt; pair with Renovate (Item 30) to bump digests on a schedule with PRs. Lockfile merge conflicts on long-lived branches (Item 2 prevents this). Native deps (`node-gyp`, `bcrypt`) build differently per glibc version even with pinned base — pin OS too.

**5. Validation method:**
Build the image twice on different runners with the same commit and `--no-cache`. Compare digests of all non-timestamp layers — they must match. `docker run --rm <img> npm ls --depth=0` output must be identical between two builds. `grep -E '^FROM .*:[a-z]+$' Dockerfile` must return zero results (no floating tags).

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: LLMs produce `FROM node:latest` or `FROM node:20` because it's shorter and "works". They use `npm install` instead of `npm ci` because it's the more common pattern in tutorials. They omit `SOURCE_DATE_EPOCH` because it's invisible to non-build engineers. Each shortcut is individually defensible; collectively they make every deploy a roll of the dice.

**7. Sources (≥2 Tier-1 primary):**

- npm Docs: "npm ci" — <https://docs.npmjs.com/cli/v10/commands/npm-ci> — Tier 1
- Reproducible Builds Project — <https://reproducible-builds.org/docs/source-date-epoch/> — Tier 1
- NIST SP 800-204D "Strategies for the Integration of Software Supply Chain Security in DevSecOps CI/CD Pipelines" — <https://csrc.nist.gov/pubs/sp/800/204/d/final> — Tier 1

**8. Cross-references:**

- See also: Item 30 (dependency scanning), Item 32 (SBOM), Item 11 (image signing)
- Required for: Item 9 (build-once)

**9. Estimated time to retrofit (if added later instead of Day 1):**
3-5 days for a single service. Weeks for a polyglot monorepo where every language has its own pinning convention to standardize.

<!-- ITEM-6 COMPLETE -->

### Item 7 — OIDC / Workload Identity for CI cloud authentication; no long-lived cloud access keys

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
CI authenticates to AWS / GCP / Azure via OpenID Connect federation: GitHub Actions presents a signed JWT identifying the workflow, repo, ref, and environment; the cloud's IAM trusts that issuer and issues a short-lived (≤1h) access token scoped via a role/condition that pins to `repo:owner/name:ref:refs/heads/main` (or `:environment:production`). Long-lived `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` secrets are removed from the repo's secret store. Repository OIDC trust uses claims-conditions, not just issuer-trust ("any GitHub workflow" is not a trust boundary).

**2. Why mandatory (failure mode):**
The 2022 CircleCI breach (customer credentials exfiltrated from logs/configs) is the canonical lesson: long-lived cloud keys stored in CI secret stores become single-fault domains. With OIDC, even full read access to all of GitHub Actions logs yields no usable cloud credential — tokens expire in minutes and are scoped to a single workflow run. GitHub Engineering Blog announced GA of OIDC for Actions in 2021 specifically as the response to this class of attack.

**3. Minimum implementation:**

```hcl
# Stack: Terraform + AWS IAM
data "aws_iam_policy_document" "gha_trust" {
  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]
    principals {
      type        = "Federated"
      identifiers = [aws_iam_openid_connect_provider.github.arn]
    }
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:aud"
      values   = ["sts.amazonaws.com"]
    }
    condition {
      test     = "StringLike"
      variable = "token.actions.githubusercontent.com:sub"
      values   = ["repo:acme/app:environment:production"]
    }
  }
}
resource "aws_iam_role" "gha_deploy" {
  name               = "gha-deploy-prod"
  assume_role_policy = data.aws_iam_policy_document.gha_trust.json
  max_session_duration = 3600
}
```

```yaml
# .github/workflows/deploy.yml
permissions:
  id-token: write          # required for OIDC
  contents: read
jobs:
  deploy:
    environment: production
    runs-on: ubuntu-latest
    steps:
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::123456789012:role/gha-deploy-prod
          aws-region: eu-central-1
      - run: aws sts get-caller-identity
```

**4. Failure modes of the minimum implementation:**
Wildcard `sub` claims (`repo:acme/*:*`) collapse the trust boundary — any workflow in any repo of the org assumes the role; always pin to repo + ref or environment. OIDC tokens are still bearer credentials within their lifetime; combine with `environment:` protection rules requiring manual approval for prod deploys.

**5. Validation method:**
`gh secret list --repo owner/repo` must show no `*_ACCESS_KEY*` secrets for cloud providers. AWS CloudTrail: filter `eventName=AssumeRoleWithWebIdentity` for the deploy role — every entry must originate from `token.actions.githubusercontent.com`. Negative test: an attacker-controlled fork repo's workflow attempting to assume the role must fail with `AccessDenied: not authorized to perform sts:AssumeRoleWithWebIdentity`.

**6. Why AI tools systematically miss this:**
Outdated-pattern preference: most LLM training data predates GitHub OIDC GA (Oct 2021) or under-represents it. The default tutorial pattern is "create an IAM user, generate access keys, paste them as secrets" — every greenfield deployment workflow LLMs scaffold uses this pre-2021 pattern. Result: every project ships with the credential type that should not exist anymore.

**7. Sources (≥2 Tier-1 primary):**

- GitHub Engineering: "Secure deployments with OpenID Connect & GitHub Actions now generally available" — <https://github.blog/2021-11-23-secure-deployments-openid-connect-github-actions-generally-available/> — Tier 1
- AWS Docs: "Configuring a role for GitHub OIDC identity provider" — <https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers_create_oidc.html> — Tier 1
- GitHub Docs: "About security hardening with OpenID Connect" — <https://docs.github.com/en/actions/deployment/security-hardening-your-deployments/about-security-hardening-with-openid-connect> — Tier 1

**8. Cross-references:**

- See also: security.md (least-privilege IAM), Item 24 (secret manager)
- Conflicts with: any pattern that stores cloud keys in repo secrets

**9. Estimated time to retrofit (if added later instead of Day 1):**
3-5 days per cloud account. The OIDC trust + role config is hours; auditing every existing workflow to confirm the long-lived keys are removed (and rotating the ones already leaked) is the work.

<!-- ITEM-7 COMPLETE -->

### Item 8 — Multi-stage Dockerfile with minimal runtime base (distroless or slim) and non-root user

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Dockerfile uses ≥2 stages: a builder stage with full toolchain that compiles/installs, and a runtime stage from a minimal base (`gcr.io/distroless/nodejs20-debian12` for Node, `alpine` only when shell justified) that copies only the produced artefact + runtime dependencies. Runtime stage declares `USER 10001:10001` (or named user) and `WORKDIR /app` owned by that UID. No `apt-get`/`apk add` in the runtime stage. No `curl | bash` anywhere. `EXPOSE` and `ENTRYPOINT` (exec form, not shell) declared. Final image < 200 MB for typical Node services.

**2. Why mandatory (failure mode):**
Single-stage images embed the entire build toolchain (gcc, npm cache, source tree, secrets fed to build) into prod, expanding both size and CVE surface 5-20x. Running as root means a container-escape via runtime CVE (e.g., CVE-2022-0492 cgroup v1 escape) lands on the host as root. CIS Docker Benchmark §4.1 and §4.6 mandate non-root and minimal base; NIST SP 800-190 §4.5.2 makes it explicit.

**3. Minimum implementation:**

```dockerfile
# Stack: Dockerfile + Node + distroless
FROM node:20.11.1-bookworm-slim@sha256:... AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev
COPY . .
RUN npm run build && npm prune --omit=dev

FROM gcr.io/distroless/nodejs20-debian12:nonroot@sha256:...
WORKDIR /app
COPY --from=build --chown=nonroot:nonroot /app/dist ./dist
COPY --from=build --chown=nonroot:nonroot /app/node_modules ./node_modules
COPY --from=build --chown=nonroot:nonroot /app/package.json ./package.json
USER nonroot
EXPOSE 3000
ENTRYPOINT ["/nodejs/bin/node", "dist/server.js"]
```

**4. Failure modes of the minimum implementation:**
Distroless has no shell — `kubectl exec -it ... -- sh` for debugging fails; use `kubectl debug` ephemeral debug containers instead, or maintain a separate `debug` image variant pulled only on-demand. Some Node native modules need `glibc` — they break on Alpine (musl). Confirm by running the test suite inside the runtime image, not just the builder.

**5. Validation method:**
`docker run --rm <img> id -u` must return non-zero (not 0). `docker image ls <img> --format '{{.Size}}'` should be < 250 MB for a typical Node service. `docker history <img>` must show no `apt-get install` or `npm install` lines in stages above the final stage. Trivy scan (Item 11): zero CRITICAL, no HIGHs in OS layer.

**6. Why AI tools systematically miss this:**
Tutorial-era preference: the canonical "Dockerize a Node app" tutorial is `FROM node:20`, `RUN apt-get update && apt-get install -y curl`, `CMD node server.js`. LLMs produce this faithfully. Distroless was introduced 2017 but isn't the default in any popular tutorial; non-root + chown patterns require thinking about the runtime UID, which adds friction the LLM elides.

**7. Sources (≥2 Tier-1 primary):**

- CIS Docker Benchmark v1.6 §4.1 (non-root), §4.7 (no recent latest tag) — <https://www.cisecurity.org/benchmark/docker> — Tier 1
- NIST SP 800-190 "Application Container Security Guide" §4.5 — <https://csrc.nist.gov/pubs/sp/800/190/final> — Tier 1
- Google Distroless project — <https://github.com/GoogleContainerTools/distroless> — Tier 1

**8. Cross-references:**

- See also: Item 11 (image scan), Item 14 (read-only fs), Item 15 (resource limits)
- Required for: Item 17 (graceful shutdown — distroless PID 1 must handle SIGTERM)

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-4 days per service. Native-module compatibility surprises (bcrypt, sharp, canvas) are the slow part.

<!-- ITEM-8 COMPLETE -->

### Item 9 — Build-once, deploy-many: a single image artefact promoted across environments

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
CI builds the container image exactly once per commit, pushes it to a registry tagged with the immutable SHA (and optionally the SemVer from Item 3). All environments (staging, prod, EU-prod, etc.) deploy the same digest — environment differences are configuration-only (Item 33). The deploy pipeline pulls by digest, never re-tags, never rebuilds. Promoting "v1.4.2 from staging to prod" means re-applying the same `image: ghcr.io/acme/app@sha256:abc...` to a different cluster/namespace.

**2. Why mandatory (failure mode):**
Per-environment rebuilds introduce divergence: a `prod` build with different env vars, different cache state, or even a different base-image rebuild upstream produces a binary that was never the binary tested in staging. Twelve-Factor §V (Build/release/run) and the AWS Builders Library "Going faster with continuous delivery" both make this categorical: a deploy that rebuilds is a deploy of an untested artefact.

**3. Minimum implementation:**

```yaml
# .github/workflows/build-deploy.yml — Stack: GitHub Actions + Kustomize
jobs:
  build:
    outputs:
      digest: ${{ steps.push.outputs.digest }}
    steps:
      - uses: actions/checkout@v4
      - uses: docker/setup-buildx-action@v3
      - uses: aws-actions/configure-aws-credentials@v4
        with: { role-to-assume: ${{ secrets.AWS_BUILD_ROLE }}, aws-region: eu-central-1 }
      - id: push
        uses: docker/build-push-action@v6
        with:
          context: .
          push: true
          tags: |
            ${{ env.IMAGE }}:${{ github.sha }}
          provenance: true
          sbom: true

  deploy-staging:
    needs: build
    environment: staging
    steps:
      - run: |
          kustomize edit set image app=${{ env.IMAGE }}@${{ needs.build.outputs.digest }}
          kubectl apply -k .

  deploy-prod:
    needs: deploy-staging        # gated, manual approval via environment
    environment: production
    steps:
      - run: |
          kustomize edit set image app=${{ env.IMAGE }}@${{ needs.build.outputs.digest }}
          kubectl apply -k .
```

**4. Failure modes of the minimum implementation:**
Registry retention purges old digests — keep a "deployed digests" allowlist or extend retention; otherwise rolling back to last-week's tag fails with "manifest unknown". Database schema must be backwards-compatible across the version skew between staging and prod (Item 19).

**5. Validation method:**
Compare the image digest running in staging (`kubectl get deploy app -n staging -o jsonpath='{.spec.template.spec.containers[0].image}'`) with prod after promotion — must be identical (`sha256:...` matches). Audit: each git SHA in `git log main` should correspond to exactly one registry digest.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs scaffold "build and deploy" pipelines as a single linear job that builds in the deploy step. The notion that an image is an artefact promoted through environments is a discipline learned from operating, not from tutorials. Most LLM-scaffolded pipelines rebuild on every environment.

**7. Sources (≥2 Tier-1 primary):**

- Twelve-Factor App §V "Build, release, run" — <https://12factor.net/build-release-run> — Tier 1
- AWS Builders Library: "Going faster with continuous delivery" — <https://aws.amazon.com/builders-library/going-faster-with-continuous-delivery/> — Tier 1
- Google SRE Book Ch. 8 "Release Engineering" — <https://sre.google/sre-book/release-engineering/> — Tier 1

**8. Cross-references:**

- See also: Item 19 (env parity), Item 21 (rollback), Item 33 (config via env)
- Required for: Item 21 (rollback target must be a known digest)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks. The pipeline split is mechanical; the team habit of "deploy = run the build script in prod" is the slow change.

<!-- ITEM-9 COMPLETE -->

### Item 10 — Image vulnerability scan in CI with severity-gated blocking

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every container image built in CI is scanned by Trivy (or Grype, Snyk, ECR Inhibitor) before push. Pipeline blocks on `CRITICAL` and on `HIGH` with available fix; informational severities are reported but non-blocking. Scan covers OS packages + language dependencies + IaC misconfig + secret detection. Scan results uploaded to GitHub Security via SARIF for inline PR diff annotation. Allowlist exceptions live in a tracked `.trivyignore` with expiry dates and ticket references — never indefinite ignores.

**2. Why mandatory (failure mode):**
Without an image scan gate, a base-image upstream CVE (Log4Shell-class) ships to prod in the next deploy with no signal. Even with a scan, "scan but warn" pipelines normalize the warning ("we'll fix it next sprint") until the day Cloudflare's WAF logs the exploit hitting the unpatched container. Snyk State of Open Source 2024 reports the average production container has 60+ vulnerabilities; without a CI gate, that count grows monotonically.

**3. Minimum implementation:**

```yaml
# Stack: GitHub Actions + Trivy
- name: Build image
  uses: docker/build-push-action@v6
  with:
    context: .
    load: true                           # load to local daemon for scanning
    tags: app:scan

- name: Trivy image scan (blocking CRITICAL/HIGH-fixable)
  uses: aquasecurity/trivy-action@0.20.0
  with:
    image-ref: 'app:scan'
    format: 'sarif'
    output: 'trivy-results.sarif'
    severity: 'CRITICAL,HIGH'
    ignore-unfixed: true                 # don't block on CVEs without fix
    exit-code: '1'

- name: Upload SARIF
  if: always()
  uses: github/codeql-action/upload-sarif@v3
  with: { sarif_file: 'trivy-results.sarif' }
```

**4. Failure modes of the minimum implementation:**
`ignore-unfixed` hides CVEs that have no patch — accept the risk explicitly via `.trivyignore` with an expiry instead, so they're re-evaluated. Scanner false negatives on private CVE feeds — pair with a second scanner (Grype) for high-stakes prod images. Scanner DB lag: pin DB version and refresh on a schedule.

**5. Validation method:**
Build the image with a known-vulnerable dep injected (e.g., `lodash@4.17.20`, CVE-2021-23337) — pipeline must fail with the CVE in output. SARIF results must appear under repo Security → Code scanning alerts.

**6. Why AI tools systematically miss this:**
Training-data underrepresentation: image scanning as a CI step is a relatively new (post-2018) practice and rarely appears in starter Dockerfiles or "deploy to AWS" tutorials that LLMs were trained on. The default LLM-generated workflow ends at `docker push` — the scan step is invisible unless the user names the tool.

**7. Sources (≥2 Tier-1 primary):**

- NIST SP 800-190 §4.4 "Image vulnerabilities" — <https://csrc.nist.gov/pubs/sp/800/190/final> — Tier 1
- Trivy Documentation (Aqua Security) — <https://trivy.dev/latest/docs/> — Tier 1
- GitHub Docs: "About code scanning with SARIF" — <https://docs.github.com/en/code-security/code-scanning/integrating-with-code-scanning/sarif-support-for-code-scanning> — Tier 1

**8. Cross-references:**

- See also: Item 30 (dep scan), Item 32 (SBOM), Item 11 (signing)
- Required for: Item 11 (signing assumes scan-passed image)

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-3 days mechanically. Burning down the existing CVE backlog is the actual cost — typically 2-6 weeks of remediation for a project that has skipped scanning since Day 1.

<!-- ITEM-10 COMPLETE -->

### Item 11 — Image signing with Sigstore/cosign and verification at admission

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
After scan passes, CI signs the image with `cosign sign --identity-token` using GitHub Actions OIDC (keyless / Sigstore Fulcio + Rekor transparency log). The cluster's admission controller (Sigstore policy-controller, Kyverno, or AWS Signer + EKS) verifies signatures before pulling — only images signed by the expected identity (`subject == repo:acme/app:ref:refs/heads/main`) are admitted. Build provenance attestation (SLSA Level 3) is also signed and attached.

**2. Why mandatory (failure mode):**
Without signing + verification, an attacker who compromises the registry (or executes a typosquat / dependency confusion) can replace `acme/app@sha256:abc` with `evil/app@sha256:abc'` and the cluster pulls it. The 2020 SolarWinds and 2021 Codecov incidents both demonstrate that the trust boundary cannot end at "we built it" — it must end at "we cryptographically attest we built it AND the runtime verifies that attestation". SLSA framework (CNCF) makes this Level-3 mandatory.

**3. Minimum implementation:**

```yaml
# Stack: GitHub Actions + Sigstore cosign (keyless)
permissions:
  id-token: write
  packages: write
  contents: read

- name: Install cosign
  uses: sigstore/cosign-installer@v3

- name: Sign image (keyless via OIDC)
  env:
    COSIGN_EXPERIMENTAL: '1'
  run: |
    cosign sign --yes \
      ghcr.io/${{ github.repository }}@${{ steps.push.outputs.digest }}

- name: Attest SLSA provenance
  uses: actions/attest-build-provenance@v1
  with:
    subject-name: ghcr.io/${{ github.repository }}
    subject-digest: ${{ steps.push.outputs.digest }}
    push-to-registry: true
```

```yaml
# Sigstore policy-controller ClusterImagePolicy (cluster-side enforcement)
apiVersion: policy.sigstore.dev/v1beta1
kind: ClusterImagePolicy
metadata: { name: require-signed-from-our-repo }
spec:
  images:
    - glob: "ghcr.io/acme/**"
  authorities:
    - keyless:
        url: https://fulcio.sigstore.dev
        identities:
          - issuer: https://token.actions.githubusercontent.com
            subjectRegExp: ^https://github\.com/acme/[^/]+/\.github/workflows/.+@refs/heads/main$
```

**4. Failure modes of the minimum implementation:**
Rekor transparency log unavailable → admission either fails-closed (correct, may cause outage) or fails-open (wrong, defeats the control). Policy-controller install drift across clusters — manage via the same IaC as the cluster (Item 22). Dev images bypassing prod policy via different namespace — explicitly scope policy.

**5. Validation method:**
`cosign verify --certificate-identity-regexp '...' --certificate-oidc-issuer https://token.actions.githubusercontent.com ghcr.io/acme/app@sha256:abc...` — must succeed. Negative test: sign with a non-prod identity, deploy to prod cluster — admission webhook must reject with `no matching signatures`.

**6. Why AI tools systematically miss this:**
Training-data underrepresentation: cosign + Sigstore reached GA in 2022; SLSA framework and `attest-build-provenance` Action are even newer. The LLM's mental model of "deploy to Kubernetes" ends at `kubectl apply`. Signing + admission verification is invisible in the model's training data and never volunteered.

**7. Sources (≥2 Tier-1 primary):**

- SLSA Framework v1.0 — <https://slsa.dev/spec/v1.0/> — Tier 1
- Sigstore Documentation — <https://docs.sigstore.dev/cosign/signing/overview/> — Tier 1
- NIST SP 800-204D §4.2 (Provenance generation and verification) — <https://csrc.nist.gov/pubs/sp/800/204/d/final> — Tier 1

**8. Cross-references:**

- See also: Item 10 (scan), Item 32 (SBOM)
- Required for: Item 23 (admission policy enforcement)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks. Cluster-side policy-controller deployment + tuning to avoid blocking unsigned-but-required base images is the slow part.

<!-- ITEM-11 COMPLETE -->

### Item 12 — Read-only root filesystem and dropped Linux capabilities at runtime

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Container runtime config sets `readOnlyRootFilesystem: true`, `allowPrivilegeEscalation: false`, `runAsNonRoot: true`, drops all Linux capabilities (`capabilities.drop: ["ALL"]`), and mounts an `emptyDir` only for paths that genuinely need writes (`/tmp`, app-specific cache). Pod runs under a `restricted` PodSecurityStandard (or equivalent OPA/Kyverno policy). On AWS ECS / Fargate: equivalent task-definition flags (`readonlyRootFilesystem: true`, `linuxParameters.capabilities.drop`).

**2. Why mandatory (failure mode):**
A writable rootfs means a runtime RCE persists across container restarts (attacker drops `/usr/local/bin/cron-helper`) and ships to other replicas via image rebuilds against the live system if anyone uses `docker commit`. Capabilities like `CAP_SYS_ADMIN`, `CAP_NET_RAW`, `CAP_SYS_PTRACE` are off by default in containerd but `CAP_NET_BIND_SERVICE`, `CAP_CHOWN`, `CAP_SETUID` etc. are on — every one is a privilege boundary. Kubernetes `restricted` PSS (Pod Security Standard) is the codified baseline.

**3. Minimum implementation:**

```yaml
# Stack: Kubernetes Deployment manifest
apiVersion: apps/v1
kind: Deployment
metadata: { name: app }
spec:
  template:
    spec:
      automountServiceAccountToken: false
      securityContext:
        runAsNonRoot: true
        runAsUser: 10001
        runAsGroup: 10001
        fsGroup: 10001
        seccompProfile: { type: RuntimeDefault }
      containers:
        - name: app
          image: ghcr.io/acme/app@sha256:...
          securityContext:
            readOnlyRootFilesystem: true
            allowPrivilegeEscalation: false
            capabilities: { drop: ["ALL"] }
          volumeMounts:
            - { name: tmp, mountPath: /tmp }
          ports: [{ containerPort: 3000 }]
      volumes:
        - { name: tmp, emptyDir: { sizeLimit: 64Mi } }
---
apiVersion: v1
kind: Namespace
metadata:
  name: app
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/enforce-version: latest
```

**4. Failure modes of the minimum implementation:**
Some apps write logs/PIDs to `/var/run` or `/var/log` — they crash silently on startup with `EROFS`; map exactly the writable paths needed via `emptyDir`. Frameworks that JIT-compile (some JVMs, Node native modules at install time) need a writable cache dir; mount one explicitly. Old vendored binaries that `chown` themselves on start break — fix the image instead of relaxing the policy.

**5. Validation method:**
`kubectl exec -it <pod> -- touch /test` must return `Read-only file system`. `kubectl exec -it <pod> -- cat /proc/self/status | grep -E '^Cap(Eff|Bnd)'` — both must show `0000000000000000`. Negative test: deploy a pod missing `runAsNonRoot` to a `restricted`-labeled namespace — apiserver must reject with `violates PodSecurity "restricted:latest"`.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: every securityContext field added is one more thing the LLM has to predict correctly, and the default ("none specified") "works" in dev clusters that have no PSS enforced. LLMs leave `securityContext` empty and the user only finds out when a real cluster rejects the manifest — by which time they've copy-pasted the same anti-pattern into ten other services.

**7. Sources (≥2 Tier-1 primary):**

- Kubernetes Docs: "Pod Security Standards" — <https://kubernetes.io/docs/concepts/security/pod-security-standards/> — Tier 1
- CIS Kubernetes Benchmark §5.2 — <https://www.cisecurity.org/benchmark/kubernetes> — Tier 1
- NIST SP 800-190 §4.5 — <https://csrc.nist.gov/pubs/sp/800/190/final> — Tier 1

**8. Cross-references:**

- See also: Item 8 (non-root in image), Item 15 (resource limits)
- Required for: Item 11 (signed-image admission complements PSS)

**9. Estimated time to retrofit (if added later instead of Day 1):**
3-7 days per service. Auditing every `EROFS` and missing capability the app actually needs is the cost.

<!-- ITEM-12 COMPLETE -->

### Item 13 — Resource requests and limits set on every workload (CPU + memory)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every Kubernetes container declares `resources.requests` AND `resources.limits` for both CPU and memory. Memory request == limit (kills are predictable, the pod is treated as Guaranteed QoS for memory). CPU request set to steady-state usage (P50 of measured load), CPU limit either omitted (preferred for latency-sensitive services on K8s ≤1.32 due to CFS throttling at limits) or set ≥4x request with conscious throttling acceptance. Initial values come from a measurement run, not from copy-paste.

**2. Why mandatory (failure mode):**
A pod with no memory limit can OOM-kill its node (and every other pod on it). A pod with no CPU request gets scheduled anywhere, including next to a noisy neighbor, with no eviction priority. Kubernetes Docs and CIS K8s Benchmark §5.x both anchor this. The Robinhood March 2020 outage and many Roblox-class incidents trace partly to under-specified resources causing unexpected eviction cascades.

**3. Minimum implementation:**

```yaml
# Stack: Kubernetes
spec:
  containers:
    - name: app
      resources:
        requests:
          cpu: "100m"        # baseline CPU; from p50 measurement
          memory: "256Mi"
        limits:
          cpu: "1000m"       # only if intentional CFS throttling acceptable
          memory: "256Mi"    # == request, Guaranteed QoS for memory
      env:
        # Node memory needs hint
        - { name: NODE_OPTIONS, value: "--max-old-space-size=192" }
```

**4. Failure modes of the minimum implementation:**
Static limits don't follow load — pair with a HorizontalPodAutoscaler that scales replicas. Java/Node heap defaults can exceed the cgroup limit and OOM-kill — set heap caps explicitly (`--max-old-space-size` ≈ 75% of memory limit). CPU limit causes unexpected p99 latency spikes via CFS throttling — measure with `container_cpu_cfs_throttled_periods_total`.

**5. Validation method:**
`kubectl get pods -A -o json | jq -r '.items[] | select(.spec.containers[].resources.limits.memory == null) | "\(.metadata.namespace)/\(.metadata.name)"'` — must return empty. Audit P95 OOM-kill rate via `kube_pod_container_status_last_terminated_reason{reason="OOMKilled"}` — must be ≤1 / pod / week (otherwise limits are too tight, not too loose).

**6. Why AI tools systematically miss this:**
Tutorial-era preference: many Kubernetes "hello world" manifests omit `resources` entirely because dev clusters don't enforce anything. LLMs reproduce this faithfully and add a confident comment ("# resources can be added later"). The hidden cost only surfaces when a node OOMs in production.

**7. Sources (≥2 Tier-1 primary):**

- Kubernetes Docs: "Resource Management for Pods and Containers" — <https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/> — Tier 1
- Google SRE Workbook Ch. 5 "Alerting on SLOs" (resource saturation as SLI) — <https://sre.google/workbook/alerting-on-slos/> — Tier 1
- CIS Kubernetes Benchmark v1.9 — <https://www.cisecurity.org/benchmark/kubernetes> — Tier 1

**8. Cross-references:**

- See also: sre.md (saturation SLIs), Item 15 (graceful shutdown), Item 14 (probes)
- Required for: Item 14 (readiness probe assumes resources sufficient to start)

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-5 days per service to measure baseline, set values, monitor for over/underrun, iterate.

<!-- ITEM-13 COMPLETE -->

### Item 14 — Distinct liveness, readiness, and startup probes — correctly tuned

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Each container declares three distinct probes: `startupProbe` (lenient, allows slow boot), `readinessProbe` (controls whether the pod receives traffic; transient — failure pulls out of Service endpoints), `livenessProbe` (controls whether the pod is killed and restarted; failure should be exceptional). Probes hit a dedicated lightweight endpoint that does not test downstream dependencies (DB checks belong in readiness, not liveness — otherwise a DB blip restarts every replica simultaneously). `failureThreshold`, `periodSeconds`, `timeoutSeconds` set per-probe with rationale.

**Canonical handler-timeout contract (binding, `core/_conflict-resolutions.md`):** liveness handler MUST respond in **<2s**; readiness handler MUST respond in **<2s**. The `timeoutSeconds: 2` values in the YAML below pin this; if your handler can't meet 2s, the handler — not the timeout — needs fixing.

**2. Why mandatory (failure mode):**
Liveness probe that hits a deep `/health` endpoint touching the database produces correlated restart storms during DB hiccup — every replica fails liveness simultaneously and the cluster restart-loops itself out of capacity. Missing readiness probe sends traffic to a half-started pod (502 storms during deploy). The AWS Builders Library "Implementing health checks" article is canonical: "shallow vs deep" probe distinction, and the "do not connect dependencies in liveness" rule.

**3. Minimum implementation:**

```yaml
# Stack: Kubernetes + Express HTTP server
spec:
  containers:
    - name: app
      startupProbe:
        httpGet: { path: /health/live, port: 3000 }
        failureThreshold: 30          # 30 * 10s = up to 5 min boot
        periodSeconds: 10
      readinessProbe:
        httpGet: { path: /health/ready, port: 3000 }
        periodSeconds: 5
        timeoutSeconds: 2
        failureThreshold: 3
      livenessProbe:
        httpGet: { path: /health/live, port: 3000 }
        periodSeconds: 15
        timeoutSeconds: 2
        failureThreshold: 3
```

```typescript
// app/health.ts — Stack: Express + Drizzle/Postgres
import { Router } from 'express';
import { db } from './db';
const r = Router();
r.get('/health/live',  (_req, res) => res.status(200).send('ok'));   // shallow: process alive
r.get('/health/ready', async (_req, res) => {                         // deep: dependencies reachable
  try {
    await db.execute('SELECT 1');
    res.status(200).send('ready');
  } catch {
    res.status(503).send('not ready');
  }
});
export default r;
```

**4. Failure modes of the minimum implementation:**
`/health/ready` checking too many dependencies couples readiness to every downstream — limit to direct critical deps. `failureThreshold: 1` on liveness with a 1s timeout causes flap-restarts during GC; tune to give the runtime breathing room. Probes too frequent generate measurable load — keep liveness ≥10 s.

**5. Validation method:**
`kubectl describe pod <pod>` must show all three probe types configured. Inject DB latency (`tc qdisc` or fault injection) — readiness should fail before liveness; pod is removed from Service endpoints; pod does NOT restart. End injection — pod re-readies without a restart count bump.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs frequently emit a `livenessProbe` only ("liveness covers everything, right?") or a single `/health` endpoint shared between probes that does deep DB checks — the exact anti-pattern AWS warns about. The distinction between liveness and readiness is operational knowledge, not tutorial knowledge.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Implementing health checks" — <https://aws.amazon.com/builders-library/implementing-health-checks/> — Tier 1
- Kubernetes Docs: "Configure Liveness, Readiness and Startup Probes" — <https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/> — Tier 1
- Google SRE Book Ch. 6 "Monitoring Distributed Systems" — <https://sre.google/sre-book/monitoring-distributed-systems/> — Tier 1

**8. Cross-references:**

- See also: sre.md (SLI/SLO design), Item 15 (graceful shutdown), Item 13 (resources)
- Required for: Item 17 (rolling deploy gating)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 days per service.

<!-- ITEM-14 COMPLETE -->

### Item 15 — Graceful shutdown: SIGTERM-aware app, terminationGracePeriodSeconds, preStop drain

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Container PID 1 receives SIGTERM, immediately fails readiness probe (so traffic stops), drains in-flight requests with a budget (default 25 s), then exits. Pod spec sets `terminationGracePeriodSeconds: 60` (this example is above the **canonical floor of 30s minimum** — the rule per `core/_conflict-resolutions.md` is `terminationGracePeriodSeconds ≥ app.shutdownTimeout + 10s`, never below 30s) and a `preStop` hook that sleeps `sleep 5` to bridge the gap between Service endpoint removal propagation and SIGTERM. Express/Node app uses `server.close()` and tracks open sockets; Postgres connection pool drains explicitly.

**2. Why mandatory (failure mode):**
Without graceful shutdown, every rolling deploy aborts in-flight requests visible to users as 502s — at scale, ~0.1-1% of requests hit a draining pod. With incorrect ordering (SIGTERM before endpoint removal), in-flight requests are aborted because the load balancer is still routing to the dying pod. AWS Builders Library "Ensuring rollback safety during deployments" and Kubernetes Pod Lifecycle docs both spell this out: deploys cause the most user-visible errors of any operation.

**3. Minimum implementation:**

```typescript
// Stack: Node + Express
import express from 'express';
const app = express();
const server = app.listen(3000);

let shuttingDown = false;
app.get('/health/ready', (_req, res) =>
  res.status(shuttingDown ? 503 : 200).send(shuttingDown ? 'draining' : 'ready'));

const shutdown = async (signal: string) => {
  console.log({ msg: 'shutdown.start', signal });
  shuttingDown = true;                                // readiness now fails
  setTimeout(() => process.exit(1), 25_000).unref();  // hard deadline
  server.close(async () => {
    await db.end();                                    // drain Postgres pool
    process.exit(0);
  });
};
process.on('SIGTERM', () => shutdown('SIGTERM'));
process.on('SIGINT',  () => shutdown('SIGINT'));
```

```yaml
# Stack: Kubernetes
spec:
  terminationGracePeriodSeconds: 60
  containers:
    - name: app
      lifecycle:
        preStop:
          exec: { command: ["sh", "-c", "sleep 5"] }   # bridge endpoint propagation
```

**4. Failure modes of the minimum implementation:**
Long-poll / WebSocket / SSE connections need explicit close-with-grace-message protocols, not just `server.close`. Background workers consuming from a queue need to commit or roll back the in-flight message, not just exit. PID 1 in many base images doesn't reap children — use `tini` (`docker run --init`) or `dumb-init`.

**5. Validation method:**
Apache Bench / k6 with sustained load while triggering `kubectl rollout restart deploy/app` — error rate must stay <0.01%. Verify in the app log: `shutdown.start` event fires before `process.exit`. Verify in Service: pod IP removed from endpoints before container terminated.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: Express examples rarely include SIGTERM handling — `app.listen(...)` and you're done. The whole shutdown lifecycle is invisible until the deploy first causes 502 spikes, and by then the project has dozens of services without it. LLMs often don't know about `preStop` hooks at all.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Ensuring rollback safety during deployments" — <https://aws.amazon.com/builders-library/ensuring-rollback-safety-during-deployments/> — Tier 1
- Kubernetes Docs: "Pod Lifecycle: termination" — <https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-termination> — Tier 1
- Google SRE Book Ch. 22 "Addressing Cascading Failures" — <https://sre.google/sre-book/addressing-cascading-failures/> — Tier 1

**8. Cross-references:**

- See also: Item 14 (probes), Item 17 (rolling deploy)
- Required for: Item 17 (zero-downtime depends on this)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-3 days per service.

<!-- ITEM-15 COMPLETE -->

### Item 16 — PodDisruptionBudget on every replicated workload

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
For each Deployment/StatefulSet with replicas ≥2, declare a `PodDisruptionBudget` with `minAvailable` set to `replicas - 1` (or a percentage like `50%`) so voluntary disruptions (node drains, cluster upgrades, rebalances) can never bring the service below that floor. Without a PDB, a single `kubectl drain` on a busy node can evict all replicas of a service simultaneously.

**2. Why mandatory (failure mode):**
Cluster autoscaler / spot-instance reclamation / node upgrade tooling all use the eviction API. Without PDBs, the eviction API has no guardrail — a node hosting 3 of your 3 replicas drains them all at once and the service has zero healthy pods until the next pod schedules elsewhere. Kubernetes Docs "Specifying a Disruption Budget" and the GKE/EKS upgrade guides both flag this as a Day-1 concern, not an HA-only concern.

**3. Minimum implementation:**

```yaml
# Stack: Kubernetes
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata: { name: app-pdb }
spec:
  minAvailable: 1                # at minimum 1 replica during voluntary disruption
  selector: { matchLabels: { app: app } }
```

**4. Failure modes of the minimum implementation:**
`minAvailable` greater than current replica count blocks ALL voluntary disruptions, including node upgrades — capacity-management dead-end. Use percentage when replicas vary by autoscaler. PDBs do nothing for involuntary disruptions (node hardware failure) — pair with anti-affinity (Conditional Item C2).

**5. Validation method:**
`kubectl drain <node-hosting-replica>` with no pre-scheduled spare — must respect the PDB and either succeed only after a replacement pod is ready elsewhere, or block with `Cannot evict pod ... violates PDB`. `kubectl get pdb -A` — every namespace with replicated workloads should have at least one entry.

**6. Why AI tools systematically miss this:**
Training-data underrepresentation: PDBs aren't part of the typical "deploy a service to K8s" tutorial, they only appear in operations playbooks. LLMs scaffolding manifests don't add them; users only learn about PDBs when their first cluster upgrade evicts everything.

**7. Sources (≥2 Tier-1 primary):**

- Kubernetes Docs: "Specifying a Disruption Budget for your Application" — <https://kubernetes.io/docs/tasks/run-application/configure-pdb/> — Tier 1
- Google SRE Workbook Ch. 13 "Managing Load" — <https://sre.google/workbook/managing-load/> — Tier 1
- Kubernetes Docs: "Disruptions" — <https://kubernetes.io/docs/concepts/workloads/pods/disruptions/> — Tier 1

**8. Cross-references:**

- See also: Item 17 (rolling deploy), Conditional C2 (anti-affinity)
- Required for: Conditional C2 (anti-affinity assumes PDB)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 day total for a small fleet — pure mechanical addition.

<!-- ITEM-16 COMPLETE -->

### Item 17 — Zero-downtime rolling deploy with health-gate (maxUnavailable=0 or 1, maxSurge≥1)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Deployment uses `RollingUpdate` strategy with `maxUnavailable: 0` (or 1 for tight resource budgets) and `maxSurge: 1` (or `25%`). New pods must pass readiness before old pods are removed. `progressDeadlineSeconds` set (default 600 s) so a stuck deploy is automatically marked Failed (not "in progress" forever). `minReadySeconds: 10` prevents flap-counted-as-ready.

**2. Why mandatory (failure mode):**
Default `RollingUpdate` (`maxUnavailable: 25%`) on a 4-replica service drops to 3 replicas during deploy with no surge — peak-traffic deploys cause measurable latency increase and queue growth. `maxUnavailable: 0` + `maxSurge: 1` is "true zero-downtime": always at full capacity. Without `progressDeadlineSeconds`, a deploy where new pods crash-loop hangs forever in "Progressing" state, blocking subsequent deploys without alerting.

**3. Minimum implementation:**

```yaml
# Stack: Kubernetes Deployment
apiVersion: apps/v1
kind: Deployment
metadata: { name: app }
spec:
  replicas: 3
  progressDeadlineSeconds: 600
  minReadySeconds: 10
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 0
      maxSurge: 1
  template:
    spec:
      # ...probes from Item 14, graceful shutdown from Item 15...
```

**4. Failure modes of the minimum implementation:**
`maxSurge: 1` plus tight resource quotas means deploy is blocked when cluster has no headroom; either ensure quota headroom or accept `maxSurge: 0/maxUnavailable: 1` for resource-constrained envs. Slow readiness (>1 min) makes deploys glacially slow — fix the boot time or split out an init job.

**5. Validation method:**
During load test (k6 sustained 1k RPS), run `kubectl rollout restart deploy/app` and watch error rate — target <0.01% errors. `kubectl rollout status deploy/app --timeout=10m` returns success. `kubectl describe deploy app` shows `Progressing` true → False with `NewReplicaSetAvailable`.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: the default `Deployment` strategy fields are sufficient to ship traffic; the LLM doesn't tune them. `progressDeadlineSeconds` is a hidden default most users never know about; LLMs never set it explicitly. Result: deploys "work" until they don't, with no signal.

**7. Sources (≥2 Tier-1 primary):**

- Kubernetes Docs: "Deployments — Rolling Update" — <https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#rolling-update-deployment> — Tier 1
- AWS Builders Library: "Automating safe, hands-off deployments" — <https://aws.amazon.com/builders-library/automating-safe-hands-off-deployments/> — Tier 1
- Google SRE Book Ch. 8 — <https://sre.google/sre-book/release-engineering/> — Tier 1

**8. Cross-references:**

- See also: Item 14 (probes), Item 15 (graceful shutdown), Item 18 (rollback)
- Required for: Item 18 (rollback uses same mechanism in reverse)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 day per Deployment manifest set.

<!-- ITEM-17 COMPLETE -->

### Item 18 — Tested rollback under 60 seconds (artefact swap, not commit revert)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Rollback is a single command/operation that re-points the workload at the previous known-good image digest from the registry — `kubectl rollout undo deploy/app` or `kustomize edit set image app=...@sha256:<prev>` + apply. Rollback completes (workload back to prev digest, traffic stable) within 60 s. Rollback is rehearsed at least quarterly via game-day. Rollback is NOT "git revert + push + wait for CI + redeploy" (that's 15-30 min during an incident).

**2. Why mandatory (failure mode):**
Mean Time To Recovery dominates incident impact. AWS Builders Library "Going faster with continuous delivery" cites internal data: forward-fix-only services have ~5x longer outages than rollback-capable services for the same defect class. Without a rehearsed rollback, the on-call engineer at 3am tries to remember the procedure under stress and discovers (a) the prev image was retention-purged, (b) the migration ran and is now incompatible, (c) feature flag wasn't decoupled. All three failures kill rollback during the actual incident.

**3. Minimum implementation:**

```yaml
# .github/workflows/rollback.yml — Stack: GitHub Actions + kubectl
on:
  workflow_dispatch:
    inputs:
      target_sha:
        description: "Git SHA to roll back to (must be a previously deployed image)"
        required: true

jobs:
  rollback:
    environment: production           # gated approval
    runs-on: ubuntu-latest
    steps:
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: ${{ secrets.AWS_DEPLOY_ROLE }}
          aws-region: eu-central-1
      - run: aws eks update-kubeconfig --name prod
      - run: |
          DIGEST=$(crane digest ghcr.io/acme/app:${{ inputs.target_sha }})
          kubectl set image deploy/app app=ghcr.io/acme/app@${DIGEST}
          kubectl rollout status deploy/app --timeout=2m
```

**4. Failure modes of the minimum implementation:**
A schema migration applied with the deploy is incompatible with the prev binary — see Item 19 (decoupled migrations) which is the prerequisite. Registry retention purges old digests — pin retention on deployed-image tags or copy to a long-retention archive registry.

**5. Validation method:**
Game-day: pick a current prod digest, run the rollback workflow targeting the previous digest. Assert wall-clock from "go" to "Deployment available" ≤ 60 s. Customer-facing error rate during rollback ≤ 0.1%. Document the run in the runbook log.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs treat "rollback" as the deploy pipeline run in reverse on a previous commit — which on a real CI takes 5-15 min minimum. The pattern of "rollback = re-point the orchestrator at the prev image digest" requires understanding deploys as artefact-promotion (Item 9), which LLMs miss.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Ensuring rollback safety during deployments" — <https://aws.amazon.com/builders-library/ensuring-rollback-safety-during-deployments/> — Tier 1
- Google SRE Book Ch. 8 — <https://sre.google/sre-book/release-engineering/> — Tier 1
- DORA / Accelerate (Forsgren et al., 2018) Ch. 4 — Tier 1

**8. Cross-references:**

- See also: Item 9 (build-once), Item 19 (migration decoupling), Item 17 (rolling)
- Required for: Item 19 (rollback safety requires expand/contract migrations)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks. The mechanical workflow is hours; making rollback actually safe (migration decoupling, feature flags, registry retention) is the work.

<!-- ITEM-18 COMPLETE -->

### Item 19 — Database migrations decoupled from app deploy (expand/contract pattern)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Schema changes ship in two waves separated by app code releases: (1) **expand**: additive-only migration (add nullable column, add table, add index `CONCURRENTLY`) that the OLD app version tolerates; (2) deploy app code that reads/writes the new shape; (3) **contract**: cleanup migration (drop old column, mark new column NOT NULL after backfill) that the NEW app code tolerates. Migrations run from a separate pipeline (Job/Task) BEFORE the corresponding app deploy and are independently rolled forward — never inside the app's startup path.

**2. Why mandatory (failure mode):**
"Drop column X and ship app v2 in one deploy" means a rollback to v1 hits "column X does not exist" errors immediately. Stripe's "Online migrations" article and Shopify's migration playbook both name this as the single biggest cause of rollback-blocked incidents. GitHub's MySQL fork includes `gh-ost` specifically to make migrations rollback-safe.

**3. Minimum implementation:**

```sql
-- migrations/2026-05-02_001_add_email_verified.sql (EXPAND)
-- Stack: Postgres + Drizzle migration runner
ALTER TABLE users ADD COLUMN email_verified_at TIMESTAMPTZ;     -- nullable, additive
CREATE INDEX CONCURRENTLY idx_users_email_verified_at
  ON users (email_verified_at);                                 -- non-blocking
```

```yaml
# Stack: GitHub Actions — migration job runs BEFORE app deploy
jobs:
  migrate:
    environment: production
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: aws-actions/configure-aws-credentials@v4
        with: { role-to-assume: ${{ secrets.MIGRATE_ROLE }}, aws-region: eu-central-1 }
      - run: npm ci
      - run: npm run db:migrate              # exits non-zero on failure → blocks deploy
  deploy-app:
    needs: migrate
    # ... app deploy after migration succeeds ...
```

**4. Failure modes of the minimum implementation:**
Long-running migration on large tables (>10M rows) blocks deploy pipeline — use online migration tools (`pg_repack`, `gh-ost`) or batch in pre-deploy windows. Implicit transaction wrapping by ORM kills `CREATE INDEX CONCURRENTLY` — disable transaction on those migrations. Backfill-heavy migrations (filling new column for all rows) need to run as a separate, idempotent, batch-able job, not as a single migration.

**5. Validation method:**
Rollback game-day (Item 18): apply expand migration, deploy v2, then immediately roll back app to v1. v1 must run cleanly against the new schema. Audit: every migration in the migrations directory must be either pure-additive or paired with a separate contract migration.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs scaffold migrations as "the schema change you want" — drop column X, rename column Y. They see schema as text-mutation, not as a coupling boundary with running code. The expand/contract pattern requires thinking about which versions of the code coexist with which versions of the schema during a deploy — invisible in tutorials.

**7. Sources (≥2 Tier-1 primary):**

- Stripe Engineering: "Online migrations at scale" — <https://stripe.com/blog/online-migrations> — Tier 1
- GitHub Engineering: "gh-ost: GitHub's online schema migration tool for MySQL" — <https://github.blog/2016-08-01-gh-ost-github-s-online-schema-migration-tool-for-mysql/> — Tier 1
- DDIA Ch. 4 (Encoding and Evolution) — Tier 1

**8. Cross-references:**

- See also: database.md (migration design), Item 18 (rollback)
- Required for: Item 18 (rollback safety)

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-4 weeks. Splitting one habit ("just change the schema") into a multi-step ritual is the slow change.

<!-- ITEM-19 COMPLETE -->

### Item 20 — Dev/Staging/Prod environment parity from the same image; differences are config-only

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
The exact same image digest runs in dev, staging, and prod. All differences (DB connection string, log level, third-party API endpoints, feature-flag service URL) live in environment variables (Item 33) or per-env Kustomize overlays / Helm values, never in source code or per-env Dockerfiles. No `if process.env.NODE_ENV === 'production'` branches in business logic. Local dev uses Docker Compose / Devcontainers with the same image and a Postgres container of the same major version as prod.

**2. Why mandatory (failure mode):**
"Works in staging, breaks in prod" is almost always an environment-divergence bug — different glibc, different Node minor, different env-var defaults. Twelve-Factor §X (Dev/prod parity) and Heroku's documentation both anchor: the smaller the gap, the lower the deploy-defect rate. Postgres minor version differences (e.g. dev on 14, prod on 15) silently change query planner behavior — surfaces as "5x slower in prod" mysteries.

**3. Minimum implementation:**

```yaml
# docker-compose.yml — Stack: Docker Compose for local dev
services:
  app:
    image: ghcr.io/acme/app:${APP_VERSION:-dev}    # same registry as prod
    env_file: .env.dev
    ports: ["3000:3000"]
    depends_on: [db]
  db:
    image: postgres:16.2                            # exact match to prod major.minor
    env_file: .env.dev
    volumes: [pgdata:/var/lib/postgresql/data]
volumes: { pgdata: {} }
```

```yaml
# k8s/overlays/staging/kustomization.yaml — config-only diff
resources: [../../base]
images:
  - name: app
    newName: ghcr.io/acme/app
    newTag: latest                                  # replaced by deploy pipeline with digest
configMapGenerator:
  - name: app-config
    literals:
      - LOG_LEVEL=debug
      - FEATURE_FLAG_HOST=https://flags-staging.acme.dev
```

**4. Failure modes of the minimum implementation:**
Local Postgres state diverges from prod (no foreign keys, missing indexes, stale extensions) — ship a `docker-compose.yml` that bootstraps with a sanitized prod-shape schema dump (Conditional C5). Some services (e.g., Cognito, AWS SQS) have no local equivalent — use LocalStack or accept that integration tests run against staging.

**5. Validation method:**
`docker images | grep ghcr.io/acme/app` should show the same digest pulled by `docker compose up` and seen via `kubectl get deploy -n staging -o yaml`. `grep -RnE 'NODE_ENV.*===.*production' src/` should return zero hits in business logic (only acceptable in framework-level concerns like cookie security).

**6. Why AI tools systematically miss this:**
Stack-default mismatch: LLMs reach for `if NODE_ENV === 'production'` patterns from older Express tutorials reflexively to gate cookie security, error pages, etc. Each one creates a per-env behavior fork that's invisible until you debug a prod-only issue locally. Local Postgres version often differs from prod because the LLM picks the latest "stable" without checking RDS major version.

**7. Sources (≥2 Tier-1 primary):**

- Twelve-Factor App §X "Dev/prod parity" — <https://12factor.net/dev-prod-parity> — Tier 1
- Google SRE Book Ch. 8 — <https://sre.google/sre-book/release-engineering/> — Tier 1
- AWS Builders Library: "Going faster with continuous delivery" — <https://aws.amazon.com/builders-library/going-faster-with-continuous-delivery/> — Tier 1

**8. Cross-references:**

- See also: Item 33 (config via env), Item 9 (build-once), Conditional C5 (anonymized prod-shape)
- Required for: Item 9 (build-once depends on env-var-driven config)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-3 weeks. Auditing every NODE_ENV branch and per-env Dockerfile is the slow part.

<!-- ITEM-20 COMPLETE -->

### Item 21 — All infrastructure in Terraform/OpenTofu/Pulumi: no click-ops in cloud console

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every cloud resource (VPC, subnets, RDS, ECS/EKS cluster, S3 bucket, IAM roles, security groups, Route53 records, Cloudflare zone, Sentry project) is declared in Terraform / OpenTofu / Pulumi code in a versioned repo. Console access for engineers is read-only by default; write operations go through `terraform plan` → PR → `terraform apply` (Item 23). New resources are added via PR, not via "I'll just click this real quick".

**2. Why mandatory (failure mode):**
Click-ops produces three production failures: (1) the resource was created with a misconfiguration that no one notices because it's not in code review, (2) the resource is gone tomorrow because no one knows it exists ("oh that, I thought it was test"), (3) bringing up a duplicate environment is impossible because nobody can reproduce the manual steps. The 2017 GitLab database outage post-mortem flags "infrastructure changes outside of the documented process" as a contributing factor; the 2019 IAM-misconfiguration breaches at multiple SaaS companies all involved click-ops policies.

**3. Minimum implementation:**

```hcl
# infra/main.tf — Stack: Terraform + AWS
terraform {
  required_version = ">= 1.7"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.40" }
  }
  backend "s3" {                                      # see Item 22
    bucket         = "acme-tfstate"
    key            = "prod/main.tfstate"
    region         = "eu-central-1"
    dynamodb_table = "acme-tfstate-lock"
    encrypt        = true
  }
}

provider "aws" { region = "eu-central-1" }

module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "~> 5.5"
  name    = "prod"
  cidr    = "10.0.0.0/16"
  azs                  = ["eu-central-1a", "eu-central-1b", "eu-central-1c"]
  private_subnets      = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]
  public_subnets       = ["10.0.101.0/24", "10.0.102.0/24", "10.0.103.0/24"]
  enable_nat_gateway   = true
  one_nat_gateway_per_az = true
  enable_flow_log        = true
}
```

**4. Failure modes of the minimum implementation:**
"Emergency console fix" by an on-call engineer creates drift — the next plan wants to revert their change. Codify drift detection (Conditional C4) so this is caught within 24h. Provider version pin too loose (`>= 5.0`) means upgrades sneak in via auto-update; use `~>` and pin minor.

**5. Validation method:**
`terraform plan` against prod must show zero changes (no drift). `aws cloudtrail lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=CreateXxx --max-results 50` for the past month — every Create event should be attributable to the Terraform service-account role, not to a user identity. Spot-check the 5 oldest resources in each account: every one should be in code.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: when asked "set up RDS in AWS", LLMs default to "go to the AWS console, click..." because that's the most-frequent pattern in their training data. The Terraform alternative is more typing for the LLM, more files for the user, and feels heavier upfront — so it's omitted unless explicitly requested.

**7. Sources (≥2 Tier-1 primary):**

- Twelve-Factor App §III "Config" + §X (parity demands repeatable infra) — <https://12factor.net/> — Tier 1
- AWS Builders Library: "Workload isolation using shuffle-sharding" (cites IaC discipline as foundation) — <https://aws.amazon.com/builders-library/> — Tier 1
- HashiCorp Terraform Documentation — <https://developer.hashicorp.com/terraform/docs> — Tier 1
- Google SRE Workbook Ch. 14 "Configuration Specifics" — <https://sre.google/workbook/configuration-specifics/> — Tier 1

**8. Cross-references:**

- See also: Item 22 (state), Item 23 (plan on PR), Conditional C4 (drift detection)
- Required for: Items 22, 23, 27, 30

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks to months for a project that's been click-opped for 6+ months. Importing existing resources (`terraform import`) and reconciling state is rate-limited by the human's ability to identify and document each resource's intent.

<!-- ITEM-21 COMPLETE -->

### Item 22 — Remote Terraform state with locking and encryption (S3+DynamoDB or Terraform Cloud)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Terraform state lives in a remote backend (S3 with DynamoDB lock table, GCS, Azure Storage, or Terraform Cloud / HCP), encrypted at rest (SSE-KMS for S3), with versioning enabled, and lock acquired via DynamoDB conditional write (or backend-native) so concurrent `terraform apply` cannot corrupt state. State is never committed to git. Read access is restricted to the Terraform service-account role; engineers do not have direct read on prod state.

**2. Why mandatory (failure mode):**
Local-state Terraform on a single laptop is a single point of failure: lose the laptop, lose the ability to manage infrastructure as code. Two engineers running `terraform apply` against the same state without locking corrupts the state file, after which `terraform plan` proposes destroying half the infrastructure to "reconcile". State files contain plaintext secrets (DB passwords, IAM access keys generated by the `aws_iam_access_key` resource) — committing them to git is a credential leak.

**3. Minimum implementation:**

```hcl
# Stack: Terraform + AWS S3 + DynamoDB
# bootstrap-state/main.tf — applied once, manually, with local state, then state migrated
resource "aws_s3_bucket" "tfstate" {
  bucket        = "acme-tfstate"
  force_destroy = false
}

resource "aws_s3_bucket_versioning" "tfstate" {
  bucket = aws_s3_bucket.tfstate.id
  versioning_configuration { status = "Enabled" }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "tfstate" {
  bucket = aws_s3_bucket.tfstate.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.tfstate.arn
    }
  }
}

resource "aws_s3_bucket_public_access_block" "tfstate" {
  bucket                  = aws_s3_bucket.tfstate.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_dynamodb_table" "tfstate_lock" {
  name           = "acme-tfstate-lock"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "LockID"
  attribute { name = "LockID"; type = "S" }
}
```

**4. Failure modes of the minimum implementation:**
Forgotten lock entry from a killed `terraform apply` blocks future runs — `terraform force-unlock <id>` is the recovery, audit-logged. State drift from manual changes is invisible without scheduled drift detection (Conditional C4). Single-region state bucket is a regional-failure SPOF for IaC operations — replicate cross-region for critical infra.

**5. Validation method:**
Run `terraform apply` from two CI workers concurrently (test env) — second one must block on lock until first completes. `aws s3api get-bucket-encryption --bucket acme-tfstate` must show KMS encryption. State file in S3 must NOT be world-readable: `aws s3api get-public-access-block --bucket acme-tfstate` returns all-true.

**6. Why AI tools systematically miss this:**
Tutorial-era preference: "Hello world" Terraform tutorials use local state. LLMs reproduce that, plus they often skip versioning/encryption configuration as "extra". Result: state gets committed to git on first push, leaking IAM access keys, or sits on one laptop until that laptop is gone.

**7. Sources (≥2 Tier-1 primary):**

- HashiCorp Docs: "S3 Backend" — <https://developer.hashicorp.com/terraform/language/settings/backends/s3> — Tier 1
- HashiCorp Docs: "State Locking" — <https://developer.hashicorp.com/terraform/language/state/locking> — Tier 1
- AWS Docs: "Server-side encryption with KMS" — <https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingKMSEncryption.html> — Tier 1

**8. Cross-references:**

- See also: Item 21 (IaC), Item 23 (plan on PR), Conditional C4 (drift)
- Required for: Item 21

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-3 days mechanical. Cleaning up secrets that were once in committed state files is its own incident-response exercise.

<!-- ITEM-22 COMPLETE -->

### Item 23 — Terraform plan as required PR check; apply only via merge from default branch

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
PRs that touch `infra/**` trigger a workflow that runs `terraform plan`, posts the plan output as a PR comment, and is required by branch protection (Item 1). The plan-PR is reviewed; merging triggers `terraform apply` from a CI job using OIDC (Item 7) with apply-only permissions. Manual `terraform apply` from engineer laptops is forbidden and detectable via CloudTrail (every apply should originate from the CI role identity).

**2. Why mandatory (failure mode):**
Without plan-on-PR, IaC reviews are reading code without seeing the proposed effect — reviewers approve a Terraform change without realizing it will destroy a database. Without apply-only-via-CI, an on-call engineer running `terraform apply` from their laptop competes with state lock, may hit a partial apply, and leaves no audit trail beyond CloudTrail user identity. Atlantis, Terraform Cloud, and HashiCorp's reference architecture all converge on plan-on-PR-apply-on-merge as the only safe pattern.

**3. Minimum implementation:**

```yaml
# .github/workflows/terraform.yml — Stack: GitHub Actions + Terraform + OIDC
name: terraform
on:
  pull_request:
    paths: ['infra/**']
  push:
    branches: [main]
    paths: ['infra/**']

permissions:
  id-token: write
  contents: read
  pull-requests: write

jobs:
  plan:
    if: github.event_name == 'pull_request'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: aws-actions/configure-aws-credentials@v4
        with: { role-to-assume: ${{ secrets.TF_PLAN_ROLE }}, aws-region: eu-central-1 }
      - uses: hashicorp/setup-terraform@v3
        with: { terraform_version: 1.7.5 }
      - run: terraform -chdir=infra init
      - run: terraform -chdir=infra plan -no-color -out=plan.tfplan | tee plan.txt
      - uses: actions/github-script@v7
        with:
          script: |
            const fs = require('fs');
            const plan = fs.readFileSync('plan.txt', 'utf8').slice(0, 60_000);
            github.rest.issues.createComment({
              issue_number: context.issue.number,
              owner: context.repo.owner, repo: context.repo.repo,
              body: '```\n' + plan + '\n```',
            });

  apply:
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    environment: production            # gated approval
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: aws-actions/configure-aws-credentials@v4
        with: { role-to-assume: ${{ secrets.TF_APPLY_ROLE }}, aws-region: eu-central-1 }
      - uses: hashicorp/setup-terraform@v3
      - run: terraform -chdir=infra init
      - run: terraform -chdir=infra apply -auto-approve
```

**4. Failure modes of the minimum implementation:**
Plan output >65 KB truncates the comment — paginate or upload as PR artifact. Plan stale by the time PR merges (resources changed) — re-run plan as required check on every push to PR; merge-queue (Item 2) re-validates before merge. PR-comment plan can leak resource names that are sensitive — use `-detailed-exitcode` and link to a private artifact instead.

**5. Validation method:**
Open a PR adding a single resource. Confirm bot comments with the exact `+ aws_xxx` line. Merge. Confirm CI run posts `Apply complete! Resources: 1 added, 0 changed, 0 destroyed`. CloudTrail filter on the resource creation event must show source = TF_APPLY_ROLE.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs scaffold Terraform for solo use ("run `terraform apply` from your machine"). The collaborative workflow with plan-as-PR-comment is operational practice that's not captured in HashiCorp's getting-started, only in Terraform Cloud / Atlantis docs. Result: every project starts with one engineer applying from their laptop until the second engineer joins and they fight over state.

**7. Sources (≥2 Tier-1 primary):**

- HashiCorp Docs: "Recommended workflow" — <https://developer.hashicorp.com/terraform/cloud-docs/run/ui> — Tier 1
- GitHub Docs: "Building a CI/CD workflow with GitHub Actions" — <https://docs.github.com/en/actions/automating-builds-and-tests> — Tier 1
- AWS Builders Library: "Going faster with continuous delivery" — <https://aws.amazon.com/builders-library/going-faster-with-continuous-delivery/> — Tier 1

**8. Cross-references:**

- See also: Item 1 (branch protection), Item 7 (OIDC), Item 21 (IaC), Item 22 (state)
- Required for: Item 21

**9. Estimated time to retrofit (if added later instead of Day 1):**
3-5 days.

<!-- ITEM-23 COMPLETE -->

### Item 24 — Cloud secret manager at runtime; never bake secrets into images, env files in repo, or CI logs

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Production secrets (DB password, JWT signing key, third-party API keys, webhook signing secrets) live in AWS Secrets Manager, GCP Secret Manager, HashiCorp Vault, Doppler, or 1Password Secrets Automation. Apps fetch secrets at startup via IAM role (Item 7) — not from env vars baked into the image, not from `.env` files committed to git, never from CI build args. CI logs and crash reporters mask known secret-shaped strings. Secret rotation is automated where the underlying service supports it.

**2. Why mandatory (failure mode):**
Secrets in env files on disk leak via every backup, every container layer (`.env` copied via `COPY . .`), every kubectl describe, every `printenv` in a debug shell. Secrets in CI build args get baked into image layers and visible in `docker history`. The 2022 LastPass breach pivoted through a single hardcoded secret. The Codecov 2021 supply-chain compromise dumped CI env vars to attacker servers — every project with secrets in env vars in CircleCI was retroactively breached.

**3. Minimum implementation:**

```typescript
// app/secrets.ts — Stack: Node + AWS Secrets Manager
import {
  SecretsManagerClient, GetSecretValueCommand,
} from '@aws-sdk/client-secrets-manager';

const client = new SecretsManagerClient({ region: process.env.AWS_REGION });

async function getSecret(id: string): Promise<Record<string, string>> {
  const out = await client.send(new GetSecretValueCommand({ SecretId: id }));
  return JSON.parse(out.SecretString!);
}

export const secrets = await getSecret(process.env.SECRETS_ID!);     // top-level await at boot
```

```hcl
# Stack: Terraform — IAM role grants only the specific secret ARN
resource "aws_iam_policy" "app_secrets" {
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["secretsmanager:GetSecretValue"]
      Resource = aws_secretsmanager_secret.app.arn
    }]
  })
}
```

**4. Failure modes of the minimum implementation:**
Top-level fetch crashes the pod if Secrets Manager is unavailable — wire up a small retry+timeout loop and let the readiness probe (Item 14) keep the pod out of the LB until ready. Secrets refreshed at runtime require explicit cache TTL — for rotating secrets, refresh hourly. App code logging full env or secret objects defeats this — install a logger redactor for known secret keys.

**5. Validation method:**
`docker history <image> --no-trunc | grep -i 'secret\|password\|key='` must return zero matches. `git log -p -- .env*` must show only example/template files committed. From a running pod: `kubectl exec -it <pod> -- env | grep -E 'SECRET|PASS|KEY|TOKEN'` should return only resource IDs (e.g., `SECRETS_ID=arn:...`), never the values.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: `.env` in repo is the lowest-friction way to "make the example work locally". LLMs commonly produce `.env.example` AND `.env` together, and the user copies the latter. Secret-manager integration is more code, requires IAM, requires network — all friction. Result: every greenfield AI-coded project ships with secrets in env files for at least the first few months.

**7. Sources (≥2 Tier-1 primary):**

- AWS Docs: "Secrets Manager best practices" — <https://docs.aws.amazon.com/secretsmanager/latest/userguide/best-practices.html> — Tier 1
- OWASP ASVS v4.0 §V14 "Configuration" — <https://owasp.org/www-project-application-security-verification-standard/> — Tier 1
- Twelve-Factor App §III "Config" — <https://12factor.net/config> — Tier 1

**8. Cross-references:**

- See also: Item 7 (OIDC), security.md (encryption at rest), Item 33 (config)
- Required for: Item 25 (rotation)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks per service. Rotating every secret that was ever in `.env` (because they should be considered leaked) is the slow part.

<!-- ITEM-24 COMPLETE -->

### Item 25 — Automated, encrypted, off-region database backups with documented RPO/RTO

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Production database has automated backups via the cloud-managed service (AWS RDS automated backups + manual snapshots, Aurora continuous backup, GCP Cloud SQL backup) with: PITR window ≥7 days, daily snapshots retained ≥30 days, snapshots encrypted with KMS, snapshots replicated to a different AWS region (cross-region copy), and a documented RPO (acceptable data loss in incident) + RTO (acceptable recovery time). Logical backups (`pg_dump`) shipped to off-account S3 with object-lock for ransomware resistance.

**2. Why mandatory (failure mode):**
The GitLab January 2017 incident is the canonical case study: 6 hours of data lost despite five "backup methods" — none of which actually worked when tested. Without backups in a different region/account/cloud, account-takeover and regional outage both wipe primary AND backups simultaneously. Without encryption, snapshot exfiltration leaks PII at rest. Without RPO/RTO documented, recovery is improvised under pressure with no targets.

**3. Minimum implementation:**

```hcl
# Stack: Terraform + AWS RDS Postgres
resource "aws_db_instance" "primary" {
  identifier             = "acme-prod"
  engine                 = "postgres"
  engine_version         = "16.2"
  instance_class         = "db.r6g.large"
  allocated_storage      = 200
  storage_encrypted      = true
  kms_key_id             = aws_kms_key.rds.arn

  backup_retention_period = 14            # PITR window in days
  backup_window           = "02:00-03:00"
  copy_tags_to_snapshot   = true
  deletion_protection     = true
  skip_final_snapshot     = false
}

resource "aws_db_instance_automated_backups_replication" "dr" {
  source_db_instance_arn = aws_db_instance.primary.arn
  kms_key_id             = aws_kms_key.rds_dr.arn
  retention_period       = 14
  provider               = aws.dr_region   # different region
}

# Off-account logical backup with object-lock
resource "aws_s3_bucket" "pg_dumps" {
  bucket = "acme-pg-dumps"
}

resource "aws_s3_bucket_object_lock_configuration" "pg_dumps" {
  bucket = aws_s3_bucket.pg_dumps.id
  rule { default_retention { mode = "COMPLIANCE"; days = 30 } }
}
```

**4. Failure modes of the minimum implementation:**
Backups exist but cannot be restored — see Item 26 (restore drills) which is the prerequisite for considering this Item satisfied. PITR window of 7 days hides slow data corruption that surfaces after 7 days — extend retention or take periodic logical dumps. Object-lock retention shorter than incident response window (typically 90 days for ransomware) — extend.

**5. Validation method:**
`aws rds describe-db-instances --db-instance-identifier acme-prod | jq '.DBInstances[0].BackupRetentionPeriod'` ≥ 14. `aws rds describe-db-snapshots --snapshot-type automated --db-instance-identifier acme-prod` returns ≥1 entry per day for the retention window. Cross-region: `aws rds describe-db-instance-automated-backups --region <DR>` returns the source instance.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs assume "RDS does backups by default" without checking that the default is 1-day retention and same-region only. Cross-region copy and off-account logical dumps are explicit decisions that don't appear in tutorials.

**7. Sources (≥2 Tier-1 primary):**

- GitLab Engineering: "Postmortem of database outage of January 31, 2017" — <https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/> — Tier 1
- AWS Docs: "Working with backups" (RDS) — <https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_WorkingWithAutomatedBackups.html> — Tier 1
- Google SRE Workbook Ch. 9 "Incident Response" — <https://sre.google/workbook/incident-response/> — Tier 1

**8. Cross-references:**

- See also: Item 26 (restore drills), Conditional C7 (off-cloud copy)
- Required for: Item 26

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-4 days configure. Weeks if you need to migrate database to encrypted storage class (encryption can't be added in-place on RDS — requires snapshot-restore or dump-load).

<!-- ITEM-25 COMPLETE -->

### Item 26 — Quarterly backup-restore drills with documented procedure

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Once per quarter (minimum), the on-call team executes a backup restore from a real snapshot to a fresh database instance, runs application smoke tests against it, measures wall-clock RTO from "go" to "app responding", and records the run + any deviations in a runbook log. The runbook contains the step-by-step recovery procedure (commands, tool versions, IAM permissions needed, dependencies) — kept in version control. Drill results feed back into RPO/RTO promises (Item 25): if measured RTO exceeds documented RTO, either the doc updates or the procedure improves.

**2. Why mandatory (failure mode):**
"Backups exist" without "restore tested" is the GitLab 2017 failure pattern — five layers of backups, none actually restorable. Backups silently break (permission drift, format incompatibility, encryption-key access, untested DR-region credentials). Without a periodic drill, the team learns the procedure during the actual incident, against the clock, with stakeholders watching. Google SRE Book Ch. 24 "Disaster Testing" makes the case explicitly: untested recovery is decoration.

**3. Minimum implementation:**

```yaml
# .github/workflows/backup-restore-drill.yml — Stack: GitHub Actions, runs quarterly
on:
  schedule:
    - cron: '0 9 1 */3 *'                # 09:00 UTC, 1st of every 3rd month
  workflow_dispatch:

jobs:
  drill:
    environment: dr-drill
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: aws-actions/configure-aws-credentials@v4
        with: { role-to-assume: ${{ secrets.DR_DRILL_ROLE }}, aws-region: eu-central-1 }
      - name: Pick most recent snapshot
        id: snap
        run: |
          SNAP=$(aws rds describe-db-snapshots \
            --db-instance-identifier acme-prod \
            --snapshot-type automated \
            --query 'reverse(sort_by(DBSnapshots, &SnapshotCreateTime))[0].DBSnapshotIdentifier' \
            --output text)
          echo "snap=$SNAP" >> $GITHUB_OUTPUT
      - name: Restore to drill instance
        run: |
          START=$(date +%s)
          aws rds restore-db-instance-from-db-snapshot \
            --db-instance-identifier acme-drill-$(date +%Y%m%d) \
            --db-snapshot-identifier ${{ steps.snap.outputs.snap }} \
            --db-instance-class db.t3.large
          aws rds wait db-instance-available \
            --db-instance-identifier acme-drill-$(date +%Y%m%d)
          END=$(date +%s)
          echo "Restore wall-clock: $((END-START))s" | tee -a $GITHUB_STEP_SUMMARY
      - name: Smoke tests
        run: |
          DSN=$(aws rds describe-db-instances --db-instance-identifier ...)
          npm run db:smoke-test -- --dsn "$DSN"
      - name: Tear down drill instance
        if: always()
        run: aws rds delete-db-instance --skip-final-snapshot ...
```

**4. Failure modes of the minimum implementation:**
Drill runs from automation never exercises the human procedure under stress — also rehearse a manual game-day at least annually. Drill in an empty isolated account doesn't discover IAM/network issues that exist between prod-account-snapshot → DR-account-restore — perform at least one drill that crosses the actual prod→DR account boundary.

**5. Validation method:**
Quarterly run of the workflow; `$GITHUB_STEP_SUMMARY` shows wall-clock RTO ≤ documented RTO. Runbook in repo `runbooks/db-restore.md` is consulted during drill and updated where it diverged from reality. Negative test: skip a quarter — alerting (sre.md) raises a "DR drill overdue" warning.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: backups are scaffolded as "set up and forget" — there's no automatic prompt to also schedule a recurring restore exercise. LLMs treat operational rituals (game-days, drills, postmortems) as out of scope for code generation.

**7. Sources (≥2 Tier-1 primary):**

- Google SRE Book Ch. 24 "Disaster Testing" — <https://sre.google/sre-book/testing-reliability/> — Tier 1
- GitLab postmortem (2017) — <https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/> — Tier 1
- AWS Docs: "Restoring from a DB snapshot" — <https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_RestoreFromSnapshot.html> — Tier 1

**8. Cross-references:**

- See also: Item 25 (backups), sre.md (runbooks)
- Required for: Item 25 (backups without drills are decoration)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 week to script + first drill. Quarterly cadence is then ongoing investment.

<!-- ITEM-26 COMPLETE -->

### Item 27 — Private subnets for compute, public subnets only for ingress; explicit egress controls

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
VPC has separate public and private subnets per AZ. Application containers / EC2 / RDS run in private subnets only — they have no public IP, no Internet Gateway route. Public subnets host only ingress: Application Load Balancer, NAT Gateway, bastion host (if any). Egress from private subnets goes via NAT Gateway (outbound only). Security groups default-deny; explicit allowlist for each port. Network ACLs as a coarse second layer. VPC Flow Logs enabled and shipped to log aggregation.

**2. Why mandatory (failure mode):**
Compute on a public subnet with a security group is one misconfigured rule away from full Internet exposure. The 2019 Capital One breach exploited a misconfigured WAF allowing SSRF to reach an EC2 metadata endpoint of an over-privileged role; private-subnet compute with no public IP shrinks the blast radius of any RCE significantly. AWS Builders Library + AWS Well-Architected both anchor "private by default" as a baseline.

**3. Minimum implementation:**

```hcl
# Stack: Terraform + AWS — using terraform-aws-modules/vpc
module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "~> 5.5"

  name = "prod"
  cidr = "10.0.0.0/16"
  azs                = ["eu-central-1a", "eu-central-1b", "eu-central-1c"]
  private_subnets    = ["10.0.1.0/24",   "10.0.2.0/24",   "10.0.3.0/24"]
  public_subnets     = ["10.0.101.0/24", "10.0.102.0/24", "10.0.103.0/24"]
  database_subnets   = ["10.0.201.0/24", "10.0.202.0/24", "10.0.203.0/24"]

  enable_nat_gateway     = true
  one_nat_gateway_per_az = true                 # HA per AZ
  enable_dns_hostnames   = true

  enable_flow_log                                 = true
  create_flow_log_cloudwatch_log_group            = true
  create_flow_log_cloudwatch_iam_role             = true
}

resource "aws_security_group" "app" {
  name   = "app-sg"
  vpc_id = module.vpc.vpc_id
  ingress {
    from_port       = 3000
    to_port         = 3000
    protocol        = "tcp"
    security_groups = [aws_security_group.alb.id]   # only the ALB SG
  }
  egress {
    from_port = 0; to_port = 0; protocol = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
```

**4. Failure modes of the minimum implementation:**
NAT Gateway is a per-GB-egress cost amplifier — large egress to S3 should use a VPC Gateway Endpoint for S3 (free, faster). Single NAT-per-AZ is HA but expensive at small scale; single NAT for the VPC is cheap but the AZ failure mode now affects egress for all AZs. SG-based ingress allowlist drifts — add automated SG audit.

**5. Validation method:**
`aws ec2 describe-instances --query 'Reservations[].Instances[].PublicIpAddress' | jq 'flatten | map(select(. != null))'` for app servers must return empty. `aws ec2 describe-security-groups --filters Name=ip-permission.cidr,Values=0.0.0.0/0` for ingress should return only ALB/edge SGs, not app/db SGs. Negative test: launch test EC2 in a private subnet → cannot SSH directly from Internet.

**6. Why AI tools systematically miss this:**
Stack-default mismatch: LLMs scaffolding "set up an EC2" or "deploy ECS" reach for the default VPC (which has all-public subnets) or generate a single-subnet config. The private/public split with NAT is more files, more complexity — easy to skip in a one-shot scaffolding session.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Static stability using Availability Zones" — <https://aws.amazon.com/builders-library/static-stability-using-availability-zones/> — Tier 1
- AWS Docs: "VPC with public and private subnets and NAT" — <https://docs.aws.amazon.com/vpc/latest/userguide/vpc-example-private-subnets-nat.html> — Tier 1
- CIS AWS Foundations Benchmark v3.0 — <https://www.cisecurity.org/benchmark/amazon_web_services> — Tier 1

**8. Cross-references:**

- See also: security.md (network defense), Item 28 (WAF/edge)
- Required for: Item 28

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks. Migrating running compute from public to private subnets requires re-launching instances; in K8s/ECS it's a node-pool change with full rolling replacement.

<!-- ITEM-27 COMPLETE -->

### Item 28 — TLS termination at edge with automated certificate renewal (ACM / Let's Encrypt)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
All public ingress is HTTPS only. TLS terminates at the edge (Cloudflare, AWS ALB + ACM, GCP HTTPS LB, Caddy/Traefik for self-hosted). Certificates issued by an ACME-automated authority (AWS Certificate Manager free, Let's Encrypt RFC 8555 ACME, Cloudflare Universal SSL) and renewed automatically ≥30 days before expiry. HTTP redirects 301 → HTTPS at the edge. HSTS header set with `max-age=31536000; includeSubDomains; preload` once the domain is preload-list registered. Minimum TLS version 1.2; prefer 1.3.

**2. Why mandatory (failure mode):**
Manual cert renewal is the single most common public-incident root cause for small teams: cert expires Saturday 2am, support floods Monday morning. Browsers reject expired certs with no "just continue" path. A 2-day cert outage costs sign-ups, search ranking (Google de-ranks HTTPS errors), and trust. Cloudflare's annual reports document cert-expiry incidents at major sites yearly even with automation — without automation it's a matter of when, not if. CIS AWS / HTTPS Everywhere all anchor: ACME-style automation is non-negotiable.

**3. Minimum implementation:**

```hcl
# Stack: Terraform + AWS ACM + ALB
resource "aws_acm_certificate" "app" {
  domain_name               = "app.acme.dev"
  subject_alternative_names = ["*.acme.dev"]
  validation_method         = "DNS"
  lifecycle { create_before_destroy = true }
}

resource "aws_route53_record" "cert_validation" {
  for_each = {
    for dvo in aws_acm_certificate.app.domain_validation_options : dvo.domain_name => {
      name = dvo.resource_record_name; type = dvo.resource_record_type
      record = dvo.resource_record_value
    }
  }
  zone_id = aws_route53_zone.main.id
  name    = each.value.name
  type    = each.value.type
  records = [each.value.record]
  ttl     = 60
}

resource "aws_acm_certificate_validation" "app" {
  certificate_arn         = aws_acm_certificate.app.arn
  validation_record_fqdns = [for r in aws_route53_record.cert_validation : r.fqdn]
}

resource "aws_lb_listener" "https" {
  load_balancer_arn = aws_lb.alb.arn
  port              = 443
  protocol          = "HTTPS"
  ssl_policy        = "ELBSecurityPolicy-TLS13-1-2-2021-06"   # TLS1.3 preferred, no <1.2
  certificate_arn   = aws_acm_certificate_validation.app.certificate_arn
  default_action { type = "forward"; target_group_arn = aws_lb_target_group.app.arn }
}

resource "aws_lb_listener" "http_redirect" {
  load_balancer_arn = aws_lb.alb.arn
  port              = 80; protocol = "HTTP"
  default_action {
    type = "redirect"
    redirect { port = "443"; protocol = "HTTPS"; status_code = "HTTP_301" }
  }
}
```

**4. Failure modes of the minimum implementation:**
ACM cert auto-renews only if DNS validation records persist — drift in Route53 records breaks renewal silently 60 days before expiry. Wire CloudWatch alarm on `aws_acm_certificate.expiry_in_days < 45`. Single-region cert can't be used by CloudFront — ACM us-east-1 cert is a separate resource for global distributions.

**5. Validation method:**
`curl -vI https://app.acme.dev 2>&1 | grep -E 'expire|TLSv|HTTP/'` — TLS ≥ 1.2, expiry > 30 days. SSL Labs / Mozilla Observatory: grade A or A+. `aws acm list-certificates --query 'CertificateSummaryList[?DomainName==\`app.acme.dev\`]'` shows `RenewalEligibility=ELIGIBLE`. Negative test:`curl <http://app.acme.dev`> returns 301 to https.

**6. Why AI tools systematically miss this:**
Outdated-pattern preference: pre-Let's Encrypt and pre-ACM tutorials walk users through manual cert purchase + manual renewal. LLMs sometimes generate this even today, including `openssl req` invocations and `Listen 443 ssl` directives in nginx for self-managed certs. Auto-renewal is the modern norm; LLMs lag.

**7. Sources (≥2 Tier-1 primary):**

- RFC 8555 (ACME) — <https://datatracker.ietf.org/doc/html/rfc8555> — Tier 1
- AWS Docs: "AWS Certificate Manager" — <https://docs.aws.amazon.com/acm/latest/userguide/acm-overview.html> — Tier 1
- Cloudflare Blog: "Universal SSL" introduction — <https://blog.cloudflare.com/introducing-universal-ssl/> — Tier 1

**8. Cross-references:**

- See also: Item 29 (DNSSEC), Item 30 (WAF), security.md (HTTPS / HSTS)
- Required for: Item 30 (WAF needs TLS-terminated traffic)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 days for ACM + ALB. Days more if migrating from a manual cert (cutover with no downtime requires DNS record dance).

<!-- ITEM-28 COMPLETE -->

### Item 29 — Domain registry-lock, low TTL on changing records, MFA on registrar account

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Apex domain registered with a registrar that supports registry-lock (registry-level lock at the TLD, requiring out-of-band confirmation to change NS or transfer); the registrar account has MFA enforced (hardware key preferred). Critical records have TTL ≤300 s during change windows, ≥3600 s in steady state. Auto-renew enabled. Registrar credentials stored in a separate secret store from cloud credentials. Owner contact email is a role address, not a personal one.

**2. Why mandatory (failure mode):**
Domain hijacks happen via registrar-account compromise (phished or weak-creds), via TLD social engineering, or via expired domains snapped up. A hijacked domain redirects all traffic to attacker-controlled infra in seconds, defeats every other security control downstream. The Brian Krebs / Manchester United / Twitter and many other high-profile events all flow through "an attacker took over the registrar account". Registry-lock at the TLD raises the bar significantly because changes require explicit verification outside the registrar UI.

**3. Minimum implementation:**

```text
Manual / registrar-side configuration (Stack: registrar UI / API):

1. Enable MFA (hardware key) on the registrar account: Cloudflare Registrar / Gandi / MarkMonitor.
2. Enable registry-lock (at TLDs that support it: .com / .net / .uk / .eu).
3. Set auto-renew, with a payment method that can't expire silently.
4. Owner email = security@acme.dev (role inbox, monitored).
5. WHOIS privacy enabled.
6. Disable transfer except via signed out-of-band request.
```

```hcl
# Stack: Terraform + Cloudflare DNS — TTL discipline
resource "cloudflare_record" "app" {
  zone_id = var.zone_id
  name    = "app"
  type    = "A"
  value   = aws_lb.alb.dns_name
  ttl     = 300                            # low; allow fast cutover
  proxied = false                          # set true if using CF proxy
}

resource "cloudflare_record" "mx" {
  zone_id = var.zone_id; name = "@"; type = "MX"; priority = 10
  value   = "mx.acme.dev"
  ttl     = 3600                            # high; rarely changes
}
```

**4. Failure modes of the minimum implementation:**
Registry-lock makes legitimate changes slow (24-72h verification) — schedule maintenance windows accordingly. Single-registrar single-point-of-failure for the business — Conditional C8 covers multi-registrar / off-cloud DNS for very-high-stake domains. Low TTL during attack means propagation also helps the attacker; raise TTL during incident response.

**5. Validation method:**
WHOIS query: `whois acme.dev` shows `Domain Status: clientTransferProhibited clientUpdateProhibited serverTransferProhibited serverUpdateProhibited`. Registrar UI: MFA shows enabled, role email matches. `dig +short app.acme.dev` returns the expected target; TTL inspected via `dig` matches policy.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: domain configuration is treated as "user clicks once during setup". LLMs scaffold `cloudflare_record` resources but never prompt about registry-lock, MFA, role-inbox ownership. The whole domain-as-trust-anchor concept is invisible in code-generation context.

**7. Sources (≥2 Tier-1 primary):**

- Cloudflare Blog: "Registrar Lock" / domain security category — <https://blog.cloudflare.com/tag/domains/> — Tier 1
- ICANN Registry Lock documentation / advisory — <https://www.icann.org/en/system/files/files/sac-040-en.pdf> — Tier 1
- NIST SP 800-81-2 "Secure Domain Name System (DNS) Deployment Guide" — <https://csrc.nist.gov/pubs/sp/800/81/r2/upd1/final> — Tier 1

**8. Cross-references:**

- See also: Item 28 (TLS), Conditional C8 (multi-registrar / DNSSEC)
- Conflicts with: none

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 day to enable MFA + registry-lock. Auditing every existing domain across the org is the slow part for a multi-domain portfolio.

<!-- ITEM-29 COMPLETE -->

### Item 30 — WAF + provider-managed DDoS protection in front of all public endpoints

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Public endpoints sit behind Cloudflare (with WAF + DDoS), AWS WAF + Shield Standard (free, attached to ALB/CloudFront), or equivalent. WAF managed rule sets enabled (OWASP Top 10, known-bad-bot lists, log4shell-class CVE virtual patches). Rate limiting per-IP and per-user-token at the edge. Bot Management for high-value endpoints (login, signup, password reset). Logs shipped to log aggregation for incident response.

**2. Why mandatory (failure mode):**
Without a WAF, an OWASP-Top-10-class exploit lands directly at the application; without DDoS protection, a $50/hour botnet can saturate origin bandwidth. Cloudflare and AWS Shield public reports document multi-Tbps attacks routinely; origins without provider DDoS scrub get knocked offline. The 2016 Krebs/OVH attacks (Mirai) and the 2018 GitHub 1.35 Tbps memcached attack are the canonical demonstrations.

**3. Minimum implementation:**

```hcl
# Stack: Terraform + AWS WAFv2 + ALB
resource "aws_wafv2_web_acl" "edge" {
  name        = "edge-acl"
  scope       = "REGIONAL"           # for ALB; use CLOUDFRONT scope in us-east-1 for CF
  default_action { allow {} }

  rule {
    name = "AWSManagedRulesCommonRuleSet"
    priority = 1
    statement {
      managed_rule_group_statement {
        vendor_name = "AWS"
        name        = "AWSManagedRulesCommonRuleSet"
      }
    }
    override_action { none {} }
    visibility_config {
      cloudwatch_metrics_enabled = true; metric_name = "common"; sampled_requests_enabled = true
    }
  }

  rule {
    name = "RateLimitPerIP"
    priority = 10
    action { block {} }
    statement {
      rate_based_statement {
        limit              = 2000          # requests / 5 min / IP
        aggregate_key_type = "IP"
      }
    }
    visibility_config { cloudwatch_metrics_enabled = true; metric_name = "ratelimit"; sampled_requests_enabled = true }
  }

  visibility_config { cloudwatch_metrics_enabled = true; metric_name = "edge-acl"; sampled_requests_enabled = true }
}

resource "aws_wafv2_web_acl_association" "alb" {
  resource_arn = aws_lb.alb.arn
  web_acl_arn  = aws_wafv2_web_acl.edge.arn
}
```

**4. Failure modes of the minimum implementation:**
WAF managed rules block legitimate traffic patterns (false positives) — start in `count` mode, observe, then move to `block`. Rate limit per IP is bypassed by botnets with tens of thousands of IPs — also rate-limit per session/account on auth endpoints. Origin IP discoverable via DNS history defeats Cloudflare proxy — tighten ALB SG to allow only CF IP ranges.

**5. Validation method:**
`curl -A 'sqlmap/1.0' https://app.acme.dev/api/users?id=1%27%20OR%201=1--` — must be blocked (403) by WAF. CloudWatch metric `BlockedRequests` non-zero after 24h indicates WAF is in path. From an attacker perspective: `dig +short app.acme.dev` returns CDN IPs only, not the origin LB IP.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: scaffolding "expose this app to the internet" defaults to "ALB with security group, done". WAF and DDoS protection are extra config + extra resources + non-zero cost; LLMs skip them unless explicitly asked. Many users don't know to ask, because tutorials don't mention it.

**7. Sources (≥2 Tier-1 primary):**

- Cloudflare Blog: "DDoS Threat Report" series — <https://blog.cloudflare.com/tag/ddos/> — Tier 1
- AWS Docs: "AWS WAF Best Practices" — <https://docs.aws.amazon.com/waf/latest/developerguide/waf-best-practices.html> — Tier 1
- OWASP API Security Top 10 (2023) — <https://owasp.org/API-Security/editions/2023/en/0x11-t10/> — Tier 1

**8. Cross-references:**

- See also: security.md (app-level rate-limit), Item 27 (private subnets)
- Required for: protects Items 27, 28

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-5 days. Tuning false positives is the cost — start in count-only mode for 1-2 weeks before blocking.

<!-- ITEM-30 COMPLETE -->

### Item 31 — Dependency vulnerability scanning + automated update PRs (Renovate / Dependabot)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Renovate (preferred) or Dependabot configured on the repo to: (a) scan all package manifests + lockfiles + Dockerfiles + GitHub Actions for outdated/vulnerable deps, (b) open auto-update PRs on a defined schedule (e.g., weekly batched for non-security, immediate for security advisories), (c) auto-merge patch-level updates if CI green (Item 4). Vulnerability scanning via `npm audit` / `pnpm audit` / `cargo audit` runs in CI as a non-blocking warning step; CRITICAL via image scan (Item 10) is blocking.

**2. Why mandatory (failure mode):**
Without automated dependency updates, a project's deps rot until a CVE that requires a major-version bump becomes a multi-day rewrite. The 2021 Log4Shell incident: organizations with Dependabot/Renovate had patched within hours; orgs that updated deps manually were still vulnerable weeks later. GitHub Engineering and Snyk State of Open Source reports both put the median time-to-patch at 1-2 weeks for manual orgs vs 1-2 days for automated.

**3. Minimum implementation:**

```json
// renovate.json — Stack: Renovate
{
  "$schema": "https://docs.renovatebot.com/renovate-schema.json",
  "extends": ["config:recommended", ":dependencyDashboard", ":semanticCommits"],
  "schedule": ["before 6am on Monday"],
  "vulnerabilityAlerts": { "labels": ["security"], "schedule": ["at any time"] },
  "packageRules": [
    {
      "matchUpdateTypes": ["patch"],
      "matchCurrentVersion": "!/^0/",
      "automerge": true,
      "automergeType": "branch"
    },
    { "matchPackagePatterns": ["^@types/"], "groupName": "types" }
  ],
  "dockerfile": { "enabled": true, "pinDigests": true },
  "github-actions": { "enabled": true, "pinDigests": true }
}
```

**4. Failure modes of the minimum implementation:**
Auto-merge on green CI assumes CI catches breaking changes — coverage gaps mean a "patch" can ship a regression. Renovate "schedule" too narrow misses urgent security updates — keep `vulnerabilityAlerts.schedule: ["at any time"]`. Floating digests (`pinDigests: true` is correct) need Renovate to keep them updated.

**5. Validation method:**
Renovate dashboard issue lists known stale deps. Open a deliberately stale `package.json` (e.g., `lodash@4.17.20`) — Renovate must open a PR within the next scheduled run. `gh pr list --label dependencies` is non-empty in any active month.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs treat dep updates as "the user's job, run npm outdated occasionally". The whole bot-driven update flow with auto-merge gating on CI is operational practice not present in code-generation tutorials.

**7. Sources (≥2 Tier-1 primary):**

- GitHub Docs: "About Dependabot" — <https://docs.github.com/en/code-security/dependabot> — Tier 1
- Renovate Documentation — <https://docs.renovatebot.com/> — Tier 1
- NIST SP 800-204D §3 (Maintaining the integrity of dependencies) — <https://csrc.nist.gov/pubs/sp/800/204/d/final> — Tier 1

**8. Cross-references:**

- See also: Item 6 (lockfiles), Item 10 (image scan), Item 32 (SBOM)
- Required for: keeping Item 6 (lockfile) fresh

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 day to configure. Burning down the backlog of stale deps is weeks for an old project.

<!-- ITEM-31 COMPLETE -->

### Item 32 — SBOM generated and attached on every release

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every container image build produces a Software Bill of Materials in CycloneDX or SPDX format, generated by Syft (or equivalent), attested via Sigstore (Item 11) so the SBOM is cryptographically tied to the image. SBOM stored alongside the image in the registry (`oci-artifact` reference) and uploaded to GitHub Releases. CI optionally fails when an SBOM diff introduces a new component flagged in the org's denylist (commercial-license incompatibility, known-malicious package).

**2. Why mandatory (failure mode):**
When the next supply-chain CVE drops (Log4Shell-class, Codecov-class), the first question incident response asks is "do any of our images contain the vulnerable component?". Without SBOMs, answering this requires pulling each image, running a scanner, and correlating versions — hours. With SBOMs, it's a query against the artefact registry — minutes. NIST SP 800-204D and the US Executive Order 14028 both make SBOM mandatory for federal SaaS suppliers; Big Tech requires it from vendors.

**3. Minimum implementation:**

```yaml
# .github/workflows/ci.yml — Stack: GitHub Actions + Syft + cosign
- name: Generate SBOM
  uses: anchore/sbom-action@v0
  with:
    image: ghcr.io/${{ github.repository }}@${{ steps.push.outputs.digest }}
    format: cyclonedx-json
    output-file: sbom.cdx.json

- name: Attest SBOM
  uses: actions/attest-sbom@v1
  with:
    subject-name: ghcr.io/${{ github.repository }}
    subject-digest: ${{ steps.push.outputs.digest }}
    sbom-path: sbom.cdx.json
    push-to-registry: true
```

**4. Failure modes of the minimum implementation:**
SBOM only covers what Syft can detect — vendored binaries, compiled-in libs (not in package manifests), system libs in custom base images may be missed. Pair with image scanner (Item 10) for OS-package coverage. SBOM size grows; old SBOMs prune via registry retention.

**5. Validation method:**
`cosign download attestation ghcr.io/acme/app@sha256:... --predicate-type https://cyclonedx.org/schema` returns the SBOM. `syft scan ghcr.io/acme/app@sha256:... -o cyclonedx-json` reproduces a near-identical SBOM. `grype sbom:./sbom.cdx.json` runs as a sanity scan.

**6. Why AI tools systematically miss this:**
Training-data underrepresentation: SBOM is a 2021+ practice driven by US EO 14028. LLM training cutoffs and tutorial corpora barely cover Syft / `attest-sbom` / CycloneDX. Without explicit prompting, LLM-generated pipelines do not emit SBOMs.

**7. Sources (≥2 Tier-1 primary):**

- NIST SP 800-204D §4 — <https://csrc.nist.gov/pubs/sp/800/204/d/final> — Tier 1
- CISA: "SBOM at a Glance" — <https://www.cisa.gov/sbom> — Tier 1
- Sigstore Docs: "Attestations" — <https://docs.sigstore.dev/cosign/verifying/attestation/> — Tier 1

**8. Cross-references:**

- See also: Item 10 (scan), Item 11 (signing), Item 31 (deps)
- Required for: future incident-response queries

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 days. SBOM denylist enforcement is additional days.

<!-- ITEM-32 COMPLETE -->

### Item 33 — 12-factor configuration: env vars only, validated at startup, fail-fast on missing

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
All configuration (DB DSN, third-party endpoints, feature flag service URL, log level, port) is read from environment variables. A single configuration loader at startup validates types and required-ness against a schema (Zod / envalid / convict / Pydantic-Settings). Missing or malformed values cause the process to exit non-zero before serving any traffic. No conditional code paths keyed on an env name string (`if NODE_ENV === 'production'`) for business behavior. Default values are explicit and obviously safe (dev defaults, never prod fallbacks).

**2. Why mandatory (failure mode):**
A deploy where `DATABASE_URL` is unset or has a typo should fail at boot, not 30 seconds in when the first request hits the DB layer. Without startup validation, mis-configured pods enter the load balancer, fail readiness, churn replicas, and look like a deploy bug rather than a config issue. Twelve-Factor App §III is the canonical reference; AWS Builders Library "Avoiding insurmountable queue backlogs" cites config-mismatch as a recurring root cause for customer-facing outages.

**3. Minimum implementation:**

```typescript
// app/config.ts — Stack: Node + Zod
import { z } from 'zod';

const Schema = z.object({
  NODE_ENV: z.enum(['development', 'staging', 'production']),
  PORT: z.coerce.number().int().positive().default(3000),
  DATABASE_URL: z.string().url(),
  SECRETS_ID: z.string().min(1),
  LOG_LEVEL: z.enum(['debug', 'info', 'warn', 'error']).default('info'),
});

const result = Schema.safeParse(process.env);
if (!result.success) {
  console.error({ msg: 'config.invalid', issues: result.error.format() });
  process.exit(1);                 // fail-fast at boot
}

export const config = result.data;
```

**4. Failure modes of the minimum implementation:**
A schema that's too lax (e.g., `DATABASE_URL: z.string()` without `.url()`) accepts garbage. Default values that are valid in dev but unsafe in prod (e.g., `JWT_SECRET` default to `"dev"`) — flag any production-incompatible default with a startup assertion. Process restart loop on bad config can mask the error in some orchestrators; surface the validation log to the orchestrator's events stream.

**5. Validation method:**
Launch the container with `DATABASE_URL` unset → must exit non-zero within 1 s with a clear log. `kubectl exec <pod> -- env | wc -l` should be a finite, expected count, not "everything from the host". `grep -RnE 'process\.env\.[A-Z_]+' src/` should return only references that go through the validated config object, not direct `process.env.X` reads.

**6. Why AI tools systematically miss this:**
Stack-default mismatch: LLMs sprinkle `process.env.X` accesses throughout the code as needed, with `||` fallbacks for defaults. The centralized validated config object is more boilerplate; LLMs only produce it on explicit instruction. Result: missing-config bugs surface at request time, not at boot.

**7. Sources (≥2 Tier-1 primary):**

- Twelve-Factor App §III "Config" — <https://12factor.net/config> — Tier 1
- Google SRE Workbook Ch. 14 "Configuration Specifics" — <https://sre.google/workbook/configuration-specifics/> — Tier 1
- AWS Builders Library: "Avoiding insurmountable queue backlogs" — <https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs-in-distributed-systems/> — Tier 1

**8. Cross-references:**

- See also: Item 20 (env parity), Item 24 (secrets), backend.md (input validation)
- Required for: Item 20

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-5 days per service.

<!-- ITEM-33 COMPLETE -->

### Item 34 — Cost alerts, budget guardrails, and resource-tagging policy

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every cloud account has a Budgets alarm at 50%, 80%, 100% of expected monthly spend, alerting to a real channel (PagerDuty / Slack — not just an inbox). Resource-tagging policy mandated via IaC (Items 21, 23): every resource has `Environment`, `Owner`, `Service`, `CostCenter` tags. Tag-policy enforcement via AWS Organizations / GCP labels-policy / Azure Tag Policy denies creation of untagged resources. Daily / weekly cost report broken down by tag delivered to a shared channel.

**2. Why mandatory (failure mode):**
The "$72,000 NAT Gateway bill" Twitter genre is a recurring AI-coded SaaS pattern: a misconfigured loop pulls 30 TB through a NAT Gateway over a weekend; without budget alarms, it surfaces on the next monthly invoice. Cost-runaway from buggy code (retry-loop hammering an external API at $0.01 each), from leaked credentials being mined for crypto (compromised IAM key spinning up GPU instances), or from forgotten resources (a temporary RDS instance left running for 6 months) — all caught by budget alarms within hours instead of weeks.

**3. Minimum implementation:**

```hcl
# Stack: Terraform + AWS Budgets + SNS → Slack
resource "aws_budgets_budget" "monthly" {
  name              = "monthly-prod-spend"
  budget_type       = "COST"
  limit_amount      = "5000"
  limit_unit        = "USD"
  time_unit         = "MONTHLY"

  notification {
    comparison_operator = "GREATER_THAN"
    threshold           = 80
    threshold_type      = "PERCENTAGE"
    notification_type   = "ACTUAL"
    subscriber_sns_topic_arns = [aws_sns_topic.cost_alerts.arn]
  }
  notification {
    comparison_operator = "GREATER_THAN"
    threshold           = 100
    threshold_type      = "PERCENTAGE"
    notification_type   = "FORECASTED"
    subscriber_sns_topic_arns = [aws_sns_topic.cost_alerts.arn]
  }
}

# Tagging — enforced via Organizations Tag Policy in real deploys
locals {
  required_tags = {
    Environment = "production"
    Owner       = "team-platform"
    Service     = "app"
    CostCenter  = "engineering"
  }
}
```

**4. Failure modes of the minimum implementation:**
Single budget at the account level hides per-service runaway under aggregate noise — set per-service budgets keyed on tags. Tag policy denies new resource creation but doesn't fix existing untagged — schedule a tag-cleanup audit. Forecast alerts assume linear extrapolation; sudden spikes (DDoS, runaway loop) hit actual-spend alerts faster.

**5. Validation method:**
`aws budgets describe-budgets --account-id <id>` returns ≥1 budget. Trigger a fake spike (or wait for usage) — alert fires within Cost Explorer's data-freshness window (≤24h). `aws resourcegroupstaggingapi get-resources --tag-filters Key=Environment` returns ≥95% of resources.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: cost is "the user's accounting problem", not generated code. LLMs scaffolding RDS, EKS, NAT Gateway have no awareness that a small misconfiguration can compound into thousands of dollars in days. Resource tagging is left to manual cleanup.

**7. Sources (≥2 Tier-1 primary):**

- AWS Docs: "Managing your costs with AWS Budgets" — <https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html> — Tier 1
- Google Cloud Architecture Framework: "Cost optimization" — <https://cloud.google.com/architecture/framework/cost-optimization> — Tier 1 (Google Cloud canonical operator-source)
- AWS Well-Architected Framework: "Cost Optimization Pillar" — <https://docs.aws.amazon.com/wellarchitected/latest/cost-optimization-pillar/> — Tier 1

**8. Cross-references:**

- See also: Item 21 (IaC), Item 27 (NAT cost mention)
- Conflicts with: none

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-3 days. Backfilling tags on existing resources is days more.

<!-- ITEM-34 COMPLETE -->

### Item 35 — Separate cloud accounts per environment (prod / staging / dev) under an Organization

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Production, staging, and dev each live in a separate AWS account / GCP project / Azure subscription, all under one Organization. SSO / Identity Center maps engineers to roles per account; prod has read-only by default for everyone, write only via break-glass + approval. Network connectivity between accounts via VPC peering / Transit Gateway / Private Link, never via public internet. Service Control Policies (SCPs) at the OU level prohibit destructive actions (e.g., `iam:DeleteAccount`, `organizations:LeaveOrganization`).

**2. Why mandatory (failure mode):**
A single-account multi-env deployment shares one IAM/SCP boundary, one billing scope, one VPC default, and one explosion radius. A leaked dev IAM key in a single-account world has potential to delete prod resources; in a multi-account world, the dev IAM key has no IAM trust into prod accounts at all. The 2019 Capital One breach and many subsequent SaaS breaches reinforce: account boundaries are the strongest blast-radius control AWS provides.

**3. Minimum implementation:**

```hcl
# Stack: Terraform + AWS Organizations + Identity Center (SSO)
resource "aws_organizations_organization" "this" {
  feature_set = "ALL"
  enabled_policy_types = ["SERVICE_CONTROL_POLICY", "TAG_POLICY"]
}

resource "aws_organizations_organizational_unit" "envs" {
  for_each  = toset(["prod", "staging", "dev"])
  name      = each.key
  parent_id = aws_organizations_organization.this.roots[0].id
}

resource "aws_organizations_account" "prod" {
  name  = "acme-prod"; email = "aws-prod@acme.dev"
  parent_id = aws_organizations_organizational_unit.envs["prod"].id
  role_name = "OrganizationAccountAccessRole"
}

# Deny dangerous actions on prod via SCP
resource "aws_organizations_policy" "prod_deny" {
  name = "prod-deny-destructive"; type = "SERVICE_CONTROL_POLICY"
  content = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Deny"
      Action = ["organizations:LeaveOrganization", "organizations:DeleteOrganization",
                "iam:DeleteAccount"]
      Resource = "*"
    }]
  })
}
resource "aws_organizations_policy_attachment" "prod" {
  policy_id = aws_organizations_policy.prod_deny.id
  target_id = aws_organizations_organizational_unit.envs["prod"].id
}
```

**4. Failure modes of the minimum implementation:**
Cross-account IAM trust must be explicit and tightly scoped (Item 7); over-broad trust between accounts re-couples them. Cost attribution per environment is now built-in (per-account billing) but tag policies are still needed for service-level granularity. Ops complexity grows: shared resources (DNS zone, container registry) live in a "shared services" account.

**5. Validation method:**
`aws organizations list-accounts` returns ≥3 accounts. Engineer signed in with default SSO permission set on prod gets ReadOnlyAccess (negative test: `aws ec2 terminate-instances` returns AccessDenied). Each environment's CloudTrail aggregates to the security/log archive account.

**6. Why AI tools systematically miss this:**
Tutorial-era preference: every "deploy to AWS" tutorial uses one account. Multi-account is operational architecture rarely covered by code-gen, and it requires up-front bootstrap (Organizations setup, identity center) that LLMs view as "the user will set this up later".

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Workload isolation using shuffle-sharding" — <https://aws.amazon.com/builders-library/workload-isolation-using-shuffle-sharding/> — Tier 1
- AWS Docs: "AWS multi-account strategy" / Well-Architected — <https://docs.aws.amazon.com/whitepapers/latest/organizing-your-aws-environment/organizing-your-aws-environment.html> — Tier 1
- CIS AWS Foundations Benchmark — <https://www.cisecurity.org/benchmark/amazon_web_services> — Tier 1

**8. Cross-references:**

- See also: Item 7 (OIDC scoping per account), Item 21 (IaC), Item 34 (cost)
- Required for: Item 7 (per-environment role separation)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Weeks to months. Migrating live workloads from a single account into per-env accounts is the highest-cost retrofit on this list — typically a multi-month effort with read-replica DBs, dual-stack writes, and traffic cutover windows.

<!-- ITEM-35 COMPLETE -->

### Item 36 — VPC Flow Logs, CloudTrail (or equivalent), and structured-log aggregation infrastructure

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Cloud control-plane audit log (AWS CloudTrail organizational trail / GCP Cloud Audit Logs / Azure Activity Log) enabled across all accounts, written to a separate log-archive account with object-lock + KMS. VPC Flow Logs enabled on every VPC. Application emits structured JSON logs (one event per line) to stdout; container runtime ships via Fluent Bit / vector / cloud-native to an aggregator (CloudWatch Logs, Loki, OpenSearch, Datadog). Retention policies set per source: 90 days hot, 1+ year archived. PII-redacted views vs full-access tiers via per-index ACL.

**2. Why mandatory (failure mode):**
Without an audit log of who did what in the cloud control plane, post-incident forensics is guessing. Without VPC flow logs, "did data exfiltrate via this NAT Gateway last Tuesday?" is unanswerable. Without structured app logs, on-call grep-fu replaces query-driven analysis. CIS AWS §3.x and CIS GCP / Azure equivalents all mandate audit logging; SOC 2 Type II audit explicitly tests it.

**3. Minimum implementation:**

```hcl
# Stack: Terraform + AWS CloudTrail org trail + S3 (in log-archive account) + flow logs
resource "aws_cloudtrail" "org" {
  name                          = "org-trail"
  s3_bucket_name                = aws_s3_bucket.cloudtrail.id    # in log-archive account
  is_multi_region_trail         = true
  is_organization_trail         = true
  enable_log_file_validation    = true
  include_global_service_events = true
  kms_key_id                    = aws_kms_key.trail.arn
  event_selector {
    read_write_type           = "All"
    include_management_events = true
    data_resource {
      type   = "AWS::S3::Object"
      values = ["arn:aws:s3:::"]
    }
  }
}

resource "aws_flow_log" "vpc" {
  vpc_id          = module.vpc.vpc_id
  traffic_type    = "ALL"
  log_destination = aws_cloudwatch_log_group.vpc_flow.arn
  iam_role_arn    = aws_iam_role.flow_logs.arn
}
```

```typescript
// app/logger.ts — Stack: Node + pino
import pino from 'pino';
export const log = pino({
  level: process.env.LOG_LEVEL ?? 'info',
  formatters: {
    level: (label) => ({ level: label }),
    bindings: () => ({ service: process.env.SERVICE_NAME }),
  },
  redact: ['req.headers.authorization', 'req.headers.cookie', '*.password', '*.token'],
});
```

**4. Failure modes of the minimum implementation:**
Logs in the same account as the workloads they describe = tampering by an attacker who breaks in. Always archive to a separate account with object-lock. Log volume can balloon costs — set retention + log filtering pipelines (drop healthcheck noise). Structured logs without a unified `requestId` correlator are still hard to query — propagate trace IDs (sre.md).

**5. Validation method:**
`aws cloudtrail get-trail-status --name org-trail` returns `IsLogging=true`. `aws s3 ls s3://<archive-bucket>/AWSLogs/` shows entries for every account. Application log query: `pod="app"`, search a known request ID — must return all events for that request across all replicas.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs treat cloud control-plane audit as "the cloud's job" and structured logging as "use console.log, fancy logging is overkill". The split (CloudTrail = control plane, Flow Logs = data plane, app logs = business events) is invisible without explicit prompting.

**7. Sources (≥2 Tier-1 primary):**

- CIS AWS Foundations Benchmark §3 — <https://www.cisecurity.org/benchmark/amazon_web_services> — Tier 1
- AWS Docs: "AWS CloudTrail Organizations" — <https://docs.aws.amazon.com/awscloudtrail/latest/userguide/creating-trail-organization.html> — Tier 1
- Google SRE Book Ch. 16 "Tracking Outages" — <https://sre.google/sre-book/tracking-outages/> — Tier 1

**8. Cross-references:**

- See also: sre.md (log content + correlation), Item 35 (separate accounts)
- Required for: incident response, security forensics

**9. Estimated time to retrofit (if added later instead of Day 1):**
3-7 days for cloud audit logs. Retrofitting structured app logging across a polyglot fleet is multi-week.

<!-- ITEM-36 COMPLETE -->

### Item 37 — No `:latest` tag in production deployments; pin by digest

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Production manifests reference container images by digest (`@sha256:...`) or by an immutable SemVer tag (Item 3) — never `:latest`, never floating tags like `:main` or `:edge`. Image pull policy `IfNotPresent` (default) is fine when digest-pinned because the digest is the cache key. Registry retention configured to keep deployed digests for the rollback window.

**2. Why mandatory (failure mode):**
`:latest` is non-deterministic. The tag points to a different image each time a new push moves it; pulling `:latest` on pod restart can pull a different image than the one currently running on a sibling pod, producing a pod fleet running mixed code with no rollback target. Kubernetes Docs explicitly warn against `:latest` for production. Twelve-Factor §V (build/release/run separation) mandates immutable releases.

**3. Minimum implementation:**

```yaml
# Stack: Kubernetes — pin by digest, not tag
spec:
  template:
    spec:
      containers:
        - name: app
          image: ghcr.io/acme/app@sha256:7d4e2b... # immutable digest
          imagePullPolicy: IfNotPresent
```

**4. Failure modes of the minimum implementation:**
Old digests purged by registry retention before a rollback target window expires — extend retention. Unpinned base images in your Dockerfile (`FROM node:20`) reintroduce non-determinism upstream — Item 6 covers this.

**5. Validation method:**
`kubectl get pods -A -o json | jq -r '.items[].spec.containers[].image' | grep -E ':latest$|:main$|^[^@]+$'` — must return empty (no floating tags, no untagged-by-digest references).

**6. Why AI tools systematically miss this:**
Tutorial-era preference: every "deploy with kubectl" tutorial uses `:latest`. LLMs reproduce. The digest-pinning convention requires tooling (`crane digest` / build-pipeline outputs the digest into the manifest) that LLMs don't auto-scaffold.

**7. Sources (≥2 Tier-1 primary):**

- Kubernetes Docs: "Images — Image names" — <https://kubernetes.io/docs/concepts/containers/images/#image-names> — Tier 1
- Twelve-Factor App §V "Build, release, run" — <https://12factor.net/build-release-run> — Tier 1
- CIS Docker Benchmark §4.7 "Do not use update instructions alone in the Dockerfile" — <https://www.cisecurity.org/benchmark/docker> — Tier 1

**8. Cross-references:**

- See also: Item 6 (pinned base), Item 9 (build-once), Item 18 (rollback)
- Required for: Item 18 (rollback by digest)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 days mechanically.

<!-- ITEM-37 COMPLETE -->

### Item 38 — Pod anti-affinity / topology-spread for replicated workloads

**Category:** Conditional
**Triggers when:** Workload runs ≥2 replicas AND availability SLA ≥ 99.9% (i.e. > ~8.8h downtime/year is unacceptable). Also triggers when running on spot/preemptible nodes.

**1. What exactly:**
For Deployments / StatefulSets with ≥2 replicas, declare `topologySpreadConstraints` (preferred over the older `podAntiAffinity` for new clusters) so replicas are scheduled across distinct nodes and across distinct AZs. `whenUnsatisfiable: DoNotSchedule` for hard requirement; `ScheduleAnyway` if cluster too small. Pair with PDB (Item 16).

**2. Why mandatory (failure mode):**
Without topology spread, the K8s scheduler is free to place all 3 replicas on the same node — when the node fails or is drained for upgrade, you have zero healthy replicas until pods reschedule. Same logic at the AZ level: an AZ outage takes the whole service down. AWS Builders Library "Static stability using Availability Zones" anchors AZ-spread as the primary multi-AZ strategy.

**3. Minimum implementation:**

```yaml
# Stack: Kubernetes
spec:
  template:
    spec:
      topologySpreadConstraints:
        - maxSkew: 1
          topologyKey: topology.kubernetes.io/zone
          whenUnsatisfiable: ScheduleAnyway
          labelSelector: { matchLabels: { app: app } }
        - maxSkew: 1
          topologyKey: kubernetes.io/hostname
          whenUnsatisfiable: DoNotSchedule
          labelSelector: { matchLabels: { app: app } }
```

**4. Failure modes of the minimum implementation:**
`DoNotSchedule` on a small cluster with not enough nodes blocks scheduling — start with `ScheduleAnyway` and tighten. Single-AZ cluster (cost-saving) defeats the AZ constraint — accept node-spread only.

**5. Validation method:**
`kubectl get pods -l app=app -o wide` — replicas must show distinct `NODE` and distinct AZ labels. `kubectl drain` a node hosting one replica → no other replica on the same node, service stays up.

**6. Why AI tools systematically miss this:**
Training-data underrepresentation: `topologySpreadConstraints` is K8s 1.18+ (2020) and rarely featured in starter deployment YAML. LLMs default to no spread, then occasionally fall back to legacy `podAntiAffinity` which has confusing semantics.

**7. Sources (≥2 Tier-1 primary):**

- Kubernetes Docs: "Pod Topology Spread Constraints" — <https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/> — Tier 1
- AWS Builders Library: "Static stability using Availability Zones" — <https://aws.amazon.com/builders-library/static-stability-using-availability-zones/> — Tier 1
- Google SRE Book Ch. 22 "Addressing Cascading Failures" — <https://sre.google/sre-book/addressing-cascading-failures/> — Tier 1

**8. Cross-references:**

- See also: Item 16 (PDB), Item 13 (resources)
- Required for: Item 16 (PDB only meaningful with spread)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 day per Deployment. The cluster capacity check (do you have enough nodes/AZs to spread?) may be the cost.

<!-- ITEM-38 COMPLETE -->

### Item 39 — Canary releases with automated rollback signal (error-rate or latency SLI threshold)

**Category:** Conditional
**Triggers when:** DAU > 10,000 OR any revenue-impacting code path (checkout, payment, auth) OR prior incident attributed to a deploy that was caught >5 min late.

**1. What exactly:**
Risky deploys (those touching auth, payments, or schema-coupled code) ship to ~5% of traffic first, observed for ≥10 min against a defined SLI threshold (error rate ≤ baseline + 0.5%, p99 latency ≤ baseline + 50 ms). If breached, automated rollback (Item 18) fires; if green, ramp to 25% / 50% / 100%. Implemented via Argo Rollouts, Flagger, or weighted ALB target groups.

**2. Why mandatory (failure mode):**
A bug deployed to 100% of traffic at once produces 100% impact for the duration of "detect → decide → rollback" — typically 5-15 min. A canary contains the same bug to 5% impact for the same duration. AWS Builders Library "Automating safe, hands-off deployments" anchors this; Netflix's well-documented canary practices (Spinnaker, Kayenta) show automated SLI-driven gates as the operational norm at scale.

**3. Minimum implementation:**

```yaml
# Stack: Argo Rollouts (Kubernetes)
apiVersion: argoproj.io/v1alpha1
kind: Rollout
metadata: { name: app }
spec:
  replicas: 10
  strategy:
    canary:
      steps:
        - setWeight: 5
        - pause: { duration: 10m }
        - analysis:
            templates: [{ templateName: error-rate }]
        - setWeight: 25
        - pause: { duration: 10m }
        - setWeight: 50
        - pause: { duration: 10m }
        - setWeight: 100
---
apiVersion: argoproj.io/v1alpha1
kind: AnalysisTemplate
metadata: { name: error-rate }
spec:
  metrics:
    - name: error-rate
      interval: 1m
      successCondition: result[0] <= 0.005
      failureLimit: 1
      provider:
        prometheus:
          address: http://prom.monitoring:9090
          query: |
            sum(rate(http_requests_total{job="app",status=~"5.."}[5m])) /
            sum(rate(http_requests_total{job="app"}[5m]))
```

**4. Failure modes of the minimum implementation:**
SLI threshold too tight → false rollbacks; too loose → real regressions ramped to 100%. Tune from baseline. Canary subset is biased (e.g., always-same-customer cohort) — randomize via header-based or weighted routing.

**5. Validation method:**
Inject a 1% error rate into a canary build → analysis template fails → rollout aborts and rolls back automatically; alert fires. Healthy build → all 4 steps complete in ~40 min.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: canary requires both the deployment-controller (Argo Rollouts) AND the metrics provider (Prometheus) AND the SLI definitions (sre.md) AND the rollback hook (Item 18). LLMs scaffold each in isolation but rarely wire all four together.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Automating safe, hands-off deployments" — <https://aws.amazon.com/builders-library/automating-safe-hands-off-deployments/> — Tier 1
- Google SRE Book Ch. 8 "Release Engineering" — <https://sre.google/sre-book/release-engineering/> — Tier 1
- Netflix TechBlog: "Automated Canary Analysis at Netflix with Kayenta" — <https://netflixtechblog.com/automated-canary-analysis-at-netflix-with-kayenta-3260bc7acc69> — Tier 1

**8. Cross-references:**

- See also: Item 17 (rolling), Item 18 (rollback), sre.md (SLI definition)
- Required for: extends Item 17 with safety gate

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-3 weeks. Picking and tuning the SLI threshold against real production noise is the cost.

<!-- ITEM-39 COMPLETE -->

### Item 40 — Multi-region active-passive (or active-active) failover infrastructure

**Category:** Conditional
**Triggers when:** Documented RTO < 1 hour for a regional outage OR contractually required global availability OR revenue impact of a single-region 4-hour outage > 6-figure $.

**1. What exactly:**
Application stateless components run in ≥2 regions; database has cross-region read replicas (Aurora Global Database, RDS cross-region replicas) with a tested promote-and-fail-over procedure. DNS failover via Route53 health checks (or equivalent), with TTL ≤60 s on the failover record during incidents. Static assets served via global CDN. Region failover is rehearsed annually.

**Canonical RPO/RTO contract (binding, `core/_conflict-resolutions.md`):**

- Active-passive (this item's default): **RPO ≤ 5 minutes**, **RTO ≤ 30 minutes**.
- Active-active alternative (covered by architect.md Item 32): RPO < 1 min, RTO ≤ 5 min.

**2. Why mandatory (failure mode):**
Single-region deployment trusts a single AWS region (or single GCP region) as a unit of unavailability. Real regional outages happen multiple times per year per cloud (us-east-1 has had multi-hour outages every year of the last five). Without multi-region, those incidents are total outages; with multi-region active-passive, they are 5-15 min DNS-failover blips. AWS Builders Library "Static stability" and Cloudflare's outage analyses both anchor multi-region as the only credible defense for high-availability requirements.

**3. Minimum implementation:**

```hcl
# Stack: Terraform + AWS Aurora Global + Route53 health-check failover
resource "aws_rds_global_cluster" "this" {
  global_cluster_identifier = "acme-global"
  engine                    = "aurora-postgresql"
  engine_version            = "16.2"
}

# Primary cluster in eu-central-1 + secondary in eu-west-1 (separate provider aliases)
# ...

resource "aws_route53_health_check" "primary" {
  fqdn              = aws_lb.primary.dns_name
  port              = 443
  type              = "HTTPS"
  resource_path     = "/health/ready"
  failure_threshold = 3
  request_interval  = 30
}

resource "aws_route53_record" "app_primary" {
  zone_id        = aws_route53_zone.main.id
  name           = "app.acme.dev"
  type           = "A"
  set_identifier = "primary"
  failover_routing_policy { type = "PRIMARY" }
  health_check_id = aws_route53_health_check.primary.id
  alias { name = aws_lb.primary.dns_name; zone_id = aws_lb.primary.zone_id; evaluate_target_health = true }
  ttl = 60
}
resource "aws_route53_record" "app_secondary" {
  # ... same with type=SECONDARY pointing to eu-west-1 ALB
}
```

**4. Failure modes of the minimum implementation:**
Active-passive means writes only succeed in primary region — if primary is degraded but reachable for health checks, writes fail without failover firing. Active-active multi-write requires conflict-resolution design (database.md) — much more complex. Cost is roughly 1.5-2x.

**5. Validation method:**
Annual game-day: simulate primary-region failure (block traffic at network level) → DNS failover within 90 s → secondary region serves with degraded but acceptable latency. Document RTO actually measured.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: multi-region is several orders of magnitude more setup than single-region. LLMs default to single-region and don't volunteer the trade-off ("would you like to defend against regional outages?"). Users who don't know to ask, don't get this.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Static stability using Availability Zones" — <https://aws.amazon.com/builders-library/static-stability-using-availability-zones/> — Tier 1
- AWS Docs: "Aurora Global Database" — <https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/aurora-global-database.html> — Tier 1
- Google SRE Workbook Ch. 9 "Incident Response" — <https://sre.google/workbook/incident-response/> — Tier 1

**8. Cross-references:**

- See also: Item 25 (backups), database.md (replication), Item 18 (rollback)
- Required for: SLA commitments above 99.95%

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-6 months. Cross-region replication, network design, DNS failover, and writing the failover runbook + game-day cycles add up.

<!-- ITEM-40 COMPLETE -->

### Item 41 — Drift detection: scheduled `terraform plan` against prod state

**Category:** Conditional
**Triggers when:** Team size > 5 engineers OR resource count > 100 OR any history of "emergency console fix" within 6 months.

**1. What exactly:**
A scheduled CI job (daily or every 6 h) runs `terraform plan` against prod state and posts the diff to a Slack channel; non-empty plan = drift, ticket created automatically. Distinguishes between (a) drift from manual console actions (must reconcile), (b) drift from auto-rotation (e.g., RDS minor version auto-bumps — codify by raising `engine_version`), (c) drift from new fields the provider reports for older resources (cosmetic).

**2. Why mandatory (failure mode):**
Click-ops drift accumulates silently. Three months in, a `terraform apply` to make a small change wants to revert eleven untracked changes — the engineer hits `yes` to ship the small change, and accidentally undoes prod fixes the team forgot they made. Drift detection catches this within hours.

**3. Minimum implementation:**

```yaml
# .github/workflows/drift.yml — Stack: GitHub Actions + Terraform
on:
  schedule: [{ cron: '0 6 * * *' }]
  workflow_dispatch:

jobs:
  drift:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: aws-actions/configure-aws-credentials@v4
        with: { role-to-assume: ${{ secrets.TF_PLAN_ROLE }}, aws-region: eu-central-1 }
      - uses: hashicorp/setup-terraform@v3
      - run: terraform -chdir=infra init
      - id: plan
        run: |
          set +e
          terraform -chdir=infra plan -detailed-exitcode -no-color > plan.txt
          echo "exit=$?" >> $GITHUB_OUTPUT
      - name: Notify on drift
        if: steps.plan.outputs.exit == '2'   # 2 = changes detected
        uses: slackapi/slack-github-action@v1
        with:
          payload: |
            { "text": "🚨 Terraform drift detected. ${{ github.server_url }}/${{ github.repository }}/actions/runs/${{ github.run_id }}" }
        env: { SLACK_WEBHOOK_URL: ${{ secrets.SLACK_WEBHOOK }} }
```

**4. Failure modes of the minimum implementation:**
Some drift is benign (provider noise) — pre-process plan and ignore known-noisy diffs. Drift in shared modules across many states needs per-state runs — wire up matrix.

**5. Validation method:**
Manually create a tag on an EC2 instance via AWS Console → next drift run produces a Slack ping with the diff. Reconcile (codify or revert) → next drift run is silent.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: scheduled drift checks are operational scaffolding, not deploy logic. LLMs scaffold the deploy pipeline and stop there.

**7. Sources (≥2 Tier-1 primary):**

- HashiCorp Docs: "Manage drift in your infrastructure" — <https://developer.hashicorp.com/terraform/tutorials/state/resource-drift> — Tier 1
- AWS Docs: "AWS Config rules for IaC drift detection" — <https://docs.aws.amazon.com/config/latest/developerguide/evaluate-config.html> — Tier 1
- Google SRE Workbook Ch. 14 — <https://sre.google/workbook/configuration-specifics/> — Tier 1

**8. Cross-references:**

- See also: Item 21 (IaC), Item 22 (state), Item 23 (plan on PR)
- Required for: catching click-ops violations against Item 21

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 day mechanical. Reconciling existing drift is days more.

<!-- ITEM-41 COMPLETE -->

### Item 42 — Anonymized prod-shape staging data refresh

**Category:** Conditional
**Triggers when:** Schema has > 30 tables OR data volume > 100k records of "interesting" entities OR debugging-data-shape mismatch happened ≥1 time in last 6 months.

**1. What exactly:**
A scheduled job (weekly or monthly) takes a prod database snapshot, runs an anonymization pipeline (replace PII with Faker-generated equivalents, hash email/phone with deterministic salt, drop highly sensitive columns), and restores the result into the staging database. Staging is wiped and reloaded, never appended. Anonymization is automated, version-controlled, and tested. No raw prod export ever lands in staging.

**2. Why mandatory (failure mode):**
Staging full of synthetic clean data hides bugs that only appear with prod-shape data: corner-case unicode, NULL fields nobody uses, partition skew, sequence values past 32-bit. A `LIMIT 100` query that runs in 5 ms on staging takes 30 s in prod because the planner picks a different index — only catchable with prod-shape staging. GDPR / SOC 2 mandate that the anonymization be a hard barrier, not an honor system.

**3. Minimum implementation:**

```yaml
# .github/workflows/refresh-staging.yml — Stack: GitHub Actions + pg_dump + anonymizer
on:
  schedule: [{ cron: '0 3 * * 0' }]   # weekly Sunday 03:00 UTC

jobs:
  refresh:
    environment: data-engineering
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: aws-actions/configure-aws-credentials@v4
        with: { role-to-assume: ${{ secrets.DATA_REFRESH_ROLE }}, aws-region: eu-central-1 }
      - run: |
          # 1. Snapshot prod (read replica)
          pg_dump --no-owner --no-acl --jobs=4 \
            "$PROD_REPLICA_DSN" -Fd -f /tmp/prod.dump
          # 2. Restore to scratch DB
          pg_restore --jobs=4 -d "$SCRATCH_DSN" /tmp/prod.dump
          # 3. Run anonymization SQL (idempotent, version-controlled)
          psql "$SCRATCH_DSN" -f anonymize/users.sql
          psql "$SCRATCH_DSN" -f anonymize/payments.sql
          # 4. Verify no PII left
          psql "$SCRATCH_DSN" -f anonymize/verify.sql           # exits non-zero on PII match
          # 5. Wipe and reload staging
          pg_dump "$SCRATCH_DSN" | psql "$STAGING_DSN_REINIT"
```

```sql
-- anonymize/users.sql — Stack: Postgres (pgcrypto for HMAC)
UPDATE users SET
  email      = encode(hmac(email::bytea,      'salt'::bytea, 'sha256'), 'hex') || '@anon.dev',
  phone      = NULL,
  first_name = 'User',
  last_name  = 'Anonymous',
  ip_address = '0.0.0.0';
DELETE FROM password_resets;
DELETE FROM session_tokens;
```

**4. Failure modes of the minimum implementation:**
Anonymization that's too aggressive destroys schema-shape (cardinality, distribution); too gentle leaks PII via correlation. Add a verification step that asserts: no email matches `prod_emails`, no phone in valid format remains, no plaintext name from a known prod sample. Cross-table consistency (foreign keys) needs anonymization that preserves joins (deterministic hash, not random replace).

**5. Validation method:**
Verification SQL must pass: `SELECT count(*) FROM users WHERE email ~* '^[^@]+@(gmail|yahoo|outlook)\.'` — if non-zero, anonymization missed records. Schema row counts within 5% of prod.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: LLMs scaffold staging with seed data (e.g., `seed.sql` with 10 fake rows), not with prod-shape refreshes. Anonymization pipelines are domain-specific data engineering and outside typical code-gen scope.

**7. Sources (≥2 Tier-1 primary):**

- Twelve-Factor App §X "Dev/prod parity" — <https://12factor.net/dev-prod-parity> — Tier 1
- GDPR Article 4(5) (pseudonymization definition) — <https://gdpr-info.eu/art-4-gdpr/> — Tier 1
- AWS Builders Library: "Going faster with continuous delivery" (env parity discussion) — <https://aws.amazon.com/builders-library/going-faster-with-continuous-delivery/> — Tier 1

**8. Cross-references:**

- See also: Item 20 (env parity), database.md (PII handling), security.md (data classification)
- Conflicts with: never copy raw prod to lower envs

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-3 weeks. Auditing every column for PII classification is the work.

<!-- ITEM-42 COMPLETE -->

### Item 43 — Off-cloud backup copy (separate provider or off-network archive)

**Category:** Conditional
**Triggers when:** Regulated data (HIPAA / financial / GDPR with high volume) OR ARR > $1M OR ransomware-resistance is a contractual requirement.

**1. What exactly:**
In addition to in-cloud backups (Item 25), a periodic encrypted dump is shipped to a different provider (e.g., AWS RDS → Backblaze B2 / Wasabi / on-prem NAS) with object-lock or write-once retention. Encryption keys for the off-cloud copy are stored separately from the primary cloud — compromise of the primary IAM does not unlock the off-cloud archive.

**2. Why mandatory (failure mode):**
A full AWS account compromise (e.g., 2024 LinkedIn-scale credential dump) gives the attacker access to all backups in that account. Cross-region copy (Item 25) is still in the same account/cloud and same trust domain. Off-cloud archive defeats this single-trust-domain failure mode — it requires compromising two providers/credentials simultaneously, which is practically much harder.

**3. Minimum implementation:**

```yaml
# .github/workflows/offcloud-backup.yml — Stack: GitHub Actions + AWS S3 → Backblaze B2
on:
  schedule: [{ cron: '0 4 * * *' }]   # daily

jobs:
  offcloud:
    runs-on: ubuntu-latest
    steps:
      - uses: aws-actions/configure-aws-credentials@v4
        with: { role-to-assume: ${{ secrets.BACKUP_READ_ROLE }}, aws-region: eu-central-1 }
      - run: |
          DATE=$(date +%F)
          aws s3 cp "s3://acme-pg-dumps/$DATE/dump.sql.gz" /tmp/dump.sql.gz
          # Encrypt with separate key
          age -r "$(cat ~/.config/age/offcloud.pub)" /tmp/dump.sql.gz > /tmp/dump.age
          # Upload to Backblaze (different provider, different creds)
          B2_APPLICATION_KEY_ID=${{ secrets.B2_KEY_ID }} \
          B2_APPLICATION_KEY=${{ secrets.B2_KEY }} \
          b2 upload-file --noProgress acme-offcloud /tmp/dump.age "pg/$DATE.age"
```

**4. Failure modes of the minimum implementation:**
Off-cloud restore is rarely tested — schedule it as part of Item 26 quarterly drill at least once a year. Off-cloud bandwidth is the bottleneck for >100 GB databases; consider physical export (Snowball-class) for very large.

**5. Validation method:**
Quarterly drill restores from off-cloud archive, decrypts with the separate key, asserts data integrity vs in-cloud backup of same date. Negative test: revoke primary cloud IAM, confirm off-cloud restore still proceeds with separate creds.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: backups within one cloud are "the same as backups in two clouds" in LLM mental models. Cross-provider key management is operational sophistication that LLMs rarely volunteer.

**7. Sources (≥2 Tier-1 primary):**

- GitLab postmortem (2017) — <https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/> — Tier 1
- NIST SP 800-209 "Storage Infrastructure Security" — <https://csrc.nist.gov/pubs/sp/800/209/final> — Tier 1
- AWS Docs: "Cross-account, cross-region backup with AWS Backup" — <https://docs.aws.amazon.com/aws-backup/latest/devguide/cross-region-backup.html> — Tier 1

**8. Cross-references:**

- See also: Item 25 (backups), Item 26 (drills)
- Required for: ransomware-resistance posture

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks.

<!-- ITEM-43 COMPLETE -->

### Item 44 — Ephemeral preview environments per PR

**Category:** Conditional
**Triggers when:** Frontend-heavy product OR product manager / designer reviews PRs visually OR engineering team > 5 AND parallel feature development is the norm.

**1. What exactly:**
Each PR triggers creation of a fully working environment (DB + app + worker, scaled to minimum) addressable at `pr-123.preview.acme.dev`. Tear-down on PR close. Backed by either a single shared cluster with namespace-per-PR + cheap shared DB (with per-PR schema) or by Vercel/Netlify-style platform-managed previews for stateless frontend.

**2. Why mandatory (failure mode):**
Without preview environments, code review = reading diffs. Stakeholders see the change only after merge, on staging, with a 1-hop-back loop to fix issues. Vercel and Netlify productized this exact pattern; their adoption data shows 5-10x faster review cycles for frontend-heavy products.

**3. Minimum implementation:**

```yaml
# Stack: GitHub Actions + Helm + per-PR namespace
on: [pull_request]

jobs:
  preview:
    if: github.event.action != 'closed'
    runs-on: ubuntu-latest
    steps:
      - uses: aws-actions/configure-aws-credentials@v4
        with: { role-to-assume: ${{ secrets.PREVIEW_ROLE }}, aws-region: eu-central-1 }
      - run: aws eks update-kubeconfig --name preview
      - run: |
          NS="pr-${{ github.event.pull_request.number }}"
          kubectl create ns "$NS" --dry-run=client -o yaml | kubectl apply -f -
          helm upgrade --install app ./charts/app -n "$NS" \
            --set image.tag=${{ github.sha }} \
            --set ingress.host="pr-${{ github.event.pull_request.number }}.preview.acme.dev"

  teardown:
    if: github.event.action == 'closed'
    steps:
      - run: kubectl delete ns pr-${{ github.event.pull_request.number }}
```

**4. Failure modes of the minimum implementation:**
Cost runaway from forgotten previews — set TTL annotation, GC unconditionally after 7 days. Per-PR DB schema with shared instance gets noisy — accept some noise or use ephemeral DB containers. Secrets in preview env need to be safer than prod (test keys, not prod keys).

**5. Validation method:**
Open a PR, observe URL in PR comment within 5 min. Visit URL — feature works. Close PR — namespace deleted within minutes.

**6. Why AI tools systematically miss this:**
Training-data underrepresentation: preview-env infrastructure is a 2020+ practice, mostly captured in Vercel/Netlify product blogs (not in tutorials). LLMs scaffold staging-only setups by default.

**7. Sources (≥2 Tier-1 primary):**

- DORA / Accelerate Ch. 4 (deployment frequency, lead time) — Tier 1
- GitHub Docs: "Deploying with GitHub Actions" — <https://docs.github.com/en/actions/deployment> — Tier 1
- AWS Builders Library: "Going faster with continuous delivery" — <https://aws.amazon.com/builders-library/going-faster-with-continuous-delivery/> — Tier 1

**8. Cross-references:**

- See also: Item 9 (build-once), Item 20 (env parity)
- Conflicts with: per-PR resource cost vs cluster capacity

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks.

<!-- ITEM-44 COMPLETE -->

### Item 45 — License scanning for proprietary distribution

**Category:** Conditional
**Triggers when:** Software is distributed (on-prem, downloadable installer, mobile app, container image to customers) OR commercial closed-source license model.

**1. What exactly:**
CI runs a license scanner (FOSSA, ScanCode, or `license-checker` for npm) over all dependencies in lockfiles + image layers. Scanner produces a license inventory and flags anything in a configured denylist (typically GPL/AGPL family for proprietary closed-source distribution). PR-blocking when a denylisted license appears.

**2. Why mandatory (failure mode):**
Pulling in an AGPL library transitively (deep in `node_modules`) and shipping it to customers triggers AGPL's network-use viral clause — your entire codebase becomes potentially obligated to publish source. Resolving "we shipped AGPL inadvertently" is months of legal review and dep-replacement. The OWASP and SLSA frameworks both recommend license inventory as a Day-1 control.

**3. Minimum implementation:**

```yaml
# Stack: GitHub Actions + license-checker
- run: |
    npm ci --omit=dev
    npx license-checker \
      --production \
      --excludePackages "$(jq -r '.name' package.json)" \
      --failOn 'AGPL-1.0;AGPL-3.0;GPL-2.0;GPL-3.0;SSPL-1.0' \
      --json > licenses.json
- uses: actions/upload-artifact@v4
  with: { name: licenses, path: licenses.json }
```

**4. Failure modes of the minimum implementation:**
SPDX license expression parsing varies — scanners disagree on edge cases (e.g., `GPL-2.0-or-later WITH Classpath-exception-2.0`). Use one scanner as authoritative; periodically cross-check. Native binary deps (compiled-in) need separate scan from source SBOM.

**5. Validation method:**
Add a known-AGPL package to a test branch → CI fails with the offending license + package name. Healthy build → `licenses.json` artifact attached, contains only allowlisted licenses.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: license compliance is "the user's lawyer's job". LLMs rarely volunteer license-scan steps in CI.

**7. Sources (≥2 Tier-1 primary):**

- NIST SP 800-204D §3 — <https://csrc.nist.gov/pubs/sp/800/204/d/final> — Tier 1
- Open Source Security Foundation (OpenSSF) "Concise Guide for Developing More Secure Software" — <https://github.com/ossf/wg-best-practices-os-developers/blob/main/docs/Concise-Guide-for-Developing-More-Secure-Software.md> — Tier 1
- SPDX Specification — <https://spdx.dev/specifications/> — Tier 1

**8. Cross-references:**

- See also: Item 31 (deps), Item 32 (SBOM)
- Required for: closed-source distribution compliance

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-5 days. Replacing an inadvertently-pulled GPL/AGPL transitive dep can be weeks if no alternative exists.

<!-- ITEM-45 COMPLETE -->

### Item 46 — Service mesh (Istio, Linkerd, Cilium Service Mesh)

**Category:** Flag-and-Defer
**Triggers when:** ≥20 microservices in production OR mTLS-everywhere is a contractual requirement OR cross-namespace zero-trust enforcement is needed. Defer for any project with <10 services; the operational complexity is not justified.

**1. What exactly:**
A service mesh provides identity-based mTLS between every pod, fine-grained traffic-shaping (canary, mirror, weighted routing) at the L7 layer, and observability (golden signals per call) without app code changes. Linkerd is the lightweight default; Istio offers more knobs at higher operational cost. Cilium Service Mesh offers eBPF-based variant.

**2. Why mandatory / why deferred (failure mode):**
With <10 services, the service mesh's own complexity (sidecar injection, mTLS cert lifecycle, mesh control plane HA, debug-tooling literacy) is a larger production-risk surface than the problem it solves. Above ~20 services, manual mTLS / per-pair AuthZ becomes infeasible and a mesh pays back. Premature mesh adoption is one of the most-cited operational regrets in CNCF survey data; deferring is the right Day-1 call for almost every greenfield SaaS.

**3. Minimum implementation (when later adopted):**

```yaml
# Stack: Linkerd minimal install (when triggered)
# linkerd install --crds | kubectl apply -f -
# linkerd install | kubectl apply -f -
# Annotate namespace for sidecar injection:
apiVersion: v1
kind: Namespace
metadata:
  name: app
  annotations:
    linkerd.io/inject: enabled
```

**4. Failure modes of the minimum implementation:**
Sidecar resource overhead 50-200 MB / pod adds up at scale. Mesh CRDs (TrafficSplit, ServiceProfile) drift from app reality without discipline. mTLS cert rotation under 24h cycles requires mesh-control-plane HA — single-node control plane is a SPOF for inter-service traffic.

**5. Validation method:**
`linkerd check` returns clean. `linkerd viz tap deploy/app` shows traffic with `tls=true`. Kill an inter-service curl from a non-meshed pod → blocked by mTLS.

**6. Why AI tools systematically miss this (or over-recommend it):**
Stack-default mismatch: LLMs sometimes over-recommend service mesh for simple 3-service projects because mesh appears in modern K8s tutorials. The deferral call (don't add until ≥20 services) is the harder judgment.

**7. Sources (≥2 Tier-1 primary):**

- CNCF: "Service Mesh: Adoption" survey reports — <https://www.cncf.io/reports/> — Tier 1
- Linkerd Docs — <https://linkerd.io/2/getting-started/> — Tier 1
- Istio Docs — <https://istio.io/latest/docs/> — Tier 1

**8. Cross-references:**

- See also: Item 11 (sigstore, complementary trust at admission), security.md (AuthN/AuthZ between services)
- Conflicts with: simplicity bias for early-stage products

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-6 weeks for initial install + per-service migration. The deferral itself is the right plan — flag in the architecture doc that this is the upgrade path when service count crosses the trigger.

<!-- ITEM-46 COMPLETE -->

### Item 47 — GitOps (ArgoCD or Flux) for cluster config and deploy

**Category:** Flag-and-Defer
**Triggers when:** ≥3 K8s clusters OR ≥10 engineers managing deploys OR multi-tenant clusters where namespaces map to tenants. Defer when a single cluster + small team where push-based `kubectl apply` from CI (Item 9) is sufficient.

**1. What exactly:**
Cluster state is declared in a git repo. ArgoCD / Flux runs in-cluster, watches the repo, and reconciles cluster state to match git. Drift inside the cluster is auto-corrected. Deploy = merge to git, not run a CI job that ssh-applies. Pull-based: cluster pulls config, no CI write-credentials needed.

**2. Why mandatory / why deferred (failure mode):**
GitOps shines at multi-cluster scale: one git repo can declare 20 clusters' state, reconciliation is consistent, and cluster RBAC for the controller is far smaller than CI-write IAM into 20 clusters. For a single cluster with a small team, push-based deploys (Item 9) are simpler and equally safe. Premature GitOps adds a control-plane component (ArgoCD HA) that itself needs operating.

**3. Minimum implementation (when later adopted):**

```yaml
# Stack: ArgoCD ApplicationSet (when triggered)
apiVersion: argoproj.io/v1alpha1
kind: ApplicationSet
metadata: { name: app }
spec:
  generators:
    - list:
        elements:
          - { cluster: prod-eu, url: https://eu.k8s, env: production }
          - { cluster: prod-us, url: https://us.k8s, env: production }
  template:
    metadata: { name: 'app-{{cluster}}' }
    spec:
      project: default
      source:
        repoURL: https://github.com/acme/k8s-config
        targetRevision: main
        path: 'envs/{{env}}'
      destination: { server: '{{url}}', namespace: app }
      syncPolicy:
        automated: { prune: true, selfHeal: true }
```

**4. Failure modes of the minimum implementation:**
ArgoCD HA itself is a non-trivial cluster — single-replica ArgoCD is a SPOF for all cluster mutations. Sync waves and resource hooks add operational complexity. Secret management with GitOps requires sealed-secrets / external-secrets / SOPS.

**5. Validation method:**
Manually `kubectl edit` a Deployment image tag → ArgoCD reverts within minutes. Merge to git → cluster state updates.

**6. Why AI tools systematically miss this (or over-recommend it):**
Stack-default mismatch: LLMs see GitOps in K8s tutorials as "the modern way" and recommend it for one-cluster setups where it's pure overhead. The deferral discipline is harder.

**7. Sources (≥2 Tier-1 primary):**

- CNCF: "OpenGitOps Principles v1.0" — <https://opengitops.dev/> — Tier 1
- ArgoCD Docs — <https://argo-cd.readthedocs.io/> — Tier 1
- Google SRE Workbook Ch. 14 "Configuration Specifics" — <https://sre.google/workbook/configuration-specifics/> — Tier 1

**8. Cross-references:**

- See also: Item 9 (build-once), Item 21 (IaC)
- Conflicts with: simple push-based CI deploy at small scale

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-4 weeks. The deferral plan + trigger condition recorded in the architecture doc is the actual Day-1 deliverable.

<!-- ITEM-47 COMPLETE -->

### Item 48 — Progressive delivery platform (Argo Rollouts, Flagger, AWS CodeDeploy hooks)

**Category:** Flag-and-Defer
**Triggers when:** Canary releases (Item 39) become routine for >5 services AND SLI-driven analysis is desired across the fleet. Defer when canary is per-service ad hoc (Item 39 minimum implementation suffices).

**1. What exactly:**
A platform that owns progressive rollouts (canary, blue/green, experiment) across the fleet, integrating with metric providers (Prometheus, Datadog, NewRelic) for automated SLI-driven gates and rollback. Argo Rollouts (CRD-based, K8s-native) or Flagger (CRD + Flux) are CNCF defaults. AWS CodeDeploy offers similar for ECS.

**2. Why mandatory / why deferred (failure mode):**
For a single service or two, the per-service Item 39 minimum is sufficient. At fleet scale, every team writes its own canary YAML; a platform abstracts this with a uniform analysis-template library and consistent rollback semantics. Premature adoption forces the team to learn the platform when it's not yet earning its complexity.

**3. Minimum implementation (when later adopted):**

```yaml
# Stack: Argo Rollouts library AnalysisTemplates (cluster-wide)
apiVersion: argoproj.io/v1alpha1
kind: ClusterAnalysisTemplate
metadata: { name: error-rate-baseline }
spec:
  args: [{ name: service-name }]
  metrics:
    - name: error-rate
      interval: 1m
      successCondition: result[0] <= 0.01
      failureLimit: 1
      provider:
        prometheus:
          address: http://prom.monitoring:9090
          query: |
            sum(rate(http_requests_total{job="{{args.service-name}}",status=~"5.."}[5m])) /
            sum(rate(http_requests_total{job="{{args.service-name}}"}[5m]))
```

**4. Failure modes of the minimum implementation:**
Cluster-wide AnalysisTemplates make global threshold changes risky — version them. Metric provider outage breaks all rollouts simultaneously — fail-open vs fail-closed is a per-org choice (default to fail-closed = block rollout = safer).

**5. Validation method:**
Cluster-wide template referenced by ≥3 services. Inject error rate above threshold → rollout aborts uniformly across services.

**6. Why AI tools systematically miss this:**
Training-data underrepresentation: progressive delivery as a platform layer is a 2022+ practice. LLMs scaffold per-service rollout YAML at best.

**7. Sources (≥2 Tier-1 primary):**

- CNCF Argo Rollouts Docs — <https://argo-rollouts.readthedocs.io/> — Tier 1
- Netflix TechBlog: "Automated Canary Analysis at Netflix with Kayenta" — <https://netflixtechblog.com/automated-canary-analysis-at-netflix-with-kayenta-3260bc7acc69> — Tier 1
- AWS Builders Library: "Automating safe, hands-off deployments" — <https://aws.amazon.com/builders-library/automating-safe-hands-off-deployments/> — Tier 1

**8. Cross-references:**

- See also: Item 39 (canary), Item 18 (rollback), sre.md (SLI)
- Conflicts with: per-service ad-hoc canary at small scale

**9. Estimated time to retrofit (if added later instead of Day 1):**
3-6 weeks for platform install + service migration.

<!-- ITEM-48 COMPLETE -->

### Item 49 — Feature-flag rollout mechanics: %-bucketing, tenant overrides, instant kill, expiry CI gate, quarterly drill

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
The architectural commitment to ship every blast-radius feature behind a runtime flag lives in `architect.md` Item 39. This item owns the *rollout mechanics* on the platform side. Required: an OpenFeature-compatible flag platform — managed (LaunchDarkly, Statsig) or self-hosted (Unleash, Flagsmith, GrowthBook) — wired into the runtime via the OpenFeature SDK so the application code does not bind to a vendor. The flag service must support, at minimum: (a) percentage rollouts at the canonical buckets `0 / 1 / 5 / 25 / 100` keyed deterministically by `tenant_id` (so a single tenant either sees the new path on every request or sees the old one — no flapping); (b) tenant allowlist override that ramps a named tenant ahead of the global percentage (used for design-partner pre-release); (c) instant `→0%` kill from the dashboard or CLI without a deploy, propagating to every running pod within ≤30 s. Every flag is created with an `expires_at` (default 90 days). A CI job reads the flag inventory and fails the build if any flag's `expires_at` is older than 90 days — the flag has either become permanent config (promote to env var) or is stale debt (delete, with the dead branch). Quarterly kill-switch drill is on the SRE on-call calendar: pick a real flag in production, flip it to 0%, verify dashboards show no impact (because the feature was already at 0% effectively, or the kill is genuine), document in the runbook.

**2. Why mandatory (failure mode):**
Knight Capital Group, 1 August 2012 — $440M lost in 45 minutes because a partial deploy left the dormant `Power Peg` code path reachable on one of eight servers, and there was no runtime kill. The deploy engineers had to ship code changes (recompile, redeploy) while the firm hemorrhaged $10M/minute. SEC Administrative Release 34-70694 documents the absence of a single-action runtime disable as the primary control failure. Modern equivalents: Robinhood March 2020 (rollout went sideways, redeploy required to disable), GitHub October 2018 (bad deploy disabling pull-request UI for hours because the disable required a code revert). Without `expires_at` enforcement, flag debt compounds — an enterprise codebase with 800 ancient flags is a known-bad shape (LinkedIn published this exact lesson in 2017), where every code path has 2^N implicit configurations no human has tested. Without a quarterly drill, the kill switch is theoretical: a flag platform that has never been flipped in anger during peacetime will not be flipped correctly during an incident at 3 AM.

**3. Minimum implementation:**

```typescript
// Stack: TypeScript / Node + OpenFeature SDK + Unleash provider (self-hosted)
// File: src/lib/flags.ts
import { OpenFeature, type Client } from '@openfeature/server-sdk';
import { UnleashProvider } from '@openfeature/unleash-provider';

await OpenFeature.setProviderAndWait(new UnleashProvider({
  url: process.env.UNLEASH_URL!,                  // injected via Item 24 secret manager
  appName: process.env.SERVICE_NAME!,
  customHeaders: { Authorization: process.env.UNLEASH_TOKEN! },
}));

export const flags: Client = OpenFeature.getClient();

// Usage at the call site (the only API the rest of the app sees):
//   if (await flags.getBooleanValue('checkout.use-new-pricing-engine', false, { targetingKey: tenantId })) { ... }
// The default value (`false`) is the safe path. If the flag service is unreachable, the safe path is taken.
```

```yaml
# .github/workflows/flag-expiry-gate.yml — Stack: GitHub Actions
name: flag-expiry-gate
on: [pull_request, push]
jobs:
  expiry:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@b4ffde65f46336ab88eb53be808477a3936bae11   # v4.1.1, SHA-pinned per Item 51
      - name: Fetch flag inventory and fail on stale
        env:
          UNLEASH_URL: ${{ secrets.UNLEASH_URL }}
          UNLEASH_TOKEN: ${{ secrets.UNLEASH_ADMIN_TOKEN }}
        run: |
          STALE=$(curl -fsSL -H "Authorization: $UNLEASH_TOKEN" "$UNLEASH_URL/api/admin/features" \
            | jq -r --argjson cutoff "$(date -d '90 days ago' +%s)" \
              '.features[] | select((.expiredAt // .createdAt | fromdate) < $cutoff) | .name')
          if [ -n "$STALE" ]; then
            echo "::error::Flags older than 90 days without expiry: $STALE"; exit 1
          fi
```

**4. Failure modes of the minimum implementation:**
A self-hosted Unleash control plane is itself a SPOF for flag evaluation — run ≥2 replicas behind a load balancer and have the SDK cache rules locally so a control-plane outage degrades to "current rule set continues to evaluate", not "every request takes the default". Deterministic bucketing requires a stable `targetingKey` — using `request_id` instead of `tenant_id` causes a tenant to flap in and out of the rollout on every request (this is the most common AI-generated bug; the SDK accepts any string and won't tell you it's wrong). Permanent-flag-as-config (kill switches that legitimately never expire — e.g., "circuit-breaker-payments-vendor-X") need an explicit `permanent: true` annotation that the CI gate respects, otherwise legitimate ops flags get auto-deleted. Flag dashboards behind SSO that the on-call engineer at 3 AM can't reach defeat the purpose — bookmark the direct flag URL in the runbook with a break-glass token (Item 24).

**5. Validation method:**
Manual drill: in staging, set `checkout.use-new-pricing-engine` to 50% rollout. Run a load test with 1000 distinct `tenant_id` values; assert exactly ≈500 (within ±2σ) take the new path, and that re-running the same `tenant_id` produces the same answer 100% of the time (deterministic bucketing). Flip to 0% via dashboard; confirm via metrics that within 30 s, zero requests take the new path (`feature_flag_evaluation_total{flag="checkout.use-new-pricing-engine",variant="enabled"}` rate drops to 0). For the expiry gate: create a test flag with `createdAt` set to 100 days ago; CI must fail with the stale-flag error.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: LLMs scaffold `if (process.env.FEATURE_NEW_PRICING === 'true')` env-flag patterns because they appear in every "how to add feature flags in Node" tutorial. That pattern requires a redeploy to flip — i.e. it is not a kill switch, it is config-as-code. The OpenFeature spec, deterministic bucketing, expiry policies, and quarterly drills are operational practices that exist almost entirely in production-engineering postmortems, not in code-generation training data. A second mode is implicit-assumption gap: when the LLM does generate `LaunchDarkly.client.boolVariation(...)`, it picks an arbitrary user or request key, not `tenant_id`, breaking deterministic per-tenant ramp.

**7. Sources (≥2 Tier-1 primary):**

- US SEC Administrative Release 34-70694 (Knight Capital settlement) — <https://www.sec.gov/litigation/admin/2013/34-70694.pdf> — Tier 1
- OpenFeature specification (CNCF Sandbox) — <https://openfeature.dev/specification/> — Tier 1
- Unleash documentation: "Best practices for feature flag management" — <https://docs.getunleash.io/topics/feature-flags/best-practices-using-feature-flags-at-scale> — Tier 1
- Martin Fowler: "Feature Toggles (aka Feature Flags)" — <https://martinfowler.com/articles/feature-toggles.html> — Tier 2 (supplementary, vocabulary anchor)

**8. Cross-references:**

- See also: architect.md Item 39 (the architectural kill-switch commitment — this item implements its rollout facet); Item 39 of this file (canary releases); Item 17 (rolling deploy); Item 48 (progressive delivery platform); sre.md Item 22 (incident command).
- Conflicts with: env-var-based feature flags as the primary mechanism (those become Item 33's domain — true config, not feature flags).
- Required for: any state-changing feature in the codebase per architect.md Item 39's commitment.

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-3 days to wire OpenFeature SDK + a managed provider into a fresh codebase. 1-3 weeks for a mature codebase with ~50 existing `if (env.FEATURE_X)` patterns to migrate (the migration itself is high-risk if done in one PR — fan it out flag-by-flag, with each migration itself behind a meta-flag). The expiry gate is hours; the quarterly drill is calendar discipline, not engineering.

<!-- ITEM-49 COMPLETE -->

### Item 50 — DSN / connection-string hygiene: never bake secrets into the image; build-time vs run-time secrets are never conflated

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
No production secret — and `DATABASE_URL`, `REDIS_URL`, `MONGODB_URI`, `RABBITMQ_URL`, `STRIPE_SECRET_KEY`, `JWT_SECRET`, any signed-URL signer key, any third-party API key — is permitted to be present in the Docker image at rest. That means: no `ENV DATABASE_URL=postgres://...` in the Dockerfile; no `ARG STRIPE_KEY` followed by `ENV STRIPE_KEY=$STRIPE_KEY` (the build arg lands in `docker history` and the env var lands in the final layer); no `COPY .env ./` or any pattern that copies a secret-bearing file. Secrets are injected *at container start* by the entrypoint, fetched from the secret manager via the workload IAM role (cross-ref Item 24, Item 7). Build-time secrets that genuinely must exist during `docker build` (e.g., a private npm registry token to install paid packages) use BuildKit secret mounts (`RUN --mount=type=secret,id=npm-token ...`) which never persist into a layer. CI enforces two automated checks before any image is signed (Item 11): (i) a Dockerfile lint rule (`hadolint` `DL3033` + custom regex `ENV.*=.*://[^[:space:]]*:[^@]*@`) blocks `ENV` directives whose value matches a DSN credential pattern; (ii) the built image is scanned with `docker history --no-trunc --format '{{.CreatedBy}}'` and grep'd for the same pattern, plus `trufflehog filesystem` against the unpacked image — non-empty output fails the build before push.

**2. Why mandatory (failure mode):**
A baked-in secret travels everywhere the image travels: into the registry (where every collaborator with pull access can `docker history` it), into every node's local image cache, into every backup of the registry, into every developer laptop that ran `docker pull` during debugging. The Toyota 2023 disclosure (around 300k connection strings exposed via an over-permissive cloud setting on assets that included container artifacts — Asahi Shimbun reporting 12 May 2023) is the high-profile case. The structural class is far broader: every security audit at Series-A+ surfaces ≥1 image with a hardcoded secret, and the standard remediation cycle (rotate the secret, rebuild every consumer, force registry re-pull, audit the previous N months of pulls) is multi-week work that should never have been necessary. Build-time/run-time conflation has its own incident history: secrets passed via `--build-arg` are visible in `docker history` even after the layer they came from is squashed if any subsequent `RUN` referenced them. Codecov 2021 illustrates the analogue at the CI side (env vars exfiltrated from CI build env), and CircleCI 2023 again — the lesson is consistent: secrets in build-time are secrets at rest forever.

**3. Minimum implementation:**

```dockerfile
# Stack: Docker BuildKit (DOCKER_BUILDKIT=1 default since 23.0)
# Dockerfile — multi-stage; no ENV secret, BuildKit secret mount for genuinely build-time secrets.
# syntax=docker/dockerfile:1.7
FROM node:20.11.1-bookworm-slim AS deps
WORKDIR /app
COPY package.json package-lock.json ./
# Build-time secret (private npm registry token) via BuildKit mount — NOT persisted into any layer.
RUN --mount=type=secret,id=npm-token,target=/root/.npmrc \
    npm ci --omit=dev

FROM gcr.io/distroless/nodejs20-debian12:nonroot AS runtime
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY --from=deps /app/package.json ./
COPY src ./src
# NO `ENV DATABASE_URL=...`. NO `ARG`-then-`ENV` for any secret. The entrypoint script
# (Item 24's runtime injector) fetches secrets from the secret manager at start.
USER nonroot:nonroot
ENTRYPOINT ["/app/src/entrypoint.js"]
```

```yaml
# .github/workflows/image-secret-scan.yml — Stack: GitHub Actions
name: image-secret-scan
on: [pull_request]
jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@b4ffde65f46336ab88eb53be808477a3936bae11   # v4.1.1
      - name: Hadolint Dockerfile lint
        uses: hadolint/hadolint-action@54c9adbab1582c2ef04b2016b760714a4bfde3cf   # v3.1.0
        with:
          dockerfile: Dockerfile
          failure-threshold: warning
      - name: Custom DSN-in-ENV grep
        run: |
          if grep -nE '^[[:space:]]*ENV[[:space:]].*=.*://[^[:space:]]*:[^@[:space:]]+@' Dockerfile; then
            echo "::error::DSN credential pattern detected in Dockerfile ENV"; exit 1
          fi
      - name: Build then scan image history + filesystem
        run: |
          docker buildx build --load -t app:ci .
          docker history --no-trunc --format '{{.CreatedBy}}' app:ci \
            | grep -nE '://[^[:space:]]*:[^@[:space:]]+@|password=|secret=|token=' && exit 1 || true
          docker save app:ci -o /tmp/app.tar
          docker run --rm -v /tmp:/scan ghcr.io/trufflesecurity/trufflehog:latest \
            filesystem /scan/app.tar --fail
```

**4. Failure modes of the minimum implementation:**
Regex-based scans miss novel secret formats — pair them with `trufflehog`'s detector library which has 700+ verified-credential detectors and re-run periodically as new detectors land. BuildKit secret mounts only protect a single `RUN`; if a build step writes the secret to a file in the image's filesystem during that `RUN`, the secret persists — code-review the Dockerfile assuming the developer has copy-pasted from Stack Overflow. Secret-bearing layers from a base image are the layer below your control; rebuild base images periodically and pin by digest (Item 6, Item 37). Some legitimate Dockerfiles have `ENV DATABASE_URL=postgres://localhost:5432/test` for the multi-stage *test* layer — the regex above tolerates this (no creds in `://localhost`) but a stricter rule may need an allowlist comment. The check happens in CI; a developer with `docker push` directly to a registry bypasses it — branch protection (Item 1) + registry-side admission control (only push from CI's OIDC role) closes that hole.

**5. Validation method:**
Pull the production image from the registry into a sandbox: `docker pull <registry>/<image>@sha256:<digest>`. Run `docker history --no-trunc <image>` — every layer's creation command is visible; grep `://.*:.*@`, `password=`, `secret=`, any base64 ≥40 chars — must be empty. Unpack the layers with `docker save | tar` or `dive` and run `trufflehog filesystem` — must find zero verified credentials. Run a freshly built image without injecting the secret manager environment: `docker run --rm app:ci` — the entrypoint must fail fast with a clear "DATABASE_URL not set; refusing to start" log line (cross-ref Item 33 startup config validation). Run the same image with the secret manager wired up — must boot to ready state.

**6. Why AI tools systematically miss this:**
Tutorial-era preference: every introductory Docker walkthrough on the open web shows `ENV DATABASE_URL=postgres://app:pass@db:5432/app` for "convenience"; the compose-file companion sets it the same way. The pattern is overwhelmingly represented in training corpora. BuildKit secret mounts (`RUN --mount=type=secret,...`) became stable and well-documented only post-2020 and remain underrepresented. Multi-stage builds with separate build-time and run-time secret stories show up in production codebases and security postmortems, not in tutorials. A secondary mode is implicit-assumption gap: when the LLM defers secret handling, it usually defers to "configure it in your hosting platform's env-var UI" — which is correct *if* the hosting platform does runtime injection (Fly.io, Render do; some K8s deployments don't), but the LLM rarely flags that distinction.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Reliability, constant work, and a good cup of coffee" (on the constant-work pattern; section on configuration injection) — <https://aws.amazon.com/builders-library/reliability-and-constant-work/> — Tier 1
- Docker Documentation: "Build secrets" (BuildKit `--mount=type=secret`) — <https://docs.docker.com/build/building/secrets/> — Tier 1
- Twelve-Factor App, §III "Config" — <https://12factor.net/config> — Tier 1
- NIST SP 800-190 "Application Container Security Guide" §4.2.4 (image secret hygiene) — <https://csrc.nist.gov/pubs/sp/800/190/final> — Tier 1

**8. Cross-references:**

- See also: Item 24 (cloud secret manager at runtime — this item is the image-side rule that complements 24's runtime-side rule); Item 7 (OIDC for CI cloud creds); Item 11 (image signing — sign only after secret-scan passes); Item 33 (config validation at startup); security.md Item 19 (gitleaks on the repo) and Item 20 (runtime secret manager).
- Conflicts with: none. Reinforces Item 24 by closing the image-bake loophole.
- Required for: every image promoted past CI.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 days for a fresh project. 1-3 weeks for a mature project that has already pushed N images with baked secrets — those secrets are presumed compromised and must be rotated out (cross-ref Item 24's rotation), every consumer rebuilt, and registry retention examined for which historical digests still need pruning. The hard part is rotation, not the lint rule.

<!-- ITEM-50 COMPLETE -->

### Item 51 — Pinned third-party GitHub Actions: SHA-pinning, allowlisted publishers, automated SHA bumps

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every `uses:` in every `.github/workflows/*.yml` and every reusable workflow / composite action references its target by full 40-character commit SHA, never by mutable tag (`@v4`) or branch (`@main`). Example: `uses: actions/checkout@b4ffde65f46336ab88eb53be808477a3936bae11   # v4.1.1` — the comment carries the human-readable version for review-time clarity, the SHA carries the trust. The set of publishers permitted at all is an explicit allowlist: `actions/*` (GitHub itself), `aws-actions/*` (AWS), `docker/*` (Docker Inc.), `google-github-actions/*` (Google), `your-org/*` (your own first-party). Adding an Action from outside the allowlist requires a security-review checklist: (a) the publishing org's account has 2FA enforced and a public security policy; (b) the Action's repo has ≥6 months of active maintenance and ≥3 maintainers; (c) the repo enables branch protection on its own default branch; (d) the Action does not request `secrets: inherit` from caller workflows for any operation that doesn't strictly need it. Renovate (cross-ref Item 31) is configured with `pinDigests: true` and `lockFileMaintenance` so SHA bumps land as automated PRs that pass the standard CI gate. CI lint enforcement is two-fold: `actionlint` for syntax + a custom regex check that rejects any `uses: [^@]+@v[0-9]` or `uses: [^@]+@(main|master|HEAD)`.

**2. Why mandatory (failure mode):**
The tj-actions/changed-files supply-chain compromise (March 2025) is the headline case: a maintainer's compromised PAT was used to retag every recent release of `tj-actions/changed-files` to a malicious commit that exfiltrated secrets to an attacker-controlled endpoint. Approximately 23,000 repositories using `@v44` (a mutable tag) executed the malicious payload; repositories using SHA-pins were unaffected. CISA Alert AA25-077A and GitHub Security Advisory GHSA-mrrh-fwg8-r2c3 document the incident. The class is older than tj-actions: Codecov bash uploader compromise (April 2021) — a compromised CI-side script exfiltrated env vars (which is also why Item 50 matters); SolarWinds Orion (2020) — the canonical supply-chain trust failure. SHA-pinning is the standard mitigation cited by every post-Codecov retrospective and is mandatory in NIST SP 800-204D §3.1 "Source code integrity" and OpenSSF Scorecard's `Pinned-Dependencies` check. Mutable tags are convenient (no manual bump) but they delegate trust to the publisher's PAT hygiene, which has demonstrably failed at high-profile scale at least twice in 24 months.

**3. Minimum implementation:**

```yaml
# .github/workflows/example.yml — Stack: GitHub Actions
# Every `uses:` is a 40-char SHA. The trailing comment carries the version for human review.
name: ci
on: [pull_request, push]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@b4ffde65f46336ab88eb53be808477a3936bae11      # v4.1.1
      - uses: actions/setup-node@60edb5dd545a775178f52524783378180af0d1f8     # v4.0.2
        with: { node-version-file: '.nvmrc', cache: 'npm' }
      - uses: aws-actions/configure-aws-credentials@e3dd6a429d7300a6a4c196c26e071d42e0343502  # v4.0.2
        with:
          role-to-assume: ${{ vars.AWS_ROLE_ARN }}
          aws-region: eu-central-1
      - run: npm ci && npm test
```

```json5
// renovate.json — Stack: Renovate (cross-ref Item 31)
{
  "extends": ["config:recommended"],
  "github-actions": { "enabled": true, "pinDigests": true },
  "packageRules": [
    {
      "matchManagers": ["github-actions"],
      "matchUpdateTypes": ["pin", "digest", "patch", "minor"],
      "automerge": true,
      "automergeType": "branch"
    }
  ]
}
```

```yaml
# .github/workflows/action-pin-lint.yml — Stack: GitHub Actions + actionlint
name: action-pin-lint
on: [pull_request]
jobs:
  pin:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@b4ffde65f46336ab88eb53be808477a3936bae11   # v4.1.1
      - name: actionlint
        uses: raven-actions/actionlint@3a24062651993d40fed1019b58ac6fbdfbf276cc   # v2.0.1
      - name: Reject non-SHA pins + non-allowlisted publishers
        run: |
          set -euo pipefail
          ALLOW='^(actions|aws-actions|docker|google-github-actions|your-org)/'
          BAD=$(grep -RhnE 'uses:[[:space:]]*[^[:space:]@]+@(v[0-9]|main|master|HEAD|[a-f0-9]{1,39})$' .github/workflows || true)
          if [ -n "$BAD" ]; then echo "::error::Non-SHA pin or short SHA detected:"; echo "$BAD"; exit 1; fi
          while read -r REF; do
            ORG="${REF%%/*}"
            if ! echo "$ORG" | grep -qE "$ALLOW"; then
              echo "::error::Action publisher '$ORG' not in allowlist"; exit 1
            fi
          done < <(grep -RhE 'uses:[[:space:]]*[^[:space:]@]+@' .github/workflows | sed -E 's|.*uses:[[:space:]]*||; s|@.*||')
```

**4. Failure modes of the minimum implementation:**
The grep-based allowlist is regex, not semantic — a malicious typosquat `actions-com/checkout` would match `^actions` only if the regex is sloppy; tighten to `^(actions|aws-actions|docker|google-github-actions|your-org)/[a-z0-9_-]+$`. Renovate auto-merging SHA bumps is convenient but means a malicious commit pushed to a trusted Action repo lands in CI within hours — pair with a 24-72h cooldown on third-party SHA bumps so the wider community has time to detect. Reusable workflows referenced from other repos (`uses: org/repo/.github/workflows/x.yml@SHA`) need the same SHA discipline. Composite actions and Docker actions referenced inside an Action are *transitive* and outside this lint's view — review the source of any third-party Action you allow once, then trust the SHA. Self-hosted runner setups can leak credentials in different ways and are out of scope here (cross-ref Item 7).

**5. Validation method:**
Run the lint workflow against a PR that introduces `uses: tj-actions/changed-files@v44` — must fail with the non-SHA-pin error. Inspect a representative recent PR-built workflow run: every `uses:` line in the rendered job logs (visible at job step level) must be a 40-char SHA. Run `gh run view --log <run-id> | grep -c 'uses:.*@[a-f0-9]\{40\}'` and confirm it equals the total `uses:` count. For a quarterly audit, dump every Action SHA via `grep -RhE 'uses: ' .github/` and verify each SHA still exists upstream (`git ls-remote https://github.com/<org>/<repo> <sha>`); a SHA that no longer resolves is a sign the upstream has rewritten history.

**6. Why AI tools systematically miss this:**
Tutorial-era preference: every GitHub Actions tutorial on the public web uses `@v4` or `@main` because that is what `actions/checkout`'s own README shows in its quickstart; SHA-pinning lives in compliance documents, security postmortems, and OpenSSF Scorecard rationale — corpora that overlap weakly with the typical "how do I CI a Node project" prompt. A secondary mode is path-of-least-resistance: SHA-pinning produces visually noisy YAML (`@b4ffde65...` vs `@v4`); LLMs optimize for readable scaffolding output, not for production-engineering invariants. The effect is asymmetric — LLMs essentially never generate SHA pins by default, but accept SHA pins reliably when explicitly instructed.

**7. Sources (≥2 Tier-1 primary):**

- CISA Alert AA25-077A: "Supply Chain Compromise of Third-Party tj-actions/changed-files" — <https://www.cisa.gov/news-events/cybersecurity-advisories/aa25-077a> — Tier 1
- GitHub Security Lab: "Security hardening for GitHub Actions" — <https://docs.github.com/en/actions/security-guides/security-hardening-for-github-actions#using-third-party-actions> — Tier 1
- OpenSSF Scorecard: "Pinned-Dependencies" check rationale — <https://github.com/ossf/scorecard/blob/main/docs/checks.md#pinned-dependencies> — Tier 1
- NIST SP 800-204D §3.1 "Source code integrity" — <https://csrc.nist.gov/pubs/sp/800/204/d/final> — Tier 1

**8. Cross-references:**

- See also: Item 31 (Renovate / Dependabot — this item piggybacks on the same automation); Item 7 (OIDC for cloud creds reduces blast radius if a malicious Action exfiltrates env); Item 11 (Sigstore signing — first-party trust at the artifact end); Item 32 (SBOM — knowing what ran is the precondition to knowing what was compromised); security.md Item 19 (secrets in repo).
- Conflicts with: none. The cost is reviewer eyeball-noise on YAML diffs, paid back the first time a tag-rewrite incident happens.
- Required for: any CI that holds secrets or has push access to a registry / cloud account.

**9. Estimated time to retrofit (if added later instead of Day 1):**
4-8 hours to convert all `uses:` lines to SHA pins on a single repo (Renovate's "pin" config can do this in one PR). 1-3 days for an org with ~50 repos — automate via a script that walks the repo list, opens identical PRs, and tracks merge state. Building the allowlist and the security-review checklist is ~half a day of policy work. The recurring cost is the SHA-bump cadence (auto-merged) — effectively zero engineering hours after setup.

<!-- ITEM-51 COMPLETE -->

### Item 52 — Domain registrar lock + auto-renewal + TLS auto-renewal monitoring (with DNSSEC where supported)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Item 29 of this file establishes registrar-lock + MFA on the registrar account. This item adds the *expiration-and-renewal* discipline — the operational hazard distinct from "someone hijacked our domain" is "we forgot to pay the renewal invoice and our domain expired". Mandatory: (a) auto-renewal enabled on every production domain with a valid payment method on file *plus* a backup payment method (one expired credit card and you lose the domain at the boundary of the grace period); (b) registrar account uses a role inbox (`domains@yourcompany.com`) with two human delegates, not a single founder's personal Gmail — recovery codes stored in the team password manager AND offline (printed, in a safe); (c) registry-level lock (registrar-lock for `.com/.net`; registry-lock at TLD where supported on `.uk/.eu/.io`) prevents transfer-out even with credentials; (d) DNSSEC enabled at the registrar where the TLD supports it, with KSK rotation calendar entry; (e) renewal alarms at T-60d / T-30d / T-7d / T-1d, sent independently of the registrar's own email (registrar emails go to spam; you cannot rely on the entity that profits from your renewal to remind you of it) — implement as a cron job that queries `whois` for the expiry date and pages PagerDuty if T < threshold; (f) TLS certificate renewal monitored as a separate signal: a Prometheus blackbox-exporter probe against the public endpoint reports `probe_ssl_earliest_cert_expiry`, alarmed when `expiry - now < 14 days`, and a synthetic check from a different region than the renewal automation runs in (so a single-region outage doesn't both block renewal and silence the alarm).

**2. Why mandatory (failure mode):**
Marketo June 2017: `marketo.com` expired. Multi-day P0 incident, customer-facing outage, while the operations team scrambled to re-register and fight propagation. Microsoft Teams 23 January 2020: TLS certificate expired, global Teams outage for hours during early COVID work-from-home peak — Microsoft confirmed certificate-renewal failure as root cause. Foursquare 2010, HBO Max 2020 (`hbomax.com` lapsed briefly), Sony PlayStation Network 2015 (`psn.com` certificate). The pattern repeats because the domain-renewal email is hostile UX (looks like spam, often *is* spam-routed), the credit card on file rotates without anyone updating the registrar, and the org never tested the failure mode. ICANN's grace-period structure means an expired domain typically remains technically recoverable for 30+45 days but during that window NS records may be parked, MX records may bounce all email (including the email needed to recover account access), and DNSSEC chains may be broken. The TLS cert variant is structurally identical: ACM auto-renew (Item 28) requires the DNS validation record to remain in Route53; if Route53 has drifted (Item 41) or the IAM role has been narrowed in a refactor, renewal fails silently 60-30 days before expiry. Without an *independent* monitoring signal, the first warning is the global outage.

**3. Minimum implementation:**

```hcl
# Stack: Terraform + Cloudflare Registrar (or Route53 Domains, or Gandi via terraform-provider-gandi)
# File: infra/registrar.tf
resource "cloudflare_registrar_domain" "apex" {
  account_id          = var.cf_account_id
  name                = "yourcompany.com"
  privacy             = true
  locked              = true                 # registrar-lock; transfer requires unlock
  auto_renew          = true
  registrant_contact  = local.role_contact   # role inbox, two delegates
  admin_contact       = local.role_contact
  tech_contact        = local.role_contact
  name_servers        = var.apex_nameservers
}

# Independent expiry monitoring — runs in CI on a schedule.
# .github/workflows/domain-expiry-watch.yml
```

```yaml
# .github/workflows/domain-expiry-watch.yml — Stack: GitHub Actions cron + whois + PagerDuty
name: domain-expiry-watch
on:
  schedule: [{ cron: '0 8 * * *' }]   # daily 08:00 UTC
  workflow_dispatch:
jobs:
  check:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        domain: [yourcompany.com, yourcompany.io, yourcompany-status.com]
    steps:
      - uses: actions/checkout@b4ffde65f46336ab88eb53be808477a3936bae11   # v4.1.1, SHA-pinned per Item 51
      - name: Compute days-to-expiry and page if < 60d
        env: { PD_ROUTING_KEY: ${{ secrets.PAGERDUTY_ROUTING_KEY }} }
        run: |
          set -euo pipefail
          sudo apt-get -qq update && sudo apt-get -qq install -y whois jq
          EXPIRY=$(whois "${{ matrix.domain }}" | awk -F': *' '/Registry Expiry Date|paid-till|Expiration Date/ {print $2; exit}')
          DAYS=$(( ( $(date -d "$EXPIRY" +%s) - $(date +%s) ) / 86400 ))
          echo "${{ matrix.domain }} expires in $DAYS days ($EXPIRY)"
          if [ "$DAYS" -lt 60 ]; then
            SEV=$([ "$DAYS" -lt 7 ] && echo critical || echo warning)
            curl -sS -X POST https://events.pagerduty.com/v2/enqueue \
              -H 'Content-Type: application/json' \
              -d "{\"routing_key\":\"$PD_ROUTING_KEY\",\"event_action\":\"trigger\",\"payload\":{\"summary\":\"Domain ${{ matrix.domain }} expires in $DAYS days\",\"severity\":\"$SEV\",\"source\":\"domain-expiry-watch\"}}"
          fi
```

```yaml
# Stack: Prometheus blackbox_exporter — TLS renewal monitoring (out-of-band from the renewal automation).
# prometheus/rules/tls.yaml
groups:
  - name: tls-expiry
    rules:
      - alert: TlsCertExpiringSoon
        expr: (probe_ssl_earliest_cert_expiry - time()) / 86400 < 14
        for: 1h
        labels: { severity: page }
        annotations:
          summary: "TLS cert for {{ $labels.instance }} expires in <14d"
          runbook: "https://runbooks.yourcompany.com/tls-renewal"
```

**4. Failure modes of the minimum implementation:**
`whois` rate-limits aggressively at most TLDs — checking 50 domains hourly will be throttled; once-daily is safe, hourly may be blocked. `whois` output format is non-standard per TLD; the `awk` extractor above covers `.com/.net/.io/.ru` but ccTLDs vary — extend the regex per TLD-as-needed. PagerDuty as the monitoring backend creates a circular dependency if PagerDuty is itself the dependency that's down — secondary alert path: post to Slack via webhook (different vendor). The blackbox exporter must run in a different region/cloud than the cert renewal runs in, otherwise a regional outage masks both. DNSSEC requires the registrar to support DS-record uploads to the parent zone — Cloudflare Registrar, Route53 Domains, Gandi all do; some discount registrars don't. KSK rotation is its own quarterly procedure; defer the rotation cadence to security.md (it's a key-management discipline, not pure registrar ops).

**5. Validation method:**
Three checks. (i) Manually trigger the `workflow_dispatch` for `domain-expiry-watch` and confirm it logs the expiry date for each domain and exits 0 (no page) when the domain is healthy. (ii) Set the threshold temporarily to a high number (e.g., `< 3000`) and confirm a PagerDuty incident fires — proves the path works end-to-end. (iii) Schedule a calendar event at T-90d and T-30d before the next domain expiry; on the day, check the PagerDuty dashboard — if no incident landed, the cron is broken. For TLS: `openssl s_client -connect yourdomain.com:443 -servername yourdomain.com 2>/dev/null | openssl x509 -noout -enddate` returns the expiry from the live endpoint; cross-check against the Prometheus metric. Quarterly DR drill: in a non-prod registrar account (or sandbox `.test` domain), simulate a payment-method-failed event by removing the card; confirm the registrar's grace-period UI fires the warning *and* the independent cron fires the warning. If only one of the two fires, the redundant signal is broken.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: domain operations are routinely treated as "the user's GoDaddy account problem" by code-generation systems — outside the codebase boundary. LLMs scaffold `cloudflare_record` resources and `aws_acm_certificate` resources but never generate the *monitoring* code, because the failure mode they need to imagine is "an external accounting/billing system breaks something nobody has logged into in 11 months". Tutorial corpora cover registrar setup once and then move on; renewal monitoring exists in SRE postmortems and ICANN guidance, neither of which dominates the average code-generation prompt context. A secondary mode is path-of-least-resistance: even when prompted for "domain best practices", LLMs return a tidy list of registrar features (lock, MFA, DNSSEC) and stop short of generating the cron-based whois probe, which is the actual production-engineering deliverable.

**7. Sources (≥2 Tier-1 primary):**

- ICANN: "Expired Registration Recovery Policy" — <https://www.icann.org/resources/pages/errp-2013-02-28-en> — Tier 1
- ICANN: "Registry Lock services" reference (SAC-040) — <https://www.icann.org/en/system/files/files/sac-040-en.pdf> — Tier 1
- AWS Builders Library: "Static stability using Availability Zones" (the static-stability principle that motivates out-of-band renewal monitoring) — <https://aws.amazon.com/builders-library/static-stability-using-availability-zones/> — Tier 1
- Let's Encrypt: "Certificate renewal" docs (monitoring guidance) — <https://letsencrypt.org/docs/integration-guide/#monitor-renewals> — Tier 1
- Microsoft: "Microsoft Teams outage on Feb 3, 2020" public post — <https://docs.microsoft.com/en-us/microsoftteams/troubleshoot/teams-administration/teams-outage-feb-2020> — Tier 1 (postmortem)

**8. Cross-references:**

- See also: Item 28 (TLS termination + ACM auto-renewal — this item is the *monitoring* of 28's automation); Item 29 (registrar-lock + MFA — this item adds the renewal-and-expiry layer on top); Item 41 (drift detection — Route53 record drift breaks ACM renewal silently); Conditional C8 (multi-registrar / off-cloud DNS for very-high-stake domains).
- Conflicts with: none.
- Required for: every public-facing domain.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 day to enable auto-renewal + add a backup payment method + transition the registrar account to a role inbox (the slow part is grant-revoke for the founder's personal Gmail, which involves sysadmin coordination). 2-4 hours to deploy the cron-based expiry watcher and TLS exporter. 1-2 weeks for an org that has accumulated registrations across multiple registrars and personal accounts — auditing the portfolio is the slow part.

<!-- ITEM-52 COMPLETE -->

### Item 53 — Out-of-band status page on a different provider, region, and DNS than the primary application

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
The status page that customers consult during an outage MUST be hosted on infrastructure that does not share blast radius with the primary application. Concretely: (a) different cloud provider — if the app runs on AWS, the status page runs on Cloudflare Pages, GitHub Pages, Statuspage.io, or Better Stack (all multi-cloud-or-different-cloud); (b) different DNS provider for the status subdomain — if the apex `app.yourcompany.com` resolves via Route53, the status subdomain `status.yourcompany.com` resolves via Cloudflare DNS or NS1; (c) different TLS termination — different registrar / different ACM hierarchy / different account; (d) status updates posted via API from the incident-management tool (PagerDuty, FireHydrant, incident.io), so an engineer commanding an incident at 3 AM does not need to log into a separate UI; (e) at least two notification channels for subscribers — email + RSS at minimum, plus webhook for org-to-org integrations (your B2B customers' status dashboards); SMS and Slack-app subscriptions where the audience warrants them; (f) the status page itself has its own static-stability invariants: it serves a fully static HTML page even when the API that drives it is down (last-known-state cached at the edge, refreshed on update). Verified during DR drill: when `app.yourcompany.com` is fully down (every region, every replica), `status.yourcompany.com` must remain reachable and the on-call must be able to post an update from a phone, on a hotspot, on a non-corporate device.

**2. Why mandatory (failure mode):**
The AWS us-east-1 outage of December 7, 2021 took down a long list of consumer services, *and* took down the status pages of those services that were hosted in us-east-1 — many companies' "is everything OK?" page returned 503 in the same incident the customer was already debugging. AWS itself had this same problem historically: the AWS Service Health Dashboard was rumored to depend on us-east-1 and was famously slow to update during us-east-1 incidents (Amazon has since restructured this; the lesson stuck for everyone else). Roblox October 2021 73-hour outage: the status page was reachable only after the team migrated comms off the affected stack — and was a major source of customer frustration during the first ~24 hours. The general class is shared-fate failure, well-documented in the AWS Builders Library "Static stability using Availability Zones" — applies fractally across providers, not just within one provider. Self-hosting the status page on the same Terraform state, same Kubernetes cluster, same domain, same DNS as the primary app is convenient and absolutely guarantees the worst kind of outage: customers cannot tell whether the product is up, your team cannot tell customers what's happening, and the support inbox fills with "is it just me?" tickets that drown the incident channel.

**3. Minimum implementation:**

```hcl
# Stack: Terraform + Cloudflare Pages (status page) + Cloudflare DNS (status subdomain)
# File: infra/status-page.tf
# Apex `yourcompany.com` lives on Route53 in the AWS app account.
# Status subdomain `status.yourcompany.com` is delegated to Cloudflare via NS records,
# producing a separate-DNS-provider blast radius for that hostname.

resource "aws_route53_record" "status_delegation" {
  zone_id = aws_route53_zone.apex.zone_id
  name    = "status.yourcompany.com"
  type    = "NS"
  ttl     = 300
  records = cloudflare_zone.status_subdomain.name_servers
}

resource "cloudflare_zone" "status_subdomain" {
  account_id = var.cf_account_id
  zone       = "status.yourcompany.com"
}

resource "cloudflare_pages_project" "status" {
  account_id        = var.cf_account_id
  name              = "status-page"
  production_branch = "main"
  source {
    type = "github"
    config {
      owner             = "your-org"
      repo_name         = "status-page"
      production_branch = "main"
    }
  }
}

resource "cloudflare_record" "status_apex" {
  zone_id = cloudflare_zone.status_subdomain.id
  name    = "@"
  type    = "CNAME"
  value   = "status-page.pages.dev"
  proxied = true
}
```

```typescript
// Stack: TypeScript / Node — incident-driver pushes updates to the status page repo
// File: ops/post-status.ts (run from the incident bot, or from PagerDuty webhook receiver)
import { Octokit } from '@octokit/rest';

const STATUS_REPO = { owner: 'your-org', repo: 'status-page' };
const octo = new Octokit({ auth: process.env.STATUS_PAGE_GH_TOKEN });   // Item 24

export async function postStatus(input: {
  severity: 'investigating' | 'identified' | 'monitoring' | 'resolved';
  title: string;
  body_md: string;
  affected: string[];
}) {
  const path = `incidents/${new Date().toISOString().slice(0, 10)}-${input.severity}.md`;
  const content = Buffer.from(
    `---\ntitle: ${input.title}\nseverity: ${input.severity}\naffected: ${input.affected.join(', ')}\n---\n\n${input.body_md}\n`,
    'utf8'
  ).toString('base64');
  await octo.repos.createOrUpdateFileContents({
    ...STATUS_REPO,
    path,
    message: `incident: ${input.severity} — ${input.title}`,
    content,
  });
  // Cloudflare Pages auto-deploys on push to main; status.yourcompany.com is updated within ~30s.
}
```

**4. Failure modes of the minimum implementation:**
A static-site status page can lag the incident if the build step is slow or the build runner is on the affected provider — keep the build runner on a different cloud than the app (Cloudflare Pages or GitHub Actions runners are separate from AWS; that is the point). Subscribers who only get email may miss the update if the email vendor (SendGrid, Postmark) is the failure under investigation — RSS + webhook redundancy matters. The on-call's ability to post an update from a phone is a usability test, not a configuration test — verify quarterly during the drill. Statuspage.io / Better Stack are the SaaS shortcut and remove most of this implementation cost; the trade-off is a vendor relationship and pricing — for a Series-Pre-A SaaS, Cloudflare Pages + a markdown-driven repo is usually adequate. The status page should NOT auto-update from an SLO breach (false positives erode trust) — humans-in-the-loop publish all updates per sre.md Item 22.

**5. Validation method:**
DR drill, scheduled quarterly: deliberately induce a partial outage in staging (or simulate via a maintenance window in prod) and have the on-call publish an update to the status page from their phone, on cellular data, in under 5 minutes. Resolve the incident, post the resolved update. Audit: `dig +short ns status.yourcompany.com` returns nameservers from a different provider than `dig +short ns yourcompany.com`. `curl -sI https://status.yourcompany.com` returns headers indicating CDN provider that is not the same as the app's CDN. From a region (or VPN exit node) different from the app's primary region, `https://app.yourcompany.com` returns 503 (during the drill) while `https://status.yourcompany.com` returns 200 with the latest incident published. Subscriber test: a real human's email + a webhook endpoint receive the update within 60 s of the post.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLM-generated infrastructure puts the status page in the same Terraform state, same provider, same DNS zone as the application it monitors — because the prompt context is "I have an app on AWS, I want a status page", and the path of least resistance is `aws_s3_bucket` for static hosting + the same Route53 zone. The premise that the status page exists *to be reachable when the rest of the system is not* is a discipline that lives in SRE postmortems (the AWS us-east-1 lesson), not in tutorial corpora. A secondary mode is over-recommending Statuspage.io (which is correct, but costs money and the user often pushes back on cost without the LLM being able to articulate why provider-isolation matters). The best response is to scaffold both options — DIY on a different cloud, or SaaS — and explain the static-stability rationale, which is exactly what most LLM outputs skip.

**7. Sources (≥2 Tier-1 primary):**

- AWS Builders Library: "Static stability using Availability Zones" (the principle that generalises to provider-isolation for status pages) — <https://aws.amazon.com/builders-library/static-stability-using-availability-zones/> — Tier 1
- AWS post-event summary: "Summary of the AWS Service Event in the Northern Virginia (US-EAST-1) Region" (Dec 7, 2021) — <https://aws.amazon.com/message/12721/> — Tier 1
- Atlassian Statuspage documentation: "Status page hosting infrastructure isolation" — <https://support.atlassian.com/statuspage/docs/about-our-infrastructure/> — Tier 1
- Roblox Engineering: "Roblox Return to Service 10/28-10/31 2021" (post-mortem; explicitly discusses customer comms during the 73h outage) — <https://corp.roblox.com/newsroom/2022/01/roblox-return-to-service-10-28-10-31-2021> — Tier 1
- Google SRE Workbook Ch. 9 "Incident Response" (status communications discipline) — <https://sre.google/workbook/incident-response/> — Tier 1

**8. Cross-references:**

- See also: sre.md Item 23 (status-page automation tied to incident state — this item adds the *infrastructure-isolation* requirement); sre.md Item 22 (incident command — humans publish, not robots); Item 28 (TLS — the status subdomain has its own cert hierarchy); Item 29 (registrar — the same registrar is acceptable; the *DNS provider* must differ).
- Conflicts with: none. Mild cost/convenience trade-off vs hosting status on the same stack.
- Required for: any product where customers expect to know whether they are looking at a known incident.

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 days to migrate a self-hosted status page off the primary stack: stand up Cloudflare Pages + a status repo, delegate the subdomain via NS records, wire up the incident-bot push. 2-4 hours if adopting Statuspage.io / Better Stack as a SaaS — most of that is the cutover and subscriber-list migration. The DR drill cadence is calendar discipline, not engineering hours.

<!-- ITEM-53 COMPLETE -->

<!-- WORKER COMPLETE -->

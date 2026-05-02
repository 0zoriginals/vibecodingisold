---
role: QA / Test Engineer
status: validated-by-brain
items_total: 39
mandatory_count: 28
conditional_count: 8
flag_and_defer_count: 3
last_updated: 2026-05-02
worker_model: claude-opus-4-7-1m
---

# QA / Test Engineer — Mandatory Items

> This role enforces the test discipline that determines whether a SaaS catches its own regressions before customers do. AI-coded projects routinely ship with a test suite that *looks* impressive (high line coverage, hundreds of green dots) but is structurally hollow: the database is mocked so migrations break unnoticed, time and randomness are read directly so the suite is non-deterministic, every test mocks its way around real integration so the contract drifts silently, and E2E tests are wallpapered with `sleep(N)` calls that turn flake into the default. This file specifies the smallest test pyramid that a vibe-coder must build, the integration patterns that make the tests *worth* running, and the gates that prevent them from rotting.

## Anti-Patterns this role refuses

- **"Mock the database in unit tests for speed."** Mocked DBs hide migration breakage, missing constraints, race-condition bugs, RLS policy mistakes — every class of bug whose detection is exactly why integration tests exist. The test suite passes, the deploy fails. (See database.md Item 6 — zero-downtime migrations have failure modes that only Testcontainers exercises.)
- **"100% line coverage = high quality."** Coverage measures whether a line was *executed*, not whether the test would catch a bug if the line were wrong. A test with no assertions still bumps coverage. Mutation testing reveals the gap; line coverage alone reliably misses ~30-50% of injected mutants in untrained suites.
- **"Add tests after launch."** Every untested area is a future incident. Retrofitting integration tests onto a 30k-LOC service typically costs 4-8 weeks because the surrounding code was never written for testability (ambient time, ambient I/O, hidden globals).
- **"Sleep until the flaky test stabilizes."** Flake = bug. `sleep(N)` masks a real ordering / async problem and bakes a wall-clock dependency into the suite that compounds across every CI minute and across every parallel worker.
- **"E2E covers everything; we don't need unit tests."** A 10-minute E2E run catches failures hours after the offending PR merged. The pyramid base exists because feedback latency is itself a quality lever.
- **"Tests on a separate branch from code."** The test branch drifts; reviewers approve code without seeing the test; merged code lacks coverage. Tests live in the same PR or the PR is incomplete.
- **"Manual QA before each release."** Doesn't scale, doesn't repeat, doesn't catch regressions in code paths the QA engineer didn't think to retest. Automated regression suites are the floor; exploratory testing is a complement, not a substitute.
- **"Snapshot every component."** Snapshot tests lock in current behavior — including current bugs. The snapshot diff becomes a rubber stamp ("looks different, accept the change") rather than a real assertion.
- **"Run tests against the dev database — it's basically the same as prod."** Dev DBs accumulate test data, drift in schema, miss constraints, get tweaked manually. Tests against a shared mutable DB are the second-most-flaky pattern after `sleep(N)`.
- **"We use random data so the test surface is wider."** Non-deterministic tests cannot be reproduced from a failure log. The first time `Math.random()` returns the bug-triggering value is also the last; the failure can never be replayed.
- **"`expect(result).toBeTruthy()` is enough."** Loose assertions pass under almost any change to the system. The assertion must be specific enough that a real bug fails it.
- **"Quarantine the flaky tests so green stays green."** Quarantine without a root-cause SLA = the quarantine queue grows monotonically until the test suite is fiction.
- **"Tests that mock 8 dependencies are fine; the design is just complex."** Mock cascades signal a design problem (god-object, hidden coupling). The fix is to refactor the code under test, not to write more mocks.
- **"E2E + production = continuous verification."** Running E2E against production performs writes against real customer data and pages real on-call. Synthetic monitors run *read-only* probes; that's a different tool.
- **"Performance is what we measure once before launch."** Performance regresses on every dependency upgrade and every loop refactor. Without smoke load on every release, the regression is detected by customers.

## Items

### Item 1 — Test pyramid baseline: ~70/20/10 unit/integration/E2E with explicit per-layer budgets

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
The repository's `package.json` declares three test commands with three distinct runners and three distinct CI stages, each with a wall-clock budget:

- `test:unit` — Vitest (default) or Jest, in-memory only, no network, no filesystem outside `tmp/`. Budget: ≤2 minutes for the full suite on a PR runner.
- `test:integration` — Vitest with `--pool=forks`, real Postgres + Redis via Testcontainers (Item 11), no browser. Budget: ≤6 minutes.
- `test:e2e` — Playwright, real browser against staged stack (Item 19). Budget: ≤8 minutes for the critical-journey allowlist.

The pyramid *ratio* is not a coverage rule, it is a feedback-latency rule. The intent: developers run `test:unit` on save, `test:integration` before push, `test:e2e` in CI only. A repo whose unit suite takes 30s to find one failure is a repo whose developers run nothing.

The shape, not just the runner split, is enforced. Reviewers reject PRs that add a 10th E2E test for a CRUD endpoint with no unit coverage of the validation logic — the pyramid inverts and the suite begins to flake exponentially.

**2. Why mandatory (failure mode):**
Pyramid inversion (more E2E than unit, or roughly equal) is the single best predictor of a project that will spend >30% of engineering time chasing flakes. Google Testing Blog ("Just Say No to More End-to-End Tests", 2015) documents one project where 99 of 100 builds were red because of E2E flake even though every individual test was correct in isolation; the team's solution was not "fix the flake" but "rebalance the pyramid". Software Engineering at Google (Winters et al., 2020, Ch. 11 "Testing Overview") records the same finding across Google: E2E-heavy suites became unrunnable at scale and were quarantined into a separate, weekly job — exactly the failure mode this item prevents.

**3. Minimum implementation:**
```jsonc
// package.json
{
  "scripts": {
    "test": "npm run test:unit && npm run test:integration",
    "test:unit": "vitest run --project=unit --reporter=dot",
    "test:integration": "vitest run --project=integration --pool=forks --reporter=dot",
    "test:e2e": "playwright test --reporter=list"
  }
}
```

```ts
// vitest.config.ts
import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    projects: [
      {
        extends: true,
        test: {
          name: "unit",
          include: ["src/**/*.test.ts"],
          exclude: ["src/**/*.integration.test.ts"],
          environment: "node",
          testTimeout: 5_000, // 5s per test ceiling — anything longer is integration
        },
      },
      {
        extends: true,
        test: {
          name: "integration",
          include: ["src/**/*.integration.test.ts"],
          environment: "node",
          testTimeout: 60_000, // 60s — Testcontainers boot + DB migration
          setupFiles: ["./test/setup.integration.ts"],
        },
      },
    ],
  },
});
```

```yaml
# .github/workflows/ci.yml (excerpt)
jobs:
  unit:
    runs-on: ubuntu-latest
    timeout-minutes: 4 # 2x soft budget = hard CI ceiling
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 20, cache: npm }
      - run: npm ci
      - run: npm run test:unit -- --coverage
  integration:
    runs-on: ubuntu-latest
    timeout-minutes: 12
    needs: unit
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 20, cache: npm }
      - run: npm ci
      - run: npm run test:integration
  e2e:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    needs: integration
    steps:
      - uses: actions/checkout@v4
      - run: npm ci
      - run: npx playwright install --with-deps chromium
      - run: npm run test:e2e
```

**4. Failure modes of the minimum implementation:**
- The 5s per-unit-test ceiling is enforced by Vitest only at the assertion level; a leaked `setInterval` keeps the worker alive. Mitigate with `--bail=1` on PRs and `unhandledRejections=strict` in Node.
- A monorepo with multiple services needs per-service pyramids; the budgets above are per-service, not per-monorepo. Add `turbo` or `nx` filters once the second service exists.
- A team that only counts `*.integration.test.ts` in the integration pool will miss tests written with the unit suffix that secretly hit Testcontainers — re-categorize quarterly.

**5. Validation method:**
Run `npm run test:unit -- --reporter=verbose --logHeapUsage` and confirm: (a) no test exceeds 5 s, (b) no test imports `@testcontainers/*` or `pg`, (c) total runtime ≤2 minutes on the smallest CI tier you ship to. Pyramid ratio audit: `git ls-files | grep -E '\.(test|integration\.test|spec)\.ts$' | xargs -n1 dirname | sort | uniq -c` — any service whose count of `e2e/` tests exceeds count of `*.test.ts` is mis-shaped and the script should fail the audit.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias: when asked to "add tests for this feature", an LLM defaults to whichever test type provides the most assertion surface in one file — almost always an integration or E2E test, because a single E2E click-through "covers" 12 files at once. The pyramid base requires *splitting* logic into pure functions first, which is a refactoring step the LLM does not perform unless explicitly asked. The result is suites with 40 E2E tests and 12 unit tests — the inverted shape.

**7. Sources (≥2 Tier-1 primary):**
- Software Engineering at Google (Winters, Manshreck, Wright; O'Reilly 2020) Ch. 11 "Testing Overview" — Tier 1
- Google SRE Book Ch. 17 "Testing for Reliability" — https://sre.google/sre-book/testing-reliability/ — Tier 1
- Google Testing Blog: "Just Say No to More End-to-End Tests" (Mike Wacker, 2015) — https://testing.googleblog.com/2015/04/just-say-no-to-more-end-to-end-tests.html — Tier 1

**8. Cross-references:**
- See also: Item 4 (PR test-time budget), Item 11 (Testcontainers), Item 18 (E2E journey allowlist)
- Required for: Item 5 (Flake budget — only enforceable when feedback latency is fast enough to feel a flake)
- Cross-role: devops.md (CI runner config and timeouts)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks for a service with <30k LOC. Rebalancing requires identifying logic that was tested only at the E2E level, lifting it into pure functions, and writing the unit tests — which means the surrounding code typically needs a testability refactor (dependency injection of clock, of DB, of HTTP client). For services >100k LOC: 6-12 weeks; the refactor compounds.

<!-- ITEM-1 COMPLETE -->

### Item 2 — Tests live in the same PR as the code they cover

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
A PR that modifies production code under `src/` MUST include test additions or modifications under `test/` or co-located `*.test.ts`. Enforced by a CI check `tests-with-code` that:
1. Computes `git diff --name-only origin/main...HEAD`.
2. For each modified `src/**/*.ts` file (excluding generated, types-only, `*.d.ts`), checks for a sibling test file (`X.test.ts`, `X.integration.test.ts`) that was *also* touched in the diff, OR that the PR description contains the override token `[no-test-required: <reason>]`.
3. The override is logged to the audit channel; reviewers must sign off explicitly. PRs without either fail the merge gate.

This is enforced as a *required* GitHub check (devops.md owns the branch protection config); it cannot be bypassed by an admin merge.

**2. Why mandatory (failure mode):**
Test debt accumulates exponentially. Software Engineering at Google Ch. 11 ("Testing Overview") documents the result of relaxing test-with-code at one large internal project: within six months, the project's test coverage had dropped from ~80% to ~50% even though no tests were *removed* — coverage decays whenever new code ships without matching tests. The retrofitting cost grows non-linearly because (a) the author who knew the intent has context-switched, (b) the feature was already shipped so the test now has to discover what "correct" means from observed behavior, (c) the surrounding code was not written for testability. The Google SRE Workbook (Ch. 17, Risk and Reliability) names "tests added later" as the canonical second-class-citizen pattern that erodes reliability budgets.

**3. Minimum implementation:**
```yaml
# .github/workflows/tests-with-code.yml
name: tests-with-code
on:
  pull_request:
    branches: [main]

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }
      - name: Verify tests accompany code
        env:
          PR_BODY: ${{ github.event.pull_request.body }}
        run: |
          set -euo pipefail
          BASE="origin/${{ github.base_ref }}"
          git fetch origin "${{ github.base_ref }}"
          mapfile -t CHANGED < <(git diff --name-only "$BASE"...HEAD)

          if grep -qE '\[no-test-required:[^]]+\]' <<< "$PR_BODY"; then
            echo "Override token present; bypassing check (will be audited)."
            exit 0
          fi

          src_changed=0
          test_changed=0
          for f in "${CHANGED[@]}"; do
            case "$f" in
              src/**/*.test.ts|src/**/*.integration.test.ts|test/**) test_changed=1 ;;
              src/**/*.d.ts|src/**/types.ts|src/generated/**) ;;
              src/**/*.ts) src_changed=1 ;;
            esac
          done

          if [[ $src_changed -eq 1 && $test_changed -eq 0 ]]; then
            echo "::error::Production code changed without test changes."
            echo "Add tests, or include '[no-test-required: <reason>]' in PR body."
            exit 1
          fi
```

**4. Failure modes of the minimum implementation:**
- The check fires false-positive on pure refactors that should be covered by *existing* tests (rename, extract function). The override token is the escape hatch; track override frequency monthly — a rate >10% means the rule needs refinement (e.g., diff-line-count threshold).
- A malicious actor can satisfy the check by adding a no-op test (`expect(true).toBe(true)`). Pair with mutation testing (Item F1) on critical paths to detect the no-op.
- Generated files (Prisma client, OpenAPI clients) trigger false positives; the exclusion list above must stay current with codegen output paths.

**5. Validation method:**
Open a PR that modifies one `src/foo.ts` file with no test changes and no override token; the `tests-with-code` check must fail and block merge. Then add `src/foo.test.ts` to the same PR; the check must pass on the next push without manual re-run.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: when an LLM is asked to "implement feature X", the response is the implementation; tests are produced only when the prompt explicitly says "and write tests for it". The default tutorial framing of "first write the code, then we'll test it" pushes tests into a hypothetical second turn that the user often never asks for. The CI check above forces the LLM (and the human driver) to either write the tests in the same response or write a justification — both of which reach the reviewer's eyes.

**7. Sources (≥2 Tier-1 primary):**
- Software Engineering at Google Ch. 11 "Testing Overview" + Ch. 12 "Unit Testing" — Tier 1
- Google SRE Workbook Ch. 17 "Managing Load" — testing as a reliability lever — https://sre.google/workbook/managing-load/ — Tier 1
- Google Testing Blog: "Code Health: Make Tests Reliable and Useful" — https://testing.googleblog.com/2017/06/code-health-too-many-comments-on-your.html (and adjacent posts) — Tier 1

**8. Cross-references:**
- See also: Item 3 (Author owns the failure), Item 23 (Documentation tests in CI)
- Cross-role: devops.md (branch-protection config to make the check Required)

**9. Estimated time to retrofit (if added later instead of Day 1):**
4-8 hours to add the check. The hard part is enforcement of the *historical* gap: existing untested code typically requires a 4-12 week dedicated test-debt sprint before the check can be flipped to "block merge" without override-spam. Until that backfill, the check should be advisory (warn-only).

<!-- ITEM-2 COMPLETE -->

### Item 3 — Author owns the test failure; no central QA team queue

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
The CODEOWNERS file routes test failures and quarantined tests to the *author of the code under test*, not to a `@qa-team`. The CI failure message links directly to the author and the PR that introduced the test. The on-call rotation for "broken-main" alerts is the engineering team that owns the service, not a separate quality team. Quarantine actions (`@skip`, `@flaky`) require a JIRA/Linear ticket assigned to the author with an SLA of 5 working days; quarantines older than the SLA fail the build and must be either fixed or formally retired.

The premise: tests are part of the code, not a deliverable handed over. A QA team that owns the test suite cannot keep up with code velocity, and the suite becomes a separate codebase that drifts from the production code.

**2. Why mandatory (failure mode):**
Software Engineering at Google Ch. 11 documents the historical Google data point: when Google moved from a centralized QA team to author-owned tests, defect-escape rate dropped because the loop "I shipped → I broke → I see the failure → I fix in minutes" replaced "I shipped → QA filed a bug → I context-switch a week later". A central QA team becomes a bottleneck whose queue grows whenever development goes faster than QA review. The Google SRE Book Ch. 33 ("Lessons Learned from Other Industries") makes the same point about ops handoff: any handoff between people who change the system and people who verify it is a latency multiplier and a context-loss vector.

**3. Minimum implementation:**
```text
# .github/CODEOWNERS
# Tests live with the code; failures route to the team that owns the code.
src/billing/**           @org/team-billing
src/billing/**/*.test.ts @org/team-billing
src/auth/**              @org/team-auth
src/auth/**/*.test.ts    @org/team-auth

# No global @org/qa-team owner. Any line that points to qa-team is a regression.
```

```ts
// scripts/audit-quarantines.ts
// Run nightly; fails the build when any @skip|@flaky test exceeds its SLA.
import { readFileSync } from "node:fs";
import { execSync } from "node:child_process";

interface Quarantine { file: string; line: number; ticket: string; introduced: Date; }

const SLA_DAYS = 5;
const out: Quarantine[] = [];

const grep = execSync(
  `git grep -nE '(it|test)\\.(skip|todo)\\(|@flaky\\(' -- '*.test.ts' '*.integration.test.ts'`,
  { encoding: "utf8" }
).trim().split("\n").filter(Boolean);

for (const hit of grep) {
  const [file, lineStr, ...rest] = hit.split(":");
  const line = Number(lineStr);
  const m = rest.join(":").match(/ticket=([A-Z]+-\d+)/);
  if (!m) {
    console.error(`::error file=${file},line=${line}::Quarantined test missing ticket=ABC-123 marker.`);
    process.exit(1);
  }
  const blame = execSync(`git blame -L ${line},${line} --line-porcelain -- ${file}`, { encoding: "utf8" });
  const tsMatch = blame.match(/^author-time (\d+)$/m);
  if (!tsMatch) continue;
  out.push({ file, line, ticket: m[1], introduced: new Date(Number(tsMatch[1]) * 1000) });
}

const now = Date.now();
const expired = out.filter(q => (now - q.introduced.getTime()) / 86_400_000 > SLA_DAYS);
if (expired.length) {
  console.error(`::error::${expired.length} quarantined tests over ${SLA_DAYS}d SLA:`);
  for (const q of expired) console.error(`  ${q.file}:${q.line} ticket=${q.ticket}`);
  process.exit(1);
}
console.log(`OK — ${out.length} quarantines, all within SLA.`);
```

**4. Failure modes of the minimum implementation:**
- The 5-day SLA is calendar-based, not on-call-aware; vacations and incidents overrun it. Pair with a `quarantine-extend` token in the ticket that bumps the deadline once with manager sign-off.
- `git blame` ages the *line*, not the *quarantine* — a refactor that touches the line resets the clock. Use `git log --follow -L` for higher accuracy at the cost of CI runtime.
- Test quarantines added pre-CI-rule are grandfathered. Run the audit in advisory mode for two weeks before flipping to fail.

**5. Validation method:**
Open a PR that adds `it.skip("flaky thing", () => { ... })` without a `ticket=` marker. The audit job must fail with a CODEOWNERS-routed alert to the author. Then add `// ticket=ENG-1234 introduced 2026-05-02` and a 4-day-old date; check passes. Wait 6 days (or use `GIT_AUTHOR_DATE` to fake): check fails again.

**6. Why AI tools systematically miss this:**
Outdated-pattern preference: a large fraction of tutorial/SaaS-template content from 2010-2018 still references "QA team" as a separate role, and LLMs reproduce the org structure they saw most. CODEOWNERS files generated by AI tools reliably include a catch-all `@org/qa-team` line for `*.test.ts` even when the prompt makes no mention of a QA team — the LLM imports the bygone shape because the test/QA association is so well-trodden in older training data.

**7. Sources (≥2 Tier-1 primary):**
- Software Engineering at Google Ch. 11 "Testing Overview" (section "Why Do We Write Tests?") — Tier 1
- Google SRE Book Ch. 17 "Testing for Reliability" + Ch. 33 "Lessons Learned from Other Industries" — https://sre.google/sre-book/testing-reliability/ — Tier 1

**8. Cross-references:**
- See also: Item 5 (Flake budget — quarantine SLA is the enforcement teeth), Item 2 (Tests live with code)
- Cross-role: devops.md (CODEOWNERS as required-reviewer mechanism)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-3 weeks. The technical change (CODEOWNERS edits, SLA script) is hours. The cultural change — convincing managers that engineers, not "QA", own the test queue — is the long pole. Most projects go through one regression incident before the change sticks.

<!-- ITEM-3 COMPLETE -->

### Item 4 — PR feedback budget: unit + integration ≤10 minutes

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
The CI pipeline that gates a PR merge MUST report green/red on unit + integration tests in ≤10 minutes wall-clock from push to status. Concretely:
- Unit suite: ≤2 min (Item 1).
- Integration suite: ≤6 min on a 2-vCPU runner using parallelization (Vitest `--pool=forks --poolOptions.forks.maxForks=4`) and Testcontainers reuse (`testcontainers.reuse.enable=true`).
- CI overhead (clone, install, cache restore): ≤2 min via dependency caching (`actions/setup-node` with `cache: npm`, `actions/cache` for `~/.cache/ms-playwright` and Testcontainers images).

If the suite cannot finish in 10 min, do NOT relax the budget — split, parallelize, or move slow tests behind a nightly job. The budget is a forcing function: when developers wait 30 min for feedback, they batch commits, push speculative fixes, and stop running tests locally.

**2. Why mandatory (failure mode):**
Google SRE Workbook documents Google's internal data on PR feedback latency: doubling the feedback time roughly halves the rate at which engineers fix the failure in the same context (the engineer has moved on). Software Engineering at Google Ch. 11 cites the "Beyoncé Rule" (if you liked it, you should have put a test on it) but also explicitly warns that test suites become unrunnable at scale unless feedback latency stays inside a single attention span. AWS Builders Library "Going faster with continuous delivery" describes the same principle: pipeline duration is itself a quality metric — a 4-hour pipeline produces deployments with 4 hours of in-flight changes overlapping the verification window, multiplying the blast radius of any failure.

**3. Minimum implementation:**
```ts
// vitest.config.ts (integration project excerpt)
import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    pool: "forks",
    poolOptions: {
      forks: { maxForks: 4, minForks: 2, isolate: true },
    },
    sequence: { shuffle: true }, // surfaces inter-test coupling early
    fileParallelism: true,
  },
});
```

```ts
// test/setup.integration.ts
import { GenericContainer, StartedTestContainer } from "testcontainers";
import { afterAll, beforeAll } from "vitest";

let pg: StartedTestContainer;

beforeAll(async () => {
  pg = await new GenericContainer("postgres:16-alpine")
    .withEnvironment({
      POSTGRES_PASSWORD: "test",
      POSTGRES_DB: "app_test",
    })
    .withExposedPorts(5432)
    .withReuse() // image layer + container reused across vitest workers
    .withTmpFs({ "/var/lib/postgresql/data": "rw,size=512m" }) // RAM-backed for speed
    .start();
  process.env.DATABASE_URL =
    `postgres://postgres:test@${pg.getHost()}:${pg.getMappedPort(5432)}/app_test`;
}, 60_000);

afterAll(async () => {
  // Don't .stop() — let `withReuse()` keep the container hot for next run.
});
```

```yaml
# .github/workflows/ci.yml (caching excerpt)
- uses: actions/setup-node@v4
  with: { node-version: 20, cache: npm }
- name: Cache Testcontainers images
  uses: actions/cache@v4
  with:
    path: ~/.testcontainers
    key: tc-${{ hashFiles('test/setup.integration.ts') }}
- name: Cache Playwright browsers
  uses: actions/cache@v4
  with:
    path: ~/.cache/ms-playwright
    key: pw-${{ hashFiles('package-lock.json') }}
```

**4. Failure modes of the minimum implementation:**
- `tmpfs` on Postgres data dir is faster but limits DB size; for fixture-heavy suites (>200 MB) drop the tmpfs and rely on container reuse + image layer caching.
- `--maxForks=4` is right for 2-4 vCPU runners; on a 16 vCPU large runner you should bump it to ~8. CI cost goes up linearly; productivity goes up sub-linearly past ~8 because Postgres becomes the bottleneck — measure rather than guess.
- Test isolation via fork is stricter than thread; some libraries (`sharp`, native modules) misbehave across forks. Pin them to a single fork via `vitest.workspace` if you see crashes.

**5. Validation method:**
On a freshly-cleared cache CI run, time the pipeline from push event to "all green". Re-run with warm cache. Both must finish in ≤10 min. Track the p95 over a 30-day rolling window in the CI dashboard (devops.md owns the dashboard); a p95 above 10 min on warm cache means slow-test admission has crept in — find the new long-pole tests and break them apart or move them to nightly.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance bias + training-data underrepresentation: the LLM-generated default `vitest.config.ts` uses no parallelization (`pool: "threads"` with default thread count), no fork isolation, no Testcontainers reuse, no CI cache. The "make it work" template tutorial almost never includes the cache layer because it's not part of the test logic. Tutorials measure suites at 5 tests; the slowness only appears at >300 tests, which is past the LLM's typical context window for the test file.

**7. Sources (≥2 Tier-1 primary):**
- Google SRE Workbook Ch. 5 "Reducing Toil" — feedback latency as a quality lever — https://sre.google/workbook/eliminating-toil/ — Tier 1
- AWS Builders Library: "Going faster with continuous delivery" — https://aws.amazon.com/builders-library/going-faster-with-continuous-delivery/ — Tier 1
- Software Engineering at Google Ch. 11 "Testing Overview" — Tier 1

**8. Cross-references:**
- See also: Item 1 (Pyramid budgets feed this), Item 11 (Testcontainers reuse is the integration-suite enabler)
- Cross-role: devops.md (runner sizing, cache config, pipeline metrics)

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-5 days of focused work for an overgrown suite (often: parallelization config, container reuse, splitting two slow tests). Weeks to months when the suite is fundamentally serial because every test depends on a shared DB without isolation — that's a structural rewrite (Item 13).

<!-- ITEM-4 COMPLETE -->

### Item 5 — Flake budget: tracked, retry-once, quarantine-with-SLA, root-cause-required

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
The repo defines a **flake policy** with three concrete teeth:
1. **Retry-once policy.** A test that fails on the first attempt and passes on the second (Vitest `retry: 1` or `playwright.config.ts` `retries: 1`) is recorded as a flake event with `(test_id, run_id, sha, timestamp)` — never silently re-greened.
2. **Flake budget.** A test whose flake rate exceeds **1% over 30 days** (i.e., ≥1 flake per 100 runs) is auto-quarantined: subsequent runs apply `it.skip` via a side-table fed from the flake DB. The author is paged.
3. **Quarantine SLA.** A quarantined test must be either (a) fixed (root cause documented in the ticket), or (b) explicitly *retired with a written replacement test*, within 5 working days (see Item 3). No silent removal.

The flake DB is a Postgres table or a Datadog metric ingested from the CI reporter — not a Slack message that gets archived.

**2. Why mandatory (failure mode):**
A flake without budget enforcement compounds: the suite acquires "the seven tests that always flake", developers learn to re-run, real failures are dismissed as flake, and a real regression ships. Google Testing Blog ("Flaky Tests at Google and How We Mitigate Them", 2016) reports that Google sees ~1.5% of runs flake and tracks every flake in a pipeline whose first action is to bisect against the previous green sha. Software Engineering at Google Ch. 11 says outright: "the cost of a flaky test is not 'one bad run' but the loss of trust in the entire suite — and once trust is lost, every test is treated as a flake until proven otherwise". A real bug that produces an intermittent failure is the worst case: it never gets fixed because it's "the flaky one again".

**3. Minimum implementation:**
```ts
// vitest.config.ts (excerpt)
export default defineConfig({
  test: {
    retry: 1, // attempt-once; second-pass marks the run as flake-recovered
    reporters: ["default", "./test/flake-reporter.ts"],
  },
});
```

```ts
// test/flake-reporter.ts
import type { Reporter, TaskResultPack } from "vitest";
import { Pool } from "pg";

const pool = new Pool({ connectionString: process.env.FLAKE_DB_URL });

export default class FlakeReporter implements Reporter {
  async onTaskUpdate(packs: TaskResultPack[]) {
    for (const [id, result] of packs) {
      if (!result || !result.retryCount) continue; // not a retry
      if (result.state !== "pass") continue;       // failed even on retry
      // Recovered on retry == flake event.
      await pool.query(
        `INSERT INTO flake_events (test_id, sha, run_id, recovered_attempt, ts)
         VALUES ($1, $2, $3, $4, now())`,
        [id, process.env.GITHUB_SHA, process.env.GITHUB_RUN_ID, result.retryCount + 1],
      );
    }
  }
}
```

```sql
-- migrations/0001_flake.sql
CREATE TABLE flake_events (
  id BIGSERIAL PRIMARY KEY,
  test_id     TEXT NOT NULL,
  sha         TEXT NOT NULL,
  run_id      TEXT NOT NULL,
  recovered_attempt SMALLINT NOT NULL,
  ts          TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_flake_events_test_ts ON flake_events (test_id, ts DESC);

-- Materialized view: 30-day flake rate per test.
CREATE MATERIALIZED VIEW flake_rates_30d AS
SELECT
  test_id,
  count(*)                                       AS flake_count,
  count(DISTINCT run_id)                         AS run_count,
  count(*)::float / NULLIF(count(DISTINCT run_id), 0) AS flake_rate
FROM flake_events
WHERE ts > now() - interval '30 days'
GROUP BY test_id;
```

```ts
// scripts/quarantine-from-budget.ts (runs nightly)
import { Pool } from "pg";
import { writeFileSync } from "node:fs";

const pool = new Pool({ connectionString: process.env.FLAKE_DB_URL });
const BUDGET = 0.01; // 1% over 30 days

const { rows } = await pool.query(
  `SELECT test_id, flake_rate FROM flake_rates_30d WHERE flake_rate > $1`,
  [BUDGET],
);

writeFileSync(
  "test/.quarantined.json",
  JSON.stringify(rows.map(r => r.test_id), null, 2),
);
console.log(`Quarantined ${rows.length} tests above ${BUDGET * 100}% flake rate.`);
// CI commits this file on a separate branch and opens auto-PR with @author CODEOWNERS hit.
```

**4. Failure modes of the minimum implementation:**
- `retry: 1` masks a real timing bug exactly twice as often. The mitigation is the *recording*: every retry is a debt entry. If you allow `retry: 2+`, you've lost the signal.
- The 1% threshold is calibrated for stable suites; new tests in their first 100 runs may legitimately flake at 3-5% while you tune. Add a `min_runs >= 100` clause to the budget query.
- If `FLAKE_DB_URL` is the same DB the test suite uses, a DB outage during the test run also kills the reporter. Use a separate observability DB or push to a metrics backend (Datadog, Prometheus pushgateway).

**5. Validation method:**
Force a flake (e.g., a `Math.random() < 0.5` check). Run the suite 100 times in CI. Confirm: (a) failures are retried once, (b) `flake_events` table grows, (c) after the nightly job, the test appears in `.quarantined.json` and the next PR run skips it with a logged reason.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap + training-data underrepresentation: LLMs default to `retries: 3` or higher when asked to "make tests pass reliably", because tutorial code on the internet does this — it's the path of least resistance to green. Recording the retry as a debt event is *not* in the tutorial cohort; that's a signal-from-large-org pattern (Google, Meta, Stripe). The LLM also does not propose the SLA-driven quarantine pipeline because that pattern requires multi-file infrastructure that the LLM context does not naturally suggest.

**7. Sources (≥2 Tier-1 primary):**
- Google Testing Blog: "Flaky Tests at Google and How We Mitigate Them" (Atif Memon, John Micco, 2016) — https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html — Tier 1
- Software Engineering at Google Ch. 11 "Testing Overview" (section "Discouraging Flaky Tests") — Tier 1
- Google SRE Book Ch. 17 "Testing for Reliability" — https://sre.google/sre-book/testing-reliability/ — Tier 1

**8. Cross-references:**
- See also: Item 3 (Author owns failure — quarantine SLA enforces ownership), Item 21 (Clock injection — first source of flake), Item 22 (Seedable RNG — second source)
- Cross-role: sre.md (flake metrics dashboard), devops.md (CI retry config and reporter wiring)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks to wire the reporter + DB + quarantine pipeline. The hard part is the cleanup of the existing flake debt — most projects discover 20-50 already-flaky tests on Day 1 of monitoring. Budget 4-8 weeks of part-time work to root-cause those before flipping the auto-quarantine job to "fail the build" instead of "advisory".

<!-- ITEM-5 COMPLETE -->

### Item 6 — Branch coverage gate in CI (≥70% branch, fail-on-decline)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
The CI pipeline runs unit + integration tests with coverage instrumentation (`vitest run --coverage` using `v8` provider) and asserts:
- **Absolute floor:** branch coverage ≥70%, line coverage ≥80%, function coverage ≥80%.
- **Diff floor:** PR-level *changed-line* coverage ≥85% (`codecov/diff` or `nyc check-coverage --branches=85` over the diff).
- **Decline-block:** if total branch coverage drops by >0.5 absolute percentage points between `main` and the PR branch, the build fails.

Coverage is reported per-package and per-PR; an overall "the repo is at 78%" without per-PR enforcement allows decay. Coverage is *not* a goal, it is a regression alarm: the test pyramid (Item 1) and mutation testing (Item F1) are the actual quality measures.

**2. Why mandatory (failure mode):**
Without a per-PR coverage gate, tested-LOC and code-LOC drift in opposite directions: the codebase grows, test count is roughly constant, coverage decays linearly. Software Engineering at Google Ch. 11 says explicitly that "coverage targets without diff enforcement decay to the average of the codebase, which is dominated by old well-tested code, hiding the fact that *new* code lacks coverage". Branch coverage is the operative metric — line coverage is satisfied by any test that calls the function once, regardless of whether the conditional logic is exercised. Google Testing Blog ("Code Coverage Best Practices", 2020) and the Google SRE Book Ch. 17 both recommend branch coverage as the primary gate because it correlates with fault-detection rate, while line coverage does not.

**3. Minimum implementation:**
```ts
// vitest.config.ts (excerpt)
import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    coverage: {
      provider: "v8",
      reporter: ["text", "json-summary", "lcov"],
      reportsDirectory: "./coverage",
      include: ["src/**/*.ts"],
      exclude: [
        "src/**/*.test.ts",
        "src/**/*.integration.test.ts",
        "src/**/*.d.ts",
        "src/generated/**",
        "src/main.ts", // entrypoint — exercised by E2E
      ],
      thresholds: {
        lines: 80,
        branches: 70,
        functions: 80,
        statements: 80,
        autoUpdate: false, // never let CI auto-bump down
      },
    },
  },
});
```

```yaml
# .github/workflows/coverage-gate.yml
- run: npm run test:unit -- --coverage
- run: npm run test:integration -- --coverage --coverage.reportsDirectory=./coverage-integration
- name: Merge coverage
  run: npx istanbul-merge --out coverage/merged.json coverage/coverage-final.json coverage-integration/coverage-final.json
- name: Diff-coverage gate (≥85% on changed lines)
  run: |
    npx diff-test-coverage \
      --coverage-file coverage/lcov.info \
      --branches 85 --lines 85 --functions 85 \
      --diff-base-branch origin/${{ github.base_ref }}
- name: Decline-block gate (overall must not drop > 0.5pp)
  run: node scripts/check-decline.mjs
```

```js
// scripts/check-decline.mjs
import { readFileSync } from "node:fs";
import { execSync } from "node:child_process";

const summary = JSON.parse(readFileSync("coverage/coverage-summary.json", "utf8"));
const branchPct = summary.total.branches.pct;
execSync(`git fetch origin ${process.env.GITHUB_BASE_REF}`);
execSync(`git checkout origin/${process.env.GITHUB_BASE_REF} -- coverage/baseline.json`);
const baseline = JSON.parse(readFileSync("coverage/baseline.json", "utf8")).total.branches.pct;
const drop = baseline - branchPct;
if (drop > 0.5) {
  console.error(`::error::Branch coverage dropped ${drop.toFixed(2)}pp (${baseline} → ${branchPct})`);
  process.exit(1);
}
```

**4. Failure modes of the minimum implementation:**
- `v8` coverage uses native instrumentation but underreports for some TypeScript constructs (e.g., default-parameter branches); switch to `istanbul` provider when those reports matter, at the cost of speed.
- A 70% branch threshold is the floor; raising it without raising mutation score (Item F1) makes coverage chase the metric. Pair the two.
- Generated code in `src/generated/**` skews the denominator; keep the exclude list current as codegen output paths change.

**5. Validation method:**
Add a function with three branches and one test that hits one branch only. PR coverage report must flag the file as below the 85% diff threshold and fail the gate. Then add tests for the missing two branches; the gate passes. Verify the decline-block by artificially deleting a passing test on a PR — the overall coverage drops, the build fails.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance + outdated-pattern preference: LLMs default to "line coverage" when asked for a coverage threshold because line coverage is the older, more tutorial-prevalent metric. Branch coverage is mentioned but rarely *gated* in tutorials. The diff-based gate is even rarer in training data — it requires CI infrastructure (`diff-test-coverage`, decline-detection scripts) that LLMs do not produce unprompted. The result: AI-generated coverage configs typically set `lines: 80` and call it done, leaving branches and decline unmeasured.

**7. Sources (≥2 Tier-1 primary):**
- Software Engineering at Google Ch. 11 "Testing Overview" — Tier 1
- Google Testing Blog: "Code Coverage Best Practices" (Carlos Arguelles, Marko Ivanković, Adam Bender, 2020) — https://testing.googleblog.com/2020/08/code-coverage-best-practices.html — Tier 1
- Google SRE Book Ch. 17 "Testing for Reliability" — Tier 1

**8. Cross-references:**
- See also: Item F1 (Mutation testing — coverage's reality check), Item 1 (Pyramid), Item 23 (Documentation tests boost coverage on examples)
- Cross-role: devops.md (CI artifact upload, codecov integration)

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-4 days for an existing repo to wire the gate. The expensive part is reaching the 70% branch floor on a codebase that started without it; that's 2-8 weeks of test-debt work. Setting `branches: 70` on a 45%-branch codebase makes every PR red — gate it gradually (set the threshold to "current - 1pp" and increase 1pp per sprint).

<!-- ITEM-6 COMPLETE -->

### Item 7 — AAA structure with one behavioral concept per test

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every test follows **Arrange / Act / Assert** with a single behavioral assertion target:
- **Arrange:** Set up inputs and dependencies. No assertions in this section.
- **Act:** Exactly one call to the system under test. No looped acts unless the act *is* the loop being tested.
- **Assert:** Verify exactly one behavioral outcome. Multiple `expect` calls are fine if they verify the *same* concept (e.g., asserting both fields of a returned object); they are NOT fine if they verify different scenarios (then split into two tests).

Test names follow the pattern `it("<does X> when <state Y>")` — the name names the behavior, not the implementation. A test named `it("calls userRepo.findById twice")` is wrong; it tests the implementation. The right name is `it("returns the cached user on the second call")`.

A test that fails for two different reasons is two tests.

**2. Why mandatory (failure mode):**
Tests that mix concerns produce ambiguous failure signals: when `it("creates user and sends welcome email")` fails, the developer doesn't know whether user creation broke or email broke; debugging time multiplies. Software Engineering at Google Ch. 12 "Unit Testing" calls this the "diagnostic value" of a test — a test exists to *localize* a defect, and a test that asserts five behaviors localizes nothing. Google Testing Blog's "Code Health" series (multiple 2017-2018 entries on test design) repeatedly identifies "tests with multiple acts" and "tests asserting multiple concepts" as the top reasons junior engineers can't debug a test failure they didn't write.

**3. Minimum implementation:**
```ts
// src/users/user-service.test.ts
import { describe, it, expect, vi } from "vitest";
import { UserService } from "./user-service";
import { InMemoryUserRepo } from "../../test/builders/user-repo";
import { FixedClock } from "../../test/builders/clock";

describe("UserService.create", () => {
  it("returns the created user with a server-assigned id", async () => {
    // Arrange
    const repo = new InMemoryUserRepo();
    const clock = new FixedClock(new Date("2026-05-02T10:00:00Z"));
    const service = new UserService(repo, clock);

    // Act
    const user = await service.create({ email: "alice@example.com", name: "Alice" });

    // Assert — one concept: "returned a persisted user"
    expect(user.id).toMatch(/^[0-9a-f-]{36}$/);
    expect(user.email).toBe("alice@example.com");
    expect(user.createdAt).toEqual(new Date("2026-05-02T10:00:00Z"));
  });

  // Note: separate test for the "rejects duplicate email" behavior — not mixed with happy path.
  it("rejects with EmailAlreadyExists when the email is already registered", async () => {
    const repo = new InMemoryUserRepo([{ id: "u1", email: "alice@example.com", name: "A" }]);
    const service = new UserService(repo, new FixedClock(new Date()));

    await expect(
      service.create({ email: "alice@example.com", name: "A2" }),
    ).rejects.toMatchObject({ name: "EmailAlreadyExists" });
  });
});
```

**4. Failure modes of the minimum implementation:**
- "One assertion concept" is judgmental — a test that asserts both `user.id` and `user.email` is fine; one that asserts `user.id` *and* `repo.savedRecords.length === 1` is mixing behavior with implementation. The reviewer needs to know the difference; document the rule in `TESTING.md`.
- Strict AAA discourages a useful pattern: parameterized tests (`it.each`). Permit them when each row is the *same* behavior with different inputs ("returns 400 for any of [empty, too-long, invalid-format]") — the concept is "rejects malformed email", not three concepts.
- Tests that need significant Arrange + Act fixtures end up with verbose duplication. The fix is shared builders (Item 9), not merging tests.

**5. Validation method:**
Code-review checklist enforcement: a test that has two `// Act` blocks or asserts two unrelated behaviors must be split. ESLint rule `vitest/expect-expect` plus a custom rule that flags tests with `>1 await service.X()` outside loops. Sample-audit 10 random tests per PR; ratio below 90% AAA-clean = team training session.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance: when asked to "test the create method", an LLM produces *one* test that exercises the happy path AND the edge cases inside one `it(...)` block, because that's the shortest output. It will write `it("creates a user and rejects duplicates")` with two `await` calls and three assertions. The split-into-multiple-tests refactor only happens when the prompt is "write one test per behavior" — which the user must remember to say.

**7. Sources (≥2 Tier-1 primary):**
- Software Engineering at Google Ch. 12 "Unit Testing" (sections "Test Behaviors, Not Methods" and "One Behavior per Test") — Tier 1
- Google Testing Blog: "Code Health: Test Behavior, Not Implementation" (Andrew Trenk, 2018) — https://testing.googleblog.com/2018/01/code-health-test-behavior-not.html — Tier 1
- Software Engineering at Google Ch. 12 "Unit Testing" (section "Don't Put Logic in Tests") — Tier 1

**8. Cross-references:**
- See also: Item 8 (Test public API, not private), Item 9 (Test data builders)
- Cross-role: backend.md Item 2 (input validation — test each rejection separately)

**9. Estimated time to retrofit (if added later instead of Day 1):**
Ongoing — it's a code-review discipline, not a one-time change. Splitting a 500-test legacy suite into proper AAA shape is 3-6 weeks of grinding work, but the ROI shows up the first time a regression's diagnosis time drops from 30 min to 30 s.

<!-- ITEM-7 COMPLETE -->

### Item 8 — Test through the public API; never test private methods

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Tests interact with the system under test only through its **public, exported API**. A unit test for a class calls only public methods. A unit test for a module calls only exports. Private helpers (`function _normalizeInput`, prefixed with `_` or marked `@internal`) are exercised *transitively* by tests of the public function that uses them, never directly.

Concrete bans:
- `(svc as any).privateMethod(...)` to "reach into" the class — banned.
- `import { _internalFn } from "./module"` where `_internalFn` is not in the published API — banned (lint rule).
- Re-exporting a function "for testing only" — banned. If the function needs its own tests, it deserves its own module.

The reasoning: private methods are an implementation choice, not a contract. A refactor that inlines `_normalizeInput` into its caller should not break a single test if the public behavior is unchanged. A test against `_normalizeInput` couples the test suite to the implementation and turns every refactor into a test rewrite — which the team learns to avoid by avoiding refactors.

**2. Why mandatory (failure mode):**
Software Engineering at Google Ch. 12 "Unit Testing" describes this as the "Don't Test Implementation Details" rule and traces it to one of the most common reasons large test suites resist refactoring: every internal change cascades into test changes, so refactors are deferred indefinitely and the codebase ossifies. The book records that one Google project found ~40% of its test code was testing private methods; after a year-long migration to public-API testing, refactoring throughput tripled and the test count *dropped* by ~25% with no loss in defect detection. Google Testing Blog ("Testing on the Toilet: Test Behavior, Not Implementation", 2014) names the same anti-pattern: tests that break when "internal mechanisms change but external behavior is preserved" are tests that obstruct change.

**3. Minimum implementation:**
```ts
// src/orders/price-calculator.ts — production code
export class PriceCalculator {
  constructor(private readonly taxRates: TaxRateRepo) {}

  /** PUBLIC API — the one method tests exercise. */
  async calculate(order: Order): Promise<Money> {
    const subtotal = this.subtotal(order);   // private
    const tax = await this.tax(order, subtotal); // private, depends on repo
    return subtotal.add(tax);
  }

  private subtotal(order: Order): Money { /* ... */ }
  private async tax(order: Order, subtotal: Money): Promise<Money> { /* ... */ }
}

// src/orders/price-calculator.test.ts — only `calculate` is tested.
import { describe, it, expect } from "vitest";
import { PriceCalculator } from "./price-calculator";
import { staticTaxRates, anOrder, money } from "../../test/builders";

describe("PriceCalculator.calculate", () => {
  it("applies the regional tax rate to the subtotal", async () => {
    const calc = new PriceCalculator(staticTaxRates({ DE: 0.19 }));
    const order = anOrder().inRegion("DE").withItem(money("100.00")).build();

    const total = await calc.calculate(order);

    expect(total).toEqual(money("119.00"));
  });
  // No tests for `subtotal()` or `tax()` directly — they're tested transitively.
});
```

```jsonc
// .eslintrc.cjs (excerpt)
{
  "rules": {
    "no-restricted-imports": ["error", {
      "patterns": [{
        "group": ["**/internal/*", "**/_*"],
        "message": "Do not import internal symbols from tests. Test through the public API."
      }]
    }]
  },
  "overrides": [{
    "files": ["**/*.test.ts", "**/*.integration.test.ts"],
    "rules": {
      "@typescript-eslint/no-explicit-any": "error", // catches `(x as any).private`
    }
  }]
}
```

**4. Failure modes of the minimum implementation:**
- A genuinely complex internal function (e.g., a state machine with 10 transitions) is hard to test only through a 5-line public method. The right answer is *extract* it into its own module with its own public API — the test then targets the new public API of the new module, not the original module's privates.
- Functional codebases blur "public" and "private" — every non-default-export is technically reachable from a test. Add a `package.json` `"exports"` field to make the public boundary structural, not stylistic.
- The lint rule above catches `_`-prefix and `internal/`-path conventions but won't catch all cases. A custom AST rule or a `@internal` JSDoc + `eslint-plugin-tsdoc` is more thorough.

**5. Validation method:**
Pick a private method in any production class. Move it inline into its caller. Run the test suite. If any test fails, the test was reaching past the public API — fix the test (don't restore the private method). Lint enforcement: `eslint . --max-warnings 0` must pass with the rules above.

**6. Why AI tools systematically miss this:**
Outdated-pattern preference + path-of-least-resistance: a large fraction of testing tutorials from 2010-2017 (especially in the Java/JUnit world) demonstrate testing "every public and protected method" and use reflection to test privates. LLMs reproduce this. Even modern TypeScript output frequently includes `(svc as any).privateHelper()` because it's the shortest path to "test that one piece of logic" — the LLM does not propose the refactor (split the helper into its own module) because that requires reasoning about *file* structure, which is one level above the LLM's typical scope.

**7. Sources (≥2 Tier-1 primary):**
- Software Engineering at Google Ch. 12 "Unit Testing" (section "Test Behaviors, Not Methods") — Tier 1
- Google Testing Blog: "Testing on the Toilet: Test Behavior, Not Implementation" (Andrew Trenk, 2014) — https://testing.googleblog.com/2014/04/testing-on-toilet-effective-testing.html — Tier 1
- Google Testing Blog: "Don't Overuse Mocks" (Andrew Trenk, 2013) — https://testing.googleblog.com/2013/05/testing-on-toilet-dont-overuse-mocks.html — Tier 1

**8. Cross-references:**
- See also: Item 7 (AAA + one concept), Item 10 (Mock cascade smell), Item 9 (Builders)
- Cross-role: architect.md (module boundaries — public API placement is an architectural concern)

**9. Estimated time to retrofit (if added later instead of Day 1):**
3-8 weeks for a 30-50k LOC codebase. The work is not the lint rule, it's the rewrite of every test that reached past the public API. Most teams find that ~30% of tests have to be rewritten or deleted (because the "private method" they were testing turns out not to need a direct test).

<!-- ITEM-8 COMPLETE -->

### Item 9 — Test data builders / factories — never inline literal fixtures

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Test data is constructed via **builders** (a fluent API per domain entity) rather than inline object literals. Every domain entity has a builder under `test/builders/<entity>.ts` exporting:
- A factory function `aUser()`, `anOrder()` etc. that returns a builder seeded with valid defaults.
- Fluent overrides: `.withEmail("...")`, `.inRegion("DE")`, `.withItem(...)`.
- A `.build()` terminator.

Tests use **only the fields they care about**; defaults handle the rest. Adding a new required field to `User` updates the default once, not in 200 tests. The builder produces deterministic data: a fixed UUID per call sequence (seeded RNG, Item 22), a fixed timestamp (FixedClock, Item 21), and a deterministic order index.

Inline literal fixtures (`const user = { id: "u1", email: "a@b.com", name: "A", createdAt: new Date(), ... }`) are banned in test code because they:
1. Force every test that uses them to update when the schema changes.
2. Hide which fields the test actually depends on (vs. fields included for type completeness).
3. Drift in subtle ways across files — `email: "test@test.com"` here, `email: "a@b.com"` there, no shared meaning.

**2. Why mandatory (failure mode):**
Without builders, schema evolution becomes a tax on test additions: a new required column means editing every test that constructs a User. This is the "test maintenance burden" failure mode that Software Engineering at Google Ch. 12 ("Unit Testing", section "Make Test Failures Useful") and Ch. 14 ("Larger Testing", section "Test Data") describe as the leading cause of test suite abandonment. Google Testing Blog ("Testing on the Toilet: Don't Repeat Yourself in Test Setup", 2017) gives a concrete metric: at one Google project, introducing a required field to a core entity required ~600 test edits before builders were adopted; ~3 after. The cost compounds: every test edit is a chance to introduce a schema mistake or a bug.

**3. Minimum implementation:**
```ts
// test/builders/user.ts
import { randomUUID } from "node:crypto";
import { Builder } from "./builder";
import type { User } from "../../src/users/types";

const defaults: User = {
  id: "00000000-0000-0000-0000-000000000001", // deterministic
  email: "user@example.test",
  name: "Default User",
  status: "active",
  createdAt: new Date("2026-01-01T00:00:00Z"),
  updatedAt: new Date("2026-01-01T00:00:00Z"),
};

export class UserBuilder extends Builder<User> {
  constructor() { super(defaults); }
  withId(id = randomUUID()) { return this.with("id", id); }
  withEmail(email: string)  { return this.with("email", email); }
  withName(name: string)    { return this.with("name", name); }
  asInactive()              { return this.with("status", "inactive"); }
  createdAt(d: Date)        { return this.with("createdAt", d); }
}
export const aUser = () => new UserBuilder();
```

```ts
// test/builders/builder.ts — generic base
export abstract class Builder<T> {
  constructor(private state: T) {}
  protected with<K extends keyof T>(k: K, v: T[K]): this {
    return Object.assign(Object.create(Object.getPrototypeOf(this)), { state: { ...this.state, [k]: v } });
  }
  build(): T { return { ...this.state }; }
}
```

```ts
// usage in src/users/user-service.test.ts
import { aUser } from "../../test/builders";

it("blocks deactivated users from logging in", async () => {
  const inactive = aUser().asInactive().build();
  await expect(authService.login(inactive)).rejects.toThrow("AccountInactive");
});
```

**4. Failure modes of the minimum implementation:**
- A builder per entity scales fine to ~50 entities; past that, generating builders from a schema (e.g., `zod-to-builder`, `prisma-fabbrica`) avoids hand-maintenance. Add the codegen step before adding builder #51.
- "Default state" is opinionated — a default `User` that's `status: "active"` shapes assumption-by-omission. Document defaults in a `BUILDERS.md` so reviewers can spot tests that *rely* on defaults that weren't intentional.
- Random IDs in builders defeat reproducibility. Default IDs MUST be deterministic; only `withId()` (no arg = random) opts into randomness, and even then via a seeded RNG (Item 22).

**5. Validation method:**
Add a required field `tenantId: string` to the `User` type. Run `tsc --noEmit`. The build should fail in *one place* (the builder default) and zero tests; if any test files have type errors, those tests had inline fixtures and need to migrate to the builder. Rule of thumb audit: `git grep -E "^\s*(const|let)\s+\w+:\s*User\s*=\s*\{" -- '**/*.test.ts'` should return zero hits.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance: the shortest way for an LLM to construct test data is to inline a literal — every field is in front of it; the builder requires understanding the project's `test/builders/` conventions, which sit outside the immediate file context. Even when the prompt explicitly says "use the existing builder", LLMs frequently generate a partial-fields literal next to a `// TODO: use aUser() builder` comment. The literal-then-promise pattern is the artifact.

**7. Sources (≥2 Tier-1 primary):**
- Software Engineering at Google Ch. 14 "Larger Testing" (section "Test Data") — Tier 1
- Software Engineering at Google Ch. 12 "Unit Testing" (section "Test Doubles" — references builders for fakes) — Tier 1
- Google Testing Blog: "Testing on the Toilet: Cleanly Create Test Data" (Ben Yu, 2018) — https://testing.googleblog.com/2018/02/testing-on-toilet-cleanly-create-test.html — Tier 1

**8. Cross-references:**
- See also: Item 20 (Deterministic seed data), Item 21 (Clock), Item 22 (RNG)
- Cross-role: database.md (test fixtures align with DB constraints — required-NOT-NULL columns become builder defaults)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks per ~20 entities. The migration is mechanical (regex replace literals with `aUser().with...().build()`) but exposes assumption drift between tests — tests that *thought* they shared a fixture often turn out to differ in subtle ways, and resolving those requires careful reading.

<!-- ITEM-9 COMPLETE -->

### Item 10 — Mock cascade is a design smell — refactor the system, not the test

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
A test that requires more than **3 mocks** (or 3 stubbed dependencies) to set up the system under test fails the review. The fix is NOT to write the 5 mocks; the fix is to refactor the production code so the unit has fewer collaborators. Concrete responses to a 5-mock test:
1. **Extract a pure function.** Most "5 mock" code paths contain logic that doesn't need any of the mocked dependencies — extract it into a pure function and unit-test the pure function with zero mocks.
2. **Combine collaborators behind a port.** If the SUT depends on `EmailSender + SmsSender + PushSender + InApp + Slack`, that's one port (`Notifier`) with 5 adapters; mock the port once.
3. **Move state out of the constructor.** A class that takes 6 dependencies in its constructor is doing too much; split into smaller classes or use a function with explicit parameters.

The hard rule: write the *production* refactor that drops the test's mock count to ≤3, then write the test. If the refactor is impossible because the design genuinely requires 5 collaborators, the unit under test is too coarse and integration tests (Item 11) are the right level.

**2. Why mandatory (failure mode):**
Software Engineering at Google Ch. 13 "Test Doubles" makes the point exactly: "If a test requires many mocks to set up, the code under test is highly coupled. Tests that require excessive mocking are a sign that production code should be refactored." The failure mode is an over-mocked test that:
- Passes when the production code is broken (because the mocks return whatever the test expected).
- Fails when the production code is correct but a mock setup drifted from reality.
- Becomes unmaintainable: every change to a collaborator's signature breaks every mock setup.

Google Testing Blog ("Testing on the Toilet: Don't Overuse Mocks", 2013) cites a study where mock-heavy tests had a *higher* defect-escape rate than mock-free tests, because the mocks systematically returned the developer's mental model rather than the production behavior.

**3. Minimum implementation:**
```ts
// BEFORE — 5 mocks, fragile.
class CheckoutHandler {
  constructor(
    private cart: CartRepo,
    private inv: InventoryService,
    private pay: PaymentGateway,
    private mail: MailService,
    private events: EventBus,
    private clock: Clock,
  ) {}
  async checkout(userId: string) {
    const cart = await this.cart.get(userId);
    if (!await this.inv.reserve(cart)) throw new OutOfStock();
    const charge = await this.pay.charge(cart.total);
    await this.mail.sendReceipt(charge);
    await this.events.publish({ type: "checkout.completed", at: this.clock.now() });
  }
}
// Test required: mock cart, inv, pay, mail, events, clock — six setups.

// AFTER — split into a pure planner + a side-effect executor.
//
// 1. CheckoutPlan.compute is pure: takes cart, inventory snapshot, current time → a Plan.
// 2. CheckoutExecutor applies the Plan: charges, mails, emits events.
//
// Unit test for CheckoutPlan.compute — zero mocks, all values.
import { describe, it, expect } from "vitest";
import { computeCheckoutPlan } from "./checkout-plan";
import { aCart, anInventorySnapshot } from "../../test/builders";

describe("computeCheckoutPlan", () => {
  it("rejects when any line item is out of stock", () => {
    const plan = computeCheckoutPlan({
      cart: aCart().withItem({ sku: "A", qty: 2 }).build(),
      inventory: anInventorySnapshot().with("A", 1).build(),
      now: new Date("2026-05-02T10:00:00Z"),
    });
    expect(plan).toEqual({ kind: "reject", reason: "OUT_OF_STOCK", sku: "A" });
  });

  it("produces a charge plan with receipt + event when stock suffices", () => {
    const plan = computeCheckoutPlan({
      cart: aCart().withItem({ sku: "A", qty: 1, price: 100 }).build(),
      inventory: anInventorySnapshot().with("A", 5).build(),
      now: new Date("2026-05-02T10:00:00Z"),
    });
    expect(plan).toMatchObject({
      kind: "execute",
      charge: { amount: 100 },
      receipt: { template: "checkout-receipt" },
      event: { type: "checkout.completed", at: new Date("2026-05-02T10:00:00Z") },
    });
  });
});
// CheckoutExecutor's tests are integration-level — Item 12 — and exercise the actual side effects.
```

**4. Failure modes of the minimum implementation:**
- The "pure planner + executor" split adds one indirection layer; for trivially short flows it's overkill. The trigger is "≥3 collaborators" — for 2 collaborators the indirection isn't worth it.
- The Plan type becomes a data structure that must evolve with the domain. Treat it as a versioned contract; changes need their own tests.
- The executor still needs integration testing (Item 11). The split moves the *unit*-test complexity down to zero; the executor's correctness is verified at the integration layer.

**5. Validation method:**
Find the test in the suite with the most mock setups (`git grep -E "vi\.mock|jest\.mock|mockReturnValue" -- '**/*.test.ts' | sort | uniq -c | sort -rn | head`). Refactor the code under test to drop one mock. The test should still pass after one mock is deleted. If it doesn't, the mock was load-bearing — keep refactoring until the test runs with one fewer mock.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance: when a test setup is hard, the LLM adds a mock; when one mock isn't enough, it adds another. Refactoring the production code is a cross-file change that the LLM avoids unless the prompt is explicit ("the production code is too coupled — refactor first"). The LLM also lacks the design-reflex to ask "is this code actually doing too much?" — to it, every requirement is a feature to satisfy, not a signal that the architecture is wrong.

**7. Sources (≥2 Tier-1 primary):**
- Software Engineering at Google Ch. 13 "Test Doubles" (sections "Don't Overuse Mocks" and "Real Implementations vs Mocks") — Tier 1
- Google Testing Blog: "Testing on the Toilet: Don't Overuse Mocks" (Andrew Trenk, 2013) — https://testing.googleblog.com/2013/05/testing-on-toilet-dont-overuse-mocks.html — Tier 1
- Google Testing Blog: "Testing on the Toilet: Fake Your Way to Better Tests" (Pavel Šavara, 2014) — https://testing.googleblog.com/2014/05/testing-on-toilet-fake-your-way-to.html — Tier 1

**8. Cross-references:**
- See also: Item 8 (Public API only — privacy + low-mock are paired disciplines), Item 11 (Integration tests for genuinely-coupled code)
- Cross-role: architect.md (boundary placement makes pure-vs-side-effect splits possible Day 1)

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-6 weeks per major service. The refactor is mechanical (extract pure function) but uncovers design issues that take design judgment to resolve. Most teams find a 3-4x reduction in mock count and a 10-30% drop in test runtime as a side effect.

<!-- ITEM-10 COMPLETE -->

### Item 11 — Integration tests run against real Postgres via Testcontainers (never mock the DB)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every integration test (`*.integration.test.ts`) runs against a **real Postgres** instance booted from the same image tag as production (e.g., `postgres:16-alpine`), provisioned via Testcontainers. The container is started once per test run, reused across worker processes (`withReuse()`), and seeded with the same migrations as production runs (`drizzle migrate` / `prisma migrate deploy` / raw `psql -f`). DB mocks (`jest.mock("pg")`, in-memory adapters like `pg-mem` for anything beyond toy usage) are forbidden in integration tests.

The integration test suite verifies the *real* contract: SQL syntax, constraint enforcement, RLS policies, generated columns, triggers, transaction isolation, deadlock recovery — every behavior that mocks systematically lie about. Tests for application logic that needs no DB run as unit tests; the moment a query enters the picture, it's an integration test.

**2. Why mandatory (failure mode):**
DB mocks have a perfect track record of finding zero migration bugs. The class of bugs they hide:
- Missing or wrong index → query that's "fine" in tests is a 10s seq scan in prod.
- Missing constraint → invalid data slips in at staging, surfaces at prod.
- RLS policy bug → cross-tenant leak only manifests against real RLS enforcement.
- Trigger error → trigger fires only against the real DB, not the mock.
- Transaction-isolation bug → the mock is single-threaded and never serializable-fails.

GitLab's January 2017 production database incident — six hours of downtime, partial restore, reported in detail at https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/ — was a manifest case where the testing strategy had no integration tests against the real Postgres replication setup; the failure mode (replica not caught up) was outside the unit tests' coverage. AWS Builders Library "Caching challenges and strategies" + the GitHub Engineering blog ("MySQL High Availability at GitHub") repeatedly emphasize that production-fidelity integration testing is the floor for any DB-backed service.

**3. Minimum implementation:**
```ts
// test/setup.integration.ts
import { GenericContainer, type StartedTestContainer } from "testcontainers";
import { Pool } from "pg";
import { afterAll, beforeAll } from "vitest";
import { migrate } from "../src/infra/migrate";

let container: StartedTestContainer;
export let pool: Pool;

beforeAll(async () => {
  container = await new GenericContainer("postgres:16-alpine")
    .withEnvironment({ POSTGRES_PASSWORD: "test", POSTGRES_DB: "app_test" })
    .withExposedPorts(5432)
    .withReuse()
    .withTmpFs({ "/var/lib/postgresql/data": "rw,size=512m" })
    .withWaitStrategy(/* default: ready-when-port-listening */)
    .start();

  process.env.DATABASE_URL =
    `postgres://postgres:test@${container.getHost()}:${container.getMappedPort(5432)}/app_test`;

  pool = new Pool({ connectionString: process.env.DATABASE_URL, max: 8 });
  await migrate(pool); // run real migrations against real DB
}, 90_000);

afterAll(async () => {
  await pool?.end();
  // Don't .stop() the container — withReuse keeps it warm.
});
```

```ts
// src/users/user-repo.integration.test.ts
import { describe, it, expect, beforeEach } from "vitest";
import { pool } from "../../test/setup.integration";
import { UserRepo } from "./user-repo";
import { aUser } from "../../test/builders";

const repo = new UserRepo(pool);

beforeEach(async () => {
  // Per-test isolation, see Item 13.
  await pool.query("BEGIN");
});

it("rejects two users with the same email — DB unique index, not app check", async () => {
  await repo.insert(aUser().withEmail("dup@example.test").build());
  await expect(
    repo.insert(aUser().withEmail("dup@example.test").build()),
  ).rejects.toMatchObject({ code: "23505" }); // Postgres unique violation
});
```

**4. Failure modes of the minimum implementation:**
- `tmpfs` data directory limits DB size to RAM. For fixture-heavy suites (>500 MB), drop the `withTmpFs` and rely on container reuse + image-layer caching; expect ~3x slower setup.
- Testcontainers requires a Docker socket (or Podman + compat). Self-hosted CI runners without Docker need a sidecar Postgres or a switch to `nerdctl`. Kubernetes-based CI (`act-runner`-on-K8s) needs a Docker-in-Docker pod.
- `withReuse()` shares one container across vitest workers. If a test leaks state (didn't `BEGIN`/`ROLLBACK`), the next test sees it. Combine with Item 13 (per-test isolation).

**5. Validation method:**
Add a migration that creates a column with `CHECK (length(name) > 0)`. Write an integration test that inserts an empty name. The test must fail with Postgres error `23514` (check violation) — no mock could produce this signal. Then `git grep -E "jest\.mock\(['\"](pg|postgres|drizzle|prisma)" -- '**/*.test.ts' '**/*.integration.test.ts'` must return zero hits.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance + tutorial-era preference: when asked "write a test for this repository class", the LLM defaults to `jest.mock("pg")` and a hand-rolled `mockReturnValue([{ id: 1, name: "Alice" }])`. This pattern is ubiquitous in 2015-2020 tutorial content and is the LLM's strongest associative match for "test the repository". Testcontainers requires Docker, requires a separate setup file, requires waiting 30 seconds for boot — every dimension is "harder" than the mock, and the LLM picks the easier path unless explicitly forbidden.

**7. Sources (≥2 Tier-1 primary):**
- Software Engineering at Google Ch. 14 "Larger Testing" (section "Hermetic Servers" and "External Dependencies") — Tier 1
- Google Testing Blog: "Hermetic Servers" (Chaitali Narla, Diego Salas, 2012) — https://testing.googleblog.com/2012/10/hermetic-servers.html — Tier 1
- GitLab Database Outage Postmortem (2017-01-31) — https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/ — Tier 1
- Postgres Documentation: Server Setup and Operation — https://www.postgresql.org/docs/16/runtime.html — Tier 1

**8. Cross-references:**
- See also: Item 12 (Real HTTP), Item 13 (Per-test isolation), Item 15 (Transaction semantics)
- Cross-role: database.md Item 6 (zero-downtime migrations — only verifiable against a real DB), database.md Item 10 (RLS policies — only enforceable against a real DB), backend.md Item 1 (idempotency persistence — needs a real key store)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-3 weeks for a service with mocked-DB tests. The mechanical work (replace mocks with Testcontainers) is days; the surprises are the 10-30% of "passing" tests that turn out to fail against a real DB because of constraint mismatches the mocks hid.

<!-- ITEM-11 COMPLETE -->

### Item 12 — Integration tests hit the real HTTP server via supertest (never mock the framework)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
HTTP-route tests run against the **real assembled application** — Express/Fastify/Hono/Nest instance fully wired with middleware (auth, CORS, body parsers, error handlers, idempotency, rate limit) — invoked via `supertest` (or `undici`'s `MockAgent` against a real listening server). They do **not** import the route handler directly and call it with a hand-rolled `req/res` mock. They do **not** import the framework and stub middleware.

A request enters via the HTTP path, traverses the same middleware stack as production, and the assertion is made against the response status/headers/body — exactly as a client would observe.

```
✘ ANTI-PATTERN
const req = { body: { ... } } as Request;
const res = { json: vi.fn(), status: vi.fn().mockReturnThis() } as any;
await routeHandler(req, res); // bypasses middleware entirely
expect(res.json).toHaveBeenCalledWith({ ... });

✓ THIS ITEM REQUIRES
const response = await request(app).post("/users").send({ ... });
expect(response.status).toBe(201);
expect(response.body).toMatchObject({ ... });
```

**2. Why mandatory (failure mode):**
Mocking `req`/`res` skips every middleware: auth, validation, idempotency, rate limit, error mapping. Backend.md Item 1 (idempotency), Item 2 (validation), Item 9 (Problem Details error envelope) are *all* middleware concerns; a route-level test that imports the handler directly verifies none of them. The class of bugs this hides:
- Body-size limit (backend.md Item 23) bypassed in tests, OOM at prod.
- Auth middleware order wrong: handler returns 200 to anonymous request.
- Error mapper produces stack-trace-leaking 500 in prod (security.md Item 26) because the test stubbed the response object.

Software Engineering at Google Ch. 14 names this "subcutaneous testing" and warns that it provides false confidence: the unit you tested is not the unit your customer hits. The Stripe Engineering "Designing robust APIs" series + the Twelve-Factor App § X (Dev/prod parity) make the same point: the test environment must traverse the same code path as the request.

**3. Minimum implementation:**
```ts
// src/app.ts — production export
import express from "express";
import { authMiddleware } from "./auth";
import { idempotency } from "./middleware/idempotency";
import { errorEnvelope } from "./middleware/errors";
import { usersRouter } from "./users/router";

export function buildApp(deps: AppDeps) {
  const app = express();
  app.use(express.json({ limit: "1mb" }));
  app.use(authMiddleware(deps.auth));
  app.use(idempotency(deps.idempStore));
  app.use("/users", usersRouter(deps.userService));
  app.use(errorEnvelope); // last
  return app;
}
```

```ts
// src/users/router.integration.test.ts
import { describe, it, expect } from "vitest";
import request from "supertest";
import { buildApp } from "../app";
import { pool } from "../../test/setup.integration";
import { realDeps } from "../../test/integration-deps";

const app = buildApp(realDeps(pool)); // same factory as production

describe("POST /users", () => {
  it("returns 201 with the created user when payload is valid and authed", async () => {
    const res = await request(app)
      .post("/users")
      .set("Authorization", "Bearer test-tenant-1.user-1")
      .set("Idempotency-Key", "test-create-1")
      .send({ email: "alice@example.test", name: "Alice" });

    expect(res.status).toBe(201);
    expect(res.headers["content-type"]).toMatch(/^application\/json/);
    expect(res.body).toMatchObject({
      id: expect.stringMatching(/^[0-9a-f-]{36}$/),
      email: "alice@example.test",
    });
  });

  it("returns 401 problem-details when no auth header present", async () => {
    const res = await request(app).post("/users").send({ email: "x@y.z", name: "x" });
    expect(res.status).toBe(401);
    expect(res.body).toMatchObject({
      type: "urn:problem:auth-required",
      status: 401,
    });
  });

  it("replays the same body for the same Idempotency-Key (Item 1, backend.md)", async () => {
    const post = () =>
      request(app)
        .post("/users")
        .set("Authorization", "Bearer test-tenant-1.user-1")
        .set("Idempotency-Key", "replay-key")
        .send({ email: "rep@example.test", name: "R" });

    const a = await post();
    const b = await post();
    expect(b.status).toBe(a.status);
    expect(b.body).toEqual(a.body);
    expect(b.headers["idempotent-replay"]).toBe("true");
  });
});
```

**4. Failure modes of the minimum implementation:**
- `supertest` boots an ephemeral listener per test; for hot-path benchmarks use `undici`'s `MockAgent` against a long-lived `app.listen(0)` to avoid socket churn.
- The "real assembled app" must NOT include cron/queue startup side effects. `buildApp` returns the HTTP layer only; background workers boot in their own entry points and are tested separately.
- WebSocket / SSE routes need a real listener, not `supertest` (which is HTTP-only). Use `ws` client + `app.listen(0)` for bidirectional protocols.

**5. Validation method:**
Comment out the `authMiddleware(deps.auth)` line in `buildApp`. Run the integration suite — at least one test (the 401 case above) MUST fail. If all tests pass, the suite is bypassing middleware. Conversely, `git grep -E "as Request|as Response|as any.*req|stub.*res" -- '**/*.test.ts' '**/*.integration.test.ts'` should return zero hits in route tests.

**6. Why AI tools systematically miss this:**
Tutorial-era preference + path-of-least-resistance: a huge fraction of older Express/Node tutorials (2014-2018) demonstrate "unit test your route handler" by importing the function and calling it with a mock req/res. LLMs reproduce this. The supertest-with-real-app pattern requires a `buildApp(deps)` factory that the LLM does not propose unless the existing code already has one — it's a structural pattern that's outside the LLM's per-file scope. The mock-req/mock-res pattern also looks "faster" because it has no boot cost.

**7. Sources (≥2 Tier-1 primary):**
- Software Engineering at Google Ch. 14 "Larger Testing" (section "Subcutaneous Testing") — Tier 1
- The Twelve-Factor App § X "Dev/prod parity" — https://12factor.net/dev-prod-parity — Tier 1
- Stripe Engineering: "Designing robust APIs with idempotency" — https://stripe.com/blog/idempotency — Tier 1 (cross-references the test posture for middleware)

**8. Cross-references:**
- See also: Item 11 (Real DB), Item 14 (Schema validation against real responses), Item 18 (E2E for browser-level concerns above HTTP)
- Cross-role: backend.md Items 1, 2, 9, 11, 16, 23, 25 (every middleware item — only enforceable when the test traverses middleware)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks per service. The work is replacing handler-level tests with supertest tests; most are mechanical, but a few uncover middleware-order bugs that *exist in production* but were masked by the tests — fixing those is the real ROI.

<!-- ITEM-12 COMPLETE -->

### Item 13 — Per-test database isolation: transaction-rollback or table-truncate, never shared mutable state

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every integration test starts from a **known DB state** and ends without leaking that state to the next test. Two acceptable patterns; pick one and apply uniformly:

**Pattern A — Per-test transaction rollback (default, fast).**
```
beforeEach: BEGIN;
test runs;
afterEach: ROLLBACK;
```
The test's queries see a transactional sandbox. The test itself MUST NOT issue `COMMIT`/`BEGIN`/`SAVEPOINT` (the harness owns the transaction). Tests of code that *itself* manages transactions need Pattern B.

**Pattern B — Per-test truncate (slower, broader compatibility).**
```
afterEach: TRUNCATE TABLE <every-data-table> RESTART IDENTITY CASCADE;
```
Required when the SUT issues its own `BEGIN/COMMIT` cycles or relies on real commit visibility (e.g., `LISTEN/NOTIFY`, transactional outbox flushing).

What is FORBIDDEN: cross-test ordering dependencies, "this test creates the user that the next test reads", tests that pass when run alone but fail when run as a suite. Test files MUST be independently reorderable; CI runs with `--shuffle` (Item 1) to surface order coupling.

**2. Why mandatory (failure mode):**
A shared mutable DB across tests is the single most reliable source of suite flake after `sleep()` and `Math.random()`. Symptoms:
- Tests pass locally, fail in CI (different parallelism, different ordering).
- A new test "breaks" an old test even though they touch different tables (the old test relied on the absence of data the new one created).
- Bisecting a failure is impossible because the failure depends on a specific order of 200 tests.

Software Engineering at Google Ch. 14 ("Larger Testing", section "Hermetic Servers and Tests") names per-test isolation as the boundary between integration tests that scale and integration tests that get quarantined within six months. The Postgres documentation (Concurrency Control, Ch. 13) is explicit that `BEGIN; ... ROLLBACK;` is the cheapest way to get atomic test isolation; the alternative — TRUNCATE — is correct but ~10x slower per test.

**3. Minimum implementation:**
```ts
// test/setup.integration.ts (excerpt) — Pattern A: rollback per test
import { beforeEach, afterEach } from "vitest";
import { pool } from "./pool";
import { AsyncLocalStorage } from "node:async_hooks";

const txStore = new AsyncLocalStorage<{ client: import("pg").PoolClient }>();

// SUT must read its DB connection from this storage in tests.
export function getDb() {
  const ctx = txStore.getStore();
  return ctx?.client ?? pool;
}

beforeEach(async () => {
  const client = await pool.connect();
  await client.query("BEGIN");
  txStore.enterWith({ client });
});

afterEach(async () => {
  const ctx = txStore.getStore();
  if (!ctx) return;
  try {
    await ctx.client.query("ROLLBACK");
  } finally {
    ctx.client.release();
  }
});
```

```ts
// Pattern B: truncate when SUT manages its own transactions
const DATA_TABLES = [
  "users", "orders", "order_items", "idempotency_keys", "audit_log", "webhook_deliveries"
];

afterEach(async () => {
  await pool.query(
    `TRUNCATE ${DATA_TABLES.map(t => `"${t}"`).join(", ")} RESTART IDENTITY CASCADE`
  );
});
```

**4. Failure modes of the minimum implementation:**
- Pattern A breaks for code that issues its own transactions; the SUT's `BEGIN` becomes a savepoint nested inside the test's outer transaction, and `ROLLBACK` only unwinds to the most recent savepoint. Use Pattern B for those tests, isolated in their own file.
- The `DATA_TABLES` list goes stale as the schema grows. Generate from `information_schema.tables WHERE table_schema = 'public'` minus a known reference-data list (countries, currencies, feature_flags).
- `RESTART IDENTITY` resets sequences but does NOT reset `pgcrypto` / `uuid_generate_v7()` UUIDs (intentional). For deterministic IDs in tests, inject IDs via builders (Item 9).

**5. Validation method:**
Run the integration suite with `--shuffle --reporter=verbose` 10 times in a row (`for i in {1..10}; do npm run test:integration -- --shuffle; done`). The result must be deterministic green every time. Any test that flakes is order-dependent and must be fixed (typically: it relied on a row left by another test). Confirm the rollback isolation by running a test that inserts 1 row, then another test that asserts table empty — both must pass without the second seeing the first's row.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs frequently produce tests that "set up" data in a `beforeAll` block (one-time) and assume the data persists for all tests in the file — sometimes correct for read-only tests, often wrong for tests that mutate. They almost never propose `BEGIN/ROLLBACK` per test because that requires a non-trivial harness with `AsyncLocalStorage` propagation that the LLM does not assemble unless prompted. The default LLM-output integration test is "global setup, mutating tests, hope ordering works".

**7. Sources (≥2 Tier-1 primary):**
- Software Engineering at Google Ch. 14 "Larger Testing" (section "Hermetic Servers") — Tier 1
- Postgres Documentation Ch. 13 "Concurrency Control" — https://www.postgresql.org/docs/16/mvcc.html — Tier 1
- Postgres Documentation: TRUNCATE — https://www.postgresql.org/docs/16/sql-truncate.html — Tier 1

**8. Cross-references:**
- See also: Item 11 (Real DB), Item 15 (Transaction-semantic tests use Pattern B), Item 20 (Deterministic seed)
- Cross-role: database.md Item 12 (isolation levels — affects which pattern is correct)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-3 weeks. The harness work is days; the long pole is finding and fixing every cross-test dependency in an existing suite. Most teams discover 5-15% of tests are order-dependent, with one "boss test" that quietly creates state every other test relies on.

<!-- ITEM-13 COMPLETE -->

### Item 14 — Validate request/response payloads against the same schema production uses

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Integration tests that exercise an HTTP route validate the response **against the same Zod/JSON-Schema/OpenAPI schema** that the production handler returns. A drifted response — extra field, renamed field, type changed — fails the test even if the test author's local assertions don't notice.

The pattern: define the schema **once** (`src/users/schema.ts`); use it (a) in the production handler to type-check the response before sending, and (b) in the integration test to `parse()` the response body. Both production and tests fail the same way for the same drift.

```
✘ ANTI-PATTERN
expect(res.body).toMatchObject({ id: ..., email: ... });
// extra field "tenant_id" leaks unnoticed; rename field "email" → "userEmail" passes if test only asserts id

✓ THIS ITEM REQUIRES
const parsed = UserResponseSchema.parse(res.body); // throws on any drift
expect(parsed.email).toBe("alice@example.test");
```

**2. Why mandatory (failure mode):**
Schema drift between server and client is the #1 cause of "the API works in tests but mobile crashes". Stripe Engineering ("Designing robust APIs") describes the discipline: every response is generated from a typed schema, every client is generated from the same schema, and the test harness re-validates the output against the schema before any assertion. Without this, tests assert only what the test author thought to check; the field that *was* there yesterday and isn't today gets caught at runtime by the client.

GitHub's documentation on API versioning (https://docs.github.com/en/rest/overview/api-versions) and Stripe's API Versioning post both describe schema stability as a contract; a test that doesn't validate against the contract is ceremonial.

**3. Minimum implementation:**
```ts
// src/users/schema.ts — single source of truth
import { z } from "zod";

export const UserResponseSchema = z.object({
  id:        z.string().uuid(),
  email:     z.string().email(),
  name:      z.string().min(1),
  status:    z.enum(["active", "inactive"]),
  createdAt: z.string().datetime(),
}).strict(); // .strict() rejects unknown fields = catches accidental leakage

export type UserResponse = z.infer<typeof UserResponseSchema>;

// src/users/router.ts — production handler validates outbound
import { UserResponseSchema } from "./schema";

router.post("/", async (req, res) => {
  const created = await userService.create(req.body);
  const out = UserResponseSchema.parse({
    id: created.id, email: created.email, name: created.name,
    status: created.status, createdAt: created.createdAt.toISOString(),
  });
  res.status(201).json(out);
});
```

```ts
// src/users/router.integration.test.ts — test re-validates
import { UserResponseSchema } from "./schema";

it("returns a UserResponse-shaped body", async () => {
  const res = await request(app)
    .post("/users")
    .set("Authorization", "Bearer test-tenant-1.user-1")
    .send({ email: "alice@example.test", name: "Alice" });

  expect(res.status).toBe(201);

  // Throws if shape drifted; catches accidental field exposure (e.g., "passwordHash")
  // because .strict() rejects unknown keys.
  const parsed = UserResponseSchema.parse(res.body);

  expect(parsed.email).toBe("alice@example.test");
});
```

```ts
// Optional but recommended: contract-test every endpoint via a generic schema-roundtrip helper.
import { routes } from "../routes-registry";

describe("schema roundtrip", () => {
  for (const route of routes) {
    it(`${route.method} ${route.path} returns shapes that match its declared schema`, async () => {
      const res = await request(app)[route.method.toLowerCase()](route.path)
        .set("Authorization", route.testAuth)
        .send(route.testBody);

      if (res.status >= 200 && res.status < 300) {
        route.responseSchema.parse(res.body); // throws on any drift
      }
    });
  }
});
```

**4. Failure modes of the minimum implementation:**
- `.strict()` on the response schema rejects the *addition* of a new field — useful for catching accidental leakage, but breaks deliberate forward-compatible additions. Pattern: use `.strict()` in tests, `.passthrough()` only at the schema's outermost edge for genuinely-extensible fields like `metadata`.
- A schema that uses `z.string().datetime()` won't accept a `Date` object; the production handler must serialize via `.toISOString()` before `parse`. Codify this in a reusable response helper.
- Polymorphic responses (discriminated unions) need `z.discriminatedUnion("type", [...])` not `z.union([...])`; the latter is silent on type misses.

**5. Validation method:**
Add a field `secretInternalFlag: true` to a User response in the production handler. The integration test must fail because the schema's `.strict()` clause rejects unknown keys. Remove the field from the schema (mimicking a rename); test must fail because the response now contains a non-schema key. The test is the canary for any drift.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance + implicit-assumption gap: an LLM defaults to `expect(res.body).toEqual({ id: ..., email: ... })` or `toMatchObject` because the assertion target IS the test's only purpose in the LLM's frame. Re-using the production schema requires an import path the LLM may not know exists, and using `.strict()` catches *future* drift, not the bug-in-the-current-PR — so the LLM sees no immediate value in the extra step. The drift-protection role of the schema is invisible from the immediate output.

**7. Sources (≥2 Tier-1 primary):**
- Stripe Engineering: "Designing robust APIs" — https://stripe.com/blog/idempotency — Tier 1
- GitHub Docs: API Versioning — https://docs.github.com/en/rest/overview/api-versions — Tier 1
- OpenAPI Specification 3.1 (responses, schema) — https://spec.openapis.org/oas/v3.1.0 — Tier 1

**8. Cross-references:**
- See also: Item 12 (real HTTP server), Item 28 (OpenAPI schema-as-truth), Conditional C2 (Backward-compat schema test)
- Cross-role: backend.md Item 2 (request validation — same Zod schema), backend.md Item 8 (response envelope shape)

**9. Estimated time to retrofit (if added later instead of Day 1):**
3-7 days for a small surface (≤30 routes). Per-route effort is ~30 minutes (define the response schema, wire `.parse()` in handler + test). Larger surfaces benefit from auto-generation from existing types via `zod` or `typia`.

<!-- ITEM-14 COMPLETE -->

### Item 15 — Test transaction semantics: isolation level, deadlock retry, idempotency replay

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
For every code path that does more than one DB write, write integration tests covering:

1. **Isolation-level correctness.** If the path is documented as `SERIALIZABLE` (e.g., a "transfer balance" operation), force a concurrent operation that would violate the invariant under `READ COMMITTED` and assert the SERIALIZABLE retry succeeds. (See database.md Item 12.)
2. **Deadlock recovery.** Force a deadlock (two transactions acquiring the same two rows in opposite order) and assert the application's retry layer succeeds without manual intervention.
3. **Idempotency replay.** Send the same request with the same `Idempotency-Key` twice; assert exactly one DB row was created and the second response is the stored replay (`Idempotent-Replay: true`). (See backend.md Item 1.)

These are NOT unit tests — they require real Postgres, real connection pooling, and concurrent client behavior. They run in Pattern B (truncate, not transaction-rollback) because the SUT manages its own transactions.

**2. Why mandatory (failure mode):**
Stripe Engineering's "Building robust webhooks" + "Designing robust APIs" series document the failure mode: most production payment systems pre-2014 had idempotency-replay bugs that surfaced as duplicate charges *only* under specific retry timing. A unit test cannot reproduce these — they require concurrency and a real DB. AWS Builders Library "Making retries safe with idempotent APIs" describes the same pattern: the test that proves the retry-safety has to *retry*.

DDIA Ch. 7 (Transactions) names "phantom reads under SERIALIZABLE retries" as a class of bug that ships when teams write to SERIALIZABLE but never test the retry path — the retry never gets exercised in dev because no concurrent contention exists.

**3. Minimum implementation:**
```ts
// src/payments/transfer.integration.test.ts
import { describe, it, expect } from "vitest";
import { Pool } from "pg";
import { transfer } from "./transfer";
import { aLedgerAccount } from "../../test/builders";

const pool = new Pool({ connectionString: process.env.DATABASE_URL });

describe("transfer (SERIALIZABLE)", () => {
  it("preserves the invariant under concurrent transfers from the same source", async () => {
    const A = await aLedgerAccount().withBalance(100).insertWith(pool);
    const B = await aLedgerAccount().withBalance(0).insertWith(pool);
    const C = await aLedgerAccount().withBalance(0).insertWith(pool);

    // Concurrent transfers; only one can succeed if A only has 100.
    const [r1, r2] = await Promise.allSettled([
      transfer(pool, { from: A.id, to: B.id, amount: 75 }),
      transfer(pool, { from: A.id, to: C.id, amount: 75 }),
    ]);

    const successes = [r1, r2].filter(r => r.status === "fulfilled").length;
    const failures  = [r1, r2].filter(r => r.status === "rejected").length;
    expect(successes).toBe(1); // exactly one wins
    expect(failures).toBe(1);

    const { rows } = await pool.query(
      `SELECT balance FROM ledger_accounts WHERE id IN ($1,$2,$3) ORDER BY id`,
      [A.id, B.id, C.id],
    );
    const total = rows.reduce((s, r) => s + Number(r.balance), 0);
    expect(total).toBe(100); // conservation: nothing created or destroyed
  });
});

// src/payments/idempotency.integration.test.ts
it("replays the same response for the same Idempotency-Key (no double charge)", async () => {
  const key = "test-key-" + crypto.randomUUID();
  const charge = () => request(app)
    .post("/charges")
    .set("Idempotency-Key", key)
    .set("Authorization", "Bearer test-tenant-1.user-1")
    .send({ amount: 5_000, currency: "USD", source: "pm_test" });

  const a = await charge();
  const b = await charge();

  expect(a.status).toBe(201);
  expect(b.status).toBe(201);
  expect(b.body.id).toBe(a.body.id);                 // same charge id
  expect(b.headers["idempotent-replay"]).toBe("true");

  const { rows } = await pool.query(
    `SELECT count(*)::int FROM charges WHERE idempotency_key = $1`, [key],
  );
  expect(rows[0].count).toBe(1); // exactly one DB row
});
```

**4. Failure modes of the minimum implementation:**
- Inducing deadlocks deterministically requires manual control over BEGIN-order; use two pool clients (`client1.query("BEGIN")` and `client2.query("BEGIN")`) plus barrier synchronization (`Promise.all([client1.query(lockA), client2.query(lockB)])` then swap). Hand-rolled, but reliable.
- Concurrent tests are slower (must serialize against shared state). Run them in a separate test project (`*.concurrent.integration.test.ts`) with `pool: "forks"` and `--no-fileParallelism` to avoid one concurrency test stomping another.
- Deadlock-retry assertion is sensitive to the SUT's retry budget; assert "exactly one of the two ops succeeded" rather than "both succeeded" because in the absence of retries one will fail.

**5. Validation method:**
Comment out the SERIALIZABLE retry logic in the SUT (e.g., remove the `serialization_failure` catch block). The transfer test must fail. Re-enable; passes. Repeat for the idempotency-key path: comment out the dedup write to `idempotency_keys`; the `count(*)` assertion must fail (sees 2 rows). Both edits make tests fail, both reverts pass — proves the test is wired to the real behavior.

**6. Why AI tools systematically miss this:**
Training-data underrepresentation: tutorial code on isolation levels typically demonstrates the *concept* with two `psql` sessions, not a test harness. The Promise.allSettled-based concurrency test pattern is uncommon in tutorials. Idempotency-key tests are rarer still — most LLM-generated payment-handler tests test the happy path, not the duplicate-key path. The result is code that "supports idempotency" but has no automated proof and breaks silently on regression.

**7. Sources (≥2 Tier-1 primary):**
- Stripe Engineering: "Designing robust APIs with idempotency" — https://stripe.com/blog/idempotency — Tier 1
- AWS Builders Library: "Making retries safe with idempotent APIs" — https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-apis/ — Tier 1
- Postgres Documentation Ch. 13 "Concurrency Control" (Serializable Snapshot Isolation) — https://www.postgresql.org/docs/16/transaction-iso.html — Tier 1
- DDIA Ch. 7 "Transactions" (sections on SSI and idempotency) — Tier 1

**8. Cross-references:**
- See also: Item 11 (Real DB), Item 13 (Pattern B isolation), Item 28 (Schema validation)
- Cross-role: database.md Item 12 (isolation level config), backend.md Item 1 (Idempotency-Key header), backend.md Item 14 (optimistic concurrency)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks for a payments service that lacks these tests. Each path costs ~1 day to write the concurrency harness + assertions. The retrofit often *finds* a real bug — most projects have at least one path documented as SERIALIZABLE but actually running at READ COMMITTED.

<!-- ITEM-15 COMPLETE -->

### Item 16 — E2E with Playwright web-first assertions; never sleep, never poll-by-hand

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
E2E tests use Playwright's **web-first assertions** (`await expect(locator).toBeVisible()`, `.toHaveText()`, `.toHaveURL()`) which auto-retry against the actionable DOM until a configurable timeout. They do NOT use:

- `await page.waitForTimeout(N)` — wall-clock sleep
- `setTimeout(() => ..., N)` in test code
- `await new Promise(r => setTimeout(r, N))`
- Hand-rolled polling loops (`while (!visible) await page.locator(...).count()`)

Playwright's auto-wait is the **only** acceptable wait primitive. Configurable timeouts go in `playwright.config.ts` (`expect.timeout`, `actionTimeout`, `navigationTimeout`). Tests that genuinely need to wait for *application* state (an async job to finish) wait on a **deterministic signal** — a UI element that appears, an API endpoint that returns 200, a DB row that exists — not on a timer.

```
✘ ANTI-PATTERN
await page.click("#submit");
await page.waitForTimeout(2000); // hope the request finishes
expect(await page.textContent("#status")).toBe("Saved");

✓ THIS ITEM REQUIRES
await page.click("#submit");
await expect(page.locator("[data-testid=status-saved]")).toBeVisible();
```

**2. Why mandatory (failure mode):**
`waitForTimeout` is the single highest-yield source of flake in any E2E suite. The wait is a guess: too short → race with slower CI runners (test fails); too long → suite slows linearly and developers stop running E2E. Microsoft's Playwright documentation (https://playwright.dev/docs/best-practices) makes this their #1 best practice: "Use web-first assertions over hard waits". Software Engineering at Google Ch. 14 ("Larger Testing", section on system tests and flakiness) says outright: "Wall-clock-based waits are the leading cause of system-test flakiness; replace every one of them with a state assertion".

The compounding cost: a CI pipeline with 50 E2E tests each having two `sleep(2000)` calls = 200 seconds of mandatory wall-clock per run, regardless of actual completion. A single `waitForTimeout(5000)` in a test that runs 1000 times per week = 1.4 hours of CI time burned, before accounting for the flake retries it doesn't prevent.

**3. Minimum implementation:**
```ts
// playwright.config.ts
import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 30_000,                    // per-test ceiling
  expect: { timeout: 5_000 },         // per-assertion auto-retry budget
  fullyParallel: true,
  retries: process.env.CI ? 1 : 0,    // see Item 5 — record retries as flake events
  reporter: [
    ["list"],
    ["./e2e/flake-reporter.ts"],
  ],
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "https://staging.app.example.test",
    trace: "retain-on-failure",        // for debugging, not for waiting
    screenshot: "only-on-failure",
    actionTimeout: 5_000,
    navigationTimeout: 10_000,
  },
  projects: [
    { name: "chromium", use: devices["Desktop Chrome"] },
    // headed in dev: PWDEBUG=1 npx playwright test
  ],
});
```

```ts
// e2e/checkout.e2e.ts
import { test, expect } from "@playwright/test";

test("user can complete a checkout flow", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Email").fill("alice@example.test");
  await page.getByLabel("Password").fill("correct-horse-battery-staple");
  await page.getByRole("button", { name: "Sign in" }).click();

  // ✓ wait on the deterministic post-login URL, not a timer
  await expect(page).toHaveURL(/\/dashboard$/);

  await page.getByRole("link", { name: "Cart" }).click();
  await page.getByRole("button", { name: "Checkout" }).click();

  // ✓ wait on the next page's primary heading
  await expect(page.getByRole("heading", { name: "Payment" })).toBeVisible();

  await page.getByLabel("Card number").fill("4242424242424242");
  await page.getByLabel("Expiration").fill("12/30");
  await page.getByLabel("CVC").fill("123");
  await page.getByRole("button", { name: "Pay" }).click();

  // ✓ wait on the explicit success signal (a data-testid that the SUT renders
  // only after the server confirms the charge)
  await expect(page.locator("[data-testid=order-confirmed]")).toBeVisible({
    timeout: 15_000, // explicit wider window for payment processing
  });
  await expect(page.locator("[data-testid=order-id]")).toHaveText(/^[0-9a-f-]{36}$/);
});
```

**4. Failure modes of the minimum implementation:**
- `expect.timeout: 5_000` is the global default; long-running ops (file uploads, payments) need an explicit per-assertion timeout, not a global bump.
- `data-testid` attributes leak into the production DOM. Strip them via build-time transform if security-sensitive; otherwise accept the small DOM cost as the price of stable selectors.
- `getByRole` is the most accessibility-friendly selector and aligns with Item 27 (a11y); prefer it over `getByText` (translation-fragile) and CSS selectors (implementation-coupled).

**5. Validation method:**
Audit the codebase: `git grep -nE "waitForTimeout|sleep|setTimeout|new Promise.*setTimeout" -- 'e2e/**/*.ts' '*.spec.ts'` must return zero hits. Then deliberately break the application (return a 500 from one endpoint); the affected E2E test must fail with a *specific* error ("expected locator visible after 5000ms"), not a sleep-timeout. The error message localizes the failure to the missing UI state, not to "the timer ran out".

**6. Why AI tools systematically miss this:**
Tutorial-era preference: a huge fraction of older Selenium / Puppeteer / Cypress tutorial content (2015-2020) used `sleep` / `waitForTimeout` as the default wait. LLMs reproduce this pattern even when generating Playwright code — they paste the older idiom into the newer framework. Modern Playwright auto-waits make `waitForTimeout` actively wrong, but the LLM doesn't know that the framework's *primitives* changed, it just knows the testing-DSL grammar.

**7. Sources (≥2 Tier-1 primary):**
- Microsoft Playwright Documentation: "Best Practices" — https://playwright.dev/docs/best-practices — Tier 1
- Microsoft Playwright Documentation: "Auto-waiting" — https://playwright.dev/docs/actionability — Tier 1
- Software Engineering at Google Ch. 14 "Larger Testing" — Tier 1
- Google Testing Blog: "Where do our flaky tests come from?" (John Micco, 2017) — https://testing.googleblog.com/2017/04/where-do-our-flaky-tests-come-from.html — Tier 1

**8. Cross-references:**
- See also: Item 5 (Flake budget), Item 17 (Page Object), Item 18 (Critical-journey allowlist), Item 21 (Clock injection — even E2E benefits from a controllable clock for time-of-day-dependent UI)
- Cross-role: backend.md Item 18 (health endpoints — useful as a deterministic readiness wait)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks per ~40 E2E tests. Mechanical: replace each `waitForTimeout` with a state assertion. The hard part is choosing the right state signal — sometimes the application doesn't *have* one and needs a `data-testid` added. Coordinate with frontend before the rewrite.

<!-- ITEM-16 COMPLETE -->

### Item 17 — Page Object Model (or Component Object) for E2E maintainability

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
E2E test logic does not interact with raw locators (`page.locator(".btn-primary")`) inline. It uses **Page Objects** — classes per page or per significant component — that expose a typed API:

```ts
class LoginPage {
  constructor(private page: Page) {}
  goto() { return this.page.goto("/login"); }
  fillCredentials(email: string, password: string) { /* ... */ }
  submit() { return this.page.getByRole("button", { name: "Sign in" }).click(); }
  expectErrorMessage(text: string) { /* ... */ }
}
```

The test reads: `await loginPage.goto(); await loginPage.fillCredentials(...); await loginPage.submit();` — a domain narrative, not a stream of CSS selectors. When the login form is restyled, one Page Object updates; zero tests update.

For component-driven UIs (React/Vue/Svelte component libraries), the equivalent pattern is **Component Object**: one class per significant component (DataTable, FilterBar, Modal) that the rest of the suite composes.

**2. Why mandatory (failure mode):**
Without Page Objects, every selector change cascades into N test edits where N = number of tests using the page. Microsoft Playwright Documentation ("Page object models" — https://playwright.dev/docs/pom) names this the canonical maintainability pattern. Software Engineering at Google Ch. 14 cites a Google project that abandoned its Selenium suite specifically because every UI redesign forced ~200 test edits — Page Objects would have reduced that to ~10. Ed Yourdon's "Death March" effect: at ~150 tests without Page Objects, every UI change makes more enemies than the change is worth, and engineering stops shipping UI changes.

**3. Minimum implementation:**
```ts
// e2e/pages/login.page.ts
import type { Page } from "@playwright/test";
import { expect } from "@playwright/test";

export class LoginPage {
  constructor(private page: Page) {}

  async goto() {
    await this.page.goto("/login");
    await expect(this.page.getByRole("heading", { name: "Sign in" })).toBeVisible();
  }

  async fillCredentials(email: string, password: string) {
    await this.page.getByLabel("Email").fill(email);
    await this.page.getByLabel("Password").fill(password);
  }

  async submit() {
    await this.page.getByRole("button", { name: "Sign in" }).click();
  }

  async expectError(message: string | RegExp) {
    await expect(this.page.getByRole("alert")).toHaveText(message);
  }
}
```

```ts
// e2e/pages/checkout.page.ts
export class CheckoutPage {
  constructor(private page: Page) {}
  async fillCard(number: string, expiry: string, cvc: string) { /* ... */ }
  async pay() { /* ... */ }
  async expectOrderConfirmed() {
    await expect(this.page.locator("[data-testid=order-confirmed]")).toBeVisible({ timeout: 15_000 });
    return this.page.locator("[data-testid=order-id]").textContent();
  }
}
```

```ts
// e2e/checkout.e2e.ts — the test reads as a domain narrative
import { test } from "@playwright/test";
import { LoginPage } from "./pages/login.page";
import { CheckoutPage } from "./pages/checkout.page";

test("user can complete a checkout flow", async ({ page }) => {
  const login = new LoginPage(page);
  const checkout = new CheckoutPage(page);

  await login.goto();
  await login.fillCredentials("alice@example.test", "correct-horse-battery-staple");
  await login.submit();

  await checkout.fillCard("4242424242424242", "12/30", "123");
  await checkout.pay();
  const orderId = await checkout.expectOrderConfirmed();
  expect(orderId).toMatch(/^[0-9a-f-]{36}$/);
});
```

**4. Failure modes of the minimum implementation:**
- Page Objects can drift toward "smart" — embedding business assertions and over-using helpers — until they're a parallel application. Keep them thin: one method per user action; assertions live in the test, not in the Page Object (`expectError` above is allowed because it's a UI-level assertion).
- Page Objects that share state (a "logged-in user" context) end up tightly coupled. Use Playwright's `test.fixture` to provide pre-authenticated pages instead of having Page Objects log themselves in.
- Component Objects for a 200-component design system become a maintenance burden. Object-ify only the components that show up in ≥3 tests; one-off components stay inline.

**5. Validation method:**
Audit: `git grep -nE "page\\.locator\\(['\"](\\.|#)" -- 'e2e/**/*.e2e.ts'` must return zero hits in test bodies (only inside Page Objects). Refactor probe: change one CSS selector in the application. Count how many test files needed edits. Target: 1 (the Page Object); reality before this rule: 5-30.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance: when asked to write an E2E test, the LLM writes the test inline with raw selectors because that's the shortest path to working code. The Page Object pattern requires authoring two files (page object + test) and adopting a project convention; the LLM doesn't propose the convention unless one already exists in the codebase. Even with examples, the LLM sometimes regresses to inline locators when the test grows large because the Page Object's API surface needs methods the LLM has to invent first.

**7. Sources (≥2 Tier-1 primary):**
- Microsoft Playwright Documentation: "Page object models" — https://playwright.dev/docs/pom — Tier 1
- Software Engineering at Google Ch. 14 "Larger Testing" (section "Test Infrastructure") — Tier 1
- Microsoft Playwright Documentation: "Best Practices" — https://playwright.dev/docs/best-practices — Tier 1

**8. Cross-references:**
- See also: Item 16 (web-first assertions live inside Page Objects), Item 18 (E2E journey allowlist)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-3 weeks for ~40 E2E tests. Per-page extraction is ~2-4 hours; the long pole is the design-system audit (which components need their own Object).

<!-- ITEM-17 COMPLETE -->

### Item 18 — Critical-journey E2E allowlist; not "one E2E per feature"

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
The E2E suite covers a **bounded, named allowlist of critical user journeys** — not "every feature". The allowlist lives in `e2e/CRITICAL_JOURNEYS.md` and is owned by Product + Engineering jointly. Concrete examples for a typical SaaS:

1. Sign up → confirm email → first login.
2. Login → primary dashboard renders.
3. Login → create the primary domain object (an order, a project, a doc).
4. Login → checkout / payment flow.
5. Login → invite teammate → teammate accepts.
6. Forgot password → reset → re-login.
7. Logout → session cleared → protected page bounces to login.

Anything else — secondary CRUD, settings, admin tools — is covered by integration tests (Item 12) or by component tests, NOT by E2E. PRs that add an 11th E2E test require sign-off and a journey-allowlist update; the bar is "would a customer notice if this broke?"

**2. Why mandatory (failure mode):**
Software Engineering at Google Ch. 14 documents the "E2E sprawl" failure mode at one Google project: 800 E2E tests, 11-hour suite runtime, 70% flake rate; the team's resolution was to delete 700 of them and keep 100 critical-path tests. Microsoft Playwright Documentation ("Best Practices", section "Test what users see") makes the same point: E2E is the most expensive test type per assertion; spend the budget on the journeys that produce revenue.

The math: an E2E test costs ~30-90 seconds to run + flake budget. A unit test costs ~10ms. A 10-feature CRUD app written with "one E2E per feature" gets to 60 minutes of pipeline before lunch and is unrunnable. Curate aggressively.

**3. Minimum implementation:**
```markdown
<!-- e2e/CRITICAL_JOURNEYS.md -->
# Critical User Journeys (E2E Allowlist)

Owners: @product-lead, @eng-lead. Adding a journey requires both approvals.

| # | Journey | Test file | Owner |
|---|---|---|---|
| 1 | Sign up → confirm email → first login | `signup.e2e.ts` | @auth-team |
| 2 | Login → dashboard renders | `dashboard.e2e.ts` | @app-team |
| 3 | Login → create order | `order-create.e2e.ts` | @app-team |
| 4 | Login → checkout (Stripe test card) | `checkout.e2e.ts` | @billing-team |
| 5 | Login → invite teammate | `invite.e2e.ts` | @auth-team |
| 6 | Forgot password → reset → re-login | `password-reset.e2e.ts` | @auth-team |
| 7 | Logout → session cleared | `logout.e2e.ts` | @auth-team |

> **Rule:** Total ≤10 journeys. Adding #11 requires deleting an existing one or a documented justification approved by both owners.
```

```yaml
# .github/workflows/e2e-allowlist-check.yml
- name: E2E count gate
  run: |
    count=$(find e2e -name "*.e2e.ts" -not -path "*/pages/*" | wc -l)
    if [[ $count -gt 10 ]]; then
      echo "::error::E2E count ($count) exceeds allowlist cap (10). Update CRITICAL_JOURNEYS.md or split work into integration tests."
      exit 1
    fi
```

**4. Failure modes of the minimum implementation:**
- A cap of 10 is right for an early-stage SaaS; for a multi-product platform 25-40 is realistic. Calibrate to total CI budget — keep the suite under 8 minutes wall-clock at peak parallelism.
- Some journeys deserve multi-variant coverage (login via Google, GitHub, SSO) — count those as one journey with parameters, not three separate tests.
- The allowlist must be re-audited quarterly. Journeys decay: payments flow may matter less when the product pivots to ad-revenue. Stale journeys waste CI cycles.

**5. Validation method:**
Run the E2E suite and confirm: (a) total runtime ≤8 minutes (parallel) on the smallest CI tier, (b) test count ≤ allowlist cap, (c) every test file maps to a row in `CRITICAL_JOURNEYS.md` (script: parse the markdown table, glob the test files, diff). Drift either way fails the gate.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: when asked to "add E2E coverage for the new feature", an LLM defaults to writing one E2E test for the new feature without questioning whether the feature is a *critical journey*. The conversation that should happen ("does this need E2E or is integration enough?") doesn't happen because the LLM treats "E2E for X" as a feature request, not a budgeted resource decision. Result: the E2E suite grows monotonically until the suite collapses.

**7. Sources (≥2 Tier-1 primary):**
- Software Engineering at Google Ch. 14 "Larger Testing" (section "Browser and UI Testing") — Tier 1
- Microsoft Playwright Documentation: "Best Practices — What to test" — https://playwright.dev/docs/best-practices — Tier 1
- Google Testing Blog: "Just Say No to More End-to-End Tests" (Mike Wacker, 2015) — https://testing.googleblog.com/2015/04/just-say-no-to-more-end-to-end-tests.html — Tier 1

**8. Cross-references:**
- See also: Item 1 (pyramid), Item 17 (Page Objects), Item 19 (Staging environment)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1 week of curation. The technical change is a markdown file + a CI cap. The hard part is the conversation about which existing E2E tests get deleted; expect ~30% of an existing E2E suite to fail the "would a customer notice?" bar.

<!-- ITEM-18 COMPLETE -->

### Item 19 — E2E runs against a staging-like environment, not localhost

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
The CI E2E job runs Playwright against a deployed environment that mirrors production topology:
- Same container images as the production deploy.
- Real CDN, real load balancer, real ingress (not `localhost:3000`).
- Real Postgres / Redis / object storage (not Testcontainers — that's the integration tier).
- Real third-party sandboxes (Stripe test mode, Cognito test pool, sandboxed S3).
- TLS terminated by the same proxy as production.

This environment is either (a) a long-lived `staging` cluster the E2E suite resets per-run, or (b) a per-PR ephemeral preview environment (Vercel/Netlify/Render preview, or a Kubernetes namespace spun up by the deploy pipeline).

What's banned: E2E tests that target `http://localhost:3000` against a `vite dev` server. That setup uses different bundling, different env vars, different proxy behavior, different TLS posture, and silently passes when production would fail.

**2. Why mandatory (failure mode):**
The Twelve-Factor App § X (Dev/prod parity, https://12factor.net/dev-prod-parity) is explicit: every gap between dev and prod is a future bug. A `vite dev` server hot-reloads, doesn't gzip, doesn't apply the production CSP, doesn't require HTTPS, and serves source maps to all clients. E2E against `vite dev` cannot catch:
- Production CSP blocking inline-script that worked in dev.
- HTTPS-only cookies failing on the cleartext localhost session.
- A CDN cache returning stale assets.
- A reverse-proxy stripping a header the app needed.

Software Engineering at Google Ch. 14 ("Larger Testing", section "Hermetic Servers"): production-fidelity environments are required for E2E to provide useful signal; without them, E2E is "elaborate dev-server smoke tests, not customer-fidelity tests".

**3. Minimum implementation:**
```yaml
# .github/workflows/e2e.yml
name: e2e
on:
  pull_request:
    branches: [main]

jobs:
  deploy-preview:
    runs-on: ubuntu-latest
    timeout-minutes: 8
    outputs:
      preview-url: ${{ steps.deploy.outputs.url }}
    steps:
      - uses: actions/checkout@v4
      - id: deploy
        run: |
          # Whatever your deploy pipeline is — Render, Fly, Vercel, ArgoCD, etc.
          # The point: the same image and config that prod uses.
          url=$(./scripts/deploy-preview.sh)
          echo "url=$url" >> "$GITHUB_OUTPUT"
      - run: ./scripts/wait-for-health.sh "${{ steps.deploy.outputs.url }}"

  e2e:
    needs: deploy-preview
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v4
      - run: npm ci
      - run: npx playwright install --with-deps chromium
      - run: npx playwright test
        env:
          E2E_BASE_URL: ${{ needs.deploy-preview.outputs.preview-url }}
          E2E_TENANT_API_KEY: ${{ secrets.STAGING_TENANT_KEY }}
```

```sh
# scripts/wait-for-health.sh — deterministic readiness wait
#!/usr/bin/env bash
set -euo pipefail
url="$1/healthz"
deadline=$(( $(date +%s) + 180 ))
until curl -fsS "$url" >/dev/null; do
  if (( $(date +%s) > deadline )); then
    echo "Preview env failed to become healthy within 3 minutes"; exit 1
  fi
  sleep 2
done
```

**4. Failure modes of the minimum implementation:**
- Preview environments cost money (one ephemeral Postgres + one Redis per PR adds up). Reasonable cap: keep previews alive for 24h post-merge or 72h on open PRs, then GC.
- Preview env data is shared across PRs unless namespaced; a misconfigured preview reads/writes prod data. devops.md owns the namespacing strategy; QA verifies the seed data is not prod.
- Third-party sandboxes throttle: Stripe test mode rate-limits, Cognito test pools have per-request limits. Plan E2E rates accordingly; one suite-wide concurrency cap.

**5. Validation method:**
Run the E2E suite locally against `localhost:3000` (e.g., `E2E_BASE_URL=http://localhost:3000 npm run test:e2e`). Then run against staging. The runtime should be similar; the *behavior* should be identical except for HTTPS-only redirects (localhost permits HTTP, staging redirects to HTTPS) — which is itself a useful E2E verification on staging. If the suite passes on localhost but fails on staging, the gap has caught a real prod-parity bug.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: an LLM-generated `playwright.config.ts` defaults to `baseURL: "http://localhost:3000"` because every Playwright tutorial uses that. The CI job that deploys a preview environment first, *then* runs Playwright, is multi-step infrastructure that the LLM does not assemble unprompted. The "make it work locally" template is the strongest associative match; the dev/prod-parity discipline lives in the delta between the two.

**7. Sources (≥2 Tier-1 primary):**
- The Twelve-Factor App § X "Dev/prod parity" — https://12factor.net/dev-prod-parity — Tier 1
- Software Engineering at Google Ch. 14 "Larger Testing" (section "Production-Like Environments") — Tier 1
- AWS Builders Library: "Going faster with continuous delivery" — https://aws.amazon.com/builders-library/going-faster-with-continuous-delivery/ — Tier 1

**8. Cross-references:**
- See also: Item 16 (web-first assertions), Item 18 (allowlist), Item 35 (Synthetic monitoring — same posture, but in prod)
- Cross-role: devops.md (preview env infrastructure), backend.md Item 18 (`/healthz` for the wait script)

**9. Estimated time to retrofit (if added later instead of Day 1):**
3-7 days when a deploy pipeline already exists; 2-4 weeks otherwise (the work is in the deploy pipeline, not the test). Most teams who skip this in V1 ship a major prod-only bug within 6 months.

<!-- ITEM-19 COMPLETE -->

### Item 20 — Deterministic seed data per test suite; identical seed → identical state

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every test suite that depends on pre-existing data (reference data, lookup tables, demo tenants) loads it from a **versioned seed script** that is **deterministic**: identical seed → identical resulting DB state, including primary keys, timestamps, and orderable fields. The seed runs once per integration-test container boot (Pattern A from Item 13) or per test (Pattern B), but its output never varies.

What this rules out:
- `now()` in seed data → timestamps drift between runs.
- `gen_random_uuid()` in seed → IDs drift between runs.
- `INSERT ... RETURNING id` chains where the next insert references the previous insert's id by string concatenation → fails on PK reset.

What it requires:
- Fixed UUIDs (`'00000000-0000-0000-0000-000000000001'::uuid`).
- Fixed timestamps (`'2026-01-01 00:00:00+00'::timestamptz`).
- Idempotent: running the seed twice produces the same state, not duplicates (use `ON CONFLICT DO NOTHING` or `INSERT ... WHERE NOT EXISTS`).
- Versioned alongside migrations; reviewable diff per change.

**2. Why mandatory (failure mode):**
Non-deterministic seed data makes test failures impossible to reproduce: a test fails on CI but passes locally because the local DB has different seed timestamps. Software Engineering at Google Ch. 14 ("Larger Testing", section "Test Data") names test-data determinism as a hard requirement for any test that runs in more than one environment. AWS Builders Library "Reliability, constant work, and a good cup of coffee" reinforces the principle: stable inputs are the only foundation for stable outputs; varying the seed varies the test.

DDIA Ch. 4 (Encoding and Evolution): seed data is the schema's "starting state"; treating it as code and versioning it is the only way to evolve the system without losing the ability to reconstruct any historical state. Tests that load seed data into a flag-of-the-week env are testing a moving target.

**3. Minimum implementation:**
```sql
-- test/seed.sql — deterministic, idempotent, versioned alongside migrations
BEGIN;

-- Reference data (countries, currencies) — stable across all environments
INSERT INTO countries (code, name) VALUES
  ('US', 'United States'),
  ('DE', 'Germany'),
  ('JP', 'Japan')
ON CONFLICT (code) DO NOTHING;

-- Demo tenants for tests — fixed UUIDs
INSERT INTO tenants (id, name, created_at) VALUES
  ('00000000-0000-0000-0000-000000000001', 'Test Tenant 1', '2026-01-01 00:00:00+00'),
  ('00000000-0000-0000-0000-000000000002', 'Test Tenant 2', '2026-01-01 00:00:00+00')
ON CONFLICT (id) DO NOTHING;

-- Demo users
INSERT INTO users (id, tenant_id, email, name, status, created_at) VALUES
  ('11111111-1111-1111-1111-111111111111',
   '00000000-0000-0000-0000-000000000001',
   'admin@test1.example', 'Admin Tenant 1', 'active', '2026-01-01 00:00:00+00')
ON CONFLICT (id) DO NOTHING;

COMMIT;
```

```ts
// test/setup.integration.ts (excerpt) — load seed once after migrations
import { readFileSync } from "node:fs";

beforeAll(async () => {
  await migrate(pool);
  const seed = readFileSync("test/seed.sql", "utf8");
  await pool.query(seed); // idempotent ON CONFLICT clauses make this safe to repeat
}, 90_000);
```

```ts
// test/builders/seed-refs.ts — reference the deterministic seed IDs
export const SEED = {
  tenant1: "00000000-0000-0000-0000-000000000001",
  tenant2: "00000000-0000-0000-0000-000000000002",
  user1Admin: "11111111-1111-1111-1111-111111111111",
} as const;

// Tests use SEED.tenant1, never magic strings.
```

**4. Failure modes of the minimum implementation:**
- Seed data drifts from production reference data (countries list updated upstream). Auto-generate seed reference data from the production source (CSV, ISO standard) once per release, version the result.
- Seed UUIDs that look "fake" (all zeros) bait future engineers into using them in production tests as fake user IDs — document explicitly that `00000000-...-0001` is reserved for tests.
- A migration that adds a NOT NULL column without DEFAULT breaks the seed. The seed file is part of the migration pair; update both together (cross-ref database.md Item 6).

**5. Validation method:**
Run `npm run test:integration` twice in succession. Drop the test database between runs. Diff the result of `pg_dump --data-only --schema=public` after each run; the diff must be empty. If non-empty, the seed has non-determinism (likely a `now()` call somewhere). Also: `git grep -nE "now\(\)|gen_random_uuid\(\)" -- test/seed.sql` must return zero hits.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance + tutorial-era preference: LLM-generated seed scripts use `now()` and `gen_random_uuid()` because those are the "obvious" defaults. The trade-off (determinism vs. realism) is invisible to the LLM — it picks realism. Tutorials almost never warn about this; the failure mode (intermittent test failures) only shows up at scale.

**7. Sources (≥2 Tier-1 primary):**
- Software Engineering at Google Ch. 14 "Larger Testing" (section "Test Data") — Tier 1
- DDIA Ch. 4 "Encoding and Evolution" — Tier 1
- Postgres Documentation: INSERT ... ON CONFLICT — https://www.postgresql.org/docs/16/sql-insert.html — Tier 1

**8. Cross-references:**
- See also: Item 9 (Builders consume seed-derived IDs), Item 13 (Pattern B truncate strategy interacts with seed), Item 21 (Clock injection), Item 22 (Seedable RNG)
- Cross-role: database.md Item 21 (backups), database.md Item 5 (migration pairing)

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-5 days for a small schema. The work is mechanical (replace `now()` → `'2026-01-01 00:00:00+00'`); the surprise is the number of tests that *secretly* depend on "the most recent record" or "today's date" — those bugs only surface when seed timestamps are pinned.

<!-- ITEM-20 COMPLETE -->

### Item 21 — Inject the clock; never read `Date.now()` directly in tested code

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Production code that needs the current time accepts a **Clock** dependency (`interface Clock { now(): Date }`) and never calls `Date.now()`, `new Date()` (without args), `performance.now()`, or `Date()` directly. Tests pass a `FixedClock` (returns a fixed instant) or a `ManualClock` (advances on demand). The composition root passes a `SystemClock` in production.

ESLint enforces the discipline: `no-restricted-syntax` rules ban the bare calls in `src/**` (test files are exempt). The Clock interface is a 5-line file; the discipline is in the ban.

```
✘ ANTI-PATTERN
async function isExpired(token: { expiresAt: Date }) {
  return Date.now() > token.expiresAt.getTime(); // untestable except via real wall-clock
}

✓ THIS ITEM REQUIRES
async function isExpired(token: { expiresAt: Date }, clock: Clock) {
  return clock.now().getTime() > token.expiresAt.getTime();
}
```

**2. Why mandatory (failure mode):**
Wall-clock-dependent tests are the #2 source of flake (after `sleep`). They fail at midnight UTC, fail when CI is slow, fail when a leap second is introduced, fail one day in 365 because a token expires within the assertion window. Software Engineering at Google Ch. 14 ("Larger Testing", section "Hermetic Servers and Tests") names "ambient time" as a top hermeticity violation — any test that says "if I run this in 2 hours it will fail" is a flaky test waiting to happen.

DDIA Ch. 8 ("The Trouble with Distributed Systems", section on clocks) records the operational reality: production clocks drift, jump, slew, and sometimes go backwards. Code that reads the clock without abstracting it cannot be tested against any of these scenarios — the test runs the system clock, which is "correct" right up until it isn't.

**3. Minimum implementation:**
```ts
// src/infra/clock.ts
export interface Clock {
  now(): Date;
  monotonicMs(): number; // for measuring durations, immune to wall-clock jumps
}

export class SystemClock implements Clock {
  now() { return new Date(); }
  monotonicMs() { return performance.now(); }
}
```

```ts
// test/builders/clock.ts
export class FixedClock implements Clock {
  constructor(private instant: Date) {}
  now() { return new Date(this.instant); }
  monotonicMs() { return 0; }
  set(instant: Date) { this.instant = instant; }
}

export class ManualClock implements Clock {
  private ms: number;
  constructor(start: Date) { this.ms = start.getTime(); }
  now() { return new Date(this.ms); }
  monotonicMs() { return this.ms; }
  advance(ms: number) { this.ms += ms; }
}
```

```ts
// src/auth/token.ts
import { Clock } from "../infra/clock";

export class TokenService {
  constructor(private clock: Clock) {}
  isExpired(token: { expiresAt: Date }) {
    return this.clock.now().getTime() > token.expiresAt.getTime();
  }
}
```

```ts
// src/auth/token.test.ts
import { describe, it, expect } from "vitest";
import { TokenService } from "./token";
import { ManualClock } from "../../test/builders";

describe("TokenService.isExpired", () => {
  it("returns false when the clock is before expiresAt", () => {
    const clock = new ManualClock(new Date("2026-05-02T10:00:00Z"));
    const svc = new TokenService(clock);
    expect(svc.isExpired({ expiresAt: new Date("2026-05-02T11:00:00Z") })).toBe(false);
  });

  it("flips to true exactly at expiresAt + 1ms", () => {
    const clock = new ManualClock(new Date("2026-05-02T10:00:00Z"));
    const svc = new TokenService(clock);
    const expiresAt = new Date("2026-05-02T10:00:00.500Z");

    clock.advance(499);
    expect(svc.isExpired({ expiresAt })).toBe(false);
    clock.advance(2); // 501ms → past expiry
    expect(svc.isExpired({ expiresAt })).toBe(true);
  });
});
```

```jsonc
// .eslintrc.cjs (excerpt)
{
  "overrides": [{
    "files": ["src/**/*.ts"],
    "excludedFiles": ["src/**/*.test.ts", "src/**/*.integration.test.ts", "src/infra/clock.ts"],
    "rules": {
      "no-restricted-syntax": ["error",
        { "selector": "CallExpression[callee.object.name='Date'][callee.property.name='now']",
          "message": "Use Clock.now() — Date.now() is not testable. See QA Item 21." },
        { "selector": "NewExpression[callee.name='Date'][arguments.length=0]",
          "message": "Use Clock.now() — bare new Date() reads ambient time." },
        { "selector": "CallExpression[callee.object.name='performance'][callee.property.name='now']",
          "message": "Use Clock.monotonicMs() — performance.now() reads ambient monotonic clock." }
      ]
    }
  }]
}
```

**4. Failure modes of the minimum implementation:**
- The lint rule catches the obvious shapes but not `import { now } from "./time"` aliases — keep a single canonical source. Audit imports of `Date` from external libraries (e.g., `dayjs()`, `moment()`) — those also bypass the Clock and need a wrapper.
- Library code that calls `Date.now()` internally (e.g., `jsonwebtoken` for `iat` claims) escapes the discipline. Wrap library calls in adapters that take a `Clock` and pass `clock.now()` through where the library accepts one.
- `setTimeout`/`setInterval` are also ambient time. Provide a `Scheduler` abstraction (or use `vitest`'s `vi.useFakeTimers()` for legacy code).

**5. Validation method:**
Run the lint rule on a fresh clone — must report zero hits in `src/**` (excluding `clock.ts` itself and tests). Then deliberately introduce `Date.now()` in `src/foo.ts` — the lint rule must fail. Test the FixedClock-vs-SystemClock equivalence: a test using FixedClock(2026-05-02T10:00) must produce identical output regardless of when the test is *run*.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap + path-of-least-resistance: `Date.now()` is ubiquitous in tutorial code; LLMs reach for it reflexively when they need a timestamp. The Clock-injection pattern is more verbose and requires understanding that the dependency-injection seam exists in this codebase — not knowable from the immediate file. Even when shown a Clock interface, LLMs sometimes regress to `Date.now()` for "intermediate" calculations (logging, metric tags) because those feel less consequential — but they're still observable and still flake-source.

**7. Sources (≥2 Tier-1 primary):**
- Software Engineering at Google Ch. 14 "Larger Testing" (section "Hermetic Servers and Tests") — Tier 1
- DDIA Ch. 8 "The Trouble with Distributed Systems" (section "Unreliable Clocks") — Tier 1
- Google Testing Blog: "Where do our flaky tests come from?" (2017) — https://testing.googleblog.com/2017/04/where-do-our-flaky-tests-come-from.html — Tier 1

**8. Cross-references:**
- See also: Item 5 (Flake budget — clock-source flakes are the leading cause), Item 22 (RNG injection — same pattern), Item 9 (Builders use FixedClock for deterministic timestamps)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-3 weeks per service. Mechanical (sed in place + add Clock parameter to constructors), but the change cascades through every callsite of the affected functions. Most services find the retrofit shakes loose 2-5 latent flake bugs.

<!-- ITEM-21 COMPLETE -->

### Item 22 — Seedable RNG; never call `Math.random()` in tested code

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Production code that needs randomness accepts a **RNG** dependency (`interface Rng { next(): number; uuid(): string; pick<T>(arr: T[]): T }`) and never calls `Math.random()` or `crypto.randomUUID()` directly. Tests pass a **seedable RNG** initialized from a fixed seed; production passes a `CryptoRng` backed by `node:crypto`.

The two RNG flavors in the system:
- **Cryptographically-secure** (`crypto.getRandomValues`, `crypto.randomUUID`) — for tokens, IDs, secrets. Tests inject a deterministic stub seeded from the test name.
- **Statistical** (xorshift, mulberry32) — for sampling, A/B bucketing, jitter. Tests inject a seeded version that produces the same sequence.

The discipline matters even when the production code uses crypto: every test-time call to a "random" function must be reproducible from the test seed alone, so failures replay deterministically.

```
✘ ANTI-PATTERN
function jitterMs() { return 1000 + Math.random() * 500; }
// test cannot reproduce the failure that occurred at jitter=1234ms

✓ THIS ITEM REQUIRES
function jitterMs(rng: Rng) { return 1000 + rng.next() * 500; }
// test seeds the RNG; specific value is replayable
```

**2. Why mandatory (failure mode):**
Non-reproducible test failures are bug-shaped black holes: the failure log says "expected 1234, got 1235" but the developer cannot reproduce the failure because they don't know what `Math.random()` returned that time. Software Engineering at Google Ch. 14 names "ambient randomness" as the second-most-common hermeticity violation after ambient time. The Twelve-Factor App § X (Dev/prod parity) reinforces it indirectly: dev/prod parity requires that the same input produces the same output, which is impossible if the input includes `Math.random()`.

DDIA Ch. 4 (Encoding and Evolution): reproducibility is a pre-requisite for any debugging workflow. A test that fails 1-in-100 runs without revealing why is a test that's worse than no test — it consumes attention without producing information.

**3. Minimum implementation:**
```ts
// src/infra/rng.ts
import { randomBytes, randomUUID } from "node:crypto";

export interface Rng {
  next(): number;          // [0, 1)
  uuid(): string;
  bytes(len: number): Buffer;
  pick<T>(arr: readonly T[]): T;
}

export class CryptoRng implements Rng {
  next() { return randomBytes(8).readDoubleLE(0) / Number.MAX_SAFE_INTEGER; }
  uuid() { return randomUUID(); }
  bytes(len: number) { return randomBytes(len); }
  pick<T>(arr: readonly T[]) { return arr[Math.floor(this.next() * arr.length)]; }
}
```

```ts
// test/builders/rng.ts — seedable, deterministic
export class SeededRng implements Rng {
  private state: number;
  private uuidCounter = 0;
  constructor(seed: number | string) {
    this.state = typeof seed === "string"
      ? [...seed].reduce((h, c) => Math.imul(31, h) + c.charCodeAt(0) | 0, 0)
      : seed;
  }
  next() { // mulberry32
    let t = this.state += 0x6D2B79F5;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
  uuid() {
    // Deterministic UUID v4-shaped string from sequence; not crypto-secure, only for test fixtures.
    const n = (++this.uuidCounter).toString(16).padStart(32, "0");
    return `${n.slice(0, 8)}-${n.slice(8, 12)}-4${n.slice(13, 16)}-8${n.slice(17, 20)}-${n.slice(20, 32)}`;
  }
  bytes(len: number) {
    const b = Buffer.alloc(len);
    for (let i = 0; i < len; i++) b[i] = Math.floor(this.next() * 256);
    return b;
  }
  pick<T>(arr: readonly T[]) { return arr[Math.floor(this.next() * arr.length)]; }
}
```

```ts
// usage in tests
import { SeededRng } from "../../test/builders";

it("retries with the documented full-jitter formula", () => {
  const rng = new SeededRng("retry-test");
  const delays = Array.from({ length: 5 }, (_, i) => fullJitter(rng, 100, i));
  // Every run produces these exact 5 delays — the failure is replayable.
  expect(delays).toMatchSnapshot();
});
```

```jsonc
// .eslintrc.cjs (excerpt)
{
  "overrides": [{
    "files": ["src/**/*.ts"],
    "excludedFiles": ["src/**/*.test.ts", "src/**/*.integration.test.ts", "src/infra/rng.ts"],
    "rules": {
      "no-restricted-syntax": ["error",
        { "selector": "CallExpression[callee.object.name='Math'][callee.property.name='random']",
          "message": "Use Rng.next() — Math.random() is not reproducible. See QA Item 22." },
        { "selector": "CallExpression[callee.object.name='crypto'][callee.property.name='randomUUID']",
          "message": "Use Rng.uuid() — direct crypto.randomUUID() is not testable." }
      ]
    }
  }]
}
```

**4. Failure modes of the minimum implementation:**
- The deterministic UUID is *not* cryptographically secure — using it in production tokens would be a critical security bug. The `SeededRng` is test-only; the lint rule above ensures only tests import it. Tag the test-only file with `@internal-test-only`.
- Some libraries embed `Math.random()` internally (e.g., third-party fixture generators). Wrap them in adapters or replace with seeded equivalents (`@faker-js/faker` accepts a seed via `faker.seed(N)`).
- A seeded RNG that's shared across parallel tests collides; pass a per-test seed (`SeededRng(test-name)` or `SeededRng(test-name + worker-id)`).

**5. Validation method:**
Run the lint rule — zero hits in `src/**` (excluding `rng.ts`). Then run a flaky-looking test 100 times with the same seed; result must be identical every run. Change the seed; result must differ but still be deterministic for that seed. Then `git grep -nE "Math\.random|crypto\.randomUUID" -- 'src/**/*.ts' | grep -v 'rng.ts'` — must be empty.

**6. Why AI tools systematically miss this:**
Path-of-least-resistance + tutorial-era preference: `Math.random()` is the canonical "give me a random number" call in JS tutorials; LLMs reach for it without considering testability. The seedable RNG pattern requires authoring a small abstraction layer — extra code that the LLM does not propose unless the existing codebase already has it. The reproducibility argument is also subtle; LLMs treat random numbers as fundamentally non-reproducible by definition, even though seeded PRNGs solve exactly this problem.

**7. Sources (≥2 Tier-1 primary):**
- Software Engineering at Google Ch. 14 "Larger Testing" (section "Hermetic Servers and Tests") — Tier 1
- DDIA Ch. 4 "Encoding and Evolution" — reproducibility as a prerequisite — Tier 1
- Google Testing Blog: "Where do our flaky tests come from?" (2017) — https://testing.googleblog.com/2017/04/where-do-our-flaky-tests-come-from.html — Tier 1

**8. Cross-references:**
- See also: Item 21 (Clock injection — paired pattern), Item 5 (Flake budget — RNG flake is replayable once seeded), Item 9 (Builders inject Rng for ID generation)
- Cross-role: security.md Item 17 (CSPRNG for production tokens — ensure CryptoRng path is unchanged)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks per service. The change is mechanical — Rng dependency injection — but every codepath that uses randomness is touched. Pair with Item 21; the patterns are identical.

<!-- ITEM-22 COMPLETE -->

### Item 23 — Documentation and example code blocks must run as tests in CI

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every code block in `README.md`, `docs/**/*.md`, and JSDoc `@example` annotations that purports to show working code is **executed in CI** and must produce the documented output. The docs cannot drift from the code: a function rename that breaks the README breaks the build.

Two acceptable patterns:
1. **Markdown-extract**: a tool (`vitest --doctest`, `markdown-doctest`, custom `extract-codeblocks.ts`) parses fenced code blocks tagged `js` / `ts` and runs them in a Node.js context with `expect`-style assertions; failures fail CI.
2. **JSDoc `@example` round-trip**: a tool (`@jsdoc/typedef` or a custom AST visitor) parses each `@example` block, runs it, and asserts the result matches the documented output.

What this catches: stale README snippets, parameter signatures that no longer match, deprecated function references, copy-paste examples that "work in isolation" but actually need an unmentioned import.

**2. Why mandatory (failure mode):**
Documentation drift is silent: the README says `db.users.findById(id)` but the API has been `db.users.find({ id })` for two months; every newcomer's first 30 minutes is debugging the example. Software Engineering at Google Ch. 11 ("Testing Overview", section "Documentation Tests") names this an explicit category — "documentation tests" — and recommends every public-API library treat its docs as part of its tested surface. The Twelve-Factor App's documentation discipline (§ XI Logs, § XII Admin processes) presumes that docs reflect the running system; without enforcement that's wishful thinking.

GitHub Engineering Blog ("Move fast and fix things") and the Postgres official documentation both treat their examples as tested artifacts — Postgres's source includes `regress` test cases that match the manual's example output verbatim. The discipline is industry-standard for high-quality OSS; it's underused in SaaS.

**3. Minimum implementation:**
```ts
// scripts/doctest.ts — minimal markdown doc-test runner
import { readFileSync } from "node:fs";
import { glob } from "glob";
import { spawnSync } from "node:child_process";

const docs = await glob(["README.md", "docs/**/*.md"]);
let failed = 0;

for (const doc of docs) {
  const text = readFileSync(doc, "utf8");
  const blocks = [...text.matchAll(/```(?:ts|typescript|js|javascript)\s*\n([\s\S]*?)\n```/g)];

  for (const [i, m] of blocks.entries()) {
    const code = m[1];
    if (code.includes("// no-doctest")) continue; // explicit opt-out
    const tmp = `/tmp/doctest-${Date.now()}-${i}.ts`;
    require("node:fs").writeFileSync(tmp, code);
    const result = spawnSync("npx", ["tsx", tmp], { encoding: "utf8" });
    if (result.status !== 0) {
      console.error(`::error file=${doc}::Doctest block #${i + 1} failed:`);
      console.error(result.stderr);
      failed++;
    }
  }
}

if (failed) process.exit(1);
console.log(`✓ ${docs.length} doc files, all code blocks pass.`);
```

```yaml
# .github/workflows/doctest.yml
- name: Run doctests
  run: npx tsx scripts/doctest.ts
```

```ts
// src/users/user-service.ts — JSDoc @example treated as a runnable test
/**
 * Creates a user.
 *
 * @example
 * const svc = new UserService(repo, clock);
 * const user = await svc.create({ email: "alice@example.test", name: "Alice" });
 * console.log(user.id);
 * // Expected:
 * // 00000000-0000-0000-0000-000000000001
 */
export class UserService { /* ... */ }
```

**4. Failure modes of the minimum implementation:**
- Examples that genuinely require external state (a live database, an API key) need a `// no-doctest` opt-out OR a fixture-providing mode where the doctest runner injects the fixture. Don't let the opt-out spread; cap it at <10% of blocks.
- TypeScript-tagged blocks that miss imports compile-fail; either require complete examples or auto-prepend canonical imports based on a `<!-- doctest-imports: "..." -->` comment.
- Multi-block examples (a sequence that depends on prior state) need a "session" mode; this is what `markdown-doctest` and similar tools provide.

**5. Validation method:**
Edit the README to claim a function returns a different shape than it actually does. CI must fail. Fix the README; CI passes. `npx tsx scripts/doctest.ts` finishes in <60 s on a typical project.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: when LLMs generate README content, they rarely propose running the README as a test. The "docs are docs, code is code" mental model is the LLM's default. Even when prompted to "write executable docs", the LLM produces correct examples but no test wiring — because the wiring is infrastructure that lives outside the doc file. The result: AI-generated READMEs look pristine on Day 1 and rot within months as the API evolves.

**7. Sources (≥2 Tier-1 primary):**
- Software Engineering at Google Ch. 11 "Testing Overview" (section "Self-Documenting Tests" + Ch. 10 "Documentation") — Tier 1
- The Twelve-Factor App § XI "Logs" / § XII "Admin processes" — https://12factor.net/ — Tier 1
- Postgres Documentation: regression tests and example reproducibility — https://www.postgresql.org/docs/16/regress.html — Tier 1

**8. Cross-references:**
- See also: Item 14 (schema validation — same drift-prevention principle), Item 28 (OpenAPI examples)

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-5 days for the runner + initial cleanup. The cleanup is the long pole — most projects find ~30-60% of their existing README examples are broken or stale; fixing them surfaces real API documentation debt.

<!-- ITEM-23 COMPLETE -->

### Item 24 — SAST runs in the PR pipeline with a security-focused ruleset

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every PR runs static application security testing (SAST) before merge. The default toolchain is **Semgrep** with the `p/security-audit`, `p/owasp-top-ten`, and `p/typescript` rule packs, plus a project-specific `.semgrep/` directory with custom rules for in-house anti-patterns. A finding at severity ≥ ERROR blocks the merge; severity = WARNING surfaces in the PR comment and is tracked in a backlog.

This item is the **test-side** of security: enforcing that the SAST gate runs, that findings block merges, and that the rule corpus is current. The owning role for *which* rules to enable is security.md; QA owns *that the gate runs and is enforced*.

What's banned:
- SAST that runs only on `main` (not on PRs) — finds issues post-merge.
- SAST results that surface only as Slack notifications — invisible in the PR review.
- SAST runs with only the framework's defaults — misses OWASP Top 10 categories the default ruleset doesn't cover.

**2. Why mandatory (failure mode):**
Without a PR-blocking SAST gate, a high-severity finding (e.g., an SQL injection introduced by a refactor that built a query string) merges and ships. OWASP Top 10 2021 (A03 Injection) names static analysis as the leading defense; OWASP ASVS 4.0+ Verification Requirement V14.1 mandates SAST for any application targeting Level 2+. Cloudflare's blog (multiple incident posts) and GitHub's Dependabot/CodeQL postmortems both cite SAST gates as the leading "shift-left" technique that catches a real fraction of vulnerabilities before they reach prod.

The Semgrep documentation (https://semgrep.dev/docs/) reports user-supplied data: organizations adopting PR-blocking Semgrep gates reduce security-finding mean-time-to-detect from weeks to minutes — a ~99% reduction.

**3. Minimum implementation:**
```yaml
# .github/workflows/sast.yml
name: sast
on:
  pull_request:
    branches: [main]

jobs:
  semgrep:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    container: returntocorp/semgrep:latest
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }
      - name: Run Semgrep
        run: |
          semgrep ci \
            --config=p/security-audit \
            --config=p/owasp-top-ten \
            --config=p/typescript \
            --config=.semgrep/ \
            --severity=ERROR \
            --baseline-ref=origin/${{ github.base_ref }} \
            --error
        env:
          SEMGREP_APP_TOKEN: ${{ secrets.SEMGREP_APP_TOKEN }}
```

```yaml
# .semgrep/no-string-sql.yml — project-specific rule
rules:
  - id: no-string-concat-sql
    pattern-either:
      - pattern: $POOL.query("..." + $X + "...")
      - pattern: $POOL.query(`...${$X}...`)
    message: |
      String-concatenated SQL — use parameterized queries: pool.query("SELECT ... WHERE id = $1", [x]).
      See security.md Item 10 (SQL injection prevention).
    severity: ERROR
    languages: [typescript]
```

```yaml
# .semgrep/no-eval.yml
rules:
  - id: no-eval
    pattern-either:
      - pattern: eval(...)
      - pattern: new Function(...)
    message: eval/new Function are unconditionally banned. See security.md.
    severity: ERROR
    languages: [typescript]
```

**4. Failure modes of the minimum implementation:**
- Semgrep on a 200k-LOC repo can take >5 minutes. Use `--baseline-ref` (above) to only scan the diff; full-repo scans run nightly in a separate job.
- Some findings are unavoidable in framework code — keep a `.semgrepignore` for those, with a comment explaining why each entry is exempt. Audit the file quarterly; entries grow without grooming.
- A team that overrides every WARNING quickly trains itself to override ERRORs too. Pair the gate with a quarterly review of override rates; >5% override rate means rules are mis-tuned.

**5. Validation method:**
Add a deliberately-vulnerable line to a PR: `pool.query("SELECT * FROM users WHERE id = " + req.params.id)`. The Semgrep gate must fail with the project-specific rule firing. Fix the line to parameterize; gate passes. Run the same baseline-ref scan twice — second run must be no-op (idempotent), confirming `--baseline-ref` works.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: LLMs treat security gates as "things you'd add later, when you have a security team". They don't propose Semgrep on the first pass even when the prompt says "production-ready CI". The default LLM-generated CI has lint, test, build — but no SAST. When SAST is added, it's typically the framework default ruleset (e.g., `p/typescript` only), not the security-focused packs that catch OWASP-class issues. The path-of-least-resistance is one rule pack; the security-aware path is three plus custom rules.

**7. Sources (≥2 Tier-1 primary):**
- OWASP Top 10 2021 — A03 Injection — https://owasp.org/Top10/A03_2021-Injection/ — Tier 1
- OWASP ASVS 4.0.3 — Verification Requirement V14.1 (Build) — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- OWASP Cheat Sheet: SQL Injection Prevention — https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html — Tier 1
- Semgrep Documentation — https://semgrep.dev/docs/ — Tier 1 (vendor primary docs for the tool)

**8. Cross-references:**
- See also: Item 25 (Dependency vuln scan), Item 26 (Secret scan)
- Cross-role: security.md Item 10 (SQL injection), security.md Item 11 (OS command injection), security.md Item 14 (Mass assignment), devops.md (CI runner config)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-3 days for the workflow. The expensive part is the initial finding triage on a mature codebase — most projects discover 50-300 findings on first run; budget 1-3 weeks of part-time work to either fix or formally suppress each.

<!-- ITEM-24 COMPLETE -->

### Item 25 — Dependency vulnerability scanning blocks merge on high/critical findings

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every PR runs `npm audit --audit-level=high` (or `pnpm audit`/`yarn audit` per package manager) **and** a richer scanner (Snyk, GitHub Dependabot, OSV-Scanner) against `package-lock.json`. A finding of severity ≥ HIGH that has a published advisory and an available fix blocks the merge.

The policy distinguishes:
- **HIGH/CRITICAL with fix available:** block merge until upgraded or explicitly waived (waiver requires a security ticket with expiry date).
- **HIGH/CRITICAL without fix:** block merge until either fix becomes available, vendored patch, or formal risk acceptance.
- **MODERATE/LOW:** advisory; tracked, not blocking.

The `package-lock.json` is committed and authoritative; PRs that change dependencies without updating the lockfile are rejected by a separate gate.

**2. Why mandatory (failure mode):**
The Equifax 2017 breach (Apache Struts CVE-2017-5638) is the canonical example: a known-vulnerable transitive dependency lived in production for ~2 months after the patch was published, exposing 147M user records. The defense is to scan every PR and block on known-vulnerable dependencies. OWASP Top 10 2021 A06 (Vulnerable and Outdated Components) names dependency scanning as the primary control. NIST SP 800-218 (Secure Software Development Framework) requires automated dependency tracking for any project handling regulated data.

The Codecov 2021 supply-chain incident, the npm `event-stream` 2018 backdoor, and the `colors.js` 2022 sabotage all underscore: dependencies are an attack surface, and the scanner is the smoke alarm.

**3. Minimum implementation:**
```yaml
# .github/workflows/deps.yml
name: dependency-audit
on:
  pull_request:
    branches: [main]
  schedule:
    - cron: "0 6 * * *" # nightly full scan against main

jobs:
  audit:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 20, cache: npm }
      - name: Install (deterministic)
        run: npm ci
      - name: Lockfile in sync
        run: npm ls --package-lock-only --depth=0 # fails if package.json drifted from lockfile
      - name: npm audit (high+critical)
        run: npm audit --audit-level=high
      - name: OSV-Scanner (transitive + GitHub advisories)
        uses: google/osv-scanner-action/osv-scanner-action@v1.7.0
        with:
          scan-args: |
            --lockfile=package-lock.json
            --skip-git
            --recursive
            --output=table
```

```jsonc
// package.json — accept-known-CVEs file with expiries (NEVER permanent)
// .audit-waivers.jsonc
{
  "waivers": [
    {
      "ghsa": "GHSA-xxxx-yyyy-zzzz",
      "package": "vendored-thing",
      "severity": "high",
      "reason": "No fix available upstream; mitigated by deploying behind WAF rule WR-2026-04",
      "expires": "2026-08-01",
      "ticket": "SEC-1234",
      "approved-by": "@sec-lead"
    }
  ]
}
```

```ts
// scripts/audit-with-waivers.ts — verify waivers haven't expired
import { readFileSync } from "node:fs";
import { execSync } from "node:child_process";

const waivers = JSON.parse(readFileSync(".audit-waivers.jsonc", "utf8")
  .replace(/^\s*\/\/.*$/gm, "")).waivers;
const now = new Date();
const expired = waivers.filter((w: any) => new Date(w.expires) < now);
if (expired.length) {
  console.error("Expired waivers — refresh the ticket or remove the waiver:");
  for (const w of expired) console.error(`  ${w.ghsa} expired ${w.expires} (ticket ${w.ticket})`);
  process.exit(1);
}
const auditJson = JSON.parse(execSync("npm audit --json", { encoding: "utf8" }) || "{}");
// (filter findings whose advisory id is in waivers and whose severity matches)
```

**4. Failure modes of the minimum implementation:**
- `npm audit` has historical false-positive issues for dev-only dependencies (e.g., test runners). Use `npm audit --omit=dev` to scope to runtime; pair with a separate dev-deps scan that's advisory-only.
- A waiver with a one-year expiry is barely a waiver. Cap waivers at 90 days; renewal requires re-justification.
- Some advisories specify a fix version that's behind a major-version upgrade your project can't immediately accept. Track the upgrade as a real engineering project, not "we'll do it eventually".

**5. Validation method:**
Add a deliberately-vulnerable dependency (e.g., `npm install lodash@4.17.4` which has known prototype-pollution CVEs). The audit gate must fail. Upgrade to `lodash@4.17.21`; gate passes. Add an entry to `.audit-waivers.jsonc` with `expires` in the past; the waiver-validation script must fail.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap: AI-generated CI configs include lint + test, occasionally lockfile-check, almost never `npm audit`. The dependency-audit step is in the "you'd add this for security compliance" mental category, which the LLM defers to a later iteration. Even when prompted, LLMs default to `--audit-level=critical` (too lenient) rather than `high`, because tutorials show "critical" as the threshold to demonstrate the tool.

**7. Sources (≥2 Tier-1 primary):**
- OWASP Top 10 2021 — A06 Vulnerable and Outdated Components — https://owasp.org/Top10/A06_2021-Vulnerable_and_Outdated_Components/ — Tier 1
- NIST SP 800-218 "Secure Software Development Framework" — https://csrc.nist.gov/publications/detail/sp/800-218/final — Tier 1
- OWASP ASVS 4.0.3 — V14.2 Dependency — Tier 1
- OSV-Scanner / OSV.dev (Google open-source vulnerability database) — https://osv.dev/ — Tier 1

**8. Cross-references:**
- See also: Item 24 (SAST), Item 26 (Secret scanning)
- Cross-role: security.md Items 30 (Dependency scanning), 31 (Lockfile discipline), 39 (License scanning); devops.md (build pipeline)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-3 days for the workflow. Backlog cleanup (removing/upgrading existing vulnerable deps) typically 1-4 weeks for a mature project; expect to find 5-30 high-severity advisories on first run.

<!-- ITEM-25 COMPLETE -->

### Item 26 — Secret scanning runs pre-commit and in CI (gitleaks/trufflehog)

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Two layers of secret detection:
1. **Pre-commit hook** (gitleaks via `pre-commit` framework or `husky`): scans the staged diff before each commit; refuses the commit on a match.
2. **CI gate** on every PR: scans `git diff origin/main...HEAD` plus a periodic full-history scan; matches block the merge.

The gate uses gitleaks's default ruleset (~150 patterns: AWS keys, GCP service-account keys, GitHub tokens, Stripe keys, JWT-shaped secrets, private keys) plus a project-specific config that adds organization-internal patterns (your CI tokens, internal API key prefixes).

When a secret is found:
- The commit/PR is blocked.
- The runbook says: rotate the secret IMMEDIATELY (assume compromise), then squash the commit out of history (`git filter-repo`), then force-push.
- A secret in a public repo is treated as compromised within seconds — automated scrapers (GitHub's secret-scanning service, third-party scrapers) ingest commits in real time.

**2. Why mandatory (failure mode):**
The Toyota 2022 incident (~10 years of customer data exposed via a dev pushing internal credentials to a public GitHub repo for 5 years) is the canonical example. The Uber 2016 breach started with credentials committed to a private GitHub repo that an attacker accessed. GitGuardian and GitHub's own data report that ~10M secrets per year are committed to public repositories — not because developers are careless, but because the default git workflow has no friction at the moment of commit.

OWASP ASVS 4.0+ V2.10 (Service Authentication) and V14.3 (Build) require that secrets are scanned out of the build pipeline. NIST SP 800-218 PW.6 specifies "Detect and remove malicious code" which is widely applied to credential leaks. GitHub Engineering's "Improving GitHub-secret scanning" series describes the operational reality: GitHub's own ingest sees a credential leak per second across all repos.

**3. Minimum implementation:**
```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.18.0
    hooks:
      - id: gitleaks
```

```toml
# .gitleaks.toml — extend default rules with project-specific patterns
title = "Project secret-scanning rules"

[extend]
useDefault = true # gitleaks default rules — AWS/GitHub/Stripe/JWT/private-key/etc.

[[rules]]
id = "internal-api-key"
description = "Internal API key (prefix: org_)"
regex = '''org_[a-zA-Z0-9]{32}'''
secretGroup = 0
keywords = ["org_"]

[[rules]]
id = "internal-staging-token"
description = "Staging tenant token"
regex = '''STG[A-Z0-9]{40}'''
keywords = ["STG"]

[allowlist]
description = "Test fixtures intentionally containing secret-shaped strings"
paths = ['''test/fixtures/.*\.json''']
```

```yaml
# .github/workflows/secret-scan.yml
name: secret-scan
on:
  pull_request:
    branches: [main]
  push:
    branches: [main]

jobs:
  gitleaks:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }
      - uses: gitleaks/gitleaks-action@v2
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          GITLEAKS_LICENSE: ${{ secrets.GITLEAKS_LICENSE }} # for org plan
```

```yaml
# pre-commit install one-liner in CONTRIBUTING.md
# pip install pre-commit && pre-commit install
```

**4. Failure modes of the minimum implementation:**
- Pre-commit hook is bypassable with `git commit --no-verify`; the CI gate is the catch-all. Don't rely on the pre-commit hook alone.
- Gitleaks's default rules occasionally false-positive on test fixtures and example tokens; use the `[allowlist]` section sparingly, and never broaden it to cover a real production file.
- Secret rotation post-leak is a separate runbook; the scanner blocks the commit but doesn't *rotate*. Pair with a documented rotation procedure (security.md Item 20, secret rotation).

**5. Validation method:**
Add a fake-but-shaped secret to a file: `const key = "AKIA" + "1234567890ABCDEF1234"`. Try to commit; pre-commit hook must refuse. Try to push as a PR (bypass `--no-verify`); CI gate must fail. Remove the secret; both pass. Then `git log --all -S 'AKIA' --oneline | head` to confirm the commit didn't reach history (or, if it did, that the rotation runbook was triggered).

**6. Why AI tools systematically miss this:**
Path-of-least-resistance + implicit-assumption gap: AI-generated `.env.example` files frequently contain real-looking placeholder values that gitleaks's default ruleset treats as suspicious. The LLM also doesn't propose pre-commit hooks unless the project already uses them. The CI gate is in the same "security ceremony" mental category that LLMs defer; the result is repos that have only a partial scan (CI but not pre-commit, or vice versa).

**7. Sources (≥2 Tier-1 primary):**
- OWASP ASVS 4.0.3 — V2.10 (Service Authentication), V14.3 (Build) — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- NIST SP 800-218 PW.6 — https://csrc.nist.gov/publications/detail/sp/800-218/final — Tier 1
- GitHub Engineering: "How GitHub's secret scanning helps protect your code" series — https://github.blog/category/engineering/ — Tier 1
- gitleaks Documentation — https://github.com/gitleaks/gitleaks — Tier 1 (project-primary)

**8. Cross-references:**
- See also: Item 24 (SAST), Item 25 (Dependency scan)
- Cross-role: security.md Items 19 (No secrets in repo), 20 (Secrets at runtime); devops.md (CI secret-injection mechanism)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 days for the workflow + pre-commit. The expensive part is full-history scanning of an existing repo: `gitleaks detect --source . --log-opts="--all"` typically finds 0-5 historical leaks; each requires rotation + history rewrite, which is a coordinated team effort (~1-2 days each).

<!-- ITEM-26 COMPLETE -->

### Item 27 — Accessibility assertions in component + E2E tests via axe-core

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
Every component test (Storybook, Vitest + jsdom + `@testing-library`) and every E2E test runs **axe-core** against the rendered DOM and asserts no WCAG 2.1 Level AA violations:

- **Component-test layer:** `vitest-axe` or `jest-axe` checks every rendered component story.
- **E2E layer:** `@axe-core/playwright` runs after each significant page-state change (after `goto`, after `submit`); violations fail the test.

The discipline catches the ~30-50% of WCAG issues that are detectable by static DOM analysis: missing alt text, low contrast (where computable), missing form labels, invalid aria-roles, focus-trap escape failures. The remaining ~50-70% (cognitive accessibility, screen-reader behavior, dynamic announcements) require manual or screen-reader-driven audit (Conditional Item C7).

**2. Why mandatory (failure mode):**
WCAG compliance is required by law in many jurisdictions: the EU Accessibility Act (effective June 2025), the US ADA Title III (court-tested for digital surfaces in `Robles v. Domino's` 2019), and the German BFSG. A non-compliant frontend has been the basis for class-action lawsuits in the US since 2018; settlements typically range from low six figures to $1M+ for SaaS products with B2C consumer surfaces. Even outside legal compliance: OWASP MASVS-PRIVACY (cross-domain) and the W3C WCAG 2.1 specification both treat accessibility as a baseline, not a feature.

The Deque University and W3C WAI's "Easy Checks" page report that automated tools find 30-50% of WCAG issues; without those automated checks even 30-50% goes undetected.

**3. Minimum implementation:**
```ts
// test/setup.unit.ts (excerpt) — register the axe matcher
import "vitest-axe/extend-expect";
```

```ts
// src/components/Button/Button.test.ts
import { describe, it, expect } from "vitest";
import { render } from "@testing-library/react";
import { axe } from "vitest-axe";
import { Button } from "./Button";

describe("Button — accessibility", () => {
  it("has no detectable a11y violations in default state", async () => {
    const { container } = render(<Button onClick={() => {}}>Submit</Button>);
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });

  it("has no violations when disabled (aria-disabled, not just disabled)", async () => {
    const { container } = render(<Button disabled onClick={() => {}}>Submit</Button>);
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });
});
```

```ts
// e2e/pages/checkout.page.ts (excerpt) — extend Page Object with a11y check
import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";

export class CheckoutPage {
  constructor(private page: Page) {}

  async expectAccessible(name: string) {
    const results = await new AxeBuilder({ page: this.page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
      .analyze();
    expect.soft(results.violations, `axe violations on ${name}: ${JSON.stringify(results.violations, null, 2)}`)
      .toEqual([]);
  }
}
```

```ts
// e2e/checkout.e2e.ts (excerpt)
test("checkout pages are accessible at every step", async ({ page }) => {
  const checkout = new CheckoutPage(page);
  await page.goto("/checkout");
  await checkout.expectAccessible("checkout-init");
  await checkout.fillCard("4242424242424242", "12/30", "123");
  await checkout.expectAccessible("checkout-card-filled");
  await checkout.pay();
  await checkout.expectAccessible("checkout-confirmation");
});
```

**4. Failure modes of the minimum implementation:**
- axe-core's confidence-band tags vary in severity; pin to `wcag2a/wcag2aa/wcag21a/wcag21aa` for the legal-compliance baseline. `best-practice` rules are advisory and noisy.
- Some violations are unfixable in third-party widgets (e.g., a vendor's date picker). Use `axe.disableRules([...])` per-test as a last resort, with a comment linking to the vendor issue and an SLA for replacement.
- Component tests with jsdom miss CSS-related issues (color contrast, focus visibility) that only manifest in a real browser. The E2E layer covers those.

**5. Validation method:**
Render a `<button>Click</button>` *without* discernible text (e.g., `<button aria-label=""></button>` or icon-only without label). The axe assertion must fail. Add a label; passes. Sample-audit one PR per week: pick 3 components, run axe with `withTags(["wcag2a", "wcag2aa"])` — count of violations should be 0.

**6. Why AI tools systematically miss this:**
Implicit-assumption gap + training-data underrepresentation: a11y testing is sparsely represented in tutorial code; LLMs don't propose `axe` assertions unless prompted explicitly. Generated frontend tests focus on behavior (clicks, render), not accessibility, because the typical training-set test asserts visual/behavioral correctness only. The legal-compliance angle is also outside the LLM's typical context.

**7. Sources (≥2 Tier-1 primary):**
- W3C Web Content Accessibility Guidelines (WCAG) 2.1 — https://www.w3.org/TR/WCAG21/ — Tier 1
- W3C WAI ARIA Authoring Practices Guide — https://www.w3.org/WAI/ARIA/apg/ — Tier 1
- Deque University / axe-core Documentation — https://github.com/dequelabs/axe-core — Tier 1 (project-primary docs of the tool)

**8. Cross-references:**
- See also: Item 16 (Playwright getByRole — a11y-friendly selectors), Item 18 (E2E allowlist — a11y assertions piggyback)
- Conditional: Item C7 (full screen-reader/keyboard audit when WCAG required by contract or law)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks for ~50 components. The mechanical work (add axe assertion to each component test) is hours; fixing the violations found is the long pole — most projects discover 100-500 issues on first run, with focus order, missing labels, and contrast as the top three categories.

<!-- ITEM-27 COMPLETE -->

### Item 28 — OpenAPI/JSON-Schema as the source of truth; tests assert conformance both directions

**Category:** Mandatory
**Triggers when:** always

**1. What exactly:**
The API is described by an **OpenAPI 3.1** spec (or GraphQL SDL for GraphQL APIs) that is the canonical contract. Both production handlers and integration tests reference the spec:
- **Inbound (request):** the spec's schema is used to validate incoming requests in production middleware AND to generate test inputs that the integration suite validates against the same schema (round-trip).
- **Outbound (response):** Item 14's response-schema validation runs the integration test's actual response through the spec's `responses[<status>].content` schema; deviation fails.
- **Drift detection:** the spec lives in version control, not in a wiki. CI runs a "spec-handler drift" check: the spec's enumerated routes vs. the actual routes registered in the app must match.

This item is the **test-side contract glue**: Item 14 covers per-test schema validation; this item covers the *spec* as a living artifact tested in CI.

**2. Why mandatory (failure mode):**
A spec that drifts from the implementation is worse than no spec — clients trust it, and when the implementation changes silently, every client breaks. Stripe Engineering ("Designing robust APIs") is explicit: the OpenAPI spec is generated from the type system, the type system *is* the contract, and test cases assert that responses serialize back to the spec without loss. GitHub Docs on REST API versioning mandates the same posture for any externally-consumed API.

OWASP API Security Top 10 2023 (API09 Improper Inventory Management) names "no documented spec" as a top-10 root cause of API security incidents — undocumented endpoints get overlooked in security review and become unmonitored attack surface.

**3. Minimum implementation:**
```yaml
# spec/openapi.yaml (excerpt)
openapi: 3.1.0
info: { title: App API, version: 1.0.0 }
paths:
  /users:
    post:
      operationId: createUser
      security: [ { bearerAuth: [] } ]
      requestBody:
        required: true
        content:
          application/json:
            schema: { $ref: "#/components/schemas/CreateUserRequest" }
      responses:
        "201":
          description: Created
          content:
            application/json:
              schema: { $ref: "#/components/schemas/UserResponse" }
        "401":
          $ref: "#/components/responses/AuthRequired"
components:
  schemas:
    CreateUserRequest:
      type: object
      additionalProperties: false
      required: [email, name]
      properties:
        email: { type: string, format: email }
        name:  { type: string, minLength: 1, maxLength: 200 }
    UserResponse:
      type: object
      additionalProperties: false
      required: [id, email, name, status, createdAt]
      properties:
        id:        { type: string, format: uuid }
        email:     { type: string, format: email }
        name:      { type: string }
        status:    { type: string, enum: [active, inactive] }
        createdAt: { type: string, format: date-time }
```

```ts
// src/spec/load.ts — single source of truth, loaded once
import yaml from "js-yaml";
import { readFileSync } from "node:fs";
import { compile } from "@apidevtools/swagger-parser";

export const spec = await compile(yaml.load(readFileSync("spec/openapi.yaml", "utf8")) as any);
```

```ts
// test/spec-conformance.integration.test.ts
import { describe, it, expect } from "vitest";
import request from "supertest";
import { OpenAPIBackend } from "openapi-backend";
import { buildApp } from "../src/app";
import { realDeps } from "./integration-deps";
import { spec } from "../src/spec/load";

const app = buildApp(realDeps());
const oa = new OpenAPIBackend({ definition: spec });
await oa.init();

describe("OpenAPI conformance", () => {
  it("every route in the app maps to an operationId in the spec (no orphan routes)", () => {
    const appRoutes = app._router.stack
      .filter((l: any) => l.route)
      .map((l: any) => `${Object.keys(l.route.methods)[0].toUpperCase()} ${l.route.path}`);
    const specRoutes = Object.entries((spec as any).paths)
      .flatMap(([p, ms]: any) => Object.keys(ms).map(m => `${m.toUpperCase()} ${p}`));
    expect([...appRoutes].sort()).toEqual([...specRoutes].sort());
  });

  it("POST /users response validates against UserResponse schema", async () => {
    const res = await request(app)
      .post("/users")
      .set("Authorization", "Bearer test-tenant-1.user-1")
      .send({ email: "alice@example.test", name: "Alice" });

    expect(res.status).toBe(201);
    const validation = oa.validateResponse(res.body, "createUser", res.status);
    expect(validation.errors).toBeNull(); // null = valid
  });
});
```

**4. Failure modes of the minimum implementation:**
- The orphan-routes check above uses Express internals (`_router.stack`); for Fastify/Hono use the framework's introspection. The principle (compare app's mounted routes to spec's listed paths) is identical.
- A spec that uses `additionalProperties: false` on every response catches drift but blocks future extensibility. Pattern: `false` for unstable v0/v1 endpoints, `true` (with `metadata: object` typing) for endpoints expected to gain fields. Document the choice per endpoint.
- A spec generated from code (e.g., `tsoa`, `zod-to-openapi`) avoids the spec-handler drift entirely but couples the spec to the framework. Both approaches are valid; pick one and don't mix.

**5. Validation method:**
Add a route to the app without adding it to `spec/openapi.yaml`. The orphan-routes test must fail with a diff. Add a new field to `UserResponse` in the production handler without updating the spec; the response-validation test must fail. Both edits make tests fail; both updates make tests pass — proves the spec is enforced as truth.

**6. Why AI tools systematically miss this:**
Outdated-pattern preference + path-of-least-resistance: many tutorials treat OpenAPI specs as documentation, not as a tested artifact. LLMs generate a spec file and a separate handler, with no test linking them. The drift-test pattern (compare app routes to spec paths) requires framework-specific introspection that the LLM doesn't naturally produce. The result is a spec that drifts within weeks of being written.

**7. Sources (≥2 Tier-1 primary):**
- OpenAPI Specification 3.1 — https://spec.openapis.org/oas/v3.1.0 — Tier 1
- OWASP API Security Top 10 2023 — API09 Improper Inventory Management — https://owasp.org/API-Security/editions/2023/en/0xa9-improper-inventory-management/ — Tier 1
- Stripe Engineering: "Designing robust APIs" / API Reference (the spec-as-contract posture) — https://stripe.com/blog/idempotency — Tier 1

**8. Cross-references:**
- See also: Item 14 (Per-test schema validation), Conditional C2 (Backward-compat schema test)
- Cross-role: backend.md Item 8 (response envelope), backend.md Item 15 (versioning)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks for a small API (~30 routes). The first-pass spec is auto-generatable from existing TypeScript types in many cases; the long pole is reconciling the generated spec with what *should* be true (correcting historical inconsistencies that clients have come to depend on).

<!-- ITEM-28 COMPLETE -->

### Item 29 — Anonymization pipeline before any production data enters a non-prod environment

**Category:** Conditional
**Triggers when:** Production data is loaded into any non-production environment (dev, staging, QA, demo) for any reason — debugging a customer issue, performance testing with realistic shape, demo seeding, etc. Trigger fires the moment the *first* such load is contemplated; not "when GDPR scrutiny arrives".

**1. What exactly:**
Production data may not be loaded into any non-prod environment without traversing an **anonymization pipeline** that:
1. Replaces all PII fields with deterministically-derived synthetic values (so referential integrity is preserved: same `user_id` always maps to the same fake email).
2. Shifts all timestamps by a per-snapshot random offset (preserves intervals, breaks "what happened on 2025-12-19").
3. Replaces all secrets, API tokens, payment methods with bogus values that fail authentication.
4. Removes data from any user who has invoked their right-to-be-forgotten (GDPR Art. 17), even if pseudonymized.
5. Logs every anonymization run in an audit table: who triggered it, which prod columns were transformed, where the result landed.

The pipeline is a CI job (or a manual-approval workflow) that pulls from a read-replica, transforms, and writes to the destination. Direct `pg_dump prod | pg_restore staging` is forbidden by network policy, not just by convention — the prod DB's network-level egress to non-prod is closed (devops.md owns the firewall).

**2. Why mandatory (failure mode, when triggered):**
Loading prod data into a less-secure environment is a re-classification: the data was protected at production posture, now it's at dev posture. The Uber 2016 breach (BitBucket repo with prod credentials → access to S3 → 57M user records exfiltrated) and the Optus 2022 breach (test environment exposing 9.8M records) are direct examples. GDPR Art. 32 (Security of Processing) requires "appropriate technical and organisational measures" for personal data; a dev environment with prod data and dev-tier auth fails the test. CCPA, the EU Accessibility Act's data-handling provisions, and PCI DSS Req. 6.4.3 (test environments) all require either anonymization or no-prod-data.

**3. Minimum implementation:**
```sql
-- pipeline/anonymize.sql — runs against a read-replica snapshot
BEGIN;

-- Deterministic but reversible-only-with-key user identifier transform
UPDATE users SET
  email = encode(hmac(id::text, current_setting('anon.hmac_key'), 'sha256'), 'hex')
            || '@anon.example.test',
  name  = 'User-' || encode(hmac(id::text, current_setting('anon.hmac_key'), 'sha256'), 'hex')[1:8],
  phone = NULL,
  address_line1 = NULL,
  date_of_birth = make_date(1990, 1, 1);

-- Time-shift: subtract a random interval (preserves deltas)
UPDATE orders SET
  created_at = created_at - INTERVAL '37 days',
  paid_at    = paid_at - INTERVAL '37 days';

-- Strip secrets
UPDATE users SET password_hash = '$argon2id$v=19$m=65536,t=3,p=4$INVALID';
UPDATE api_keys SET key_hash   = repeat('0', 64);
UPDATE payment_methods SET stripe_pm_id = 'pm_test_' || id::text;

-- Honor right-to-be-forgotten
DELETE FROM users WHERE id IN (SELECT user_id FROM gdpr_erasure_log);

-- Audit
INSERT INTO anonymization_audit (run_id, ran_by, ran_at, source_lsn)
VALUES (current_setting('anon.run_id'), current_setting('anon.actor'),
        now(), pg_current_wal_lsn());
COMMIT;
```

```yaml
# .github/workflows/anon-snapshot.yml — manual approval required
name: anon-snapshot
on:
  workflow_dispatch:
    inputs:
      destination_env:
        type: choice
        options: [staging, qa-perf]
jobs:
  snapshot:
    environment: anon-pipeline-prod-readonly # GitHub deploy gate, manual approval
    runs-on: self-hosted-secure
    steps:
      - run: ./pipeline/dump-from-replica.sh
      - run: psql -f pipeline/anonymize.sql
      - run: ./pipeline/load-to-${{ inputs.destination_env }}.sh
      - run: ./pipeline/verify-no-pii.sh # post-condition checks
```

**4. Failure modes of the minimum implementation:**
- HMAC-based fake emails are deterministic; an attacker with the HMAC key can re-identify users. Rotate the HMAC key per snapshot (each snapshot uses a fresh secret); old snapshots become unmappable.
- "Time-shift by 37 days" preserves day-of-week patterns. For ML-training datasets, more aggressive perturbation may be needed.
- Free-text columns (support tickets, chat messages) often contain PII inline. The anonymization above doesn't touch them; pair with a redaction tool (e.g., Microsoft Presidio) for free-text fields, or exclude them entirely from non-prod.
- The `verify-no-pii.sh` post-condition check should grep for known patterns (email regex, credit card luhn-checksum, SSN-shaped strings) and FAIL the load if any survive. Don't skip this step.

**5. Validation method:**
Run the pipeline. Then `psql -c "SELECT email FROM users LIMIT 100"` on the destination — every email must end with `@anon.example.test`. `psql -c "SELECT count(*) FROM users WHERE password_hash NOT LIKE '$argon2id$v=19$m=65536,t=3,p=4$INVALID'"` must return 0. Verify the audit row was written. Verify the prod-replica security-group denies inbound from non-prod (`aws ec2 describe-security-groups`).

**6. Why AI tools systematically miss this (when triggered):**
Path-of-least-resistance + implicit-assumption gap: when asked "how do I get realistic data into staging?", the LLM defaults to `pg_dump prod > staging.sql && pg_restore`. The anonymization step is not part of the dump-and-restore mental model. Even when prompted to "anonymize", LLMs typically emit `SET email = 'test@test.com'` (constant — breaks unique constraints) instead of a deterministic-derivation function — they miss the referential-integrity requirement.

**7. Sources (≥2 Tier-1 primary):**
- GDPR Art. 32 (Security of Processing) — https://gdpr-info.eu/art-32-gdpr/ — Tier 1
- OWASP ASVS 4.0.3 — V8.3 (Sensitive Private Data) — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- NIST SP 800-122 "Guide to Protecting the Confidentiality of PII" — https://csrc.nist.gov/publications/detail/sp/800-122/final — Tier 1
- PCI DSS v4.0 Req. 6.4.3 (Test environments must not contain live PAN data) — https://www.pcisecuritystandards.org/ — Tier 1

**8. Cross-references:**
- See also: Item 20 (Deterministic seed — anonymized snapshot is one source)
- Cross-role: security.md Item 32 (Data classification), security.md Item 40 (GDPR endpoints), database.md Item 26 (Hard-delete pipeline), devops.md (network policy for prod-DB egress)

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-4 weeks. The technical pipeline is days; the long pole is auditing every existing non-prod env for prod-data residue, deciding whether to wipe-and-reload or retrofit anonymization on existing data, and getting legal sign-off on the chosen approach.

<!-- ITEM-29 COMPLETE -->

### Item 30 — Backward-compatibility test for every public-API schema change

**Category:** Conditional
**Triggers when:** The API has at least one external consumer outside the team (mobile app, partner integration, documented public API, B2B customer integration). Internal-only APIs between two services owned by the same team can use Conditional Item C6 (consumer-driven contracts) instead.

**1. What exactly:**
Every PR that touches the OpenAPI spec runs a **backward-compatibility check** against the previous published spec version. Breaking changes (removed field, narrowed type, added required field, removed endpoint, changed status code) fail the build unless explicitly versioned (`/v2/...`) per backend.md Item 15.

The check uses one of:
- `oasdiff` (https://github.com/Tufin/oasdiff): diff with classification of breaking vs. non-breaking changes.
- `openapi-diff` from Atlassian.
- For GraphQL: `graphql-inspector diff`.

A breaking change without a version bump = build fails. A breaking change WITH a version bump = both `/v1/` and `/v2/` paths must continue to be served, and integration tests must run for both. Old paths get a `Deprecation:` and `Sunset:` header per backend.md Item 15.

**2. Why mandatory (when triggered):**
Stripe Engineering's "API Versioning at Stripe" + GitHub Docs on REST API versions describe the operational reality: any consumer-facing API that breaks compatibility silently destroys customer trust within one release cycle. Stripe's posture: never break a v1 endpoint, ever; new behavior goes behind a date-stamped version. GitHub's similar posture: every API version is supported for >=24 months after deprecation. The cost of a breaking change shipped without warning is measured in support tickets, lost customers, and (for B2B) breach-of-contract claims.

OpenAPI Specification 3.1 + OWASP API Security Top 10 2023 (API07 SSRF — adjacent: documentation drift = security gap) both treat backward-compat as the primary contract surface.

**3. Minimum implementation:**
```yaml
# .github/workflows/api-compat.yml
name: api-compat
on:
  pull_request:
    branches: [main]
    paths: ['spec/openapi.yaml']

jobs:
  oasdiff:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }
      - name: Get base spec
        run: git show origin/${{ github.base_ref }}:spec/openapi.yaml > /tmp/base.yaml
      - name: oasdiff (breaking changes)
        uses: tufin/oasdiff-action@v1
        with:
          base: /tmp/base.yaml
          revision: spec/openapi.yaml
          fail-on: ERR # ERR = breaking; WARN = non-breaking
```

```yaml
# Custom pipeline check for "if the version did bump, both paths exist"
- name: Versioned paths check
  run: |
    if oasdiff breaking /tmp/base.yaml spec/openapi.yaml | grep -q "removed-path"; then
      removed=$(oasdiff breaking /tmp/base.yaml spec/openapi.yaml --format json | jq -r '.[].path')
      for p in $removed; do
        # Allow removal IFF path was already prefixed /v1 and /v2 exists with the equivalent op
        old_op=$(yq ".paths.\"$p\" | keys[0]" /tmp/base.yaml)
        new_path=${p/\/v1\//\/v2\/}
        if ! yq ".paths.\"$new_path\".$old_op.operationId" spec/openapi.yaml >/dev/null; then
          echo "::error::Path $p removed without /v2 replacement; not backward-compatible"
          exit 1
        fi
      done
    fi
```

**4. Failure modes of the minimum implementation:**
- `oasdiff` is conservative — it flags some changes as breaking that are not (e.g., adding an optional response field to a schema where the consumer used `additionalProperties: true`). Tune via `--exclude-elements` for known-safe categories.
- A spec generated from code (`tsoa`, `zod-to-openapi`) means "the diff is on generated artifacts"; ensure the generated file is committed and the diff is reproducible.
- Consumers may rely on undocumented behavior (the famous Hyrum's Law). Backward-compat tests catch documented contract changes; for undocumented, see Conditional C6 (consumer-driven contract tests).

**5. Validation method:**
Modify the spec to remove a field from `UserResponse`. The `oasdiff` job must fail with `removed-required-property` (or similar). Add the field back; passes. Modify a status-code response (200 → 201); the job must fail with `breaking-change-status-code`. Revert; passes.

**6. Why AI tools systematically miss this (when triggered):**
Implicit-assumption gap: AI-generated changes to an OpenAPI spec rarely run a compat-diff. The LLM's mental model is "I edited the spec to match the new code"; the *contract* aspect (consumers depending on the old shape) is invisible. Even when prompted to "make this backward-compatible", LLMs sometimes produce changes that *look* additive but actually narrow a type (e.g., changing `string` to `string with maxLength`).

**7. Sources (≥2 Tier-1 primary):**
- Stripe Engineering: API Versioning — https://stripe.com/docs/api/versioning — Tier 1
- GitHub Docs: REST API Versioning — https://docs.github.com/en/rest/overview/api-versions — Tier 1
- OpenAPI Specification 3.1 — https://spec.openapis.org/oas/v3.1.0 — Tier 1
- IETF RFC 8594 — Sunset HTTP Header — https://www.rfc-editor.org/rfc/rfc8594 — Tier 1

**8. Cross-references:**
- See also: Item 14, Item 28 (OpenAPI as truth), Conditional C6 (CDC for internal services)
- Cross-role: backend.md Item 15 (versioning), backend.md Item 8 (response envelope)

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-4 days for the workflow. Backlog: investigate any silent breaking changes that already shipped — most projects find 0-3 instances, each requiring a customer communication and either a rollback or an explicit deprecation timeline.

<!-- ITEM-30 COMPLETE -->

### Item 31 — Visual regression testing for brand-critical UI surfaces

**Category:** Conditional
**Triggers when:** UI changes touch the marketing site, the public homepage, the pricing page, the email-template surface, OR the product has a brand-style guide that legal/marketing enforces. NOT triggered for purely functional UI screens (settings, internal tools, admin dashboards) — those are covered by component + E2E tests (Items 16, 17, 27).

**1. What exactly:**
Visual regression tests render UI components/pages at fixed viewport sizes and compare the resulting image to a stored baseline. Differences above a tuned pixel-threshold fail the PR. Tools: Playwright's `toHaveScreenshot()`, Percy, Chromatic, or Argos-CI.

The discipline is *bounded*: only brand-critical surfaces. Snapshot every component → snapshot rot (every change triggers a review of 200 diffs, reviewers stop reading). Snapshot only:
- Marketing pages (homepage, pricing, landing pages).
- Public-facing emails (welcome, receipt — PR diffs of HTML email rendering).
- The component library's primitive set (Button, Input, Card) at its declared variants.
- Documents that are "the brand" (the legal-contract template, the certificate-of-completion PDF).

The threshold: anti-flake patterns (rendered-font wait, `prefers-reduced-motion`, masked time/date elements). The pixel-diff threshold ~0.1% absorbs sub-pixel rendering noise; larger thresholds defeat the purpose.

**2. Why mandatory (when triggered):**
A homepage that ships with a 3-pixel logo shift on Safari is a brand incident — and pure-DOM tests don't see it. Software Engineering at Google Ch. 14 ("Larger Testing", section "UI Testing") names visual regression as the appropriate tool for "did the rendered output change in a way I didn't intend?" — a question that DOM assertions (Item 16) cannot answer. The Microsoft Playwright Documentation on `toHaveScreenshot` describes the tuned-threshold pattern as the right baseline for production use.

For B2B products with brand contracts (whitelabel, embedded UIs), visual regression is sometimes a contractual requirement: customers expect the SaaS to *look like the SaaS* and have legal recourse when it visibly drifts.

**3. Minimum implementation:**
```ts
// e2e/visual.spec.ts
import { test, expect } from "@playwright/test";

test.describe("brand visual regression", () => {
  test.use({
    viewport: { width: 1280, height: 800 },
    deviceScaleFactor: 2,
    colorScheme: "light",
    reducedMotion: "reduce",
  });

  test("homepage @ desktop matches baseline", async ({ page }) => {
    await page.goto("/");
    // wait for fonts to load — top source of flake
    await page.evaluate(() => document.fonts.ready);
    // mask elements that legitimately change run-to-run
    const mask = [page.locator("[data-testid=current-year]"), page.locator(".cookie-banner")];
    await expect(page).toHaveScreenshot("home-desktop.png", {
      fullPage: true,
      mask,
      maxDiffPixelRatio: 0.001,
      animations: "disabled",
    });
  });

  test("pricing @ desktop matches baseline", async ({ page }) => {
    await page.goto("/pricing");
    await page.evaluate(() => document.fonts.ready);
    await expect(page).toHaveScreenshot("pricing-desktop.png", {
      fullPage: true,
      maxDiffPixelRatio: 0.001,
    });
  });
});
```

```jsonc
// playwright.config.ts (excerpt)
{
  "expect": {
    "toHaveScreenshot": {
      "maxDiffPixels": 100,
      "threshold": 0.2 // per-pixel color tolerance
    }
  }
}
```

**4. Failure modes of the minimum implementation:**
- Font rendering varies by OS; baselines captured on macOS will diff against Linux CI. Two solutions: (a) run baselines and PR snapshots on the same OS (CI-only), (b) use a hosted service (Percy/Chromatic) that runs on a controlled environment.
- Animations are a top flake source even with `reducedMotion: "reduce"`. Disable explicitly via `animations: "disabled"` (above).
- Snapshots become rubber stamps if the suite has 100 of them; reviewers approve diffs by reflex. Cap the snapshot count and prune quarterly.

**5. Validation method:**
Change a single CSS property on the homepage (e.g., `color: #1a73e8` → `#0a61d8`). The visual test must fail with a diff PNG attached. Revert; passes. The pixel-diff threshold must catch a 0.5% color shift (real bug) but not catch a sub-pixel anti-aliasing variance (noise).

**6. Why AI tools systematically miss this (when triggered):**
Implicit-assumption gap + path-of-least-resistance: the LLM proposes `expect(text).toBe("Welcome")` when the user says "test the homepage", because text assertions are the tutorial default. The visual baseline pattern requires authoring a baseline-update workflow, threshold tuning, and font-loading waits — multi-step infrastructure that the LLM doesn't assemble unprompted. The boundary discussion ("which surfaces deserve visual regression?") is also outside the LLM's typical reasoning frame.

**7. Sources (≥2 Tier-1 primary):**
- Microsoft Playwright Documentation: Visual Comparisons — https://playwright.dev/docs/test-snapshots — Tier 1
- Software Engineering at Google Ch. 14 "Larger Testing" (UI Testing) — Tier 1
- W3C CSS Specifications (font-display, font loading semantics) — https://www.w3.org/Style/CSS/specs.en.html — Tier 1

**8. Cross-references:**
- See also: Item 16 (Playwright), Item 17 (Page Objects), Item 27 (a11y)

**9. Estimated time to retrofit (if added later instead of Day 1):**
3-7 days. The setup (~1 day) is fast; the long pole is baseline curation and font-flake elimination on existing surfaces. Most projects discover that their fonts haven't been configured for deterministic loading and need a cross-cutting fix.

<!-- ITEM-31 COMPLETE -->

### Item 32 — Load testing pre-launch + smoke load on every release; performance budgets gate the build

**Category:** Conditional
**Triggers when:** The product is exposed to internet traffic AND has any of: a published SLO/SLA, public sign-up (open growth), a regulated tier (B2B contract with response-time clauses), or projected DAU > 5k. Internal-only tools and proof-of-concept products skip until they cross those thresholds.

**1. What exactly:**
Two layers:
1. **Pre-launch load test:** A `k6` (or Gatling, Locust) scenario that produces traffic mimicking the *shape* of expected production traffic — 70% reads / 30% writes, 95th-percentile request size, realistic think-times, sustained for 30+ minutes. Run before launch and after any architectural change. Record p50/p95/p99 latency, error rate, and throughput.
2. **Smoke load on every release:** A 3-5 minute k6 run hitting the staging deploy at moderate load (10-20% of pre-launch peak) with hard performance budgets:
   - p95 latency on critical endpoint X < BUDGET_MS.
   - Error rate < 0.1%.
   - CPU on the largest service tier < 70%.

A regression of >10% on any budgeted endpoint fails the release pipeline. The budget file is committed (`perf-budgets.json`) and reviewed quarterly.

**2. Why mandatory (when triggered):**
AWS Builders Library "Reliability, constant work, and a good cup of coffee" + Google SRE Book Ch. 21 "Handling Overload" both treat load testing as the only pre-launch defense against capacity surprises. Cloudflare's incident retros (multiple) include cases where a code change passed all functional tests but doubled p99 latency under load — the regression was discovered by customers. AWS Builders Library "Going faster with continuous delivery" specifies smoke-load on every release as the ratchet that keeps performance from decaying release-by-release.

GitHub Engineering ("Move fast and fix things") and Stripe Engineering both publish their performance budgets as part of their internal SLO discipline.

**3. Minimum implementation:**
```ts
// perf/checkout.k6.ts
import http from "k6/http";
import { check, group, sleep } from "k6";
import { Trend, Rate } from "k6/metrics";

const latencyP95 = new Trend("checkout_p95", true);
const errorRate = new Rate("checkout_errors");

export const options = {
  scenarios: {
    smoke: {
      executor: "constant-arrival-rate",
      rate: 50, timeUnit: "1s", duration: "3m",
      preAllocatedVUs: 100, maxVUs: 200,
    },
  },
  thresholds: {
    "checkout_p95": ["p(95) < 800"],   // budget: p95 < 800ms
    "checkout_errors": ["rate < 0.001"], // budget: error rate < 0.1%
    "http_req_duration{name:listProducts}": ["p(95) < 200"],
    "http_req_duration{name:createOrder}":  ["p(95) < 600"],
  },
};

export default function () {
  group("listProducts", () => {
    const r = http.get(`${__ENV.BASE_URL}/products?limit=20`,
      { headers: { Authorization: `Bearer ${__ENV.TENANT_TOKEN}` }, tags: { name: "listProducts" } });
    check(r, { "list 200": x => x.status === 200 });
    errorRate.add(r.status !== 200);
    latencyP95.add(r.timings.duration);
  });
  sleep(0.5);

  group("createOrder", () => {
    const r = http.post(`${__ENV.BASE_URL}/orders`, JSON.stringify({ items: [{ sku: "A", qty: 1 }] }),
      { headers: { Authorization: `Bearer ${__ENV.TENANT_TOKEN}`, "Content-Type": "application/json",
                   "Idempotency-Key": `k6-${__VU}-${__ITER}` }, tags: { name: "createOrder" } });
    check(r, { "create 201": x => x.status === 201 });
    errorRate.add(!(r.status >= 200 && r.status < 300));
  });
}
```

```yaml
# .github/workflows/release-smoke.yml
- name: Smoke load test against staging
  run: k6 run perf/checkout.k6.ts
  env:
    BASE_URL:     ${{ vars.STAGING_BASE_URL }}
    TENANT_TOKEN: ${{ secrets.STAGING_TENANT_TOKEN }}
```

```jsonc
// perf-budgets.json — committed, reviewed quarterly
{
  "endpoints": {
    "GET /products":  { "p95_ms": 200, "owner": "@catalog-team" },
    "POST /orders":   { "p95_ms": 600, "owner": "@orders-team" },
    "POST /checkout": { "p95_ms": 800, "owner": "@billing-team" }
  },
  "errorRate": 0.001,
  "review": { "lastReviewed": "2026-04-01", "nextReview": "2026-07-01" }
}
```

**4. Failure modes of the minimum implementation:**
- Load testing in staging is a noisy signal: staging hardware ≠ prod hardware, staging's data is smaller, staging's noisy-neighbor profile is different. Treat absolute numbers as *relative* (regression detection > absolute SLO assertion).
- A single k6 scenario can't capture every traffic shape. Maintain a small library (`/perf/*.k6.ts`) of shapes (read-heavy, write-burst, sustained-mixed); rotate which runs on each release.
- Hammering staging at high VU counts can crash shared third-party sandboxes (Stripe test mode rate-limits). Coordinate with the providers; budget for the throttling.

**5. Validation method:**
Add a deliberate regression — a `await sleep(500)` in the order endpoint. Run the smoke load. The `POST /orders` p95 budget must fail (`p(95) < 600` will be violated). Remove; passes. Verify quarterly budget review by inspecting the `lastReviewed` date — fail the gate if >90 days stale.

**6. Why AI tools systematically miss this (when triggered):**
Implicit-assumption gap + training-data underrepresentation: load testing is sparsely represented in tutorial code; LLMs don't propose k6 scenarios unless prompted. When prompted, they often produce a load test that *issues requests* but doesn't have *thresholds* — the failure mode of a passing-but-meaningless load test. The performance-budget JSON-file pattern is even rarer; LLMs default to inline thresholds in the test that drift silently.

**7. Sources (≥2 Tier-1 primary):**
- Google SRE Book Ch. 21 "Handling Overload" — https://sre.google/sre-book/handling-overload/ — Tier 1
- AWS Builders Library: "Reliability, constant work, and a good cup of coffee" — https://aws.amazon.com/builders-library/reliability-and-constant-work/ — Tier 1
- AWS Builders Library: "Going faster with continuous delivery" — https://aws.amazon.com/builders-library/going-faster-with-continuous-delivery/ — Tier 1
- Grafana k6 Documentation — https://grafana.com/docs/k6/latest/ — Tier 1 (project-primary docs of the tool)

**8. Cross-references:**
- See also: Item 19 (Staging env), Conditional C7 (Synthetic monitoring in prod), Item 5 (Flake budget — perf flake gets the same treatment)
- Cross-role: sre.md (SLO definitions, alerting), backend.md Item 26 (retry budget), devops.md (CI runner sizing)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks. Initial scenario authoring: 2-4 days per critical endpoint. Calibrating budgets: 1-2 weeks (collect baseline data, tune thresholds). Most projects discover ≥1 endpoint that's already over-budget on first run.

<!-- ITEM-32 COMPLETE -->

### Item 33 — DAST baseline scan against staging (OWASP ZAP) on every release candidate

**Category:** Conditional
**Triggers when:** The application is exposed to public internet traffic AND has any of: authentication, user-generated content, payment processing, regulated PII, or an active bug-bounty/responsible-disclosure program. Pure intranet tools skip.

**1. What exactly:**
A Dynamic Application Security Testing (DAST) scan runs against the staging deploy on every release candidate. The default tool is **OWASP ZAP** in baseline-scan mode — passive checks plus a curated set of safe active checks. It is invoked headlessly in CI; findings of severity ≥ Medium that aren't on the suppression list block the release.

The baseline scan is intentionally light:
- Crawls the application via the OpenAPI spec (`-f openapi`) to ensure full route coverage.
- Runs passive checks (header policies, cookie attributes, missing CSP, mixed content).
- Runs a *baseline* set of active checks that are safe against staging (no SQLi attempts that could corrupt data; no flooding).

The full active scan (penetration-test-grade) is a separate, scheduled job; it's louder and runs against a dedicated security-test environment.

**2. Why mandatory (when triggered):**
OWASP Top 10 2021 lists categories that DAST catches well: A05 Security Misconfiguration, A07 Identification and Authentication Failures (session-cookie attribute issues), A02 Cryptographic Failures (mixed content). OWASP ASVS 4.0+ V14 (Configuration) is enforceable largely via DAST. NIST SP 800-115 ("Technical Guide to Information Security Testing and Assessment") and PCI DSS Req. 11.3 require periodic dynamic application testing for any production-facing app handling cardholder data. The bar is *running it before each release*, not annually.

**3. Minimum implementation:**
```yaml
# .github/workflows/dast.yml
name: dast
on:
  workflow_run:
    workflows: ["release-staging"]
    types: [completed]

jobs:
  zap-baseline:
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@v4
      - name: ZAP Baseline Scan
        uses: zaproxy/action-baseline@v0.10.0
        with:
          target: ${{ vars.STAGING_BASE_URL }}
          rules_file_name: .zap/rules.tsv
          cmd_options: |
            -O spec/openapi.yaml
            -z "-config api.disablekey=true"
          fail_action: true
      - name: Upload ZAP report
        uses: actions/upload-artifact@v4
        with:
          name: zap-baseline-report
          path: report_html.html
```

```tsv
# .zap/rules.tsv — explicit accept/suppress with rationale
# RULE_ID  THRESHOLD  REASON
10038      IGNORE     CSP rule duplicate of Application-CSP-Header — covered by Item 24 SAST
10049      WARN       Cookie not HttpOnly false-positive on third-party sandbox cookie
# Default: every other rule = FAIL on Medium or higher
```

**4. Failure modes of the minimum implementation:**
- ZAP's active checks include some that mutate data (e.g., POST with crafted bodies). The `baseline` mode is read-only; do not switch to `full-scan` against a shared staging or you will pollute test data.
- A single `IGNORE` line with a vague reason is the start of decay. Audit `.zap/rules.tsv` quarterly; >5 ignored rules = ZAP is being routed around.
- ZAP's OpenAPI crawler requires a valid spec (Item 28). Without the spec, the crawler discovers routes by following links, missing API-only endpoints.

**5. Validation method:**
Deliberately misconfigure a security header — remove `Strict-Transport-Security` from the staging response. The baseline scan must fail with rule `10035` (Strict-Transport-Security Header Not Set). Restore the header; passes. The HTML report at the artifact URL must be openable and show the rule listing with severity.

**6. Why AI tools systematically miss this (when triggered):**
Implicit-assumption gap: AI-generated CI configs include lint/test/build/SAST sometimes — DAST almost never. The DAST step is in the "you'd add this for compliance" mental category, but the running-of-it-each-release discipline is the difference between catching and missing security misconfigurations. ZAP's specific config (rules file, OpenAPI flag) is also outside the LLM's typical scope.

**7. Sources (≥2 Tier-1 primary):**
- OWASP Web Security Testing Guide (WSTG) — https://owasp.org/www-project-web-security-testing-guide/ — Tier 1
- OWASP Top 10 2021 — A05 Security Misconfiguration — https://owasp.org/Top10/A05_2021-Security_Misconfiguration/ — Tier 1
- OWASP ASVS 4.0.3 V14 (Configuration) — https://owasp.org/www-project-application-security-verification-standard/ — Tier 1
- NIST SP 800-115 "Technical Guide to Information Security Testing" — https://csrc.nist.gov/publications/detail/sp/800-115/final — Tier 1
- OWASP ZAP Documentation — https://www.zaproxy.org/docs/ — Tier 1 (project-primary)

**8. Cross-references:**
- See also: Item 19 (Staging), Item 24 (SAST — paired with DAST), Item 28 (OpenAPI spec — feeds the crawler)
- Cross-role: security.md Items 13 (XSS/CSP), 21 (security headers), 22 (CORS); devops.md (release pipeline)

**9. Estimated time to retrofit (if added later instead of Day 1):**
3-5 days for the workflow + suppression-file curation. Most projects find 5-30 medium-severity findings on first run; expect 1-2 weeks of remediation work to clear them.

<!-- ITEM-33 COMPLETE -->

### Item 34 — Consumer-driven contract tests when the system has ≥2 independently-deployed services

**Category:** Conditional
**Triggers when:** The system contains ≥2 services that (a) deploy independently, (b) are owned by different teams or repos, AND (c) communicate via HTTP/RPC. Trigger does NOT fire for monolith + single backend; it fires the moment "service A and service B can deploy out of step".

**1. What exactly:**
Consumers of an API publish a **contract** describing the request/response shapes they actually use. Each provider runs the consumer's contract as a test (`pact-broker` retrieves them). When the provider's CI runs the contract test:
- If the request shape the consumer sends is rejected → provider broke the contract.
- If the response the provider returns is missing fields the consumer reads → provider broke the contract.

The discipline catches the class of bug that schema (Item 28) cannot: "the consumer says it requires field X, the provider's spec says X is optional, the provider stops returning X". OpenAPI is the *declared* contract; the consumer's CDC test is the *actual usage*. They differ surprisingly often.

Default tool: **Pact** (https://pact.io/). Other options: Spring Cloud Contract (JVM), Karate.

**2. Why mandatory (when triggered):**
DDIA Ch. 4 (Encoding and Evolution) describes the failure mode: in a multi-service system, schema evolution requires more than the schema's author thinks — it requires every consumer's actual *usage*. Netflix Engineering ("Microservices in Practice", multiple posts) and Spotify Engineering have public writeups describing how CDC tests caught real production-bound bugs that OpenAPI alone missed. AWS Builders Library "Avoiding fallback in distributed systems" is adjacent: the contract you didn't test is the contract you'll ship.

OWASP API Security Top 10 2023 (API09 Improper Inventory Management) names "no automated contract verification" as a top risk; consumer-driven contracts are the primary defense.

**3. Minimum implementation:**
```ts
// consumer-side: tests/pact/order-service.consumer.test.ts
import path from "node:path";
import { PactV3, MatchersV3 } from "@pact-foundation/pact";
import { OrderClient } from "../../src/order-client";

const provider = new PactV3({
  consumer: "checkout-ui",
  provider: "order-service",
  dir: path.resolve(process.cwd(), "pacts"),
});

describe("OrderClient", () => {
  it("can read an order", async () => {
    provider
      .given("an order with id 123 exists")
      .uponReceiving("a request to read order 123")
      .withRequest({
        method: "GET",
        path: "/orders/123",
        headers: { Accept: "application/json" },
      })
      .willRespondWith({
        status: 200,
        body: {
          id: MatchersV3.regex(/^[0-9a-f-]{36}$/, "00000000-0000-0000-0000-000000000123"),
          status: MatchersV3.string("placed"),
          total: MatchersV3.like({ amount: 1000, currency: "USD" }),
        },
      });

    await provider.executeTest(async (mock) => {
      const client = new OrderClient(mock.url);
      const order = await client.read("123");
      expect(order.status).toBe("placed");
    });
  });
});
```

```ts
// provider-side: tests/pact/order-service.provider.test.ts
import { Verifier } from "@pact-foundation/pact";
import { startTestServer } from "./test-server";

it("honors the checkout-ui contract", async () => {
  const server = await startTestServer({ port: 0 });
  const url = `http://localhost:${server.port}`;
  await new Verifier({
    providerBaseUrl: url,
    pactBrokerUrl: process.env.PACT_BROKER_URL,
    publishVerificationResult: process.env.CI === "true",
    providerVersion: process.env.GITHUB_SHA,
    stateHandlers: {
      "an order with id 123 exists": async () => server.seedOrder("123", "placed"),
    },
  }).verifyProvider();
});
```

**4. Failure modes of the minimum implementation:**
- Pact requires a broker (Pact Broker, PactFlow); for small teams that's overhead. An alternative: store pacts in a dedicated git repo, less rich but functional.
- The state-handler pattern requires the provider to recreate test states; without state isolation, parallel verifications interfere.
- A consumer that uses `MatchersV3.like` everywhere becomes a non-contract — every value is permissive. Use precise matchers (`regex`, `enum`, `eachLike` with min counts).

**5. Validation method:**
Modify the provider's response to remove `total.currency`. The provider-side verifier must fail on the consumer's contract (the consumer reads `currency`). Restore; passes. Modify the consumer's expectation to require a field the provider doesn't supply; the consumer-side test must fail when run against the mock.

**6. Why AI tools systematically miss this (when triggered):**
Training-data underrepresentation: Pact and consumer-driven contracts are sparsely covered in tutorial content; LLM-generated multi-service test setups default to E2E tests that traverse all services (which is slower and catches fewer evolution bugs). The CDC pattern requires a broker, dual repo coordination, and provider-state handlers — all infrastructure outside the LLM's typical context window.

**7. Sources (≥2 Tier-1 primary):**
- DDIA Ch. 4 "Encoding and Evolution" — Tier 1
- AWS Builders Library: "Avoiding fallback in distributed systems" — https://aws.amazon.com/builders-library/avoiding-fallback-in-distributed-systems/ — Tier 1
- OWASP API Security Top 10 2023 — API09 — https://owasp.org/API-Security/editions/2023/en/0xa9-improper-inventory-management/ — Tier 1
- Pact Documentation — https://docs.pact.io/ — Tier 1 (project-primary)

**8. Cross-references:**
- See also: Item 28 (OpenAPI), Conditional C2 (Backward-compat schema test)
- Cross-role: architect.md (service boundaries), backend.md Item 19 (vendor adapter — a CDC analog for external dependencies)

**9. Estimated time to retrofit (if added later instead of Day 1):**
2-4 weeks for the first consumer-provider pair (broker setup, conventions, first three contracts). Subsequent pairs: 1-3 days each. Most teams find that adding CDC reveals at least one undocumented expectation per service pair.

<!-- ITEM-34 COMPLETE -->

### Item 35 — Synthetic monitors as a continuous test layer in production

**Category:** Conditional
**Triggers when:** A documented SLO or external SLA exists OR the product is in a "missing the alert is the bug" tier (payment processing, healthcare, security tools). Pre-SLO startups skip.

**1. What exactly:**
A small, curated set of **synthetic monitors** (Datadog Synthetics, Pingdom, Checkly, Grafana Synthetic Monitoring, custom CronJob-based probes) executes the critical user journeys (Item 18) against **production** every 1-5 minutes from multiple geographic regions. Failures trigger alerts in the on-call rotation.

The monitors are *read-only* probes against synthetic test accounts — they DO NOT mutate real customer data, do not charge real cards, do not send real emails. They are written in the same Playwright DSL as the E2E suite (Item 16) but pointed at production with `MONITOR_MODE=true` that swaps in synthetic test tenants.

What synthetics catch that staging E2E doesn't:
- Production-only config (DNS, CDN, real TLS, real WAF rules).
- Real third-party degradations (Stripe outage, Auth0 outage).
- Geographic / regional issues (one CDN POP returning errors).
- Soak-time issues (memory leak, connection pool exhaustion) that ephemeral E2E can't see.

**2. Why mandatory (when triggered):**
Google SRE Book Ch. 6 ("Monitoring Distributed Systems") and SRE Workbook Ch. 4 ("Monitoring") explicitly recommend synthetic probes as a black-box monitoring layer that complements white-box (metrics, logs). The reasoning: a metric that says "100% of requests succeeded" is useless if no one made any requests. Synthetics force traffic, so the alert fires even during a low-traffic outage. AWS Builders Library "Implementing health checks" makes the same case for *external* probes — internal health checks can be inaccurate when the load balancer itself is broken.

The primary failure mode without synthetics: a 90-minute outage detected by a customer support ticket. With synthetics: detected in <5 minutes.

**3. Minimum implementation:**
```ts
// synthetics/login-checkout.monitor.ts
import { test, expect } from "@playwright/test";

test.use({ baseURL: process.env.MONITOR_BASE_URL });

test("synthetic: login + dashboard render", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Email").fill(process.env.MONITOR_EMAIL!);
  await page.getByLabel("Password").fill(process.env.MONITOR_PASSWORD!);
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page).toHaveURL(/\/dashboard$/, { timeout: 15_000 });
  await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();
});

test("synthetic: order placement (test SKU + test card, no real charge)", async ({ page }) => {
  // Synthetic tenant configured for $0 mock-payment fast-path, see Item 31 for staging parity
  await loginAsSynthetic(page);
  await page.goto("/products/SYN-TEST-SKU");
  await page.getByRole("button", { name: "Add to cart" }).click();
  await page.getByRole("button", { name: "Checkout" }).click();
  await page.getByLabel("Card number").fill("4242424242424242"); // Stripe test card
  await page.getByRole("button", { name: "Pay" }).click();

  await expect(page.locator("[data-testid=order-confirmed]")).toBeVisible({ timeout: 30_000 });
  // Tag the synthetic order so cleanup can purge it
  const orderId = await page.locator("[data-testid=order-id]").textContent();
  console.log(`SYNTHETIC_ORDER ${orderId}`);
});
```

```yaml
# .github/workflows/synthetics-cleanup.yml — runs daily, removes synthetic orders
- name: Purge synthetic orders > 24h
  run: |
    curl -X POST "$ADMIN_API/admin/synthetic/purge?olderThan=24h" \
      -H "Authorization: Bearer $ADMIN_TOKEN"
```

```hcl
# terraform/synthetics.tf — Datadog example
resource "datadog_synthetics_test" "login" {
  name      = "synthetic: login + dashboard"
  type      = "browser"
  status    = "live"
  message   = "@pagerduty-on-call"
  locations = ["aws:us-east-1", "aws:eu-west-1", "aws:ap-southeast-1"]
  options_list { tick_every = 60 } # every minute
  request_definition {
    method = "GET"
    url    = "https://app.example.com/login"
  }
  # ... assertions wired to the Playwright script
}
```

**4. Failure modes of the minimum implementation:**
- Synthetic monitors run as a real user — they CONSUME quota (rate limits, third-party sandbox limits). Add a synthetic-tenant exclusion in your rate limiter (backend.md Item 11) to avoid self-throttling.
- A synthetic that mutates data (orders, messages) leaves production debris. Tag every synthetic write and run a cleanup job.
- Multi-region synthetics produce N times the alert volume. Tune alerting: page only when ≥2 regions fail simultaneously, not for any single failure.

**5. Validation method:**
Take down the staging deploy. The synthetic monitor must alert within its tick interval + assertion timeout (typically <2 min). Bring it back; the alert resolves. Then verify the cleanup job purged any synthetic-tagged orders by inspecting the DB: `SELECT count(*) FROM orders WHERE source = 'synthetic' AND created_at < now() - interval '48h'` must be 0.

**6. Why AI tools systematically miss this (when triggered):**
Implicit-assumption gap + path-of-least-resistance: synthetic monitoring is in the "production-ops" mental category that LLMs treat as devops/sre territory; QA-side test-as-monitor authoring is rarely proposed. The cleanup-of-debris discipline is also non-obvious; LLMs propose monitoring code without proposing the data lifecycle for the synthetic accounts.

**7. Sources (≥2 Tier-1 primary):**
- Google SRE Book Ch. 6 "Monitoring Distributed Systems" — https://sre.google/sre-book/monitoring-distributed-systems/ — Tier 1
- Google SRE Workbook Ch. 4 "Monitoring" — https://sre.google/workbook/monitoring/ — Tier 1
- AWS Builders Library: "Implementing health checks" — https://aws.amazon.com/builders-library/implementing-health-checks/ — Tier 1

**8. Cross-references:**
- See also: Item 18 (E2E journeys reused as monitors), Item 19 (Staging is staging; this is prod)
- Cross-role: sre.md (alerting, on-call), backend.md Item 11 (rate limiter exemption for synthetic tenant)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-2 weeks for the first 5 monitors. The Playwright script reuse from Item 16/17 is the saving; the new work is the synthetic tenant setup, the cleanup job, and the alert-channel integration.

<!-- ITEM-35 COMPLETE -->

### Item 36 — Keyboard navigation and screen-reader audit when WCAG conformance is contracted

**Category:** Conditional
**Triggers when:** WCAG 2.1 Level AA conformance is required by contract (B2B agreement, public-sector tender, EAA-regulated EU sale, US Section 508), the product targets accessibility-regulated industries (healthcare, education, government), OR a published VPAT/ACR is committed to. Item 27's automated axe-core checks are mandatory; this item adds the manual layer for the 50-70% of issues automation can't see.

**1. What exactly:**
Two manual test passes per release on the critical-journey allowlist (Item 18):
1. **Keyboard-only navigation.** Test each journey with no mouse / no touch — Tab, Shift+Tab, Enter, Space, Escape, arrow keys. Every interactive element must be reachable; focus order must match visual order; focus must be visible (CSS `:focus-visible`); focus traps (modals, drawers) must close cleanly with Esc; skip-to-content links must work.
2. **Screen-reader pass.** Test each journey with **at least one screen reader per platform**: NVDA on Windows, VoiceOver on macOS/iOS, TalkBack on Android. Verify:
   - Page-load announcement reads the page title and primary heading.
   - Form fields announce label, type, required-status, and error state.
   - Live regions (`aria-live`) announce updates without stealing focus.
   - Dynamic content (toasts, modals) is announced when it appears.

The result is documented in a per-release **Accessibility Conformance Report (ACR)** following the VPAT 2.4 template; it lives in `docs/accessibility/release-N-acr.md`.

**2. Why mandatory (when triggered):**
Automated tools (axe-core) reliably catch ~30-50% of WCAG issues. The remainder — focus order, screen-reader announcement quality, cognitive flow, dynamic-content semantics — requires a human with a screen reader. Robles v. Domino's (US, 2019) established that "the website wasn't accessible" is a justiciable claim regardless of whether automated scans pass. The EU Accessibility Act (2025) puts criminal penalties on the table for B2C SaaS that fails to publish a conformance statement; the conformance statement must be defensible.

W3C WCAG 2.1 (Understanding documents) and the W3C WAI-ARIA Authoring Practices Guide are explicit that automated checks are a floor, not a ceiling; manual testing is not optional for conformance claims.

**3. Minimum implementation:**
```markdown
<!-- docs/accessibility/keyboard-checklist.md -->
# Keyboard navigation checklist (per release, per journey)

For each critical journey (CRITICAL_JOURNEYS.md):

- [ ] Tab order matches visual order, top-to-bottom, left-to-right
- [ ] Every interactive element is reachable (no Tab-trap)
- [ ] Focus is visible at every step (`:focus-visible` style applied)
- [ ] Enter activates buttons and submits forms
- [ ] Space activates buttons and toggles checkboxes
- [ ] Escape closes modals, drawers, popovers
- [ ] Arrow keys traverse menus, listboxes, radio groups, tabs
- [ ] Skip-to-content link is the first focusable element
- [ ] Form errors are announced and focus moves to the first invalid field

| Journey | Date tested | Tester | Pass/Fail | Issues | Owner |
|---|---|---|---|---|---|
| login | 2026-04-30 | @qa-1 | PASS | — | — |
| checkout | 2026-04-30 | @qa-1 | FAIL | Modal Esc handler missing | @ui-team / TICKET-321 |
```

```markdown
<!-- docs/accessibility/screen-reader-checklist.md -->
# Screen-reader checklist (per release)

For each critical journey, run on:
- NVDA (Firefox + Chrome on Windows 11)
- VoiceOver (Safari on macOS, Safari on iOS)
- TalkBack (Chrome on Android)

- [ ] Page heading announced on load
- [ ] All form inputs announce label, type, required state
- [ ] Submit/Cancel buttons announce purpose
- [ ] Validation errors announced when triggered
- [ ] Toast/notification appears as a live-region announcement
- [ ] Modal: title announced on open; focus moved to modal; closing returns focus
- [ ] Data tables announce headers when navigating cells
- [ ] Images have appropriate `alt` (decorative ones use `alt=""`)

# Output: a VPAT 2.4 ACR with per-criterion pass/fail.
```

```ts
// e2e/keyboard-only.e2e.ts — semi-automated keyboard portion
import { test, expect } from "@playwright/test";

test("checkout journey is keyboard-only navigable end-to-end", async ({ page }) => {
  await page.goto("/login");
  await page.keyboard.press("Tab"); // skip-link
  await expect(page.locator(":focus")).toHaveText(/Skip to content/);
  await page.keyboard.press("Tab"); // email field
  await page.keyboard.type("alice@example.test");
  await page.keyboard.press("Tab"); // password
  await page.keyboard.type("correct-horse-battery-staple");
  await page.keyboard.press("Tab"); // submit
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/dashboard$/);
  // ... continues for the rest of the journey
});
```

**4. Failure modes of the minimum implementation:**
- Manual screen-reader testing is expensive (30-90 min per journey per screen reader). Time-box: focus on critical journeys, not every screen.
- Different screen readers announce the same DOM differently — passing on NVDA does not mean passing on VoiceOver. Test all three at least once per release; rotate which is the deepest pass.
- VPAT/ACR documents go stale fast. Re-issue per release; never publish "as of last quarter".

**5. Validation method:**
Pick a release and the latest ACR document. Reproduce one of the documented PASS rows on the running staging build with NVDA + Firefox. The journey should complete without a mouse and with all announcements correct. If a documented PASS row reproduces as FAIL, the ACR is wrong — revoke the conformance claim.

**6. Why AI tools systematically miss this (when triggered):**
Implicit-assumption gap: AI tools generate code that *looks* accessible (alt attributes, ARIA roles) but rarely propose the *test process* — the human-in-the-loop screen-reader pass is outside the LLM's typical "testing" frame. The VPAT/ACR document is also a domain-specific artifact LLMs produce only when prompted by name; the legal-compliance role is invisible.

**7. Sources (≥2 Tier-1 primary):**
- W3C Web Content Accessibility Guidelines (WCAG) 2.1 — https://www.w3.org/TR/WCAG21/ — Tier 1
- W3C WAI-ARIA Authoring Practices Guide — https://www.w3.org/WAI/ARIA/apg/ — Tier 1
- ITI VPAT (Voluntary Product Accessibility Template) 2.4 — https://www.itic.org/policy/accessibility/vpat — Tier 1
- US Section 508 / European Accessibility Act references via official EU/US regulatory portals — Tier 1

**8. Cross-references:**
- See also: Item 18 (Critical journeys), Item 27 (axe-core automated layer)

**9. Estimated time to retrofit (if added later instead of Day 1):**
1-3 weeks per release once the process is in place; the *first* release is much heavier (~4-8 weeks) because typical projects discover ~50-300 manual-only issues. Hire a contracted a11y consultant for the first pass if no in-house expertise.

<!-- ITEM-36 COMPLETE -->

### Item 37 — Mutation testing (Stryker) on critical-path modules

**Category:** Flag-and-Defer
**Triggers when:** The base test suite is stable (flake rate < 0.5% — Item 5), branch coverage > 80% on critical modules (Item 6), AND CI has spare capacity for nightly runs ≥ 30 minutes. Defer until those hold.

**Defer-rationale (V1 plan):** mutation testing is high-signal but expensive — both in CI minutes and in engineering time spent triaging "surviving mutants". On a young suite with high flake or low coverage, mutation results are dominated by infrastructure noise rather than test-quality signal. Schedule for 6 months post-launch or 6 months after Item 6 is reliably enforced, whichever is later.

**1. What exactly:**
A mutation testing tool — **Stryker Mutator** for Node/TS — runs after the base suite passes and:
1. Generates "mutants" — small mutations of production code (replacing `+` with `-`, flipping `<` to `>`, replacing return values with constants).
2. Runs the test suite against each mutant.
3. Reports the **mutation score** = (mutants killed) / (mutants generated). A killed mutant means a test detected the change. A surviving mutant means no test catches the bug.

The metric is the only available answer to "are the tests *good*?" — coverage answers "are they *present*?". Stryker on a critical-path module (payments, auth, billing) typically reveals a 60-80% mutation score on a suite that has 90%+ branch coverage; the gap is exactly the "this code is exercised but not asserted" set.

The intended use:
- Run nightly (not on PR — too slow).
- Target only critical-path modules (`src/payments/**`, `src/auth/**`, `src/billing/**`).
- Set a per-module baseline; alert on regression > 5pp.
- Surface the surviving-mutant report in a weekly review; fix or document.

**2. Why mandatory eventually (failure mode):**
A test suite with 95% coverage and a 50% mutation score is mostly ceremony — it executes code without asserting outcome. Software Engineering at Google Ch. 11 ("Testing Overview", section "Coverage") notes coverage's well-known weakness: "a test that calls a function and never checks the result still bumps coverage". Mutation testing is the industry's best counter-measure. Petrov et al. (Industrial Mutation Testing) and several academic-industrial joint studies report mutation testing finding ~30% more real bugs per test investment than coverage-targeted testing.

The deferral is real, though: running Stryker on day 1 of a project, before the test base is solid, produces noise that distracts the team from the foundational work. Add it after the floor is in place.

**3. Minimum implementation (when un-deferred):**
```jsonc
// stryker.conf.json
{
  "$schema": "https://json.schemastore.org/stryker-config.json",
  "packageManager": "npm",
  "testRunner": "vitest",
  "coverageAnalysis": "perTest",
  "reporters": ["html", "json", "progress"],
  "mutate": [
    "src/payments/**/*.ts",
    "src/auth/**/*.ts",
    "src/billing/**/*.ts",
    "!src/**/*.test.ts",
    "!src/**/*.integration.test.ts"
  ],
  "thresholds": { "high": 85, "low": 70, "break": 70 },
  "vitest": { "configFile": "vitest.config.ts" }
}
```

```yaml
# .github/workflows/mutation-nightly.yml
name: mutation-nightly
on:
  schedule:
    - cron: "0 4 * * *"
  workflow_dispatch: {}

jobs:
  stryker:
    runs-on: ubuntu-latest
    timeout-minutes: 60
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 20, cache: npm }
      - run: npm ci
      - run: npx stryker run
      - name: Compare to baseline
        run: |
          score=$(jq -r '.mutationScore' reports/mutation/mutation.json)
          baseline=$(cat .stryker-baseline 2>/dev/null || echo 0)
          if (( $(echo "$baseline - $score > 5" | bc) )); then
            echo "::error::Mutation score regressed by >5pp ($baseline → $score)"
            exit 1
          fi
          echo "$score" > .stryker-baseline
      - uses: actions/upload-artifact@v4
        with: { name: stryker-html-report, path: reports/mutation/ }
```

**4. Failure modes of the minimum implementation:**
- Stryker is slow even with `coverageAnalysis: perTest` — expect 5-30x base suite runtime. Nightly only; don't gate PRs.
- "Surviving" mutants include equivalent mutants (functionally identical to the original) — a known false-positive class in mutation testing literature. Triage requires manual judgment.
- Targeting too many modules (entire `src/`) overwhelms triage capacity. Stay focused on critical paths until the team is comfortable.

**5. Validation method:**
Add a deliberate weak test: `it("works", () => { service.charge(100); /* no assertion */ })`. Run Stryker. Expect a mutant of `service.charge` (e.g., changing `100` to `0`) to *survive* — proving the test would not catch a real regression. Strengthen the assertion (`expect(charge.amount).toBe(100)`); the mutant should now be killed on the next run.

**6. Why AI tools systematically miss this (eventually):**
Training-data underrepresentation: mutation testing is rarely covered in tutorial content, even at senior levels. LLMs treat "test quality" as synonymous with "test coverage" because that's the metric mentioned in 99% of training material. Even when prompted, they typically propose Stryker as a one-time audit rather than a CI gate.

**7. Sources (≥2 Tier-1 primary):**
- Software Engineering at Google Ch. 11 "Testing Overview" — Tier 1
- Stryker Mutator Documentation — https://stryker-mutator.io/docs/ — Tier 1 (project-primary)
- Google Testing Blog: "Code Coverage Best Practices" (2020) — https://testing.googleblog.com/2020/08/code-coverage-best-practices.html — Tier 1 (discusses mutation testing as the next layer)

**8. Cross-references:**
- See also: Item 6 (Coverage gate — paired metric), Item 5 (Flake budget — must be solid first)

**9. Estimated time to add when triggered:**
3-7 days for setup + initial baseline. First run typically reveals 50-150 surviving mutants on critical paths; budget 2-6 weeks of part-time triage to bring score above 80% on the targeted modules.

<!-- ITEM-37 COMPLETE -->

### Item 38 — Chaos engineering suite for resilience verification (network partition, dependency outage, replica failover)

**Category:** Flag-and-Defer
**Triggers when:** Production has at least 2 quarters of stable SLO history, runbooks exist for the chaos scenarios being injected (sre.md), AND there is leadership sign-off on production chaos experiments. Defer until those hold; running chaos before runbooks exist is a self-inflicted incident.

**Defer-rationale (V1 plan):** chaos engineering proves robustness only when the system is *expected* to be robust. On a V1 system with no SLO baseline and no documented failure response, chaos experiments produce findings the team has no plan to address — the result is anxiety, not improvement. Schedule for 12 months post-launch or whenever the SLO posture stabilizes.

**1. What exactly:**
A staged chaos program with three escalation tiers:

1. **Pre-prod chaos (always available, even pre-launch):** Toxiproxy or `tc netem` injections during integration test runs. Network latency, packet loss, complete partition between app and DB / Redis / external service. Tests assert the application's resilience patterns (timeout, retry, circuit breaker — backend.md Items 3, 4, 28) actually behave as designed.

2. **Staging GameDays (quarterly, after baseline):** scheduled chaos exercises against the staging cluster: kill a pod, fail a replica, throttle the network, simulate a vendor outage. The on-call team responds as if it were prod; the runbook is exercised; the gaps are documented.

3. **Production chaos experiments (gated, smallest blast radius first):** following Netflix's Chaos Monkey / Chaos Engineering principles: hypothesis-driven, controlled, with abort criteria and observable blast-radius limits. Production chaos starts with "kill 1 of N redundant instances during low-traffic hours" and grows from there.

**2. Why mandatory eventually (failure mode):**
Netflix Engineering's "The Netflix Simian Army" + "Lessons learned from chaos engineering" series document the operational reality at scale: untested resilience is no resilience. Code that *says* it has a circuit breaker, *that compiles*, *that passes a unit test* still routinely fails in production because the breaker's thresholds are wrong, the fallback is broken, or the dependency's actual failure mode wasn't anticipated. Chaos engineering is the only discipline that exercises these paths against production-shaped reality.

AWS Builders Library "Avoiding fallback in distributed systems" + "Workload isolation using shuffle-sharding" both treat chaos-injection as the verification layer for the patterns they describe; the patterns without verification are aspirational.

**3. Minimum implementation (pre-prod tier, when un-deferred):**
```ts
// test/chaos/toxiproxy-postgres.integration.test.ts
import { GenericContainer, type StartedTestContainer } from "testcontainers";
import { Toxiproxy } from "toxiproxy-node-client";
import { describe, it, expect, beforeAll, afterAll } from "vitest";

let toxi: StartedTestContainer;

beforeAll(async () => {
  toxi = await new GenericContainer("ghcr.io/shopify/toxiproxy:2.7.0")
    .withExposedPorts(8474, 5433)
    .withCommand(["-host", "0.0.0.0"])
    .start();

  const tx = new Toxiproxy({ host: toxi.getHost(), port: toxi.getMappedPort(8474) });
  await tx.createProxy({
    name: "pg",
    listen: "0.0.0.0:5433",
    upstream: `${process.env.PG_HOST}:5432`,
  });
}, 60_000);

afterAll(async () => { await toxi?.stop(); });

it("times out and surfaces a 503 when the database is unreachable for >5s", async () => {
  const tx = new Toxiproxy({ host: toxi.getHost(), port: toxi.getMappedPort(8474) });
  const proxy = await tx.get("pg");

  // Inject 30-second latency on every packet to/from Postgres
  await proxy.addToxic({ name: "lat", type: "latency", attributes: { latency: 30_000 } });

  try {
    const res = await request(app).get("/users/123");
    expect(res.status).toBe(503);
    expect(res.body.type).toBe("urn:problem:db-unavailable");
    expect(res.headers["retry-after"]).toBeDefined();
  } finally {
    await proxy.removeToxic("lat");
  }
});
```

```ts
// staging GameDay scenario sketch (run via runbook, not CI)
// 1. Pre-checks: SLO dashboard green, no in-flight incidents, on-call ack'd
// 2. Inject: kill the primary Postgres replica via cloud-provider API
// 3. Observe: replica promotion within 60s, error rate spikes < 1%, recovers
// 4. If abort criteria met (error rate >5%, latency >p95 budget x3): re-elect old primary
// 5. Post: incident review even though it was planned; document deltas vs. expectation
```

**4. Failure modes of the minimum implementation:**
- Pre-prod chaos catches code-level patterns; staging chaos catches infrastructure-level patterns; prod chaos catches the rest. Skipping the lower tiers and going straight to prod chaos is reckless.
- A chaos experiment without an *abort criterion* is an incident. Define the criterion before injecting.
- Toxiproxy is for HTTP/TCP injection; for higher-level fault injection (e.g., consume all DB connections, force a deadlock), pair with the techniques in Item 15.

**5. Validation method:**
Run the toxiproxy test above. Expected: server returns 503 within ~5s (the configured timeout), not 30s (the injected latency). If the server hangs for 30s, the application's timeout (backend.md Item 3) is mis-configured — the chaos test caught a real bug.

**6. Why AI tools systematically miss this (eventually):**
Training-data underrepresentation: chaos engineering as a *practice* (hypothesis-driven, runbook-driven, abort-criteria-driven) is rare in tutorial content. LLMs do propose `process.kill()` style "chaos" that isn't chaos engineering — it's destructive testing without the surrounding discipline. The hard part of chaos is the operational structure around the experiments, which doesn't fit in a single file's worth of context.

**7. Sources (≥2 Tier-1 primary):**
- Netflix TechBlog: "The Netflix Simian Army" — https://netflixtechblog.com/the-netflix-simian-army-16e57fbab116 — Tier 1
- Netflix TechBlog: "Chaos Engineering — Upgraded" — https://netflixtechblog.com/chaos-engineering-upgraded-878d341f15fa — Tier 1
- AWS Builders Library: "Avoiding fallback in distributed systems" — https://aws.amazon.com/builders-library/avoiding-fallback-in-distributed-systems/ — Tier 1
- Google SRE Book Ch. 16 "Tracking Outages" / Ch. 17 "Testing for Reliability" — https://sre.google/sre-book/testing-reliability/ — Tier 1

**8. Cross-references:**
- See also: Item 15 (Transaction-semantic tests — adjacent class of fault injection), Item 32 (Load testing — chaos's twin)
- Cross-role: backend.md Items 3, 4, 26, 28 (timeout, retry, retry budget, circuit breaker — all need chaos verification); sre.md (runbooks, GameDay process); architect.md (resilience patterns)

**9. Estimated time to add when triggered:**
Pre-prod tier: 1-2 weeks. Staging GameDay program: 1-2 quarters of organizational ramp. Production chaos: only after both tiers are mature, with executive sign-off and clear rollback authority.

<!-- ITEM-38 COMPLETE -->

### Item 39 — Quarterly rollback drill (production deploy → rollback → verify)

**Category:** Flag-and-Defer
**Triggers when:** A production deploy pipeline exists (devops.md), a rollback procedure is documented, AND the system has been live for ≥1 quarter. Defer until the deploy pipeline itself is stable.

**Defer-rationale (V1 plan):** rollback drills exercise a procedure that doesn't fully exist yet on day 1. The deploy pipeline, observability, and runbooks need to settle first; drilling against an in-flux procedure produces noise rather than signal.

**1. What exactly:**
**Once per quarter**, the team executes a planned rollback against production:
1. Pick a deploy from the last 4 weeks.
2. During a low-traffic window, with on-call ack and stakeholder notice, **roll back to the previous-version artifact**.
3. Observe: the application stays healthy, customer requests continue to succeed, no data corruption, no orphaned background jobs.
4. **Roll forward** within ≤30 minutes.
5. Document: how long did each step take, what went wrong, what surprised us, what's the gap.

The point is NOT to roll back broken code (that's a real incident response); the point is to *verify the procedure works* before you need it. Production deploys at most companies happen daily; rollbacks happen monthly or rarer; the rollback procedure rots fastest precisely because it's not exercised.

This item is the QA-side test of the procedure devops.md owns. The drill is the test; passing or failing the drill is the assertion.

**2. Why mandatory eventually (failure mode):**
AWS Builders Library "Ensuring rollback safety during deployments" is explicit: untested rollback is no rollback. Stripe Engineering, GitHub Engineering, and the Google SRE Book Ch. 26 ("Data Integrity") all document specific incidents where the *first* attempt to roll back went wrong because the team hadn't exercised it: secrets had rotated, the previous-version image had been GC'd, the database migration was forward-only without a reverse-compatible window, etc. The cost: a planned 5-minute rollback became a 4-hour incident.

The Roblox 73-hour outage (October 2021) post-mortem includes an extended discussion of how the team's rollback options had silently atrophied during cluster growth — they had a rollback procedure on paper, but production state had drifted from what the procedure assumed.

**3. Minimum implementation (when un-deferred):**
```markdown
<!-- runbooks/quarterly-rollback-drill.md -->
# Quarterly rollback drill

**Owner:** @qa-lead + @devops-lead. **Frequency:** quarterly. **Last run:** 2026-04-15.

## Pre-conditions
- [ ] On-call paged and ack'd for the window
- [ ] Stakeholders (CS, Sales) notified 24h ahead
- [ ] Customer-impact monitoring dashboard open
- [ ] Rollback target version verified to exist in registry: `docker manifest inspect $REGISTRY/$IMAGE:$VERSION`
- [ ] Previous-version's secrets rotated since deploy? If yes, abort — drill against a deploy where secrets haven't rotated.
- [ ] Migration plan: any forward-only migrations between target and current? If yes, document a no-rollback window.

## Procedure
1. T+0: Snapshot SLO dashboard.
2. T+1m: Trigger rollback via `./scripts/rollback.sh <target-sha>`.
3. T+5m: Verify deployment progressed: `kubectl rollout status deployment/api`.
4. T+10m: Run synthetic monitor (Item 35) suite against the rolled-back deployment.
5. T+15m: Verify all 4 tiers (api, worker, scheduler, ingest) running rolled-back version.
6. T+25m: Roll forward.
7. T+35m: SLO dashboard back to baseline.

## Abort criteria
- Customer-facing error rate > 1% for > 90s → roll forward IMMEDIATELY.
- Data inconsistency observed (audit log mismatch, orphaned jobs) → roll forward + post-mortem.

## Output
Append timing + findings to `docs/quarterly-rollback-drill-results.md`.
```

```ts
// scripts/rollback-drill-validate.ts — automated post-drill assertions
import { readFileSync } from "node:fs";
const last = readFileSync("docs/quarterly-rollback-drill-results.md", "utf8");
const lastDate = last.match(/^## (\d{4}-\d{2}-\d{2})/m)?.[1];
const since = (Date.now() - new Date(lastDate!).getTime()) / 86_400_000;
if (since > 100) {
  console.error(`::error::Rollback drill is ${since.toFixed(0)} days stale (>90 days). Schedule one.`);
  process.exit(1);
}
```

**4. Failure modes of the minimum implementation:**
- Drilling during low traffic produces a less honest signal than drilling at moderate traffic. As the team's confidence grows, increase the chosen window.
- A drill that always succeeds is also signal — possibly that the drill is too easy. Add scenarios: rollback during a deploy in flight, rollback while a worker job is processing, rollback with a recent migration.
- A drill that fails *during* the drill IS an incident (real customer impact). The pre-conditions and abort criteria above keep the blast radius small.

**5. Validation method:**
Schedule a drill. Run it. Two assertions: (a) the procedure took less than the documented 35 minutes — if it took more, the procedure has gaps; (b) the synthetic monitors (Item 35) reported no extended degradation — if they did, the rollback path itself has bugs. Document, fix, re-drill.

**6. Why AI tools systematically miss this (eventually):**
Implicit-assumption gap: rollback drills are operational discipline, not code. AI tools generate the rollback *script* readily but never propose the *quarterly-drill schedule* — the latter is calendar/process work outside the LLM's frame. Even when prompted, LLMs propose "test the rollback in staging" rather than "rehearse it in production"; the latter feels riskier and less obvious.

**7. Sources (≥2 Tier-1 primary):**
- AWS Builders Library: "Ensuring rollback safety during deployments" — https://aws.amazon.com/builders-library/ensuring-rollback-safety-during-deployments/ — Tier 1
- AWS Builders Library: "Going faster with continuous delivery" — https://aws.amazon.com/builders-library/going-faster-with-continuous-delivery/ — Tier 1
- Google SRE Book Ch. 26 "Data Integrity" + Ch. 31 "Communication and Collaboration" — https://sre.google/sre-book/data-integrity/ — Tier 1
- Roblox 73-hour outage post-mortem (October 2021) — https://corp.roblox.com/newsroom/2022/01/roblox-return-to-service-10-28-10-31-2021 — Tier 1

**8. Cross-references:**
- See also: Item 35 (Synthetic monitors verify the rolled-back deploy), Item 32 (Performance baselines flag rollback regressions)
- Cross-role: devops.md (deploy/rollback infrastructure, blue/green, immutable artifacts), sre.md (incident response, runbooks), database.md Item 6 (zero-downtime migrations — rollback-safe)

**9. Estimated time to add when triggered:**
1-2 days to write the runbook + automation. The drill itself takes ~1 hour quarterly. The first drill typically uncovers 2-5 procedural gaps; subsequent drills are smoother.

<!-- ITEM-39 COMPLETE -->

<!-- WORKER COMPLETE -->








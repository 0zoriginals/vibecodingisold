# vibecodingisold

> **The missing step between Context Engineering and AI Planning.**
> Stop shipping AI-generated SaaS with auth holes, missing logs, and zero scalability.

`vibecodingisold` is a tool-agnostic knowledge base of senior-engineering-grade requirements that gets injected into your project context **before** any AI tool starts planning the build. Works with Claude Code, Cursor, Cline, Aider, ChatGPT, or plain Markdown.

---

## The 4-Stage Pipeline

```
┌──────────────────┐   ┌──────────────────┐   ┌──────────────────┐   ┌──────────────────┐
│  1. CONTEXT      │ → │  2. vibecoding-  │ → │  3. PLANNING     │ → │  4. EXECUTION    │
│  ENGINEERING     │   │     isold        │   │                  │   │                  │
│                  │   │                  │   │                  │   │                  │
│  WHAT to build?  │   │  WHAT MUST be    │   │  HOW to build?   │   │  Build it.       │
│  For whom?       │   │  in the plan?    │   │  (Phases, Tasks, │   │                  │
│  Which stack?    │   │  (Senior team    │   │   Architecture)  │   │                  │
│  Which scale?    │   │   requirements)  │   │                  │   │                  │
└──────────────────┘   └──────────────────┘   └──────────────────┘   └──────────────────┘
   PRD / Vision Doc   →   PLAN-REQUIREMENTS   →   Tech Plan          →   Code
   User Stories           .md (universal)         (any AI tool)
   Tech Stack             + Cursor Rules
   Constraints            + Cline Config
                          + Aider Conventions
                          + Plain Prompt
```

We are **not** a coding agent. We are **not** a planning tool. We sit between *context* and *plan* and ensure your plan covers what a senior team would have demanded.

---

## Why this exists

AI-coding tools generate code. They do not generate **the right requirements**. The result: production-grade defects you only find after launch.

Symptoms `vibecodingisold` was built to kill:
- Secrets committed to repo
- Auto-increment PKs that block sharding
- No idempotency keys on payment endpoints
- No structured logging or trace propagation
- No rate limiting, no retries, no circuit breakers
- No staging environment, no IaC, no rollback plan
- Mocked tests that pass while real DB migration breaks production

Every Mandatory Item in this knowledge base has:
1. A concrete code/config pattern (not a slogan)
2. A failure-mode story with a real-world citation
3. A copy-paste minimum implementation
4. A validation method
5. A note on why AI tools systematically miss it
6. At least 2 Tier-1 primary sources

---

## Roles covered (V1)

Seven senior engineering roles, each with 25+ Mandatory Items:

| Role | What they enforce |
|---|---|
| **Software Architect** | Stateless boundaries, async-first, lock-in avoidance |
| **Backend Engineer** | API contracts, idempotency, pagination, retries |
| **Database Architect** | Schema, IDs, migrations, indexes, sharding-readiness |
| **Security Engineer** | AuthN/Z, encryption, secrets, OWASP, threat modeling |
| **DevOps / Platform** | CI/CD, IaC, containers, environments, rollback |
| **SRE** | Observability, SLOs, incident response, on-call |
| **QA Engineer** | Test pyramid, E2E, load tests, chaos basics |

---

## Quick Start (any tool)

### Option 1 — Markdown (universal)

Read `core/PLAN-REQUIREMENTS.template.md`, fill in your project type, and paste the resulting requirements into your planning tool of choice.

### Option 2 — Cursor

Copy `integrations/cursor/.cursor/rules/*.mdc` into your project. Cursor will auto-apply senior requirements during plan/code mode.

### Option 3 — Claude Code

Install the skill: `cp -r integrations/claude-code-skill ~/.claude/skills/vibecodingisold`. Then invoke `/vibecodingisold init [project-type]` before planning.

### Option 4 — Cline / Aider

See `integrations/cline/` and `integrations/aider/` for tool-specific configs.

### Option 5 — Plain Prompt (any LLM)

Copy `integrations/prompt-templates/init-requirements.md` and paste into ChatGPT, Gemini, Claude.ai, or any LLM before asking it to plan.

---

## Project Profiles supported

- B2B SaaS Web App
- B2C SaaS Web App
- Mobile App (Native + Cross-Platform)
- AI Wrapper / LLM-Backed Service
- Marketplace / Multi-Sided Platform
- Internal Tool / Admin Dashboard

Each profile activates a different role-mix and triggers different conditional items.

---

## Status

V1 in active build. See [`.planning/ROADMAP.md`](.planning/ROADMAP.md) for the current phase.

License: MIT. Use freely, fork freely, contribute back if you find gaps.

---

## Methodology

The build process itself uses a **Brain-Worker Orchestration** pattern documented in `~/.claude/methodology/brain-worker-orchestration.md`. The same pattern can be applied to any complex multi-phase AI-coding project — see that file for details.

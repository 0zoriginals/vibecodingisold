# Profile Detection Questionnaire

Answer 5 questions. Each takes 5–10 seconds. The skill maps your answers to one of the 6 profiles in `core/profiles/`.

---

## 1. Who pays?

- [ ] **Businesses (B2B)** → b2b-saas-web likely
- [ ] **Consumers (B2C)** → b2c-saas-web likely
- [ ] **Internal teams (no one external)** → internal-tool likely
- [ ] **Multiple sides (buyers + sellers, hosts + guests)** → marketplace likely

## 2. Is the primary interface mobile?

- [ ] **Yes, native iOS/Android** → mobile-app
- [ ] **Web only** → continue from #1
- [ ] **Both, but web-first** → use #1's profile, flag mobile-app gaps for M2

## 3. Is an LLM the central feature?

- [ ] **Yes (LLM IS the product — chat, generation, agent, RAG)** → ai-wrapper (overrides #1 / #2)
- [ ] **LLM is internal-only or assistant feature** → use previous profile, add ai-wrapper Conditional items (security 49 prompt-injection minimum)
- [ ] **No LLM** → use previous profile

## 4. Compliance scope?

- [ ] **EU users** → triggers GDPR Conditionals (security 40+41, database 26, qa 40, security 52, devops 42)
- [ ] **Healthcare data (US)** → HIPAA-related Conditionals (NOT in V1 catalog yet — flag as gap, audit manually)
- [ ] **Payment cards stored** → PCI-DSS triggers (security 24+33, scope minimization via Stripe/Adyen — see architect 24)
- [ ] **SOC 2 in pipeline** → triggers security 42 (pen test), security 27 (audit log retention), database C7 (break-glass), sre 38 (DR drill), qa 33 (DAST baseline)
- [ ] **None of the above** → no compliance Conditionals trigger; revisit when entering enterprise sales

## 5. Multi-region from Day 1?

- [ ] **Single region (default for indie/early-stage)** → architect 32 / devops 40 stay Conditional; database C3 stays deferred
- [ ] **Active-passive failover required** → triggers architect 32 (partial) + devops 40 (RPO ≤ 5min, RTO ≤ 30min)
- [ ] **Active-active multi-region** → triggers full architect 32 + devops 40 (RPO < 1min, RTO ≤ 5min) + database C3 (read-after-write routing)

---

## Mapping table — combination of answers → profile recommendation

| #1 (Who pays) | #2 (Mobile-first?) | #3 (LLM central?) | Recommended profile |
|---|---|---|---|
| Business | No | No | **b2b-saas-web** |
| Business | No | Yes | **ai-wrapper** (B2B variant — apply b2b-saas-web Conditionals on top) |
| Business | Yes (native) | No | **mobile-app** (B2B variant — companion of b2b-saas-web) |
| Business | Yes (native) | Yes | **ai-wrapper** (mobile + B2B — flag mobile-app gaps separately) |
| Consumer | No | No | **b2c-saas-web** |
| Consumer | No | Yes | **ai-wrapper** (B2C variant — typical for chat / assistant products) |
| Consumer | Yes (native) | No | **mobile-app** (B2C variant — companion of b2c-saas-web) |
| Consumer | Yes (native) | Yes | **ai-wrapper** (mobile + B2C — same flag as B2B mobile) |
| Internal | No | No | **internal-tool** |
| Internal | Any | Any | **internal-tool** (overrides — internal blast radius caps the cost ceiling) |
| Multi-sided | No | No | **marketplace** |
| Multi-sided | Yes (native) | No | **marketplace** (with mobile-app overlay for the buyer or seller side) |
| Multi-sided | Any | Yes | **marketplace** (with ai-wrapper Conditionals for the LLM surface — typically discovery / matching) |

## Compliance overlay (#4) modifies any profile

| #4 answer | Items that flip from Conditional to Mandatory |
|---|---|
| EU users | security 40, security 41, database 26, qa 40, security 52, devops 42, sre 34 |
| Payment cards stored | security 24, security 33; consider architect 24 (offload to Stripe to minimize PCI scope) |
| SOC 2 in pipeline | security 42, security 27, database C7, sre 38, qa 33, architect 28 (ADR discipline becomes evidence) |
| HIPAA | flag as V1 gap — audit using HIPAA Security Rule § 164.308–164.312 manually |

## Multi-region overlay (#5) modifies any profile

| #5 answer | Items that flip from Conditional to Mandatory |
|---|---|
| Active-passive | architect 32 (partial), devops 40, database 22 (PITR with RPO ≤ 5min) |
| Active-active | architect 32 (full), devops 40, database C3, backend 40, sre 47 |

---

## How the skill uses this

1. Skill walks the user through Q1–Q5.
2. Skill resolves the mapping table to a primary profile.
3. Skill applies #4 and #5 overlays — items flip from Conditional to Mandatory.
4. Skill loads `core/profiles/<resolved-profile>.md`.
5. Skill writes the resolved Mandatory + Conditional list into `PLAN-REQUIREMENTS.md` per `templates/init-output.template.md`.

## Edge cases

- **User can't answer Q1.** Refuse to proceed. The "who pays" question is the foundational decision; it determines blast radius, compliance posture, and SLA tolerance.
- **User says "all of #1".** Default to b2b-saas-web (densest profile, most Mandatory items) and flag the multi-segment risk in the output. Do not try to merge profiles algorithmically — the conflict resolution requires human judgement.
- **User answers Q3 ambiguously ("LLM is sort of central").** Default to the underlying profile (#1) and add the 4 ai-wrapper Conditional items: security 49 (prompt injection), output validation, cost-budget guardrails, prompt-template versioning.
- **User says "no compliance".** Set compliance: none in the YAML, but skill outputs a reminder: "Re-run this skill when EU traffic appears or first enterprise contract enters pipeline."

<!-- CC-SKILL profile-detection.template.md COMPLETE -->

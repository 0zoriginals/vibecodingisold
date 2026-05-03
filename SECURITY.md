# Security Policy — vibecodingisold

## Scope

`vibecodingisold` ships canonical knowledge (Mandatory Items, Profiles, Numerical Contracts) consumed by AI planning tools. The repository contains no executable user-facing code. The relevant security surfaces are:

1. **Knowledge correctness** — an Item that documents an unsafe pattern as Mandatory teaches that pattern to every downstream user. Treat factual / cryptographic / authentication / data-handling errors in canonical files as security issues, not "bugs."
2. **Plugin and marketplace integrity** — `.claude-plugin/marketplace.json`, `plugins/vibecodingisold/.claude-plugin/plugin.json`, and the vendored `plugins/vibecodingisold/core/` tree are part of the install path. Tampering or impersonation concerns belong here.
3. **Validator scripts** — `.github/scripts/*` run during CI on every PR. Code-injection risks in these scripts are in scope.

Out of scope: subjective preference, performance suggestions, generic OSS code-quality observations, items that are suboptimal but not unsafe, third-party planning-tool issues (Cursor / Cline / Aider / Claude Code).

## Reporting

Email **<AutomationArchitect1.0@proton.me>** with subject prefix `[SECURITY] vibecodingisold`. Include:

- Affected file(s) and Item ID(s)
- Concrete description (not "this seems risky")
- Reproduction or worked example
- Suggested mitigation if you have one

Do **not** open a public GitHub issue for security reports. Use GitHub Security Advisories (private) if you prefer that channel.

## Response SLA

- Acknowledgement: within 48 hours.
- Initial assessment: within 7 days.
- Coordinated disclosure window: 90 days from acknowledgement, extendable by mutual agreement.
- Credit in `CHANGELOG.md` unless you request otherwise.

## Supported versions

| Version | Supported |
|---|---|
| V1.0.x | yes |
| V0.x | n/a (no V0 was released) |
| Pre-release / fork | no |

## Hall of contributors

Reporters who follow this policy are credited in `CHANGELOG.md` under the version that ships the fix.

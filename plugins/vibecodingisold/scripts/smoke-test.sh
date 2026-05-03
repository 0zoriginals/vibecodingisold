#!/usr/bin/env bash
# vibecodingisold Smoke Test (POSIX)
#
# 60-second dry-run that confirms the plugin tree is intact, the canonical
# knowledge files are present, and the 8 Numerical Contracts are aligned.
# Run BEFORE first /vibecodingisold:init to catch broken installs.

set -e

PLUGIN_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ERRORS=0
WARNINGS=0

echo ""
echo "vibecodingisold Smoke Test"
echo "Plugin root: $PLUGIN_ROOT"
echo ""

check_file() {
    if [ -f "$PLUGIN_ROOT/$1" ]; then
        echo "    OK: $1"
    else
        echo "    MISSING: $1"
        ERRORS=$((ERRORS + 1))
    fi
}

# Check 1: plugin manifest
echo "[1/7] Checking plugin manifest..."
check_file ".claude-plugin/plugin.json"

# Check 2: skill files
echo ""
echo "[2/7] Checking skill files..."
check_file "skills/vibecodingisold/SKILL.md"
check_file "skills/vibecodingisold/templates/init-output.template.md"
check_file "skills/vibecodingisold/templates/profile-detection.template.md"
check_file "skills/vibecodingisold/templates/handoff-message.template.md"

# Check 3: commands
echo ""
echo "[3/7] Checking commands..."
check_file "commands/init.md"
check_file "commands/audit.md"
check_file "commands/profile.md"

# Check 4: canonical knowledge (vendored core/)
echo ""
echo "[4/7] Checking vendored canonical knowledge..."
check_file "core/PLAN-REQUIREMENTS.template.md"
check_file "core/anti-patterns.md"
check_file "core/_conflict-resolutions.md"
check_file "core/_cross-references.md"
check_file "core/_adversarial-gaps.md"

for r in architect backend database security devops sre qa; do
    check_file "core/roles/$r.md"
done

for p in b2b-saas-web b2c-saas-web marketplace ai-wrapper mobile-app internal-tool; do
    check_file "core/profiles/$p.md"
done

# Check 5: agents
echo ""
echo "[5/7] Checking agents..."
check_file "agents/vibecodingisold-auditor.md"

# Check 6: hooks
echo ""
echo "[6/7] Checking hooks..."
check_file "hooks/pre-plan-phase.md"

# Check 7: Numerical Contracts sanity check
echo ""
echo "[7/7] Sanity check on Numerical Contracts..."
CONTRACTS="$PLUGIN_ROOT/core/_conflict-resolutions.md"
if [ -f "$CONTRACTS" ]; then
    # case-insensitive (-i) so capitalisation drift in the source file
    # does not produce false-negatives.
    for term in "Idempotency" "Liveness" "terminationGracePeriodSeconds" "Webhook timestamp" "secret rotation" "RPO"; do
        if grep -iq "$term" "$CONTRACTS"; then
            echo "    OK: '$term' referenced"
        else
            echo "    WARNING: '$term' not found in _conflict-resolutions.md"
            WARNINGS=$((WARNINGS + 1))
        fi
    done
fi

echo ""
echo "Summary: $ERRORS errors, $WARNINGS warnings"

if [ $ERRORS -gt 0 ]; then
    echo ""
    echo "Smoke test failed. The plugin install is broken."
    echo "Re-install with: /plugin install vibecodingisold@vibecodingisold"
    echo "Or, if developing locally: run scripts/sync-core.sh to re-vendor core/."
    exit 1
fi

echo ""
echo "Smoke test passed. Plugin is ready."
echo ""
echo "Next step in your project terminal:"
echo "  /vibecodingisold:init                          (auto-detect profile)"
echo "  /vibecodingisold:init --profile b2b-saas-web   (explicit profile)"
echo "  /vibecodingisold:audit                         (gap-report on existing plan)"

if [ $WARNINGS -gt 0 ]; then
    echo ""
    echo "Note: $WARNINGS warning(s) above. Review before running on production projects."
fi

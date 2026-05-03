#!/usr/bin/env bash
# validate-plugin-fresh-install.sh — Clean-room plugin smoke test.
#
# Simulates a fresh install of plugins/vibecodingisold/ by copying the entire
# tree into a temporary directory, then running the plugin's own smoke-test.sh
# from inside that copy. The temp copy proves the plugin tree is self-contained
# (no path leaks back into the repo) and that smoke-test runs to a 0/0 result.
#
# Exit codes:
#   0  fresh install passes smoke (0 errors, 0 warnings)
#   1  fresh install reports any error or warning
#   2  invariant failure (plugin source missing, copy failed)
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PLUGIN_SRC="$REPO_ROOT/plugins/vibecodingisold"

if [ ! -d "$PLUGIN_SRC" ]; then
    echo "ERROR: plugin source not found at $PLUGIN_SRC" >&2
    exit 2
fi
if [ ! -f "$PLUGIN_SRC/scripts/smoke-test.sh" ]; then
    echo "ERROR: plugin smoke-test.sh not found at $PLUGIN_SRC/scripts/smoke-test.sh" >&2
    exit 2
fi

TMP_ROOT="$(mktemp -d 2>/dev/null || mktemp -d -t 'vci-fresh-install')"
trap 'rm -rf "$TMP_ROOT"' EXIT

TMP_PLUGIN="$TMP_ROOT/vibecodingisold"
echo "Fresh-install plugin smoke test"
echo "==============================="
echo "Source: $PLUGIN_SRC"
echo "Target: $TMP_PLUGIN"
echo ""

# Use cp -R to preserve the tree shape and file modes; ignore any developer
# detritus the source dir might carry by listing only the tracked subdirs.
mkdir -p "$TMP_PLUGIN"
for entry in .claude-plugin agents commands core hooks scripts skills; do
    if [ -e "$PLUGIN_SRC/$entry" ]; then
        cp -R "$PLUGIN_SRC/$entry" "$TMP_PLUGIN/"
    fi
done
# Copy any top-level metadata files (README/manifest/license) without recursing
# into directories we already grabbed.
find "$PLUGIN_SRC" -maxdepth 1 -type f -print0 | while IFS= read -r -d '' f; do
    cp "$f" "$TMP_PLUGIN/"
done

echo "Plugin copied. Running smoke test..."
echo ""

OUTPUT_FILE="$TMP_ROOT/smoke-output.txt"
SMOKE_EXIT=0
bash "$TMP_PLUGIN/scripts/smoke-test.sh" 2>&1 | tee "$OUTPUT_FILE"
SMOKE_EXIT=${PIPESTATUS[0]}

if [ "$SMOKE_EXIT" -ne 0 ]; then
    echo ""
    echo "FAIL: smoke-test exited $SMOKE_EXIT inside the fresh install."
    exit 1
fi

# The smoke script prints 'Summary: N errors, M warnings' near the end. Treat
# any non-zero count as a fail for the strict CI gate.
SUMMARY_LINE="$(grep -E '^Summary:' "$OUTPUT_FILE" | tail -n1 || true)"
if [ -z "$SUMMARY_LINE" ]; then
    echo ""
    echo "FAIL: could not find 'Summary:' line in smoke output."
    exit 1
fi

ERRORS=$(echo "$SUMMARY_LINE" | sed -nE 's/^Summary: ([0-9]+) errors, ([0-9]+) warnings.*/\1/p')
WARNINGS=$(echo "$SUMMARY_LINE" | sed -nE 's/^Summary: ([0-9]+) errors, ([0-9]+) warnings.*/\2/p')
ERRORS=${ERRORS:-0}
WARNINGS=${WARNINGS:-0}

echo ""
echo "Fresh-install summary: $ERRORS errors, $WARNINGS warnings."
if [ "$ERRORS" != "0" ] || [ "$WARNINGS" != "0" ]; then
    echo "FAIL: fresh install must produce 0 errors and 0 warnings."
    exit 1
fi
echo "Fresh install passed (0 errors, 0 warnings)."
exit 0

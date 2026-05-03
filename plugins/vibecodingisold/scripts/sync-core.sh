#!/usr/bin/env bash
# vibecodingisold Core Sync (POSIX)
#
# Re-vendors the canonical core/ from the repo root into the plugin tree.
# Run after editing any file under repo-root/core/ to propagate changes
# into the plugin distribution. CI will fail if the two trees drift.

set -e

PLUGIN_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PLUGIN_CORE="$PLUGIN_ROOT/core"
REPO_ROOT="$(cd "$PLUGIN_ROOT/../.." && pwd)"
REPO_CORE="$REPO_ROOT/core"

if [ ! -d "$REPO_CORE" ]; then
    echo "ERROR: Repo-root core/ not found at $REPO_CORE"
    echo "This script must be run from inside the vibecodingisold repo."
    exit 1
fi

echo "Syncing canonical core/"
echo "  From: $REPO_CORE"
echo "  To:   $PLUGIN_CORE"
echo ""

rm -rf "$PLUGIN_CORE"
cp -r "$REPO_CORE" "$PLUGIN_CORE"

FILE_COUNT=$(find "$PLUGIN_CORE" -type f | wc -l)
echo "Sync complete. $FILE_COUNT files vendored."
echo ""
echo "Next: commit the change with message 'chore: re-vendor core/ into plugin'"

#!/usr/bin/env python3
"""
validate-plugin-sync.py — Plugin core/ vendoring drift checker.

Compares core/ (root, canonical) against plugins/vibecodingisold/core/
(vendored mirror) byte-for-byte. Drift means a maintainer edited the canonical
source but did not re-run plugins/vibecodingisold/scripts/sync-core.{sh,ps1},
which would cause the plugin distribution to ship stale knowledge.

Exit codes:
  0  trees are byte-identical
  1  drift detected (file added, removed, or differing content)
  2  invariant failure (a tree is missing entirely)
"""
from __future__ import annotations

import hashlib
import io
import sys
from dataclasses import dataclass
from pathlib import Path

# Force UTF-8 stdout/stderr (Windows console fallback to cp1252 trips on em-dashes).
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
if sys.stderr.encoding and sys.stderr.encoding.lower() != "utf-8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

REPO_ROOT = Path(__file__).resolve().parents[2]
CANONICAL_CORE = REPO_ROOT / "core"
PLUGIN_CORE = REPO_ROOT / "plugins" / "vibecodingisold" / "core"


@dataclass
class Drift:
    kind: str  # 'missing-in-plugin' | 'missing-in-canonical' | 'content-diff'
    relative_path: str
    canonical_sha256: str | None
    plugin_sha256: str | None


def hash_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def collect_files(root: Path) -> dict[str, Path]:
    out: dict[str, Path] = {}
    if not root.is_dir():
        return out
    for path in root.rglob("*"):
        if path.is_file():
            rel = path.relative_to(root).as_posix()
            out[rel] = path
    return out


def main() -> int:
    if not CANONICAL_CORE.is_dir():
        sys.stderr.write(f"ERROR: canonical core/ not found at {CANONICAL_CORE}\n")
        return 2
    if not PLUGIN_CORE.is_dir():
        sys.stderr.write(
            f"ERROR: plugin vendored core/ not found at {PLUGIN_CORE}\n"
            "If you regenerated the plugin tree from scratch, run:\n"
            "  bash plugins/vibecodingisold/scripts/sync-core.sh\n"
        )
        return 2

    canonical = collect_files(CANONICAL_CORE)
    plugin = collect_files(PLUGIN_CORE)

    drifts: list[Drift] = []
    all_keys = sorted(set(canonical) | set(plugin))
    for rel in all_keys:
        c_path = canonical.get(rel)
        p_path = plugin.get(rel)
        if c_path and not p_path:
            drifts.append(Drift("missing-in-plugin", rel, hash_file(c_path), None))
            continue
        if p_path and not c_path:
            drifts.append(Drift("missing-in-canonical", rel, None, hash_file(p_path)))
            continue
        # Both exist — compare hashes.
        c_hash = hash_file(c_path)  # type: ignore[arg-type]
        p_hash = hash_file(p_path)  # type: ignore[arg-type]
        if c_hash != p_hash:
            drifts.append(Drift("content-diff", rel, c_hash, p_hash))

    print("Plugin core/ vendoring report")
    print("=============================")
    print(f"Canonical: {CANONICAL_CORE.relative_to(REPO_ROOT).as_posix()}")
    print(f"Vendored:  {PLUGIN_CORE.relative_to(REPO_ROOT).as_posix()}")
    print(f"Files (canonical): {len(canonical)}")
    print(f"Files (plugin):    {len(plugin)}")
    print("")

    if not drifts:
        print("Trees are byte-identical.")
        return 0

    print(f"DRIFT — {len(drifts)} difference(s):")
    for d in drifts:
        if d.kind == "missing-in-plugin":
            print(f"  [missing-in-plugin]    {d.relative_path}  (canonical sha256={d.canonical_sha256[:12]}...)")
        elif d.kind == "missing-in-canonical":
            print(f"  [missing-in-canonical] {d.relative_path}  (plugin sha256={d.plugin_sha256[:12]}...)")
        else:
            print(
                f"  [content-diff]         {d.relative_path}  "
                f"(canonical={d.canonical_sha256[:12]}... plugin={d.plugin_sha256[:12]}...)"
            )
    print("")
    print(
        "Fix: re-vendor by running\n"
        "  bash plugins/vibecodingisold/scripts/sync-core.sh\n"
        "(or .\\plugins\\vibecodingisold\\scripts\\sync-core.ps1 on Windows)\n"
        "and commit the result."
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

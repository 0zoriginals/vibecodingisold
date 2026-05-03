#!/usr/bin/env python3
"""
validate-cross-references.py — Cross-reference resolver.

Walks every role file plus core/_cross-references.md and confirms every
`<role>.md Item N` reference resolves to an actual item. Catches typos,
stale references, and renamed items.

The Item index is built once from core/roles/*.md by scanning `### Item N — ...`
headings. References pointing at non-existent role files or unknown item IDs
become errors. References embedded in fenced code blocks are skipped because
they may legitimately illustrate hypothetical examples.

Exit codes:
  0  every parseable cross-reference resolves
  1  one or more broken references
  2  invariant failure (missing role directory, etc.)
"""
from __future__ import annotations

import io
import re
import sys
from dataclasses import dataclass
from pathlib import Path

# Force UTF-8 stdout/stderr (Windows console fallback to cp1252 trips on em-dashes).
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
if sys.stderr.encoding and sys.stderr.encoding.lower() != "utf-8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

REPO_ROOT = Path(__file__).resolve().parents[2]
ROLES_DIR = REPO_ROOT / "core" / "roles"
CROSS_REF_INDEX_PATH = REPO_ROOT / "core" / "_cross-references.md"

ROLE_FILES = [
    "architect.md",
    "backend.md",
    "database.md",
    "security.md",
    "devops.md",
    "sre.md",
    "qa.md",
]

ITEM_HEADING_RE = re.compile(r"^###\s+Item\s+(?P<id>(?:C|F)?\d+)\b")
# Reference patterns we resolve. Both shapes occur in the corpus:
#   1. `architect.md Item 8`        (cross_references field 8 in role files)
#   2. `architect.md Item 8 ↔ ...`  (lines in _cross-references.md)
#   3. `Item 8 ↔ Item 12`           (intra-file cross-link, current role implied)
REF_RE = re.compile(
    r"\b(?P<role>architect|backend|database|security|devops|sre|qa)\.md\s+Item\s+(?P<id>(?:C|F)?\d+)",
    re.IGNORECASE,
)


@dataclass
class BrokenRef:
    source_file: str
    line_number: int
    raw_line: str
    target_role: str
    target_id: str


def build_item_index() -> dict[tuple[str, str], str]:
    """(role_file, item_id) -> heading title."""
    index: dict[tuple[str, str], str] = {}
    for role_file in ROLE_FILES:
        path = ROLES_DIR / role_file
        if not path.exists():
            continue
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            m = ITEM_HEADING_RE.match(raw_line)
            if m:
                index[(role_file, m.group("id"))] = raw_line.strip()
    return index


def iter_lines_outside_fences(text: str):
    in_fence = False
    for n, line in enumerate(text.splitlines(), start=1):
        stripped = line.lstrip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        yield n, line


def find_refs(file_label: str, text: str, item_index: dict[tuple[str, str], str]) -> list[BrokenRef]:
    broken: list[BrokenRef] = []
    for n, line in iter_lines_outside_fences(text):
        for m in REF_RE.finditer(line):
            target_role = f"{m.group('role').lower()}.md"
            target_id = m.group("id")
            if (target_role, target_id) not in item_index:
                broken.append(
                    BrokenRef(
                        source_file=file_label,
                        line_number=n,
                        raw_line=line.strip()[:200],
                        target_role=target_role,
                        target_id=target_id,
                    )
                )
    return broken


def main() -> int:
    if not ROLES_DIR.is_dir():
        sys.stderr.write(f"ERROR: roles directory not found: {ROLES_DIR}\n")
        return 2

    item_index = build_item_index()
    if not item_index:
        sys.stderr.write("ERROR: no items parsed from core/roles/*.md\n")
        return 2

    print("Cross-reference resolution report")
    print("=================================")
    print(f"Items indexed: {len(item_index)}")
    print("")

    broken: list[BrokenRef] = []

    # Role-file scan (covers each item's field 8 plus prose mentions).
    for role_file in ROLE_FILES:
        path = ROLES_DIR / role_file
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        broken.extend(find_refs(f"core/roles/{role_file}", text, item_index))

    # Top-level cross-reference index.
    if CROSS_REF_INDEX_PATH.exists():
        text = CROSS_REF_INDEX_PATH.read_text(encoding="utf-8")
        broken.extend(find_refs("core/_cross-references.md", text, item_index))
    else:
        print("WARNING: core/_cross-references.md not found; skipping index scan.")

    if not broken:
        print("All cross-references resolve.")
        return 0

    # Group by source file for readability.
    print(f"BROKEN — {len(broken)} unresolved reference(s):")
    by_file: dict[str, list[BrokenRef]] = {}
    for b in broken:
        by_file.setdefault(b.source_file, []).append(b)
    for f, refs in by_file.items():
        print("")
        print(f"{f}")
        for r in refs:
            print(
                f"  line {r.line_number}: target '{r.target_role} Item {r.target_id}' "
                f"not found"
            )
            print(f"    > {r.raw_line}")
    print("")
    print(
        "Fix: update each broken reference to point at an existing item, or "
        "remove the cross-reference if the target was intentionally retired."
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

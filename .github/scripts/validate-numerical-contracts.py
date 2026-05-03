#!/usr/bin/env python3
"""
validate-numerical-contracts.py — Cross-file alignment checker.

Reads the 8 Numerical Contracts from core/_conflict-resolutions.md (last table
in the document, headed `## Numerical contracts that must align across files`)
and verifies every referenced role file mentions the canonical value at least
once. Drift between files is the exact failure mode this gate exists to prevent.

Each contract is encoded with one or more grep-style probes (case-insensitive).
A contract passes for a file when at least one probe matches in that file.

Exit codes:
  0  every contract aligns in every referenced file
  1  one or more drifts detected
  2  invariant failure (conflict-resolutions.md missing, table parse error)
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
CONFLICTS_PATH = REPO_ROOT / "core" / "_conflict-resolutions.md"


@dataclass
class Contract:
    """One Numerical Contract — concept + canonical value + the files that must mention it."""

    concept: str
    canonical_value: str
    files: list[str]
    # Probes: each (label, pattern) — at least one must match per file.
    probes: list[tuple[str, re.Pattern[str]]]


# Canonical contracts. Patterns are deliberately permissive on whitespace and
# punctuation so legitimate prose variants ('24 h', '24-hour TTL', '24 hours')
# all pass, while complete absence does not. Updates to the canonical table in
# _conflict-resolutions.md must also be reflected here.
CONTRACTS: list[Contract] = [
    Contract(
        concept="Idempotency-Key TTL",
        canonical_value="24 hours",
        files=["architect.md", "backend.md"],
        probes=[
            (
                "24 hour TTL near 'idempotency'",
                re.compile(
                    r"(?is)idempot[\s\S]{0,400}?\b24\s*(?:hours?|h)\b"
                    r"|\b24\s*(?:hours?|h)\b[\s\S]{0,400}?idempot",
                ),
            ),
        ],
    ),
    Contract(
        concept="Liveness handler timeout",
        canonical_value="<2s",
        files=["backend.md", "devops.md", "sre.md"],
        probes=[
            (
                "liveness/handler within 2s",
                re.compile(
                    r"(?is)liveness[\s\S]{0,300}?(?:<\s*2\s*s|under\s*2\s*s|2\s*s(?:econd)?s?\b|2-?second)"
                    r"|(?:<\s*2\s*s|2\s*second)[\s\S]{0,300}?liveness"
                ),
            ),
        ],
    ),
    Contract(
        concept="terminationGracePeriodSeconds floor",
        canonical_value="30s",
        files=["backend.md", "devops.md"],
        probes=[
            (
                "terminationGracePeriodSeconds floor of 30s",
                re.compile(
                    r"(?is)terminationGracePeriodSeconds[\s\S]{0,400}?(?:30\s*s\b|30\s*seconds?\b|30-?second)"
                    r"|(?:30\s*s\b|30\s*seconds?\b|30-?second)[\s\S]{0,200}?terminationGracePeriodSeconds"
                ),
            ),
        ],
    ),
    Contract(
        concept="Webhook timestamp tolerance",
        canonical_value="300s (5 min)",
        files=["backend.md", "security.md"],
        probes=[
            (
                "300 seconds / 5 minute tolerance near webhook/timestamp",
                re.compile(
                    r"(?is)(?:webhook|timestamp|replay)[\s\S]{0,400}?(?:\b300\s*s\b|\b300\s*seconds?\b|\b5\s*(?:min|minute)s?\b)"
                    r"|(?:\b300\s*s\b|\b300\s*seconds?\b|\b5\s*(?:min|minute)s?\b)[\s\S]{0,400}?(?:webhook|timestamp|replay)"
                ),
            ),
        ],
    ),
    Contract(
        concept="Vuln-scan HIGH+CRITICAL gate",
        canonical_value="BLOCK with available fix",
        files=["devops.md", "security.md", "qa.md"],
        probes=[
            (
                "HIGH/CRITICAL block + available fix",
                re.compile(
                    r"(?is)(?:HIGH|CRITICAL)[\s\S]{0,500}?(?:block|fail|reject)[\s\S]{0,300}?(?:fix|available)"
                    r"|(?:block|fail|reject)[\s\S]{0,500}?(?:HIGH|CRITICAL)[\s\S]{0,300}?(?:fix|available)"
                ),
            ),
        ],
    ),
    Contract(
        concept="Secret rotation cadence",
        canonical_value="90 days",
        files=["security.md", "devops.md"],
        probes=[
            (
                "90-day rotation",
                re.compile(
                    r"(?is)\b90[-\s]*days?\b[\s\S]{0,400}?(?:rotat|secret|credential|key|webhook)"
                    r"|(?:rotat|secret|credential|key|webhook)[\s\S]{0,400}?\b90[-\s]*days?\b"
                ),
            ),
        ],
    ),
    Contract(
        concept="Active-passive RPO/RTO floor",
        canonical_value="5min RPO / 30min RTO",
        files=["architect.md", "devops.md"],
        probes=[
            (
                "active-passive 5min RPO / 30min RTO",
                re.compile(
                    r"(?is)(?:active[-\s]*passive|warm\s*standby)[\s\S]{0,800}?"
                    r"(?:5\s*(?:min|minute)s?|RPO[\s\S]{0,80}?5)"
                    r"[\s\S]{0,400}?(?:30\s*(?:min|minute)s?|RTO[\s\S]{0,80}?30)"
                ),
            ),
        ],
    ),
    Contract(
        concept="Active-active RPO/RTO floor",
        canonical_value="<1min RPO / 5min RTO",
        files=["architect.md", "devops.md"],
        probes=[
            (
                "active-active <1min RPO / 5min RTO",
                re.compile(
                    r"(?is)active[-\s]*active[\s\S]{0,1000}?"
                    r"(?:<\s*1\s*(?:min|minute)|RPO[\s\S]{0,80}?(?:<\s*1|sub-?minute))"
                    r"[\s\S]{0,400}?(?:5\s*(?:min|minute)|RTO[\s\S]{0,80}?5)"
                ),
            ),
        ],
    ),
]


def verify_table_present() -> bool:
    """Sanity check: the canonical table heading still exists in the source."""
    if not CONFLICTS_PATH.exists():
        sys.stderr.write(f"ERROR: {CONFLICTS_PATH} not found\n")
        return False
    text = CONFLICTS_PATH.read_text(encoding="utf-8")
    if "Numerical contracts that must align across files" not in text:
        sys.stderr.write(
            "ERROR: heading 'Numerical contracts that must align across files' not "
            "found in _conflict-resolutions.md. Update this script's CONTRACTS "
            "list to match any rename, or restore the heading.\n"
        )
        return False
    return True


def main() -> int:
    if not verify_table_present():
        return 2

    drifts: list[str] = []
    print("Numerical contract alignment report")
    print("===================================")
    print(f"Source of truth: core/_conflict-resolutions.md")
    print(f"Contracts checked: {len(CONTRACTS)}")
    print("")

    for c in CONTRACTS:
        print(f"- {c.concept}  (canonical: {c.canonical_value})")
        for fname in c.files:
            path = ROLES_DIR / fname
            if not path.exists():
                drifts.append(f"{c.concept}: file missing — {path}")
                print(f"    x core/roles/{fname}: file missing")
                continue
            text = path.read_text(encoding="utf-8")
            matched_probe: str | None = None
            for label, pat in c.probes:
                if pat.search(text):
                    matched_probe = label
                    break
            if matched_probe:
                print(f"    + core/roles/{fname}: matched ({matched_probe})")
            else:
                drifts.append(
                    f"{c.concept} not found in core/roles/{fname} "
                    f"(canonical value: {c.canonical_value})"
                )
                print(
                    f"    x core/roles/{fname}: canonical value '{c.canonical_value}' "
                    "not detected"
                )

    print("")
    if drifts:
        print(f"DRIFT — {len(drifts)} alignment failure(s):")
        for d in drifts:
            print(f"  - {d}")
        print("")
        print(
            "Fix: update each affected role file to mention the canonical value "
            "verbatim, or update _conflict-resolutions.md if the canonical changed."
        )
        return 1
    print("All Numerical Contracts aligned across all referenced files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

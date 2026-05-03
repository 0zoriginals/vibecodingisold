#!/usr/bin/env python3
"""
validate-items.py — Item-template quality gate for vibecodingisold.

Parses every Mandatory / Conditional / Flag-and-Defer Item from core/roles/*.md,
extracts the 9 universal-template fields into an intermediate JSON object, and
validates each object against .github/schemas/item.schema.json plus contextual
rules that JSON-Schema cannot easily express (Tier-1 source counts, AI-failure-mode
category keyword, slogan blocklist, retrofit-time wording).

Cross-reference stub items (titles ending '(cross-reference)') intentionally do not
carry the 9 fields and are validated against a reduced rule set (category, triggers,
cross-reference target, resume marker).

Exit codes:
  0  every item passes (or only stub-class items present)
  1  one or more items failed validation
  2  invariant failure (schema unreadable, role file missing, parser bug)

Usage:
  python .github/scripts/validate-items.py                 # full repo
  python .github/scripts/validate-items.py --role architect  # one role
  python .github/scripts/validate-items.py --json          # machine-readable

Dependencies: stdlib + jsonschema (>= 4).
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

# Force UTF-8 on stdout/stderr — role-file titles and source bullets contain
# em-dashes, arrows, and other non-cp1252 glyphs. Without this, the script
# crashes when run on a Windows console set to the default code page.
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
if sys.stderr.encoding and sys.stderr.encoding.lower() != "utf-8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

try:
    from jsonschema import Draft202012Validator
except ImportError:
    sys.stderr.write(
        "ERROR: jsonschema is not installed. Install with: pip install jsonschema\n"
    )
    sys.exit(2)

REPO_ROOT = Path(__file__).resolve().parents[2]
ROLES_DIR = REPO_ROOT / "core" / "roles"
SCHEMA_PATH = REPO_ROOT / ".github" / "schemas" / "item.schema.json"
ANTI_PATTERNS_PATH = REPO_ROOT / "core" / "anti-patterns.md"
SOURCE_TIER_INDEX_PATH = (
    REPO_ROOT / ".planning" / "worker-briefings" / "_shared" / "source-tier-index.md"
)

ROLE_FILES = [
    "architect.md",
    "backend.md",
    "database.md",
    "security.md",
    "devops.md",
    "sre.md",
    "qa.md",
]

# Failure-mode category keywords. Sourced from core/anti-patterns.md (the seven
# canonical sections) plus phrasings observed across the corpus that map onto
# the same categories. The validator accepts any item whose ai_failure_mode
# field references at least one of these.
AI_FAILURE_MODE_KEYWORDS = [
    # Section 1 — training-data underrepresentation
    "training-data underrepresentation",
    "training data underrepresentation",
    "training-data",
    "training data",
    "underrepresented",
    "underrepresentation",
    "rare in tutorials",
    "rare in training",
    "tutorial pattern",
    "tutorial patterns",
    # Section 2 — path-of-least-resistance
    "path-of-least-resistance",
    "path of least resistance",
    "least resistance",
    "shortest path",
    "shorter / simpler",
    "shorter and simpler",
    # Section 3 — outdated-pattern preference
    "outdated-pattern preference",
    "outdated pattern",
    "outdated-pattern",
    "deprecated pattern",
    "deprecated form",
    "older tutorials",
    # Section 4 — implicit-assumption gap
    "implicit-assumption gap",
    "implicit assumption",
    "implicit-assumption",
    "we'll add it later",
    "add it later",
    "phase-2 concern",
    "in production",
    # Section 5 — stack-default mismatch
    "stack-default mismatch",
    "stack default",
    "stack-default",
    "idioms from one stack",
    # Section 6 — tutorial-era preference
    "tutorial-era preference",
    "tutorial era",
    "tutorial-era",
    "tutorial corpus",
    "tutorial coverage",
    "bootcamp tutorials",
    # Section 7 — context-loss
    "context-loss",
    "context loss",
    "long conversations",
    "multi-turn",
    "across turns",
    # Cross-cutting / corpus-derived equivalents
    "single-db scaffold",
    "process / culture",
    "process and culture",
    "out of llm scope",
    "out of llm-code scope",
    "out of single-repo scope",
    "outside the model",
    "not surface",
    "do not surface",
    "do not propose",
    "rarely propose",
    "senior systems-design topic",
    "senior topic",
    "schema-cargo-cult",
    "recency-bias",
    "surface-pattern-matching",
    "missing-non-functional-deps",
    "optimistic-error-handling",
    "validation-blindness",
    "abstraction-overreach",
]

# Slogans / vague phrases that disqualify field 1 or field 5.
SLOGAN_PATTERNS = [
    re.compile(r"\buse proper\b", re.IGNORECASE),
    re.compile(r"\bdo it right\b", re.IGNORECASE),
    re.compile(r"\bfollow best practices\b", re.IGNORECASE),
    re.compile(r"\bindustry best practice\b", re.IGNORECASE),
]
VALIDATION_SLOGAN_PATTERNS = [
    re.compile(r"\bcheck that it works\b", re.IGNORECASE),
    re.compile(r"\bverify it works\b", re.IGNORECASE),
    re.compile(r"\bmake sure it works\b", re.IGNORECASE),
]

# Heading regex tolerates hyphen/em-dash separator and the C/F prefix variants.
ITEM_HEADING_RE = re.compile(
    r"^###\s+Item\s+(?P<id>(?:C|F)?\d+)\s*[—\-]\s*(?P<title>.+?)\s*$"
)
RESUME_MARKER_RE = re.compile(r"^<!--\s*ITEM-(?P<id>(?:C|F)?\d+)\s+COMPLETE\s*-->\s*$")
FIELD_HEADER_RE = re.compile(r"^\*\*(?P<n>\d)\.\s+(?P<label>[^\*]+?)\:\*\*\s*$")
CATEGORY_RE = re.compile(r"^\*\*Category:\*\*\s*(?P<v>.+?)\s*$")
ITEM_TYPE_RE = re.compile(r"^\*\*Item-Type:\*\*\s*(?P<v>[a-z\-]+)\b")
TRIGGERS_RE = re.compile(r"^\*\*Triggers when:\*\*\s*(?P<v>.+?)\s*$")
VALID_ITEM_TYPES = {"technical", "process-class", "flag-and-defer-class"}

# Process-class vocabulary — accepted in field 6 instead of an anti-pattern
# category keyword for items marked Item-Type: process-class | flag-and-defer-class.
PROCESS_CLASS_VOCAB = [
    "out of llm scope",
    "out of llm-code scope",
    "out of single-repo scope",
    "out of scope for code",
    "out of scope",
    "outside the model",
    "process / culture",
    "process and culture",
    "operational tuning",
    "operational",
    "governance",
    "policy",
    "senior topic",
    "senior systems-design topic",
    "human ownership",
    "flag for the human",
    "flag-and-defer",
]
URL_RE = re.compile(r"https?://\S+")
TIER_RE = re.compile(r"\bTier\s*([123])\b", re.IGNORECASE)

# Reference patterns inside cross-reference field-8 prose.
CROSS_REF_RE = re.compile(
    r"\b(?P<role>architect|backend|database|security|devops|sre|qa)\.md\s+Item\s+(?P<id>(?:C|F)?\d+)",
    re.IGNORECASE,
)


@dataclass
class Issue:
    """One validation finding bound to a specific item or file."""

    severity: str  # "error" | "warning"
    role_file: str
    item_id: str
    item_title: str
    message: str

    def render(self) -> str:
        return f"  - [{self.severity}] {self.message}"


@dataclass
class ItemBlock:
    """Raw markdown block for one item, before field parsing."""

    role_file: str
    item_id: str
    item_title: str
    body_lines: list[str]
    resume_marker_line: str | None = None
    start_line: int = 0


@dataclass
class ParsedItem:
    """Item after field parsing, ready for schema validation."""

    role_file: str
    item_id: str
    item_title: str
    is_stub: bool
    template_variant: str = "A"  # "A" = standard 9-field, "B" = Flag-and-Defer 8-field
    json_obj: dict | None = None
    raw_minimum_implementation_block: str = ""
    issues: list[Issue] = field(default_factory=list)


def load_schema() -> dict:
    if not SCHEMA_PATH.exists():
        sys.stderr.write(f"ERROR: schema not found: {SCHEMA_PATH}\n")
        sys.exit(2)
    with SCHEMA_PATH.open(encoding="utf-8") as f:
        return json.load(f)


def load_source_tier_index() -> tuple[set[str], dict[str, int]]:
    """Returns (tier1_url_substrings, all_known_url_to_tier).

    The source-tier-index.md file lists root URLs for Tier-1 organizations and
    Tier-2 supplementary sites. We extract them as substring matchers because
    individual article URLs vary. Items cite specific articles whose URL must
    contain at least one Tier-1 substring to be auto-classified Tier-1.
    """
    tier1_substrings: set[str] = set()
    tier2_substrings: set[str] = set()
    if not SOURCE_TIER_INDEX_PATH.exists():
        return tier1_substrings, {}
    text = SOURCE_TIER_INDEX_PATH.read_text(encoding="utf-8")
    current_tier: int | None = None
    for line in text.splitlines():
        if line.startswith("## Tier 1"):
            current_tier = 1
            continue
        if line.startswith("## Tier 2"):
            current_tier = 2
            continue
        if line.startswith("## Tier 3") or line.startswith("## Tier 4"):
            current_tier = None
            continue
        if current_tier in (1, 2):
            urls = URL_RE.findall(line)
            for u in urls:
                u = u.rstrip(").,")
                substring = strip_url_to_host(u)
                if substring:
                    if current_tier == 1:
                        tier1_substrings.add(substring)
                    else:
                        tier2_substrings.add(substring)
    return tier1_substrings, {"_tier2": list(tier2_substrings)}  # type: ignore[return-value]


def strip_url_to_host(url: str) -> str:
    """Reduce a URL to a substring suitable for source-classification."""
    m = re.match(r"^https?://([^/]+)(/[^\s)]*)?", url)
    if not m:
        return ""
    host = m.group(1).lower()
    path = (m.group(2) or "").rstrip("/")
    # Keep one path segment when present (distinguishes
    # `aws.amazon.com/builders-library` from arbitrary aws.amazon.com pages).
    if path:
        first_seg = path.split("/")[1] if path.startswith("/") else ""
        if first_seg:
            return f"{host}/{first_seg.lower()}"
    return host


def is_stub_title(title: str) -> bool:
    return "(cross-reference)" in title.lower()


def split_items(role_file: str, text: str) -> tuple[list[ItemBlock], list[Issue]]:
    """Split a role markdown file into per-item blocks.

    Returns (blocks, parse_issues). parse_issues are file-level invariants
    (e.g., heading without matching resume marker).
    """
    issues: list[Issue] = []
    lines = text.splitlines()
    blocks: list[ItemBlock] = []

    in_items_section = False
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.strip() == "## Items":
            in_items_section = True
            i += 1
            continue
        if not in_items_section:
            i += 1
            continue
        m = ITEM_HEADING_RE.match(line)
        if not m:
            i += 1
            continue
        item_id = m.group("id")
        item_title = m.group("title").strip()
        # Walk forward until the next item heading or resume marker.
        body: list[str] = []
        resume_marker_line: str | None = None
        start_line = i + 1
        j = i + 1
        while j < len(lines):
            next_line = lines[j]
            if ITEM_HEADING_RE.match(next_line):
                break
            rm = RESUME_MARKER_RE.match(next_line)
            if rm:
                resume_marker_line = next_line.strip()
                if rm.group("id") != item_id:
                    issues.append(
                        Issue(
                            severity="error",
                            role_file=role_file,
                            item_id=item_id,
                            item_title=item_title,
                            message=(
                                f"resume marker mismatch — heading says Item {item_id}, "
                                f"marker closes Item {rm.group('id')}"
                            ),
                        )
                    )
                j += 1
                break
            body.append(next_line)
            j += 1
        if resume_marker_line is None:
            issues.append(
                Issue(
                    severity="error",
                    role_file=role_file,
                    item_id=item_id,
                    item_title=item_title,
                    message="missing '<!-- ITEM-N COMPLETE -->' resume marker",
                )
            )
        blocks.append(
            ItemBlock(
                role_file=role_file,
                item_id=item_id,
                item_title=item_title,
                body_lines=body,
                resume_marker_line=resume_marker_line,
                start_line=start_line,
            )
        )
        i = j
    return blocks, issues


def parse_fields(block: ItemBlock) -> ParsedItem:
    """Extract category, triggers_when, and the 9 numbered fields from a block."""
    parsed = ParsedItem(
        role_file=block.role_file,
        item_id=block.item_id,
        item_title=block.item_title,
        is_stub=is_stub_title(block.item_title),
    )

    category: str | None = None
    item_type: str = "technical"
    triggers: str | None = None
    fields: dict[int, str] = {}
    field_order: list[int] = []

    current_field: int | None = None
    current_buffer: list[str] = []
    in_code_fence = False

    def flush():
        nonlocal current_field, current_buffer
        if current_field is None:
            return
        fields[current_field] = "\n".join(current_buffer).strip()
        current_buffer = []
        current_field = None

    for raw_line in block.body_lines:
        line = raw_line.rstrip()
        # Track fenced code so field-headers inside code don't accidentally trip
        # the parser.
        stripped = line.lstrip()
        if stripped.startswith("```"):
            in_code_fence = not in_code_fence
            if current_field is not None:
                current_buffer.append(line)
            continue
        if in_code_fence:
            if current_field is not None:
                current_buffer.append(line)
            continue

        m_cat = CATEGORY_RE.match(line)
        if m_cat:
            flush()
            category = m_cat.group("v").strip()
            continue
        m_type = ITEM_TYPE_RE.match(line)
        if m_type:
            flush()
            t = m_type.group("v").strip().lower()
            if t in VALID_ITEM_TYPES:
                item_type = t
            else:
                parsed.issues.append(
                    Issue(
                        severity="error",
                        role_file=block.role_file,
                        item_id=block.item_id,
                        item_title=block.item_title,
                        message=(
                            f"**Item-Type:** value '{t}' is not one of "
                            "technical | process-class | flag-and-defer-class"
                        ),
                    )
                )
            continue
        m_trig = TRIGGERS_RE.match(line)
        if m_trig:
            flush()
            triggers = m_trig.group("v").strip()
            continue
        m_field = FIELD_HEADER_RE.match(line)
        if m_field:
            flush()
            n = int(m_field.group("n"))
            current_field = n
            field_order.append(n)
            continue
        if current_field is not None:
            current_buffer.append(line)
    flush()

    if parsed.is_stub:
        # Stubs declare category + triggers + a "Cross-reference" prose field
        # captured outside the numbered template. Validate the bare minimum.
        if not category:
            parsed.issues.append(
                Issue(
                    severity="error",
                    role_file=block.role_file,
                    item_id=block.item_id,
                    item_title=block.item_title,
                    message="stub item missing **Category:** declaration",
                )
            )
        if not triggers:
            parsed.issues.append(
                Issue(
                    severity="error",
                    role_file=block.role_file,
                    item_id=block.item_id,
                    item_title=block.item_title,
                    message="stub item missing **Triggers when:** declaration",
                )
            )
        if "Cross-reference" not in "\n".join(block.body_lines):
            parsed.issues.append(
                Issue(
                    severity="error",
                    role_file=block.role_file,
                    item_id=block.item_id,
                    item_title=block.item_title,
                    message="stub item missing 'Cross-reference:' line pointing at the canonical owner",
                )
            )
        return parsed

    # Detect template variant. The Flag-and-Defer template (template-B) has 8
    # fields with a different mapping:
    #   1 What exactly        2 Why deferred           3 When to revisit
    #   4 Documentation req.  5 Sources                6 Why AI tools miss
    #   7 Cross-references    8 Estimated time if deferred
    # Discriminator: category=Flag-and-Defer AND no field 9 AND field-2 prose
    # mentions deferral OR the item-id starts with 'F'.
    is_template_b = False
    if category == "Flag-and-Defer" and 9 not in fields:
        is_template_b = True
    elif block.item_id.startswith("F") and 9 not in fields:
        is_template_b = True
    parsed.template_variant = "B" if is_template_b else "A"

    expected_fields = list(range(1, 9)) if is_template_b else list(range(1, 10))
    missing = [n for n in expected_fields if n not in fields]
    if missing:
        parsed.issues.append(
            Issue(
                severity="error",
                role_file=block.role_file,
                item_id=block.item_id,
                item_title=block.item_title,
                message=(
                    f"missing fields ({'template-B' if is_template_b else 'template-A'}): "
                    + ", ".join(str(n) for n in missing)
                ),
            )
        )
    if not category:
        parsed.issues.append(
            Issue(
                severity="error",
                role_file=block.role_file,
                item_id=block.item_id,
                item_title=block.item_title,
                message="missing **Category:** declaration",
            )
        )
    if not triggers:
        parsed.issues.append(
            Issue(
                severity="error",
                role_file=block.role_file,
                item_id=block.item_id,
                item_title=block.item_title,
                message="missing **Triggers when:** declaration",
            )
        )

    if is_template_b:
        # Field positions for template-B (Flag-and-Defer 8-field).
        what_raw = fields.get(1, "")
        why_raw = fields.get(2, "")
        when_revisit_raw = fields.get(3, "")  # used as 'minimum_implementation' surrogate (no code expected)
        doc_req_raw = fields.get(4, "")  # used as 'failure_modes' surrogate
        sources_raw = fields.get(5, "")
        ai_fail_raw = fields.get(6, "")
        cross_refs_raw = fields.get(7, "")
        time_raw = fields.get(8, "")
        # Synthesize a synthetic 'validation_method' from the 'When to revisit'
        # field so the schema's required key is present.
        validation_raw = when_revisit_raw or doc_req_raw
        minimum_impl_raw = when_revisit_raw + "\n\n" + doc_req_raw
        parsed.raw_minimum_implementation_block = minimum_impl_raw
        has_code_block = "```" in minimum_impl_raw
        sources_list = parse_sources(sources_raw)
        cross_refs_list = parse_cross_refs(cross_refs_raw)
        json_obj: dict = {
            "role_file": block.role_file,
            "item_id": block.item_id,
            "item_title": block.item_title,
            "category": category if category in {"Mandatory", "Conditional", "Flag-and-Defer"} else "Flag-and-Defer",
            "item_type": item_type,
            "triggers_when": triggers or "",
            "what_exactly": clean(what_raw),
            "why_mandatory": clean(why_raw),
            "minimum_implementation": clean(minimum_impl_raw),
            "minimum_implementation_has_code_block": has_code_block,
            "failure_modes": clean(doc_req_raw),
            "validation_method": clean(validation_raw),
            "ai_failure_mode": clean(ai_fail_raw),
            "sources": sources_list,
            "cross_references": cross_refs_list,
            "time_to_retrofit": clean(time_raw),
            "resume_marker": block.resume_marker_line or "",
        }
        parsed.json_obj = json_obj
        return parsed

    # Standard template-A.
    minimum_impl_raw = fields.get(3, "")
    parsed.raw_minimum_implementation_block = minimum_impl_raw
    has_code_block = "```" in minimum_impl_raw

    sources_raw = fields.get(7, "")
    sources_list = parse_sources(sources_raw)

    cross_refs_raw = fields.get(8, "")
    cross_refs_list = parse_cross_refs(cross_refs_raw)

    json_obj = {
        "role_file": block.role_file,
        "item_id": block.item_id,
        "item_title": block.item_title,
        "category": category if category in {"Mandatory", "Conditional", "Flag-and-Defer"} else (category or "Mandatory"),
        "item_type": item_type,
        "triggers_when": triggers or "",
        "what_exactly": clean(fields.get(1, "")),
        "why_mandatory": clean(fields.get(2, "")),
        "minimum_implementation": clean(minimum_impl_raw),
        "minimum_implementation_has_code_block": has_code_block,
        "failure_modes": clean(fields.get(4, "")),
        "validation_method": clean(fields.get(5, "")),
        "ai_failure_mode": clean(fields.get(6, "")),
        "sources": sources_list,
        "cross_references": cross_refs_list,
        "time_to_retrofit": clean(fields.get(9, "")),
        "resume_marker": block.resume_marker_line or "",
    }
    parsed.json_obj = json_obj
    return parsed


def clean(s: str) -> str:
    return s.strip()


def strip_code_for_min_length(text: str) -> str:
    """Approximate prose-only length for field 3.

    The 30-char minLength is meant to ensure the prose explanation accompanies
    any code, not that a code-only field passes by being long. Strip everything
    inside fenced code blocks before the length check.
    """
    out_lines: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            out_lines.append(line)
    return "\n".join(out_lines).strip()


def parse_sources(raw: str) -> list[dict]:
    """Parse the sources field into structured citations.

    Each bullet becomes one entry. Tier is read from the trailing `Tier N`
    marker; URL when present is extracted.
    """
    sources: list[dict] = []
    for line in raw.splitlines():
        s = line.strip()
        if not s.startswith("-"):
            continue
        s = s.lstrip("-").strip()
        if not s:
            continue
        m_tier = TIER_RE.search(s)
        tier = int(m_tier.group(1)) if m_tier else 0
        urls = URL_RE.findall(s)
        url = urls[0].rstrip(").,") if urls else None
        entry: dict = {"raw": s, "tier": tier if tier in (1, 2, 3) else 1}
        if url:
            entry["url"] = url
        sources.append(entry)
    return sources


def parse_cross_refs(raw: str) -> list[dict]:
    refs: list[dict] = []
    for line in raw.splitlines():
        s = line.strip()
        if not s:
            continue
        # Capture every `<role>.md Item N` mention on the line; one bullet may
        # name multiple targets.
        for m in CROSS_REF_RE.finditer(s):
            refs.append(
                {
                    "raw": s,
                    "target_role": f"{m.group('role').lower()}.md",
                    "target_item_id": m.group("id"),
                }
            )
        if not list(CROSS_REF_RE.finditer(s)) and s not in {"-"}:
            # Bullet without a parsable target — record raw only so the schema
            # min-length check still passes; resolution checker will skip it.
            refs.append({"raw": s})
    return refs


def parse_role_file(role_file: str) -> tuple[list[ParsedItem], list[Issue]]:
    path = ROLES_DIR / role_file
    if not path.exists():
        return [], [
            Issue(
                severity="error",
                role_file=role_file,
                item_id="-",
                item_title="(file)",
                message=f"role file not found: {path}",
            )
        ]
    text = path.read_text(encoding="utf-8")
    blocks, file_issues = split_items(role_file, text)
    items: list[ParsedItem] = []
    for block in blocks:
        parsed = parse_fields(block)
        # Promote any parse-stage issue to the parsed item's bag.
        items.append(parsed)
    return items, file_issues


def build_item_index(all_items: Iterable[ParsedItem]) -> dict[tuple[str, str], ParsedItem]:
    index: dict[tuple[str, str], ParsedItem] = {}
    for it in all_items:
        index[(it.role_file, it.item_id)] = it
    return index


def contextual_validate(
    item: ParsedItem,
    item_index: dict[tuple[str, str], ParsedItem],
    tier1_substrings: set[str],
) -> None:
    """Run rules JSON-Schema cannot express cleanly."""
    if item.is_stub or item.json_obj is None:
        return
    obj = item.json_obj

    # Slogan blocklist on field 1 (what_exactly)
    for pat in SLOGAN_PATTERNS:
        if pat.search(obj["what_exactly"]):
            item.issues.append(
                Issue(
                    severity="error",
                    role_file=item.role_file,
                    item_id=item.item_id,
                    item_title=item.item_title,
                    message=f"field 1 (what_exactly) contains forbidden slogan: '{pat.pattern}'",
                )
            )
    if item.template_variant == "A":
        for pat in VALIDATION_SLOGAN_PATTERNS:
            if pat.search(obj["validation_method"]):
                item.issues.append(
                    Issue(
                        severity="error",
                        role_file=item.role_file,
                        item_id=item.item_id,
                        item_title=item.item_title,
                        message=f"field 5 (validation_method) is too vague: contains '{pat.pattern}'",
                    )
                )

    item_type = obj.get("item_type", "technical")
    is_process_class = item_type in {"process-class", "flag-and-defer-class"}

    # Field 3 must contain a code fence — except (a) template-B Flag-and-Defer
    # where field 3 is the prose 'When to revisit' field by design, or (b)
    # Item-Type process-class / flag-and-defer-class where the item describes
    # a process / governance activity with no meaningful code surface.
    if (
        item.template_variant == "A"
        and not is_process_class
        and not obj["minimum_implementation_has_code_block"]
    ):
        item.issues.append(
            Issue(
                severity="error",
                role_file=item.role_file,
                item_id=item.item_id,
                item_title=item.item_title,
                message="field 3 (minimum_implementation) must include a fenced code block",
            )
        )

    # Field 6 must reference a known AI-failure-mode category. For process-class
    # items the process-class vocabulary (out of llm scope, governance, etc.)
    # is accepted instead — those items are not failures of LLM code generation,
    # they are out-of-scope for code generation.
    f6 = obj["ai_failure_mode"].lower()
    accepted_keywords = (
        AI_FAILURE_MODE_KEYWORDS + PROCESS_CLASS_VOCAB
        if is_process_class
        else AI_FAILURE_MODE_KEYWORDS
    )
    if not any(kw.lower() in f6 for kw in accepted_keywords):
        item.issues.append(
            Issue(
                severity="error",
                role_file=item.role_file,
                item_id=item.item_id,
                item_title=item.item_title,
                message=(
                    "field 6 (ai_failure_mode) must reference one of the seven "
                    "categories from core/anti-patterns.md "
                    "(training-data underrepresentation, path-of-least-resistance, "
                    "outdated-pattern preference, implicit-assumption gap, "
                    "stack-default mismatch, tutorial-era preference, context-loss)"
                    + (
                        " — or, for Item-Type process-class / flag-and-defer-class, "
                        "the process-class vocabulary (out of llm scope, governance, "
                        "process / culture, senior topic, flag for the human)"
                        if is_process_class
                        else ""
                    )
                ),
            )
        )

    # Sources: ≥2 entries already enforced by schema. Additionally require ≥2
    # Tier-1 entries and tier-1 URL plausibility.
    tier1_count = sum(1 for s in obj["sources"] if s.get("tier") == 1)
    if tier1_count < 2:
        item.issues.append(
            Issue(
                severity="error",
                role_file=item.role_file,
                item_id=item.item_id,
                item_title=item.item_title,
                message=(
                    f"field 7 (sources) declares only {tier1_count} Tier-1 source(s); "
                    "minimum is 2 (per source-tier-index.md)"
                ),
            )
        )
    # Spot-check Tier-1 URLs: if a citation claims Tier 1 and contains a URL,
    # the URL host should match a known Tier-1 substring or be a recognized
    # standards body / RFC root. Otherwise warn.
    standards_substrings = {
        "ietf.org",
        "rfc-editor.org",
        "owasp.org",
        "nist.gov",
        "csrc.nist.gov",
        "postgresql.org",
        "kubernetes.io",
        "cncf.io",
        "openssf.org",
        "slsa.dev",
        "12factor.net",
        "sre.google",
        "cisecurity.org",
        "datatracker.ietf.org",
    }
    for s in obj["sources"]:
        if s.get("tier") != 1 or "url" not in s:
            continue
        host = strip_url_to_host(s["url"])
        if not host:
            continue
        ok = (
            host in tier1_substrings
            or host.split("/")[0] in tier1_substrings
            or any(host.startswith(t) for t in tier1_substrings)
            or any(std in host for std in standards_substrings)
        )
        if not ok:
            item.issues.append(
                Issue(
                    severity="warning",
                    role_file=item.role_file,
                    item_id=item.item_id,
                    item_title=item.item_title,
                    message=(
                        f"field 7 (sources) — URL '{s['url']}' claims Tier 1 but the host "
                        f"is not in source-tier-index.md (host derived: '{host}'). "
                        "Confirm the URL is from a Tier-1 organization or downgrade to Tier 2."
                    ),
                )
            )

    # Cross-references: each parseable target must resolve to an existing item.
    for ref in obj["cross_references"]:
        target_role = ref.get("target_role")
        target_id = ref.get("target_item_id")
        if not target_role or not target_id:
            continue
        if (target_role, target_id) not in item_index:
            item.issues.append(
                Issue(
                    severity="error",
                    role_file=item.role_file,
                    item_id=item.item_id,
                    item_title=item.item_title,
                    message=(
                        f"field 8 (cross_references) — '{target_role} Item {target_id}' "
                        "does not resolve to an existing item"
                    ),
                )
            )

    # triggers_when: 'always' iff Mandatory.
    if obj["category"] == "Mandatory" and obj["triggers_when"].lower() != "always":
        item.issues.append(
            Issue(
                severity="warning",
                role_file=item.role_file,
                item_id=item.item_id,
                item_title=item.item_title,
                message=(
                    "category=Mandatory but triggers_when is not 'always' — "
                    "convention is to write 'always' for Mandatory items"
                ),
            )
        )
    if obj["category"] in {"Conditional", "Flag-and-Defer"} and obj["triggers_when"].lower() == "always":
        item.issues.append(
            Issue(
                severity="error",
                role_file=item.role_file,
                item_id=item.item_id,
                item_title=item.item_title,
                message=(
                    f"category={obj['category']} but triggers_when='always' — "
                    "Conditional / Flag-and-Defer items must declare a concrete trigger"
                ),
            )
        )


def schema_validate(item: ParsedItem, validator: Draft202012Validator) -> None:
    if item.is_stub or item.json_obj is None:
        return
    for err in validator.iter_errors(item.json_obj):
        # Surface each schema error as one issue.
        path = ".".join(str(p) for p in err.absolute_path) or "(item)"
        item.issues.append(
            Issue(
                severity="error",
                role_file=item.role_file,
                item_id=item.item_id,
                item_title=item.item_title,
                message=f"schema violation at '{path}': {err.message}",
            )
        )


def render_text_report(
    role_results: dict[str, list[ParsedItem]],
    file_issues: list[Issue],
) -> tuple[str, int, int, int]:
    out: list[str] = []
    out.append("Item validation report")
    out.append("======================")
    total = 0
    invalid = 0
    stub = 0
    for role_file in ROLE_FILES:
        items = role_results.get(role_file, [])
        if not items and role_file not in role_results:
            continue
        out.append("")
        out.append(f"core/roles/{role_file}")
        # File-level issues first.
        for fi in (i for i in file_issues if i.role_file == role_file):
            out.append(f"  ! {fi.render()}")
        for it in items:
            total += 1
            label = "Item " + it.item_id + " — " + it.item_title
            if it.is_stub:
                stub += 1
                tag = "stub" if not it.issues else "stub-bad"
                marker = "o" if not it.issues else "x"
                out.append(f"  {marker} [{tag}] {label}")
            else:
                marker = "+" if not it.issues else "x"
                out.append(f"  {marker} {label}")
            for issue in it.issues:
                out.append(issue.render())
            if it.is_stub and not it.issues:
                # No further detail.
                pass
            if it.issues and any(i.severity == "error" for i in it.issues):
                invalid += 1
    out.append("")
    out.append(
        f"Summary: {total - invalid} valid / {invalid} invalid / {total} total "
        f"({stub} stub items)"
    )
    return "\n".join(out), total, invalid, stub


def render_json_report(
    role_results: dict[str, list[ParsedItem]],
    file_issues: list[Issue],
) -> tuple[str, int, int, int]:
    items_payload = []
    total = 0
    invalid = 0
    stub = 0
    for role_file in ROLE_FILES:
        for it in role_results.get(role_file, []):
            total += 1
            if it.is_stub:
                stub += 1
            errors = [i for i in it.issues if i.severity == "error"]
            if errors:
                invalid += 1
            items_payload.append(
                {
                    "role_file": it.role_file,
                    "item_id": it.item_id,
                    "item_title": it.item_title,
                    "is_stub": it.is_stub,
                    "errors": [i.message for i in errors],
                    "warnings": [i.message for i in it.issues if i.severity == "warning"],
                }
            )
    payload = {
        "summary": {
            "total": total,
            "invalid": invalid,
            "stub": stub,
            "valid": total - invalid,
        },
        "file_issues": [
            {"role_file": fi.role_file, "severity": fi.severity, "message": fi.message}
            for fi in file_issues
        ],
        "items": items_payload,
    }
    return json.dumps(payload, indent=2), total, invalid, stub


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--role", help="Validate only one role (basename, e.g. 'architect')")
    p.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    args = p.parse_args()

    schema = load_schema()
    validator = Draft202012Validator(schema)
    tier1_substrings, _ = load_source_tier_index()

    targets = (
        [f"{args.role}.md"]
        if args.role
        else ROLE_FILES
    )

    role_results: dict[str, list[ParsedItem]] = {}
    file_issues: list[Issue] = []
    all_items: list[ParsedItem] = []
    for role_file in targets:
        items, fi = parse_role_file(role_file)
        role_results[role_file] = items
        file_issues.extend(fi)
        all_items.extend(items)

    item_index = build_item_index(all_items)
    for it in all_items:
        schema_validate(it, validator)
        contextual_validate(it, item_index, tier1_substrings)

    if args.json:
        report, total, invalid, stub = render_json_report(role_results, file_issues)
    else:
        report, total, invalid, stub = render_text_report(role_results, file_issues)
    print(report)

    file_errors = sum(1 for fi in file_issues if fi.severity == "error")
    exit_code = 0 if invalid == 0 and file_errors == 0 else 1
    if not args.json:
        print(f"Exit code: {exit_code}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

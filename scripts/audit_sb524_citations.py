"""D-02 SB 524 / Penal Code 13663 Citation Audit.

Scans all detector source files in src/ for SB 524 and Penal Code 13663
citation patterns, verifying the ALPR citation chain is correct before
deploying the CPRA-06 through CPRA-14 batch.

Usage:
    python scripts/audit_sb524_citations.py [--src PATH] [--out PATH]

Output:
    data/verification/sb524_citation_audit_<YYYY-MM-DD>.md
"""

from __future__ import annotations

import argparse
import re
from datetime import UTC, datetime
from pathlib import Path

_DEFAULT_SRC = Path("src")
_OUTPUT_DIR = Path("data") / "verification"

# Patterns we consider correct citations
_CORRECT_SB524_RE = re.compile(
    r"\b(?:sb\s*524|senate\s+bill\s*524|s\.?b\.?\s*524)\b",
    re.IGNORECASE,
)

_CORRECT_PC13663_RE = re.compile(
    r"\b(?:penal\s+code\s+(?:section\s+)?13663|pc\s+13663|13663)\b",
    re.IGNORECASE,
)

# ALPR-related content that should carry a citation
_ALPR_CONTENT_RE = re.compile(
    r"\b(?:alpr|automatic\s+license\s+plate\s+reader|license\s+plate\s+reader|"
    r"lpr\s+data|plate\s+scan|flock\s+safety|vigilant\s+solutions|"
    r"motorola\s+alpr|vigilant\s+alpr)\b",
    re.IGNORECASE,
)

# Bare token that may be a misspelled citation.
_TYPO_TOKEN_RE = re.compile(r"\b(sb524|pc13663)\b", re.IGNORECASE)


def _is_legal_citation_typo(line: str, match: re.Match) -> bool:
    """Return True when the match looks like a misspelled citation, not a Python identifier."""
    start, end = match.span()
    # Embedded in a hyphenated compound term or rule ID
    if start > 0 and line[start - 1] == "-":
        return False
    if end < len(line) and line[end] in "-.":
        return False
    # Python variable attribute access, assignment, or subscript
    tail = line[end:].lstrip()
    if tail and tail[0] in ".=[(":
        return False
    return True


def _scan_file(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()

    sb524_lines: list[tuple[int, str]] = []
    pc13663_lines: list[tuple[int, str]] = []
    alpr_without_citation: list[tuple[int, str]] = []
    typo_citations: list[tuple[int, str]] = []

    for i, line in enumerate(lines, start=1):
        if _CORRECT_SB524_RE.search(line):
            sb524_lines.append((i, line.strip()))
        if _CORRECT_PC13663_RE.search(line):
            pc13663_lines.append((i, line.strip()))
        if _ALPR_CONTENT_RE.search(line):
            has_sb524 = bool(_CORRECT_SB524_RE.search(line))
            has_pc13663 = bool(_CORRECT_PC13663_RE.search(line))
            if not (has_sb524 or has_pc13663):
                alpr_without_citation.append((i, line.strip()))
        for m in _TYPO_TOKEN_RE.finditer(line):
            if _is_legal_citation_typo(line, m):
                typo_citations.append((i, line.strip()))
                break

    return {
        "path": str(path),
        "sb524_hits": sb524_lines,
        "pc13663_hits": pc13663_lines,
        "alpr_without_citation": alpr_without_citation,
        "typo_citations": typo_citations,
        "has_sb524": bool(sb524_lines),
        "has_pc13663": bool(pc13663_lines),
        "alpr_citation_gap": bool(alpr_without_citation),
    }


def _scan_tree(src_root: Path) -> list[dict]:
    results = []
    for py_file in sorted(src_root.rglob("*.py")):
        text = py_file.read_text(encoding="utf-8")
        if not (
            _CORRECT_SB524_RE.search(text)
            or _CORRECT_PC13663_RE.search(text)
            or _ALPR_CONTENT_RE.search(text)
            or _TYPO_TOKEN_RE.search(text)
        ):
            continue
        results.append(_scan_file(py_file))
    return results


def _render_markdown(results: list[dict], generated_at: str) -> str:
    lines: list[str] = []
    lines.append("# D-02 SB 524 / PC 13663 Citation Audit")
    lines.append("")
    lines.append(f"Generated: {generated_at}")
    lines.append("")

    files_with_sb524 = [r for r in results if r["has_sb524"]]
    files_with_pc13663 = [r for r in results if r["has_pc13663"]]
    files_with_gap = [r for r in results if r["alpr_citation_gap"]]
    files_with_typos = [r for r in results if r["typo_citations"]]

    lines.append("## Summary")
    lines.append("")
    lines.append(f"- Files with SB 524 citation: {len(files_with_sb524)}")
    lines.append(f"- Files with PC 13663 citation: {len(files_with_pc13663)}")
    lines.append(f"- Files with ALPR content but NO citation: {len(files_with_gap)}")
    lines.append(
        f"- Files with citation typos (sb524 / pc13663): {len(files_with_typos)}"
    )
    lines.append("")

    if files_with_gap:
        lines.append(
            "## ALPR Content Without SB 524 / PC 13663 Citation (Action Required)"
        )
        lines.append("")
        for r in files_with_gap:
            lines.append(f"### {r['path']}")
            for lineno, text in r["alpr_without_citation"]:
                lines.append(f"  Line {lineno}: `{text[:120]}`")
            lines.append("")
    else:
        lines.append("## ALPR Content Without Citation")
        lines.append("")
        lines.append(
            "None found. All ALPR-bearing lines carry SB 524 or PC 13663 citation."
        )
        lines.append("")

    if files_with_typos:
        lines.append("## Citation Typos (Fix Before CPRA-06 Batch)")
        lines.append("")
        for r in files_with_typos:
            lines.append(f"### {r['path']}")
            for lineno, text in r["typo_citations"]:
                lines.append(f"  Line {lineno}: `{text[:120]}`")
            lines.append("")

    if files_with_sb524 or files_with_pc13663:
        lines.append("## Correct Citations Found")
        lines.append("")
        for r in results:
            if not (r["has_sb524"] or r["has_pc13663"]):
                continue
            lines.append(f"### {r['path']}")
            for lineno, text in r["sb524_hits"]:
                lines.append(f"  SB 524  Line {lineno}: `{text[:120]}`")
            for lineno, text in r["pc13663_hits"]:
                lines.append(f"  PC 13663  Line {lineno}: `{text[:120]}`")
            lines.append("")

    d02_status = (
        "PASS" if not (files_with_gap or files_with_typos) else "ACTION_REQUIRED"
    )
    lines.append(f"## D-02 Status: {d02_status}")
    lines.append("")
    if d02_status == "ACTION_REQUIRED":
        lines.append(
            "Resolve ALPR citation gaps and typos before deploying CPRA-06 through CPRA-14 batch."
        )
    else:
        lines.append(
            "Citation chain verified. CPRA-06 through CPRA-14 batch unblocked."
        )

    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="D-02 SB 524 / PC 13663 citation audit"
    )
    parser.add_argument(
        "--src", type=Path, default=_DEFAULT_SRC, help="Source root to scan"
    )
    parser.add_argument("--out", type=Path, default=None, help="Override output path")
    args = parser.parse_args()

    _OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    generated_at = datetime.now(UTC).isoformat()
    results = _scan_tree(args.src)

    today = datetime.now(UTC).date().isoformat()
    out_path = args.out or (_OUTPUT_DIR / f"sb524_citation_audit_{today}.md")

    report_md = _render_markdown(results, generated_at)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(report_md)

    files_with_gap = [r for r in results if r["alpr_citation_gap"]]
    files_with_typos = [r for r in results if r["typo_citations"]]
    d02_status = (
        "PASS" if not (files_with_gap or files_with_typos) else "ACTION_REQUIRED"
    )

    print(f"D-02 audit complete -> {out_path}")
    print(f"  ALPR-without-citation files : {len(files_with_gap)}")
    print(f"  Typo-citation files         : {len(files_with_typos)}")
    print(f"  d02_status                  : {d02_status}")


if __name__ == "__main__":
    main()

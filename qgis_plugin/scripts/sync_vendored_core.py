"""
Dev-only drift check: diff vendored core/ modules against their src/
counterparts in the parent repository. Not shipped in the distributed plugin
zip (lives outside qgis_plugin/rppt_diagnostics/).

leakage_metrics.py is expected to be byte-identical apart from the vendoring
docstring note added at the top; spectral_bank.py is expected to differ
(trimmed) but every line that IS present should still match its source
verbatim -- this catches accidental logic edits, not the intentional trims
already recorded in core/VENDORED_FROM.md.

Usage: python qgis_plugin/scripts/sync_vendored_core.py
"""
import difflib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VENDOR_DIR = ROOT / "qgis_plugin" / "rppt_diagnostics" / "core"

# (vendored_path, source_path, expect_byte_identical)
PAIRS = [
    (VENDOR_DIR / "leakage_metrics.py", ROOT / "src" / "evaluation" / "leakage_metrics.py", True),
    (VENDOR_DIR / "spectral_bank.py", ROOT / "src" / "features" / "spectral_bank.py", False),
]


def _strip_vendoring_note(lines):
    """Drop the contiguous 'VENDORED: ...' docstring paragraph we intentionally
    add to the top of vendored files (from the VENDORED: line up to, but not
    including, the next blank line or closing triple-quote)."""
    out, skipping = [], False
    for l in lines:
        if "VENDORED:" in l:
            skipping = True
            continue
        if skipping:
            if l.strip() == "" or l.strip() == '"""':
                skipping = False
                out.append(l)
            continue
        out.append(l)
    return out


def _strip_docstrings_and_comments(lines):
    """Drop full-line comments and the content of triple-quoted docstrings
    (but keep the code around them) -- the subset check only cares about
    code, not prose that's legitimately original to the trimmed vendor file."""
    out, in_docstring = [], False
    for l in lines:
        stripped = l.strip()
        quote_count = stripped.count('"""')
        if in_docstring:
            if quote_count % 2 == 1:
                in_docstring = False
            continue
        if stripped.startswith('"""'):
            if quote_count == 1:
                in_docstring = True
            continue
        if stripped.startswith("#"):
            continue
        out.append(l)
    return out


def _normalize(line: str) -> str:
    """Whitespace-insensitive normalization: this checker cares about logic
    drift (changed operators, names, values), not cosmetic re-spacing applied
    when a method was retyped into the trimmed vendor file."""
    return "".join(line.split())


def check_byte_identical(vendored: Path, source: Path) -> bool:
    v_lines = _strip_vendoring_note(vendored.read_text(encoding="utf-8").splitlines())
    s_lines = source.read_text(encoding="utf-8").splitlines()
    diff = list(difflib.unified_diff(s_lines, v_lines, lineterm=""))
    if diff:
        print(f"DRIFT in {vendored.name} (expected byte-identical to {source}):")
        print("\n".join(diff[:40]))
        return False
    print(f"OK: {vendored.name} matches {source}")
    return True


def check_subset(vendored: Path, source: Path) -> bool:
    """Every non-blank, non-comment code line in the vendored file should
    also appear (whitespace-insensitive) somewhere in the source file --
    catches logic drift in lines that were supposed to be a verbatim trim,
    not a rewrite. Cosmetic re-spacing (e.g. '2*G' vs '2 * G') is not
    flagged; changed operators/names/literals are."""
    source_normalized = {_normalize(l) for l in source.read_text(encoding="utf-8").splitlines()}
    v_lines = _strip_docstrings_and_comments(vendored.read_text(encoding="utf-8").splitlines())
    missing = []
    for line in v_lines:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith(("from .", "import ", "class ", "def ")):
            continue
        if _normalize(line) not in source_normalized:
            missing.append(line)
    if missing:
        print(f"POSSIBLE DRIFT in {vendored.name}: {len(missing)} line(s) not found (whitespace-insensitive) in {source}:")
        for l in missing[:20]:
            print(f"  {l}")
        return False
    print(f"OK: {vendored.name} lines are a subset of {source}")
    return True


def main() -> int:
    ok = True
    for vendored, source, byte_identical in PAIRS:
        if not source.exists():
            print(f"SKIP: source {source} not found")
            continue
        if byte_identical:
            ok &= check_byte_identical(vendored, source)
        else:
            ok &= check_subset(vendored, source)
    if not ok:
        print("\nDrift detected -- review before releasing the plugin.")
        return 1
    print("\nNo drift detected.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

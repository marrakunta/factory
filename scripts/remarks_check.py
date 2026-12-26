#!/usr/bin/env python3
"""Every owner remark has a working check (ADR 0022 D3, docs/process/remarks.md).

A product keeps its owner's remarks in `qa/remarks.md`, one table row each:
    | Date | Remark (his words) | Check |
    | 2026-12-21 | «непонятно, что делает кнопка» | test @S011-A4 |
Check kinds:
    test @TAG       a test whose title carries the tag exists under qa/, tests/ or e2e/, or is a colocated
                    unit test (src/**/*.test.ts, for products whose vitest runs beside the code)
    review: TEXT    a line containing TEXT exists in `qa/review-items.md` (QA explore and design review walk it)
    guard: TEXT     TEXT appears in a guard or CI rule (.claude/, scripts/, .github/)
    open            no check yet: a tail until one lands

Usage: python scripts/remarks_check.py <product dir>        (a local checkout)
       python scripts/remarks_check.py --repo <owner/repo>  (main on GitHub, REST only)
Prints `REMARK  open|missing ...` lines, or OK. Exit 1 when a named check does not exist.
No `qa/remarks.md` in the repo: nothing to check.
"""
import base64
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from next_step import gh_api  # noqa: E402

REMARKS = "qa/remarks.md"
REVIEW_ITEMS = "qa/review-items.md"
TEST_DIRS = ("qa/", "tests/", "e2e/", "test/")
GUARD_DIRS = (".claude/", "scripts/", ".github/")
CODE = re.compile(r"\.(?:ts|tsx|js|mjs|py|swift)$")
COLOCATED = re.compile(r"^src/.*\.(?:test|spec)\.(?:ts|tsx|js|mjs)$")  # e.g. berlin-drive's physics tests


def is_test(path: str) -> bool:
    return (path.startswith(TEST_DIRS) and bool(CODE.search(path))) or bool(COLOCATED.match(path))


def rows(text: str) -> list[tuple[str, str, str]]:
    """(date, remark, check) for each data row of the remarks table."""
    out = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3 or not re.match(r"\d{4}-\d{2}-\d{2}", cells[0]):
            continue
        out.append((cells[0], cells[1], cells[-1]))
    return out


def problems(text: str, files: dict[str, str]) -> list[str]:
    """REMARK lines. `files` maps repo paths to contents (only the paths a check can live in)."""
    out = []
    for date, remark, check in rows(text):
        said = f"{date} {remark[:60]}"
        low = check.lower()
        if low == "open" or not check:
            out.append(f"REMARK  open: {said}: no check yet")
        elif low.startswith("test"):
            tag = check.split(None, 1)[-1].strip()
            hit = any(tag in body for path, body in files.items() if is_test(path) and path != REMARKS)
            if not hit:
                out.append(f"REMARK  missing: {said}: no test carries {tag}")
        elif low.startswith("review:"):
            item = check.split(":", 1)[1].strip()
            if item.lower() not in files.get(REVIEW_ITEMS, "").lower():
                out.append(f"REMARK  missing: {said}: {REVIEW_ITEMS} has no item \"{item}\"")
        elif low.startswith("guard:"):
            rule = check.split(":", 1)[1].strip()
            if not any(rule in body for path, body in files.items() if path.startswith(GUARD_DIRS)):
                out.append(f"REMARK  missing: {said}: no guard or CI rule contains \"{rule}\"")
        else:
            out.append(f"REMARK  missing: {said}: unknown check \"{check}\" (test @TAG, review: ..., guard: ..., open)")
    return out


def wanted(path: str) -> bool:
    return (path == REVIEW_ITEMS or is_test(path) or path.startswith(GUARD_DIRS)) and "node_modules/" not in path


def local(root: Path) -> list[str]:
    remarks = root / REMARKS
    if not remarks.exists():
        return []
    files = {}
    for p in root.rglob("*"):
        rel = p.relative_to(root).as_posix()
        if p.is_file() and wanted(rel) and p.stat().st_size < 500_000:
            files[rel] = p.read_text(errors="replace")
    return problems(remarks.read_text(), files)


def remote(repo: str) -> list[str]:
    """Same check on main over REST: the remarks file, then only the files a check can live in."""
    def blob(path: str) -> str:
        data = gh_api(f"repos/{repo}/contents/{path}")
        return base64.b64decode(data.get("content", "")).decode(errors="replace")
    try:
        text = blob(REMARKS)
    except subprocess.CalledProcessError:
        return []
    checks = " ".join(c for _, _, c in rows(text)).lower()
    tree = gh_api(f"repos/{repo}/git/trees/main?recursive=1").get("tree", [])
    files = {}
    for item in tree:
        path = item.get("path", "")
        if item.get("type") != "blob" or not wanted(path) or item.get("size", 0) > 500_000:
            continue
        kind = "review:" if path == REVIEW_ITEMS else "test" if is_test(path) else "guard:"
        if kind in checks:  # fetch only what some remark needs
            files[path] = blob(path)
    return problems(text, files)


def main() -> None:
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "--repo":
        lines = remote(args[1])
    elif len(args) == 1:
        lines = local(Path(args[0]))
    else:
        print(__doc__)
        sys.exit(2)
    print("\n".join(lines) or "OK  every owner remark has a working check")
    sys.exit(1 if any(" missing:" in line for line in lines) else 0)


if __name__ == "__main__":
    main()

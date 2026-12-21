#!/usr/bin/env python3
"""Find tests that cannot fail, or prove little: green by design.

Checks each test block (`it(...)` / `test(...)`) in TypeScript test files:
  ERROR no-assert       no expect/assert call at all
  ERROR tautology       expect(<literal>) or expect(x).toBe(x): compares a value with itself
  ERROR snapshot-only   every assertion is a snapshot
  ERROR skipped         .skip / .fixme / .todo without a linked issue (#123) on the same line
  WARN  weak-only       every assertion is toBeDefined/toBeTruthy/not.toThrow/toHaveBeenCalled()
  WARN  sleep           waitForTimeout / fixed setTimeout sleeps (flaky; wait for a state instead)
  WARN  over-mocked     a file mocks more than 4 modules, or mocks the module it tests
Usage: python qa/tools/test_smells.py [--base origin/main | --all] [files...]
Exit 1 on any ERROR.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

TEST_FILE = re.compile(r"(\.test\.tsx?|\.spec\.tsx?|\.qa\.ts|\.sim\.ts|\.stand\.ts)$")
START = re.compile(r"\b(it|test)(\.(only|skip|fixme|todo|fails|concurrent))?\s*\(")
ASSERT = re.compile(r"\b(expect(\.soft|\.poll)?\s*\(|assert(\.\w+)?\s*\(|toHaveScreenshot)")
SNAP = re.compile(r"\.(toMatchSnapshot|toMatchInlineSnapshot|toMatchFileSnapshot|toHaveScreenshot)\(")
WEAK = re.compile(r"\.(not\.)?(toBeDefined|toBeTruthy|toHaveBeenCalled|toThrow)\(\s*\)")
LITERAL = re.compile(r"expect\(\s*(true|false|null|undefined|-?\d+(\.\d+)?|\"[^\"]*\"|'[^']*')\s*\)")
SAME = re.compile(r"expect\(\s*([\w.$\[\]]+)\s*\)\.(?:toBe|toEqual|toStrictEqual)\(\s*\1\s*\)")
SLEEP = re.compile(r"waitForTimeout\(|new Promise\(\s*\(?r(?:es(?:olve)?)?\)?\s*=>\s*setTimeout\(")
MOCK = re.compile(r"\bvi\.mock\(\s*[\"']([^\"']+)[\"']")
EXPECT_CALL = re.compile(r"\b(expect(\.soft|\.poll)?\s*\(|assert(\.\w+)?\s*\()")


def block_end(src: str, i: int) -> int:
    """Index after the parenthesis that closes the one opened at src[i-1]. Skips strings."""
    depth, q = 1, None
    while i < len(src) and depth:
        c = src[i]
        if q:
            if c == "\\":
                i += 1
            elif c == q:
                q = None
        elif c in "\"'`":
            q = c
        elif c == "/" and src[i : i + 2] == "//":
            i = src.find("\n", i)
            if i < 0:
                return len(src)
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        i += 1
    return i


def check_source(path: str, src: str) -> list[tuple[str, str, str]]:
    out = []
    for m in START.finditer(src):
        line_no = src.count("\n", 0, m.start()) + 1
        where = f"{path}:{line_no}"
        line = src[src.rfind("\n", 0, m.start()) + 1 : src.find("\n", m.end())]
        mod = m.group(3)
        if mod in ("skip", "fixme", "todo") and not re.search(r"#\d+|issues/\d+", line):
            out.append(("ERROR", "skipped", where))
            continue
        if mod in ("skip", "fixme", "todo"):
            continue
        body = src[m.end() : block_end(src, m.end())]
        if "=>" not in body and "function" not in body:
            continue  # not a test definition (e.g. test(...) used as a value)
        asserts = [a.start() for a in EXPECT_CALL.finditer(body)]
        if not ASSERT.search(body):
            out.append(("ERROR", "no-assert", where))
            continue
        if LITERAL.search(body) or SAME.search(body):
            out.append(("ERROR", "tautology", where))
        stmts = [body[a : body.find("\n", a) if body.find("\n", a) > 0 else len(body)] for a in asserts]
        stmts += [s.group(0) for s in re.finditer(r"toHaveScreenshot\([^\n]*", body) if not asserts]
        if stmts and all(SNAP.search(s) for s in stmts):
            out.append(("ERROR", "snapshot-only", where))
        elif stmts and all(WEAK.search(s) for s in stmts):
            out.append(("WARN", "weak-only", where))
        if SLEEP.search(body):
            out.append(("WARN", "sleep", where))
    mocks = MOCK.findall(src)
    stem = Path(path).name.split(".")[0]
    if len(mocks) > 4 or any(Path(m).name.split(".")[0] == stem for m in mocks):
        out.append(("WARN", "over-mocked", f"{path}: mocks {', '.join(mocks)}"))
    return out


def changed_tests(base: str) -> list[str]:
    out = subprocess.run(["git", "diff", "--name-only", "--diff-filter=AMR", f"{base}...HEAD"],
                         check=True, capture_output=True, text=True).stdout
    return [f for f in out.splitlines() if TEST_FILE.search(f)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("files", nargs="*")
    a = ap.parse_args()
    files = a.files or (changed_tests(a.base) if a.base else [])
    if a.all:
        files = [str(p) for p in Path(".").rglob("*") if TEST_FILE.search(p.name) and "node_modules" not in p.parts]
    found = []
    for f in files:
        found += check_source(f, Path(f).read_text())
    for level, kind, where in found:
        print(f"{level} {kind:13} {where}")
    errors = sum(1 for x in found if x[0] == "ERROR")
    print(f"test smells: {len(files)} files, {errors} errors, {len(found) - errors} warnings")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()

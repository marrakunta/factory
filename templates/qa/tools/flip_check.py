#!/usr/bin/env python3
"""Prove a QA test can fail, without ever editing the test file (factory docs/process/qa.md).

Flipping an expectation by hand ("change toBe(3) to toBe(4), see red, change it back") is easy to
forget to undo: a flipped expectation was once left in a QA PR. This tool does the flip on a
throwaway copy instead: it copies the test file next to itself as `<name>.flip.qa.ts`, negates
the assertion on the given line (`expect(x).toBe(y)` -> `expect(x).not.toBe(y)`, or removes an
existing `.not`), runs only that test from the copy, and deletes the copy, whatever happens.

The test is proven when the flipped copy FAILS. Exit codes: 0 proven, 1 not proven (the flipped
test still passed: it does not check what it claims), 2 usage or setup error.
guard.py refuses any committed `*.flip.qa.ts`.

Batch (factory docs/process/ci-time.md): give several `file:line tag` pairs and they all run in ONE
Playwright start (servers, browser), each flip in its own copy `<name>.<k>.flip.qa.ts`, and each
copy runs only the test that encloses its flipped line. One call for a whole spec, not one per test.

Usage: python3 qa/tools/flip_check.py qa/acceptance/sync.qa.ts:42 "@S001-A16" [ui.qa.ts:80 "@S002-A3" ...]
       [--config qa/playwright.qa.config.ts] [--playwright npx playwright]
"""
import argparse
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

ASSERT = re.compile(r"(expect(?:\.soft|\.poll)?\()")
TEST_DECL = re.compile(r"^\s*test(?:\.(?:only|fail|slow|fixme))?\(")


def flip_line(line: str) -> str | None:
    """Negate the first expect(...) chain on the line; None when the line has no assertion."""
    m = ASSERT.search(line)
    if not m:
        return None
    depth, i = 0, m.end() - 1
    while i < len(line):  # find the parenthesis that closes expect(
        if line[i] == "(":
            depth += 1
        elif line[i] == ")":
            depth -= 1
            if depth == 0:
                break
        i += 1
    else:
        return None  # expect( spans several lines: point at the line with the matcher instead
    rest = line[i + 1:]
    if rest.startswith(".not."):
        return line[:i + 1] + "." + rest[len(".not."):]
    if rest.startswith("."):
        return line[:i + 1] + ".not" + rest
    return None


def enclosing_test(lines: list[str], n: int) -> int | None:
    """1-based line of the nearest `test(` declaration at or above line n."""
    for k in range(n, 0, -1):
        if TEST_DECL.match(lines[k - 1]):
            return k
    return None


def specs(suite: dict, file: str = "") -> list[tuple[str, dict]]:
    """Every spec in a Playwright JSON suite tree, with the file it came from."""
    file = suite.get("file", file)
    out = [(file, sp) for sp in suite.get("specs", [])]
    for child in suite.get("suites", []):
        out += specs(child, file)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pairs", nargs="+", help="path/to/file.qa.ts:LINE TAG [path:LINE TAG ...]")
    ap.add_argument("--config", default="qa/playwright.qa.config.ts")
    ap.add_argument("--playwright", default="npx playwright")
    a = ap.parse_args()
    if len(a.pairs) % 2:
        print("flip-check: give pairs of file.qa.ts:LINE and the test's tag")
        return 2
    jobs = []  # (target, tag, copy, test line)
    for k, (target, tag) in enumerate(zip(a.pairs[::2], a.pairs[1::2]), 1):
        path_s, _, line_s = target.rpartition(":")
        path = Path(path_s)
        if not path.is_file() or not line_s.isdigit() or not path.name.endswith(".qa.ts"):
            print(f"flip-check: give an existing *.qa.ts file and a line number, got {target}")
            return 2
        lines = path.read_text().splitlines(keepends=True)
        n = int(line_s)
        if not 1 <= n <= len(lines):
            print(f"flip-check: {path} has {len(lines)} lines")
            return 2
        flipped = flip_line(lines[n - 1])
        if flipped is None:
            print(f"flip-check: {target} has no single-line expect(...).<matcher> to flip: {lines[n - 1].strip()}")
            return 2
        decl = enclosing_test(lines, n)
        if decl is None:
            print(f"flip-check: {target} is not inside a test(...)")
            return 2
        lines[n - 1] = flipped
        jobs.append((target, tag, path.with_name(f"{path.name[: -len('.qa.ts')]}.{k}.flip.qa.ts"), decl, "".join(lines)))
    try:
        for _, _, copy, _, text in jobs:
            copy.write_text(text)
        cmd = [*shlex.split(a.playwright), "test", "-c", a.config, *[f"{c}:{d}" for _, _, c, d, _ in jobs],
               "--retries=0", "--reporter=json"]
        out = subprocess.run(cmd, capture_output=True, text=True).stdout
    finally:
        for _, _, copy, _, _ in jobs:
            copy.unlink(missing_ok=True)
    try:
        report = json.loads(out[out.index("{"):])
    except ValueError:
        print(f"flip-check: could not read the Playwright result; nothing proven.\n{out[-2000:]}")
        return 2
    found = [sp for suite in report.get("suites", []) for sp in specs(suite)]
    worst = 0
    for target, tag, copy, decl, _ in jobs:
        mine = [sp for f, sp in found if Path(f).name == copy.name and sp.get("line") == decl]
        if not mine or tag not in mine[0].get("title", ""):
            print(f"flip-check: {target}: no test titled {tag!r} ran from line {decl}; nothing proven.")
            worst = max(worst, 2)
        elif mine[0].get("ok", True):
            print(f"flip-check: NOT PROVEN. {target} flipped and {tag} still passed: it does not check this.")
            worst = max(worst, 1)
        else:
            print(f"flip-check: proven. {target} flipped -> {tag} failed.")
    print(f"flip-check: {len(jobs)} flip(s) in one run; original files untouched.")
    return worst


if __name__ == "__main__":
    sys.exit(main())

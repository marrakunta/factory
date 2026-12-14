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

Usage: python3 qa/tools/flip_check.py qa/acceptance/sync.qa.ts:42 "@S001-A16"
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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("target", help="path/to/file.qa.ts:LINE (the assertion line)")
    ap.add_argument("title", help="test title or tag to run (passed to --grep)")
    ap.add_argument("--config", default="qa/playwright.qa.config.ts")
    ap.add_argument("--playwright", default="npx playwright")
    a = ap.parse_args()
    path_s, _, line_s = a.target.rpartition(":")
    path = Path(path_s)
    if not path.is_file() or not line_s.isdigit() or not path.name.endswith(".qa.ts"):
        print(f"flip-check: give an existing *.qa.ts file and a line number, got {a.target}")
        return 2
    lines = path.read_text().splitlines(keepends=True)
    n = int(line_s)
    if not 1 <= n <= len(lines):
        print(f"flip-check: {path} has {len(lines)} lines")
        return 2
    flipped = flip_line(lines[n - 1])
    if flipped is None:
        print(f"flip-check: line {n} has no single-line expect(...).<matcher> to flip: {lines[n - 1].strip()}")
        return 2
    copy = path.with_name(path.name[: -len(".qa.ts")] + ".flip.qa.ts")
    lines[n - 1] = flipped
    try:
        copy.write_text("".join(lines))
        cmd = [*shlex.split(a.playwright), "test", "-c", a.config, str(copy), "--grep", a.title,
               "--retries=0", "--reporter=json"]
        out = subprocess.run(cmd, capture_output=True, text=True).stdout
    finally:
        copy.unlink(missing_ok=True)
    try:
        stats = json.loads(out[out.index("{"):])["stats"]
    except (ValueError, KeyError):
        print(f"flip-check: could not read the Playwright result; nothing proven.\n{out[-2000:]}")
        return 2
    ran = stats.get("expected", 0) + stats.get("unexpected", 0) + stats.get("flaky", 0)
    if ran == 0:
        print(f"flip-check: no test matching {a.title!r} ran from the copy; nothing proven.")
        return 2
    if stats.get("unexpected", 0) == 0:
        print(f"flip-check: NOT PROVEN. {path}:{n} flipped and the test still passed: it does not check this.")
        return 1
    print(f"flip-check: proven. {path}:{n} flipped -> {stats['unexpected']} test(s) failed. Original file untouched.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

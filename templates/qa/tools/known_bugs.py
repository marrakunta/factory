#!/usr/bin/env python3
"""Run the QA tests of known bugs apart and report any that now pass (factory ADR 0008).

A QA test that reproduces open bug #N has `@bugN` in its title and N in qa/known-bugs.txt. The main
suite skips it; this run expects it to fail. A known-bug test that PASSES means the bug looks fixed
(or the test no longer reproduces it): the PR that fixes it deletes the line, and the test then has
to pass in the main suite. Report only: a warning annotation, never a red check, because a race
bug may not reproduce on every run.

Usage: python3 qa/tools/known_bugs.py [--config qa/playwright.qa.config.ts] [--playwright "npx playwright"]
"""
import argparse
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

KNOWN = Path("qa/known-bugs.txt")


def listed() -> list[str]:
    if not KNOWN.exists():
        return []
    return [ln.split("#")[0].strip() for ln in KNOWN.read_text().splitlines() if ln.split("#")[0].strip()]


def passing(report: dict) -> list[str]:
    """Titles of tests that passed in a Playwright JSON report."""
    out = []

    def walk(suite: dict) -> None:
        for sp in suite.get("specs", []):
            if sp.get("ok") and all(r.get("status") == "passed" for t in sp.get("tests", []) for r in t.get("results", [])):
                out.append(sp.get("title", ""))
        for child in suite.get("suites", []):
            walk(child)

    for s in report.get("suites", []):
        walk(s)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="qa/playwright.qa.config.ts")
    ap.add_argument("--playwright", default="npx playwright")
    a = ap.parse_args()
    bugs = listed()
    if not bugs:
        print("known-bugs: none listed")
        return 0
    cmd = [*shlex.split(a.playwright), "test", "-c", a.config, "--retries=0", "--reporter=json", "--pass-with-no-tests"]
    out = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, "QA_ONLY_KNOWN": "1"}).stdout
    try:
        report = json.loads(out[out.index("{"):])
    except ValueError:
        print(f"known-bugs: could not read the Playwright result\n{out[-2000:]}")
        return 0
    fixed = passing(report)
    for title in fixed:
        nums = re.findall(r"@bug(\d+)", title)
        line = (f"known bug test passed: {title[:120]}. If #{', #'.join(nums)} is fixed, the fixing PR deletes "
                f"its line from {KNOWN} and the test joins the suite.")
        print(line)
        if os.environ.get("GITHUB_ACTIONS"):
            print(f"::warning title=qa-known-bugs::{line}")
    print(f"known-bugs: {len(bugs)} listed, {len(fixed)} test(s) no longer reproduce")
    return 0


if __name__ == "__main__":
    sys.exit(main())

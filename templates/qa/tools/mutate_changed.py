#!/usr/bin/env python3
"""Mutation testing on the source files a PR changes (Stryker), with a break threshold.

Mutation testing changes the code on purpose (flips a condition, drops a call, swaps + for -)
and re-runs the unit tests. A test suite that stays green on a broken program does not test
that line. The score is killed / (killed + survived + no coverage) on the mutated files.

Reads qa/mutation.json: {"mutate": [globs], "exclude": [globs], "break": 60}.
Usage: python qa/tools/mutate_changed.py --base origin/main   (skips when nothing matches)
       python qa/tools/mutate_changed.py --all                (baseline of every file)
Writes reports/mutation/mutation.json and prints the score.
"""
import argparse
import fnmatch
import json
import os
import subprocess
import sys
from pathlib import Path

CONF = Path("qa/mutation.json")


def matches(path: str, globs: list[str]) -> bool:
    return any(fnmatch.fnmatch(path, g) for g in globs)


def targets(base: str | None, conf: dict) -> list[str]:
    if base:
        out = subprocess.run(["git", "diff", "--name-only", "--diff-filter=AMR", f"{base}...HEAD"],
                             check=True, capture_output=True, text=True).stdout.splitlines()
    else:
        out = [str(p) for p in Path(".").rglob("*.ts*") if "node_modules" not in p.parts]
    return sorted(f for f in out if matches(f, conf["mutate"]) and not matches(f, conf.get("exclude", [])))


def score(report: Path) -> tuple[float, dict]:
    files = json.loads(report.read_text())["files"]
    counts: dict[str, int] = {}
    for f in files.values():
        for m in f["mutants"]:
            counts[m["status"]] = counts.get(m["status"], 0) + 1
    killed = counts.get("Killed", 0) + counts.get("Timeout", 0)
    total = killed + counts.get("Survived", 0) + counts.get("NoCoverage", 0)
    return (100.0 * killed / total if total else 100.0), counts


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base")
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    conf = json.loads(CONF.read_text())
    files = targets(None if a.all else a.base, conf)
    if not files:
        print("mutation: no changed source files to mutate")
        return
    print("mutation: mutating " + ", ".join(files))
    cmd = ["npx", "stryker", "run", "qa/stryker.config.json", "--mutate", ",".join(files)]
    if subprocess.run(cmd).returncode != 0:
        sys.exit("mutation: stryker failed to run")
    pct, counts = score(Path("reports/mutation/mutation.json"))
    line = f"Mutation score (changed code): {pct:.1f}% {counts}; break below {conf['break']}%"
    print(line)
    if os.environ.get("GITHUB_ACTIONS"):  # an annotation is readable over REST from a thread
        print(f"::notice title=qa-mutation::{line}")
    sys.exit(1 if pct < conf["break"] else 0)


if __name__ == "__main__":
    main()

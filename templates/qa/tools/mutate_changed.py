#!/usr/bin/env python3
"""Mutation testing on the source files a PR changes (Stryker), with a break threshold.

Mutation testing changes the code on purpose (flips a condition, drops a call, swaps + for -)
and re-runs the unit tests. A test suite that stays green on a broken program does not test
that line. The score is killed / (killed + survived + no coverage) on the mutated files.

Reads qa/mutation.json: {"mutate": [globs], "exclude": [globs], "break": 60, "file_floor": 40,
"node_dir": "."}. Globs are relative to the repo root; `node_dir` is the folder that holds
package.json and node_modules when the JS part is not at the root (a monorepo, e.g. "app").
Fails when the total is below `break` or any single file is below `file_floor`, so one weak
file cannot hide behind strong ones. Lists changed source files that no glob covers, so the
reviewer sees logic that escaped mutation. `Stryker disable` comments are refused by guard.py.
Usage: python qa/tools/mutate_changed.py --base origin/main   (skips when nothing matches)
       python qa/tools/mutate_changed.py --all                (baseline of every file)
Writes <node_dir>/reports/mutation/mutation.json and prints the score.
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


SOURCE = (".ts", ".tsx", ".js", ".mjs")
NOT_LOGIC = ("qa/", "e2e/", "stand/", ".github/")


def changed_files(base: str | None) -> list[str]:
    if base:
        return subprocess.run(["git", "diff", "--name-only", "--diff-filter=AMR", f"{base}...HEAD"],
                              check=True, capture_output=True, text=True).stdout.splitlines()
    return [str(p) for p in Path(".").rglob("*.ts*") if "node_modules" not in p.parts and ".venv" not in p.parts]


def targets(files: list[str], conf: dict) -> list[str]:
    return sorted(f for f in files if matches(f, conf["mutate"]) and not matches(f, conf.get("exclude", [])))


def unmatched(files: list[str], conf: dict) -> list[str]:
    """Changed non-test source files that neither a mutate glob nor an exclude glob names."""
    return sorted(f for f in files if f.endswith(SOURCE) and not f.startswith(NOT_LOGIC)
                  and ".test." not in f and ".config." not in f
                  and not matches(f, conf["mutate"]) and not matches(f, conf.get("exclude", [])))


def pct(counts: dict) -> float:
    killed = counts.get("Killed", 0) + counts.get("Timeout", 0)
    total = killed + counts.get("Survived", 0) + counts.get("NoCoverage", 0)
    return 100.0 * killed / total if total else 100.0


def score(report: Path) -> tuple[float, dict, dict[str, float]]:
    """(total %, status counts, {file: %})."""
    files = json.loads(report.read_text())["files"]
    counts: dict[str, int] = {}
    per_file = {}
    for name, f in files.items():
        mine: dict[str, int] = {}
        for m in f["mutants"]:
            counts[m["status"]] = counts.get(m["status"], 0) + 1
            mine[m["status"]] = mine.get(m["status"], 0) + 1
        per_file[name] = pct(mine)
    return pct(counts), counts, per_file


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base")
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    conf = json.loads(CONF.read_text())
    changed = changed_files(None if a.all else a.base)
    escaped = unmatched(changed, conf)
    if escaped:
        print("mutation: changed source files no glob in qa/mutation.json covers (reviewer: logic or glue?): " + ", ".join(escaped))
    files = targets(changed, conf)
    if not files:
        print("mutation: no changed source files to mutate")
        return
    print("mutation: mutating " + ", ".join(files))
    node_dir = conf.get("node_dir", ".")
    prefix = "" if node_dir == "." else node_dir.rstrip("/") + "/"
    inside = [f[len(prefix):] for f in files if f.startswith(prefix)]
    config = os.path.relpath("qa/stryker.config.json", node_dir)
    cmd = ["npx", "stryker", "run", config, "--mutate", ",".join(inside)]
    if subprocess.run(cmd, cwd=node_dir).returncode != 0:
        sys.exit("mutation: stryker failed to run")
    total, counts, per_file = score(Path(node_dir) / "reports/mutation/mutation.json")
    per_file = {prefix + f: p for f, p in per_file.items()}
    floor = conf.get("file_floor", 0)
    weak = {f: p for f, p in per_file.items() if p < floor}
    files_txt = ", ".join(f"{f} {p:.0f}%" for f, p in sorted(per_file.items()))
    line = f"Mutation score (changed code): {total:.1f}% {counts}; files: {files_txt}; break below {conf['break']}% total or {floor}% per file"
    print(line)
    if os.environ.get("GITHUB_ACTIONS"):  # an annotation is readable over REST from a thread
        print(f"::notice title=qa-mutation::{line}")
    for f, p in weak.items():
        print(f"mutation: {f} {p:.1f}% is below the per-file floor {floor}%")
    sys.exit(1 if total < conf["break"] or weak else 0)


if __name__ == "__main__":
    main()

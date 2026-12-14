#!/usr/bin/env python3
"""Separation of duties: the implementer cannot edit QA's tests, and QA cannot edit product code.

Protected (QA-owned) paths: qa/** and .github/workflows/qa*.yml.
- A PR labelled `qa` (the QA thread's PR) may change only protected paths.
- Any other PR may not change protected paths, with one exception: it may delete lines
  from qa/pending.txt, which switches on the QA tests of the scenarios it implements.
- A PR labelled `qa-tooling` (a process change to these tools) is exempt; its review checks it.

Usage: python qa/tools/guard.py --base origin/main --labels "risk:low,qa"
"""
import argparse
import subprocess
import sys

PROTECTED = ("qa/", ".github/workflows/qa")
PENDING = "qa/pending.txt"


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def changed(base: str) -> list[str]:
    names = []
    for line in git("diff", "--name-status", "-M", f"{base}...HEAD").splitlines():
        parts = line.split("\t")
        names += parts[1:]  # a rename lists old and new path; both count
    return sorted(set(names))


def only_deletions(base: str, path: str) -> bool:
    diff = git("diff", "--unified=0", f"{base}...HEAD", "--", path)
    body = [ln for ln in diff.splitlines() if not ln.startswith(("+++", "---", "@@", "diff ", "index "))]
    return all(ln.startswith("-") for ln in body)


def problems(files: list[str], labels: set[str], pending_only_deleted: bool) -> list[str]:
    if "qa-tooling" in labels:
        return []
    prot = [f for f in files if f.startswith(PROTECTED)]
    if "qa" in labels:
        return [f"QA PR changes product file {f}: QA writes tests only, under qa/" for f in files if f not in prot]
    out = []
    for f in prot:
        if f == PENDING and pending_only_deleted:
            continue
        out.append(f"{f} is owned by QA: ask for a QA change instead of editing it"
                   + (" (pending.txt: only deleting lines is allowed)" if f == PENDING else ""))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--labels", default="")
    a = ap.parse_args()
    files = changed(a.base)
    labels = {x.strip() for x in a.labels.split(",") if x.strip()}
    found = problems(files, labels, PENDING not in files or only_deletions(a.base, PENDING))
    for p in found:
        print(f"ERROR {p}")
    print(f"guard: {len(files)} changed files, labels {sorted(labels) or '-'}, {len(found)} problems")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Separation of duties between the implementer and QA, checked on every PR.

CI runs this file from the BASE branch (workflow `qa-guard`, pull_request_target), so a PR
cannot weaken the guard that judges it. Labels are claims by the PR author, not proof: they
only choose which narrow set of files a PR may touch, and the reviewer checks the file list.

Zones:
  tests    qa/acceptance/**/*.ts     written only by QA PRs (label `qa`)
  pending  qa/pending.txt            QA PRs add or remove lines; any other PR may delete lines (or add
                                     comments), and may add a scenario only when this PR changes that
                                     scenario's spec (specs/NNN-*.md) and the line says why
                                     (`S002-A12  # superseded by spec 004 §2.3`): a spec change never
                                     waits for a QA rewrite, QA rewrites the test before G4 (ADR 0007 D6)
  tools    other qa/**, .github/workflows/qa*   only `qa-tooling` PRs, never together with tests
Every PR, whatever its labels:
  - files under qa/acceptance/ import only @playwright/test, node:*, qa/ helpers and shared/;
  - no added line of code (.ts/.tsx/.js/.mjs/.cjs/.py) outside qa/ hides code from mutation testing or lets test code detect a mutant: `Stryker disable`,
    a `pragma:` comment with `no mutate` (mutmut reads it anywhere in the comment), MUTANT_UNDER_TEST, __mutmut, __stryker__, STRYKER_.

Usage (from the PR checkout): python3 <base copy>/guard.py --base origin/main --labels "risk:low,qa"
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

TESTS = "qa/acceptance/"
PENDING = "qa/pending.txt"
TOOLS = ("qa/", ".github/workflows/qa")
IMPORT = re.compile(r"""(?:^|\n)\s*(?:import|export)\b[^;'"]*?from\s*["']([^"']+)["']|\bimport\(\s*["']([^"']+)["']\s*\)|\brequire\(\s*["']([^"']+)["']\s*\)""")
ALLOWED_IMPORT = re.compile(r"^(@playwright/test$|node:|\./|\.\./(?!\.\./)|\.\./\.\./shared/)")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def changed(base: str) -> list[str]:
    names = []
    for line in git("diff", "--name-status", "-M", f"{base}...HEAD").splitlines():
        names += line.split("\t")[1:]  # a rename lists old and new path; both count
    return sorted(set(names))


def added_lines(base: str, path: str | None = None) -> list[tuple[str, str]]:
    """(file, line) for every added line in the diff, optionally of one file."""
    out, current = [], ""
    for ln in git("diff", "--unified=0", f"{base}...HEAD", *(["--", path] if path else [])).splitlines():
        if ln.startswith("+++ "):
            current = ln[6:] if ln.startswith("+++ b/") else ""
        elif ln.startswith("+") and not ln.startswith("+++"):
            out.append((current, ln[1:]))
    return out


def zone(f: str) -> str:
    if f.startswith(TESTS) and f.endswith(".ts"):
        return "tests"
    if f == PENDING:
        return "pending"
    if f.startswith(TOOLS):
        return "tools"
    return "product"


def problems(files: list[str], labels: set[str], pending_only_deleted: bool) -> list[str]:
    out = []
    for f in files:
        z = zone(f)
        if "qa" in labels:  # the QA thread: tests and pending only
            if z in ("product", "tools"):
                out.append(f"QA PR changes {f}: QA PRs change only qa/acceptance/ and qa/pending.txt")
        elif z == "tests":
            out.append(f"{f} is a QA test: only a QA PR (label qa) may change it; ask the orchestrator")
        elif z == "pending" and not pending_only_deleted:
            out.append(f"{f}: outside a QA PR you may only delete lines (switch your scenarios on)")
        elif z == "tools" and "qa-tooling" not in labels:
            out.append(f"{f} is a QA tool: only a qa-tooling PR (full Opus review) may change it")
    if {"qa", "qa-tooling"} <= labels:
        out.append("a PR cannot be both qa and qa-tooling")
    return out


TAG_LINE = re.compile(r"^\s*S(\d{3})-A\d+[a-z]?\s*(#.*)?$")


def pending_additions(added: list[str], spec_files: list[str]) -> list[str]:
    """Scenario lines a non-QA PR adds to qa/pending.txt that are not justified: the tag's spec must be
    changed by this PR and the line must give the reason in a comment."""
    changed_specs = {Path(f).name[:3] for f in spec_files if f.startswith("specs/") and f.endswith(".md")}
    out = []
    for ln in added:
        if not ln.split("#")[0].strip():
            continue  # comments and blank lines
        m = TAG_LINE.match(ln)
        if not m:
            out.append(f"qa/pending.txt: {ln.strip()!r} is not one scenario tag like S002-A12")
        elif m.group(1) not in changed_specs:
            out.append(f"qa/pending.txt: {ln.split('#')[0].strip()} can be parked only by a PR that changes spec "
                       f"{m.group(1)}; a failing QA test is a bug in the lane until QA says otherwise")
        elif not (m.group(2) or "").lstrip("#").strip():
            out.append(f"qa/pending.txt: {ln.strip()} needs a reason, e.g. `# superseded by spec 004 §2.3`")
    return out


def flip_problems(files: list[str], root: Path) -> list[str]:
    """flip_check.py works on a throwaway *.flip.qa.ts copy; one in the tree means a flip was left behind."""
    return [f"{f} is a flip_check.py copy: delete it (flips never get committed)"
            for f in files if f.endswith(".flip.qa.ts") and (root / f).exists()]


def import_problems(root: Path) -> list[str]:
    out = []
    for f in sorted((root / TESTS).rglob("*.ts")):
        for m in IMPORT.finditer(f.read_text()):
            spec = next(g for g in m.groups() if g)
            if not ALLOWED_IMPORT.search(spec):
                out.append(f"{f.relative_to(root)} imports {spec}: QA tests are black-box (only @playwright/test, node:*, qa/ helpers, shared/)")
    return out


HIDE = re.compile(r"Stryker disable|pragma:.*no\s*mutate|MUTANT_UNDER_TEST|__mutmut|__stryker__|STRYKER_", re.I)


CODE = (".ts", ".tsx", ".js", ".mjs", ".cjs", ".py")  # docs, specs and workflows may mention the patterns


def disable_problems(lines: list[tuple[str, str]]) -> list[str]:
    return [f"{f} adds `{HIDE.search(ln).group(0)}`: mutation exclusions and mutant detection are a qa-tooling change"
            for f, ln in lines if f.endswith(CODE) and HIDE.search(ln) and not f.startswith("qa/")]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--labels", default="")
    a = ap.parse_args()
    files = changed(a.base)
    labels = {x.strip() for x in a.labels.split(",") if x.strip()}
    # Adding comment or blank lines (the file's header) is harmless. A lane may park a scenario only
    # when it changes that scenario's spec (pending_additions); anything else is refused.
    added_pending = [ln for _, ln in added_lines(a.base, PENDING)] if PENDING in files else []
    parked = [] if "qa" in labels else pending_additions(added_pending, files)
    found = problems(files, labels, True) + parked + flip_problems(files, Path(".")) + import_problems(Path(".")) + disable_problems(added_lines(a.base))
    for p in found:
        print(f"ERROR {p}")
    print(f"guard: {len(files)} changed files, labels {sorted(labels) or '-'}, {len(found)} problems")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()

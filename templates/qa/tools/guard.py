#!/usr/bin/env python3
"""Separation of duties between the implementer and QA, checked on every PR.

CI runs this file from the BASE branch (workflow `qa-guard`, pull_request_target), so a PR
cannot weaken the guard that judges it. Labels are claims by the PR author, not proof: they
only choose which narrow set of files a PR may touch, and the reviewer checks the file list.

Zones:
  tests    qa/acceptance/**/*.ts,    written only by the QA thread: in a QA PR (label `qa`), or in commits of
           qa/sim/**/*.ts            its own inside a lane or tweak PR (factory ADR 0020 D3, ADR 0014 D1):
                                     there a commit that touches a test touches nothing else (a remarks row
                                     may ride along). The guard cannot tell whose commit that is: the
                                     reviewer reads the tests diff. Never in a `qa-tooling` PR
  pending  qa/pending.txt            QA PRs add or remove lines; any other PR may delete lines (or add
                                     comments), and may park a scenario only when its own spec diff
                                     removes, retires or rewords THAT scenario, as
                                     `S002-A12  # parked: superseded by spec 004 §2.3`: a spec change never
                                     waits for a QA rewrite; G4 waits until QA rewrote it (ADR 0007 D6)
  bugs     qa/known-bugs.txt         QA PRs add or remove lines; any other PR may only delete lines:
                                     the fix PR deletes its bug, which turns the @bugN test into one
                                     that must pass (ADR 0008)
  remarks  qa/remarks.md,             the owner's remarks and their checks (factory ADR 0024): any PR may add
           qa/review-items.md        lines, so a row travels in the PR that brings its check (a lane, a QA or a
                                     tweak PR); a remarks row may be rewritten only while its check is `open`
                                     (to name the new check); any other removed line needs `qa-tooling`
  tools    other qa/**, .github/workflows/qa*   only `qa-tooling` PRs, never together with tests
Every PR, whatever its labels:
  - files under qa/acceptance/ import only @playwright/test, node:*, qa/ helpers and shared/; files under
    qa/sim/ (scenarios on the virtual clock, factory ADR 0021) only vitest, node:*, qa/ helpers, shared/ and sim/;
  - no added `test.fail` / `it.fails` in qa/acceptance/ or qa/sim/: a known bug is `@bugN` + qa/known-bugs.txt, so its fix is one PR;
  - no added line of code (.ts/.tsx/.js/.mjs/.cjs/.py) outside qa/ hides code from mutation testing or lets test code detect a mutant: `Stryker disable`,
    a `pragma:` comment with `no mutate` (mutmut reads it anywhere in the comment), MUTANT_UNDER_TEST, __mutmut, __stryker__, STRYKER_.

Usage (from the PR checkout): python3 <base copy>/guard.py --base origin/main --labels "risk:low,qa"
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

TESTS = "qa/acceptance/"
SIM = "qa/sim/"  # QA's scenarios on the product's virtual clock (factory ADR 0021): same zone as tests
PENDING = "qa/pending.txt"
KNOWN = "qa/known-bugs.txt"
REMARKS = ("qa/remarks.md", "qa/review-items.md")  # factory ADR 0024: the owner's remarks and the items QA walks
TOOLS = ("qa/", ".github/workflows/qa")
IMPORT = re.compile(r"""(?:^|\n)\s*(?:import|export)\b[^;'"]*?from\s*["']([^"']+)["']|\bimport\(\s*["']([^"']+)["']\s*\)|\brequire\(\s*["']([^"']+)["']\s*\)""")
ALLOWED_IMPORT = re.compile(r"^(@playwright/test$|node:|\./|\.\./(?!\.\./)|\.\./\.\./shared/)")
# qa/sim/ drives the product's simulation harness (sim/, its changes get the full review) on a virtual
# clock with vitest; it still may not reach into web/ or server/ directly.
ALLOWED_SIM_IMPORT = re.compile(r"^(vitest$|node:|\./|\.\./(?!\.\./)|\.\./\.\./shared/|\.\./\.\./sim/)")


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


def removed_lines(base: str, path: str) -> list[str]:
    """Every removed line of one file in the diff."""
    out = []
    for ln in git("diff", "--unified=0", f"{base}...HEAD", "--", path).splitlines():
        if ln.startswith(("--- a/", "--- /dev/null")):
            continue  # the file header, not a removed line (a removed line may itself start with "--")
        if ln.startswith("-"):
            out.append(ln[1:])
    return out


def remark_cells(line: str) -> list[str] | None:
    """The cells of a qa/remarks.md row, or None for a header, separator or prose line. Same rule as
    factory scripts/remarks_check.py rows(): a row starts with a date (a time after it is allowed)."""
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    return cells if len(cells) >= 3 and re.match(r"\d{4}-\d{2}-\d{2}", cells[0]) else None


def remark_removals(path: str, removed: list[str], added: list[str]) -> list[str]:
    """Outside `qa-tooling`, the remarks lists only grow. The one allowed removal: a qa/remarks.md row
    whose check was `open`, replaced in the same PR by a row with the same date and remark (naming its
    check). Deleting an open row is refused: open rows are the remarks nobody has fixed yet."""
    out = []
    kept = {tuple(c[:2]) for c in map(remark_cells, added) if c}
    for ln in removed:
        if not ln.strip():
            continue
        cells = remark_cells(ln) if path == "qa/remarks.md" else []
        if cells is None:
            continue  # header, separator or prose: not a remark
        if cells and cells[-1].lower() == "open" and tuple(cells[:2]) in kept:
            continue
        out.append(f"{path}: removes {ln.strip()[:70]!r}: an owner remark or review item leaves only in a qa-tooling PR")
    return out


def zone(f: str) -> str:
    if f.startswith((TESTS, SIM)) and f.endswith(".ts"):
        return "tests"
    if f in REMARKS:
        return "remarks"
    if f == PENDING:
        return "pending"
    if f == KNOWN:
        return "bugs"
    if f.startswith(TOOLS):
        return "tools"
    return "product"


def problems(files: list[str], labels: set[str], pending_only_deleted: bool) -> list[str]:
    out = []
    for f in files:
        z = zone(f)
        if "qa" in labels:  # the QA thread: tests and pending only
            if z in ("product", "tools"):  # remarks are allowed: the row rides with its test
                out.append(f"QA PR changes {f}: QA PRs change only qa/acceptance/, qa/sim/, qa/pending.txt, qa/known-bugs.txt and the remarks lists")
        elif z == "tests" and "qa-tooling" in labels:
            out.append(f"{f} is a QA test: a qa-tooling PR never changes tests together with the tools that judge them")
        elif z == "tests":
            continue  # QA commits ride in the lane's PR (ADR 0020 D3); mixed_commits() checks they stay separate
        elif z == "pending" and not pending_only_deleted:
            out.append(f"{f}: outside a QA PR you may only delete lines (switch your scenarios on)")
        elif z == "tools" and "qa-tooling" not in labels:
            out.append(f"{f} is a QA tool: only a qa-tooling PR (full Opus review) may change it")
    if {"qa", "qa-tooling"} <= labels:
        out.append("a PR cannot be both qa and qa-tooling")
    return out


def mixed_commits(commits: list[tuple[str, list[str]]]) -> list[str]:
    """Outside a QA PR, QA's tests and the lane's code share a PR but never a commit (ADR 0020 D3)."""
    out = []
    for sha, files in commits:
        kinds = {zone(f) for f in files} - {"remarks"}  # a remark row may share the commit of its test
        if "tests" in kinds and len(kinds) > 1:
            out.append(f"commit {sha[:9]} changes QA tests together with other files: "
                       "in a lane PR only the QA thread changes tests, in commits of their own")
    return out


def commits(base: str) -> list[tuple[str, list[str]]]:
    out = []
    for sha in git("rev-list", "--no-merges", f"{base}..HEAD").split():
        # --no-renames: a test moved out of qa/ must show its old path too, or the move looks like product code
        out.append((sha, [f for f in git("show", "--name-only", "--no-renames", "--format=", sha).splitlines() if f]))
    return out


def merge_problems(base: str) -> list[str]:
    """A merge may bring tests in, but never decide about them: its tests must equal the automatic merge of its
    parents. Otherwise `git merge -s ours`, or taking one side, drops QA's tests in a place no commit shows."""
    out = []
    for line in git("rev-list", "--merges", "--parents", f"{base}..HEAD").splitlines():
        sha, *parents = line.split()
        if len(parents) != 2:
            out.append(f"merge {sha[:9]} has {len(parents)} parents: merge one branch at a time")
            continue
        auto = subprocess.run(["git", "merge-tree", "--write-tree", *parents], capture_output=True, text=True)
        if auto.returncode not in (0, 1):  # 1 = conflicts, the tree is still printed; anything else is a failure
            raise SystemExit(f"ERROR cannot check merge {sha[:9]}: {auto.stderr.strip()}")
        differs = git("diff", "--name-only", "--no-renames", auto.stdout.split()[0], sha).splitlines()
        out += [f"merge {sha[:9]} changes {f} by hand: a merge takes QA tests as git merges them. On a conflict the QA "
                "thread first commits main's version of the file, then merges, then commits its own change"
                for f in differs if zone(f) == "tests"]
    return out


TAG_LINE = re.compile(r"^\s*S(\d{3})-(A\d+[a-z]?)\s*(#.*)?$")
PARK = "# parked:"
SCENARIO = re.compile(r"^- \*\*(A\d+[a-z]?)\*\*(.*)$")
RETIRED = re.compile(r"\((?:deprecated|retired)\b|^\s*~~", re.I)  # same as trace.py


def spec_scenarios(text: str) -> dict[str, str]:
    """{'A12': text} for the live scenarios of one spec (the parser trace.py uses)."""
    m = re.search(r"^## 3\. Acceptance scenarios\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    out = {}
    for line in (m.group(1) if m else "").splitlines():
        s = SCENARIO.match(line)
        if s and not RETIRED.search(s.group(2)):
            out[s.group(1)] = s.group(2).strip()
    return out


def changed_scenarios(base: str, spec_files: list[str], root: Path = Path(".")) -> set[str]:
    """'S002-A12' for every scenario this PR removes, retires or rewords (base vs head of each spec)."""
    out = set()
    fork = git("merge-base", base, "HEAD").strip()  # the PR's own change, not what main did since
    for f in spec_files:
        name = Path(f).name
        if not (f.startswith("specs/") and re.match(r"\d{3}-.*\.md$", name)):
            continue
        try:
            before = spec_scenarios(git("show", f"{fork}:{f}"))
        except subprocess.CalledProcessError:
            before = {}  # a new spec: nothing of it can have a QA test to park
        head = root / f
        after = spec_scenarios(head.read_text()) if head.exists() else {}
        out |= {f"S{name[:3]}-{a}" for a, text in before.items() if after.get(a) != text}
    return out


def pending_additions(added: list[str], changed: set[str]) -> list[str]:
    """Scenario lines a non-QA PR adds to qa/pending.txt that are not justified (ADR 0007 D6): the PR's
    own spec diff must remove, retire or reword that very scenario, and the line must say
    `# parked: <why>`, so trace.py and next_step.py hold G4 until QA rewrites the test."""
    out = []
    for ln in added:
        if not ln.split("#")[0].strip():
            continue  # comments and blank lines
        m = TAG_LINE.match(ln)
        if not m:
            out.append(f"qa/pending.txt: {ln.strip()!r} is not one scenario tag like S002-A12")
            continue
        tag = f"S{m.group(1)}-{m.group(2)}"
        if tag not in changed:
            out.append(f"qa/pending.txt: {tag} can be parked only by a PR whose spec diff changes, retires or removes "
                       f"that scenario; a failing QA test is a bug in the lane until QA says otherwise")
        elif not (m.group(3) or "").startswith(PARK) or not m.group(3)[len(PARK):].strip():
            out.append(f"qa/pending.txt: {ln.strip()} must read `{tag}  {PARK} superseded by spec NNN §x.y`")
    return out


def known_bug_additions(added: list[str]) -> list[str]:
    """Only QA lists a bug as known (expected to fail); anyone else adding a line would switch a test off."""
    return [f"{KNOWN}: {ln.strip()!r}: only a QA PR may list a known bug; a fix PR only deletes lines"
            for ln in added if ln.split("#")[0].strip()]


FAIL_MARK = re.compile(r"\b(?:test|it)\.fails?\b")


def fail_mark_problems(lines: list[tuple[str, str]]) -> list[str]:
    return [f"{f} adds `test.fail`: tag the test @bug<N> and list N in {KNOWN} instead, so the fix PR needs no QA PR (ADR 0008)"
            for f, ln in lines if f.startswith((TESTS, SIM)) and FAIL_MARK.search(ln)]


def flip_problems(files: list[str], root: Path) -> list[str]:
    """flip_check.py works on a throwaway *.flip.qa.ts copy; one in the tree means a flip was left behind."""
    return [f"{f} is a flip_check.py copy: delete it (flips never get committed)"
            for f in files if f.endswith(".flip.qa.ts") and (root / f).exists()]


def relative_inside(root: Path, f: Path, spec: str, sim: bool) -> bool:
    """A relative import must land in qa/ or shared/ (and sim/ from qa/sim/) after `..` is resolved:
    `../../sim/../server/x` passes the prefix check but is server code."""
    if not spec.startswith("."):
        return True
    target = os.path.relpath(os.path.normpath(os.path.join(f.parent, spec)), root).replace(os.sep, "/")
    return target.startswith(("qa/", "shared/") + (("sim/",) if sim else ()))


def import_problems(root: Path) -> list[str]:
    out = []
    for folder, allowed, what in ((TESTS, ALLOWED_IMPORT, "@playwright/test, node:*, qa/ helpers, shared/"),
                                  (SIM, ALLOWED_SIM_IMPORT, "vitest, node:*, qa/ helpers, shared/, sim/")):
        for f in sorted((root / folder).rglob("*.ts")):
            for m in IMPORT.finditer(f.read_text()):
                spec = next(g for g in m.groups() if g)
                if not allowed.search(spec) or not relative_inside(root, f, spec, folder == SIM):
                    out.append(f"{f.relative_to(root)} imports {spec}: QA tests are black-box (only {what})")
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
    parked = [] if "qa" in labels else pending_additions(added_pending, changed_scenarios(a.base, files))
    added_known = [ln for _, ln in added_lines(a.base, KNOWN)] if KNOWN in files else []
    bugs = [] if "qa" in labels else known_bug_additions(added_known)
    all_added = added_lines(a.base)
    separate = mixed_commits(commits(a.base)) + merge_problems(a.base) if not {"qa", "qa-tooling"} & labels else []
    if "qa-tooling" not in labels:
        separate += [p for f in REMARKS if f in files for p in
                     remark_removals(f, removed_lines(a.base, f), [ln for _, ln in added_lines(a.base, f)])]
    if {"qa", "tweak"} <= labels:
        separate.append("a PR cannot be both qa and tweak")
    found = problems(files, labels, True) + separate + parked + bugs + fail_mark_problems(all_added) + flip_problems(files, Path(".")) + import_problems(Path(".")) + disable_problems(all_added)
    for p in found:
        print(f"ERROR {p}")
    print(f"guard: {len(files)} changed files, labels {sorted(labels) or '-'}, {len(found)} problems")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()

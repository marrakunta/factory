#!/usr/bin/env python3
"""Mutation testing on the source files a PR changes (Stryker for TypeScript, mutmut for Python), with a break threshold.

Mutation testing changes the code on purpose (flips a condition, drops a call, swaps + for -)
and re-runs the unit tests. A test suite that stays green on a broken program does not test
that line. The score is killed / (killed + survived + no coverage) on the mutated files.

Reads qa/mutation.json: {"mutate": [globs], "exclude": [globs], "break": 60, "file_floor": 40,
"node_dir": "."}. Globs are relative to the repo root; `node_dir` is the folder that holds
package.json and node_modules when the JS part is not at the root (a monorepo, e.g. "app").
Python: add "python": {"dir": "server", "mutate": [globs], "exclude": [globs], "mutmut": "3.10.0", "config": {the [tool.mutmut] table}} (globs
relative to the repo root, `dir` holds pyproject.toml with a [tool.mutmut] section and the tests; run with uv).
Python and TypeScript results are scored together against the same `break` and `file_floor`.
Fails when the total is below `break` or any single file is below `file_floor`, so one weak
file cannot hide behind strong ones. Lists changed source files that no glob covers, so the
reviewer sees logic that escaped mutation. `Stryker disable` comments are refused by guard.py.
Scope (factory docs/process/ci-time.md, ADR 0007): on a pull request only the CHANGED LINES are mutated
(TypeScript: Stryker line ranges; Python: mutmut on the functions and methods those lines touch), so a
one-line fix in a 1000-line file costs seconds, not ten minutes, and old debt elsewhere in the file
does not block the lane. Whole files are mutated weekly and once before G4 by qa-mutation-full.yml
(`--report-only`: the score is shown and annotated, it never turns main red).
Usage: python qa/tools/mutate_changed.py --base origin/main                (changed lines; the PR gate)
       python qa/tools/mutate_changed.py --all --report-only                 (weekly baseline of every file)
Writes <node_dir>/reports/mutation/mutation.json (Stryker) and <python dir>/mutants/ (mutmut), prints the score.
"""
import argparse
import fnmatch
import json
import os
import subprocess
import re
import sys
from pathlib import Path

CONF = Path("qa/mutation.json")
HUNK = re.compile(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@")


def matches(path: str, globs: list[str]) -> bool:
    return any(fnmatch.fnmatch(path, g) for g in globs)


SOURCE = (".ts", ".tsx", ".js", ".mjs", ".py")
NOT_LOGIC = ("qa/", "e2e/", "stand/", ".github/", "tests/")


def changed_files(base: str | None) -> list[str]:
    if base:
        return subprocess.run(["git", "diff", "--name-only", "--diff-filter=AMR", f"{base}...HEAD"],
                              check=True, capture_output=True, text=True).stdout.splitlines()
    skip = {"node_modules", ".venv", "mutants", ".stryker-tmp"}
    return [str(p) for pat in ("*.ts*", "*.py") for p in Path(".").rglob(pat) if not skip & set(p.parts)]


Range = tuple[int, int]


def changed_ranges(base: str, path: str) -> list[Range]:
    """Line ranges of `path` that the PR added or changed (new-file numbering). A pure deletion keeps
    the lines around it, since removing a guard changes what the next line does."""
    out = subprocess.run(["git", "diff", "-U0", f"{base}...HEAD", "--", path],
                         check=True, capture_output=True, text=True).stdout
    return hunk_ranges(out)


def hunk_ranges(diff: str) -> list[Range]:
    ranges: list[Range] = []
    for line in diff.splitlines():
        m = HUNK.match(line)
        if not m:
            continue
        start, count = int(m.group(1)), int(m.group(2) or 1)
        ranges.append((start, start + count - 1) if count else (max(start, 1), start + 1))
    return merge(ranges)


def merge(ranges: list[Range], gap: int = 2) -> list[Range]:
    out: list[Range] = []
    for s, e in sorted(ranges):
        if out and s <= out[-1][1] + gap + 1:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out


def py_functions(source: str, ranges: list[Range]) -> list[str]:
    """mutmut 3 names a mutant after its top-level function (x_name) or method (xǁClassǁname).
    Return those names for the functions and methods that the ranges touch."""
    import ast
    def hit(n) -> bool:  # a decorator line belongs to the function it decorates
        start = min([n.lineno] + [d.lineno for d in getattr(n, "decorator_list", [])])
        return any(s <= n.end_lineno and start <= e for s, e in ranges)
    fn = (ast.FunctionDef, ast.AsyncFunctionDef)
    names = []
    for node in ast.parse(source).body:
        if isinstance(node, fn) and hit(node):
            names.append(f"x_{node.name}")
        elif isinstance(node, ast.ClassDef):
            names += [f"xǁ{node.name}ǁ{m.name}" for m in node.body if isinstance(m, fn) and hit(m)]
    return sorted(names)


def targets(files: list[str], conf: dict) -> list[str]:
    return sorted(f for f in files if matches(f, conf.get("mutate", [])) and not matches(f, conf.get("exclude", [])))


def py_targets(files: list[str], conf: dict) -> list[str]:
    py = conf.get("python")
    if not py:
        return []
    return sorted(f for f in files if f.endswith(".py") and matches(f, py["mutate"]) and not matches(f, py.get("exclude", [])))


def py_module(path: str, pydir: str) -> str:
    """server/app/providers/fake.py -> app.providers.fake (mutmut's module name); __init__ -> its package."""
    rel = path[len(pydir.rstrip("/")) + 1:].removesuffix(".py")
    return rel.removesuffix("/__init__").replace("/", ".")


KILLED = {1, 3, 37}
TIMEOUT = {36, 24, -24, 152, 255}
NOT_CHECKED = {5, 33}


def py_counts(codes: dict) -> dict[str, int]:
    """mutmut exit codes -> Stryker statuses. Unknown codes (skipped 34, suspicious 35, interrupted 2,
    segfault, anything new) count as Survived, so they fail closed."""
    out: dict[str, int] = {}
    for code in codes.values():
        status = ("Survived" if code == 0 else "NoCoverage" if code is None or code in NOT_CHECKED
                  else "Killed" if code in KILLED else "Timeout" if code in TIMEOUT else "Survived")
        out[status] = out.get(status, 0) + 1
    return out


def check_mutmut_config(py: dict) -> None:
    """The mutmut settings are QA's: they must equal python.config in qa/mutation.json. Otherwise a PR could
    raise the score with do_not_mutate_patterns, disable_mutation_types or mutate_only_covered_lines."""
    import tomllib
    pydir = Path(py["dir"])
    actual = tomllib.loads((pydir / "pyproject.toml").read_text()).get("tool", {}).get("mutmut", {})
    if actual != py.get("config"):
        sys.exit(f"mutation: [tool.mutmut] in {pydir}/pyproject.toml is {actual}, qa/mutation.json python.config says "
                 f"{py.get('config')}: mutmut settings are a qa-tooling change")
    for other in ("setup.cfg", "mutmut.ini"):
        if (pydir / other).exists() and "[mutmut]" in (pydir / other).read_text():
            sys.exit(f"mutation: {pydir}/{other} has a [mutmut] section: mutmut settings live only in pyproject.toml")


def run_mutmut(files: list[str], conf: dict, funcs: dict[str, list[str]] | None = None) -> dict[str, dict[str, int]]:
    """Run mutmut on these Python files; return {file: status counts}. With `funcs` ({file: mutmut
    function names}), only the mutants of those functions run and count."""
    py = conf["python"]
    pydir = py["dir"]
    check_mutmut_config(py)
    mods = {f: py_module(f, pydir) for f in files}
    keep = {f: [f"{mods[f]}.{n}__mutmut_" for n in funcs[f]] for f in files} if funcs is not None else None
    patterns = ([p + "*" for f in files for p in keep[f]] if keep is not None else [m + ".*" for m in mods.values()])
    cmd = ["uv", "run", "--with", f"mutmut=={py.get('mutmut', '3.10.0')}", "mutmut", "run", *patterns]
    subprocess.run(["rm", "-rf", "mutants"], cwd=pydir)
    if subprocess.run(cmd, cwd=pydir).returncode != 0:
        sys.exit("mutation: mutmut failed to run")
    out = {}
    for f in files:
        meta = Path(pydir) / "mutants" / (f[len(pydir.rstrip("/")) + 1:] + ".meta")
        codes = json.loads(meta.read_text()).get("exit_code_by_key", {}) if meta.exists() else {}
        if not meta.exists():
            sys.exit(f"mutation: mutmut produced no result for {f} ({meta}): is it excluded by the mutmut settings?")
        if keep is not None:
            codes = {k: v for k, v in codes.items() if k.startswith(tuple(keep[f]))}
        out[f] = py_counts(codes)
    return out


def unmatched(files: list[str], conf: dict) -> list[str]:
    """Changed non-test source files that neither a mutate glob nor an exclude glob names."""
    return sorted(f for f in files if f.endswith(SOURCE) and not f.startswith(NOT_LOGIC)
                  and ".test." not in f and ".config." not in f
                  and "/tests/" not in "/" + f and not Path(f).name.startswith(("test_", "conftest"))
                  and not matches(f, conf.get("mutate", [])) and not matches(f, conf.get("exclude", []))
                  and not matches(f, conf.get("python", {}).get("mutate", []))
                  and not matches(f, conf.get("python", {}).get("exclude", [])))


def pct(counts: dict) -> float:
    killed = counts.get("Killed", 0) + counts.get("Timeout", 0)
    total = killed + counts.get("Survived", 0) + counts.get("NoCoverage", 0)
    return 100.0 * killed / total if total else 100.0


def file_pct(counts: dict) -> float | None:
    """Score of one file; None when it has no countable mutants (empty __init__, constants, types only).
    Hiding code with pragmas or mutmut settings is blocked elsewhere (guard.py, check_mutmut_config)."""
    n = sum(counts.get(k, 0) for k in ("Killed", "Timeout", "Survived", "NoCoverage"))
    return pct(counts) if n else None


def score(report: Path) -> tuple[float, dict, dict[str, float | None]]:
    """(total %, status counts, {file: %})."""
    files = json.loads(report.read_text())["files"]
    counts: dict[str, int] = {}
    per_file = {}
    for name, f in files.items():
        mine: dict[str, int] = {}
        for m in f["mutants"]:
            counts[m["status"]] = counts.get(m["status"], 0) + 1
            mine[m["status"]] = mine.get(m["status"], 0) + 1
        per_file[name] = file_pct(mine)
    return pct(counts), counts, per_file


def run_stryker(node_dir: str, mutate: list[str], n_files: int) -> None:
    config = os.path.relpath("qa/stryker.config.json", node_dir)
    proc = subprocess.run(["npx", "stryker", "run", config, "--mutate", ",".join(mutate)], cwd=node_dir,
                          capture_output=True, text=True)
    print(proc.stdout + proc.stderr)
    if proc.returncode != 0:
        sys.exit("mutation: stryker failed to run")
    m = re.search(r"Instrumented (\d+) source file", proc.stdout + proc.stderr)
    if not m or int(m.group(1)) < n_files:  # a target the product's own config keeps away from Stryker
        sys.exit(f"mutation: Stryker instrumented {m.group(1) if m else 'no'} of {n_files} files: excluded by the product's config?")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--scope", choices=("lines", "files"), default="lines",
                    help="lines (default with --base): only the changed lines; files: whole changed files")
    ap.add_argument("--report-only", action="store_true", help="print and annotate the score, never fail")
    a = ap.parse_args()
    conf = json.loads(CONF.read_text())
    changed = changed_files(None if a.all else a.base)
    by_lines = bool(a.base) and not a.all and a.scope == "lines"
    escaped = unmatched(changed, conf)
    if escaped:
        print("mutation: changed source files no glob in qa/mutation.json covers (reviewer: logic or glue?): " + ", ".join(escaped))
    files = targets(changed, conf)
    pyfiles = py_targets(changed, conf)
    ranges = {f: changed_ranges(a.base, f) for f in files + pyfiles} if by_lines else {}
    funcs = ({f: py_functions(Path(f).read_text(), ranges[f]) for f in pyfiles} if by_lines else None)
    if funcs is not None:
        for f in [f for f in pyfiles if not funcs[f]]:
            print(f"mutation: {f}: the changed lines are outside any function (imports, constants): nothing to mutate")
        pyfiles = [f for f in pyfiles if funcs[f]]
    if not files and not pyfiles:
        print("mutation: no changed source files to mutate")
        return
    what = "changed lines of" if by_lines else "whole files"
    print(f"mutation: mutating {what} " + ", ".join(files + pyfiles))
    counts: dict[str, int] = {}
    per_file: dict[str, float | None] = {}
    if files:
        node_dir = conf.get("node_dir", ".")
        prefix = "" if node_dir == "." else node_dir.rstrip("/") + "/"
        inside = [f for f in files if f.startswith(prefix)]
        mutate = ([f"{f[len(prefix):]}:{s}-{e}" for f in inside for s, e in ranges[f]] if by_lines
                  else [f[len(prefix):] for f in inside])
        run_stryker(node_dir, mutate, len(inside))
        _, counts, js_files = score(Path(node_dir) / "reports/mutation/mutation.json")
        per_file = {f: js_files.get(f[len(prefix):]) for f in inside}
    if pyfiles:
        for f, c in run_mutmut(pyfiles, conf, funcs).items():
            per_file[f] = file_pct(c)
            for k, v in c.items():
                counts[k] = counts.get(k, 0) + v
    total = pct(counts)
    empty = sorted(f for f, p in per_file.items() if p is None)
    for f in empty:
        print(f"mutation: no mutants in {'the changed lines of ' if by_lines else ''}{f}: not scored "
              "(constants, types or comments only; the reviewer checks it holds no logic)")
    per_file = {f: p for f, p in per_file.items() if p is not None}
    floor = conf.get("file_floor", 0)
    weak = {f: p for f, p in per_file.items() if p < floor}
    files_txt = ", ".join(f"{f} {p:.0f}%" for f, p in sorted(per_file.items()))
    label = "changed lines" if by_lines else "whole files"
    line = (f"Mutation score ({label}): {total:.1f}% {counts}; files: {files_txt}; "
            f"break below {conf['break']}% total or {floor}% per file" + (" (report only)" if a.report_only else ""))
    print(line)
    if os.environ.get("GITHUB_ACTIONS"):  # an annotation is readable over REST from a thread
        print(f"::notice title=qa-mutation::{line}")
    for f, p in weak.items():
        print(f"mutation: {f} {p:.1f}% is below the per-file floor {floor}%")
    sys.exit(0 if a.report_only else 1 if total < conf["break"] or weak else 0)


if __name__ == "__main__":
    main()

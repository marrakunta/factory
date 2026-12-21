#!/usr/bin/env python3
"""Traceability: every acceptance scenario in specs/ has a QA-owned test.

A QA test names the scenario it proves with a tag in its title: `@S001-A16` (spec 001,
scenario A16). Only the title string of a `test(` / `it(` call counts (not comments, not
skipped or fixme tests), and only files under qa/acceptance/ (browser) and qa/sim/ (the product's
simulation on a virtual clock, factory ADR 0021): tests the implementer wrote do not.
A scenario listed in qa/pending.txt has a QA test that does not run yet (its lane is not
merged). Retired scenarios (marked `deprecated` or `retired`) are skipped.

Usage: python qa/tools/trace.py [--root .] [--spec 001] [--strict] [--markdown]
  --strict  exit 1 if a scenario of the chosen specs is missing or still pending.
  --live-count  print only the number of live QA scenarios (CI uses it: zero tests may pass
                only when nothing is live yet).
The G4 check (100% live for the finished spec) is run by factory's next_step.py on the last
lane's PR, from factory, so nothing in the product repo can switch it off.
Always exits 1 when a test tags a scenario that does not exist, or pending.txt names one
that has no QA test.
"""
import argparse
import os
import re
import sys
from pathlib import Path

SCENARIO = re.compile(r"^- \*\*(A\d+[a-z]?)\*\*(.*)$")
TAG = re.compile(r"@S(\d{3})-(A\d+[a-z]?)\b")
TEST_TITLE = re.compile(r"\b(?:test|it)(?:\.(only|skip|fixme|todo|fail|fails|concurrent|slow))?\s*\(\s*([\"'`])(.*?)(?<!\\)\2", re.S)
RETIRED = re.compile(r"\((?:deprecated|retired)\b|^\s*~~", re.I)


def scenarios(root: Path) -> dict[str, str]:
    """{'S001-A16': 'WHEN ...'} for every live scenario in specs/NNN-*.md."""
    out = {}
    for spec in sorted((root / "specs").glob("[0-9][0-9][0-9]-*.md")):
        num = spec.name[:3]
        text = spec.read_text()
        m = re.search(r"^## 3\. Acceptance scenarios\n(.*?)(?=^## |\Z)", text, re.S | re.M)
        for line in (m.group(1) if m else "").splitlines():
            s = SCENARIO.match(line)
            if s and not RETIRED.search(s.group(2)):
                out[f"S{num}-{s.group(1)}"] = s.group(2).strip()
    return out


QA_DIRS = ("acceptance", "sim")
NOT_RUNNING = ("skip", "fixme", "todo", "fail", "fails")  # an expected failure proves nothing about the scenario


def qa_files(root: Path) -> list[Path]:
    return [f for d in QA_DIRS for f in sorted((root / "qa" / d).rglob("*.ts"))]


def qa_tags(root: Path) -> dict[str, list[str]]:
    """{'S001-A16': ['qa/acceptance/sync.qa.ts']} from QA-owned test files."""
    out: dict[str, list[str]] = {}
    for f in qa_files(root):
        titles = [t for mod, _, t in TEST_TITLE.findall(f.read_text()) if mod not in NOT_RUNNING]
        for num, sid in TAG.findall("\n".join(titles)):
            out.setdefault(f"S{num}-{sid}", [])
            rel = str(f.relative_to(root))
            if rel not in out[f"S{num}-{sid}"]:
                out[f"S{num}-{sid}"].append(rel)
    return out


def pending(root: Path) -> set[str]:
    p = root / "qa" / "pending.txt"
    if not p.exists():
        return set()
    return {ln.split("#")[0].strip() for ln in p.read_text().splitlines() if ln.split("#")[0].strip()}


def known_bugs(root: Path) -> list[str]:
    """Issue numbers in qa/known-bugs.txt (ADR 0008)."""
    p = root / "qa" / "known-bugs.txt"
    if not p.exists():
        return []
    return [ln.split("#")[0].strip() for ln in p.read_text().splitlines() if ln.split("#")[0].strip()]


def all_titles(root: Path) -> str:
    out = []
    for f in qa_files(root):
        out += [t for mod, _, t in TEST_TITLE.findall(f.read_text()) if mod not in NOT_RUNNING]
    return "\n".join(out)


def parked(root: Path) -> list[str]:
    """Tests waiting for QA: every line a lane parked (`# parked: ...`, ADR 0007 D6), live scenario or
    not, plus pending tags whose scenario was retired. Any of them anywhere keeps G4 closed."""
    p = root / "qa" / "pending.txt"
    marked = set()
    if p.exists():
        marked = {ln.split("#")[0].strip() for ln in p.read_text().splitlines()
                  if "# parked:" in ln and ln.split("#")[0].strip()}
    sc = scenarios(root)
    return sorted(marked | {t for t in pending(root) if t not in sc})


def report(root: Path, specs: list[str] | None) -> tuple[list[dict], list[str]]:
    sc, tags, pend = scenarios(root), qa_tags(root), pending(root)
    # A test whose scenario a spec change retired is not an error while it is parked in pending.txt
    # (the lane that changed the spec parks it; QA rewrites or removes it before G4, ADR 0007 D6).
    errors = [f"{t} is tagged in {', '.join(tags[t])} but no live scenario has that id" for t in tags
              if t not in sc and t not in pend]
    errors += [f"qa/pending.txt names {p}, which has no QA test" for p in sorted(pend) if p not in tags]
    errors += [f"qa/known-bugs.txt names #{b}, but no running QA test title carries @bug{b}" for b in known_bugs(root)
               if not re.search(rf"@bug{b}\b", all_titles(root))]
    rows = []
    for sid, text in sc.items():
        if specs and sid[1:4] not in specs:
            continue
        state = "missing" if sid not in tags else "pending" if sid in pend else "live"
        rows.append({"id": sid, "state": state, "files": tags.get(sid, []), "text": text})
    return rows, errors


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--spec", action="append", help="limit to spec number(s), e.g. 001")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--live-count", action="store_true")
    a = ap.parse_args()
    rows, errors = report(Path(a.root), a.spec)
    live = sum(r["state"] == "live" for r in rows)
    if a.live_count:
        print(live)
        return
    pend = sum(r["state"] == "pending" for r in rows)
    missing = [r for r in rows if r["state"] == "missing"]
    total = len(rows) or 1
    summary = f"Criteria coverage (QA-owned): {live}/{len(rows)} live, {pend} pending, {len(missing)} missing ({100 * live // total}% live)"
    if a.markdown:
        print(f"### {summary}\n\n| Scenario | State | QA test |\n|---|---|---|")
        for r in rows:
            print(f"| {r['id']} | {r['state']} | {', '.join(r['files']) or '-'} |")
    else:
        print(summary)
        for r in missing:
            print(f"  missing {r['id']}: {r['text'][:90]}")
    if os.environ.get("GITHUB_ACTIONS"):  # an annotation is readable over REST from a thread
        print(f"::notice title=qa-trace::{summary}")
    for e in errors:
        print(f"ERROR {e}")
    left = parked(Path(a.root))
    for t in left:
        print(f"parked {t}: a lane parked it after a spec change; QA rewrites or removes the test before G4")
    if errors or (a.strict and (missing or pend or left)):
        sys.exit(1)


if __name__ == "__main__":
    main()

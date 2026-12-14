#!/usr/bin/env python3
"""Traceability: every acceptance scenario in specs/ has a QA-owned test.

A QA test names the scenario it proves with a tag in its title: `@S001-A16` (spec 001,
scenario A16). Only the title string of a `test(` / `it(` call counts (not comments, not
skipped or fixme tests), and only files under qa/acceptance/: tests the implementer wrote do not.
A scenario listed in qa/pending.txt has a QA test that does not run yet (its lane is not
merged). Retired scenarios (marked `deprecated` or `retired`) are skipped.

Usage: python qa/tools/trace.py [--root .] [--spec 001] [--strict] [--markdown]
  --strict  exit 1 if a scenario of the chosen specs is missing or still pending.
Without --spec, every spec whose status line says "pending acceptance"
is checked strictly anyway: the last lane's PR marks the spec pending acceptance, so it
cannot merge (and G4 cannot start) while a scenario lacks a live QA test.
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
STRICT_STATUS = re.compile(r"^- Status:.*\bpending acceptance\b", re.I | re.M)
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


def qa_tags(root: Path) -> dict[str, list[str]]:
    """{'S001-A16': ['qa/acceptance/sync.qa.ts']} from QA-owned test files."""
    out: dict[str, list[str]] = {}
    for f in sorted((root / "qa" / "acceptance").rglob("*.ts")):
        titles = [t for mod, _, t in TEST_TITLE.findall(f.read_text()) if mod not in ("skip", "fixme", "todo")]
        for num, sid in TAG.findall("\n".join(titles)):
            out.setdefault(f"S{num}-{sid}", [])
            rel = str(f.relative_to(root))
            if rel not in out[f"S{num}-{sid}"]:
                out[f"S{num}-{sid}"].append(rel)
    return out


def finished_specs(root: Path) -> list[str]:
    return [s.name[:3] for s in sorted((root / "specs").glob("[0-9][0-9][0-9]-*.md")) if STRICT_STATUS.search(s.read_text())]


def pending(root: Path) -> set[str]:
    p = root / "qa" / "pending.txt"
    if not p.exists():
        return set()
    return {ln.split("#")[0].strip() for ln in p.read_text().splitlines() if ln.split("#")[0].strip()}


def report(root: Path, specs: list[str] | None) -> tuple[list[dict], list[str]]:
    sc, tags, pend = scenarios(root), qa_tags(root), pending(root)
    errors = [f"{t} is tagged in {', '.join(tags[t])} but no live scenario has that id" for t in tags if t not in sc]
    errors += [f"qa/pending.txt names {p}, which has no QA test" for p in sorted(pend) if p not in tags]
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
    a = ap.parse_args()
    rows, errors = report(Path(a.root), a.spec)
    if not a.spec:  # finished specs are always strict, whatever the caller asked
        done = finished_specs(Path(a.root))
        errors += [f"{r['id']} is {r['state']} but spec {r['id'][1:4]} is marked finished: it needs a live QA test"
                   for r in rows if r["id"][1:4] in done and r["state"] != "live"]
    live = sum(r["state"] == "live" for r in rows)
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
    if errors or (a.strict and (missing or pend)):
        sys.exit(1)


if __name__ == "__main__":
    main()

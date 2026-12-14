#!/usr/bin/env python3
"""Turn a spec's task table into lane issues, instead of the model writing them by hand.

Usage: python scripts/open_lanes.py <path/to/specs/NNN-name.md> --repo owner/name [--create]

Without --create it prints the issues it would open. With --create it opens the missing ones
(an issue titled 'Lane: spec NNN Tx ...' that already exists is skipped) with labels `lane` and
`risk:<level>`. The last task of the table owns the PRODUCT.md update.
Table columns, as in templates/spec-template.md: Task | Covers | ADRs | Primitives | Depends on | Risk.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

from brief import scenario_ids_full
from next_step import gh_list


def parse_tasks(markdown: str) -> list[dict]:
    rows, in_table = [], False
    for line in markdown.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("| Task"):
            in_table = True
            continue
        if not in_table:
            continue
        if not line.startswith("|"):
            if rows:
                break
            continue
        if set(line.replace("|", "").strip()) <= {"-", ":", " "}:
            continue
        task, covers, adrs, prims, deps, risk = (cells + [""] * 6)[:6]
        m = re.match(r"(T\w+)\s+(.*)", task)
        if not m:
            continue
        rows.append({"id": m.group(1), "name": m.group(2).replace("`", ""), "covers": covers, "adrs": adrs,
                     "primitives": prims, "deps": re.findall(r"T\w+", deps), "risk": risk.lower().strip()})
    return rows


def issue_body(spec: str, task: dict, last: bool, dep_issues: dict[str, int]) -> str:
    decisions = ", ".join(re.findall(r"§[\d.\-–§]+\d", task["covers"])) or "-"
    # Keep ranges and letter suffixes (A16-A20, A10b): \bA\d+\b dropped A17-A19 and A10b (T2b, 2026-12-14).
    scenarios = ", ".join(scenario_ids_full(task["covers"])) or "-"
    deps = ", ".join(f"#{dep_issues[d]}" if d in dep_issues else d for d in task["deps"]) or "-"
    return "\n".join([
        f"- Spec: {spec}, task {task['id']}",
        f"- Decisions: {decisions}",
        f"- Acceptance scenarios: {scenarios}",
        f"- ADRs to read: {task['adrs'] or '-'}",
        f"- Primitives involved: {task['primitives'] or '-'}",
        f"- Depends on: {deps}",
        f"- Expected risk: {task['risk']}",
        f"- Updates PRODUCT.md: {'yes (last lane of the spec)' if last else 'no'}",
        "",
        "## Notes from the orchestrator",
        "",
    ])


def main() -> None:
    args = sys.argv[1:]
    create = "--create" in args
    args = [a for a in args if a != "--create"]
    if "--repo" not in args or len(args) != 3:
        print(__doc__)
        sys.exit(2)
    i = args.index("--repo")
    repo, path = args[i + 1], [a for j, a in enumerate(args) if j not in (i, i + 1)][0]
    spec = re.match(r"(\d{3})", Path(path).name).group(1)
    tasks = parse_tasks(Path(path).read_text())
    existing = {}
    for issue in gh_list(f"repos/{repo}/issues?state=all&labels=lane"):
        m = re.match(rf"Lane: spec {spec} (T\w+)\b", issue["title"])
        if m:
            existing[m.group(1)] = issue["number"]
    for n, task in enumerate(tasks):
        title = f"Lane: spec {spec} {task['id']} {task['name']}"
        body = issue_body(spec, task, n == len(tasks) - 1, existing)
        if task["id"] in existing:
            print(f"exists #{existing[task['id']]}: {title}")
            continue
        if not create:
            print(f"--- would open: {title}  [lane, risk:{task['risk']}]\n{body}")
            continue
        payload = json.dumps({"title": title, "body": body, "labels": ["lane", f"risk:{task['risk']}"]})
        out = subprocess.run(["gh", "api", "-X", "POST", f"repos/{repo}/issues", "--input", "-"],
                             input=payload, check=True, capture_output=True, text=True).stdout
        existing[task["id"]] = json.loads(out)["number"]
        print(f"opened #{existing[task['id']]}: {title}")


if __name__ == "__main__":
    main()

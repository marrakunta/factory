#!/usr/bin/env python3
"""Count what a lane cost, for the 'Стоимость' section of REPORT.md.

Usage: python scripts/lane_cost.py <pr> [<pr> ...] --repo owner/name

Per PR: threads (1 implementer + 1 per review round), review rounds, CHANGES rounds,
commits, CI runs on its branch. Then a total line. Uses only `gh api` (REST).
"""
import sys

from next_step import gh_api, gh_pr, verdicts


def cost(repo: str, number: str) -> dict:
    pr = gh_pr(number, repo)
    v = verdicts(pr)
    runs = gh_api(f"repos/{repo}/actions/runs?branch={pr['headRefName']}&event=pull_request&per_page=1")
    return {"pr": number, "title": pr["title"], "threads": 1 + len(v), "reviews": len(v),
            "changes": sum(1 for _, x in v if x == "CHANGES"), "commits": len(pr["commits"]),
            "ci": runs.get("total_count", 0)}


def line(c: dict) -> str:
    return (f"- #{c['pr']} {c['title'][:50]}: {c['threads']} threads, {c['reviews']} review rounds "
            f"({c['changes']} with changes), {c['commits']} commits, {c['ci']} CI runs")


def main() -> None:
    args = sys.argv[1:]
    if "--repo" not in args:
        print(__doc__)
        sys.exit(2)
    i = args.index("--repo")
    repo = args[i + 1]
    prs = [a for j, a in enumerate(args) if j not in (i, i + 1)]
    rows = [cost(repo, n) for n in prs]
    for r in rows:
        print(line(r))
    if len(rows) > 1:
        t = {k: sum(r[k] for r in rows) for k in ("threads", "reviews", "changes", "commits", "ci")}
        print(f"- Total {len(rows)} lanes: {t['threads']} threads, {t['reviews']} review rounds "
              f"({t['changes']} with changes), {t['commits']} commits, {t['ci']} CI runs")


if __name__ == "__main__":
    main()

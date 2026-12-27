#!/usr/bin/env python3
"""Print the factory's tails and the week's numbers, from GitHub only.

Usage: python scripts/pulse.py [--days 7] [--stale-hours 24] [owner/repo ...]
       (no repos: every product in projects.yaml plus this repo)

Tails: open PRs older than --stale-hours (drafts included, marked) and open `friction` issues.
Drift (every product, paused ones too): `DRIFT` lines where REPORT.md contradicts GitHub (scripts/proof.py),
and `REMARK` lines for owner remarks without a working check (scripts/remarks_check.py).
Numbers, per repo, for PRs merged in the last --days: how many, median hours from open to merge,
and review rounds per PR (comments or reviews carrying "Verdict:").

What it cannot see (count by hand until the platform exposes it): decision cards, the owner's
messages outside gates, tokens. docs/process/pulse.md says where those go.
"""
import re
import subprocess
import sys
import time
import calendar
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parent))
from next_step import gh_list  # noqa: E402
import proof  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SELF_REPO = "marrakunta/factory"


def _repos(text: str, skip: str) -> list[str]:
    """Repos of the projects.yaml rows whose status does not match `skip`; no YAML parser needed."""
    rows = re.split(r"^(?=- name:)", text, flags=re.M)
    kept = "".join(r for r in rows if not re.search(rf"^\s*status:\s*(?:{skip})\b", r, flags=re.M))
    return re.findall(r"^\s*repo:\s*([\w.-]+/[\w.-]+)\s*$", kept, flags=re.M)


def all_repos_from_yaml(text: str) -> list[str]:
    """Every product repo this project looks after, paused or not: a paused product's REPORT must still be true.

    A product with `status: moved` is run from its own claude.ai project, which checks it there.
    """
    return _repos(text, "moved")


def truth(repo: str) -> list[str]:
    """DRIFT and REMARK lines for one repo; empty when its REPORT and remarks hold."""
    import remarks_check  # noqa: E402
    return proof.report_check(repo) + remarks_check.remote(repo)


def repos_from_yaml(text: str) -> list[str]:
    """Product repos whose open PRs count as tails.

    Rows with `status: paused` are skipped (their open PRs wait by design), rows with `status: moved` too.
    """
    return _repos(text, "paused|moved")


def ts(iso: str) -> float:
    return calendar.timegm(time.strptime(iso, "%Y-%m-%dT%H:%M:%SZ"))


def stale(prs: list[dict], now: float, hours: float) -> list[dict]:
    """Open PRs older than `hours`, oldest first."""
    old = [p for p in prs if now - ts(p["created_at"]) > hours * 3600]
    return sorted(old, key=lambda p: p["created_at"])


def merged_since(prs: list[dict], now: float, days: float) -> list[dict]:
    return [p for p in prs if p.get("merged_at") and now - ts(p["merged_at"]) <= days * 86400]


def hours_to_merge(prs: list[dict]) -> float | None:
    spans = [(ts(p["merged_at"]) - ts(p["created_at"])) / 3600 for p in prs]
    return round(median(spans), 1) if spans else None


def rounds(bodies: list[str]) -> int:
    """Review rounds of one PR: texts that carry a verdict."""
    return sum(1 for b in bodies if re.search(r"Verdict:\s*\**\s*(APPROVE|CHANGES)", b or ""))


def report(repo: str, now: float, days: float, stale_hours: float) -> list[str]:
    lines = [f"== {repo}"]
    open_prs = gh_list(f"repos/{repo}/pulls?state=open")
    for p in stale(open_prs, now, stale_hours):
        age = int((now - ts(p["created_at"])) / 3600)
        draft = " draft" if p.get("draft") else ""
        lines.append(f"TAIL  #{p['number']}{draft} open {age} h: {p['title'][:70]}")
    friction = [i for i in gh_list(f"repos/{repo}/issues?state=open&labels=friction") if "pull_request" not in i]
    if friction:
        lines.append(f"TAIL  {len(friction)} open friction issues")
    merged = merged_since(gh_list(f"repos/{repo}/pulls?state=closed&sort=updated&direction=desc"), now, days)
    if merged:
        per_pr = []
        for p in merged:
            texts = [r.get("body") for r in gh_list(f"repos/{repo}/pulls/{p['number']}/reviews")]
            texts += [c.get("body") for c in gh_list(f"repos/{repo}/issues/{p['number']}/comments")]
            per_pr.append(rounds(texts))
        lines.append(f"WEEK  merged {len(merged)}, median {hours_to_merge(merged)} h open to merge, "
                     f"review rounds: mean {round(sum(per_pr) / len(per_pr), 1)}, max {max(per_pr)}")
    else:
        lines.append("WEEK  nothing merged")
    return lines


def main() -> None:
    args = sys.argv[1:]
    days, stale_hours, repos = 7.0, 24.0, []
    while args:
        a = args.pop(0)
        if a == "--days":
            days = float(args.pop(0))
        elif a == "--stale-hours":
            stale_hours = float(args.pop(0))
        else:
            repos.append(a)
    named = bool(repos)
    yaml = (ROOT / "projects.yaml").read_text()
    if not repos:
        repos = repos_from_yaml(yaml) + [SELF_REPO]
    paused = [] if named else [r for r in all_repos_from_yaml(yaml) if r not in repos]
    now = time.time()
    for repo in repos + paused:
        try:
            lines = report(repo, now, days, stale_hours) if repo not in paused else [f"== {repo} (paused)"]
            print("\n".join(lines + truth(repo)))
        except subprocess.CalledProcessError as e:
            # A repo this session cannot read (e.g. a paused product outside its scope) must not
            # hide the repos after it. The first stderr line tells a scope limit from a real failure.
            reason = ((e.stderr or "").strip().splitlines() or ["no stderr"])[0]
            print(f"== {repo}\nSKIP  not readable from this session: {reason}")


if __name__ == "__main__":
    main()

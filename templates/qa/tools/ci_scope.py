#!/usr/bin/env python3
"""Decide whether a CI run needs the heavy suites (build, e2e, QA acceptance), so nothing runs for nothing.

Two cases skip the heavy suites; every other case runs them (fail safe: any error means "run"):
  docs   a pull request that changes only documentation (*.md, docs/, images under docs/). Specs are
         markdown too: their checks (qa-trace) are cheap and always run.
  same   a push to main whose tree is byte-identical to the head of the pull request it came from,
         when that head already passed the same check. A squash merge of an up-to-date branch
         produces exactly that tree, so the main run would repeat a green result.
The job still runs and reports success, so required checks never go missing.

Owned by QA (qa-guard): a lane PR cannot change what counts as "docs only".

Usage (in a workflow step, with GH_TOKEN set for the push case):
  python3 qa/tools/ci_scope.py --event pull_request --base origin/main
  python3 qa/tools/ci_scope.py --event push --check qa-acceptance --repo owner/name
Prints the decision and appends `heavy=true|false` to $GITHUB_OUTPUT when it is set.
"""
import argparse
import json
import os
import subprocess
import sys

# Markdown counts as docs only at the repo root or under these folders: a .md elsewhere may be
# read by the product at runtime (a prompt, a copy template) and must get a full run.
DOC_DIRS = ("docs/", "specs/", ".github/ISSUE_TEMPLATE/")
DOC_FILES = {"LICENSE", ".github/pull_request_template.md"}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()


def gh(path: str) -> object:
    out = subprocess.run(["gh", "api", "-H", "Accept: application/vnd.github+json", path],
                         check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def is_docs(path: str) -> bool:
    if path in DOC_FILES or path.startswith(DOC_DIRS):
        return True
    return "/" not in path and path.endswith(".md")


def docs_only(files: list[str]) -> bool:
    return bool(files) and all(is_docs(f) for f in files)


def pr_decision(base: str) -> tuple[bool, str]:
    files = git("diff", "--name-only", f"{base}...HEAD").splitlines()
    if docs_only(files):
        return False, f"docs-only change ({len(files)} files): heavy suites skipped"
    return True, f"{len(files)} changed files, {sum(not is_docs(f) for f in files)} not docs: full run"


def latest_conclusion(runs: list[dict], name: str) -> str | None:
    """Conclusion of the newest run of one check (re-runs leave older results on the commit)."""
    mine = [r for r in runs if r.get("name") == name]
    if not mine:
        return None
    return max(mine, key=lambda r: r.get("id") or 0).get("conclusion")  # ids only grow


def push_decision(repo: str, check: str) -> tuple[bool, str]:
    head = git("rev-parse", "HEAD")
    pulls = gh(f"repos/{repo}/commits/{head}/pulls")
    merged = [p for p in pulls if p.get("merged_at")]
    if not merged:
        return True, "push not from a merged pull request: full run"
    pr = merged[0]
    pr_head = pr["head"]["sha"]
    subprocess.run(["git", "fetch", "--quiet", "--depth=1", "origin", f"pull/{pr['number']}/head"],
                   check=True, capture_output=True)
    if git("rev-parse", "HEAD^{tree}") != git("rev-parse", f"{pr_head}^{{tree}}"):
        return True, f"main differs from the tested head of PR #{pr['number']}: full run"
    runs = gh(f"repos/{repo}/commits/{pr_head}/check-runs?per_page=100").get("check_runs", [])
    if latest_conclusion(runs, check) != "success":
        return True, f"{check} did not pass on the head of PR #{pr['number']}: full run"
    return False, f"same tree as PR #{pr['number']} head, where {check} passed: heavy suites skipped"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--event", required=True)
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--check", default="")
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    a = ap.parse_args()
    try:
        if a.event == "pull_request":
            heavy, why = pr_decision(a.base)
        elif a.event == "push" and a.check and a.repo:
            heavy, why = push_decision(a.repo, a.check)
        else:
            heavy, why = True, f"event {a.event}: full run"
    except Exception as e:  # noqa: BLE001  fail safe: never skip because the check itself broke
        heavy, why = True, f"scope check failed ({type(e).__name__}: {e}): full run"
    print(f"ci-scope: {why}")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as f:
            f.write(f"heavy={'true' if heavy else 'false'}\n")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as f:
            f.write(f"ci-scope: {why}\n")
    sys.exit(0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Print the single next action for a PR. The orchestrator runs this on every tick
and does exactly what it says, instead of remembering the process.

Usage: python scripts/next_step.py <pr-number> [--repo owner/name]

Output starts with one keyword:
  ACTION       do this now, then run the script again
  WAIT         nothing to do yet; run again in a few minutes
  NEEDS_YURI   stop this lane and add the item to "Needs you" in REPORT.md
  DONE         the PR is finished

Needs the GitHub CLI (`gh`) logged in; uses only `gh api` (REST). Review verdicts are read from PR comments
that contain "Verdict: APPROVE" or "Verdict: CHANGES" (see the review skill).
Gate G3 approval: Yuri says yes in chat; the orchestrator then posts a PR comment
starting with "G3 approved by Yuri in chat" that links to his answer.
"""
import json
import subprocess
import sys
import time

MAX_REVIEW_ROUNDS = 4


def gh_api(path: str) -> object:
    """GET a GitHub REST path with the gh CLI. REST only: some sessions refuse GraphQL."""
    out = subprocess.run(
        ["gh", "api", "-H", "Accept: application/vnd.github+json", path],
        check=True, capture_output=True, text=True,
    ).stdout
    return json.loads(out)


def gh_list(path: str) -> list:
    """GET every page of a REST list endpoint (100 per page)."""
    items, page = [], 1
    sep = "&" if "?" in path else "?"
    while True:
        batch = gh_api(f"{path}{sep}per_page=100&page={page}")
        if isinstance(batch, dict):  # check-runs wraps its list
            batch = batch.get("check_runs", [])
        items += batch
        if len(batch) < 100:
            return items
        page += 1


def gh_pr(number: str, repo: str | None = None) -> dict:
    """Fetch a PR over REST and return it in the shape decide() expects."""
    base = f"repos/{repo}" if repo else "repos/{owner}/{repo}"  # gh fills these from the git remote
    pr = gh_api(f"{base}/pulls/{number}")
    if pr.get("mergeable") is None and pr.get("state") == "open":
        time.sleep(3)  # GitHub computes mergeability lazily
        pr = gh_api(f"{base}/pulls/{number}")
    sha = pr["head"]["sha"]

    checks = []
    for run in gh_list(f"{base}/commits/{sha}/check-runs"):
        checks.append({"name": run.get("name"), "status": run.get("status"),
                       "conclusion": run.get("conclusion")})
    for st in gh_api(f"{base}/commits/{sha}/status?per_page=100").get("statuses", []):
        checks.append({"context": st.get("context"), "state": st.get("state")})

    commits = [{"committedDate": c["commit"]["committer"]["date"]}
               for c in gh_list(f"{base}/pulls/{number}/commits")]
    comments = [{"body": c.get("body"), "createdAt": c.get("created_at")}
                for c in gh_list(f"{base}/issues/{number}/comments")]
    reviews = [{"body": r.get("body"), "submittedAt": r.get("submitted_at")}
               for r in gh_list(f"{base}/pulls/{number}/reviews")]

    if pr.get("merged_at"):
        state = "MERGED"
    else:
        state = "CLOSED" if pr.get("state") == "closed" else "OPEN"
    return {
        "number": pr["number"],
        "state": state,
        "isDraft": pr.get("draft", False),
        "mergeable": "CONFLICTING" if pr.get("mergeable_state") == "dirty" else "MERGEABLE",
        "labels": [{"name": label["name"]} for label in pr.get("labels", [])],
        "statusCheckRollup": checks,
        "comments": comments,
        "reviews": reviews,
        "commits": commits,
        "headRefName": pr["head"]["ref"],
        "repo": base.removeprefix("repos/"),
    }


def risk_of(pr: dict) -> str | None:
    for label in pr.get("labels", []):
        name = label.get("name", "")
        if name.startswith("risk:"):
            return name.split(":", 1)[1]
    return None


def checks_state(pr: dict) -> tuple[str, list[str]]:
    """Return ('none'|'pending'|'failed'|'passed', failing check names)."""
    checks = pr.get("statusCheckRollup") or []
    if not checks:
        return "none", []
    failing, pending = [], False
    for c in checks:
        name = c.get("name") or c.get("context") or "check"
        status = (c.get("status") or "").upper()
        conclusion = (c.get("conclusion") or c.get("state") or "").upper()
        if status in {"QUEUED", "IN_PROGRESS", "PENDING", "WAITING", "REQUESTED"} or conclusion in {"PENDING", "EXPECTED"}:
            pending = True
        elif conclusion in {"FAILURE", "ERROR", "CANCELLED", "TIMED_OUT", "ACTION_REQUIRED", "STARTUP_FAILURE"}:
            failing.append(name)
    if failing:
        return "failed", failing
    if pending:
        return "pending", []
    return "passed", []


def last_commit_time(pr: dict) -> str:
    commits = pr.get("commits") or []
    if not commits:
        return ""
    c = commits[-1]
    return c.get("committedDate") or c.get("authoredDate") or ""


def verdicts(pr: dict) -> list[tuple[str, str]]:
    """All (timestamp, verdict) pairs from comments and reviews, oldest first."""
    found = []
    for item in (pr.get("comments") or []) + (pr.get("reviews") or []):
        body = item.get("body") or ""
        ts = item.get("createdAt") or item.get("submittedAt") or ""
        if "Verdict: APPROVE" in body:
            found.append((ts, "APPROVE"))
        elif "Verdict: CHANGES" in body:
            found.append((ts, "CHANGES"))
    return sorted(found)


def yuri_said_merge(pr: dict, after: str) -> bool:
    for c in pr.get("comments") or []:
        body = (c.get("body") or "").strip()
        if body.startswith("G3 approved by Yuri in chat") and (c.get("createdAt") or "") > after:
            return True
    return False


def decide(pr: dict) -> str:
    n = pr["number"]
    state = pr.get("state")
    if state == "MERGED":
        return (f"DONE: PR #{n} merged. Confirm main is green, "
                "close the lane issue, check the implementer filed friction notes, update REPORT.md.")
    if state == "CLOSED":
        return f"DONE: PR #{n} closed without merge. Record why in REPORT.md."

    risk = risk_of(pr)
    if risk not in {"low", "medium", "high"}:
        return f"ACTION: add exactly one label risk:low, risk:medium or risk:high to PR #{n}, matching the PR template."

    if pr.get("isDraft"):
        return f"ACTION: gh api -X POST repos/{pr['repo']}/pulls/{n}/ccr/ready_for_review"

    if pr.get("mergeable") == "CONFLICTING":
        return f"ACTION: send to the thread that opened the PR (the lane's implementer thread for a lane): rebase PR #{n} on main and resolve conflicts."

    ci, failing = checks_state(pr)
    if ci == "none":
        return f"WAIT: no CI checks reported on PR #{n} yet. If this persists, check the workflow exists and runs on pull_request."
    if ci == "pending":
        return f"WAIT: CI running on PR #{n}. Run again in 2-5 minutes."
    if ci == "failed":
        return f"ACTION: send to the thread that opened the PR (the lane's implementer thread for a lane): fix failing checks on PR #{n}: {', '.join(failing)}."

    head_time = last_commit_time(pr)
    all_verdicts = verdicts(pr)
    rounds = sum(1 for _, v in all_verdicts if v == "CHANGES")
    if rounds >= MAX_REVIEW_ROUNDS:
        return f"NEEDS_YURI: PR #{n} failed review {rounds} times. Summarise the disagreement in REPORT.md."

    current = [v for ts, v in all_verdicts if ts > head_time]
    if not current:
        return f"ACTION: start a fresh reviewer thread for PR #{n} (review skill). No verdict on the latest commit yet."
    if current[-1] == "CHANGES":
        return (f"ACTION: send to the thread that opened the PR (the lane's implementer thread for a lane): fix the P1 findings (and cheap P2) "
                f"from the latest review on PR #{n}. Turn P3 into friction issues.")

    approved_at = [ts for ts, v in all_verdicts if ts > head_time and v == "APPROVE"][-1]
    if risk == "high" and not yuri_said_merge(pr, approved_at):
        return (f"NEEDS_YURI: gate G3. PR #{n} is risk:high and approved by review. "
                "Ask Yuri with a decision card in chat. Only after his own yes, comment "
                "'G3 approved by Yuri in chat: <link>' on the PR and run this again.")

    return (f"ACTION: gh api -X PUT repos/{pr['repo']}/pulls/{n}/merge -f merge_method=squash "
            f"&& gh api -X DELETE repos/{pr['repo']}/git/refs/heads/{pr['headRefName']}")


def main() -> None:
    args = sys.argv[1:]
    repo = None
    if "--repo" in args:
        i = args.index("--repo")
        if i + 1 >= len(args):
            print(__doc__)
            sys.exit(2)
        repo = args[i + 1]
        del args[i:i + 2]
    if len(args) != 1:
        print(__doc__)
        sys.exit(2)
    print(decide(gh_pr(args[0], repo)))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Proof instead of "done" (ADR 0022 D1): print the detail that cannot exist without the work.

Usage: python scripts/proof.py pr <owner/repo#N>
         PROOF  merged as <sha> on <date>; stand: <deploy context> <state> for that commit
         NO PROOF  closed without merge / still open / deploy failed or not live yet
       python scripts/proof.py report <owner/repo> [--file REPORT.md]
         checks every PR link in the product's REPORT.md (main, or a local file) against GitHub:
         a PR under "Done" must be merged, a PR under "In flight" or "Needs you" must be open.
         Prints one DRIFT line per mismatch and a STAND line with the version live on the stand.

Exit 1 when there is no proof or the report drifted. REST only (`gh api`).
A claim of "done" to the owner, in a card, a REPORT line or a chat message, quotes the PROOF line.
"""
import base64
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from next_step import gh_api  # noqa: E402

PR_LINK = re.compile(r"(?:https://github\.com/([\w.-]+/[\w.-]+)/pull/|(?<![\w/])#)(\d+)\b")
# REPORT.md sections (docs/process/report.md) and the PR state each one claims.
CLAIMS = {"done": "merged", "in flight": "open", "needs you": "open"}


def deploy_status(statuses: list[dict]) -> dict | None:
    """The stand's deploy status among a commit's statuses: only Railway's (its target_url is railway.com).
    A context name like `ci - lint` is not a stand, so names alone never count."""
    for st in statuses:
        if re.match(r"https://(?:[\w-]+\.)?railway\.(?:com|app)/", st.get("target_url") or ""):
            return st
    return None


def pr_proof(pr: dict, statuses: list[dict] | None) -> tuple[bool, str]:
    """(proven, line) for one PR. `statuses` are the merge commit's statuses (None: not fetched)."""
    n = pr["number"]
    if not pr.get("merged_at"):
        state = "closed without merge" if pr.get("state") == "closed" else "still open"
        return False, f"NO PROOF  #{n} {state}: it is not done"
    sha = (pr.get("merge_commit_sha") or "")[:7]
    line = f"#{n} merged as {sha} on {pr['merged_at'][:16].replace('T', ' ')} UTC"
    st = deploy_status(statuses or [])
    if st is None:
        return True, f"PROOF  {line}; no stand deploy status on that commit (no stand, or a later commit carries it)"
    if st.get("state") == "success":
        return True, f"PROOF  {line}; stand: {st.get('context')} success for {sha}"
    if st.get("state") in ("failure", "error"):
        return False, f"NO PROOF  {line}, but stand: {st.get('context')} {st.get('state')}: deploy FAILED, the stand kept the old version"
    return False, f"NO PROOF  {line}, but stand: {st.get('context')} {st.get('state')}: not live yet"


def sections(text: str) -> dict[str, str]:
    """REPORT.md `## ` sections keyed by the claim they make (done / in flight / needs you)."""
    out: dict[str, str] = {}
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        title, _, body = block.partition("\n")
        t = title.strip().lower()
        for key in CLAIMS:
            if t.startswith(key):
                out[key] = out.get(key, "") + body
    return out


def links(body: str, repo: str) -> list[tuple[str, int, bool]]:
    """References in a section: full PR links (any repo) and bare #N (this repo), each once,
    with whether it is the line's subject (its first link; issue links count as links too)."""
    seen: list[tuple[str, int, bool]] = []
    for line in body.splitlines():
        first = re.search(r"https://github\.com/[\w.-]+/[\w.-]+/(?:pull|issues)/\d+|(?<![\w/])#\d+", line)
        for m in PR_LINK.finditer(line):
            ref = (m.group(1) or repo, int(m.group(2)))
            if ref not in [(r, n) for r, n, _ in seen]:
                seen.append((*ref, bool(first) and m.start() == first.start()))
    return seen


def drift(text: str, repo: str, state_of) -> list[str]:
    """DRIFT lines: REPORT claims that GitHub contradicts. `state_of(repo, n)` returns
    'merged', 'open', 'closed' or None (not a PR, e.g. an issue)."""
    out = []
    for key, body in sections(text).items():
        want = CLAIMS[key]
        for ref_repo, n, subject in links(body, repo):
            have = state_of(ref_repo, n)
            if have is None or have == want:
                continue
            if have != "closed" and not subject:
                continue  # cited in passing ("spec 007 (#45) targeted ..."); only the line's subject is claimed
            where = "" if ref_repo == repo else f"{ref_repo}"
            out.append(f"DRIFT  REPORT \"{key}\" lists {where}#{n}, but it is {have}"
                       + (" without merge" if have == "closed" else ""))
    return out


def gh_state(repo: str, n: int) -> str | None:
    try:
        pr = gh_api(f"repos/{repo}/pulls/{n}")
    except subprocess.CalledProcessError:
        return None  # an issue number, or a repo this session cannot read
    if pr.get("merged_at"):
        return "merged"
    return "open" if pr.get("state") == "open" else "closed"


def stand_line(repo: str) -> str:
    sha = gh_api(f"repos/{repo}/commits/main")["sha"]
    st = deploy_status(gh_api(f"repos/{repo}/commits/{sha}/status?per_page=100").get("statuses", []))
    if st is None:
        return f"STAND  main {sha[:7]}: no deploy status (no stand, or deploys off)"
    return f"STAND  main {sha[:7]}: {st.get('context')} {st.get('state')}"


def report_text(repo: str) -> str | None:
    try:
        data = gh_api(f"repos/{repo}/contents/REPORT.md")
    except subprocess.CalledProcessError:
        return None
    return base64.b64decode(data["content"]).decode()


def report_check(repo: str, text: str | None = None) -> list[str]:
    text = report_text(repo) if text is None else text
    if text is None:
        return []
    return drift(text, repo, gh_state)


def main() -> None:
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "pr" and re.fullmatch(r"[\w.-]+/[\w.-]+#\d+", args[1]):
        repo, n = args[1].split("#")
        pr = gh_api(f"repos/{repo}/pulls/{n}")
        statuses = None
        if pr.get("merged_at") and pr.get("merge_commit_sha"):
            statuses = gh_api(f"repos/{repo}/commits/{pr['merge_commit_sha']}/status?per_page=100").get("statuses", [])
        ok, line = pr_proof(pr, statuses)
        print(line)
        sys.exit(0 if ok else 1)
    if len(args) in (2, 4) and args[0] == "report" and re.fullmatch(r"[\w.-]+/[\w.-]+", args[1]):
        text = Path(args[3]).read_text() if len(args) == 4 and args[2] == "--file" else None
        lines = report_check(args[1], text)
        print("\n".join(lines) or "OK  REPORT.md matches GitHub")
        print(stand_line(args[1]))
        sys.exit(1 if lines else 0)
    print(__doc__)
    sys.exit(2)


if __name__ == "__main__":
    main()

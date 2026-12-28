#!/usr/bin/env python3
"""Print the single next action for a PR. The orchestrator runs this on every tick
and does exactly what it says, instead of remembering the process.

Usage: python scripts/next_step.py <pr-number> [--repo owner/name] [--wait [seconds]]
       python scripts/next_step.py card <owner/repo#N> [<owner/repo#N> ...] [--gate G3|G4|merge]
         prints the decision card for the owner that names every PR to merge (docs/process/gates.md)
       python scripts/next_step.py ready <owner/repo> [<owner/repo> ...]
         one card for EVERY open PR that is ready to merge in these repos (ADR 0008 D2: one card per batch)

--wait keeps polling inside the script while the answer is WAIT (CI running), up to
540 seconds by default, so the model spends one call instead of one tick per poll.

Output starts with one keyword:
  ACTION       do this now, then run the script again
  WAIT         nothing to do yet; run again in a few minutes
  NEEDS_OWNER  stop this lane and add the item to "Needs you" in REPORT.md
  DONE         the PR is finished

Needs the GitHub CLI (`gh`) logged in; uses only `gh api` (REST).
Evidence counts only for the commit it names (ADR 0027):
  verdict   a line "Verdict: APPROVE" or "Verdict: CHANGES" plus "Reviewed at <sha>" (skills/review.md)
  checks    GitHub's results on the head, or, where GitHub ran nothing, a "Local CI at <sha>" comment
            in the form this script prints (docs/process/access.md)
Gate G3 approval: the owner says yes in chat; the orchestrator then posts a PR comment
starting with "G3 approved by the owner in chat for <sha on the card>" that links to their answer.
"""
import json
import re
import subprocess
import sys
import calendar
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.append(str(Path(__file__).resolve().parent.parent / "templates" / "qa" / "tools"))
import ci_scope  # noqa: E402  (factory's own copy: what counts as "docs only")
import door_check  # noqa: E402
import risk_tier  # noqa: E402

MAX_REVIEW_ROUNDS = 2  # round 2 is the last: delta plus the P1s still open (ADR 0008 D3, was 3 in ADR 0006 D2)
TAKEOVER_LABEL = "fable"  # ADR 0016 D3: a lane that failed twice on Opus is finished by a Fable thread
END_OF_SPEC_LABEL = "review:end-of-spec"  # ADR 0006 D5: experiment, one spec at a time
LIGHT_REVIEW_MAX_LINES = 400  # risk:low PRs at or under this many changed lines get a light review
WAIT_POLL_SECONDS = 30
QA_PATHS = ("qa/", ".github/workflows/qa")  # docs/process/qa.md: QA-owned files get a full Opus review
QA_MAKE = re.compile(r"^[+-](?:.*(?:\bQA_|qa\.mk)|\s*qa[\w-]*\s*:)", re.M)
SIM_PATHS = ("sim/",)  # ADR 0021 D2: QA's qa/sim/ scenarios run on this harness, so editing it weakens them
LANE_FORM_HEADINGS = ["## Intent", "## Done contract", "## Spec coverage", "## Risk and door", "## Verification"]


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


def touches_qa(files: list[dict]) -> bool:
    """A PR that changes QA tests or tools, or what they judge against: a lane that edits specs/ can park
    QA tests (ADR 0007 D6), and one that edits the simulation harness changes what qa/sim/ proves
    (ADR 0021 D2), so both get the full Opus review too. Deleting lines from qa/pending.txt
    (every lane does) does not count."""
    for f in files:
        name = f["filename"]
        if name == "qa/pending.txt" and not f.get("additions"):
            continue
        if name in ("qa/remarks.md", "qa/review-items.md"):
            continue  # ADR 0024: the owner's remark list rides with its check; the check itself still counts
        if name.startswith(QA_PATHS + SIM_PATHS) or name.startswith("specs/"):
            return True
        if name.endswith("Makefile") and QA_MAKE.search(f.get("patch") or ""):
            return True  # ADR 0021 D4: QA_PW/QA_VITEST/QA_PREPARE or the qa.mk include decide what `make qa` runs
    return False


def qa_coverage(base: str, sha: str, text: str) -> list[str]:
    """Scenarios of the specs a last-lane PR names that lack a live QA test at its head (docs/process/qa.md).

    The last lane updates PRODUCT.md and sets the spec to pending acceptance; G4 needs 100% live QA
    coverage. Runs here, in factory, so nothing the implementer edits can switch it off.
    """
    import base64
    import tempfile
    tools = Path(__file__).resolve().parent.parent / "templates" / "qa" / "tools"
    sys.path.insert(0, str(tools))
    import trace as qa_trace  # noqa: E402  (factory's own copy of the product's tool)
    specs = sorted(set(re.findall(r"\b[Ss]pec:?\s*(\d{3})\b", text)))
    root = Path(tempfile.mkdtemp())

    def fetch(path: str) -> None:
        try:
            item = gh_api(f"{base}/contents/{path}?ref={sha}")
        except subprocess.CalledProcessError:
            return
        for entry in item if isinstance(item, list) else [item]:
            if entry["type"] == "dir":
                fetch(entry["path"])
            elif entry["type"] == "file":
                data = gh_api(f"{base}/contents/{entry['path']}?ref={sha}")
                (root / entry["path"]).parent.mkdir(parents=True, exist_ok=True)
                (root / entry["path"]).write_bytes(base64.b64decode(data["content"]))

    for path in ("specs", "qa/acceptance", "qa/pending.txt", "qa/known-bugs.txt"):
        fetch(path)
    rows, errors = qa_trace.report(root, specs) if specs else ([], [])
    # Parked tests block every G4, whichever specs this PR names (ADR 0007 D6).
    return ([f"{r['id']} {r['state']}" for r in rows if r["state"] != "live"] + errors
            + [f"{t} parked (a lane parked it after a spec change; QA rewrites or removes its test)" for t in qa_trace.parked(root)]
            + [f"bug #{b} open (qa/known-bugs.txt): fix it, or record it as a known P3 in the G4 digest and delete nothing"
               for b in qa_trace.known_bugs(root)]
            + full_mutation_missing(base))


def full_mutation_missing(base: str) -> list[str]:
    """ADR 0007 D2: whole-file mutation runs once before G4 (report only). No completed run of
    qa-mutation-full on main in the last 48 h is a G4 blocker that one dispatch clears."""
    try:
        runs = gh_api(f"{base}/actions/workflows/qa-mutation-full.yml/runs?branch=main&status=success&per_page=1")
    except subprocess.CalledProcessError as e:
        if "404" in (e.stderr or "") or "Not Found" in (e.stderr or ""):
            return []  # the product has no qa-mutation-full yet
        return [f"qa-mutation-full: could not read its runs ({(e.stderr or '').strip()[:120]}); check by hand"]  # fail closed
    latest = (runs.get("workflow_runs") or [{}])[0].get("updated_at", "")
    if latest and time.time() - calendar.timegm(time.strptime(latest, "%Y-%m-%dT%H:%M:%SZ")) < 48 * 3600:
        return []
    return [f"qa-mutation-full has no run on main in 48 h: gh api -X POST {base}/actions/workflows/qa-mutation-full.yml/dispatches "
            "-f ref=main, then put its score in the G4 digest (Actions off: run `python3 qa/tools/mutate_changed.py --all --report-only` "
            f"and add the line '- {FULL_MUTATION}: passed (<score>)' to the Local CI comment)"]


def has_qa(base: str, sha: str) -> bool:
    """The product's base branch already has the QA tooling, so its guard checks must report."""
    try:
        gh_api(f"{base}/contents/qa/pending.txt?ref={sha}")
        return True
    except subprocess.CalledProcessError as e:
        return "404" not in (e.stderr or "") and "Not Found" not in (e.stderr or "")  # fail closed: only a 404 means no qa/


def never_started(base: str, run: dict) -> bool:
    """A red check whose job GitHub refused to start (minutes or billing). It says nothing about the code,
    so it is not a result: not a failure, and never a pass (ADR 0027 D4)."""
    if run.get("conclusion") != "failure":
        return False
    try:
        notes = gh_api(f"{base}/check-runs/{run['id']}/annotations")
    except subprocess.CalledProcessError:
        return False  # fail closed: it stays a failure
    return any("The job was not started because" in (n.get("message") or "") for n in notes)


def actions_off(base: str) -> bool:
    """No workflow of the repo can start by itself, so waiting for checks is pointless."""
    try:
        return not any(w.get("state") == "active" for w in gh_api(f"{base}/actions/workflows?per_page=100")["workflows"])
    except subprocess.CalledProcessError:
        return False


TRUSTED = {"OWNER", "MEMBER", "COLLABORATOR"}  # factory is public: a stranger's comment is no evidence (ADR 0027 D6)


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
                       "conclusion": run.get("conclusion"), "id": run.get("id") or 0,
                       "startedAt": run.get("started_at") or "", "neverStarted": never_started(base, run)})
    for st in gh_api(f"{base}/commits/{sha}/status?per_page=100").get("statuses", []):
        checks.append({"context": st.get("context"), "state": st.get("state")})

    commits = [{"committedDate": c["commit"]["committer"]["date"], "sha": c["sha"]}
               for c in gh_list(f"{base}/pulls/{number}/commits")]
    comments = [{"body": c.get("body"), "createdAt": c.get("created_at")}
                for c in gh_list(f"{base}/issues/{number}/comments") if c.get("author_association") in TRUSTED]
    reviews = [{"body": r.get("body"), "submittedAt": r.get("submitted_at"), "commit": r.get("commit_id")}
               for r in gh_list(f"{base}/pulls/{number}/reviews") if r.get("author_association") in TRUSTED]

    files = gh_list(f"{base}/pulls/{number}/files")
    door_problems = []
    if (pr.get("title") or "").startswith("Spec ") and not pr.get("merged_at"):
        door_problems = spec_door_problems(base, number, sha)

    proof_line = ""
    if pr.get("merged_at"):
        state = "MERGED"
        import proof  # noqa: E402  (proof imports gh_api from here)
        merged_statuses = gh_api(f"{base}/commits/{pr.get('merge_commit_sha')}/status?per_page=100").get("statuses", [])
        proof_line = proof.pr_proof(pr, merged_statuses)[1]
    else:
        state = "CLOSED" if pr.get("state") == "closed" else "OPEN"
    return {
        "number": pr["number"],
        "state": state,
        "isDraft": pr.get("draft", False),
        "mergeable": "CONFLICTING" if pr.get("mergeable_state") == "dirty" else "MERGEABLE",
        "labels": [{"name": label["name"]} for label in pr.get("labels", [])],
        "statusCheckRollup": checks,
        "actionsOff": not checks and actions_off(base),
        "comments": comments,
        "reviews": reviews,
        "commits": commits,
        "headRefName": pr["head"]["ref"],
        "headSha": sha,
        "title": pr.get("title") or "",
        "body": pr.get("body") or "",
        "changedLines": (pr.get("additions") or 0) + (pr.get("deletions") or 0),
        "repo": base.removeprefix("repos/"),
        "doorProblems": door_problems,
        "proof": proof_line,
        "touchesQa": touches_qa(files),
        "files": [f["filename"] for f in files],
        "deletedDecisions": deleted_decisions(files),
        "lastLane": any(f["filename"] == "PRODUCT.md" for f in files),
        "requiredChecks": [main_check(base)] + list(QA_REQUIRED) if has_qa(base, pr["base"]["sha"]) else [main_check(base)],
        "qaCoverage": qa_coverage(base, sha, pr.get("title", "") + "\n" + (pr.get("body") or ""))
                      if any(f["filename"] == "PRODUCT.md" for f in files) and not pr.get("merged_at") else [],
    }


def spec_door_problems(base: str, number: str, sha: str) -> list[str]:
    """door_check on the spec files a spec PR adds or changes (only the decisions it touches)."""
    out = []
    for f in gh_list(f"{base}/pulls/{number}/files"):
        name = f.get("filename", "")
        if not re.fullmatch(r"specs/\d{3}-[\w-]+\.md", name) or f.get("status") == "removed":
            continue
        raw = subprocess.run(
            ["gh", "api", "-H", "Accept: application/vnd.github.raw", f"{base}/contents/{name}?ref={sha}"],
            check=True, capture_output=True, text=True,
        ).stdout
        only = None if f.get("status") == "added" else door_check.changed_decisions(f.get("patch") or "")
        out += [f"{name}: {p}" for p in door_check.problems(raw, only)]
    return out


def risk_of(pr: dict) -> str | None:
    for label in pr.get("labels", []):
        name = label.get("name", "")
        if name.startswith("risk:"):
            return name.split(":", 1)[1]
    return None


QA_REQUIRED = ("qa-guard", "qa-trace", "qa-acceptance")


def latest_checks(checks: list[dict]) -> list[dict]:
    """Only the newest run of each check-run name. A re-run (a label added, a workflow with
    cancel-in-progress off) leaves the older result on the same commit; it no longer counts.
    Commit statuses come from the combined-status endpoint, which is already newest-per-context."""
    newest: dict[str, dict] = {}
    rest = []
    for c in checks:
        name = c.get("name")
        if name is None:
            rest.append(c)
            continue
        # Check-run ids only grow; startedAt can be empty while a newer run is queued.
        if name not in newest or (c.get("id") or 0) >= (newest[name].get("id") or 0):
            newest[name] = c
    return list(newest.values()) + rest


def main_check(repo: str) -> str:
    """Name of the check that runs the repo's own suite (`make verify` in every product)."""
    return "process" if repo.endswith("/factory") else "verify"


MAIN_CHECK_JOBS = {"verify": {"verify", "core-linux"}}  # phrases names its `make verify` job core-linux
# Jobs that a pull request skips by their own `if:`. Any other skipped check did not do its work (ADR 0027 D3).
SKIPPED_ON_PURPOSE = {"core-macos", "app-ios"}  # phrases: macOS builds, dispatched by hand
DOCS_MAY_SKIP = {"verify", "qa-acceptance"}  # the heavy suites ci_scope.py leaves out for a docs-only PR
LOCAL_COMMANDS = {
    "verify": "make verify",
    "process": "python scripts/check_fleet.py && python -m unittest discover -s tests",
    "qa-guard": "python3 qa/tools/guard.py --base origin/main --labels <the PR's labels>",
    "qa-trace": "python3 qa/tools/trace.py",
    "qa-acceptance": "make qa",
}
FULL_MUTATION = "qa-mutation-full"
SHA = r"`?([0-9a-f]{7,40})\b"
LOCAL_CI = re.compile(r"\A[\s#*_]*Local CI\b[^\n]*?\bat " + SHA, re.IGNORECASE)
LOCAL_RESULT = re.compile(r"^\s*[-*]\s+`?([\w-]+)`?:\s*(passed|failed|skipped)\b", re.MULTILINE | re.IGNORECASE)


def same_commit(head: str, sha: str | None) -> bool:
    return bool(sha) and len(sha) >= 7 and head.startswith(sha)


def local_ci(pr: dict) -> dict[str, str]:
    """{check: passed|failed|skipped} from the "Local CI at <sha>" comments for exactly this head.
    A later comment corrects an earlier one check by check; inside one comment the worse result counts."""
    results: dict[str, str] = {}
    for c in sorted(pr.get("comments") or [], key=lambda c: c.get("createdAt") or ""):
        body = c.get("body") or ""
        m = LOCAL_CI.match(body)
        if not m or not same_commit(pr["headSha"], m.group(1).lower()):
            continue
        mine: dict[str, str] = {}
        for name, result in LOCAL_RESULT.findall(body):
            result = result.lower()
            if mine.get(name) != "failed" and not (mine.get(name) == "skipped" and result == "passed"):
                mine[name] = result
        results |= mine
    return results


def local_ci_form(pr: dict, names: list[str]) -> str:
    """The comment to post, with nothing filled in: as printed it proves nothing."""
    lines = [f"- {n}: <passed|failed|skipped> (`{LOCAL_COMMANDS.get(n, n)}`: <counts>)" for n in names]
    return "\n".join([f"Local CI at {pr['headSha']}", *lines])


def github_ran(pr: dict) -> bool:
    return any(c.get("name") and not c.get("neverStarted") for c in pr.get("statusCheckRollup") or [])


def local_may_prove(pr: dict, name: str) -> bool:
    """Where a Local CI line can stand in for GitHub's result (ADR 0027 D4): GitHub refused to start that check,
    or ran nothing at all on this head. The repo's own suite also when no GitHub check carries it (a product may
    have no workflow for it); the qa- checks not, because they judge the PR's author and GitHub was running."""
    runs = [c for c in latest_checks(pr.get("statusCheckRollup") or [])
            if c.get("name") in MAIN_CHECK_JOBS.get(name, {name})]
    if runs:
        return all(c.get("neverStarted") for c in runs)
    return not github_ran(pr) or not name.startswith("qa-")


def checks_state(pr: dict) -> tuple[str, list[str]]:
    """Return ('none'|'pending'|'missing'|'failed'|'passed', check names) for the PR's head.

    Only SUCCESS is a pass (ADR 0027 D3); an unknown or skipped result is not.
    'missing': a check in pr["requiredChecks"] has no result, on GitHub or in a Local CI comment (no branch
    protection on a private free repo, so a guard that silently did not run would otherwise look green).
    """
    checks = latest_checks(pr.get("statusCheckRollup") or [])
    local = local_ci(pr)
    if not checks and not local:
        return "none", []
    failing, pending, passed = [], False, set()
    for c in checks:
        if c.get("neverStarted"):
            continue
        name = c.get("name") or c.get("context") or "check"
        status = (c.get("status") or "").upper()
        conclusion = (c.get("conclusion") or c.get("state") or "").upper()
        if not conclusion or conclusion in {"PENDING", "EXPECTED"} or status not in {"", "COMPLETED"}:
            pending = True
        elif conclusion == "SUCCESS":
            passed.add(name)
        elif conclusion == "SKIPPED" and name in SKIPPED_ON_PURPOSE:
            continue
        else:
            failing.append(name if conclusion == "FAILURE" else f"{name} ({conclusion.lower()})")
    for name, result in local.items():
        if not local_may_prove(pr, name):
            continue
        if result == "passed" or (result == "skipped" and name in DOCS_MAY_SKIP and ci_scope.docs_only(pr.get("files") or [])):
            passed.add(name)
        elif result == "failed" or name in (pr.get("requiredChecks") or []):
            failing.append(f"{name} (Local CI: {result})")
    if failing:
        return "failed", failing
    if pending:
        return "pending", []
    absent = [n for n in pr.get("requiredChecks") or [] if not passed & MAIN_CHECK_JOBS.get(n, {n})]
    if absent:
        return "missing", absent
    return "passed", []


def last_commit_time(pr: dict) -> str:
    commits = pr.get("commits") or []
    if not commits:
        return ""
    c = commits[-1]
    return c.get("committedDate") or c.get("authoredDate") or ""


VERDICT = re.compile(r"^[\s*_#]*Verdict:[\s*_]*(APPROVE|CHANGES)\b", re.MULTILINE)
VERDICT_SHA = re.compile(r"(?:Reviewed at|Verdict:[\s*_]*(?:APPROVE|CHANGES)[\s*_]* at)[\s:*_]*" + SHA)


def reviews_of(pr: dict) -> list[dict]:
    """Every review verdict, oldest first: {ts, verdict, sha, commit, body}.

    sha is the commit the reviewer says they read. For CHANGES that names none it is the commit GitHub filed the
    review under. Not for APPROVE: that is the head at posting time, maybe newer than what was read (ADR 0027 D1)."""
    found = []
    for item in (pr.get("comments") or []) + (pr.get("reviews") or []):
        body = item.get("body") or ""
        m = VERDICT.search(body)
        if not m:
            continue
        named = VERDICT_SHA.search(body)
        filed = item.get("commit") if m.group(1) == "CHANGES" else None
        found.append({"ts": item.get("createdAt") or item.get("submittedAt") or "", "verdict": m.group(1),
                      "sha": named.group(1) if named else filed, "body": body})
    return sorted(found, key=lambda r: (r["ts"], r["verdict"]))


def verdicts(pr: dict) -> list[tuple[str, str]]:
    """All (timestamp, verdict) pairs from comments and reviews, oldest first."""
    return [(r["ts"], r["verdict"]) for r in reviews_of(pr)]


def verdict_on_head(pr: dict) -> dict | None:
    """The review that decides about exactly this head, or None when it needs one.
    CHANGES later than the approval of the head always stands, whatever commit it names and whatever follows it
    about other commits: only a newer review of the head answers it."""
    reviews = reviews_of(pr)
    approved = max((i for i, r in enumerate(reviews) if r["verdict"] == "APPROVE" and same_commit(pr["headSha"], r["sha"])), default=-1)
    changes = max((i for i, r in enumerate(reviews) if r["verdict"] == "CHANGES"), default=-1)
    if approved > changes:
        return reviews[approved]
    if changes >= 0:
        r = reviews[changes]
        if same_commit(pr["headSha"], r["sha"]) or (not r["sha"] and r["ts"] > last_commit_time(pr)):
            return r
    return None


G3_YES = re.compile(r"\A\s*G3 approved by the owner in chat for " + SHA)


def owner_said_merge(pr: dict, after: str) -> bool:
    """Gate G3: the yes names the head that was on the card, and came after its review (ADR 0027 D5)."""
    for c in pr.get("comments") or []:
        m = G3_YES.match(c.get("body") or "")
        if m and same_commit(pr["headSha"], m.group(1)) and (c.get("createdAt") or "") > after:
            return True
    return False


def is_spec_pr(pr: dict) -> bool:
    return pr.get("title", "").startswith("Spec ")


def is_lane_pr(pr: dict) -> bool:
    return pr.get("title", "").startswith("Lane ") or "## Spec coverage" in (pr.get("body") or "")


def form_gaps(pr: dict) -> list[str]:
    """What is missing from a lane PR's template. Checked by script so reviewers do not spend a round on it."""
    body = pr.get("body") or ""
    gaps = [h for h in LANE_FORM_HEADINGS if h not in body]
    m = re.search(r"^- Risk:\s*(\S+)\s*$", body, re.MULTILINE)
    if not m or m.group(1) not in {"low", "medium", "high"}:
        gaps.append("'- Risk: low|medium|high' line with exactly one value")
    elif m.group(1) != risk_of(pr):
        gaps.append(f"risk line says {m.group(1)} but the label says risk:{risk_of(pr)}")
    m = re.search(r"^- Door:\s*(\S+)\s*$", body, re.MULTILINE)
    if not m or m.group(1) not in {"two-way", "one-way"}:
        gaps.append("'- Door: two-way|one-way' line with exactly one value")
    if not re.search(r"(Closes|Fixes|Resolves) #\d+", body):
        gaps.append("'Closes #N' link to the lane issue")
    if screenshots_missing(pr):
        gaps.append("screenshots or a video for the UI change (image links or file names in the body), "
                    "or the words 'no visible change' with the reason")
    return gaps


def last_reviewed_sha(pr: dict) -> str | None:
    """The commit the latest review looked at."""
    reviews = reviews_of(pr)
    return reviews[-1]["sha"] if reviews else None


P1_FINDING = re.compile(r"\bP1\b")  # fail safe: any mention of P1 in the review means another round


def fixes_need_no_rereview(pr: dict) -> bool:
    """ADR 0003 D9, the one exception to "the verdict is for this head" (ADR 0027 D2): a risk:low code PR whose
    latest review had no P1 merges after its fixes without another round. That review must name a commit of
    this PR; the checks still have to pass on the new head."""
    reviews = reviews_of(pr)
    if not reviews or risk_of(pr) != "low" or is_spec_pr(pr) or P1_FINDING.search(reviews[-1]["body"]):
        return False

    def place(review: dict) -> int:  # in the PR's commits; -1 when it is not there (another PR, or rebased away)
        return next((i for i, c in enumerate(pr.get("commits") or []) if same_commit(c.get("sha") or "", review["sha"])), -1)

    last = place(reviews[-1])
    p1s = [r for r in reviews[:-1] if r["verdict"] == "CHANGES" and P1_FINDING.search(r["body"])]
    return last >= 0 and all(0 <= place(r) < last for r in p1s)  # an earlier P1 was answered by a review of newer code


def end_of_spec(pr: dict) -> bool:
    """ADR 0006 D5 experiment: the spec's risk:low lanes skip per-lane review; its last lane gets one
    Fable review of the whole spec and the live stand (ADR 0014 D2). Never for medium/high, spec or QA PRs."""
    return (any(lb.get("name") == END_OF_SPEC_LABEL for lb in pr.get("labels", []))
            and risk_of(pr) == "low" and not is_spec_pr(pr) and not pr.get("touchesQa"))


def review_plan(pr: dict, earlier_verdicts: int) -> tuple[str, str]:
    """(mode, model) for the next review round. See fleet.md, 'Review by risk'."""
    risk = risk_of(pr)
    qa = pr.get("touchesQa", False)  # tests and tools that judge other PRs: a weak one hides every later bug
    # ADR 0013 D1: specs and risk:high on Fable; QA-owned files on Opus; everything else on Sonnet
    model = "fable" if is_spec_pr(pr) or risk == "high" else "opus" if qa else "sonnet"
    if end_of_spec(pr) and pr.get("lastLane") and not earlier_verdicts:
        return "end-of-spec (every lane of the spec since the spec merged, plus the live stand)", "fable"
    if earlier_verdicts:  # round 2 is the last (ADR 0008 D3): open P1s and what the fix broke, nothing else
        sha = last_reviewed_sha(pr)
        rng = f" ({sha}..{pr.get('headSha', 'HEAD')[:12]})" if sha else " (since the last review)"
        return f"closing delta{rng}: only P1s still open and problems the fix introduced; P2/P3 become friction issues", model
    if risk == "low" and not is_spec_pr(pr) and not qa and pr.get("changedLines", 0) <= LIGHT_REVIEW_MAX_LINES:
        return "light", model
    return "full", model


DECISION_FILE = re.compile(r"^(specs/\d{3,4}-[\w.-]+|docs/adr/\d{4}-[\w.-]+)\.md$")
DECISION_ID = re.compile(r"^\s*-\s*\*\*(§\d+(?:\.\d+)+|D\d+)\b")
STATUS_FILES = {"REPORT.md", "projects.yaml"}
UI_FILE = re.compile(r"(^|/)(web|app|App|ui|frontend|client)/.*\.(tsx|jsx|vue|svelte|css|scss|html|swift)$")
UI_TEST = re.compile(r"(\.(test|spec)\.[jt]sx?$|(^|/)(tests?|__tests__|e2e|\w*Tests)/)")
SCREENSHOT = re.compile(r"!\[|<img\b|<video\b|\.(png|jpe?g|webp|gif|mp4|webm|mov)\b|no visible change", re.IGNORECASE)


def deleted_decisions(files: list[dict]) -> list[str]:
    """Decisions a PR removes from a spec or ADR (fleet.md "Spec first": never deleted, only marked
    `superseded by` or `deprecated`). A decision id that is on a removed line and on no added line of the
    same file is gone, and so is every decision of a deleted file. A file without a patch (too large) passes."""
    out = []
    for f in files:
        name = f.get("filename") or ""
        if not DECISION_FILE.match(name):
            continue
        if f.get("status") == "removed":
            out.append(f"{name} (whole file)")
            continue
        removed, added = set(), set()
        for line in (f.get("patch") or "").splitlines():
            m = DECISION_ID.match(line[1:]) if line[:1] in "+-" else None
            if m:
                (added if line[0] == "+" else removed).add(m.group(1))
        out += [f"{name} {d}" for d in sorted(removed - added)]
    return out


def status_only(pr: dict) -> bool:
    """A PR that changes nothing but status files (docs/process/gates.md, "Status rides with the work").
    The one allowed case is the G4 follow-up, which says "Accepted by the owner" in its title or body."""
    files = pr.get("files") or []
    if not files or not set(files) <= STATUS_FILES:
        return False
    return "accepted by the owner" not in (pr.get("title", "") + "\n" + (pr.get("body") or "")).lower()


def screenshots_missing(pr: dict) -> bool:
    """A PR that changes UI source names no screenshot or video (product CLAUDE.md, "Verify locally")."""
    ui = [f for f in pr.get("files") or [] if UI_FILE.search(f) and not UI_TEST.search(f)]
    return bool(ui) and not SCREENSHOT.search(pr.get("body") or "")


def risk_floor(pr: dict) -> str | None:
    """ADR 0010: the changed paths and size set the lowest allowed risk label; the label may be higher, never lower."""
    if pr.get("files") is None:
        return None
    computed, why = risk_tier.tier_for(pr["files"], pr.get("changedLines", 0))
    label = risk_of(pr)
    if not risk_tier.above(computed, label):
        return None
    n, repo = pr["number"], pr["repo"]
    gate = " It now waits for gate G3 after review." if computed == "high" else ""
    return (f"ACTION: PR #{n} is labelled risk:{label} but its changes make it risk:{computed} ({why}). Raise it:\n"
            f"gh api -X DELETE repos/{repo}/issues/{n}/labels/risk%3A{label}\n"
            f"gh api repos/{repo}/issues/{n}/labels -f 'labels[]=risk:{computed}'\n"
            f"Then change the PR form's line to '- Risk: {computed}' (gh api -X PATCH repos/{repo}/pulls/{n} -F body=@<file>) "
            f"and run this again.{gate}")


def decide(pr: dict) -> str:
    n = pr["number"]
    state = pr.get("state")
    if state == "MERGED":
        proof_line = pr.get("proof") or f"PROOF  #{n} merged"
        if proof_line.startswith("NO PROOF") and "deploy FAILED" in proof_line:
            return (f"ACTION: PR #{n} is merged but its deploy failed. {proof_line}\n"
                    "Waiting will not change this: fix forward in a new PR (docs/process/stand-smoke.md). It is not done.")
        if proof_line.startswith("NO PROOF"):
            return (f"WAIT: PR #{n} is merged but not live yet. {proof_line}\n"
                    "Run again; red twice: docs/process/stand-smoke.md. Do not call it done before the PROOF line.")
        return (f"DONE: PR #{n} merged. {proof_line}\nQuote this PROOF line wherever you say it is done (ADR 0022 D1). "
                "Confirm main is green, close the lane issue, check the implementer filed friction notes, update REPORT.md.")
    if state == "CLOSED":
        return (f"DONE: PR #{n} closed without merge: it is NOT done. Take it out of REPORT.md \"Done\" and "
                "\"In flight\" in the next PR there and say why; if it was closed by mistake, reopen it.")

    risk = risk_of(pr)
    if risk not in {"low", "medium", "high"}:
        return f"ACTION: add exactly one label risk:low, risk:medium or risk:high to PR #{n}, matching the PR template."

    if pr.get("deletedDecisions"):
        return (f"ACTION: send to the thread that opened PR #{n}: it deletes decisions, and decisions are never deleted: "
                + ", ".join(pr["deletedDecisions"])
                + ". Put each one back with its number and mark it `superseded by ...` or `deprecated`.")

    if status_only(pr):
        return (f"ACTION: close PR #{n}: it changes only status files ({', '.join(sorted(pr['files']))}). Status rides with the work: "
                "move these lines into the lane or spec PR they describe. The one exception is the G4 follow-up, "
                "which says 'Accepted by the owner' in its title or body (docs/process/gates.md).")

    floor = risk_floor(pr)
    if floor:
        return floor

    if pr.get("isDraft"):
        return f"ACTION: gh api -X POST repos/{pr['repo']}/pulls/{n}/ccr/ready_for_review"

    if pr.get("mergeable") == "CONFLICTING":
        return f"ACTION: send to the thread that opened the PR (the lane's implementer thread for a lane): merge main into PR #{n} and resolve conflicts (a rebase drops the commits its reviews name)."

    ci, failing = checks_state(pr)
    form = ("Run the checks on a clean checkout of exactly the head commit and post this as a PR comment, filled in "
            "(docs/process/access.md); a push after it needs a new run:\n")
    if ci == "none":
        names = pr.get("requiredChecks") or []
        if pr.get("actionsOff"):
            return f"ACTION: GitHub Actions are off for {pr['repo']}, so nothing has checked PR #{n}. " + form + local_ci_form(pr, names)
        return (f"WAIT: no CI checks reported on PR #{n} yet. If this persists, check the workflow exists and runs on pull_request, "
                "or run the checks yourself. " + form + local_ci_form(pr, names))
    if ci == "pending":
        return f"WAIT: CI running on PR #{n}. Run again in 2-5 minutes."
    if ci == "missing" and all(local_may_prove(pr, name) for name in failing):
        return (f"ACTION: PR #{n} has no result for {', '.join(failing)} on its head {pr['headSha'][:12]}: GitHub did not run them. "
                + form + local_ci_form(pr, failing))
    if ci == "missing":
        return (f"WAIT: required check(s) never reported on PR #{n}: {', '.join(failing)}. Run again in 2-5 minutes; "
                "if they stay absent the workflow did not run (check Actions): do not merge.")
    if ci == "failed":
        return f"ACTION: send to the thread that opened the PR (the lane's implementer thread for a lane): fix failing checks on PR #{n}: {', '.join(failing)}."

    # With Actions off nobody can dispatch the full mutation run, so a local one on this head counts.
    coverage = [c for c in pr.get("qaCoverage") or [] if not (c.startswith(FULL_MUTATION) and local_ci(pr).get(FULL_MUTATION) == "passed"
                                                             and local_may_prove(pr, FULL_MUTATION))]
    if coverage:
        return (f"ACTION: PR #{n} is a spec's last lane (it changes PRODUCT.md) but these scenarios have no live QA test: "
                + ", ".join(coverage)
                + ". Pending ones: the lane deletes them from qa/pending.txt and makes the QA tests pass. Missing ones: "
                "send them to the spec's QA thread. No review round and no G4 until this list is empty.")

    all_verdicts = verdicts(pr)
    rounds = sum(1 for _, v in all_verdicts if v == "CHANGES")
    taken_over = any(lb.get("name") == TAKEOVER_LABEL for lb in pr.get("labels", []))
    lane = is_lane_pr(pr) and not is_spec_pr(pr) and not pr.get("touchesQa")  # specs are already on Fable, qa/ is QA's
    if rounds == MAX_REVIEW_ROUNDS and lane and not taken_over:
        return (f"ACTION: PR #{n} failed review {rounds} times on Opus: add the label `{TAKEOVER_LABEL}` and hand the PR to a Fable thread "
                "(ADR 0016 D3). It takes over the branch, fixes the open P1 and gets one more closing delta; the Opus thread stops.")
    if rounds > MAX_REVIEW_ROUNDS or (rounds == MAX_REVIEW_ROUNDS and not lane):  # a lane gets one extra round after its takeover
        return (f"NEEDS_OWNER: PR #{n} failed review {rounds} times (round 2 is the last, ADR 0008 D3; a lane gets one more after a Fable takeover, ADR 0016 D3): a P1 is still open. "
                "Summarise the disagreement in REPORT.md and put it in the next batch card as a question.")

    review = verdict_on_head(pr)
    unreviewed_ok = ((not review and fixes_need_no_rereview(pr))  # P2/P3 fixes on risk:low: CI green is enough (ADR 0003 D9)
                     # ADR 0006 D5: reviewed once, with the whole spec, in its last lane
                     or (not all_verdicts and end_of_spec(pr) and not pr.get("lastLane")))
    if not review and not unreviewed_ok:
        if is_spec_pr(pr) and pr.get("doorProblems"):
            return (f"ACTION: send to the thread that opened PR #{n}: mark one-way doors in the spec "
                    "before review (python factory/scripts/door_check.py <spec>): "
                    + "; ".join(pr["doorProblems"]) + ".")
        if is_lane_pr(pr):
            gaps = form_gaps(pr)
            if gaps:
                return (f"ACTION: send to the thread that opened PR #{n}: complete the PR form before review: "
                        + "; ".join(gaps) + ".")
        mode, model = review_plan(pr, len(all_verdicts))
        kind = "spec" if is_spec_pr(pr) else "code"  # ADR 0013 D3, ADR 0017 D1: one standing reviewer thread per product, kind and spec
        stale = ""
        if all_verdicts and all_verdicts[-1][1] == "APPROVE":
            sha = last_reviewed_sha(pr)
            stale = (f" The last APPROVE is for {sha[:12]}, not for the head {pr['headSha'][:12]}." if sha else
                     " The last APPROVE names no commit, so it does not count: it needs the line 'Reviewed at <sha>'.")
        return (f"ACTION: send PR #{n} to the product's {kind}-reviewer thread for this spec (start one if there is none or it was quiet for 24 h), "
                f"on {model}, review mode {mode}. The verdict goes back to the PR's owning thread.{stale} "
                f"Brief: Follow factory/agents/reviewer.md. Your brief: "
                f"python factory/scripts/brief.py review {n} --repo {pr['repo']}")
    if review and review["verdict"] == "CHANGES":
        return (f"ACTION: send to the thread that opened the PR (the lane's implementer thread for a lane): fix the P1 findings (and cheap P2) "
                f"from the latest review on PR #{n}. Turn P3 into friction issues.")

    if risk == "high" and not owner_said_merge(pr, review["ts"]):
        return (f"NEEDS_OWNER: gate G3. PR #{n} is risk:high and approved by review. "
                "The thread that merges this PR posts the G3 decision card in its own thread. Only after their own yes, comment "
                f"'G3 approved by the owner in chat for {pr['headSha']}: <link>' on the PR (the head on this card, not a newer one) and run this again.\n"
                + card([f"{pr['repo']}#{n}"], "G3", [merge_command(pr["repo"], n, pr["headSha"])]))

    return (f"ACTION: {merge_command(pr['repo'], n, pr['headSha'])}\n"
            f"Then, optional (some sessions may not delete branches; skip on 403): "
            f"gh api -X DELETE repos/{pr['repo']}/git/refs/heads/{pr['headRefName']}\n"
            "If auto mode blocks the merge: do not retry. Post one card for every PR you are about to merge "
            "(python factory/scripts/next_step.py card <owner/repo#N> ...), wait for the owner's yes, then merge exactly those.")


def short(ref: str) -> str:
    """marrakunta/unfold#53 -> unfold#53 (what the owner reads on the card)."""
    return ref.split("/", 1)[-1]


def merge_command(repo: str, number: int | str, sha: str) -> str:
    """The only form of a merge this script prints: GitHub refuses it (409) when the head has moved (ADR 0027 D5)."""
    return f"gh api -X PUT repos/{repo}/pulls/{number}/merge -f merge_method=squash -f sha={sha}"


def card(refs: list[str], gate: str = "merge", commands: list[str] | None = None) -> str:
    """Decision card text that names the exact action and every target. Auto mode lets a merge
    through only when the user's own words name that action (docs/process/gates.md), so the
    option the owner taps must spell out the PRs, and the thread that posts the card merges them all."""
    names = " и ".join(short(r) for r in refs) if len(refs) <= 2 else ", ".join(short(r) for r in refs)
    question = {"G3": f"G3: разрешаешь смержить {names}?", "G4": f"G4: принимаешь фичу и мержим {names}?"}.get(
        gate, f"Смержить {names}?")
    label = f"Да, мержи {names}"
    if len(label.encode()) > 40:  # request_decision caps a label at 40 bytes
        label = f"Да, мержи все {len(refs)} PR"
    return ("CARD (request_decision, posted by the thread that will merge all of them):\n"
            f"  question: {question}\n"
            f"  option 0 (recommended): label '{label}', consequence 'Смержу {names} (squash) на зелёном CI.'\n"
            "  option 1: label 'Нет, сначала покажи', consequence 'Ничего не мержу, пришлю, что меняется.'\n"
            "After their yes on option 0 this same thread merges exactly these PRs, each on green CI."
            + ("\nMerge exactly the heads on the card (a push after the card, or a 409, voids the yes for that PR):\n"
               + "\n".join(f"  {c}" for c in commands) if commands else ""))


MERGE_READY = "ACTION: gh api -X PUT"


def ready(repos: list[str]) -> str:
    """ADR 0008 D2: one merge card per batch. Every open PR in these repos whose next step is the merge
    goes on ONE card; the thread that posts it merges them all after the owner's yes."""
    refs, notes, commands = [], [], []
    for repo in repos:
        for pr in gh_api(f"repos/{repo}/pulls?state=open&per_page=50"):
            if pr.get("draft"):
                continue
            answer = decide(gh_pr(str(pr["number"]), repo))
            if answer.startswith(MERGE_READY):
                refs.append(f"{repo}#{pr['number']}")
                commands.append(answer.splitlines()[0].removeprefix("ACTION: "))
            else:
                notes.append(f"  {repo}#{pr['number']}: {answer.splitlines()[0][:110]}")
    head = "Not ready (stay out of this card):\n" + "\n".join(notes) if notes else "No other open PRs."
    if not refs:
        return "WAIT: nothing is ready to merge.\n" + head
    return card(refs, commands=commands) + "\n" + head


def main() -> None:
    args = sys.argv[1:]
    if args[:1] == ["ready"]:
        repos = args[1:]
        if not repos or not all(re.fullmatch(r"[\w.-]+/[\w.-]+", r) for r in repos):
            print(__doc__)
            sys.exit(2)
        print(ready(repos))
        return
    if args[:1] == ["card"]:
        gate = "merge"
        if "--gate" in args:
            i = args.index("--gate")
            gate = args[i + 1] if i + 1 < len(args) else "merge"
            del args[i:i + 2]
        refs = args[1:]
        if not refs or not all(re.fullmatch(r"[\w.-]+/[\w.-]+#\d+", r) for r in refs):
            print(__doc__)
            sys.exit(2)
        commands = []
        for ref in refs:
            repo, number = ref.split("#")
            commands.append(merge_command(repo, number, gh_api(f"repos/{repo}/pulls/{number}")["head"]["sha"]))
        print(card(refs, gate, commands))
        return
    repo = None
    if "--repo" in args:
        i = args.index("--repo")
        if i + 1 >= len(args):
            print(__doc__)
            sys.exit(2)
        repo = args[i + 1]
        del args[i:i + 2]
    wait = 0
    if "--wait" in args:
        i = args.index("--wait")
        wait = 540
        if i + 1 < len(args) and args[i + 1].isdigit():
            wait = int(args[i + 1])
            del args[i + 1]
        del args[i]
    if len(args) != 1:
        print(__doc__)
        sys.exit(2)
    deadline = time.monotonic() + wait
    while True:
        answer = decide(gh_pr(args[0], repo))
        if not answer.startswith("WAIT") or time.monotonic() + WAIT_POLL_SECONDS > deadline:
            print(answer)
            return
        time.sleep(WAIT_POLL_SECONDS)


if __name__ == "__main__":
    main()

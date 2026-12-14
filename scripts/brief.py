#!/usr/bin/env python3
"""Print the whole brief for a worker thread, so it reads only what its task needs.

Usage:
  python scripts/brief.py lane <issue-number> --repo owner/name
  python scripts/brief.py review <pr-number> --repo owner/name

A lane brief: the lane issue, then only the spec decisions, acceptance scenarios and ADR
decisions it cites. A review brief: the PR form, the review mode and model, and the same
excerpts for what the PR cites. Uses only `gh api` (REST).
"""
import base64
import re
import sys

from next_step import gh_api, gh_pr, gh_list, review_plan, verdicts

SECTION_REF = re.compile(r"§(\d+)\.(\d+)(?:\s*[-–]\s*(?:§?(\d+)\.)?(\d+))?")
SCENARIO_REF = re.compile(r"\bA(\d+)\b")
SPEC_REF = re.compile(r"\b[Ss]pec:?\s*(\d{3})\b")
ADR_REF = re.compile(r"\b(?:ADRs?\s*(?:to read:)?\s*)?(\d{4})((?:\s*,?\s*D\d+)*)")


def section_ids(text: str) -> list[str]:
    """'§2.1-2.3, §2.7' -> ['2.1', '2.2', '2.3', '2.7']."""
    ids = []
    for major, minor, major2, minor2 in SECTION_REF.findall(text):
        if minor2 and (not major2 or major2 == major):
            ids += [f"{major}.{i}" for i in range(int(minor), int(minor2) + 1)]
        else:
            ids.append(f"{major}.{minor}")
    return list(dict.fromkeys(ids))


def scenario_ids(text: str) -> list[str]:
    return list(dict.fromkeys(f"A{n}" for n in SCENARIO_REF.findall(text)))


def adr_refs(text: str) -> dict[str, list[str]]:
    """'0004 D1, D5' -> {'0004': ['D1', 'D5']}; '0002' -> {'0002': []} (whole decisions list)."""
    refs: dict[str, list[str]] = {}
    for line in text.splitlines():
        if "ADR" not in line and not re.match(r"^\s*[-|]", line):
            continue
        for num, ds in ADR_REF.findall(line):
            if num.startswith("0") and num != "0000":
                refs.setdefault(num, [])
                refs[num] += re.findall(r"D\d+", ds)
    return refs


def items(markdown: str, key: str) -> str:
    """The bullet '- **<key>**...' with its indented continuation lines."""
    out, inside = [], False
    for line in markdown.splitlines():
        if re.match(rf"^- \*\*{re.escape(key)}\.?\*\*", line):
            inside = True
            out.append(line)
        elif inside and line.startswith("  "):
            out.append(line)
        elif inside:
            break
    return "\n".join(out)


def read_file(repo: str, path: str) -> str:
    data = gh_api(f"repos/{repo}/contents/{path}")
    return base64.b64decode(data["content"]).decode()


def find_file(repo: str, folder: str, prefix: str) -> str | None:
    for entry in gh_api(f"repos/{repo}/contents/{folder}"):
        if entry["name"].startswith(prefix):
            return entry["path"]
    return None


def excerpts(repo: str, text: str) -> str:
    out = []
    spec = SPEC_REF.search(text)
    if spec:
        path = find_file(repo, "specs", spec.group(1))
        if path:
            md = read_file(repo, path)
            out.append(f"## From {path}")
            for sid in section_ids(text):
                out.append(items(md, f"§{sid}") or f"(§{sid} not found)")
            for aid in scenario_ids(text):
                out.append(items(md, aid) or f"({aid} not found)")
    for num, ds in adr_refs(text).items():
        path = find_file(repo, "docs/adr", num)
        if not path:
            continue
        md = read_file(repo, path)
        out.append(f"## From {path}")
        if ds:
            out += [items(md, d) or f"({d} not found)" for d in dict.fromkeys(ds)]
        else:
            m = re.search(r"## Decisions\n(.*?)(?=\n## |\Z)", md, re.S)
            out.append(m.group(1).strip() if m else md)
    return "\n".join(out)


def lane_brief(repo: str, number: str) -> str:
    issue = gh_api(f"repos/{repo}/issues/{number}")
    body = issue.get("body") or ""
    return "\n\n".join([
        f"# Lane {repo}#{number}: {issue['title']}",
        body,
        excerpts(repo, body),
        "Also read: the product's CLAUDE.md and docs/primitives.yaml. Nothing else unless the code needs it.",
    ])


def review_brief(repo: str, number: str) -> str:
    pr = gh_pr(number, repo)
    mode, model = review_plan(pr, len(verdicts(pr)))
    files = [f["filename"] for f in gh_list(f"repos/{repo}/pulls/{number}/files")]
    return "\n\n".join([
        f"# Review {repo}#{number}: {pr['title']}",
        f"Mode: {mode}. Model: {model}. Head: {pr['headSha']}. "
        f"Changed lines: {pr['changedLines']}. Files: {', '.join(files)}",
        "## PR description\n" + pr["body"],
        excerpts(repo, pr["title"] + "\n" + pr["body"]),
        "Get the diff with: gh api -H 'Accept: application/vnd.github.diff' "
        f"repos/{repo}/pulls/{number}  (or git diff on a clone for a delta range).",
    ])


def main() -> None:
    args = sys.argv[1:]
    if "--repo" not in args or len(args) != 4 or args[0] not in {"lane", "review"}:
        print(__doc__)
        sys.exit(2)
    i = args.index("--repo")
    repo = args[i + 1]
    kind, number = [a for j, a in enumerate(args) if j not in (i, i + 1)]
    print(lane_brief(repo, number) if kind == "lane" else review_brief(repo, number))


if __name__ == "__main__":
    main()

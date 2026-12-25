#!/usr/bin/env python3
"""Risk tier of a change from the paths it touches and its size: the change sets the floor, not the author.

  high    any path in HIGH_PATHS (CI, hooks, agent instructions, deploy, auth, money, data model, secrets)
  medium  ordinary code, or any change over SIZE_MEDIUM changed lines
  low     docs, tests, images and fixtures only

next_step.py compares this with the PR's risk label. The label may be higher (the author knows
something the paths do not show) but never lower: when the computed tier is higher, next_step
prints an ACTION to raise the label and the PR form's "- Risk:" line (ADR 0010).

Usage: python scripts/risk_tier.py [base]   (default origin/main; diff base...HEAD of the current repo)
"""
from __future__ import annotations

import json
import re
import subprocess
import sys

ORDER = {"low": 0, "medium": 1, "high": 2}
SIZE_MEDIUM = 400  # same line as LIGHT_REVIEW_MAX_LINES: a big PR never gets a light review

# fleet.md "Merge": risk:high = data model, deleting data, auth, secrets, money, external contracts,
# any one-way door. These are the paths where such changes live in our products.
HIGH_PATHS = [
    (r"(^|/)\.github/workflows/", "CI workflow"),
    (r"(^|/)\.claude/", "agent hooks and settings"),
    # the tools and configs that judge a PR (qa-guard zone "tools"); tests, pending and known-bugs lists are not
    (r"(^|/)qa/(?!acceptance/|pending\.txt$|known-bugs\.txt$|README\.md$|remarks\.md$|review-items\.md$)", "QA tooling"),
    (r"^(CLAUDE|AGENTS)\.md$", "agent instructions of the repo"),
    (r"(^|/)(Dockerfile[^/]*|docker-compose[^/]*\.ya?ml|railway\.(json|toml)|nixpacks\.toml|Procfile)$", "deploy config"),
    (r"(^|/)(migrations?|alembic)/", "database migration"),
    (r"(^|/)(schema\.(sql|prisma)|models?\.py|db/schema[^/]*)$", "data model"),
    # auth and money match any path segment; their tests (LOW_PATHS) do not count
    (r"(^|/)[^/]*(auth(?!or)|session|login|oauth|password)", "auth"),
    (r"(^|/)[^/]*(payment|billing|invoice|stripe|checkout|subscription)", "money"),
    (r"(^|/)\.env\.(example|sample|template)$", "secret names"),
    (r"(^|/)[^/]*\.entitlements$|(^|/)Info\.plist$", "app permissions"),
]
LOW_PATHS = [
    r"\.md$", r"^docs/", r"(^|/)(tests?|__tests__|e2e)/", r"(^|/)qa/acceptance/", r"\.(test|spec)\.[cm]?[jt]sx?$",
    r"(^|/)test_[^/]*\.py$", r"_test\.py$", r"Tests?/[^/]*\.swift$", r"(^|/)fixtures?/",
    r"\.(png|jpe?g|gif|svg|webp|webm|mp4|ico)$", r"\.txt$",
]


def tier_for(files: list[str], changed_lines: int) -> tuple[str, str]:
    """(tier, reason) for a change."""
    for f in files:
        is_low = any(re.search(p, f) for p in LOW_PATHS)
        for pattern, why in HIGH_PATHS:
            if why in ("auth", "money") and is_low:
                continue
            if re.search(pattern, f, re.I):
                return "high", f"{why}: {f}"
    if changed_lines > SIZE_MEDIUM:
        return "medium", f"{changed_lines} changed lines > {SIZE_MEDIUM}"
    if files and all(any(re.search(p, f) for p in LOW_PATHS) for f in files):
        return "low", "docs, tests, images or fixtures only"
    return "medium", "code change"


def above(computed: str, label: str | None) -> bool:
    """True when the computed tier is higher than the label (a missing label counts as nothing)."""
    return label is None or ORDER[computed] > ORDER.get(label, -1)


def main() -> None:
    base = sys.argv[1] if len(sys.argv) > 1 else "origin/main"
    files = subprocess.run(["git", "diff", "--name-only", f"{base}...HEAD"], check=True,
                           capture_output=True, text=True).stdout.split()
    stat = subprocess.run(["git", "diff", "--shortstat", f"{base}...HEAD"], check=True,
                          capture_output=True, text=True).stdout
    lines = sum(int(n) for n in re.findall(r"(\d+) (?:insertion|deletion)", stat))
    tier, why = tier_for(files, lines)
    print(json.dumps({"tier": tier, "why": why, "files": len(files), "changedLines": lines}))


if __name__ == "__main__":
    main()

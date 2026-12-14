#!/usr/bin/env python3
"""Flag spec decisions that look like one-way doors but are not marked as such.

A spec decision (`- **§2.N** ...`) that touches the data model, deleting data, auth or
secrets, money, or an external contract must say `(one-way door)` in its text, or say
`(two-way: <why>)` when the match is a false alarm. The spec header must carry
`- Door: one-way (§2.N, ...)` when any decision is one-way, else `- Door: two-way`.

Usage: python scripts/door_check.py specs/003-name.md [more specs...]
next_step.py runs the same check on spec PRs before the review, so no review round
is spent on a missing marker.
"""
import re
import sys
from pathlib import Path

AREAS = {
    "data model": r"\b(schemas?|migrations?|data model|database|sqlite|postgres(ql)?|(new|adds?|drops?|renames?) (a |the )?(table|column|field)s?)\b",
    "deleting data": r"\b(delet(e|es|ed|ion)|purge[sd]?|erase[sd]?|wipe[sd]?)\b",
    "auth or secrets": r"\b(auth|authenticat\w+|authoriz\w+|log ?in|passwords?|secrets?|api keys?|jwt|hmac|(access|session|host|signed|bearer) tokens?)\b",
    "money": r"\b(payments?|pricing|billing|subscriptions?|stripe|invoices?)\b",
    "external contract": r"\b(webhooks?|public api|third[- ]party api|external (api|contract)|oauth)\b",
}
DECISION = re.compile(r"^\s*-\s*\*\*§(\d+\.\d+)\*\*(.*)$")
HEADER_DOOR = re.compile(r"^- Door:\s*(one-way|two-way)\b(.*)$", re.MULTILINE)
SUPERSEDED = re.compile(r"superseded by|deprecated", re.IGNORECASE)


def decisions(text: str) -> list[tuple[str, str]]:
    """(number, text) for each `- **§x.y**` bullet; continuation lines join their bullet."""
    out: list[tuple[str, str]] = []
    for line in text.splitlines():
        m = DECISION.match(line)
        if m:
            out.append((m.group(1), m.group(2)))
        elif out and line.startswith("  ") and line.strip():
            out[-1] = (out[-1][0], out[-1][1] + " " + line.strip())
        elif not line.strip() or line.startswith("#"):
            continue
    return out


def areas_of(text: str) -> list[str]:
    return [name for name, rx in AREAS.items() if re.search(rx, text, re.IGNORECASE)]


def problems(text: str, only: set[str] | None = None) -> list[str]:
    """Missing door markers. `only`: check just these decision numbers (a PR's changed lines)."""
    out = []
    one_way = []
    m = HEADER_DOOR.search(text)
    header_refs = set(re.findall(r"§\d+\.\d+", m.group(2))) if m else set()
    for num, body in decisions(text):
        if SUPERSEDED.search(body) or (only is not None and num not in only):
            continue
        if "one-way" in body.lower() or f"§{num}" in header_refs:
            one_way.append(num)
            continue
        if re.search(r"\(two-way:[^)]+\)", body, re.IGNORECASE):
            continue
        hit = areas_of(body)
        if hit:
            out.append(f"§{num} touches {', '.join(hit)}: add '(one-way door)', "
                       f"or '(two-way: <why>)' if it is safe to undo")
    if not m:
        out.append("header has no '- Door: one-way (§...)' or '- Door: two-way' line")
    elif one_way and m.group(1) != "one-way":
        out.append(f"header says Door: {m.group(1)} but §{', §'.join(one_way)} "
                   "is marked one-way")
    elif m.group(1) == "one-way":
        missing = [n for n in one_way if f"§{n}" not in header_refs]
        if missing:
            out.append(f"header 'Door: one-way' should list §{', §'.join(missing)}")
    return out


def changed_decisions(patch: str) -> set[str]:
    """Decision numbers on the added lines of a unified diff."""
    return {m.group(1) for line in patch.splitlines() if line.startswith("+")
            for m in [DECISION.match(line[1:])] if m}


def main() -> None:
    paths = sys.argv[1:]
    if not paths:
        print(__doc__)
        sys.exit(2)
    failed = False
    for p in paths:
        for line in problems(Path(p).read_text()):
            print(f"{p}: {line}")
            failed = True
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

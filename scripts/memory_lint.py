#!/usr/bin/env python3
"""Lint a dump of the project memory (ADR 0023, docs/process/memory.md).

Memory lives behind the memory tools, not on disk: the weeding thread reads every note into a
scratch folder (one .md file per note, same relative path, index as MEMORY.md) and runs this.

Usage: python scripts/memory_lint.py <folder> [--today YYYY-MM-DD]
Prints one `MEM  <KIND>  <file>:<line>  <text>` line per problem, or OK. Exit 1 when any is found.
Kinds: TOO-BIG, NO-FRONT-MATTER, NOT-A-POINTER, STATE, HEDGE, EXPIRED, UNLISTED.
`archive/` is history and is skipped. In the index, lines under a `## Always` (or `## Rules`) heading are the
owner's rules summary and need no pointer; rename that heading and every rule line becomes NOT-A-POINTER.
"""
import re
import sys
import time
from pathlib import Path

NOTE_LIMIT = 4096
INDEX_LIMIT = 3500
INDEX = "MEMORY.md"
RULES_SECTION = re.compile(r"^##\s+(always|rules)\b", re.I)
POINTER = re.compile(r"(?<![\w.])/[\w./-]+\.md\b")
# Live state that a later thread would believe without checking (read it from GitHub instead).
STATE = re.compile(
    r"\b(awaiting|waits? (?:for|on) (?:his|her|their|the owner's|an?) (?:answer|reply|card|pick|yes)"
    r"|in progress|not (?:yet )?merged|still open|is open|currently (?:open|running|blocked)"
    r"|pending (?:review|merge|card|answer))\b", re.I)
HEDGE = re.compile(r"\b(may be (?:outdated|stale)|possibly stale|provisional|might be out of date|unverified as of)\b", re.I)
UNTIL = re.compile(r"\b(?:until|till|paused until|due|by)\s+(\d{4}-\d{2}-\d{2})\b", re.I)
ENDED = re.compile(r"\b(ended|expired)\b", re.I)  # a rule past its date is rewritten as "ended <date>"


def lint(files: dict[str, str], today: str) -> list[str]:
    """`files` maps a note's path (relative, e.g. 'sc-radio.md', 'MEMORY.md') to its text."""
    out = []
    notes = {p: t for p, t in files.items() if not p.startswith("archive/")}
    index = notes.get(INDEX, "")
    for path in sorted(notes):
        text = notes[path]
        size = len(text.encode())
        limit = INDEX_LIMIT if path == INDEX else NOTE_LIMIT
        if size > limit:
            out.append(f"MEM  TOO-BIG  {path}  {size} bytes, limit {limit}: move history to archive/")
        if path != INDEX and not re.match(r"---\s*\nname:.+\ndescription:.+\n---", text):
            out.append(f"MEM  NO-FRONT-MATTER  {path}  needs name and description")
        if path != INDEX and f"/{path}" not in index:
            out.append(f"MEM  UNLISTED  {path}  the index has no pointer to it")
        in_rules = False
        for n, line in enumerate(text.splitlines(), 1):
            if line.startswith("## "):
                in_rules = bool(RULES_SECTION.match(line))
            body = line.strip()
            if not body or body.startswith(("#", "---", "name:", "description:")):
                continue
            show = body[:90]
            if path == INDEX and body.startswith("- ") and not in_rules and not POINTER.search(body):
                out.append(f"MEM  NOT-A-POINTER  {path}:{n}  {show}")
            if STATE.search(body):
                out.append(f"MEM  STATE  {path}:{n}  {show}")
            if HEDGE.search(body):
                out.append(f"MEM  HEDGE  {path}:{n}  {show}")
            for date in UNTIL.findall(body):
                if date < today and not ENDED.search(body):
                    out.append(f"MEM  EXPIRED  {path}:{n}  {date} has passed: {show}")
    return out


def read(folder: Path) -> dict[str, str]:
    return {p.relative_to(folder).as_posix(): p.read_text(errors="replace")
            for p in sorted(folder.rglob("*.md")) if p.is_file()}


def main() -> None:
    args = sys.argv[1:]
    today = time.strftime("%Y-%m-%d", time.gmtime())
    if "--today" in args:
        i = args.index("--today")
        today = args[i + 1]
        del args[i:i + 2]
    if len(args) != 1 or not Path(args[0]).is_dir():
        print(__doc__)
        sys.exit(2)
    lines = lint(read(Path(args[0])), today)
    print("\n".join(lines) or "OK  memory follows docs/process/memory.md")
    sys.exit(1 if lines else 0)


if __name__ == "__main__":
    main()

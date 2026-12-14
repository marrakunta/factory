#!/usr/bin/env python3
"""CI check: fleet.md stays short, and every file the process names exists.

Usage: python scripts/check_fleet.py   (run from the repo root)
"""
import re
import sys
from pathlib import Path

MAX_FLEET_BYTES = 6000
# Factory paths only; product paths such as docs/primitives.yaml live in the product repo.
NAMED = re.compile(r"`(?:factory/)?((?:docs/process|scripts|skills|agents|templates)/[\w./-]+\.(?:md|py|sh|yaml))")


def problems(root: Path) -> list[str]:
    out = []
    fleet = root / "fleet.md"
    size = len(fleet.read_bytes())
    if size > MAX_FLEET_BYTES:
        out.append(f"fleet.md is {size} bytes, limit {MAX_FLEET_BYTES}: move detail to docs/process/")
    for doc in [fleet, *root.glob("agents/*.md"), *root.glob("skills/*.md"), *root.glob("docs/process/*.md")]:
        for name in NAMED.findall(doc.read_text()):
            if not (root / name).exists():
                out.append(f"{doc.relative_to(root)} names {name}, which does not exist")
    for worker in root.glob("agents/*.md"):
        text = worker.read_text()
        if "fleet.md" in text and "do not read `fleet.md`" not in text.lower():
            out.append(f"{worker.relative_to(root)} must be self-contained: it should not send workers to fleet.md")
    return out


def main() -> None:
    found = problems(Path(__file__).resolve().parent.parent)
    for p in found:
        print(p)
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()

"""Tests for memory_lint.py (ADR 0023). Run: python -m unittest discover -s tests"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import memory_lint  # noqa: E402

FM = "---\nname: n\ndescription: d\n---\n"
INDEX = """# project
## Always (details: /owner-rules.md)
- Russian, informal.
- Fable paused until 2026-12-28.
## By subject
- SC Radio: /sc-radio.md
- Owner rules: /owner-rules.md
"""


def kinds(lines):
    return sorted(line.split()[1] for line in lines)


class MemoryLintTest(unittest.TestCase):
    def test_clean_memory_passes(self):
        files = {"MEMORY.md": INDEX, "sc-radio.md": FM + "- Stand host lives in projects.yaml (12-14).\n",
                 "owner-rules.md": FM + "- Russian (12-14).\n"}
        self.assertEqual(memory_lint.lint(files, "2026-12-25"), [])

    def test_expired_rule_until_rewritten_as_ended(self):
        files = {"MEMORY.md": INDEX, "sc-radio.md": FM, "owner-rules.md": FM}
        self.assertEqual(kinds(memory_lint.lint(files, "2026-12-29")), ["EXPIRED"])
        ended = INDEX.replace("paused until 2026-12-28.", "paused until 2026-12-28, ended 2026-12-28.")
        self.assertEqual(memory_lint.lint(dict(files, **{"MEMORY.md": ended}), "2026-12-29"), [])

    def test_live_state_and_hedges_are_flagged(self):
        note = FM + "- Mock-up sent, awaiting his reaction.\n- PR #75 is open.\n- Line may be outdated.\n"
        files = {"MEMORY.md": INDEX, "sc-radio.md": note, "owner-rules.md": FM}
        self.assertEqual(kinds(memory_lint.lint(files, "2026-12-25")), ["HEDGE", "STATE", "STATE"])

    def test_index_lines_outside_rules_must_point(self):
        index = INDEX + "- Active products: SC Radio and Ableton.\n"
        files = {"MEMORY.md": index, "sc-radio.md": FM, "owner-rules.md": FM}
        self.assertEqual(kinds(memory_lint.lint(files, "2026-12-25")), ["NOT-A-POINTER"])

    def test_size_front_matter_unlisted_and_archive_skipped(self):
        files = {"MEMORY.md": INDEX, "sc-radio.md": FM + "x" * 4100, "owner-rules.md": "no front matter\n",
                 "stray.md": FM, "archive/old.md": "awaiting everything, may be outdated\n"}
        self.assertEqual(kinds(memory_lint.lint(files, "2026-12-25")), ["NO-FRONT-MATTER", "TOO-BIG", "UNLISTED"])

    def test_reads_a_folder_dump(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "archive").mkdir()
            (root / "MEMORY.md").write_text(INDEX)
            (root / "sc-radio.md").write_text(FM)
            (root / "owner-rules.md").write_text(FM)
            (root / "archive" / "x.md").write_text("awaiting")
            self.assertEqual(memory_lint.lint(memory_lint.read(root), "2026-12-25"), [])


if __name__ == "__main__":
    unittest.main()

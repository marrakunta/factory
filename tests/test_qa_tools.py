"""Tests for the QA tools in templates/qa/tools and the QA brief helpers."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "templates" / "qa" / "tools"))
sys.path.insert(0, str(ROOT / "scripts"))

import guard  # noqa: E402
import test_smells  # noqa: E402
import trace  # noqa: E402
from brief import scenario_ids_full, task_row  # noqa: E402

SPEC = """# Spec 001: X

## 3. Acceptance scenarios
- **A1** (§2.1) WHEN a THEN b.
- **A2** _(Quoted text superseded by spec 002 §2.1.)_ WHEN c THEN d.
- **A3** (deprecated) WHEN e THEN f.
- **A10b** (§2.3) WHEN g THEN h.

## 4. Primitives touched
- **A9** not a scenario
"""


class TraceTest(unittest.TestCase):
    def tree(self, tests: str, pending: str = "") -> Path:
        d = Path(tempfile.mkdtemp())
        (d / "specs").mkdir()
        (d / "specs" / "001-x.md").write_text(SPEC)
        (d / "qa" / "acceptance").mkdir(parents=True)
        (d / "qa" / "acceptance" / "a.qa.ts").write_text(tests)
        (d / "qa" / "pending.txt").write_text(pending)
        return d

    def test_states_and_retired(self):
        d = self.tree('test("@S001-A1 x", ...)\ntest("@S001-A10b y", ...)', "S001-A10b  # lane T2\n")
        rows, errors = trace.report(d, None)
        self.assertEqual(errors, [])
        self.assertEqual({r["id"]: r["state"] for r in rows},
                         {"S001-A1": "live", "S001-A2": "missing", "S001-A10b": "pending"})

    def test_unknown_tag_and_orphan_pending_are_errors(self):
        d = self.tree('test("@S001-A3 retired", ...)', "S001-A2\n")
        _, errors = trace.report(d, None)
        self.assertEqual(len(errors), 2)


class GuardTest(unittest.TestCase):
    def test_lane_pr_cannot_touch_qa(self):
        self.assertEqual(guard.problems(["web/a.ts"], set(), True), [])
        self.assertEqual(len(guard.problems(["web/a.ts", "qa/acceptance/a.qa.ts"], set(), True)), 1)
        self.assertEqual(len(guard.problems([".github/workflows/qa.yml"], {"risk:low"}, True)), 1)

    def test_lane_pr_may_only_delete_pending_lines(self):
        self.assertEqual(guard.problems(["qa/pending.txt"], set(), True), [])
        self.assertEqual(len(guard.problems(["qa/pending.txt"], set(), False)), 1)

    def test_qa_pr_cannot_touch_product(self):
        self.assertEqual(guard.problems(["qa/acceptance/a.qa.ts", "qa/pending.txt"], {"qa"}, False), [])
        self.assertEqual(len(guard.problems(["qa/x.qa.ts", "web/src/a.ts"], {"qa"}, False)), 1)

    def test_tooling_label_is_exempt(self):
        self.assertEqual(guard.problems(["qa/tools/guard.py", "package.json"], {"qa-tooling"}, False), [])


class SmellsTest(unittest.TestCase):
    def kinds(self, src: str) -> list[str]:
        return [k for _, k, _ in test_smells.check_source("x.test.ts", src)]

    def test_clean(self):
        self.assertEqual(self.kinds('it("adds", () => { expect(add(1, 2)).toBe(3); });'), [])

    def test_no_assert(self):
        self.assertEqual(self.kinds('it("runs", () => { add(1, 2); });'), ["no-assert"])

    def test_tautologies(self):
        self.assertIn("tautology", self.kinds('it("t", () => { expect(true).toBe(true); });'))
        self.assertIn("tautology", self.kinds('it("t", () => { const a = f(); expect(a).toEqual(a); });'))

    def test_snapshot_only_and_weak(self):
        self.assertEqual(self.kinds('it("s", () => { expect(render()).toMatchSnapshot(); });'), ["snapshot-only"])
        self.assertEqual(self.kinds('it("w", () => { expect(f()).toBeDefined(); });'), ["weak-only"])

    def test_skips_need_an_issue(self):
        self.assertEqual(self.kinds('it.skip("later", () => {});'), ["skipped"])
        self.assertEqual(self.kinds('it.skip("later, see #12", () => {});'), [])

    def test_parens_in_strings_do_not_confuse_blocks(self):
        src = 'it("a (b", () => { expect(f(")")).toBe(1); });\nit("c", () => { g(); });'
        self.assertEqual(self.kinds(src), ["no-assert"])

    def test_over_mocked(self):
        self.assertIn("over-mocked", [k for _, k, _ in test_smells.check_source(
            "store.test.ts", 'vi.mock("./store");\nit("x", () => { expect(1 + f()).toBe(2); });')])


class BriefScenarioTest(unittest.TestCase):
    def test_ranges_and_suffixes(self):
        self.assertEqual(scenario_ids_full("§2.16-2.17, A10, A10b, A16-A20, A19b"),
                         ["A10", "A10b", "A16", "A17", "A18", "A19", "A20", "A19b"])

    def test_task_row(self):
        md = "| T2a Client | A1 | x |\n| T2b Sync | A10, A16-A18 | y |"
        self.assertEqual(scenario_ids_full(task_row(md, "T2b")), ["A10", "A16", "A17", "A18"])


if __name__ == "__main__":
    unittest.main()

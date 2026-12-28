"""Tests for the QA tools in templates/qa/tools and the QA brief helpers."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "templates" / "qa" / "tools"))
sys.path.insert(0, str(ROOT / "scripts"))

import guard  # noqa: E402
import test_smells  # noqa: E402
import mutate_changed  # noqa: E402
import trace  # noqa: E402
import ci_scope  # noqa: E402
import flip_check  # noqa: E402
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
        d = self.tree('test("@S001-A1 x", () => {})\ntest("@S001-A10b y", () => {})', "S001-A10b  # lane T2\n")
        rows, errors = trace.report(d, None)
        self.assertEqual(errors, [])
        self.assertEqual({r["id"]: r["state"] for r in rows},
                         {"S001-A1": "live", "S001-A2": "missing", "S001-A10b": "pending"})

    def test_only_titles_of_running_tests_count(self):
        d = self.tree('// @S001-A1 in a comment\ntest.skip("@S001-A10b later #3", () => {});\nit("checks @S001-A2", () => {});')
        rows, _ = trace.report(d, None)
        self.assertEqual({r["id"]: r["state"] for r in rows},
                         {"S001-A1": "missing", "S001-A2": "live", "S001-A10b": "missing"})

    def test_sim_tests_count_as_live(self):
        d = self.tree('test("@S001-A1 x", () => {})')
        (d / "qa" / "sim").mkdir()
        (d / "qa" / "sim" / "drift.sim.ts").write_text('it("@S001-A2 p95 under 400 ms (seeds 1-4)", () => {})')
        rows, errors = trace.report(d, None)
        self.assertEqual(errors, [])
        self.assertEqual({r["id"]: r["state"] for r in rows}["S001-A2"], "live")
        self.assertIn("qa/sim/drift.sim.ts", trace.qa_tags(d)["S001-A2"])
        (d / "qa" / "sim" / "drift.sim.ts").write_text('it.fails("@S001-A2 expected to fail", () => {})')
        self.assertNotIn("S001-A2", trace.qa_tags(d))

    def test_unknown_tag_and_orphan_pending_are_errors(self):
        d = self.tree('test("@S001-A3 retired", () => {})', "S001-A2\n")
        _, errors = trace.report(d, None)
        self.assertEqual(len(errors), 2)


    def test_retired_scenario_parked_in_pending_is_not_an_error(self):
        d = self.tree('test("@S001-A3 retired by a spec change", () => {})', "S001-A3  # superseded by spec 002\n")
        _, errors = trace.report(d, None)
        self.assertEqual(errors, [])


    def test_parked_live_scenario_is_listed(self):
        d = self.tree('test("@S001-A1 x", () => {})', "S001-A1  # parked: superseded by spec 004 §2.3\nS001-A10b  # lane T2\n")
        self.assertEqual(trace.parked(d), ["S001-A1"])


    def test_known_bug_needs_a_tagged_test(self):
        d = self.tree('test("@S001-A1 x @bug57", () => {})', "")
        (d / "qa" / "known-bugs.txt").write_text("# h\n57  # x\n58  # gone\n")
        _, errors = trace.report(d, None)
        self.assertEqual(errors, ["qa/known-bugs.txt names #58, but no running QA test title carries @bug58"])


class GuardTest(unittest.TestCase):
    def test_lane_pr_cannot_touch_qa(self):
        self.assertEqual(guard.problems(["web/a.ts"], set(), True), [])
        self.assertEqual(len(guard.problems([".github/workflows/qa.yml"], {"risk:low"}, True)), 1)
        self.assertEqual(len(guard.problems(["qa/mutation.json"], set(), True)), 1)

    def test_qa_tests_ride_in_any_lane_pr_in_their_own_commits(self):  # ADR 0020 D3
        files = ["web/a.ts", "qa/acceptance/a.qa.ts", "qa/sim/a.sim.ts"]
        for labels in (set(), {"tweak"}, {"risk:medium"}):
            self.assertEqual(guard.problems(files, labels, True), [])
        self.assertEqual(len(guard.problems(["qa/tools/trace.py"], {"tweak"}, True)), 1)  # tools stay qa-tooling
        ok = [("a" * 40, ["web/a.ts", "specs/006-x.md"]), ("b" * 40, ["qa/acceptance/a.qa.ts"])]
        self.assertEqual(guard.mixed_commits(ok), [])
        mixed = [("c" * 40, ["web/a.ts", "qa/acceptance/a.qa.ts"])]
        self.assertEqual(len(guard.mixed_commits(mixed)), 1)

    def test_remark_row_rides_with_its_check_in_any_pr(self):  # ADR 0024
        rows = ["qa/remarks.md", "qa/review-items.md"]
        self.assertEqual(guard.problems(rows + ["web/a.ts"], set(), True), [])  # lane PR
        self.assertEqual(guard.problems(rows + ["qa/acceptance/a.qa.ts"], {"qa"}, True), [])  # QA PR
        self.assertEqual(len(guard.problems(rows + ["qa/tools/trace.py"], set(), True)), 1)  # tools stay closed
        tweak = [("a" * 40, ["qa/acceptance/a.qa.ts", "qa/remarks.md"]), ("b" * 40, ["web/a.ts", "qa/remarks.md"])]
        self.assertEqual(guard.mixed_commits(tweak), [])
        self.assertEqual(len(guard.mixed_commits([("c" * 40, ["web/a.ts", "qa/acceptance/a.qa.ts", "qa/remarks.md"])])), 1)

    def test_remarks_lists_only_grow_outside_qa_tooling(self):
        f = guard.remark_removals
        old = ["| 2026-12-21 | «кнопка непонятная» | open |", "|---|---|---|", "| Date | Remark | Check |", ""]
        new = ["| 2026-12-21 | «кнопка непонятная» | test @S011-A4 |"]
        self.assertEqual(f("qa/remarks.md", old, new), [])  # open row upgraded to its check
        self.assertEqual(len(f("qa/remarks.md", old, [])), 1)  # open row deleted: refused
        self.assertEqual(len(f("qa/remarks.md", new, [])), 1)  # checked row deleted: refused
        timed = ["| 2026-12-22 14:04 | «текст обрезан» | test @S011-A4 |"]
        self.assertEqual(len(f("qa/remarks.md", timed, [])), 1)  # a date with a time is still a remark
        self.assertEqual(len(f("qa/review-items.md", ["- No text is cut at 360 px"], [])), 1)
        self.assertEqual(len(f("qa/review-items.md", ["-- a line that starts with dashes"], [])), 1)

    def test_lane_may_park_only_a_scenario_its_spec_diff_changes(self):
        f = guard.pending_additions
        changed = {"S002-A12"}
        self.assertEqual(f(["S002-A12  # parked: superseded by spec 004 §2.3", "# note", ""], changed), [])
        self.assertIn("changes, retires or removes", f(["S002-A11  # parked: x"], changed)[0])  # same spec, unchanged scenario
        self.assertIn("changes, retires or removes", f(["S001-A3  # parked: flaky"], changed)[0])
        self.assertIn("# parked:", f(["S002-A12"], changed)[0])
        self.assertIn("# parked:", f(["S002-A12  # superseded"], changed)[0])
        self.assertIn("# parked:", f(["S002-A12  # parked:  "], changed)[0])
        self.assertIn("not one scenario tag", f(["S002-A12 S002-A13 # parked: x"], changed)[0])

    def test_known_bugs_only_qa_adds_and_no_new_test_fail(self):
        self.assertEqual(guard.known_bug_additions(["# header", ""]), [])
        self.assertEqual(len(guard.known_bug_additions(["57  # bubble"])), 1)
        self.assertEqual(guard.zone("qa/known-bugs.txt"), "bugs")
        self.assertEqual(guard.problems(["qa/known-bugs.txt"], set(), True), [])  # a fix PR deletes its line
        out = guard.fail_mark_problems([("qa/acceptance/a.qa.ts", 'test.fail("@S004-A3 x", async () => {'),
                                        ("qa/acceptance/a.qa.ts", "  test.fail(isBug, 'why');"),
                                        ("e2e/a.spec.ts", 'test.fail("x")')])
        self.assertEqual(len(out), 2)

    def test_changed_scenarios_compares_base_and_head(self):
        import subprocess
        spec = "# s\n## 3. Acceptance scenarios\n- **A1** WHEN a THEN b.\n- **A2** WHEN c THEN d.\n- **A3** WHEN e THEN f.\n## 4. x\n"
        with tempfile.TemporaryDirectory() as d:
            run = lambda *c: subprocess.run(c, cwd=d, check=True, capture_output=True)  # noqa: E731
            run("git", "init", "-q"); run("git", "config", "user.email", "t@t"); run("git", "config", "user.name", "t")
            (Path(d) / "specs").mkdir()
            (Path(d) / "specs/002-x.md").write_text(spec)
            run("git", "add", "."); run("git", "commit", "-qm", "base")
            head = spec.replace("WHEN c THEN d.", "WHEN c THEN e.").replace("- **A3** WHEN", "- **A3** (deprecated) WHEN") + "tail edit\n"
            (Path(d) / "specs/002-x.md").write_text(head)
            (Path(d) / "specs/004-new.md").write_text(spec)
            run("git", "add", "."); run("git", "commit", "-qm", "head")
            cwd = Path.cwd()
            try:
                import os
                os.chdir(d)
                got = guard.changed_scenarios("HEAD~1", ["specs/002-x.md", "specs/004-new.md", "web/a.ts"], Path(d))
            finally:
                os.chdir(cwd)
        self.assertEqual(got, {"S002-A2", "S002-A3"})  # reworded and retired; A1 untouched; a new spec parks nothing

    def test_lane_pr_may_only_delete_pending_lines(self):
        self.assertEqual(guard.problems(["qa/pending.txt"], set(), True), [])
        self.assertEqual(len(guard.problems(["qa/pending.txt"], set(), False)), 1)

    def test_qa_pr_touches_only_tests_and_pending(self):
        self.assertEqual(guard.problems(["qa/acceptance/a.qa.ts", "qa/pending.txt"], {"qa"}, False), [])
        self.assertEqual(len(guard.problems(["qa/acceptance/x.qa.ts", "web/src/a.ts"], {"qa"}, False)), 1)
        self.assertEqual(len(guard.problems(["qa/tools/trace.py"], {"qa"}, False)), 1)

    def test_tooling_label_never_covers_tests_or_pending_additions(self):
        self.assertEqual(guard.problems(["qa/tools/guard.py", "package.json"], {"qa-tooling"}, False), [])
        self.assertEqual(len(guard.problems(["qa/acceptance/a.qa.ts"], {"qa-tooling"}, True)), 1)
        self.assertEqual(len(guard.problems(["qa/pending.txt"], {"qa-tooling"}, False)), 1)
        self.assertIn("a PR cannot be both qa and qa-tooling", guard.problems(["qa/x"], {"qa", "qa-tooling"}, True))

    def test_black_box_imports(self):
        d = Path(tempfile.mkdtemp())
        (d / "qa" / "acceptance").mkdir(parents=True)
        (d / "qa" / "acceptance" / "ok.qa.ts").write_text(
            'import { test } from "@playwright/test";\nimport type { Snapshot } from "../../shared/protocol.js";\n'
            'import { readFileSync } from "node:fs";\nimport { twoBrowsers } from "./helpers.js";\n')
        self.assertEqual(guard.import_problems(d), [])
        (d / "qa" / "acceptance" / "bad.qa.ts").write_text(
            'import { SyncEngine } from "../../web/src/sync/SyncEngine.js";\nconst m = await import("../../server/src/hub.js");\n')
        self.assertEqual(len(guard.import_problems(d)), 2)

    def test_sim_scenarios_are_qa_tests_with_their_own_imports(self):
        self.assertEqual(guard.zone("qa/sim/drift.sim.ts"), "tests")
        self.assertEqual(len(guard.problems(["qa/sim/drift.sim.ts"], {"qa-tooling"}, True)), 1)
        self.assertEqual(guard.problems(["qa/sim/drift.sim.ts"], {"qa"}, True), [])
        d = Path(tempfile.mkdtemp())
        (d / "qa" / "sim").mkdir(parents=True)
        (d / "qa" / "sim" / "ok.sim.ts").write_text(
            'import { describe, expect, it } from "vitest";\nimport { World } from "../../sim/world.js";\n'
            'import type { Snapshot } from "../../shared/protocol.js";\nimport { seeds } from "./seeds.js";\n')
        self.assertEqual(guard.import_problems(d), [])
        (d / "qa" / "sim" / "bad.sim.ts").write_text(
            'import { SyncEngine } from "../../web/src/sync/SyncEngine.js";\nimport { test } from "@playwright/test";\n')
        self.assertEqual(len(guard.import_problems(d)), 2)
        # A browser test still may not import the harness.
        (d / "qa" / "acceptance").mkdir(parents=True)
        (d / "qa" / "acceptance" / "a.qa.ts").write_text('import { World } from "../../sim/world.js";\n')
        self.assertEqual(len(guard.import_problems(d)), 3)
        # `..` is resolved before the folder check.
        (d / "qa" / "sim" / "sneaky.sim.ts").write_text(
            'import { a } from "../../sim/../server/src/hub.js";\nimport { b } from "./../../server/src/hub.js";\n')
        self.assertEqual(len(guard.import_problems(d)), 5)
        self.assertEqual(len(guard.fail_mark_problems([("qa/sim/a.sim.ts", 'it.fails("@S001-A1 x", () => {})')])), 1)

    def test_stryker_disable_is_refused_outside_qa(self):
        self.assertEqual(len(guard.disable_problems([("web/src/a.ts", "// Stryker disable all"), ("qa/README.md", "Stryker disable")])), 1)
        self.assertEqual(len(guard.disable_problems([("server/app/a.py", "def f():  # pragma: no mutate block"),
                                                     ("server/app/b.py", "x = 1  # pragma:no mutate"),
                                                     ("server/app/c.py", "def f():  # pragma: no cover, no mutate block"),
                                                     ("server/tests/conftest.py", 'if "__mutmut_" in os.environ["MUTANT_UNDER_TEST"]:'),
                                                     ("app/vitest.setup.ts", "if (globalThis.__stryker__) fail()"),
                                                     ("qa/tools/x.py", "MUTANT_UNDER_TEST"),
                                                     ("specs/005-x.md", "STRYKER_ and pragma: no mutate are refused"),
                                                     (".github/workflows/qa.yml", "STRYKER_X: 1")])), 5)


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


class MutationTest(unittest.TestCase):
    CONF = {"mutate": ["server/src/*.ts", "web/src/sync/*.ts"], "exclude": ["server/src/main.ts"]}

    def test_targets_and_escaped_logic(self):
        files = ["server/src/hub.ts", "server/src/main.ts", "web/src/ui/App.tsx", "web/src/lib/clock.ts",
                 "server/test/hub.test.ts", "qa/acceptance/a.qa.ts", "README.md"]
        self.assertEqual(mutate_changed.targets(files, self.CONF), ["server/src/hub.ts"])
        self.assertEqual(mutate_changed.unmatched(files, self.CONF), ["web/src/lib/clock.ts", "web/src/ui/App.tsx"])

    def test_changed_line_ranges(self):
        diff = "\n".join(["@@ -68,0 +69,2 @@ x", "@@ -91,0 +94,6 @@", "@@ -366 +386,33 @@", "@@ -919,3 +1002,2 @@",
                          "@@ -934 +1017 @@", "@@ -10,2 +12,0 @@", "+@@ not a hunk"])
        self.assertEqual(mutate_changed.hunk_ranges(diff),
                         [(12, 13), (69, 70), (94, 99), (386, 418), (1002, 1003), (1017, 1017)])
        self.assertEqual(mutate_changed.merge([(1, 2), (5, 6), (20, 21)]), [(1, 6), (20, 21)])  # gap of 2 merges

    def test_python_functions_on_changed_lines(self):
        src = "import os\nX = 1\n\ndef a():\n    return 1\n\nasync def b():\n    return 2\n\n" \
              "class C:\n    def m(self):\n        return 3\n\n    def n(self):\n        return 4\n"
        f = mutate_changed.py_functions
        self.assertEqual(f(src, [(5, 5)]), ["x_a"])
        self.assertEqual(f(src, [(8, 12)]), ["x_b", "xǁCǁm"])
        self.assertEqual(f(src, [(1, 2)]), [])  # imports and constants: nothing mutmut mutates
        self.assertEqual(f(src, [(15, 15)]), ["xǁCǁn"])
        self.assertEqual(f("@cache\ndef d():\n    return 1\n", [(1, 1)]), ["x_d"])  # a decorator line

    def test_python_targets_modules_and_status_counts(self):
        conf = {"mutate": [], "python": {"dir": "server", "mutate": ["server/app/*.py", "server/app/providers/*.py"],
                                        "exclude": ["server/app/main.py"]}}
        files = ["server/app/chat.py", "server/app/main.py", "server/app/providers/fake.py", "server/tests/test_chat.py", "server/app/__init__.py"]
        self.assertEqual(mutate_changed.py_targets(files, conf),
                         ["server/app/__init__.py", "server/app/chat.py", "server/app/providers/fake.py"])
        self.assertEqual(mutate_changed.unmatched(files, conf), [])
        self.assertEqual(mutate_changed.py_module("server/app/providers/fake.py", "server"), "app.providers.fake")
        self.assertEqual(mutate_changed.py_module("server/app/__init__.py", "server"), "app")
        counts = mutate_changed.py_counts({"a": 1, "b": 3, "c": 0, "d": None, "e": 36, "f": 34, "g": 35, "h": 2, "i": -11, "j": 5})
        self.assertEqual(counts, {"Killed": 2, "Survived": 5, "NoCoverage": 2, "Timeout": 1})
        self.assertIsNone(mutate_changed.file_pct({}))  # no mutants: not scored, reported

    def test_mutmut_config_belongs_to_qa(self):
        d = Path(tempfile.mkdtemp())
        (d / "pyproject.toml").write_text('[tool.mutmut]\nsource_paths = ["app/"]\n')
        py = {"dir": str(d), "config": {"source_paths": ["app/"]}}
        mutate_changed.check_mutmut_config(py)
        (d / "pyproject.toml").write_text('[tool.mutmut]\nsource_paths = ["app/"]\nmutate_only_covered_lines = true\n')
        with self.assertRaises(SystemExit):
            mutate_changed.check_mutmut_config(py)
        (d / "pyproject.toml").write_text('[tool.mutmut]\nsource_paths = ["app/"]\n')
        (d / "setup.cfg").write_text("[mutmut]\nx=1\n")
        with self.assertRaises(SystemExit):
            mutate_changed.check_mutmut_config(py)

    def test_per_file_scores(self):
        d = Path(tempfile.mkdtemp()) / "m.json"
        d.write_text('{"files": {"a.ts": {"mutants": [{"status": "Killed"}, {"status": "Killed"}]},'
                     ' "b.ts": {"mutants": [{"status": "Survived"}, {"status": "NoCoverage"}, {"status": "Timeout"}]}}}')
        total, _, per_file = mutate_changed.score(d)
        self.assertEqual(round(total), 60)
        self.assertEqual({k: round(v) for k, v in per_file.items()}, {"a.ts": 100, "b.ts": 33})


class BootstrapSeedsQaTest(unittest.TestCase):
    def test_new_product_gets_qa_tooling_and_workflows(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / "p"
            subprocess.run(["bash", str(ROOT / "scripts" / "bootstrap_product.sh"), str(dest), "p"],
                           check=True, capture_output=True)
            for f in ["qa/tools/guard.py", "qa/tools/trace.py", "qa/mutation.json", "qa/pending.txt",
                      "qa/qa.mk", "qa/vitest.qa.config.ts", "qa/sim/README.md",
                      ".github/workflows/qa.yml", ".github/workflows/qa-guard.yml",
                      ".github/workflows/qa-mutation-full.yml"]:
                self.assertTrue((dest / f).exists(), f)
            self.assertNotIn("{{WORKDIR}}", (dest / ".github/workflows/qa.yml").read_text())


class BriefScenarioTest(unittest.TestCase):
    def test_ranges_and_suffixes(self):
        self.assertEqual(scenario_ids_full("§2.16-2.17, A10, A10b, A16-A20, A19b"),
                         ["A10", "A10b", "A16", "A17", "A18", "A19", "A20", "A19b"])

    def test_range_ending_in_a_suffix_keeps_the_middle(self):
        self.assertEqual(scenario_ids_full("A9-A11b"), ["A9", "A10", "A11", "A11b"])

    def test_task_row(self):
        md = "| T2a Client | A1 | x |\n| T2b Sync | A10, A16-A18 | y |"
        self.assertEqual(scenario_ids_full(task_row(md, "T2b")), ["A10", "A16", "A17", "A18"])


if __name__ == "__main__":
    unittest.main()


class FlipCheckTest(unittest.TestCase):
    def test_flip_line(self):
        f = flip_check.flip_line
        self.assertEqual(f("  expect(x).toBe(3);"), "  expect(x).not.toBe(3);")
        self.assertEqual(f("  await expect(page.getByRole('button', { name: 'Go' })).toBeVisible();"),
                         "  await expect(page.getByRole('button', { name: 'Go' })).not.toBeVisible();")
        self.assertEqual(f("  expect(a).not.toEqual(b)"), "  expect(a).toEqual(b)")
        self.assertEqual(f("  await expect.poll(() => n()).toBe(2)"), "  await expect.poll(() => n()).not.toBe(2)")
        self.assertIsNone(f("  const x = 1;"))
        self.assertIsNone(f("  await expect("))

    def test_enclosing_test_and_report_walk(self):
        lines = ['import x;\n', 'test("@S1-A1 a", async () => {\n', '  expect(1).toBe(1);\n', '});\n',
                 'test.fail("@S1-A2 b", async () => {\n', '  await expect(p).toBeVisible();\n']
        self.assertEqual(flip_check.enclosing_test(lines, 3), 2)
        self.assertEqual(flip_check.enclosing_test(lines, 6), 5)
        self.assertIsNone(flip_check.enclosing_test(lines, 1))
        tree = {"file": "a.1.flip.qa.ts", "specs": [{"title": "t1", "line": 2}],
                "suites": [{"title": "d", "specs": [{"title": "t2", "line": 9}]}]}
        self.assertEqual([(f, sp["line"]) for f, sp in flip_check.specs(tree)],
                         [("a.1.flip.qa.ts", 2), ("a.1.flip.qa.ts", 9)])


class CiScopeTest(unittest.TestCase):
    def test_docs_only(self):
        self.assertTrue(ci_scope.docs_only(["README.md", "docs/adr/0001.md", "specs/003-x.md", "docs/design/a.png"]))
        self.assertFalse(ci_scope.docs_only(["README.md", "web/src/App.tsx"]))
        self.assertFalse(ci_scope.docs_only(["Makefile"]))
        self.assertFalse(ci_scope.docs_only([]))

    def test_markdown_outside_doc_folders_runs_everything(self):
        # factory#18 review: a .md the product reads at runtime is code, not docs.
        self.assertFalse(ci_scope.docs_only(["app/x.md"]))
        self.assertFalse(ci_scope.docs_only(["server/app/prompts/system.md"]))
        self.assertTrue(ci_scope.docs_only(["REPORT.md", ".github/pull_request_template.md", "LICENSE"]))

    def test_latest_conclusion(self):
        runs = [{"name": "qa-acceptance", "conclusion": "failure", "started_at": "1", "id": 1},
                {"name": "qa-acceptance", "conclusion": "success", "started_at": "2", "id": 2},
                {"name": "verify", "conclusion": "failure", "started_at": "3", "id": 3}]
        self.assertEqual(ci_scope.latest_conclusion(runs, "qa-acceptance"), "success")
        self.assertIsNone(ci_scope.latest_conclusion(runs, "other"))


class GuardFlipTest(unittest.TestCase):
    def test_flip_copy_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "qa/acceptance").mkdir(parents=True)
            (root / "qa/acceptance/a.flip.qa.ts").write_text("x")
            out = guard.flip_problems(["qa/acceptance/a.flip.qa.ts", "qa/acceptance/gone.flip.qa.ts"], root)
            self.assertEqual(len(out), 1)
            self.assertIn("a.flip.qa.ts", out[0])


class GuardOnRealCommitsTest(unittest.TestCase):
    """The whole script on a throwaway repo: what CI sees for a lane PR (ADR 0020 D3)."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q", "-b", "main")
        self.commit({"web/a.ts": "a\n", "qa/acceptance/a.qa.ts": "one\ntwo\nthree\n"})
        self.git("checkout", "-q", "-b", "lane")

    def git(self, *args: str) -> None:
        subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *args],
                       cwd=self.root, check=True, capture_output=True)

    def commit(self, files: dict[str, str]) -> None:
        for name, text in files.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text)
        self.git("add", "-A")
        self.git("commit", "-qm", "c")

    def guard(self, labels: str = "risk:medium") -> tuple[int, str]:
        p = subprocess.run([sys.executable, guard.__file__, "--base", "main", "--labels", labels],
                           cwd=self.root, capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr

    def test_separate_commits_pass_and_a_mixed_one_fails(self):
        self.commit({"web/a.ts": "b\n"})
        self.commit({"qa/acceptance/b.qa.ts": "new\n"})
        self.assertEqual(self.guard()[0], 0, self.guard()[1])
        self.assertEqual(self.guard("qa-tooling")[0], 1)
        self.commit({"web/a.ts": "c\n", "qa/acceptance/b.qa.ts": "weaker\n"})
        code, out = self.guard()
        self.assertEqual(code, 1)
        self.assertIn("in commits of their own", out)

    def test_moving_a_test_out_of_qa_is_a_mixed_commit(self):
        self.git("mv", "qa/acceptance/a.qa.ts", "web/a.test.ts")
        self.git("commit", "-qm", "move")
        self.assertEqual(self.guard()[0], 1)

    def main_gets_stricter_tests(self):
        self.commit({"web/a.ts": "lane\n"})
        self.git("checkout", "-q", "main")
        self.commit({"qa/acceptance/a.qa.ts": "one\ntwo\nstricter\n", "qa/acceptance/new.qa.ts": "new\n"})
        self.git("checkout", "-q", "lane")

    def test_an_ordinary_merge_of_main_passes(self):
        self.main_gets_stricter_tests()
        self.commit({"qa/acceptance/a.qa.ts": "lane\ntwo\nthree\n"})  # both sides changed the file, no conflict
        self.git("merge", "-q", "--no-edit", "main")
        self.assertEqual(self.guard()[0], 0, self.guard()[1])

    def test_a_merge_cannot_drop_tests(self):  # factory#72 review, cases A and B
        self.main_gets_stricter_tests()
        self.git("branch", "b")
        self.git("merge", "-q", "--no-edit", "-s", "ours", "main")
        code, out = self.guard()
        self.assertEqual(code, 1)
        self.assertIn("changes qa/acceptance/new.qa.ts by hand", out)
        self.assertIn("changes qa/acceptance/a.qa.ts by hand", out)
        self.git("checkout", "-q", "b")
        self.git("merge", "-q", "--no-commit", "main")
        self.git("checkout", "HEAD", "--", "qa/acceptance/a.qa.ts")
        self.git("rm", "-qf", "qa/acceptance/new.qa.ts")
        self.git("commit", "-qm", "merge")
        self.assertEqual(self.guard()[0], 1)

    def test_a_test_deleted_inside_a_merge_is_refused(self):  # case C
        self.commit({"qa/acceptance/b.qa.ts": "b\n"})
        self.git("checkout", "-q", "main")
        self.commit({"web/z.ts": "z\n"})
        self.git("checkout", "-q", "lane")
        self.git("merge", "-q", "--no-commit", "main")
        self.git("rm", "-qf", "qa/acceptance/a.qa.ts")
        self.git("commit", "-qm", "merge")
        self.assertEqual(self.guard()[0], 1)

    def test_conflicting_tests_have_a_way_through(self):
        self.commit({"qa/acceptance/a.qa.ts": "one\ntwo\nlane\n"})
        self.git("checkout", "-q", "main")
        self.commit({"qa/acceptance/a.qa.ts": "one\ntwo\nmain\n"})
        self.git("checkout", "-q", "lane")
        self.git("branch", "by-hand")
        self.git("checkout", "main", "--", "qa/acceptance/a.qa.ts")
        self.git("commit", "-qm", "main's version")
        self.git("merge", "-q", "--no-edit", "main")
        self.commit({"qa/acceptance/a.qa.ts": "one\ntwo\nmain and lane\n"})
        self.assertEqual(self.guard()[0], 0, self.guard()[1])
        self.git("checkout", "-q", "by-hand")
        with self.assertRaises(subprocess.CalledProcessError):
            self.git("merge", "-q", "main")
        self.commit({"qa/acceptance/a.qa.ts": "resolved in the merge\n"})
        self.assertEqual(self.guard()[0], 1)

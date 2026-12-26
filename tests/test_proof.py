"""Tests for proof.py and remarks_check.py (ADR 0022). Run: python -m unittest discover -s tests"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import next_step  # noqa: E402
import proof  # noqa: E402
import remarks_check  # noqa: E402

RAILWAY = {"context": "sc-radio - web", "state": "success", "target_url": "https://railway.com/project/x"}

# The 2026-12-21 failure: phrases#15 was closed without merge while REPORT still listed it in flight.
PHRASES_REPORT = """# phrases: report
## Done since last report
- Lane T4 ([#13](https://github.com/o/phrases/pull/13), G3), follow-ups ([#14](https://github.com/o/phrases/pull/14)).
## In flight
- iOS build fix [#15](https://github.com/o/phrases/pull/15): open since 2026-12-16, no review yet.
## Decided without the owner
- [#99](https://github.com/o/phrases/pull/99) is not checked here.
"""


class ProofTest(unittest.TestCase):
    def test_merged_and_live_is_proof(self):
        pr = {"number": 74, "merged_at": "2026-12-21T21:37:00Z", "merge_commit_sha": "8240f1a99", "state": "closed"}
        ok, line = proof.pr_proof(pr, [RAILWAY])
        self.assertTrue(ok)
        self.assertIn("merged as 8240f1a", line)
        self.assertIn("sc-radio - web success", line)

    def test_closed_without_merge_is_no_proof(self):
        ok, line = proof.pr_proof({"number": 15, "merged_at": None, "state": "closed"}, None)
        self.assertFalse(ok)
        self.assertIn("closed without merge", line)

    def test_failed_deploy_is_no_proof(self):
        st = dict(RAILWAY, state="failure")
        ok, line = proof.pr_proof({"number": 3, "merged_at": "2026-12-21T10:00:00Z", "merge_commit_sha": "abc"}, [st])
        self.assertFalse(ok)
        self.assertIn("deploy FAILED", line)
        ok, line = proof.pr_proof({"number": 3, "merged_at": "2026-12-21T10:00:00Z", "merge_commit_sha": "abc"},
                                  [dict(RAILWAY, state="pending")])
        self.assertFalse(ok)
        self.assertIn("not live yet", line)

    def test_ci_status_with_dash_is_not_a_stand(self):
        ci = {"context": "ci - lint", "state": "failure", "target_url": "https://github.com/o/r/actions/runs/1"}
        self.assertIsNone(proof.deploy_status([ci]))
        ok, line = proof.pr_proof({"number": 3, "merged_at": "2026-12-21T10:00:00Z", "merge_commit_sha": "abc"}, [ci])
        self.assertTrue(ok)
        self.assertIn("no stand deploy status", line)
        self.assertEqual(proof.deploy_status([ci, RAILWAY]), RAILWAY)

    def test_report_drift_catches_closed_pr_in_flight(self):
        states = {13: "merged", 14: "merged", 15: "closed", 99: "closed"}
        lines = proof.drift(PHRASES_REPORT, "o/phrases", lambda r, n: states[n])
        self.assertEqual(lines, ['DRIFT  REPORT "in flight" lists #15, but it is closed without merge'])

    def test_report_drift_catches_merged_subject_and_unmerged_done(self):
        states = {13: "closed", 14: "merged", 15: "merged"}
        lines = proof.drift(PHRASES_REPORT, "o/phrases", lambda r, n: states.get(n))
        self.assertIn('DRIFT  REPORT "done" lists #13, but it is closed without merge', lines)
        self.assertIn('DRIFT  REPORT "in flight" lists #15, but it is merged', lines)

    def test_pr_cited_in_passing_is_not_a_claim(self):
        text = ("## In flight\n- Bugs [#46](https://github.com/o/r/issues/46) still open; spec 007 "
                "([#45](https://github.com/o/r/pull/45)) targeted them.\n")
        self.assertEqual(proof.drift(text, "o/r", lambda r, n: {45: "merged"}.get(n)), [])

    def test_next_step_done_quotes_proof_and_closed_is_not_done(self):
        merged = {"number": 7, "state": "MERGED", "proof": "PROOF  #7 merged as abc1234"}
        self.assertIn("PROOF  #7 merged as abc1234", next_step.decide(merged))
        pending = {"number": 7, "state": "MERGED", "proof": "NO PROOF  #7 merged ..., but stand: x pending: not live yet"}
        self.assertTrue(next_step.decide(pending).startswith("WAIT"))
        failed = {"number": 7, "state": "MERGED", "proof": "NO PROOF  #7 ..., but stand: x failure: deploy FAILED, ..."}
        self.assertTrue(next_step.decide(failed).startswith("ACTION"))
        self.assertIn("NOT done", next_step.decide({"number": 7, "state": "CLOSED"}))


REMARKS = """# Owner remarks
| Date | Remark | Check |
|---|---|---|
| 2026-12-21 | «непонятно, что делает кнопка» | test @S011-A4 |
| 2026-12-22 | «текст обрезан на телефоне» | review: no text is cut at 360 px |
| 2026-12-23 | «опять .env в коммите» | guard: forbid-env-commit |
| 2026-12-24 | «звук играет после проверки» | open |
"""


class RemarksTest(unittest.TestCase):
    def files(self):
        return {"qa/acceptance/host.qa.ts": "test('@S011-A4 the button names its action', ...)",
             "qa/review-items.md": "- No text is cut at 360 px, light and dark\n",
             ".claude/hooks/guard.py": "RULES = ['forbid-env-commit']"}

    def test_all_checks_present_leaves_only_open(self):
        lines = remarks_check.problems(REMARKS, self.files())
        self.assertEqual(lines, ["REMARK  open: 2026-12-24 «звук играет после проверки»: no check yet"])

    def test_missing_test_review_and_guard_are_reported(self):
        lines = remarks_check.problems(REMARKS, {})
        self.assertEqual(sum(" missing:" in line for line in lines), 3)

    def test_colocated_unit_test_carries_the_tag(self):
        files = {**self.files(), "src/drive/rideover.test.ts": "test('@S011-A4 kerbs', ...)"}
        del files["qa/acceptance/host.qa.ts"]
        self.assertFalse(any("@S011-A4" in line for line in remarks_check.problems(REMARKS, files)))
        self.assertFalse(remarks_check.is_test("src/drive/car.ts"))

    def test_tag_in_remarks_file_itself_does_not_count(self):
        lines = remarks_check.problems(REMARKS, {"qa/remarks.md": REMARKS})
        self.assertTrue(any("@S011-A4" in line for line in lines))

    def test_local_checkout(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "qa/acceptance").mkdir(parents=True)
            (root / ".claude/hooks").mkdir(parents=True)
            for path, body in self.files().items():
                (root / path).write_text(body)
            (root / "qa/remarks.md").write_text(REMARKS)
            self.assertEqual(len(remarks_check.local(root)), 1)
            self.assertEqual(remarks_check.local(root / "nothing-here"), [])


if __name__ == "__main__":
    unittest.main()

"""Unit tests for the deterministic process scripts. Run: python -m unittest discover -s tests"""
import sys
import subprocess
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import brief  # noqa: E402
import check_fleet  # noqa: E402
import door_check  # noqa: E402
import next_step  # noqa: E402
import open_lanes  # noqa: E402
import pulse  # noqa: E402

FORM = """## Intent
Closes #7
## Done contract
- Done when: x
## Spec coverage
x
## Risk and door
- Risk: low
- Door: two-way
## Verification
"""


HEAD = "abc1234" + "d" * 33
OLD = "01d5ba1" + "e" * 33  # an earlier commit of the same PR


def pr(**kw):
    base = {"number": 5, "state": "OPEN", "labels": [{"name": "risk:low"}], "repo": "o/r",
            "statusCheckRollup": [{"name": "verify", "status": "COMPLETED", "conclusion": "SUCCESS"}],
            "commits": [{"committedDate": "2026-01-01T09:30:00Z", "sha": OLD}, {"committedDate": "2026-01-01T10:00:00Z", "sha": HEAD}],
            "comments": [], "reviews": [], "headRefName": "b", "headSha": HEAD, "requiredChecks": ["verify"],
            "title": "Lane T1: x", "body": FORM, "changedLines": 100}
    base.update(kw)
    return base


class NextStep(unittest.TestCase):
    def test_only_the_newest_run_of_a_check_counts(self):
        old = {"name": "qa-guard", "status": "COMPLETED", "conclusion": "FAILURE", "id": 1, "startedAt": "2026-01-01T10:00:00Z"}
        new = {"name": "qa-guard", "status": "COMPLETED", "conclusion": "SUCCESS", "id": 2, "startedAt": "2026-01-01T10:05:00Z"}
        ok = {"name": "verify", "status": "COMPLETED", "conclusion": "SUCCESS", "id": 3, "startedAt": "2026-01-01T10:00:00Z"}
        self.assertEqual(next_step.checks_state(pr(statusCheckRollup=[old, new, ok])), ("passed", []))
        self.assertEqual(next_step.checks_state(pr(statusCheckRollup=[new | {"conclusion": "FAILURE"}, old | {"conclusion": "SUCCESS"}, ok])),
                         ("failed", ["qa-guard"]))
        pending = new | {"status": "IN_PROGRESS", "conclusion": None, "id": 4, "startedAt": "2026-01-01T10:09:00Z"}
        self.assertEqual(next_step.checks_state(pr(statusCheckRollup=[old, new, pending, ok]))[0], "pending")

    def test_card_names_every_pr_and_fits_the_label_limit(self):
        out = next_step.card(["marrakunta/unfold#53", "marrakunta/factory#17"])
        self.assertIn("Смержить unfold#53 и factory#17?", out)
        self.assertIn("Да, мержи unfold#53 и factory#17", out)
        many = next_step.card(["o/sc-radio#1", "o/unfold#2", "o/factory#3"], "G4")
        self.assertIn("Да, мержи все 3 PR", many)
        self.assertIn("sc-radio#1, unfold#2, factory#3", many)
        for text in (out, many):
            label = text.split("label '")[1].split("'")[0]
            self.assertLessEqual(len(label.encode()), 40)

    def test_changed_paths_raise_the_risk_label_never_lower_it(self):
        out = next_step.decide(pr(files=[".github/workflows/ci.yml", "src/a.ts"]))
        self.assertTrue(out.startswith("ACTION: PR #5 is labelled risk:low but its changes make it risk:high"), out)
        self.assertIn("CI workflow: .github/workflows/ci.yml", out)
        self.assertIn("labels/risk%3Alow", out)
        self.assertIn("labels[]=risk:high", out)
        self.assertIn("gate G3", out)
        medium = next_step.decide(pr(files=["src/a.ts"]))
        self.assertIn("risk:medium (code change)", medium)
        self.assertNotIn("G3", medium)
        big = next_step.decide(pr(files=["docs/a.md"], changedLines=900))
        self.assertIn("risk:medium (900 changed lines > 400)", big)
        # label at or above the computed tier: no action from the floor
        self.assertNotIn("its changes make it", next_step.decide(pr(files=["docs/a.md", "tests/test_x.py"])))
        self.assertNotIn("its changes make it", next_step.decide(
            pr(files=["docs/a.md"], labels=[{"name": "risk:high"}], body=FORM.replace("Risk: low", "Risk: high"))))
        self.assertNotIn("its changes make it", next_step.decide(pr()))  # no file list (old callers)

    def test_high_risk_gate_prints_the_card(self):
        approved = [{"body": f"Verdict: APPROVE\nReviewed at {HEAD}", "createdAt": "2026-01-02T00:00:00Z"}]
        out = next_step.decide(pr(labels=[{"name": "risk:high"}], comments=approved))
        self.assertTrue(out.startswith("NEEDS_OWNER"))
        self.assertIn("G3: разрешаешь смержить r#5?", out)

    def test_second_round_is_the_last_closing_delta_and_then_stops(self):
        one = [{"body": "Verdict: CHANGES at 01d5ba1 P1 x", "createdAt": "2026-01-01T01:00:00Z"}]
        p = pr(labels=[{"name": "risk:medium"}], comments=one, body=FORM.replace("Risk: low", "Risk: medium"),
               commits=[{"committedDate": "2026-01-01T03:00:00Z", "sha": "def5678"}])
        self.assertIn("review mode closing delta (01d5ba1..", next_step.decide(p))
        two = one + [{"body": "Verdict: CHANGES P1", "createdAt": "2026-01-01T04:00:00Z"}]
        medium = FORM.replace("Risk: low", "Risk: medium")
        handover = next_step.decide(pr(labels=[{"name": "risk:medium"}], comments=two, body=medium))
        self.assertTrue(handover.startswith("ACTION"))
        self.assertIn("Fable thread", handover)
        fable = [{"name": "risk:medium"}, {"name": next_step.TAKEOVER_LABEL}]
        late = [{"committedDate": "2026-01-01T05:00:00Z", "sha": "aaa1111"}]
        self.assertIn("closing delta", next_step.decide(pr(labels=fable, comments=two, body=medium, commits=late)))
        spec = next_step.decide(pr(title="Spec 002: peek", body="", comments=two))
        self.assertTrue(spec.startswith("NEEDS_OWNER"))  # only lanes are handed over
        self.assertTrue(next_step.decide(pr(labels=[{"name": "risk:medium"}], comments=two, body=medium, touchesQa=True)).startswith("NEEDS_OWNER"))
        three = two + [{"body": "Verdict: CHANGES P1", "createdAt": "2026-01-01T06:00:00Z"}]
        self.assertTrue(next_step.decide(pr(labels=fable, comments=three, body=medium, commits=late)).startswith("NEEDS_OWNER"))

    def test_ready_puts_every_mergeable_pr_on_one_card(self):
        h = {"head": {"sha": "abc123"}}
        prs = {"o/a": [{"number": 1, **h}, {"number": 2, **h}, {"number": 3, "draft": True, **h}], "o/b": [{"number": 7, **h}]}
        merge = next_step.merge_command
        answers = {("1", "o/a"): f"ACTION: {merge('o/a', 1, 'abc123')}\nThen, optional", ("2", "o/a"): "WAIT: CI running on PR #2.",
                   ("7", "o/b"): f"ACTION: {merge('o/b', 7, 'abc123')}\nThen, optional"}
        orig = (next_step.gh_api, next_step.gh_pr, next_step.decide)
        next_step.gh_api = lambda path: prs[path.split("/pulls")[0].removeprefix("repos/")]
        next_step.gh_pr = lambda n, repo: (n, repo)
        next_step.decide = lambda key: answers[key]
        try:
            out = next_step.ready(["o/a", "o/b"])
        finally:
            next_step.gh_api, next_step.gh_pr, next_step.decide = orig
        self.assertIn("Смержить a#1 и b#7?", out)
        self.assertIn("o/a#2: WAIT", out)
        self.assertNotIn("#3", out)
        self.assertIn("pulls/7/merge -f merge_method=squash -f sha=abc123", out)

    def test_done_contract_is_part_of_the_form(self):
        out = next_step.decide(pr(body=FORM.replace("## Done contract", "## Done")))
        self.assertIn("## Done contract", out)

    def test_end_of_spec_experiment(self):
        label = [{"name": "risk:low"}, {"name": next_step.END_OF_SPEC_LABEL}]
        self.assertIn("pulls/5/merge", next_step.decide(pr(labels=label)))
        last = next_step.decide(pr(labels=label, lastLane=True))
        self.assertIn("on fable, review mode end-of-spec", last)
        medium = [{"name": "risk:medium"}, {"name": next_step.END_OF_SPEC_LABEL}]
        self.assertIn("reviewer thread", next_step.decide(pr(labels=medium, body=FORM.replace("Risk: low", "Risk: medium"))))
        self.assertIn("reviewer thread", next_step.decide(pr(labels=label, touchesQa=True)))

    def test_qa_files_get_full_opus_review_but_pending_deletions_do_not(self):
        self.assertFalse(next_step.touches_qa([{"filename": "qa/pending.txt", "additions": 0, "deletions": 3},
                                               {"filename": "web/a.ts", "additions": 9}]))
        self.assertTrue(next_step.touches_qa([{"filename": "qa/pending.txt", "additions": 1}]))
        self.assertTrue(next_step.touches_qa([{"filename": "qa/acceptance/a.qa.ts", "additions": 1}]))
        self.assertFalse(next_step.touches_qa([{"filename": "qa/remarks.md", "additions": 1},
                                               {"filename": "qa/review-items.md", "additions": 1}]))  # ADR 0024
        self.assertTrue(next_step.touches_qa([{"filename": "sim/world.ts", "additions": 1}]))  # ADR 0021 D2
        self.assertTrue(next_step.touches_qa([{"filename": "Makefile", "patch": "@@ -1 +1 @@\n+QA_PW = true\n"}]))
        self.assertTrue(next_step.touches_qa([{"filename": "Makefile", "patch": "@@\n-include qa/qa.mk\n"}]))
        self.assertTrue(next_step.touches_qa([{"filename": "Makefile", "patch": "@@\n+qa-near:\n+\ttrue\n"}]))
        self.assertFalse(next_step.touches_qa([{"filename": "Makefile", "patch": "@@\n+lint:\n+\tnpx eslint .\n QA_PW = x\n"}]))
        self.assertTrue(next_step.touches_qa([{"filename": "specs/002-ui.md", "additions": 1}]))  # can park QA tests
        self.assertIn("on opus, review mode full", next_step.decide(pr(touchesQa=True)))
        self.assertIn("on sonnet, review mode light", next_step.decide(pr(touchesQa=False)))

    def test_required_qa_checks_must_report(self):
        ok = [{"name": n, "status": "COMPLETED", "conclusion": "SUCCESS"} for n in ("verify", *next_step.QA_REQUIRED)]
        self.assertEqual(next_step.checks_state(pr(statusCheckRollup=ok[:2], requiredChecks=list(next_step.QA_REQUIRED))),
                         ("missing", ["qa-trace", "qa-acceptance"]))
        self.assertIn("never reported", next_step.decide(pr(statusCheckRollup=ok[:2], requiredChecks=list(next_step.QA_REQUIRED))))
        self.assertEqual(next_step.checks_state(pr(statusCheckRollup=ok, requiredChecks=list(next_step.QA_REQUIRED))), ("passed", []))
        self.assertEqual(next_step.checks_state(pr(statusCheckRollup=ok[:1])), ("passed", []))  # product without qa/

    def test_last_lane_needs_full_live_qa_coverage(self):
        out = next_step.decide(pr(qaCoverage=["S001-A16 pending", "S001-A17 missing"]))
        self.assertTrue(out.startswith("ACTION"))
        self.assertIn("S001-A17 missing", out)
        self.assertNotIn("reviewer", out)

    def test_g4_blocks_on_parked_tests_whatever_specs_the_pr_names(self):
        import base64
        files = {"specs": [{"type": "file", "path": "specs/001-x.md"}, {"type": "file", "path": "specs/004-y.md"}],
                 "specs/001-x.md": "## 3. Acceptance scenarios\n- **A3** WHEN a THEN b.\n",
                 "specs/004-y.md": "## 3. Acceptance scenarios\n- **A1** WHEN c THEN d.\n",
                 "qa/acceptance": [{"type": "file", "path": "qa/acceptance/a.qa.ts"}],
                 "qa/acceptance/a.qa.ts": 'test("@S001-A3 x", () => {})\ntest("@S004-A1 y", () => {})\n',
                 "qa/pending.txt": "S001-A3  # parked: superseded by spec 004 §2.1\n"}

        def fake(path):
            if "actions/workflows" in path:
                return {"workflow_runs": [{"updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}]}
            key = path.split("/contents/")[1].split("?")[0]
            if key not in files:
                raise subprocess.CalledProcessError(1, "gh", stderr="HTTP 404: Not Found")
            v = files[key]
            return v if isinstance(v, list) else {"type": "file", "path": key, "content": base64.b64encode(v.encode()).decode()}

        orig = next_step.gh_api
        next_step.gh_api = fake
        try:
            out = next_step.qa_coverage("repos/o/p", "sha", "Lane T3 (spec 004)")
        finally:
            next_step.gh_api = orig
        self.assertEqual(len(out), 1)
        self.assertIn("S001-A3 parked", out[0])

    def test_light_review_on_sonnet_for_small_low_risk(self):
        out = next_step.decide(pr())
        self.assertIn("on sonnet, review mode light", out)

    def test_full_review_on_fable_for_high(self):
        body = FORM.replace("Risk: low", "Risk: high")
        out = next_step.decide(pr(labels=[{"name": "risk:high"}], body=body))
        self.assertIn("on fable, review mode full", out)

    def test_large_low_risk_gets_full_review(self):
        self.assertIn("review mode full", next_step.decide(pr(changedLines=900)))

    def test_form_gaps_block_review(self):
        out = next_step.decide(pr(body="## Intent\nstuff\n## Spec coverage\n"))
        self.assertIn("complete the PR form", out)
        self.assertIn("Closes #N", out)

    def test_deleted_decisions_go_back_before_anything_else(self):
        files = [{"filename": "specs/003-x.md", "status": "modified",
                  "patch": "@@\n-- **§2.1** old text\n+- **§2.1** _(superseded by spec 004 §2.2)_ old text\n-- **§2.3** gone\n-- **§2.4.1** sub gone\n-- **§2.4.2** a\n+- **§2.4.2** b\n context"},
                 {"filename": "docs/adr/0004-y.md", "status": "modified", "patch": "@@\n-- **D2.** gone\n-- **D3 (one-way door).** x\n+- **D3 (one-way door).** y"},
                 {"filename": "docs/adr/0005-z.md", "status": "removed"},
                 {"filename": "specs/big.md", "status": "modified"}, {"filename": "README.md", "status": "modified", "patch": "-- **D9.** x"}]
        gone = next_step.deleted_decisions(files)
        self.assertEqual(gone, ["specs/003-x.md §2.3", "specs/003-x.md §2.4.1", "docs/adr/0004-y.md D2", "docs/adr/0005-z.md (whole file)"])
        out = next_step.decide(pr(deletedDecisions=gone))
        self.assertIn("decisions are never deleted", out)
        self.assertIn("specs/003-x.md §2.3", out)
        self.assertNotIn("never deleted", next_step.decide(pr(deletedDecisions=[])))

    def test_status_only_pr_is_closed_except_the_g4_follow_up(self):
        self.assertIn("changes only status files", next_step.decide(pr(files=["REPORT.md", "projects.yaml"])))
        self.assertNotIn("status files", next_step.decide(pr(files=["REPORT.md", "web/a.test.ts"])))
        self.assertNotIn("status files", next_step.decide(pr(files=["REPORT.md"], title="Spec 003: Done / Accepted by the owner")))
        self.assertNotIn("status files", next_step.decide(pr(files=[])))

    def test_ui_change_needs_screenshots_in_the_form(self):
        medium = FORM.replace("Risk: low", "Risk: medium")

        def step(files, body=medium):
            return next_step.decide(pr(files=files, body=body, labels=[{"name": "risk:medium"}]))
        self.assertIn("screenshots or a video", step(["web/src/Player.tsx"]))
        self.assertIn("screenshots or a video", step(["App/Phrases/Views/CardView.swift"]))
        for body in [medium + "![host](https://x/host.png)", medium + "Shots: sc-radio/T2/host-360.png", medium + "No visible change: rename only"]:
            self.assertNotIn("screenshots", step(["web/src/Player.tsx"], body))
        for files in [["web/src/Player.test.tsx"], ["server/src/room.ts"], ["web/e2e/flow.spec.ts"], ["App/PhrasesTests/CardTests.swift"], ["App/PhrasesUITests/FlowTests.swift"]]:
            self.assertNotIn("screenshots", step(files))

    def test_risk_line_must_match_label(self):
        self.assertIn("label says risk:medium",
                      next_step.decide(pr(labels=[{"name": "risk:medium"}])))

    def test_second_round_is_delta(self):
        reviews = [{"body": "Verdict: CHANGES\n- **P1** x", "submittedAt": "2026-01-01T09:00:00Z", "commit": OLD}]
        out = next_step.decide(pr(reviews=reviews))  # the fix commit is newer than the CHANGES verdict
        self.assertIn("review mode closing delta (01d5ba1", out)

    def test_low_risk_p2_only_fixes_merge_without_rereview(self):
        reviews = [{"body": "Verdict: CHANGES\n- **P2** a.py:3 rename", "submittedAt": "2026-01-01T09:00:00Z", "commit": OLD}]
        self.assertTrue(next_step.decide(pr(reviews=reviews)).startswith("ACTION: gh api -X PUT"))

    def test_low_risk_p1_fixes_get_delta_review(self):
        reviews = [{"body": "Verdict: CHANGES\n- **P1** a.py:3 breaks §2.4", "submittedAt": "2026-01-01T09:00:00Z", "commit": OLD}]
        self.assertIn("review mode closing delta", next_step.decide(pr(reviews=reviews)))

    def test_any_p1_mention_forces_delta_review(self):
        for text in ["**P1: breaks §2.4**", "P1: breaks §2.4", "**P1:** breaks", "1. P1 breaks"]:
            reviews = [{"body": f"Verdict: CHANGES\n{text}", "submittedAt": "2026-01-01T09:00:00Z", "commit": OLD}]
            self.assertIn("review mode closing delta", next_step.decide(pr(reviews=reviews)), text)

    def test_medium_risk_fixes_always_get_delta_review(self):
        reviews = [{"body": "Verdict: CHANGES\n- **P2** x", "submittedAt": "2026-01-01T09:00:00Z", "commit": OLD}]
        body = FORM.replace("Risk: low", "Risk: medium")
        out = next_step.decide(pr(reviews=reviews, labels=[{"name": "risk:medium"}], body=body))
        self.assertIn("review mode closing delta", out)

    def test_merge_and_branch_delete_are_separate(self):
        reviews = [{"body": f"Verdict: APPROVE\nReviewed at {HEAD}", "submittedAt": "2026-01-01T11:00:00Z", "commit": HEAD}]
        out = next_step.decide(pr(reviews=reviews))
        first, second, third = out.split("\n")
        self.assertTrue(first.startswith("ACTION: gh api -X PUT"))
        self.assertIn("optional", second)
        self.assertIn("next_step.py card", third)

    def test_spec_pr_skips_form_check_and_uses_fable(self):
        out = next_step.decide(pr(title="Spec 002: peek", body=""))
        self.assertIn("on fable, review mode full", out)


    def test_spec_pr_with_unmarked_door_goes_back_before_review(self):
        out = next_step.decide(pr(title="Spec 005: x", doorProblems=["specs/005-x.md: §2.1 touches data model"]))
        self.assertTrue(out.startswith("ACTION: send to the thread that opened PR #5: mark one-way doors"))


def check(name, conclusion="SUCCESS", **kw):
    return {"name": name, "status": "COMPLETED", "conclusion": conclusion, **kw}


def comment(body, at="2026-01-01T12:00:00Z"):
    return {"body": body, "createdAt": at}


class EvidenceForThisHead(unittest.TestCase):
    """ADR 0027: a merge rests only on a review and checks of exactly the commit being merged."""
    MEDIUM = {"labels": [{"name": "risk:medium"}], "body": FORM.replace("Risk: low", "Risk: medium")}
    MERGE = "ACTION: gh api -X PUT"
    QA = ["verify", *next_step.QA_REQUIRED]

    def approve(self, sha, **kw):
        return comment(f"Verdict: APPROVE\nReviewed at {sha}", **kw)

    # D1, D2: the verdict
    def test_approve_of_another_commit_does_not_merge(self):
        for sha in (OLD, "f" * 40):  # newer than the head by time, but about other code
            out = next_step.decide(pr(comments=[self.approve(sha)], **self.MEDIUM))
            self.assertIn("reviewer thread", out)
            self.assertIn(f"The last APPROVE is for {sha[:12]}, not for the head {HEAD[:12]}", out)

    def test_approve_of_the_head_merges_even_when_the_commit_date_is_later(self):
        for sha in (HEAD, HEAD[:7], f"`{HEAD[:12]}`"):
            out = next_step.decide(pr(comments=[self.approve(sha, at="2026-01-01T01:00:00Z")], **self.MEDIUM))
            self.assertTrue(out.startswith(self.MERGE), out)

    def test_the_commit_github_filed_a_review_under_never_makes_an_approval(self):
        late = {"body": f"Verdict: APPROVE\nReviewed at {OLD}", "submittedAt": "2026-01-01T12:00:00Z", "commit": HEAD}
        self.assertIn("reviewer thread", next_step.decide(pr(reviews=[late], **self.MEDIUM)))
        plain = late | {"body": "**Verdict: APPROVE** (tests only)"}
        self.assertIn("names no commit", next_step.decide(pr(reviews=[plain], **self.MEDIUM)))
        self.assertIn("fix the P1", next_step.decide(pr(reviews=[late | {"body": "Verdict: CHANGES\n- P1 x"}], **self.MEDIUM)))

    def test_a_comment_verdict_without_a_commit_counts_only_against_the_merge(self):
        out = next_step.decide(pr(comments=[comment("Verdict: APPROVE")], **self.MEDIUM))
        self.assertIn("names no commit", out)
        out = next_step.decide(pr(comments=[self.approve(HEAD), comment("Verdict: CHANGES\nP1 x", "2026-01-01T13:00:00Z")], **self.MEDIUM))
        self.assertIn("fix the P1 findings", out)

    def test_later_changes_on_another_commit_are_not_outvoted(self):
        out = next_step.decide(pr(comments=[self.approve(HEAD), comment(f"Verdict: CHANGES at {OLD}\nP1 x", "2026-01-01T13:00:00Z")], **self.MEDIUM))
        self.assertIn("closing delta", out)
        for body in (f"Verdict: CHANGES at {OLD}\nP1 x", "Verdict: CHANGES\nP1 x"):  # nor by an approval of something else after them
            said = [self.approve(HEAD), comment(body, "2026-01-01T13:00:00Z"), self.approve(OLD, at="2026-01-01T14:00:00Z")]
            self.assertNotIn("/merge", next_step.decide(pr(comments=said, **self.MEDIUM)))
            self.assertNotIn("/merge", next_step.decide(pr(comments=said)))  # risk:low, ADR 0003 D9
            self.assertTrue(next_step.decide(pr(comments=[*said, self.approve(HEAD, at="2026-01-01T15:00:00Z")], **self.MEDIUM)).startswith(self.MERGE))

    def test_a_quoted_verdict_is_not_a_verdict(self):
        body = f"Verdict: CHANGES\nReviewed at {HEAD}\n- P1 x; the last round said Verdict: APPROVE"
        self.assertIn("fix the P1 findings", next_step.decide(pr(comments=[comment(body)], **self.MEDIUM)))
        self.assertEqual(next_step.verdicts(pr(comments=[comment("> Verdict: APPROVE\nthanks, fixed")])), [])

    def test_low_risk_exception_needs_a_review_of_a_commit_of_this_pr(self):
        self.assertTrue(next_step.decide(pr(comments=[self.approve(OLD)])).startswith(self.MERGE))
        self.assertIn("reviewer thread", next_step.decide(pr(comments=[self.approve("f" * 40)])))
        self.assertIn("reviewer thread", next_step.decide(pr(comments=[comment("Verdict: APPROVE")])))
        rebased = {"body": f"Verdict: APPROVE\nReviewed at {'f' * 40}", "submittedAt": "2026-01-01T12:00:00Z", "commit": "f" * 40}
        self.assertIn("reviewer thread", next_step.decide(pr(reviews=[rebased])))
        red = pr(comments=[self.approve(OLD)], statusCheckRollup=[check("verify", "FAILURE")])
        self.assertIn("fix failing checks", next_step.decide(red))  # the exception is about the review only

    def test_g3_yes_must_follow_the_review_of_this_head(self):
        high = {"labels": [{"name": "risk:high"}], "body": FORM.replace("Risk: low", "Risk: high")}
        yes = comment(f"G3 approved by the owner in chat for {HEAD}: link", "2026-01-01T12:30:00Z")
        self.assertTrue(next_step.decide(pr(comments=[self.approve(HEAD), yes], **high)).startswith(self.MERGE))
        again = next_step.decide(pr(comments=[self.approve(OLD), yes, self.approve(HEAD, at="2026-01-01T13:00:00Z")], **high))
        self.assertTrue(again.startswith("NEEDS_OWNER"))
        self.assertIn(f"-f sha={HEAD}", again)

    def test_g3_yes_for_another_head_or_none_is_void(self):
        high = {"labels": [{"name": "risk:high"}], "body": FORM.replace("Risk: low", "Risk: high")}
        for named in (f" for {OLD}", ""):  # the card showed OLD, HEAD was pushed and reviewed, then came the tap
            yes = comment(f"G3 approved by the owner in chat{named}: link", "2026-01-01T12:30:00Z")
            out = next_step.decide(pr(comments=[self.approve(HEAD), yes], **high))
            self.assertTrue(out.startswith("NEEDS_OWNER"), out)
        self.assertIn(f"in chat for {HEAD}: <link>", out)

    # D3: GitHub's checks
    def test_only_success_is_a_pass(self):
        for bad in ("SKIPPED", "NEUTRAL", "STALE", "CANCELLED", "SOMETHING_NEW"):
            state = next_step.checks_state(pr(statusCheckRollup=[check("verify", bad)]))
            self.assertEqual(state, ("failed", [f"verify ({bad.lower()})"]))
            self.assertNotIn("/merge", next_step.decide(pr(statusCheckRollup=[check("verify", bad)], comments=[self.approve(HEAD)])))
        self.assertEqual(next_step.checks_state(pr(statusCheckRollup=[check("verify", None)]))[0], "pending")

    def test_named_skips_do_not_block(self):
        rollup = [check("core-linux"), check("app-ios", "SKIPPED"), check("core-macos", "SKIPPED")]  # phrases
        self.assertEqual(next_step.checks_state(pr(statusCheckRollup=rollup)), ("passed", []))

    def test_the_repos_own_suite_is_required(self):
        rollup = [check(n) for n in next_step.QA_REQUIRED]
        self.assertEqual(next_step.checks_state(pr(statusCheckRollup=rollup, requiredChecks=self.QA)), ("missing", ["verify"]))
        self.assertEqual(next_step.main_check("repos/marrakunta/factory"), "process")
        self.assertEqual(next_step.main_check("repos/marrakunta/sc-radio"), "verify")

    # D5: the merge command
    def test_every_merge_command_pins_the_head(self):
        out = next_step.decide(pr(comments=[self.approve(HEAD)]))
        self.assertEqual(out.splitlines()[0], f"ACTION: gh api -X PUT repos/o/r/pulls/5/merge -f merge_method=squash -f sha={HEAD}")

    # D4: Local CI
    def local(self, lines, sha=HEAD, at="2026-01-01T12:00:00Z", head="## Local CI (Actions off) at "):
        return comment(head + sha + "\n\n" + "\n".join(lines), at)

    ALL = ["- verify: passed (`make verify`: 835 unit, 69 e2e)", "- `qa-guard`: passed", "* qa-trace: Passed", "- qa-acceptance: passed (181/181)"]

    def state(self, *comments, rollup=(), **kw):
        return next_step.checks_state(pr(statusCheckRollup=list(rollup), requiredChecks=self.QA, comments=list(comments), **kw))

    def test_local_report_for_the_head_stands_in_when_github_ran_nothing(self):
        self.assertEqual(self.state(self.local(self.ALL)), ("passed", []))
        dead = [check(n, "FAILURE", neverStarted=True) for n in ("qa-guard", "qa-trace", "qa-acceptance", "qa-mutation")]
        self.assertEqual(self.state(self.local(self.ALL), rollup=dead), ("passed", []))
        out = next_step.decide(pr(statusCheckRollup=[], requiredChecks=self.QA, comments=[self.local(self.ALL), self.approve(HEAD)], **self.MEDIUM))
        self.assertTrue(out.startswith(self.MERGE), out)

    def test_local_report_for_another_commit_or_in_free_text_proves_nothing(self):
        self.assertEqual(self.state(self.local(self.ALL, sha=OLD)), ("none", []))
        self.assertEqual(self.state(comment(f"## Local CI (Actions budget out)\n\nHead {HEAD}: 129 tests passed")), ("none", []))
        self.assertEqual(self.state(self.local(self.ALL, head="> Local CI at ")), ("none", []))  # a quote
        self.assertEqual(self.state(self.local(["All tests passed"], head="Notes. Local CI at ")), ("none", []))

    def test_local_report_must_name_every_required_check(self):
        self.assertEqual(self.state(self.local(self.ALL[:2])), ("missing", ["qa-trace", "qa-acceptance"]))
        self.assertEqual(self.state(self.local(self.ALL[:2]), self.local(self.ALL[2:], at="2026-01-01T12:05:00Z")), ("passed", []))

    def test_local_failure_blocks_until_a_later_report_corrects_it(self):
        red = self.local([*self.ALL, "- verify: failed (1 of 835)"])
        self.assertEqual(self.state(red), ("failed", ["verify (Local CI: failed)"]))
        self.assertEqual(self.state(red, self.local(self.ALL[:1], at="2026-01-01T12:05:00Z")), ("passed", []))
        self.assertEqual(self.state(self.local([*self.ALL, "- qa-mutation: failed (31%)"])), ("failed", ["qa-mutation (Local CI: failed)"]))

    def test_local_skip_only_for_the_heavy_suites_of_a_docs_only_pr(self):
        lines = ["- verify: skipped (docs only)", *self.ALL[1:3], "- qa-acceptance: skipped (docs only)"]
        self.assertEqual(self.state(self.local(lines), files=["docs/focus.md", "REPORT.md"]), ("passed", []))
        self.assertEqual(self.state(self.local(lines), files=["docs/focus.md", "src/a.ts"]),
                         ("failed", ["verify (Local CI: skipped)", "qa-acceptance (Local CI: skipped)"]))
        guard = [self.ALL[0], "- qa-guard: skipped", *self.ALL[2:]]
        self.assertEqual(self.state(self.local(guard), files=["docs/focus.md"]), ("failed", ["qa-guard (Local CI: skipped)"]))

    def test_local_report_never_overrides_what_github_ran(self):
        red = [check("verify", "FAILURE"), *(check(n) for n in next_step.QA_REQUIRED)]
        self.assertEqual(self.state(self.local(self.ALL), rollup=red), ("failed", ["verify"]))
        no_guard = [check("verify"), check("qa-trace"), check("qa-acceptance")]
        self.assertEqual(self.state(self.local(self.ALL), rollup=no_guard), ("missing", ["qa-guard"]))
        no_suite = [check(n) for n in next_step.QA_REQUIRED]  # a product with no workflow for `make verify`
        self.assertEqual(self.state(self.local(self.ALL[:1]), rollup=no_suite), ("passed", []))

    def test_no_github_run_asks_for_the_form_and_the_blank_form_proves_nothing(self):
        out = next_step.decide(pr(statusCheckRollup=[], requiredChecks=self.QA, actionsOff=True))
        self.assertTrue(out.startswith("ACTION: GitHub Actions are off"), out)
        self.assertTrue(next_step.decide(pr(statusCheckRollup=[], requiredChecks=self.QA)).startswith("WAIT"))
        dead = [check("qa-guard", "FAILURE", neverStarted=True)]
        self.assertTrue(next_step.decide(pr(statusCheckRollup=dead, requiredChecks=self.QA)).startswith("ACTION: PR #5 has no result for verify, qa-guard"))
        form = out[out.index("Local CI at "):]
        self.assertEqual(self.state(comment(form)), ("none", []))
        self.assertEqual(self.state(comment(form.replace("<passed|failed|skipped>", "passed"))), ("passed", []))

    def test_full_mutation_before_g4_may_run_locally(self):
        gap = ["qa-mutation-full has no run on main in 48 h: dispatch it"]
        kw = {"statusCheckRollup": [], "requiredChecks": self.QA, "qaCoverage": gap}
        self.assertIn("last lane", next_step.decide(pr(comments=[self.local(self.ALL)], **kw)))
        done = self.local([*self.ALL, "- qa-mutation-full: passed (74%)"])
        self.assertIn("reviewer thread", next_step.decide(pr(comments=[done], **kw)))
        on = kw | {"statusCheckRollup": [check(n) for n in self.QA]}  # Actions work: dispatch it
        self.assertIn("last lane", next_step.decide(pr(comments=[done], **on)))

    # what gh_pr reads
    def fetch(self, answers):
        def fake(path):
            for key, value in answers.items():
                if key in path:
                    if isinstance(value, Exception):
                        raise value
                    return value
            raise subprocess.CalledProcessError(1, "gh", stderr="HTTP 404: Not Found")
        orig, next_step.gh_api = next_step.gh_api, fake
        try:
            return next_step.gh_pr("5", "o/r")
        finally:
            next_step.gh_api = orig

    RAW = {"/pulls/5/commits": [{"sha": HEAD, "commit": {"committer": {"date": "2026-01-01T10:00:00Z"}}}],
           "/pulls/5/reviews": [], "/pulls/5/files": [{"filename": "src/a.ts"}], "/status?": {"statuses": []},
           "/pulls/5": {"number": 5, "state": "open", "mergeable": True, "head": {"sha": HEAD, "ref": "b"}, "base": {"sha": OLD}, "title": "x"}}

    def test_a_job_github_refused_to_start_is_not_a_failure(self):
        runs = {"/check-runs?": {"check_runs": [{"id": 1, "name": "qa-guard", "status": "completed", "conclusion": "failure"}]},
                "/issues/5/comments": []}
        billing = {"/check-runs/1/annotations": [{"message": "The job was not started because recent account payments have failed"}]}
        real = {"/check-runs/1/annotations": [{"message": "Process completed with exit code 1."}]}
        gone = {"/check-runs/1/annotations": subprocess.CalledProcessError(1, "gh", stderr="HTTP 502")}
        for notes, state in ((billing, "missing"), (real, "failed"), (gone, "failed")):
            self.assertEqual(next_step.checks_state(self.fetch({**notes, **runs, **self.RAW}))[0], state)

    def test_a_strangers_comment_is_no_evidence(self):
        def said(who):
            return {"body": f"Verdict: APPROVE\nReviewed at {HEAD}", "created_at": "2026-01-01T12:00:00Z", "author_association": who}
        extra = {"/check-runs?": {"check_runs": []}, "/actions/workflows": {"workflows": [{"state": "disabled_manually"}]}}
        out = self.fetch({"/issues/5/comments": [said("NONE"), said("CONTRIBUTOR")], **extra, **self.RAW})
        self.assertEqual((out["comments"], out["actionsOff"], out["requiredChecks"]), ([], True, ["verify"]))
        self.assertEqual(len(self.fetch({"/issues/5/comments": [said("OWNER")], **extra, **self.RAW})["comments"]), 1)


SPEC = """# Spec 005: x
- Door: {door}

## 2. Decisions and behaviours
- **§2.1** Adds a column `artist` to the stations table{mark}.
- **§2.2** The button is blue.
- **§2.3** Expired stations are deleted after 24 h. superseded by spec 006 §2.1
"""


class DoorCheck(unittest.TestCase):
    def test_unmarked_data_model_change_is_flagged(self):
        out = door_check.problems(SPEC.format(door="two-way", mark=""))
        self.assertEqual(len(out), 1)
        self.assertIn("§2.1 touches data model", out[0])

    def test_marked_in_decision_needs_header(self):
        out = door_check.problems(SPEC.format(door="two-way", mark=" (one-way door)"))
        self.assertIn("header says Door: two-way", out[0])
        self.assertEqual(door_check.problems(SPEC.format(door="one-way (§2.1)", mark=" (one-way door)")), [])

    def test_header_list_counts_as_mark(self):
        self.assertEqual(door_check.problems(SPEC.format(door="one-way for §2.1 (new column)", mark="")), [])

    def test_two_way_override_and_missing_header(self):
        self.assertEqual(door_check.problems(SPEC.format(door="two-way", mark=" (two-way: empty table, no users)")), [])
        self.assertIn("no '- Door:", door_check.problems("- **§2.1** The button is blue.")[0])

    def test_only_changed_decisions(self):
        patch = "@@\n+- **§2.2** The button is blue.\n"
        self.assertEqual(door_check.changed_decisions(patch), {"2.2"})
        self.assertEqual(door_check.problems(SPEC.format(door="two-way", mark=""), {"2.2"}), [])


class Brief(unittest.TestCase):
    def test_section_ranges(self):
        self.assertEqual(brief.section_ids("§2.1-2.3, §2.7"), ["2.1", "2.2", "2.3", "2.7"])
        self.assertIn("make qa SPEC=004", brief.test_commands("004"))
        self.assertIn("make qa-near", brief.test_commands(None))

    def test_adr_refs(self):
        self.assertEqual(brief.adr_refs("- ADRs to read: 0002, 0004 D1, D5"), {"0002": [], "0004": ["D1", "D5"]})

    def test_items_take_continuation_lines(self):
        md = "- **§2.5** tables\n  - `a`\n  - `b`\n- **§2.6** next"
        self.assertEqual(brief.items(md, "§2.5"), "- **§2.5** tables\n  - `a`\n  - `b`")


class OpenLanes(unittest.TestCase):
    TABLE = """## 6. Tasks
| Task | Covers | ADRs | Primitives | Depends on | Risk |
|---|---|---|---|---|---|
| T1 Scaffold | §2.1-2.3, A1, A2 | 0001 | make verify | - | low |
| T2 Store | §2.5, A11 | 0002 | Store | T1 | high |

## 7. Out of scope
"""

    def test_parse_and_body(self):
        tasks = open_lanes.parse_tasks(self.TABLE)
        self.assertEqual([t["id"] for t in tasks], ["T1", "T2"])
        body = open_lanes.issue_body("001", tasks[1], True, {"T1": 3})
        self.assertIn("- Decisions: §2.5", body)
        self.assertIn("- Depends on: #3", body)
        self.assertIn("Updates PRODUCT.md: yes", body)
        self.assertIn("- Acceptance scenarios: A1, A2", open_lanes.issue_body("001", tasks[0], False, {}))


class Fleet(unittest.TestCase):
    def test_repo_passes(self):
        self.assertEqual(check_fleet.problems(ROOT), [])



class Pulse(unittest.TestCase):
    NOW = pulse.ts("2026-12-18T12:00:00Z")

    def test_repos_from_yaml_skips_paused(self):
        text = "- name: a\n  repo: o/a\n  status: active\n- name: b\n  repo: o/b\n  status: paused   # note\n"
        self.assertEqual(pulse.repos_from_yaml(text), ["o/a"])

    def test_moved_product_is_left_to_its_own_project(self):
        text = "- name: a\n  repo: o/a\n  status: paused\n- name: b\n  repo: o/b\n  status: moved\n"
        self.assertEqual(pulse.repos_from_yaml(text), [])
        self.assertEqual(pulse.all_repos_from_yaml(text), ["o/a"])

    def test_repos_from_yaml(self):
        text = "- name: a\n  repo: o/a\n  local: ~/dev/a\n- name: b\n  repo: o/b-c\n"
        self.assertEqual(pulse.repos_from_yaml(text), ["o/a", "o/b-c"])

    def test_stale_is_older_than_the_limit_oldest_first(self):
        prs = [{"number": 1, "created_at": "2026-12-18T10:00:00Z"},
               {"number": 2, "created_at": "2026-12-16T10:00:00Z"},
               {"number": 3, "created_at": "2026-12-14T10:00:00Z"}]
        self.assertEqual([p["number"] for p in pulse.stale(prs, self.NOW, 24)], [3, 2])

    def test_merged_window_and_median(self):
        prs = [{"created_at": "2026-12-18T08:00:00Z", "merged_at": "2026-12-18T10:00:00Z"},
               {"created_at": "2026-12-17T08:00:00Z", "merged_at": "2026-12-17T12:00:00Z"},
               {"created_at": "2026-12-01T08:00:00Z", "merged_at": "2026-12-01T09:00:00Z"},
               {"created_at": "2026-12-18T08:00:00Z", "merged_at": None}]
        recent = pulse.merged_since(prs, self.NOW, 7)
        self.assertEqual(len(recent), 2)
        self.assertEqual(pulse.hours_to_merge(recent), 3.0)
        self.assertIsNone(pulse.hours_to_merge([]))

    def test_rounds_count_verdicts_only(self):
        self.assertEqual(pulse.rounds(["**Verdict: APPROVE** (no P1)", "Verdict: CHANGES", "thanks", None]), 2)

    def test_unreadable_repo_is_skipped_and_the_next_still_runs(self):
        import io
        from contextlib import redirect_stdout
        from unittest import mock

        def fake(repo, *_):
            if repo == "o/gone":
                raise subprocess.CalledProcessError(1, ["gh"], stderr="gh: Not Found (HTTP 404)\nmore")
            return [f"== {repo}", "WEEK  nothing merged"]

        out = io.StringIO()
        with mock.patch.object(pulse, "report", side_effect=fake), \
                mock.patch.object(sys, "argv", ["pulse.py", "o/gone", "o/ok"]), redirect_stdout(out):
            pulse.main()
        self.assertEqual(out.getvalue().splitlines(), [
            "== o/gone", "SKIP  not readable from this session: gh: Not Found (HTTP 404)",
            "== o/ok", "WEEK  nothing merged"])

if __name__ == "__main__":
    unittest.main()

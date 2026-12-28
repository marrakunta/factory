# Owner remarks become checks

Read when the owner says something is wrong with a product ("кнопка непонятная", "текст обрезан"). ADR 0022 D3. Goal: he never has to notice the same thing twice.

## Where a remark lives
Each product keeps `qa/remarks.md`: one table row per remark, in his words, with the check that now catches it.

| Date | Remark (his words) | Check |
|---|---|---|
| 2026-12-21 | «непонятно, что делает кнопка» | test @S011-A4 |
| 2026-12-22 | «текст обрезан на телефоне» | review: no text is cut at 360 px |

Check kinds, strongest first (a deterministic check wins; prose is a stopgap):
- `test @TAG`: an acceptance or e2e test whose title carries the tag (or a colocated unit test, `src/**/*.test.ts`, in products whose tests live beside the code, such as berlin-drive's physics). Behaviour goes through a spec scenario first (spec first), so the tag is usually the scenario's. Layout faults are measurable: cut text = `scrollWidth > clientWidth`, overlap = bounding boxes, a tap target under 44 px.
- `guard: TEXT`: a guard, lint or CI rule containing TEXT.
- `review: TEXT`: a line in `qa/review-items.md`. QA explore walks every line of it on the stand at 360/768/1440 px in both themes, and so does each UI review. For taste that no test can measure.
- `open`: nothing yet. Allowed for a day; it shows up as a tail.

## Who writes it
- The thread that hears the remark (the coordinator included) passes it to the thread that owns the fix, with his message attached.
- The PR that fixes it adds the row and the check in the same PR. A remark with no fix yet gets an `open` row in the product's next PR, and its issue waits in the product's queue (`docs/process/prioritization.md`): the tail's outcome is then "queued as #N", not a fix today.
- `python scripts/remarks_check.py <product dir>` before the PR: every named check must exist.
- The row and its check share one PR, whichever thread writes it (ADR 0024): the QA guard (`qa/tools/guard.py`, zone `remarks`) lets any PR add lines to `qa/remarks.md` and `qa/review-items.md` and rewrite a row whose check is `open`; removing any other line needs a `qa-tooling` PR. The two files raise neither the risk tier nor the review to full Opus; the check they name still does. In a `tweak` PR the row may sit in QA's tests-only commit.

## How it stays true
`scripts/pulse.py` (daily sync, standup) runs `remarks_check.py --repo` on every product and prints `REMARK  open|missing` lines. Each is a tail: act, remind, queue or close (`docs/process/pulse.md`). A remark he repeats after it has a row is a process failure: add a line to `docs/process/failures.md` and make the check stronger.

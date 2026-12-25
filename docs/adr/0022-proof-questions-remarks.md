# ADR 0022: Proof instead of "done", a question never stops work, every owner remark becomes a check

- Status: Accepted
- Date: 2026-12-25
- Door: two-way
- Extends: ADR 0013 D2 and D6 (approvals, show only what you checked), ADR 0014 D4 and D8 (tails, failures). Owner's decision of 2026-12-25 in chat; he lifted the "finish, don't improve" week (ADR 0020 D2) for this work.

## Context
- On 2026-12-21 phrases#15 was closed without merge, but `REPORT.md` kept it "In flight", and the standup of 2026-12-22 reported it as open. Nothing compared the report with GitHub, and the weeding skipped paused products.
- On 2026-12-25 the owner was asked three times about runs in Live on his computer before one card covered the whole series.
- Remarks the owner made on a product ("the button is unclear", "the text is cut") lived only in chat and memory, so nothing stopped the same fault from coming back.
- Outside evidence (the factory's harness research thread, 2026-12-25): agents often claim completion of unfinished work; deterministic checks beat prose rules; people approve nearly every per-step prompt, so per-step asks carry little signal.

## Decisions
- **D1. "Done" needs proof.** A claim that something is done quotes a detail that cannot exist without the work: the `PROOF` line of `scripts/proof.py pr <owner/repo#N>` (merge sha, and the stand's deploy status for that commit), or a run's own output. `next_step.py` prints that line on `DONE`, answers `WAIT` while the merge is not live on the stand, and says a PR closed without merge is not done. `scripts/proof.py report` compares every PR link in a product's `REPORT.md` with GitHub (Done = merged, In flight / Needs you = open; only the line's first link is its claim); `pulse.py` runs it daily for every product, paused ones too, and prints `DRIFT` lines as tails.
- **D2. A question never stops the work.** A thread that needs an answer posts its card (or writes the question under "Needs you"), notes the default it assumes, and keeps doing everything that does not depend on the answer. A series of similar steps gets one card with a limit in the question ("up to 6 renders in Live today?"); inside the limit no new card.
- **D3. Every owner remark becomes a check.** Each product keeps `qa/remarks.md` (his words, date, check). A check is a test tag, a guard or CI rule, or a line in `qa/review-items.md` that QA explore and UI reviews walk; `open` only until one lands. The fixing PR adds the row; `scripts/remarks_check.py` verifies each named check exists, and `pulse.py` prints `REMARK` lines for open or missing ones. Details: `docs/process/remarks.md`.
- **D4. Memory holds rules and pointers, not live state.** The project memory index keeps pointers and the owner's standing rules; PR and deploy states are read from GitHub and `proof.py`, not remembered. A changed fact overwrites its line; history goes to an archive note (`docs/process/pulse.md`).

## Options considered
| Option | For | Against |
|---|---|---|
| Prose rules only | No code | The phrases drift happened under a prose rule (`docs/process/report.md`); prose is what failed |
| GitHub as the only report (drop `REPORT.md`) | Never drifts | The owner reads `REPORT.md`; it carries decisions and demos GitHub does not |
| Remarks as spec scenarios only | One home for behaviour | Taste ("looks cramped") is not a scenario; needs the review-items list |

## Consequences
- `pulse.py` makes a few more API calls per product (one per PR link in `REPORT.md`, and the test files a remark names).
- Products need no change until the first remark is recorded; `qa/remarks.md` and `qa/review-items.md` appear with it.
- D2 is still prose; the standup counts cards per series to see whether it holds.

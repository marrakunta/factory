# ADR 0016: Fable writes specs, red-teams them before G2, and takes over a lane that failed twice

- Status: Accepted; paused until 2026-12-28 except D3 (ADR 0020 D1)
- Date: 2026-12-18
- Door: two-way
- Supersedes: ADR 0013 D1 (who writes specs; "never for implementation" now has one exception, D3); ADR 0008 D3 (a second `CHANGES` no longer goes straight to the owner); the `fleet.md` stop condition "CI 4 times"

## Context
ADR 0013 gave Fable the spec reviews, `risk:high` reviews and research. The owner chose on a decision card (2026-12-18) to use it in three more places. A spec decides everything the lanes build, so a mistake there costs the most; and a lane that fails twice on the same model tends to fail a third time the same way.

## Decisions
- **D1. Specs are written on Fable.** The spec thread runs on Fable and follows `skills/spec.md`. Lanes stay on Opus.
- **D2. A Fable red-team pass on every spec before its G2 card.** The product's spec-reviewer thread (Fable, a different thread from the author) reviews the spec and red-teams it in the same round: how it fails for the user, what it forgot, hidden one-way doors, what to cut. The G2 digest has a line for it; no G2 card without the pass. A spec with no one-way door has no G2 card (unchanged), but still gets the pass as part of its review.
- **D3. Takeover.** A lane PR with a second `CHANGES`, or whose CI failed twice on the Opus thread's fixes, goes to a Fable thread: label `fable`, the Opus thread stops, the Fable thread owns the PR. It gets one more closing delta. A third `CHANGES` stops the lane for the owner. `next_step.py` prints the handover for reviews; CI failures are counted by the owning thread, because the script keeps no history of runs.

## Consequences
- More of the Fable weekly quota goes to specs. If it runs short, spec writing falls back to Opus before reviews do; the orchestrator says so in `REPORT.md`.
- The same model writes and reviews a spec, in different threads with different briefs. The red-team brief asks for failures, not agreement, and the independent QA thread still tests the result.
- A stuck lane gets a stronger model before it costs the owner a question.
- Not checked by script: the CI half of D3.

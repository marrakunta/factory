# ADR 0008: The golden middle: one PR per bug fix, one card per batch, two review rounds

- Status: Accepted
- Date: 2026-12-14
- Door: two-way

## Context
The owner (2026-12-15 00:12 Berlin): "хотелось бы найти золотую середину" between rigor and weight. Measured on 2026-12-14 (58 merged PRs in sc-radio, unfold, factory; threads of the day):
- Independent QA earns its cost: it found real bugs (unfold #56, #57, #59; sc-radio #25) that review and the implementer's tests missed.
- A small bug fix took four steps. QA marks a reproduced bug with `test.fail`; the fix makes that test pass, so `test.fail` turns the fix PR red until a second, stacked `qa` PR removes the mark. That means two PRs, two reviews (the QA one on Opus) and two merges, for each bug (unfold#60 for #57, sc-radio#20/#21/#22 the same evening).
- Merge cards came per PR or per pair, so the owner tapped for nearly every merge. Auto mode needs his named yes for each merge, so the lever is the number of cards, not the rule.
- Review rounds: most PRs needed 1-2, but the three big tooling PRs took 4 each (unfold#53, unfold#54, factory#17). Rounds 3 and 4 found P2 and P3 items, not P1s.

## Decisions
- **D1. Known bugs are a list, not a test mark.** A QA test that reproduces open bug #N has `@bugN` in its title, and N is listed in `qa/known-bugs.txt`. The suite skips listed bugs. A separate run (`qa/tools/known_bugs.py`) expects them to fail and warns, never red, when one passes. The fix PR deletes its line, so QA's own test must pass in the same PR. Only a QA PR adds lines and anyone may delete them (`guard.py`); `test.fail` is refused in `qa/acceptance/`. QA keeps independence: the lane can only make QA's test stricter, never edit it. `trace.py` reports a listed bug that no test carries.
- **D2. One merge card per product per round.** Between gates, the merging thread collects every approved, green PR of the product and posts one card (`next_step.py ready <repo> ...`, built on `card`). A PR another thread is blocked on goes out at once, and that card takes everything else ready by then. A gate card takes the ready PRs of its product too.
- **D3. Two review rounds.** Round 1 is one pass (ADR 0006 D2). Round 2 is the last: a closing delta. `CHANGES` is allowed only for a P1 still open or a P1 the fix introduced; every P2 and P3 left becomes a friction issue. A second `CHANGES` stops the PR for the owner. Supersedes the three rounds of ADR 0006 D2.

## Consequences
- A QA-found bug costs one fix PR, one review and one tap, down from two PRs, two reviews and one or two taps.
- The owner sees about one card per product per round instead of one per PR. For a spec with 3 lanes, a QA PR and 2 fix PRs, that is about 2 cards instead of 6.
- A big PR can no longer cycle through rounds 3 and 4; its leftovers land as friction issues that the next lane or the weekly weeding takes.
- Risk: a known-bug test that stops reproducing only warns; the fix PR still has to make it pass once the line is gone.

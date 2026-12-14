# ADR 0005: Independent QA

- Status: Proposed
- Date: 2026-12-14
- Door: two-way

## Context
Yuri (QA and test-automation background, 2026-12-14): tests written by the agent that wrote the code tend to be green by design; he wants an independent, honest quality process, with the test strategy designed up front using the best tools. Evidence from the SC Radio pilot the same day:
- Mutation testing (Stryker) of the existing SC Radio logic killed only 61.5% of mutants: 356 code changes survived every unit test, 243 lines had no unit test at all (SyncEngine 52%, `app.ts` 47%). The suite was green and smell-free.
- The T2b lane issue listed 3 of its 8 acceptance scenarios: `open_lanes.py` and `brief.py` dropped ranges (`A16-A20`) and suffixes (`A10b`). Nobody noticed, because the same agent reads the brief and writes the tests.
- Real SoundCloud cannot be reached from thread sandboxes, but GitHub Actions can: the widget plays real tracks in headless Chromium, Go+ previews are detected, and major-label tracks turn out READY but silent there, a failure mode the spec does not name.

## Decisions
- **D1.** Every spec has a `§3b Test strategy` (risks → scenarios, levels, test data, environments, exploratory charters, not tested), reviewed with the spec.
- **D2.** Acceptance tests are written by a separate QA thread (Sonnet) from the spec only, black-box, in the product's `qa/`. The implementer cannot change `qa/` except deleting its lines from `qa/pending.txt`; QA cannot change product code. `qa/tools/guard.py` enforces both in CI.
- **D3.** Every PR runs test-quality checks: mutation testing of changed logic files (break below 60%, raised as the baseline grows), a test-smell check (no assertion, tautology, snapshot-only, unexplained skip), traceability of every scenario to a QA-owned test.
- **D4.** Before G4, a fresh QA thread runs a charter-based exploratory session on the live stand; P1/P2 bugs are fixed and every scenario has a live QA test before the G4 card. Supersedes the implementer's own QA pass proposed in factory#15.
- **D5.** `REPORT.md` and the G4 digest carry quality metrics: criteria coverage, mutation score, bugs found by QA, escaped defects (found by Yuri).
- **D6.** Real third-party checks that sandboxes cannot reach run in GitHub Actions, with results as check annotations threads read over REST.

## Options considered
| Option | For | Against |
|---|---|---|
| Implementer tests + independent code review (before) | cheap | reviewer reads tests, does not run mutants; green by design survives |
| Last lane's thread does a QA pass (factory#15) | no extra thread | not independent: it knows the code and its own assumptions |
| Separate QA threads + CI test-quality checks (chosen) | independence enforced by CI; numbers instead of trust | about one Sonnet thread per lane and one per spec; CI minutes for mutation |

## Consequences
Lanes may fail on QA tests that read the spec differently: that is the point, and it surfaces spec ambiguity early. If QA threads keep writing weak tests, run mutation on `qa/` tests against the implementation too. Revisit the threshold after three specs.

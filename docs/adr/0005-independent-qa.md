# ADR 0005: Independent QA

- Status: Accepted
- Date: 2026-12-14
- Door: two-way

## Context
The owner (2026-12-14): tests written by the agent that wrote the code tend to be green by design; he wants an independent, honest quality process, with the test strategy designed up front using the best tools. Evidence from the SC Radio pilot the same day:
- Mutation testing (Stryker) of the existing SC Radio logic killed only 61.5% of mutants: 356 code changes survived every unit test, 243 lines had no unit test at all (SyncEngine 52%, `app.ts` 47%). The suite was green and smell-free.
- The T2b lane issue listed 3 of its 8 acceptance scenarios: `open_lanes.py` and `brief.py` dropped ranges (`A16-A20`) and suffixes (`A10b`). Nobody noticed, because the same agent reads the brief and writes the tests.
- Real SoundCloud cannot be reached from thread sandboxes, but GitHub Actions can: the widget plays real tracks in headless Chromium, Go+ previews are detected, and major-label tracks turn out READY but silent there, a failure mode the spec does not name.

## Decisions
- **D1.** Every spec has a `§3b Test strategy` (risks → scenarios, levels, test data, environments, exploratory charters, not tested), reviewed with the spec.
- **D2.** Acceptance tests are written by one QA thread per spec (Sonnet; per product since ADR 0013 D3), started when the spec merges, from the spec only, black-box, in the product's `qa/`. The implementer cannot change `qa/` except deleting its lines from `qa/pending.txt`; QA cannot change product code; QA tests import no implementation. `qa/tools/guard.py` enforces this in CI from the base branch (`pull_request_target`), so a PR cannot weaken it; labels only narrow what a PR may touch. PRs touching `qa/` get a full Opus review.
- **D3.** Every PR runs test-quality checks: mutation testing of changed logic files (break below 60% total or 40% for any file, raised as the baseline grows; no `Stryker disable` in product code; changed files outside the globs are listed), a test-smell check (no assertion, tautology, snapshot-only, unexplained skip), traceability of every scenario to a QA test title. `next_step.py` (in factory, out of the implementer's reach) holds the last lane of a spec (the PR that changes `PRODUCT.md`) until every scenario has a live QA test.
- **D4.** Before G4, a fresh QA thread (the product's standing QA thread since ADR 0013 D3) runs a charter-based exploratory session on the live stand; P1/P2 bugs are fixed and every scenario has a live QA test before the G4 card. Supersedes the implementer's own QA pass proposed in factory#15.
- **D5.** `REPORT.md` and the G4 digest carry quality metrics: criteria coverage, mutation score, bugs found by QA, escaped defects (found by the owner).
- **D6.** Real third-party checks that sandboxes cannot reach run in GitHub Actions, with results as check annotations threads read over REST.

## Options considered
| Option | For | Against |
|---|---|---|
| Implementer tests + independent code review (before) | cheap | reviewer reads tests, does not run mutants; green by design survives |
| Last lane's thread does a QA pass (factory#15) | no extra thread | not independent: it knows the code and its own assumptions |
| QA thread per lane + CI checks | independent; small briefs | about +7 threads for a 3-lane spec (+75%) |
| One QA thread per spec + CI checks (chosen) | tests written before code exists; +3 threads for a 3-lane spec (+33%), on Sonnet | one long-ish QA thread; a big spec may need splitting (`brief.py qa <lane>`) |
| QA only for medium/high lanes | cheapest | low-risk lanes judged by their own tests again |

## Cost
Before: a 3-lane spec used about 9 worker threads (1 spec review, 3 implementers on Opus, about 5 review rounds). After: +1 QA acceptance thread and +1 exploratory thread (both Sonnet) and +1 Opus review of the QA PR, plus a fix round on the QA PR or a test-vs-spec dispute now and then: +3 to +4.5 threads, honestly **+33% to +50%**; less in money since most of it is Sonnet. CI: mutation only on PRs that change logic files, only those files (1-3 min typical; 5 min for all of SC Radio).

## Consequences
Lanes may fail on QA tests that read the spec differently: that is the point, and it surfaces spec ambiguity early. If QA threads keep writing weak tests, run mutation on `qa/` tests against the implementation too. Revisit the threshold after three specs.

# CI time: nothing runs for nothing

Read when setting up a product's CI or when a thread is about to run a suite. Why (the owner, 2026-12-14): wall-clock time and CI minutes count like tokens. ADR 0006 D9, ADR 0007.

## Rules
1. **Each suite once per commit.** `make verify` (local, and the `CI` workflow) is lint, unit and e2e. The QA acceptance suite runs only in `qa-acceptance` (`qa.yml`); `make qa` stays for running it locally on purpose.
2. **Docs-only PRs skip the heavy suites.** A PR that changes only `*.md`, `docs/` and the GitHub templates runs no build, e2e or QA acceptance. Specs are markdown: `qa-trace` (seconds) still reads them.
3. **Main does not repeat a green PR.** A push to main whose tree is identical to the head of its merged PR, where the same check passed, skips the heavy suites. A branch that was behind main gives a different tree and gets a full run.
4. Rules 2 and 3 are decided by `qa/tools/ci_scope.py`, inside the job: the job still reports success, so a required check never goes missing and never shows as skipped: `next_step.py` takes a skipped check for one that did not run (ADR 0027 D3). Any doubt or error means a full run. It is QA-owned: a lane PR cannot widen "docs only".
5. **Cache what does not change**: npm (`setup-node` cache), uv, and Playwright browsers (`~/.cache/ms-playwright`, keyed by the lockfile).
6. **Mutation only on the changed lines** (`qa-mutation`, pull requests only): Stryker line ranges, mutmut on the touched functions. Whole files run weekly and once before G4 in `qa-mutation-full` (report only, never red). Real third-party checks (`qa-real-sc`) on a weekly schedule, on demand and when their folder changes.
7. **Pull requests cancel superseded runs**; main never cancels.
8. **Slow suites run in shards, not in parallel workers.** `qa-acceptance` is two runners (`--shard=k/2`), each one test at a time with its own servers; one `qa-acceptance` job reports both. Add a shard when the suite passes about 4 min per shard. In a thread sandbox, where no CI runs (rule 9), a suite that mostly waits on real time may use several workers, on one condition: every test that fails there is run again alone, and only that result counts.
9. **In a sandbox: the touched spec while building, the full suite once before merge** (the owner, 2026-12-18). QA titles carry the spec tag (`@S010-A1`), so `make qa SPEC=010` or `make qa-near` (the specs the branch changes) runs only those scenarios. Every product has these targets from `qa/qa.mk` (ADR 0021 D4; a product created before it switches in its next QA or tooling PR). The full `make qa` runs once, on the head that will be merged. Outside CI it uses four workers and re-runs the failed tests one at a time. The Local CI report on the PR (form: `docs/process/access.md`) names the tests that passed only on the re-run.
10. **Statistics over time run on a virtual clock** (ADR 0021 D1-D2). Drift over minutes, corrections per window, back-off, expiry, rate limits: QA asserts them in `qa/sim/*.sim.ts` on the product's simulation harness (manual clock, seeded randomness, several seeds), in seconds. The browser keeps one short real-time scenario per behaviour, for the wiring. A browser test over 60 s needs a reason in the spec's §3b.
11. **One level per scenario** (ADR 0021 D3). The cheapest level that can prove it; a second level only with a reason in §3b. QA removes an unexplained duplicate in its next PR.

## In threads
- Before pushing: lint, unit, and the e2e tests near the change (`npx playwright test --only-changed=origin/main`, or the spec file by name). CI runs the full suite once.
- Never re-run a suite that passed when no file or dependency changed since; say so instead.
- After a failure re-run only what failed while fixing it (e.g. `npx playwright test --last-failed`, `vitest run <file>`, `pytest -k`).
- `next_step.py --wait` waits for CI inside one call; no polling turns.
- Lanes and QA threads, acceptance suite: `make qa SPEC=NNN` or `make qa-near` while building, the full `make qa` once before the PR is opened or updated for merge (rule 9).
- QA threads: run the tests being written (`--grep @S003-A4`, `--last-failed`); the full QA suite once before opening or updating the PR. Prove tests can fail in one batch: `flip_check.py a.qa.ts:42 "@S003-A1" b.qa.ts:80 "@S003-A2" ...` (one Playwright start for all).
- A single test that needs more than about 60 s of real time says why in the spec's §3b; prefer `qa/sim/` on the virtual clock (rule 10), the stand-in's clock or a short-TTL server.

## Measuring
`gh api repos/<owner>/<product>/actions/runs?per_page=100` gives run times; the weekly weeding compares CI minutes per merged PR with the week before.
Baseline 2026-12-14 (ADR 0007): SC Radio 378 runner-min/day, a logic push waited about 10 min (`qa-mutation` 9 min of a whole 1194-mutant file); unfold 164 min/day.
Measured 2026-12-21, SC Radio QA acceptance in a 4-core thread sandbox (Playwright JSON reporter, `stats.duration`): 137 tests, 45.7 min of test time one at a time (sum of test durations); 12.2 min with four workers, where 14 tests failed, 12 of them only under load; their one-at-a-time re-run took 9.5 min, so about 22 min in the worst case. One spec's scenarios (`SPEC=002`, 16 tests): 32 s.
Measured again 2026-12-21 20:05 UTC on sc-radio main 457bb87 (after the timing fixes of sc-radio#65): 153 tests, 39.0 min of test time, 10.8 min with four workers, 3 failed under load and passed alone (re-run 2.2 min): about 13 min in all. The six tests ADR 0021 moves to `qa/sim/` are 13.8 min of the 39.
Measured 2026-12-21 21:54-22:01 UTC after the move to `qa/sim/` (sc-radio#76 on main 8240f1a, `time make qa`, same sandbox): 169 browser tests, 25.1 min of test time; 6.6 min with four workers; 2 failed under load and passed alone (14 s); 68 `qa/sim` scenarios in 1.4 s. **6.9 min in all (was about 13).** The three browser tests cut to their wiring: S003-A1 37 s (was 102), S004-A10 28 s (was 136), S005-A6 8 s (was ~180). Longest left: S006-A18 66 s (no §3b reason), S005-A5 54 s under load.

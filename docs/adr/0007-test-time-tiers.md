# ADR 0007: Tests never stall a lane: changed-line mutation, shards, batched flips, parked scenarios

- Status: Accepted
- Date: 2026-12-14
- Door: two-way

## Context
The owner (2026-12-14 23:02 Berlin): "testing takes a long time every time, it already feels heavy". Measured on 2026-12-14 (GitHub Actions REST, every run of the day):
- SC Radio: 138 runs, 378 runner-minutes; unfold: 100 runs, 164 minutes. A push to a PR waits for its slowest check.
- The slowest check was `qa-mutation`: Stryker mutated the WHOLE of every changed logic file. sc-radio#20 changed about 100 lines of `SyncEngine.ts` and paid for all 1194 mutants of the file: 9 min per push, while `verify` took 3 min and `qa-acceptance` 4. Lane and QA threads push 3-6 times per PR, so most of their waiting was mutation, and old survivors elsewhere in the file could fail a lane for code it never touched.
- `qa-acceptance` ran 55 tests one at a time on one runner (3.1 min, growing: spec 003 adds a 190 s scenario).
- sc-radio#20 (spec 004 replaces the listener waveform with a progress line) waited 30+ min, approved and otherwise green: an old QA test still checked the waveform, the lane may not touch QA tests, and the QA thread was batching the fix with a spec's worth of new tests. The way out was a separate `qa` PR (#22) and one more merge card. The owner: "снова тесты стопают все".
- QA threads proved each test can fail with one `flip_check.py` call per test: a Playwright start, servers and a browser per flip (about 5 s each), plus a tool call and a model turn per test, for 30-55 tests per spec.

## Decisions
- **D1. Mutation on a pull request covers the changed lines only.** TypeScript: Stryker line ranges (`file:start-end`) from `git diff -U0`; a pure deletion keeps the lines around it. Python: mutmut on the functions and methods the changed lines touch (mutmut 3 names mutants per function). Same `break` and `file_floor`, scored on those mutants. Measured on sc-radio#20: 137 mutants instead of 1194, 69.3% instead of 65.4% for the file.
- **D2. Whole files weekly and once before G4, report only.** `qa-mutation-full.yml` scores every logic file (schedule Monday, and dispatched before the G4 card: `next_step.py` lists "no run on main in 48 h" as a G4 blocker that one dispatch clears). It never turns main red; its score goes into the G4 digest "Качество" beside the lanes' changed-line scores. This is where debt and tests weakened outside the changed lines show up; the reviewer still reads every edited test in a lane diff.
- **D3. QA acceptance runs in two shards**, each on its own runner with its own servers and one test at a time (`fullyParallel: true`, `workers: 1`, `--shard=k/2`); one `qa-acceptance` job reports that both passed, so required checks keep their name. Not more workers on one runner: timing scenarios must not share a CPU.
- **D4. Flip checks in one batch.** `flip_check.py` takes many `file:line tag` pairs, flips each in its own throwaway copy and runs only the enclosing tests in one Playwright start. A QA thread proves a whole spec in one call.
- **D5. QA threads iterate on what they touched**: run the tests they are writing (`--grep @S003-A4`, `--last-failed`), the full QA suite once before opening or updating the PR, and leave the rest to CI (as ci-time.md already asks of implementers).
- **D6. A spec change never waits for a QA rewrite.** A lane PR whose spec diff removes, retires or rewords a scenario may park THAT scenario in `qa/pending.txt` as `S002-A12  # parked: superseded by spec 004 §2.3`. `guard.py` compares the scenario's text at base and head and refuses any other addition (another scenario of the same spec, a missing `# parked:` reason); the lane still cannot touch a test body. A PR that touches `specs/` gets the full Opus review (`next_step.py`), since the spec edit is the key that parks a test. `trace.py parked()` lists every `# parked:` line (live scenario or retired) and every pending tag whose scenario is gone; `trace --strict` and `next_step.py` keep EVERY G4 closed while any is left, whichever spec the last lane names. Nothing is lost, only reordered.
- **D7. QA moves first on a spec change, and blockers ship alone.** When a spec PR changes or retires scenarios that already have QA tests, the orchestrator messages the spec's QA thread at merge time with the tags. A QA fix that unblocks a lane is its own `qa` PR, opened at once, never batched with new tests; new coverage follows in a separate PR.

## Consequences
- Expected wait per push on a logic PR: SC Radio about 10 min to about 3-4 min (now bounded by `verify`); a QA PR (no logic) about 4 to 2.5 min. Runner minutes per logic push fall by roughly two thirds; two shards cost about 1 min of extra setup.
- Lost: a lane no longer fails on weak tests elsewhere in a file it touched. Caught instead by D2 (weekly and pre-G4, visible, not blocking) and by review of edited tests.
- A lane's own spec change cannot be blocked by a QA test of the old behaviour; QA's rewrite moves off the critical path to before G4.
- Supersedes ADR 0006 D9 only in "mutation stays on changed files" (now: changed lines).

## Amendment 2026-12-21
The owner chose on a decision card (2026-12-18): in a thread sandbox, run only the touched spec's acceptance scenarios while building and the full suite once before merge, with four Playwright workers. Measured before adopting: four workers alone make 12 of 137 timing scenarios fail under load, so failed tests are re-run one at a time and only that result counts. CI keeps one test per shard. Detail and numbers: `docs/process/ci-time.md` rules 8 and 9.

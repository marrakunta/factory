# QA: independent, honest testing

Read when writing a spec's test strategy, dispatching a QA thread, or preparing G4. Why (the owner, 2026-12-14): tests written by the agent that wrote the code tend to be green by design. Quality must be judged by someone who did not build it, and by checks that a weak test cannot pass.

## Four layers
| Layer | Who | When | What it proves |
|---|---|---|---|
| 1. Test strategy | spec author, reviewed with the spec | spec PR | risks, levels, tools, test data and environments are chosen before code |
| 2. Acceptance tests | the product's standing QA thread for this spec (Sonnet, ADR 0013 D3, ADR 0017 D1), never the implementer | right after the spec merges, before or alongside the lanes | every acceptance scenario holds, black-box |
| 3. Test-quality checks | CI (`qa` workflow) | every PR | the implementer's own tests can fail: mutation score, no tautologies, full traceability |
| 4. Exploratory session | the product's QA thread (Sonnet), which never built the code | after the last lane deploys, before G4 | what nobody scripted: charters on the live stand, screenshots, bug list |

The implementer still writes unit and e2e tests (fast feedback, design). They no longer count as acceptance evidence.

## 1. Test strategy in the spec (§3b)
Every spec has `## 3b. Test strategy` (template in `templates/spec-template.md`), short:
- **Risks**: the 3-6 ways this feature most likely fails for the user, most costly first. Each names the scenarios that cover it.
- **Levels**: per risk, the cheapest level that proves it: unit (logic), contract/API, e2e (browser), real-integration (real third party, in Actions), exploratory.
- **Test data**: fixtures, fakes and real data (e.g. public tracks), and who owns them.
- **Environments**: local `make verify`, CI, the dev stand, a real third party; what cannot be reached from where (`docs/process/access.md`).
- **Automated vs exploratory**: which scenarios only a human-like session can judge (look, feel, sound), and the charters for them.
- **Not tested, and why**.
The spec reviewer checks §3b like any section: a scenario with no level, or a risk with no scenario, is P1.

## 2. Acceptance tests by QA (separation of duties)
- Dispatch: when a spec merges, the orchestrator sends the spec to the product's QA thread (starts it once): `Follow factory/agents/qa.md, mode acceptance. Your brief: python factory/scripts/brief.py qa spec:<NNN> --repo <owner>/<product>`. The brief holds only the scenarios, the decisions they cite and §3b. The code does not exist yet, so the tests are written test-first; the lanes run in parallel. A spec change later goes to the same QA thread by message. (`brief.py qa <lane issue>` exists for a very large spec split across QA threads.)
- QA writes `qa/acceptance/*.qa.ts`, one or more tests per scenario, the tag `@S<spec>-<A id>` in the test title. Black-box: browser, HTTP, WebSocket; imports only `@playwright/test`, `node:*`, `qa/` helpers and `shared/` (checked by `guard.py`).
- QA proves each test can fail without reading code: while its lane is unmerged, `QA_ONLY_PENDING=1 npx playwright test -c qa/playwright.qa.config.ts` must show it red. For an already-built scenario (a backfill), `qa/tools/flip_check.py <file>:<line> "<tag>"` flips the assertion in a throwaway copy, runs it and deletes it; the test file is never edited by hand (a hand flip was once left in a QA PR). `guard.py` refuses a committed `*.flip.qa.ts`.
- Stand-ins are honest (ADR 0006 D7): a fake or mock of an external service lists the real behaviours it imitates and covers every path the client uses; a contract check runs the same assertions against the real service in Actions. A bug found only through a stand-in is checked against the stand-in first (sc-radio#15 was a stand-in gap, not a bug).
- Real integrations assert what the user perceives (audio level, image shown), not only the API's event (SoundCloud said READY and played silence).
- **Since 2026-12-20 (ADR 0020 D3): QA pushes its tests into the lane's branch** in commits that touch only `qa/acceptance/`, one PR per lane, no `qa/pending.txt` lines for that lane; the implementer never edits those files. The separate `qa` PR below stays for backfills and for tests of scenarios no open lane covers. `guard.py` accepts tests in any lane PR when every commit that changes a test changes nothing else (a `qa/remarks.md` row may ride along). It cannot tell whose commit it is, so the reviewer reads the tests diff. A merge must take tests exactly as git merges them; when they conflict, QA first commits main's version of the file, then merges, then commits its own change.
- QA opens a PR labelled `qa` that adds the tests and lists their scenarios in `qa/pending.txt`, so main stays green before the code exists. Full review on Opus (`next_step.py` routes every PR that touches `qa/` there): a QA test that can pass without the feature is the very failure this process exists to stop.
- The lane PR deletes its scenarios from `qa/pending.txt`, which switches the QA tests on in its own CI. The one other edit an implementer may make under `qa/`: when the lane PR itself changes a spec, it may park exactly the scenarios its spec diff removes, retires or rewords: `S002-A12  # parked: superseded by spec 004 §2.3` (`guard.py` compares each scenario's text at base and head). Such a PR gets the full Opus review. QA rewrites or removes parked tests before G4; `next_step.py` holds every G4 while any `# parked:` line is left. ADR 0007 D6.
- Spec changes reach QA first: when a spec PR changes or retires scenarios that have QA tests, the orchestrator messages the QA thread with the tags as the spec merges. A QA fix that unblocks a lane ships alone and at once, never batched with new tests (ADR 0007 D7).
- **Known bugs** (ADR 0008 D1): a QA test that reproduces an open product bug carries `@bug<N>` in its title (N = the issue) and QA lists N in `qa/known-bugs.txt`. The suite skips it; a separate run expects it to fail and warns when it passes. The PR that fixes the bug deletes that line (`guard.py`: only QA adds lines, anyone may delete), so the same PR proves the fix with QA's own test: one PR, one review, no QA follow-up PR. `test.fail` is refused in `qa/acceptance/` for this reason.
- A QA test that fails is a bug in the lane until shown otherwise. If the implementer believes the test misreads the spec, they say so in their PR; the orchestrator sends it to the QA thread (test wrong) or opens a spec PR (spec unclear). The implementer never edits or skips it.

## 3. Test-quality checks in CI (every PR)
- `qa-guard` (`qa-guard.yml`, `pull_request_target`): runs `guard.py` and the workflow **from the base branch**, the PR only as data, so a PR cannot weaken the check that judges it. Zones: `qa/acceptance/` and `qa/sim/` only in `qa` PRs or in tests-only commits of a lane PR; `qa/pending.txt` additions only in `qa` PRs (others may only delete lines); other `qa/**` and `qa*` workflows only in `qa-tooling` PRs, never together with tests. Every PR: black-box imports in `qa/acceptance/`, no added `Stryker disable` outside `qa/`. Labels are the author's claim, not proof: the reviewer checks the file list against the label.
- `qa-trace`: `trace.py` maps each scenario to QA test titles (not comments, not skipped tests): live, pending, missing. The G4 condition is checked from factory, where no implementer can edit it: `next_step.py` treats a PR that changes `PRODUCT.md` as a spec's last lane, reads the spec and `qa/` at the PR head, and gives no review (so no merge, no G4) while any scenario of the specs it names is pending or missing.
- `test_smells.py` on changed test files: no assertion, tautologies (`expect(true)`, `expect(x).toBe(x)`), snapshot-only, unexplained skips are errors; weak-only assertions, sleeps and over-mocking are warnings for the reviewer.
- `qa-mutation`: Stryker (TypeScript) and mutmut (Python) mutate only the lines the PR changed in its logic files (`qa/mutation.json`; mutmut: the touched functions) and run the unit tests against each mutant (ADR 0007). `qa-mutation-full` scores whole files weekly and before G4, report only. Fails below `break` in total (start 60%) or below `file_floor` for any one file (40%). It lists changed source files that no glob covers, so logic cannot hide outside the globs. Surviving mutants are in the report: the reviewer reads them as "this line has no real test".
- `qa-acceptance`: the QA tests that are live, in two shards (`ci-time.md` rule 8).
- Real integrations a sandbox cannot reach (SoundCloud) run in Actions on a schedule and on demand (`qa-real-sc`), with results as check annotations a thread reads over REST.

## 4. Exploratory session before G4
After the last lane merges, deploys and `stand-smoke` is green, the orchestrator sends the product's QA thread: `Follow factory/agents/qa.md, mode explore. Spec NNN, stand <url>`. It runs 2-4 charters from §3b plus the G4 demo, 60 minutes total, on the live stand with Playwright (and the built-in browser for real audio), scores screens at 360, 768 and 1440 px against the spec's layout and the approved prototype (`qa/tools/screens.mjs`), saves screenshots to the project files, and files each bug as an issue labelled `bug` with severity. P1/P2 bugs become fix lanes (with a QA regression test) before the G4 card; P3 go to the digest. This replaces the implementer's own QA pass (factory#15). Alongside it, before the G4 card, the thread that posts the card runs `/design-system:review` on the stand at 360 and 1440 px in both themes; P1-level design findings are fixed like P2 bugs, the rest go to the digest (ADR 0012).

## Quality metrics (REPORT.md "Качество", G4 digest "Качество")
- **Criteria coverage**: QA-owned live tests / scenarios of the spec (`trace.py`). Target 100% at G4.
- **Mutation score** of lines changed by the spec's lanes (each lane's `qa-mutation` annotation), and the whole-file score from `qa-mutation-full`, dispatched once before the G4 card (`gh api -X POST repos/<owner>/<product>/actions/workflows/qa-mutation-full.yml/dispatches -f ref=main`). Target ≥ 70% for changed lines.
- **Bugs found by QA** before G4, by severity.
- **Escaped defects**: bugs the owner finds at or after G4 (issues labelled `bug` + `escaped`). The number that matters most; target 0.

## Cost (ADR 0005)
Counted in worker threads for a 3-lane spec (SC Radio spec 001: 1 spec review, 3 implementers, about 5 review rounds = about 9 threads, mostly Opus):
| Variant | Extra threads per spec | Extra in % of threads | Independence |
|---|---|---|---|
| QA thread per lane, each with its own review | +3 QA, +3 reviews, +1 explore = +7 | about +75% | high |
| **One QA thread per spec (default)** | +1 QA, +1 review, +1 explore = +3, plus fix rounds and test-vs-spec disputes | +33% to +50% (QA and explore on Sonnet) | highest: tests written before code exists |
| QA only for `risk:medium`/`high` lanes | +0 to +3 | 0-33% | partial: low-risk lanes judged by their own tests |
CI minutes: mutation runs only on PRs that change logic files and only on their changed lines (sc-radio#20: 137 mutants instead of the file's 1194, about 1 min instead of 9; ADR 0007). Opus only for reviews of `qa/` PRs and if a QA thread fails twice on one scenario.

# QA: independent, honest testing

Read when writing a spec's test strategy, dispatching a QA thread, or preparing G4. Why (Yuri, 2026-12-14): tests written by the agent that wrote the code tend to be green by design. Quality must be judged by someone who did not build it, and by checks that a weak test cannot pass.

## Four layers
| Layer | Who | When | What it proves |
|---|---|---|---|
| 1. Test strategy | spec author, reviewed with the spec | spec PR | risks, levels, tools, test data and environments are chosen before code |
| 2. Acceptance tests | QA thread (Sonnet), never the implementer | in parallel with the lane | every acceptance scenario holds, black-box |
| 3. Test-quality checks | CI (`qa` workflow) | every PR | the implementer's own tests can fail: mutation score, no tautologies, full traceability |
| 4. Exploratory session | a fresh QA thread (Sonnet) | after the last lane deploys, before G4 | what nobody scripted: charters on the live stand, screenshots, bug list |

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
- Dispatch: when a lane starts, the orchestrator also starts a QA thread: `Follow factory/agents/qa.md, mode acceptance. Your brief: python factory/scripts/brief.py qa <lane issue> --repo <owner>/<product>`. The brief holds only the scenarios, the decisions they cite and §3b; never the implementation.
- QA writes `qa/acceptance/*.qa.ts`, one or more tests per scenario, tagged `@S<spec>-<A id>` in the title. Black-box: browser, HTTP, WebSocket and `shared/` contract types only; `qa/tools/guard.py` and review enforce it.
- QA opens its own PR labelled `qa` that adds the tests and lists their scenarios in `qa/pending.txt`, so main stays green before the code exists. Reviewed light (Sonnet), merges on green CI.
- The lane PR deletes its scenarios from `qa/pending.txt`, which switches the QA tests on in CI. That is the only edit an implementer may make under `qa/`; `qa-guard` fails anything else.
- A QA test that fails is a bug in the lane until shown otherwise. If the implementer believes the test misreads the spec, they say so in their PR; the orchestrator sends it to the QA thread (test wrong) or opens a spec PR (spec unclear). The implementer never edits or skips it.

## 3. Test-quality checks in CI (`qa` workflow, every PR)
- `qa-guard`: separation of duties above.
- `qa-trace`: `qa/tools/trace.py` maps each scenario to its QA tests (live, pending, missing) and fails on tags that point nowhere. `--strict --spec NNN` must pass before G4.
- `test_smells.py` on changed test files: no assertion, tautologies (`expect(true)`, `expect(x).toBe(x)`), snapshot-only, unexplained skips are errors; weak-only assertions, sleeps and over-mocking are warnings for the reviewer.
- `qa-mutation`: Stryker mutates only the logic files the PR changed (`qa/mutation.json`) and runs the unit tests against each mutant. Score below `break` (start 60%) fails. Surviving mutants are listed in the report: the reviewer reads them as "this line has no real test".
- `qa-acceptance`: the QA tests that are live.
- Real integrations a sandbox cannot reach (SoundCloud) run in Actions on a schedule and on demand (`qa-real-sc`), with results as check annotations a thread reads over REST.

## 4. Exploratory session before G4
After the last lane merges, deploys and `stand-smoke` is green, the orchestrator starts a fresh QA thread: `Follow factory/agents/qa.md, mode explore. Spec NNN, stand <url>`. It runs 2-4 charters from §3b plus the G4 demo, 60 minutes total, on the live stand with Playwright (and the built-in browser for real audio), saves screenshots to the project files, and files each bug as an issue labelled `bug` with severity. P1/P2 bugs become fix lanes (with a QA regression test) before the G4 card; P3 go to the digest. This replaces the implementer's own QA pass (factory#15).

## Quality metrics (REPORT.md "Качество", G4 digest "Качество")
- **Criteria coverage**: QA-owned live tests / scenarios of the spec (`trace.py`). Target 100% at G4.
- **Mutation score** of code changed by the spec's lanes (from each lane's `qa-mutation` annotation). Target ≥ 70%.
- **Bugs found by QA** before G4, by severity.
- **Escaped defects**: bugs Yuri finds at or after G4 (issues labelled `bug` + `escaped`). The number that matters most; target 0.

## Cost
QA threads run on Sonnet: acceptance about one thread per spec lane, exploratory one per spec. CI minutes: mutation on changed files only (a whole-product baseline of SC Radio took 5 min on 4 cores). Opus only if a QA thread fails twice on the same scenario.

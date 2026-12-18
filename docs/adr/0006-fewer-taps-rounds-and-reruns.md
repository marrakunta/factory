# ADR 0006: Fewer taps, review rounds and reruns; screens and honest stand-ins before G4

- Status: Accepted
- Date: 2026-12-14
- Door: two-way

## Context
Retro of 2026-12-14 (private artifact). The owner picked items 1-8 and 11 of its ranked list, and asked that wall-clock time and CI minutes are not spent on runs that change nothing. Measured that day:
- Two gates needed a second tap: auto mode lets a merge through only when the user's own words name that exact action ([auto mode config](https://code.claude.com/docs/en/auto-mode-config)); a card that named no PR, or a tap in another thread, did not count. `autoMode.allow` is not read from repo settings and `/auto-mode-setup` does not run in cloud sessions, so config cannot fix it.
- `next_step.py` treated an old red `qa-guard` run (before labels were set; `cancel-in-progress: false`) as current.
- unfold spec 001 took 19 threads for 7 lanes; specs 002-004, each run by one long build thread and one reviewer thread, about 4 for three specs.
- unfold#53 and factory#17 took 4 review rounds each; findings came in instalments.
- SC Radio: the phone/desktop layout and "ready but silent" SoundCloud tracks were found by the owner, not the factory; a QA stand-in missing one client path produced a false bug (sc-radio#15); a hand-flipped expectation was left in a QA PR (unfold#54).
- CI ran the QA acceptance suite twice per PR (inside `make verify` and in `qa-acceptance`): about 3 min per PR on SC Radio. Main re-ran every suite already green on the merged PR head; docs-only PRs ran the full build and e2e.

## Decisions
- **D1. A gate card names the action and every PR** (`next_step.py card <owner/repo#N> ...` prints it). The thread that posts it merges all of them after the yes. When PRs live in several threads, one thread owns the merge of all of them. Extends ADR 0004 D1.
- **D2. Review in one pass, at most three rounds.** (Rounds superseded by ADR 0008 D3: two rounds.) Round 1 reports every finding it has, with the reviewer's "do not flag" list applied (`skills/review.md`); P2 that is not cheap and P3 become friction issues, never a reason for another round. Round 2 is a delta. Round 3 is a closing round: only the P1s still open from round 2. A third `CHANGES` stops the PR ("Needs you"). Supersedes the 4-round stop of fleet.md.
- **D3. One build thread and one reviewer thread per spec** by default. The build thread runs the spec's lanes one after another (two in parallel only on disjoint files); the reviewer thread takes every round of every lane PR of the spec by message. Builder and reviewer talk directly (`message_thread`); the coordinator dispatches, re-shows gate cards and posts one line per batch, and relays nothing else.
- **D4. Done contract.** Every lane PR opens with "## Done contract": 3-8 lines of what counts as done and how it is checked (commands, scenarios, screens and widths). The reviewer judges the diff against it and the spec. `next_step.py` checks the heading.
- **D5. Experiment, one spec only: end-of-spec review for `risk:low` lanes.** With the label `review:end-of-spec` a `risk:low` lane PR (not spec, not QA) merges on green CI and green QA tests without its own review; the spec's last lane (it changes `PRODUCT.md`) gets one full Opus review (superseded by ADR 0014 D2: Fable) of every lane since the spec merged, plus the live stand. `risk:medium` and `risk:high` keep their own review. After that spec, REPORT.md compares threads, time to G4 and bugs found at G4 with the spec before, and the factory keeps or drops it.
- **D6. Screens at three widths.** Every lane that changes UI attaches screenshots at 360, 768 and 1440 px in both themes (`qa/tools/screens.mjs`). Specs with UI state the layout per width (phone, tablet, desktop). QA explore compares the stand with the approved prototype on a rubric: layout per width, visual craft, function.
- **D7. Honest stand-ins.** A fake of an external service (SoundCloud widget, model provider) lists the real behaviours it imitates, and a contract check runs the same assertions against the real service in Actions. Before filing a bug found with a stand-in, QA checks the stand-in covers the client's path. QA proves a test can fail with `qa/tools/flip_check.py`, which flips a copy and never the file; `guard.py` refuses a committed flip copy.
- **D8. Real signal, not just events.** A real-integration check asserts what the user perceives (audio level for SoundCloud), not only the API event (READY).
- **D9. Nothing runs for nothing** (`docs/process/ci-time.md`): CI runs each suite once per commit (QA acceptance only in `qa-acceptance`); docs-only PRs and main pushes identical to an already-green PR head skip the heavy suites (`qa/tools/ci_scope.py`, still reporting success); browsers are cached; mutation stays on changed files (narrowed to changed lines by ADR 0007); threads run lint, unit and the affected e2e locally and leave the full suite to CI, and never re-run a suite that passed with no file changed.

## Options considered
| Option | For | Against |
|---|---|---|
| `autoMode.allow` rule for merges | No card wording needed | Not read from repo settings; not settable from cloud sessions |
| Path filters at workflow level | Simplest | Required QA checks would go missing and block merges |
| Claude Code Review / BrowserStack | Strong review, real devices | $15-25 per PR, Team/Enterprise only; paid device cloud |
| Drop per-lane review for `risk:low` everywhere now | Biggest saving | Untested; D5 tries it on one spec first |

## Consequences
One tap per gate. Fewer threads and coordinator turns per spec. Review rounds bounded at 3. Layout and silent-integration bugs move from G4 to the lanes and QA. CI minutes per PR drop (QA suite once; docs-only PRs in seconds). Risk: `ci_scope.py` decides wrongly; it fails safe (any doubt means a full run) and is QA-owned.

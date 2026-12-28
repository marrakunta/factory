# ADR 0003: Token budget: workers read only their brief, scripts wait, review by risk, Sonnet for low and medium reviews

- Status: Accepted
- Date: 2026-12-14
- Door: two-way

## Context
The owner runs the factory on a $100 subscription; limits must go to product work, not process overhead. Measured on spec 001 so far (unfold PRs #10, #15, #16, #21, friction #12, #14, #18, #20):
- 4 merged lanes took 10 worker threads (4 implementers, 6 review rounds), all on Opus. 2 of the 6 reviews were avoidable: T2 was re-reviewed only because a parallel lane (T3a) touched the same files (#20), and T3a and T3b were two lanes over the same provider files.
- Every worker thread read `fleet.md` in full (10.5 KB) plus the whole spec (7.8 KB) and whole ADRs, about 24 KB before any work; about 1 KB of it was relevant to a lane.
- 4 of 7 CI runs on unfold main were triggered by `REPORT.md` commits; 2 main runs were cancelled by the next push (#12).
- `next_step.py` answered `WAIT` while CI ran, and each re-run was a full model turn of the orchestrator.
- Every thread start cost a project-chat line; lanes, not scripts, wrote lane issues and checked PR forms.

## Decisions
- **D1.** Workers do not read `fleet.md`. `agents/implementer.md` and `agents/reviewer.md` are self-contained; the worker's brief is the output of `scripts/brief.py` (the lane issue or PR form plus only the cited spec decisions, scenarios and ADR decisions).
- **D2.** `fleet.md` is for the orchestrator only and stays under 6000 bytes (CI: `scripts/check_fleet.py`). Detail that is not needed on every step lives in `docs/process/` and is read only for its step. Gate wording moved there unchanged.
- **D3.** The orchestrator reads everything at session start and after compaction only; in between, `REPORT.md` and `next_step.py` output are the state.
- **D4.** Deterministic steps are scripts: `open_lanes.py` (lane issues from the spec task table), `next_step.py` (PR form check before review, `--wait` polls CI inside one call, prints review mode and model), `lane_cost.py` (cost line in `REPORT.md`). `REPORT.md`-only commits carry `[skip ci]`. _(superseded by ADR 0004 D2: status rides in work PRs.)_
- **D5.** Review by risk (models superseded by ADR 0013 D1: Fable for spec and `risk:high`): spec PRs and `risk:high` get a full review on Opus; `risk:medium` a full review on Sonnet; small `risk:low` (≤ 400 changed lines) a light review (diff and cited decisions only) on Sonnet; later rounds review only the delta. Every PR still gets an independent review.
- **D6.** Tasks are split by files, not size; at most 2 lanes at once and never two on the same files (was 3).
- **D7.** Superseded by D11. Implementers run on Sonnet; Opus only for the orchestrator and for spec and `risk:high` reviews. The orchestrator picks the model when it starts a thread.
- **D9.** The owner decided (2026-12-14, decision card): a `risk:low` code PR whose latest review has no P1 merges after its fix commits on green CI, without another review round. `next_step.py` enforces it. Medium, high and spec PRs always get a delta review. _(The one named exception to ADR 0027 D1; see its D2.)_
- **D10.** Every review mode, light included, checks that the risk label is honest; a diff in a high-risk area labelled lower is P1, so it cannot skip G3 through a light review.
- **D11.** Supersedes D7. The owner decided (2026-12-14): implementers run on Opus. Reviewers stay by risk (D5). The Opus row of the before/after table no longer holds for implementer threads: about 9-10 of ~13 threads stay on Opus.
- **D8.** `REPORT.md` gets a "Стоимость" section: threads, review rounds and CI runs per lane.

## Before / after (spec 001, 7 tasks)
| | Before (measured, extrapolated to 7 tasks) | After (estimate) |
|---|---|---|
| Worker threads | ~17 (7 lanes + ~10 reviews) | ~13 (6 lanes + ~7 reviews) |
| Of them on Opus | all ~17 | ~9 (6 implementers per D11, spec review, T2 and T3 reviews) |
| Context read at worker start | ~24 KB implementer, ~23 KB reviewer | ~6 KB implementer, ~7 KB reviewer |
| `fleet.md` for the orchestrator | 10.5 KB, re-read often | 5.6 KB, at start and after compaction |
| Orchestrator turns per CI wait | 1 per poll (several) | 1 |
| CI runs on main from `REPORT.md` | 4 of 7 | 0 |
| Review rounds spent on PR form | possible every lane | 0 (script checks it) |

The largest saving is the model mix (D7) and fewer threads (D5, D6); smaller reads (D1-D3) save on every thread start. Measured, not estimated, from the next spec on via the "Стоимость" line.

## Options considered
| Option | For | Against |
|---|---|---|
| Keep everything on Opus | Strongest model everywhere | Burns the subscription limit on routine lanes |
| Skip review for `risk:low` | Cheapest | Removes the independent check; rejected |
| Light review for small `risk:low` (chosen) | Keeps an independent check, fraction of the cost | Can miss issues outside the diff |

## Consequences
Partly supersedes ADR 0002's Consequences ("capped at 3 lanes": now 2). Revisit after spec 002 using the "Стоимость" numbers.

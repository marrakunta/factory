# ADR 0025: Threads run on Opus 5.6, and the coordinator sets the effort

- Status: Accepted
- Date: 2026-12-28 (the owner's decision: 2026-12-26, project instructions)
- Door: two-way
- Supersedes: ADR 0017 D2 (effort by work). Changes: the model versions in ADR 0013 D1 and ADR 0020 D1.

## Context
On 2026-12-26 the owner changed the dispatch rules in the project instructions: a newer model version and a two-level effort rule. The repo still named the 5.5 models and left every non-review thread on the default effort. The daily rule sync (`skills/sync.md`) records the change here.

## Decisions
- **D1. Models.** Threads run on Opus 5.6 (`claude-opus-5-6`) unless a rule names another model. Sonnet is `claude-sonnet-5-6`; Fable stays `claude-fable-5-2`. Who does what is unchanged: the table in `docs/process/threads.md`.
- **D2. Effort.** The coordinator picks the effort and sets it when it starts the thread, without asking the owner. `high`: hard causes and costly mistakes (physics and driving, light and shadows, architecture, specs, research, hard debugging, `risk:high` reviews). `medium`: everything else (small finishing work, assets, sorting and cataloguing, `risk:low`/`medium` reviews, scheduled checks).
- **D3. Step up on failure.** A lane that fails review or CI on `medium` goes to `high`. The Fable takeover after a second failure (ADR 0016 D3) is unchanged.

## Options considered
| Option | For | Against |
|---|---|---|
| Leave the repo as is | No PR | Threads briefed from the repo would start on the older model and at the default effort, against the owner's decision |

## Consequences
Routine lanes spend less of the weekly limit; a wrong `medium` costs one failed round before it is raised. `xhigh` and `max` stay for the owner's explicit ask (from ADR 0017 D2).

# ADR 0020: Owner decisions of 2026-12-20 and 2026-12-21 (Fable pause, finish week, QA in the lane branch, cloud first)

- Status: Accepted
- Date: 2026-12-21
- Door: two-way
- Pauses: ADR 0016 and the Fable rows of ADR 0013 D1 until 2026-12-28 (except the takeover, ADR 0016 D3). Changes: ADR 0005 and `docs/process/qa.md` (where QA tests land).

## Context
The owner made four process decisions on cards and in the project instructions on 2026-12-20 and 2026-12-21. They were followed in practice (spec 011 of sc-radio carried its QA tests in the lane PR, sc-radio#64) but the repo still described the old rules. The daily rule sync (`skills/sync.md`) records them here.

## Decisions
- **D1. Fable paused until 2026-12-28** (project instructions, 2026-12-21): it eats the shared weekly limit. Wherever the repo says Fable (writing specs, spec and `risk:high` reviews, red team, research, end-of-spec evaluator), use Opus (`claude-opus-5-5`). Fable only for a lane that failed review or CI twice on Opus (ADR 0016 D3).
- **D2. "Finish, don't improve" until 2026-12-28** (owner's card, 2026-12-20): factory PRs only for broken things; no new process threads or audits. Open tails close first. Recording a rule the owner already decided (this sync) is not a new process change. _Lifted by the owner on 2026-12-25 for harness work only (ADR 0022); the rest holds until 2026-12-28._
- **D3. QA tests go into the lane branch** (owner's card, 2026-12-20): the QA thread stays separate and never builds, but pushes tests-only commits (`qa/acceptance/` only) into the lane's branch: one PR per lane, no separate `qa` PR, no `qa/pending.txt` lines for that lane, no extra card. The implementer never edits those commits' files. This generalises the small path (`docs/process/small-path.md`, ADR 0014 D1). Open follow-up: `guard.py` still allows tests outside a `qa` PR only with the `tweak` label; it must accept QA commits in any lane PR before Actions come back on 2027-01-01 (until then the guard does not run in CI). _Done 2026-12-28 (factory#49): tests are accepted in any lane PR in commits of their own; each product takes the new `guard.py` in a `qa-tooling` PR._
- **D4. Cloud threads are the default** (owner, 2026-12-20). The owner's Mac (Remote Control or folder access) only for iOS builds (phrases), Ableton work, creating repositories, and steps that need the full guard hooks.

## Options considered
| Option | For | Against |
|---|---|---|
| Leave the repo as is until 2026-12-28 | No PR during the finish week | Threads briefed from the repo would start Fable threads and separate QA PRs against the owner's decisions |

## Consequences
On 2026-12-28 D1 and D2 end by themselves: the next sync removes the paused notes unless the owner extends them. _2026-12-28: D2 ended. For D1 the owner has an open card (extend, end, or specs only); the pause stays in force until he answers._ D3 needs the guard change above before the next spec runs with Actions on.

# ADR 0026: A queue and a goal decide what is built, not the last message

- Status: Accepted
- Date: 2026-12-28
- Door: two-way
- Amends: ADR 0022 D3 (an owner's remark may wait its turn), ADR 0014 D1 (tweaks queue too).

## Context
The process says in detail how work is done and nothing about which work is worth doing. The coordinator started on each idea, report or remark as it arrived. Ideas are plentiful, building is cheap and the weekly limit is shared by all products, so the likely failure is a lot of good work on secondary things. On 2026-12-28 the owner asked for prioritization and gave its design; this ADR records the first stage of it.

## Decisions
- **D1. Information is not an order.** What the owner sends (idea, study, remark) is saved and placed; it does not start work. Direct orders do. Questions are answered at once. Small tasks and ordinary defects wait their turn too.
- **D2. Shared rules, separate queues.** The rules live here (`skills/prioritize.md`, `docs/process/prioritization.md`). Each product has its own goal in `docs/focus.md` and its own queue.
- **D3. GitHub issues are the only queue.** One `queue:` label per item: inbox, now, next-1 to next-5, later, parked; `blocked` is an extra mark. The order of Next is in the label itself, because issues have no order of their own.
- **D4. Ordered filters, no score.** Harm and promises, current goal, main constraint, cost of waiting and what it unlocks, evidence, cost. An item enters work only with a reason why it goes before a named alternative.
- **D5. Interrupts are a short list** (`docs/process/prioritization.md`). Everything else waits for the end of the running task.
- **D6. The goal is the owner's.** The coordinator drafts it and proposes changes on a card; the order inside the goal is the coordinator's.
- **D7. An idle slot is allowed.** No worthy work means no lane.
- **D8. Tools later.** Scripts for starting and checking, slot reservation between projects and metrics wait for about a week of real use.

## Options considered
| Option | For | Against |
|---|---|---|
| One queue for all products | One place to look | Products run from separate projects; a game task would compete with a radio bug without a common goal |
| A numeric score (RICE, WSJF) | Looks objective | No usage data; the inputs are guesses and the sum hides them |
| `queue:next` plus an ordered list in a file or a pinned issue | Fewer labels | A second hand-kept list that drifts from the issues |
| GitHub Projects board | Has an order | Needs GraphQL, which cloud threads cannot use |
| Scripts first | Hard limits from day one | Would fix rules nobody has tried yet |

## Consequences
Every message costs a little sorting, and the owner sees where it went. Moving an item inside Next can mean relabelling up to five issues. Until the scripts exist the limits rest on the coordinator. Revisit after a week: what was placed wrongly, and how often the owner had to correct the order.

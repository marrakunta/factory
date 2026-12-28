# Prioritization: how the queue works

Read when sorting the queue or choosing the next work; the steps are in `skills/prioritize.md`. ADR 0026. These rules are shared by every product; each product keeps its own goal (`docs/focus.md`) and its own queue (its GitHub issues).

## Goal first
| Level | Says | Changes |
|---|---|---|
| Vision | why the product exists | rarely |
| Current goal | the result we want now | every few weeks, by the owner on a card |
| Milestone | what becomes possible next | when reached |
| Task | one concrete action | all the time |

The first three are in `docs/focus.md` (template: `templates/product-focus.md`, in the owner's language). A focus marked "draft" is used as is until the owner confirms or corrects it. Priority belongs to a task only relative to the goal: when the goal changes, all of Next and Later is sorted again.

## States
One `queue:` label per item. `scripts/setup_labels.sh` creates them.

| Label | Holds | Limit |
|---|---|---|
| `queue:inbox` | not sorted yet | empty by the next standup |
| `queue:now` | work under way | 2 per product, inside the shared lane limit |
| `queue:next-1` to `queue:next-5` | ready, in this order; gaps are fine | 5 |
| `queue:later` | worth doing, no turn yet | none |
| `queue:parked` | waits for an event, named in the issue as `Back when: ...` | none |

- `blocked` is a mark on top of a state, with `Blocked by: ...` in the issue. A blocked item keeps its place and stays visible; the next one is taken instead.
- An item is what gets chosen as a whole: an idea, a bug, a spec. The `lane` issues of a spec follow their item and need no label; a product that picks lane by lane labels the lanes instead.
- `friction` issues are sorted in the Monday weeding: fixes in documents ride in its PR, the rest gets a `queue:` label as maintenance.
- Bugs QA finds in a spec that is not accepted yet, and the owner's remarks on it (a G4 "no", `docs/process/gates.md`), belong to that spec, not to the queue.
- A paused product still collects its items; nothing in it is started.
- An idea that belongs to no product is not queued here: the coordinator says where it was saved.

## Kinds of work
Name one in the issue: incident, defect, product, quality, foundation, research, experiment, maintenance, commercial, observation. An observation is a problem without a chosen solution; it is never built as it stands.

## Order: filters, not a score
Compare two items filter by filter; the first clear difference decides. There is no total number: the inputs are judgements, and a sum would only look exact.

1. **Harm and promises.** A product in use is broken, data is at risk, or a confirmed date is near. A small defect does not pass this filter.
2. **Current goal.** It moves the goal directly, not "also useful".
3. **Main constraint.** It removes what the focus names as the thing holding the goal back.
4. **Cost of waiting, and what it unlocks.** What a month's delay costs; which named later work gets cheaper. Reuse counts only with real users: existing ones or items in Next.
5. **Evidence.** Seen on the stand, measured, or reported more than once beats a guess. A repeated remark counts by who saw it and how much it spoils, not by the count alone. Weak evidence and high value: queue the cheap test, not the build.
6. **Cost.** All else equal, the cheaper one, counted with review, QA and documents.

## When running work is interrupted
| Event | Interrupt? |
|---|---|
| The product does not start, or a release broke it | yes (`docs/process/stand-smoke.md`) |
| Data loss or a critical security hole | yes |
| Something makes the running work pointless | yes |
| The owner says to switch now | yes |
| A remark for the third time, or a new confirmed date | no; its place is reconsidered now |
| A new idea, a study, a small visual defect, a five-minute task | no |

Otherwise the order changes only between tasks. An interrupt is written in both issues: what was pushed out, in what state, and why.

## The second slot
The first lane works on the main constraint. A second one, if the shared limit allows it (`docs/process/threads.md`), takes the first that applies: an independent check of the first lane's result; preparation of the next item; a confirmed blocker; a cheap test that removes doubt; the next independent item in Next; nothing.

## Rhythm
- **Every message:** sorted when it comes (`skills/prioritize.md`, step 1).
- **Weekday standup:** Inbox emptied, the queue block shown (`skills/standup.md`).
- **Monday weeding:** `queue:parked` items whose event happened, `blocked` items whose blocker is gone, and items without a label. Later is not re-read in full: only items with new evidence.
- **Goal changed:** Next and Later are sorted again, once.

## Not built yet
After about a week of real use, from the mistakes seen: a script that says whether the next item may start (slot, dependencies, files, limits), a script that checks the queue's labels, slot reservation between projects that share a limit, and numbers (share of work on the goal, unplanned work, interrupts, rework). Known gap: `scripts/open_lanes.py` reads a dependency on another spec's task ("008 T2") as this spec's own T2; check such lines by hand.

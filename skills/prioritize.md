---
name: prioritize
description: Decide what the factory works on. Sort every incoming message into the product's queue, pick the next work from its top, and close the loop after it lands. Run by the coordinator; ADR 0026.
---

# Prioritize: only what matters is in work, nothing is forgotten

What the owner sends is information, not an order to build. The queue is the product's open GitHub issues with one `queue:` label each; there is no second list. States, filters and the interrupt table: `docs/process/prioritization.md`. The product's goal: its `docs/focus.md`.

## 1. A message arrives
1. **What is it?** A question: answer it now. A direct order: do what the table below says. Anything else (idea, remark, report, bug) goes on to step 2.
2. **Save the problem, not the solution.** "The city looks empty" is not "add 100 pedestrians". The proposed solution goes into the issue as one option.
3. **Look for it first** in open and closed issues, specs and decisions. Already there: add his words and the date as a comment, and check whether its place still holds. One problem is one issue.
4. **Place it** with the filters. Only what may enter Next needs the seven answers (section 2, step 3); for the rest, problem, source and state are enough. Not sure: `queue:inbox`, sorted the same day or by the next standup.
5. **Answer in one line**: where it landed, after what, and that nothing was started. Do not ask him where to put it.

| He says | Do |
|---|---|
| "What if we added X?" | Save as `queue:later` or `queue:parked`, linked to its neighbours |
| "Look at this report" | Read it by "A report or study" below |
| "X looks wrong again" | Comment on the existing issue; reconsider its place |
| "This has to be done" | Place it by the filters and say why there |
| "Do this next" | `queue:next-1`, the others move down; a sixth goes to `queue:later` |
| "Drop that, do this" / "urgent" | Interrupt: say what stops, in what state, and when it returns |
| "Not now" | `queue:parked` with the event that brings it back |
| "Not needed" | Close with the reason |

**A report or study** never becomes a batch of tasks. Sort each point into: matters for work in Now or Next (comment on that issue); a constraint for a later stage (comment on the issue of that stage); an opportunity of its own (one `queue:later` or `queue:parked` issue; closely related points share one); reference (link the source, no issue). Answer with those four counts, what changed in the queue, and "nothing was started".

## 2. A slot is free
1. Read `docs/focus.md`, the issues in Now and Next, and the lane limit (`docs/process/threads.md`). No focus yet: draft one first (`templates/product-focus.md`), show the owner one card, and go on by the draft meanwhile.
2. Take the lowest `queue:next-N` that is not `blocked` and whose files no running lane touches.
3. Its issue answers these in a line each. Missing answers are written now, before any thread starts:
   problem; how it moves the current goal; cost of waiting a month; what it unlocks or makes cheaper; how sure we are and from what evidence; full cost with review and QA (S, M, L); a cheaper way to the same result or to test the guess.
4. Add **Done when** and **Why before #N**: one concrete reason it beats the next candidate. No such reason: the order is wrong, fix it first.
5. Set `queue:now` and start the normal flow (`fleet.md`): spec, lane, or the small path.
6. Nothing in Next is worth its cost: start nothing and say so in the standup. An idle slot is a fine result.

## 3. Work landed
1. Compare the result with **Done when**, and the cost with the estimate; one line in the issue, then close it.
2. Remove `blocked` where this was the blocker, and wake parked issues whose event this was.
3. Did the main constraint in `docs/focus.md` change? Then re-order Next. A changed goal is the owner's: propose it on one card.

## Never
- Start building because an idea came last, is small, is easy or is interesting.
- Widen running work with improvements next to it.
- Open several issues for one problem, or treat a study's advice as a requirement.
- Fill a free slot with low-value work.
- Build shared infrastructure without at least two named users, existing or in Next.
- Change the product's goal yourself.

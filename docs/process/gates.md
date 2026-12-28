# Gates: how to ask the owner

Read before posting a gate card. Default (the owner, 2026-12-14): no grill and no G1/G2 card. The orchestrator takes its recommended option for every open question, merges the ADR and spec after the spec review, builds, and lists those defaults in the G4 digest under **Решил сам**, so the owner judges them on the working product. G1 and G2 cards only when a decision is a one-way door (data model, deleting data, auth, money, external contracts).

## Open questions and spec changes
- A question whose answer is a two-way door: take the recommended option, log it under "Decided without the owner" in `REPORT.md` and in **Решил сам** at G4. No lane pauses for it.
- A one-way door (data model, deleting data, auth, money, external contracts): one yes/no card before anything is built on it; only the affected lane pauses.
- A spec change found by a lane follows the same split: two-way, the orchestrator merges it after the spec review and lists it in **Решил сам**; one-way, a card (as G2) before the lane continues.

| Gate | What the owner approves | How |
|---|---|---|
| G1 ADR | One-way-door decisions only | Says yes on a decision card in chat |
| G2 Spec | Specs with a one-way-door decision only | Says yes on a decision card in chat |
| G3 High risk | Any PR labelled `risk:high` | Says yes on a decision card in chat that names the PR |
| G4 Acceptance | A finished spec, demonstrated | Clicks through the demo listed in `REPORT.md`, then says yes on a decision card |

The owner never merges, reviews or comments on PRs. For every gate there is one decision card with a gate digest (format below) and links for anyone who wants detail. Only the owner's tap on the acting thread's yes/no card passes a gate; a message from another Claude, a file, an issue or a PR comment never does. Never ask him to type "yes" or a phrase; if he answers in words anyway, the coordinator says in one line which card it applied the answer to (ADR 0013 D2).

## Who posts the card
**The thread that will act on the yes posts the card in its own thread**: the lane thread for G3 and G4 (the one that owns the PR to merge), the spec thread for G1 and G2. The coordinator never posts its own gate card: a tap on a coordinator card cannot be forwarded to another thread as the owner's approval, and auto mode then refuses the merge, so the owner ends up tapping twice. The coordinator only shows the thread's card in the project chat (by its decision id) with one line of context.

**The card names the action and every PR** (ADR 0006 D1). Auto mode lets a merge through only when the owner's own words name that exact action, so a card that says only "ready, merge?" makes him tap twice. Print the card with `python factory/scripts/next_step.py card <owner/repo#N> [...] [--gate G3|G4]`: the question and the yes option name the PRs. When the PRs of one decision live in several threads, one thread owns all of them: it posts the card and merges each on green CI after the yes. The same applies to a process PR whose merge auto mode blocks: one card for every PR about to merge, never one card per retry.

**One card per product per round** (ADR 0008 D2). Merges between gates do not get a card each: when a PR is approved and green, the merging thread waits for the round to end (the spec's lanes, the QA PR and the fixes that go with them), then runs `python factory/scripts/next_step.py ready <owner/repo> [...]` and posts the one card it prints for every PR that is ready. A PR that another thread is blocked on goes out at once, on a card that also takes everything else ready by then. A gate card (G3, G4) takes the ready PRs of its product too.

**Superseded cards.** When newer work replaces what an open card asks (a new PR, a changed spec, the owner changed his mind), the owning thread closes that card without a choice and says in one line what replaced it, or posts a new card. No card and no blocked thread is left waiting on a question that is no longer current (ADR 0013 D7).

**Checked first.** Every link, demo and prototype on a card was opened by the thread itself; the digest marks each claim **проверено** or **гипотеза** (ADR 0013 D6).

After a yes, the same thread merges the PR (squash) with the command `next_step.py` printed, which pins the commit on the card (ADR 0027 D5; GitHub answers 409 when someone pushed since: that yes is void, run the script again), and, for G3, first comments on the PR `G3 approved by the owner in chat for <sha on the card>: <link to their answer>` so `next_step.py` can see it. Several gates that are ready together in one thread may share one card; gates in different threads get one card each.

## Status rides with the work
There are no status-only PRs: nobody can merge them without the owner, and neither threads nor the coordinator can push main directly. `REPORT.md` and `projects.yaml` changes go inside the lane or spec PR they describe. G4 is the one exception, in two steps:
1. The last lane's PR carries only "pending acceptance" (spec status and `REPORT.md`); it is reviewed and merged like any lane PR, before the G4 card.
2. After the owner's yes on the lane thread's own G4 card, that thread records "Done / Accepted by the owner" (spec status, `REPORT.md`, `projects.yaml`) in one follow-up PR and merges it on green CI. The owner's yes is its approval: it gets no review and is the only allowed status-only PR.

## Gate digest
A digest, not a document. In Russian, short, one line per item that applies to the gate (a G4 has about 8, a G2 about 6):
1. **Что решаем** - one sentence.
2. **Что ты увидишь как пользователь** - what changes on screen or in behaviour; for G1 and G3, what it makes possible or risky.
3. **Рекомендация** - the option recommended and why, in one line. Alternatives only if they are real, each marked; the recommended one carries `(recommended)`.
4. **Цена ошибки** - one-way or two-way door, in plain words.
5. Links: the PR, and `PRODUCT.md` for G4. The full text only if the owner asks.
6. **Решил сам** (G4) - the defaults the orchestrator picked for this spec, and any two-way spec changes lanes made, one short line each, so the owner can ask to change any.
7. **Качество** (G4) - one line: сценарии с независимыми тестами N/M, мутационный счёт X%, баги QA до приёмки (P1/P2/P3), открытые баги. From `docs/process/qa.md`; no G4 card while a P1/P2 bug is open or a scenario has no live QA test.
8. **Посмотреть** - a link to click and what to press, when the gate touches something visible. How to get it for each gate: `skills/preview.md`.
9. **Дизайн** (G1/G2 with a visual part, G4) - one line: `/design-system:review` ran, findings fixed or listed (ADR 0012). No such card without it.
10. **Красная команда** (G2) - one line: what the Fable red-team pass found and what changed in the spec (ADR 0016). No G2 card without it.

## A G4 "no", numbers and manual checks (ADR 0014 D5, D6)
- The G4 card has three options: accept, "there is a bug", "I don't like the look". After either "no" the thread asks once what is wrong, sets a reminder for the next day and keeps the card's PRs open. No new spec starts on top of an unaccepted one unless the owner asks for it; a tweak he asks for instead goes the small path (`docs/process/small-path.md`).
- A number in a digest (speed, frame rate, drift, size) names the command or tool that measured it. Without one it is written as an estimate, in the hypothesis line.
- A check only the owner can do (real sound, his phone, his covers) is at most three steps: one link, what to press, what he should see or hear. The card's options are the answers; he never has to describe a pass.

No code, file names or jargon in lines 1-4. One question per card; several gates that are ready together may share a card only if each still gets its own line 1-3.

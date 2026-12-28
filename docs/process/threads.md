# Threads: models, ownership, approvals, lab work, the owner's computer

Read when starting or briefing a thread, before asking the owner anything, and before any work on the owner's computer. ADR 0013, ADR 0025.

## Models (D1)
**Fable paused** (owner, ADR 0020 D1): the pause was set until 2026-12-28 and the owner's card on extending or ending it is open since that morning. Until he answers, every Fable row below runs on Opus (`claude-opus-5-6`), except the takeover of a lane that failed twice on Opus.

Threads run on Opus unless a row below names another model (ADR 0025 D1).

| Work | Model |
|---|---|
| Implementer lanes, process PRs | Opus (`claude-opus-5-6`) |
| Writing specs; spec reviews and the red-team pass; `risk:high` reviews | Fable (`claude-fable-5-2`) |
| A lane that failed review or CI twice on Opus (takeover, label `fable`) | Fable |
| Research, red team, ML and architecture design, debugging where Opus is stuck | Fable |
| Reviews of `qa/` PRs | Opus |
| End-of-spec evaluator (trial, ADR 0014 D2) | Fable |
| `risk:low`/`medium` reviews, process PR reviews, QA threads, scheduled checks | Sonnet (`claude-sonnet-5-6`) |

Review mode and model per PR (`next_step.py` prints both):

| PR | Review | Reviewer model |
|---|---|---|
| Spec, or `risk:high` | full | Fable |
| `risk:medium` | full | Sonnet |
| `risk:low`, under 400 changed lines | light: diff and cited decisions only | Sonnet |
| Touches `qa/` or `qa*` workflows | full | Opus |
| Round 2 (the last) | closing delta: open P1s, what the fix broke | as the first round |
| `risk:low` + `review:end-of-spec` (trial, ADR 0014 D2) | none; last lane: whole spec and the live stand | Fable |
| `tweak` (small path, `docs/process/small-path.md`) | light, one round; full when it carries `qa/` commits | Sonnet; Opus with `qa/` commits |

Fable draws from the same weekly all-models limit as Opus and Sonnet and uses it up faster; its own bar is only a cap, so unused Fable quota is not free. Use it where a stronger mind pays off (plan limits, checked 2026-12-18). Implementation stays on Opus, except the takeover below.

## Fable on specs and stuck lanes (ADR 0016)
- **Specs are written on Fable.** The spec thread runs on Fable and follows `skills/spec.md`. The lanes it describes are built on Opus.
- **Red team before G2.** The product's spec-reviewer thread (Fable, never the thread that wrote the spec) does the spec review and, in the same round, a red-team pass: how this spec fails for the user, what it forgot, which decision is a hidden one-way door, what is cheaper to cut. Findings are P1-P3 like any review. A G2 card is posted only after that pass, and its digest carries one line with what the red team found and what was changed.
- **Takeover.** When a lane PR gets its second `CHANGES`, or its CI fails twice on fixes by the Opus thread, the lane goes to a Fable thread: label `fable` on the PR, the Opus thread stops, the Fable thread owns the PR from then on (fix, one more closing delta, merge card). `next_step.py` prints the handover for the review case; the CI case is counted by the owning thread. If the Fable thread also fails, the lane stops for the owner.

## One owning thread per PR (D3)
- The thread that opens a PR owns it to the end: fixes, the merge card, the merge, the follow-up. Its PR body names it on the "Requested by" line (the project-thread link).
- Reviews and QA results go back to the owning thread (`message_thread`), never only to the chat.
- Each product keeps one standing **spec-reviewer**, one **code-reviewer** and one **QA** thread per spec. Every new review or QA round of that spec goes to it by message; a new one starts when none exists, the model differs, the spec passed G4, or the thread was quiet for 24 h ("Token budget" below).

## Token budget (ADR 0017)
- **Short-lived standing threads.** A reviewer or QA thread serves one spec (for `factory`: one day of process PRs) and is resolved when the spec passes G4. A standing thread quiet for 24 h is resolved too, and the next round starts a new one from its brief. Why: after a pause the prompt cache is cold and the next message pays for the whole history again; a new thread pays only for its brief.
- **Effort by work** (ADR 0025 D2, replaces ADR 0017 D2). The coordinator picks the effort and sets it when it starts the thread, without asking the owner:
  - `high` where the cause is hard to find or a mistake is costly: architecture, specs, research, hard debugging, `risk:high` reviews, physics and driving, light and shadows.
  - `medium` for everything else: small finishing work, assets, sorting and cataloguing, `risk:low`/`medium` reviews, scheduled checks.
  - A lane that fails review or CI on `medium` goes on at `high`; a second failure on Opus is the Fable takeover above.
  - `xhigh` and `max` only when the owner asks.
- **Scheduled tasks.** Each run starts a new thread and runs on the project's model and effort: a task's own model cannot be set (update refused, 2026-12-21), and `switch_model` acts only on the owner's own words, which a scheduled prompt is not. So scheduled tasks run on the project's model (Opus today); keep them short. Each run reads `fleet.md` only when its skill names it (the rule sync does), keeps its state in a project memory file, and resolves itself. No scheduled task wakes one long-lived session.
- **Research threads.** Standard web search first; extended search only when the standard result is thin or stale. The first report comes after at most 15 searches and page reads and says how many were used; more only for a named open question. No subagents or deep research unless the owner asks.
- **No third-party token savers.** Output compressors and "terse answer" skills (RTK, Caveman, Context Mode and the like) are not installed: independent measurements show no reliable saving on Claude Code and often a higher bill (sources in ADR 0017).

## Two projects, one limit
berlin-drive runs from its own claude.ai project since 2026-12-27, by the same rules. The weekly limit is shared, so "at most 2 lanes at once" counts lanes of both projects together.
- One lane may always run in each project. Before starting a second one, the coordinator asks the other project in one message how many lanes run there, and starts it only when the answer is none. No answer: stay at one. The same question from the other project is answered at once.
- A lane is an implementer or a spec thread. Reviews and short questions do not count.
- Neither project starts, stops or steers threads of the other, and scheduled tasks here leave berlin-drive alone.

## Approvals (D2)
- The owner approves only on a yes/no decision card, posted by the thread that will act, whose question names the full action ("Merge sc-radio#55 and deploy?"). One card per decision.
- Never ask the owner to type "yes" or a phrase. If he answers in text anyway, the coordinator says in one line which question it applied the answer to.
- Auto mode blocks merges from threads even when the owner's message is attached; his tap on the acting thread's own card unblocks it. So the card comes first, not a retry.
- **A question never stops the work** (ADR 0022 D2). Post the card or write the question in `REPORT.md` "Needs you", note the default you assume, and keep doing everything that does not depend on the answer. Only the steps that need his answer wait.
- **One card per series.** Similar steps (runs in Live on his computer, re-runs of one check, merges of one round) get one card with a limit in the question: "Run up to 6 renders in Live on your Mac today?". Inside the limit no new card; past it, or for a different kind of step, a new one.

## Show only what you checked (D6)
- Before anything reaches the owner (a card, a demo, a link, a prototype), the thread opens it itself: clicks the flow, takes the screenshots, runs the checks it names.
- Every claim is labelled **проверено** (what was run or opened) or **гипотеза** (not checked, and why). No "should work".
- **"Done" quotes its proof** (ADR 0022 D1): the `PROOF` line of `python scripts/proof.py pr <owner/repo#N>` (merge sha and the version live on the stand), or the run's own output. No PROOF line: say "not done" and what is missing.

## Close superseded gates (D7)
- When newer work replaces an open card or gate (a new PR, a changed spec, the owner changed his mind), the owning thread closes the old card (`close_decision`, no choice) and says in one line what replaced it, or re-asks on a new card.
- A thread blocked on a card that is no longer current is resolved or re-asked the same day, not left waiting.

## Lab mode (D4)
- Local prototypes and studies (artifacts, a folder on the owner's computer, a Design canvas) need no spec, lanes or gates. They never push to a product repo or deploy.
- A commercial bet (an idea card turned into a clickable demo for buyers) is lab work with its own rules and its own throwaway stand: `docs/process/bets.md`.
- Anything from a lab that enters a product goes through a spec first (example: SC Radio spec 009, from a local particle study), written in our own code.
- Third-party code without a licence that allows reuse stays in the local study only: never committed, published or copied into a product.

## Work on the owner's computer (D5)
- Cloud threads are the default (ADR 0020 D4). The owner's computer only for iOS builds, Ableton work, creating repositories and steps that need the full guard hooks. A run there starts only after his yes card, one card per series with a limit ("Approvals" above).
- Remote Control or folder access only; one session edits a folder at a time (a running device session also acts on thread messages, so the cloud thread does not edit the same files in parallel).
- Audio: test with sound muted or a fake player; never press Play in a check. Stop any transport (Live, a player) you started and watch the levels.
- Close every browser tab, Browser-pane tab and headless instance you opened before the step ends. Never leave sound playing. If something keeps playing, silence it first (for a Vite page, touching a source file reloads every tab), then report.
- Leave a backup of a folder before a large edit and say where it is.

## Keep the factory repo current (D8)
- The "finish, don't improve" week (ADR 0020 D2) ended on 2026-12-28 by its own date: process PRs are allowed again.
- Any process rule change, from the project instructions, an owner's decision or a lesson saved to project memory, gets a factory PR the same day: `fleet.md`, the `docs/process/` file for its step, and an ADR when it decides something.
- A daily scheduled thread (`skills/sync.md`, weekdays 17:36 Berlin, Sonnet) compares the instructions and memory with the repo and opens one PR for any drift. The Monday weeding (`skills/weed.md`) stays.
- Tails, weekly numbers, the failure list and the memory size limit: `docs/process/pulse.md` (ADR 0014).

## Morning standup (ADR 0015)
- Weekdays at 08:44 Berlin a fresh Sonnet thread runs `skills/standup.md`: a report of at most 5 lines (done, in progress, stuck) and a queue block per active product, then one card per decision and per tail (close / continue / postpone).
- Merge and gate cards stay in the owning thread; the standup links them. Threads that asked the owner something only in text get asked to post their card.
- Finished threads are resolved without asking; a thread stale for 3+ days gets a card: close, park 7 days, or continue.

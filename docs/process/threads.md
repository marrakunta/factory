# Threads: models, ownership, approvals, lab work, the owner's computer

Read when starting or briefing a thread, before asking the owner anything, and before any work on the owner's computer. ADR 0013.

## Models (D1)
| Work | Model |
|---|---|
| Implementer lanes, process PRs | Opus (`claude-opus-5-5`) |
| Spec reviews, `risk:high` reviews | Fable (`claude-fable-5-2`) |
| Research, red team, ML and architecture design, debugging where Opus is stuck | Fable |
| Reviews of `qa/` PRs, end-of-spec review | Opus |
| `risk:low`/`medium` reviews, process PR reviews, QA threads, scheduled checks | Sonnet (`claude-sonnet-5-5`) |

Review mode and model per PR (`next_step.py` prints both):

| PR | Review | Reviewer model |
|---|---|---|
| Spec, or `risk:high` | full | Fable |
| `risk:medium` | full | Sonnet |
| `risk:low`, under 400 changed lines | light: diff and cited decisions only | Sonnet |
| Touches `qa/` or `qa*` workflows | full | Opus |
| Round 2 (the last) | closing delta: open P1s, what the fix broke | as the first round |
| `risk:low` + `review:end-of-spec` (trial, ADR 0006) | none; last lane: whole spec | Opus |

Fable has its own weekly quota: use it where a stronger second mind pays off, never for implementation.

## One owning thread per PR (D3)
- The thread that opens a PR owns it to the end: fixes, the merge card, the merge, the follow-up. Its PR body names it on the "Requested by" line (the project-thread link).
- Reviews and QA results go back to the owning thread (`message_thread`), never only to the chat.
- Each product keeps one standing **spec-reviewer**, one **code-reviewer** and one **QA** thread. Every new review or QA round goes to it by message; a new one starts only when none exists or the model differs.

## Approvals (D2)
- The owner approves only on a yes/no decision card, posted by the thread that will act, whose question names the full action ("Merge sc-radio#55 and deploy?"). One card per decision.
- Never ask the owner to type "yes" or a phrase. If he answers in text anyway, the coordinator says in one line which question it applied the answer to.
- Auto mode blocks merges from threads even when the owner's message is attached; his tap on the acting thread's own card unblocks it. So the card comes first, not a retry.

## Show only what you checked (D6)
- Before anything reaches the owner (a card, a demo, a link, a prototype), the thread opens it itself: clicks the flow, takes the screenshots, runs the checks it names.
- Every claim is labelled **проверено** (what was run or opened) or **гипотеза** (not checked, and why). No "should work".

## Close superseded gates (D7)
- When newer work replaces an open card or gate (a new PR, a changed spec, the owner changed his mind), the owning thread closes the old card (`close_decision`, no choice) and says in one line what replaced it, or re-asks on a new card.
- A thread blocked on a card that is no longer current is resolved or re-asked the same day, not left waiting.

## Lab mode (D4)
- Local prototypes and studies (artifacts, a folder on the owner's computer, a Design canvas) need no spec, lanes or gates. They never push to a product repo or deploy.
- Anything from a lab that enters a product goes through a spec first (example: SC Radio spec 009, from a local particle study), written in our own code.
- Third-party code without a licence that allows reuse stays in the local study only: never committed, published or copied into a product.

## Work on the owner's computer (D5)
- Remote Control or folder access only; one session edits a folder at a time (a running device session also acts on thread messages, so the cloud thread does not edit the same files in parallel).
- Audio: test with sound muted or a fake player; never press Play in a check. Stop any transport (Live, a player) you started and watch the levels.
- Close every browser tab, Browser-pane tab and headless instance you opened before the step ends. Never leave sound playing. If something keeps playing, silence it first (for a Vite page, touching a source file reloads every tab), then report.
- Leave a backup of a folder before a large edit and say where it is.

## Keep the factory repo current (D8)
- Any process rule change, from the project instructions, an owner's decision or a lesson saved to project memory, gets a factory PR the same day: `fleet.md`, the `docs/process/` file for its step, and an ADR when it decides something.
- A daily scheduled thread (`skills/sync.md`, weekdays 17:36 Berlin, Sonnet) compares the instructions and memory with the repo and opens one PR for any drift. The Monday weeding (`skills/weed.md`) stays.

## Morning standup (ADR 0015)
- Weekdays around 09:00 Berlin a fresh Sonnet thread runs `skills/standup.md`: a report of at most 5 lines (done, in progress, stuck), then one card per decision and per tail (close / continue / postpone).
- Merge and gate cards stay in the owning thread; the standup links them. Threads that asked the owner something only in text get asked to post their card.
- Finished threads are resolved without asking; a thread stale for 3+ days gets a card: close, park 7 days, or continue.

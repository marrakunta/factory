---
name: standup
description: Morning standup for the owner on weekdays: what is hanging, what waits on whom, which decisions are his (each a yes/no card), and the long tails. Run by the scheduled thread "Morning standup" on Sonnet.
---

# Standup: what hangs, and where the owner decides

Run on Sonnet in a fresh thread, weekdays around 09:00 Berlin. Read-only towards products: never merge, never pass a gate, never write product code. ADR 0014.

1. **Collect.**
   - Every unresolved thread of the project (`list_threads`, all pages) and every open PR (`list_prs`).
   - For each thread not in state `done`: its last 3 messages, enough to say what it waits on.
   - Scheduled tasks and reminders (`list_triggers`, include one-shots), the top of each product's `REPORT.md` ("Needs you"), and dated tails in the project memory (for example "re-enable on Jan 1").
2. **Sort each open thread into one bucket.**
   - **Owner decides**: a card is open, or the thread asked him something in text, or a PR waits for his gate.
   - **Waits on another thread or on CI**: name whom.
   - **Working**: activity in the last 24 h, nothing owed.
   - **Stale**: no activity for 3+ days and nobody named owes a step.
   - **Finished**: state `done`, no open PR, no open card, quiet for 24 h.
3. **Close finished threads yourself** (resolving can be undone): message each one to resolve itself if nothing is open, and count them. Do not ask the owner.
4. **One yes/no card per owner decision** (`request_decision`, question names the full action, a recommended option, his hours if any). Order: things blocking work first.
   - Merges and gates stay with the owning thread (ADR 0013 D2): if its card is open, link it, do not duplicate; if it asked only in text, message it to post its card and link the thread.
   - Everything else (go or stop on a question a thread asked in text, park or drop a stale thread, a due tail) gets a card here. After his answer, forward it to the thread with the card's id, or act yourself if the action is yours (a reminder, resolving).
   - A stale thread gets a card "close / park 7 days / continue"; "park" sets the thread's reminder.
5. **Long tails**: list due or overdue dated items with their date (re-enabling Actions, disabled scheduled tasks to turn back on, reminders firing this week). A due item that needs his yes gets a card; one that does not is done the same day by the thread that owns it.
6. **Post one message** in the owner's language, under 150 words, threads linked by title: "Needs you (N)" (the cards), "Waits on others", "Working", "Tails", "Closed myself: N threads". Nothing open: one line, no cards.
7. Resolve this thread when every card here is answered or superseded.

Never ask the owner to type an answer. Never repeat a card the owning thread already shows. No subagents.

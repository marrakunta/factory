# ADR 0014: Morning standup for tails and decisions

- Status: Accepted
- Date: 2026-12-18
- Door: two-way

## Context
Tails did not close: on 2026-12-18 there were about 50 unresolved threads, several blocked for days on a question asked in text, open PRs with failing CI since 2026-12-14, and dated chores (re-enabling Actions on Jan 1) that lived only in memory. The owner learned about them only when he asked. He asked for a short standup every morning: what is hanging and where his decision is needed.

## Decisions
- **D1.** A scheduled thread runs `skills/standup.md` on weekdays around 09:00 Berlin, on Sonnet, in a fresh thread each time.
- **D2.** It lists open threads by bucket (owner decides, waits on others, working, stale) and the long tails, in one short Russian message.
- **D3.** Each decision for the owner is a separate yes/no card. Merge and gate cards stay with the owning thread (ADR 0013 D2); the standup links them instead of duplicating them.
- **D4.** Finished threads are resolved without asking; stale threads get a card to close, park for 7 days or continue.
- **D5.** The standup never merges, never passes a gate and never builds.

Detail: `skills/standup.md`, `docs/process/threads.md`.

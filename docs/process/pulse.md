# Pulse: tails, numbers, failures, memory

Read when running the daily sync or the Monday weeding. ADR 0014 D4, D7, D8.

## Tails, daily
`python scripts/pulse.py` prints, per repo, `TAIL` lines: open PRs older than 24 h and open friction issues. The coordinator adds what GitHub cannot show: threads waiting on the owner for more than a day, and gate cards without an answer.

Each tail gets one of four outcomes the same day:
- **act**: the owning thread posts its merge card, fixes, or closes the PR;
- **remind**: the thread sets a reminder with a date and says in one line what it waits for;
- **queue**: a friction issue or a remark without a check gets a `queue:` label and waits its turn (`docs/process/prioritization.md`); while it has one, it needs nothing more each day;
- **close**: resolve the thread, close the card (`docs/process/threads.md`, Close superseded gates).

`DRIFT` lines (`REPORT.md` contradicts GitHub, `scripts/proof.py`) and `REMARK` lines (an owner remark without a working check, `docs/process/remarks.md`) are tails too, for paused products as well.

A tail never stays without one of them. The chat gets one line only when something needs the owner.

## Numbers, weekly
The Monday weeding runs `python scripts/pulse.py --days 7` and puts the `WEEK` lines in its PR body. It adds by hand, from the week's threads:
- decision cards the owner answered, per finished spec;
- the owner's messages outside gates (his own health metric for the factory);
- bugs he found after a G4.

A process change is judged on these numbers in the next weeding, not on how it felt.

## Failures
`docs/process/failures.md` has one line per process failure: date, what happened, the check that now catches it. A failure with no check is open. The weeding turns open lines into a script test, a hook or a checklist line, or says why none fits.

## Memory
What goes into project memory, its form and the Monday cleanup with `scripts/memory_lint.py`: `docs/process/memory.md`.

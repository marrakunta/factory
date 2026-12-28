# Small path: tweaks after G4

Read when the owner asks for a change to something he already accepted. ADR 0014 D1.

## Is it a tweak?
Yes when all hold:
- look or copy only: colours, contrast, spacing, wording, an icon, motion timing;
- no new scenario and no decision of a spec changes its meaning (a scenario's text may change: "Tap again" becomes "Turn on sound");
- no one-way door, `risk:low` by `scripts/risk_tier.py`.

Otherwise it is a spec (`skills/spec.md`). When unsure, it is a spec. A lab study that enters a product is always a spec (`docs/process/threads.md`).

A tweak waits its turn in the queue like other work: being small is no reason to go first (ADR 0026).

## How
1. One PR labelled `tweak` and `risk:low`, owned by the build thread.
2. The spec it changes gets a dated amendment in the same PR: the changed lines under `## Amendments`, each citing the decision or scenario it rewords. Nothing is deleted; the old wording is marked `superseded by amendment <date>`.
3. The build thread tells the product's QA thread (by message) which scenarios changed. QA pushes its tests to the same branch, in commits that touch only `qa/acceptance/`. The build thread never edits those files.
4. Review, one round, by the product's code-reviewer thread (after G4 the spec's own thread is resolved, so this is usually a new one, ADR 0017 D1): the diff, the amendment, and that the label is honest. Light on Sonnet only when no `qa/` file is in the diff; with QA commits `next_step.py` routes it to a full review on Opus, and the reviewer checks that every tests-only commit was requested by the QA thread and only makes tests stricter or rewords them for the amendment.
5. `PRODUCT.md` in the same PR when the owner would notice the change.
6. The owner sees it on the stand. Several tweaks asked together are one PR and one look.

What the script checks and what it cannot: `guard.py` refuses a PR in which one commit changes QA tests together with other files, and still refuses QA tools there. It cannot tell the QA thread's commit from the build thread's (same git author), and the label is the PR author's claim. So here, as in every lane PR with QA commits, QA's independence rests on the reviewer reading the `qa/acceptance/` diff, not on the guard.

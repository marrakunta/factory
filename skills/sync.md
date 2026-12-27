---
name: sync
description: Daily drift check between the project's working rules (project instructions, project memory) and the factory repo. Run by the daily scheduled thread on Sonnet.
---

# Sync: the repo says what we actually do

Run on Sonnet in a fresh thread. Read `fleet.md`, `docs/process/threads.md`, `projects.yaml` and the titles of `docs/adr/`.

1. **Sources.** Read the project instructions (project settings) and the project memory: the index and every memory file changed since the last `sync:` commit on factory main (`git log --grep '^sync' -1`), or in the last 2 days if there is none.
2. **Rules.** List every process rule in them (how threads, models, reviews, gates, approvals, QA, CI, the owner's computer, design or the repos work). A rule counts as drift when the repo is silent on it or says something else. Product facts, ideas and personal context are not rules: skip them.
3. **Status.** Each product row in `projects.yaml` matches the top of that product's `REPORT.md` on main (status, current spec, its gate). Skip rows with `status: moved`: their own project keeps them.
4. **Tails.** Run `python scripts/pulse.py` and follow `docs/process/pulse.md`: message the owning thread of each `TAIL` PR; tell the coordinator in one message which tails need the owner.
5. **Nothing drifted:** no PR and no chat message (step 4 still runs).
6. **Drift:** one PR in factory on a fresh `claude/...` branch titled `sync: <yyyy-mm-dd>`, labelled `risk:low`: put each rule in the `docs/process/` file for its step (`fleet.md` only for a one-line pointer; it stays under 6000 bytes), add an ADR when the rule is a decision the owner made, and fix `projects.yaml`. The PR body lists each rule with its source (instruction line or memory file and date). Drive it with `scripts/next_step.py --wait`.
7. Post one line to the project chat with the PR link. The merge card follows the normal round (`docs/process/threads.md`, Approvals).

Rules: public repo, so no personal details (names, addresses, health, money, private links); say "the owner". Never change the project instructions or memory yourself, never pass a gate, never edit product repos.

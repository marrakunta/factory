# Process failures and their checks

One line per failure; see `docs/process/pulse.md`. Status: **checked** (a script, hook or CI catches it), **rule** (prose only), **open**.

| Date | What happened | Check | Status |
|---|---|---|---|
| 2026-12-18 | An approval typed as text was applied to the wrong question | Approvals only on the acting thread's card (`docs/process/threads.md`) | rule |
| 2026-12-18 | A review verdict went to a thread that did not own the PR | PR body names the owning thread; reviewers reply to it (`docs/process/threads.md`) | rule |
| 2026-12-18 | Auto mode blocked a merge although the owner's message was attached | Card first, from the merging thread (`docs/process/gates.md`) | rule |
| 2026-12-18 | A browser tab kept playing sound after a session on the owner's computer ended | Muted checks, close every tab (`docs/process/threads.md`); a Stop hook is not written yet | rule |
| 2026-12-18 | A speed claim reached the owner without a measurement | Numbers name their measurement (`docs/process/gates.md`) | rule |
| 2026-12-18 | A listening test asked of the owner was hard to follow | Manual checks: three steps, what to hear (`docs/process/gates.md`) | rule |
| 2026-12-18 | A G4 answered "not yet" hung while new specs were built on top | G4 card with reasons, next-day reminder (`docs/process/gates.md`); `scripts/pulse.py` shows its open PRs after a day | rule |
| 2026-12-18 | The repo lagged behind practice | Daily sync (`skills/sync.md`) | checked |
| 2026-12-18 | PRs stayed open for days with no owner action | `scripts/pulse.py` `TAIL` lines in the daily sync | checked |
| 2026-12-21 | phrases#15 was closed without merge, but `REPORT.md` kept it "In flight"; the 2026-12-22 standup reported it open. The weeding skipped paused products | `scripts/proof.py report` in `pulse.py` for every product, paused too (`DRIFT` lines); `next_step.py` says a closed PR is not done (ADR 0022 D1) | checked |
| 2026-12-25 | The owner was asked three times about runs in Live before one card covered the series | One card per series with a limit (`docs/process/threads.md`, ADR 0022 D2) | rule |
| 2026-12-28 | The Monday memory cleanup could not run `memory_lint.py`: memory tool results do not reach the disk in a cloud thread, so the dump means retyping every note (about 285 KB) | None yet. By hand: `memory_list` gives sizes and previews (`TOO-BIG`, `UNLISTED`). Proposal: let the lint read a saved listing | open |
| 2026-12-21 | Scheduled tasks ran on the default model, not Sonnet: their prompts ask for `switch_model`, which acts only on the owner's own words, and no task has a model set | None possible: a task uses the project's model, `update_trigger` refuses a model (owner said yes to Sonnet 2026-12-21, still refused). Mitigation: keep scheduled runs short (`docs/process/threads.md`) | rule |

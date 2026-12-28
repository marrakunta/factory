---
name: weed
description: Weekly documentation weeding for every active product and for factory. Run by the weekly scheduled thread.
---

# Weed: keep the documents true

Read `projects.yaml`, `docs/process/report.md` and `docs/process/product-md.md` (not `fleet.md`; run on Sonnet). For each product with `status: active`, then for `factory`, on a fresh branch `weed/<yyyy-mm-dd>`:

1. **Decisions.** In `docs/adr/` and `specs/`: every Status is true. Every replaced decision is marked `superseded by ...` and its replacement says `supersedes ...`; dropped ones say `deprecated`. Check `git log` for deleted or renumbered decisions and restore them with a marker.
2. **PRODUCT.md.** Matches what is on main (read the merged specs marked Done and the last merged PRs), describes no plans, fits on one page, plain Russian. Trim, do not expand.
3. **REPORT.md.** Follows `docs/process/report.md`; closed lanes and answered questions are gone; counts are current; `python scripts/proof.py report <owner>/<product>` prints no `DRIFT` (paused products too: a stale line there misled a standup on 2026-12-22).
4. **Pointers.** `CLAUDE.md`, `README.md`, `docs/primitives.yaml`: every path and link points to something that exists.
5. **Friction.** Group open `friction` issues; a documentation fix goes into this PR (`Closes #N`); a fix that touches tooling, tests or code stays an issue with the proposed fix in one line, for a lane.

6. **Pulse** (factory only). Follow `docs/process/pulse.md`: the week's numbers in the PR body, open lines of `docs/process/failures.md` turned into checks.

7. **Queue** (every active product with a `docs/focus.md`). Sort open issues without a `queue:` label (lanes of a queued spec excepted), including the `friction` issues step 5 leaves open; name parked items whose event happened and blocked ones whose blocker is gone (`docs/process/prioritization.md`, Rhythm). Later is not re-read in full.

8. **Memory** (factory only). The Monday memory cleanup in `docs/process/memory.md`: dump every note, run `python scripts/memory_lint.py <dump> --today <date>`, fix each `MEM` line against its source (overwrite, archive or delete; never retell a note; never drop one of the owner's standing rules), run it again, counts in the PR body. Token budget (`docs/process/threads.md`, ADR 0017): name every standing reviewer or QA thread that outlived its spec and every scheduled task that wakes a long-lived session or does not switch to Sonnet.

Rules: documents only, never product code. Never delete a decision. Never pass a gate. One PR per repo, labelled `risk:low`, then drive it with `scripts/next_step.py --wait` (a fresh reviewer thread reviews it; the orchestrator starts it). If a repo needs nothing, open no PR and add one line under "Done since last report" in its `REPORT.md`: `Weeding <date>: nothing to fix`. End with one short reply in the weeding thread: what was fixed, links (the coordinator carries it to the project chat).

# REPORT.md: The owner's status page, one per product

Read before rewriting a product's `REPORT.md`. Rewrite it, do not append forever. It changes inside the lane or spec PR it describes, never in a PR of its own (`docs/process/gates.md`, "Status rides with the work"). Sections, in order:
1. **Needs you** - gate items and blocked questions, each with a recommendation.
2. **Done since last report** - one line per merged PR: intent, risk, link. A PR listed here must be merged and one listed under "In flight" or "Needs you" must be open: `python scripts/proof.py report <owner>/<product>` prints a `DRIFT` line otherwise (`pulse.py` runs it daily, paused products too).
3. **In flight** - lanes, state, next action.
4. **Decided without the owner**.
5. **Friction** - top 3 friction issues and the proposed fix.
6. **Interventions outside gates** - a running count: the factory's health metric.
7. **Качество** - per spec: criteria coverage (`qa/tools/trace.py --spec NNN`: QA-owned live tests / scenarios), mutation score of the spec's changed code (each lane's `qa-mutation` annotation), bugs found by QA before G4 by severity, escaped defects (issues labelled `escaped`: found by the owner at or after G4). `docs/process/qa.md`.
8. **Стоимость** - one line per lane of the current spec, from `python scripts/lane_cost.py <pr> --repo <owner>/<product>`: threads (implementer plus one per review round), review rounds, CI runs. Then one total line for the spec. This is how we see whether the budget rules work.

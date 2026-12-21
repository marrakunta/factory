# qa/: owned by QA, not by the implementer

This folder is the independent half of testing (factory `docs/process/qa.md`).

- `acceptance/*.qa.ts`: black-box acceptance tests, written by a QA thread from the spec's acceptance scenarios only. Each test title carries the scenario tag, e.g. `@S001-A16`. They use the browser, HTTP and WebSocket like a user would, and import nothing from `server/` or `web/` (only `shared/protocol.ts`, the public contract).
- `sim/*.sim.ts`: scenarios whose proof is a statistic over time, run on the product's simulation harness (`sim/`) with a virtual clock, in seconds (factory ADR 0021). Same tags, same owner; see `sim/README.md`.
- `qa.mk`: the QA make targets every product includes (`make qa`, `make qa SPEC=010`, `make qa-near`, `make qa-sim`).
- `pending.txt`: scenarios whose lane is not merged yet. The lane PR deletes its lines; that is the only edit allowed here outside a QA PR (plus parking a scenario its own spec diff changed, ADR 0007).
- `known-bugs.txt`: open bugs a QA test reproduces (`@bug57` in the test title). The fix PR deletes the line; then the test must pass (ADR 0008).
- `tools/`: `guard.py` (who may change what), `trace.py` (every scenario has a QA test), `test_smells.py` (tests that cannot fail), `mutate_changed.py` (mutation score of changed code).
- `real-sc/`: real SoundCloud checks, run only in GitHub Actions (`qa-real-sc` workflow).

If a QA test looks wrong, do not edit it: say so in the PR, and the orchestrator sends it to QA.

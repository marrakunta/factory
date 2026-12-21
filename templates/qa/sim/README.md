# qa/sim: scenarios on a virtual clock

QA-owned, like `qa/acceptance/` (factory ADR 0021, `docs/process/ci-time.md` rule 10). A scenario whose
proof is a statistic over time (drift over minutes, retries, back-off, expiry, rate limits, "no more than
one X in 30 s") is asserted here, on the product's simulation harness (`sim/`) with a manual clock and a
seeded random, in seconds instead of minutes. The browser keeps one short real-time scenario per behaviour,
proving the wiring.

- Files: `qa/sim/<area>.sim.ts`, vitest, test titles tagged `@S004-A8` like the browser tests; `trace.py`
  counts them.
- Imports: `vitest`, `node:*`, `qa/` helpers, `shared/` and `sim/` only (`guard.py`). Not `web/` or `server/`
  directly: the harness is the one door, and a PR that edits `sim/` gets the full review.
- Several seeds per scenario; name the seeds in the title so a failure can be replayed.
- Prove a test can fail the same way as in the browser: change one bound, see red, change it back
  (never committed).

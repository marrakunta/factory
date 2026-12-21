# ADR 0018: Release safety: healthcheck, stand smoke from the merging thread, revert on red, stop condition for card-free merges

- Status: Accepted
- Date: 2026-12-18
- Door: two-way
- Amends: ADR 0004 D3 (who runs the stand smoke), ADR 0014 D3 (when the card-free merge trial ends)

## Context
The owner asked for the fastest safe way to test and release (2026-12-18). Checked that day:
- A merge to `main` deploys to the stand at once. Between the merge and the owner opening the stand there was almost no automatic protection: `stand-smoke` runs in GitHub Actions, and Actions are off until the free minutes return; music-bio has no stand smoke at all.
- The sc-radio service on Railway had no healthcheck, so a build that starts and then fails would still replace the working one. unfold and music-bio had one.
- No product had a rule for what happens after a red check on the stand: nobody rolled back.
- Every product is one replica with a volume. Railway never mounts one volume to two deployments, so a canary (part of the traffic on the new version) is not possible, and each deploy has a few seconds of downtime.
- DORA 2025: with AI, throughput goes up and delivery instability goes up too; fast fixing does not offset it. Vercel (2026-04) merges low-risk PRs without a human only with stop conditions set in advance (revert rate, rollbacks per week).

The owner said yes on a decision card (2026-12-18).

## Decisions
- **D1. Every service has a healthcheck.** The Railway service of each product sets a healthcheck path that the server answers with 200 only when it can serve. Railway then keeps the old deployment until the new one is healthy. `docs/process/new-product.md` lists it.
- **D2. The thread that merges runs the stand smoke.** After its merge the thread waits for Railway's commit status on the merge commit and runs the product's stand smoke against the stand from its sandbox (the stand hosts are on the allowlist). The `stand-smoke` workflow stays as a second run when Actions are on. Detail: `docs/process/stand-smoke.md`.
- **D3. Red smoke means revert, then tell the owner.** If the smoke is red twice in a row (30 s apart), the same thread opens a PR that only reverts its merge commit. Where the product's `CLAUDE.md` allows merging such a revert without a card (the card-free trial of ADR 0014 D3, once its Merges section says so), the thread merges it and tells the owner; in every other product it posts one card, "Revert <repo>#N and redeploy?". The fix then comes back as a new PR through the normal path. The Railway rollback is the fallback when the revert itself cannot deploy, and waits for the owner's tap like every Railway call. A revert does not undo data: changes to the data model stay one-way doors that wait for the owner.
- **D4. Stop condition for card-free merges.** The trial of ADR 0014 D3 ends, and merges between gates go back to cards, when a PR merged without a card had to be reverted or rolled back, or when the owner finds on the stand a bug that such a PR brought. The weekly numbers (`scripts/pulse.py`, ADR 0014 D7) count reverts next to merges. (Deprecated 2026-12-21: the trial ended without being adopted, see ADR 0014 D3.)
- **D5. Railway waits for CI once Actions are back.** When workflows are enabled again, each service turns on "Wait for CI", so a commit with a red workflow is never deployed.

## Consequences
- One to two minutes more per merge, in the thread that already holds the context.
- The owner is no longer the first to see a broken stand, also while Actions are off.
- A revert PR is merged without review: it only restores a state that was already reviewed and green. It must contain nothing but the revert: its changed files are exactly the files of the merge it undoes.
- Until a product's `CLAUDE.md` allows card-free reverts, a red stand costs the owner one card.
- Not done here: music-bio still needs its stand smoke files; a canary stays out of reach while products run one replica with a volume.

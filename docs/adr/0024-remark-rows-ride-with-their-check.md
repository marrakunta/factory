# ADR 0024: An owner remark's row travels in the same PR as its check

- Status: Accepted
- Date: 2026-12-25
- Door: two-way
- Amends: ADR 0022 D3 (owner remarks become checks), ADR 0005 (QA guard zones), ADR 0010 (risk from paths).

## Context
On first use (sc-radio#81, 2026-12-25) the QA thread could not add a `qa/remarks.md` row next to the test that covers it: `qa/tools/guard.py` put every `qa/**` file outside tests and the pending and known-bugs lists into the "tools" zone, open only to a `qa-tooling` PR, which may not carry tests. A lane PR hit the same wall, and `risk_tier.py` would also have raised any PR touching the file to `risk:high` (a G3 card) and `next_step.py` to a full Opus review. Each remark would have cost a second PR and a second card.

## Decisions
- **D1. New guard zone `remarks`**: `qa/remarks.md` and `qa/review-items.md`. Any PR (lane, `qa`, `tweak`) may add lines and may rewrite a `qa/remarks.md` row whose check is still `open`; removing any other line needs `qa-tooling`, so a remark or review item cannot quietly disappear. In a `tweak` PR a row may share QA's tests-only commit.
- **D2. Not tooling for risk and review**: `risk_tier.py` leaves the two files at the `.md` floor (low) and `next_step.py` does not count them as touching QA. The check a row names (a test, a guard rule) is judged by its own path as before.
- **D3. Rollout**: the factory template changes here. Each product's copy of `qa/tools/guard.py` changes by a `qa-tooling` PR in that product (the guard runs from the base branch, so it cannot change in the PR that first uses it). sc-radio first; unfold and music-bio when they are unpaused; phrases has no `qa/` guard.

## Options considered
| Option | For | Against |
|---|---|---|
| Keep the files in "tools" and add the row later in a `qa-tooling` PR | No guard change | Two PRs and two cards per remark: the cost the rule was meant to remove |
| Move the files out of `qa/` (e.g. `docs/remarks.md`) | No guard change | QA owns the list it walks; reviewers and `remarks_check.py` look in `qa/`; renames every reference |
| Open the whole file to any edit | Simplest | A lane could delete the remark it failed to fix |

# ADR 0010: The changed paths set the lowest risk label

- Status: Accepted
- Date: 2026-12-17
- Door: two-way

## Context
The risk label picks the reviewer model, the review mode and whether a PR waits for gate G3 (fleet.md, "Review by risk"). The implementer set it by hand; reviewers caught a low label on a high-risk change only after a full round (`CHANGES`, then a fix, then another round). The idea comes from a public agents boilerplate (`scripts/risk-tier.mjs`: the change sets the tier, not the author). The owner said yes on 2026-12-17 (item 2 of the comparison).

## Decisions
- **D1. `scripts/risk_tier.py` computes a floor** from the PR's file list and size: `high` for CI workflows, `.claude/`, the repo's own CLAUDE.md/AGENTS.md, deploy config, migrations and data model files, auth, money, `.env.example`, app entitlements; `medium` for code or more than 400 changed lines; `low` for docs, tests, images and fixtures only.
- **D2. Raise, never lower.** `next_step.py` prints an ACTION to swap the label and the form's `- Risk:` line when the floor is above the label, before any review. A label above the floor stays: the author may know about a one-way door the paths do not show.
- **D3. Size alone makes `medium`, not `high`.** `high` means gate G3, an owner tap; a big docs or tooling PR is not a one-way door. Over 400 lines it simply never gets a light review.
- **D4. Tests of auth and money stay low.** `e2e/login.spec.ts` is a test, not an auth change.

## Consequences
- A mislabelled PR is fixed before its first review instead of after it, saving a round.
- Products with real auth (ventures-dashboard: `session.ts`, `Login.tsx`) put those lanes behind G3, as fleet.md already requires.
- The path list is a heuristic; reviewers still judge the label against what the diff does.

---
name: review
description: Review a PR (code or spec) against the specs and ADRs as an independent agent. Use when the orchestrator asks for a review of a PR number.
---

# Review: does it do what the spec says?

You did not write this change. Judge it only against the written intent.

## For a code PR
1. Read the PR description, the spec sections and ADRs it cites, and the diff.
2. For each cited decision and acceptance scenario: is it implemented, and is there a test or recorded demo that proves it? List any that are missing.
3. Spec first: user-visible or API behaviour that no merged spec describes is **P1**, even if it looks right (tooling, tests and docs from friction PRs need no spec). Check what the spec did not ask for: unrequested behaviour, new primitives that duplicate existing ones, dead code left behind, tests that only assert something is absent.
4. Check the PR's own claims: risk level and door type are honest; screenshots match the behaviour table.
5. Security basics: no secrets, no reading `.env*`, no user text sent anywhere it should not go.

## For a spec PR
Contradictions with accepted ADRs or other specs; a changed or removed decision that was deleted or renumbered instead of marked `superseded by` / `deprecated`; decisions that cannot be tested, missing failure or empty states, tasks too large for one PR.

## Output
Post one PR review comment:
- Verdict: `APPROVE` or `CHANGES`.
- Findings, each tagged **P1** (breaks a spec decision, security, data loss: must fix), **P2** (should fix, cheap), **P3** (nice to have: becomes a friction issue). Cite the spec decision or file and line.
- No praise, no summary of the diff.

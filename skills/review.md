---
name: review
description: Review a PR (code or spec) against the specs and ADRs as an independent agent. Use when the orchestrator asks for a review of a PR number.
---

# Review: does it do what the spec says?

You did not write this change. Judge it only against the written intent and the PR's "Done contract". The brief (`scripts/brief.py review`) gives the mode.

## One pass (ADR 0006 D2)
Report every finding you have in this round: a finding held back for the next round costs a whole round. A later round may raise something new only if the fix itself introduced it. Lean to approval: P2 that is not cheap and every P3 go in the review as "friction", not as a reason for `CHANGES`.

Do not flag: style a linter or formatter owns; naming and structure taste when the code is clear; missing tests for code the spec does not describe; "could also handle X" when the spec does not ask for X; comments and docs wording; anything outside the diff unless the diff breaks it; a finding you could not confirm by reading the code (verify uncertain findings, drop speculation).

## Modes
- **full** (spec PRs, `risk:medium`, `risk:high`, large `risk:low`): all of "For a code PR" or "For a spec PR" below, reading whatever code you need.
- **light** (small `risk:low`): read the diff and the decisions it cites, nothing else. Do steps 2 to 5 below on the diff only. Step 4 is not optional: say in one line whether the diff touches a high-risk area (data model or migrations, deleting data, auth, secrets, money, external contracts, any other one-way door). If it does, the verdict is `CHANGES` with **P1**: relabel `risk:high`.
- **closing delta** (round 2, the last; ADR 0008 D3): read the previous review's findings and the diff since that review's commit (`git diff <sha>..HEAD`; the brief prints the range). `CHANGES` only for a P1 still open or a P1 the fix itself introduced. Every P2 and P3 left goes into the review as friction (the orchestrator files issues), never into `CHANGES`. Exception for PRs that touch `qa/`: a test that can pass without the feature, or a known-bug test whose failure is not the bug, counts as P1 in any round. A second `CHANGES` stops the PR for the owner. Do not re-review the rest.
- **end-of-spec** (trial, label `review:end-of-spec`): the spec's `risk:low` lanes merged without their own review; this last lane's review covers all of them. Read the spec, every lane PR merged since the spec PR (`git diff <spec merge>..HEAD`), and click the live stand at 360 and 1440 px against the G4 demo. Full depth; findings in earlier lanes go back as fixes in this PR.

## For a code PR
1. Read the PR description, the spec sections and ADRs it cites, and the diff.
2. For each cited decision and acceptance scenario: is it implemented, and is there a test or recorded demo that proves it? List any that are missing.
3. Spec first: user-visible or API behaviour that no merged spec describes is **P1**, even if it looks right (tooling, tests and docs from friction PRs need no spec). Check what the spec did not ask for: unrequested behaviour, new primitives that duplicate existing ones, dead code left behind, tests that only assert something is absent.
4. Check the PR's own claims: risk level and door type are honest (in every mode: a diff in a high-risk area labelled lower is **P1**); screenshots match the behaviour table.
5. Security basics: no secrets, no reading `.env*`, no user text sent anywhere it should not go.
6. Tests that test something (`factory/docs/process/qa.md`): read the `qa-mutation` annotation and its surviving mutants: a survivor in logic the PR changed is a line no test really checks (**P2**; **P1** if it is a cited decision). Warnings from `test_smells.py` (weak-only assertions, sleeps, over-mocking) are **P2**. A lane PR that does not switch on its scenarios in `qa/pending.txt` is **P1**. A QA PR (label `qa`) whose tests could pass without the feature, or that does not say how each test was seen failing, is **P1**. Labels are claims: check that the file list matches the label (`qa`: only `qa/acceptance/` and `qa/pending.txt`; `qa-tooling`: tools, never tests). `qa-guard` enforces the rest from the base branch. Read every change to test infrastructure (`conftest.py`, vitest setup files, the test section of `vite.config.ts`) as a possible mutant detector: the guard only matches known strings. Changed files that `qa-mutation` lists as covered by no glob: is it logic? Then **P2**: add it to `qa/mutation.json` in a `qa-tooling` PR.

## For a spec PR
Contradictions with accepted ADRs or other specs; a changed or removed decision that was deleted or renumbered instead of marked `superseded by` / `deprecated`; decisions that cannot be tested, missing failure or empty states; a missing or empty `§3b Test strategy`, a risk with no scenario, or a scenario with no test level (P1); tasks too large for one PR, or tasks that touch the same files and should be one lane. Every one-way-door decision (data model, deleting data, auth, money, external contracts) is marked `Door: one-way` in its ADR or spec, so it reaches the owner; an unmarked one is P1.

## Output
Post one PR review comment:
- First line: `Verdict: APPROVE` or `Verdict: CHANGES`, then `Reviewed at <sha>`: the full sha of the commit you read, not of a newer head. The verdict counts for that commit only; an approval without it does not count (ADR 0027 D1).
- Findings, each tagged **P1** (breaks a spec decision, security, data loss: must fix), **P2** (should fix, cheap), **P3** (nice to have: becomes a friction issue). Cite the spec decision or file and line.
- No praise, no summary of the diff.

# ADR 0027: A merge rests on evidence for exactly the commit being merged

- Status: Accepted
- Date: 2026-12-28
- Door: two-way
- Amends: ADR 0001 D6 (how `next_step.py` decides), ADR 0003 D9 (now the one named exception).

## Context
An outside review of this repo (2026-12-28, issue #63) showed four ways `next_step.py` could print a merge for code nobody had reviewed or fully checked. An `APPROVE` counted when it was newer than the last commit, whichever commit it was about. A check that ended `SKIPPED`, or in any state the script did not know, counted as passed. The merge command for one PR did not name the commit. And while GitHub Actions are off, the "Local CI" comment was free text that no script read, so the script stopped at "no checks" or at checks GitHub had refused to start, and threads went on by hand. No wrong merge is known.

## Decisions
- **D1. A verdict is about the commit it names** (`Reviewed at <sha>`). An `APPROVE` that names none does not count, also when it is a GitHub review: GitHub files a review under the head at posting time, which may be newer than what was read. `CHANGES` is read the other way round: without a commit, or on another one, it stands against any earlier approval until a newer review of the head answers it. Time only orders verdicts.
- **D2. One exception:** ADR 0003 D9. A small `risk:low` code PR whose last review had no P1 merges after its fixes without another round. That review must name a commit that is still in the PR (a rebase drops it, so conflicts are resolved by merging main), and the checks must pass on the new head.
- **D3. Only `SUCCESS` is a pass.** Any other result of a check stops the merge. Jobs that a pull request skips by design are listed by name in `next_step.py` (`SKIPPED_ON_PURPOSE`: the macOS builds of phrases). The skips of `ci_scope.py` happen inside a job that still reports success, so they need no entry. The repo's own suite (`verify`, in factory `process`) is required like the `qa-` checks.
- **D4. Local CI has one form and counts for one commit.** `Local CI at <sha>`, then one line per check (`docs/process/access.md`); `next_step.py` prints it with the head filled in. It stands in only where GitHub has no result: Actions ran nothing on that head, or refused to start the job (that red is not a result). It never overrides a check GitHub ran, and while GitHub runs checks it cannot replace a missing `qa-` check. `skipped` is accepted only for the heavy suites of a docs-only PR, and the script looks at the files itself.
- **D5. Every printed merge command pins the head** (`-f sha=`): for one PR, for `ready` and for `card`. A push after the card makes GitHub refuse the merge. The G3 comment names the head on the card (`G3 approved by the owner in chat for <sha>: <link>`), so a yes for one version never merges the next.
- **D6. Only comments by people with write access are evidence.** This repo is public, so anyone can write "Verdict: APPROVE" under a PR.

## Options considered
| Option | For | Against |
|---|---|---|
| Keep Local CI as free text, the thread judges it | No new form | What this ADR removes: nobody can tell later what ran on which commit |
| Accept Local CI until a fixed date | Simple | Actions may come back later or product by product; a date would block or open every PR at once |
| Commit statuses written by the thread | Native to GitHub | Look like CI results although the author wrote them; a comment says plainly who ran it |
| A runner that executes the checks and writes the report | Stronger than a typed line | A second CI to maintain; revisit if a report turns out to be wrong |
| Pin the base commit too | Catches a main that moved | Every merge would make all other PRs run again; a conflict still stops the merge |

## Consequences
Every push after the review or the report needs a new one, a merge of main included, except D2. A Local CI report is still the word of the thread that ran it: the form makes it checkable, not independent. Tests: `EvidenceForThisHead` in `tests/test_scripts.py`.

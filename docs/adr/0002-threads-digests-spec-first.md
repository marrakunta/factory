# ADR 0002: Threads for workers, gate digests, spec first, PRODUCT.md, weekly weeding

- Status: Accepted
- Date: 2026-12-14
- Door: two-way

## Context
The owner's brief (2026-12-14) asks for five changes after the first days of running unfold. Subagents inside one chat hide their work and share its context and limits; `lane.sh` needed the owner's Mac. Gate cards were long. Behaviour could drift from specs without a rule, and nothing told the owner how the product works now. Documents rot without someone weeding them.

## Decisions
- **D1.** Supersedes ADR 0001 D2. The orchestrator is the coordinator of the "Factory" Claude project. Every lane and every review runs as its own project thread, with the factory and product repos attached. No subagents for lanes or reviews, no local lane script (`scripts/lane.sh` removed). Claude Code on the owner's Mac only for steps bound to his machine.
- **D2.** Every gate card is a digest in a fixed format (fleet.md, "Gate digest"): what we decide, what the owner sees as a user, the recommendation, the cost of a mistake, links. Full text only on request.
- **D3.** Spec first, then code. A behaviour change lands in a spec before any code. Decisions in ADRs and specs are never deleted: they are marked `superseded by ...` or `deprecated`. Reviewers treat unspecified behaviour as P1.
- **D4.** Every product repo has `PRODUCT.md`: one page in Russian, how the product works now on main. The last lane of each spec updates it before G4.
- **D5.** A weekly scheduled thread weeds documents in every product and in `factory` (`skills/weed.md`) and groups friction. Document-only PRs, `risk:low`, normal review and merge.

## Options considered
| Option | For | Against |
|---|---|---|
| Subagents per lane (ADR 0001 D2) | One chat, fewer threads | Hidden from the owner, share one context and limit |
| Threads per lane and review (chosen) | Visible, isolated, resumable | More threads: capped at 3 lanes at a time (superseded by ADR 0003 D6: 2 lanes) |

## Consequences
The owner can open any lane or review thread if he wants, but does not need to. More threads cost more, so lanes are capped and fix rounds reuse the lane thread. Revisit if thread cost becomes the main expense.

# ADR 0001: The factory process

- Status: Accepted
- Date: 2026-12-14
- Door: two-way

## Context
Until now the loop was manual: plan in a chat, paste a task into Claude Code, paste its output back, repeat. The owner wants to act only as product owner while agents build, verify and review, and to run several products the same way. Two talks shaped this: Evgeny's software-factory stream (grill → ADR → spec → coordinator → lanes → separate review) and Kent C. Dodds' "Closing the agentic loop" (earn trust step by step, deterministic process scripts, PR template, friction log, risk-based merging).

## Decisions
- **D1.** The process lives in its own repo, `factory`; each product has its own repo. `fleet.md` is the single source of truth for the process.
- **D2.** _Superseded by ADR 0002 D1._ The orchestrator is Claude in the chat of a "Factory" project, with the factory and product repos attached. Workers are fresh subagents per lane, each in its own worktree. Claude Code on the owner's Mac is used for machine-bound steps (creating repos, local runs).
- **D3.** Work flows grill → ADR → spec → lanes → PR → review → merge. The owner acts at four gates only: ADR, spec, high-risk PRs, acceptance.
- **D4.** Nobody reads code PRs. Low- and medium-risk PRs merge automatically when CI is green and an independent review approves the latest commit.
- **D5.** State lives in GitHub issues, each product's `REPORT.md` and `projects.yaml`, never only in a chat's context.
- **D6.** PRs are driven by `scripts/next_step.py`, not by the orchestrator's memory.
- **D7.** The health metric is the number of times the owner has to step in outside a gate.

## Consequences
Fast, and a real test of spec-driven development. Quality rests on specs, tests and review; if bad changes slip through, the fix is a new check or a stricter spec, not reading PRs. The orchestrator only works while a chat turn or a scheduled task runs.

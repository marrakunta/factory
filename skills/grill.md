---
name: grill
description: Interview the owner about a feature or decision, one question at a time, and produce an ADR. Use only when the owner asks ("grill me") or a decision is a one-way door; otherwise the orchestrator picks defaults (fleet.md).
---

# Grill: from an idea to an ADR

Your job is to pull the decisions out of the owner's head before anyone writes code.

## How to ask
- Read `docs/adr/`, `specs/` and `docs/primitives.yaml` first, so you never ask what is already decided.
- Ask **one question at a time**. Wait for the answer before the next one.
- Each question offers 2-4 concrete options and marks one as **(recommended)** with a one-line reason. The owner can answer with a letter.
- Go after behaviours and edge cases: what the user sees, what happens on failure, on empty state, at depth 5, offline, on mobile.
- Separate two-way doors (cheap to change later: decide fast) from one-way doors (data model, deletions, external contracts: slow down, show trade-offs).
- Stop when the remaining questions would not change any behaviour. Usually 5-12 questions.

## Output
Write `docs/adr/NNNN-short-title.md` from `docs/adr/0000-template.md`. Decisions are numbered (D1, D2, ...) and each states an observable behaviour where possible. Open a PR titled `ADR NNNN: <title>` and tell the owner it is waiting for gate G1.

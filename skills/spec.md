---
name: spec
description: Turn accepted ADRs into a buildable spec with numbered decisions, behaviours, acceptance scenarios and a task breakdown. Use after an ADR is merged.
---

# Spec: the plan is the spec

Run on Fable (ADR 0016; on Opus while Fable is paused until 2026-12-28, ADR 0020 D1); the lanes are built on Opus. There is no separate plan document. The spec says what to build, why, how we will know it works, and in which tasks.

1. Read the ADRs it implements, related specs and `docs/primitives.yaml`.
2. Copy `specs/0000-template.md` to `specs/NNN-name.md` and fill every section.
3. **Numbered decisions** (`§1.1`, `§1.2`, ...): one behaviour or technical choice each. Every decision must be checkable by a test or a demo step. Code will cite them (`// spec 003 §1.2`), so numbers never change. Nothing is deleted: a replaced decision is marked `superseded by spec NNN §x.y` (the new one says `supersedes ...`), a dropped one `deprecated`. A changed behaviour is a spec PR before any code PR.
4. **Acceptance scenarios** in EARS form: `WHEN <trigger> THEN the system SHALL <outcome>`. At least one per user-visible decision, including failure and empty states.
4b. **Test strategy** (`## 3b`): risks most costly first, each mapped to scenarios; the cheapest test level for each (unit, contract, e2e, real third party in Actions, exploratory); test data, including real third-party data a QA thread can pick itself; which environment reaches what; exploratory charters for G4; what is not tested and why. `factory/docs/process/qa.md`.
4c. **Look.** A spec with UI loads the `design-system` plugin (skill `design-system:design-system`; `design-system:designer` for new screens and prototypes) and states only what differs from its `DESIGN.md` for this product, citing a reference or principle ID for each choice. Never copy or edit `DESIGN.md`; a gap goes to `/design-system:feedback`. Visual prototype for G1/G2: run `/design-system:review` on it first (ADR 0012).
5. **Primitives touched**: which existing ones are reused or extended, which are new and why.
6. **Doors.** Go through the door checklist in the template header. Mark each one-way decision `(one-way door)` and list it in the `Door:` line; then run `python factory/scripts/door_check.py specs/NNN-name.md` until it is clean. Unmarked one-way doors cost a whole spec review round.
7. **Tasks**: one lane each (about one PR). Split by files, not by size: tasks that would touch the same files are one task, because parallel lanes on the same files cost a merge and a second review. Small enough for one lane, with ids `T1`, `T2`, dependencies and the decisions each covers. Mark each task's expected risk (low, medium, high). The last task also updates `PRODUCT.md`.
8. Add one Mermaid diagram of the parts the feature touches.
9. Write in plain technical English: short sentences, one idea each, no filler.
10. Open a PR titled `Spec NNN: <name>`; the orchestrator runs a spec review, then merges it (G2 only for one-way doors).

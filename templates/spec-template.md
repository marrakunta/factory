# Spec NNN: Name

- Status: Draft | Approved | Done | Superseded by spec NNN
- Implements: ADR XXXX, ADR YYYY
- Owner: Yuri
- Door: two-way | one-way (§2.x, §2.y)

<!-- Door checklist. A decision is a one-way door if it touches any of these; write `(one-way door)` in it
and list it in the Door line above, or `(two-way: <why>)` when it is safe to undo:
- data model: new or changed tables, columns, fields, migrations, where data is stored
- deleting data: anything that removes or expires stored data
- auth and secrets: logins, tokens, passwords, API keys, permissions
- money: prices, payments, billing
- external contracts: public APIs, webhooks, links or formats other people or services rely on
`python factory/scripts/door_check.py specs/NNN-name.md` checks this; next_step.py runs it on spec PRs. -->

## 1. What and why
Two or three sentences in plain language: what the user can do after this spec, and why it matters.

## 2. Decisions and behaviours
Numbered, one behaviour or technical choice each. Numbers never change and nothing is deleted: replaced items are marked `superseded by spec NNN §x.y`, dropped ones `deprecated`.

- **§2.1** ...
- **§2.2** ...

## 3. Acceptance scenarios
- **A1** (§2.1) WHEN ... THEN the system SHALL ...
- **A2** (§2.2) WHEN ... THEN the system SHALL ...

## 3b. Test strategy
Short; reviewed with the spec (`factory/docs/process/qa.md`).
- **Risks** (most costly first): R1 ... → A1, A2
- **Levels**: per risk, the cheapest level that proves it: unit / contract / e2e / real third party (Actions) / exploratory.
- **Test data**: fixtures, fakes, real data and who owns it.
- **Environments**: local, CI, dev stand, real third party; what cannot be reached from where.
- **Exploratory charters** (before G4): `Explore <area> with <resources> to discover <risks>`.
- **Not tested, and why**:

## 4. Primitives touched
| Primitive | Reused, extended or new | Why |
|---|---|---|

## 5. Diagram
```mermaid
flowchart LR
```

## 6. Tasks
| Task | Covers | Depends on | Risk |
|---|---|---|---|
| T1 | §2.1, A1 | - | low |

The last task also updates `PRODUCT.md`.

## 7. Out of scope

# Spec NNN: Name

- Status: Draft | Approved | Done | Superseded by spec NNN
- Implements: ADR XXXX, ADR YYYY
- Owner: <name>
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

## 2b. Layout (specs with UI)
One line per width: phone (< 600 px), tablet (600-899 px), desktop (≥ 900 px): what is where, what is first on screen, touch targets ≥ 44 px. Name the approved prototype if there is one. Lanes attach screenshots at 360, 768 and 1440 px; QA explore checks them.

## 3. Acceptance scenarios
- **A1** (§2.1) WHEN ... THEN the system SHALL ...
- **A2** (§2.2) WHEN ... THEN the system SHALL ...

## 3b. Test strategy
Short; reviewed with the spec (`factory/docs/process/qa.md`).
- **Risks** (most costly first): R1 ... → A1, A2
- **Levels**: per risk, the cheapest level that proves it: unit / contract / sim (virtual clock, `qa/sim/`) / e2e / real third party (Actions) / exploratory. One level per scenario; a second one needs a reason here (ADR 0021 D3).
- **Clock**: every scenario whose proof is a statistic over time (drift, retries, back-off, expiry, rate limits, "nothing for 30 s") is `sim`; the browser keeps one short real-time scenario per behaviour. Name any browser test over 60 s and why (ADR 0021 D1).
- **Test data**: fixtures, fakes, real data and who owns it. Every fake of an external service lists the real behaviours it imitates and the contract check that runs the same assertions against the real service (Actions).
- **What the user perceives**: for a real integration, the signal to assert (sound plays, image shows), not only the API event.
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

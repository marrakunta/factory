# factory

A spec-driven software factory run by Claude agents. One person acts as product owner; agents write the specs, build, test, review and merge. This repo holds only **how** the factory works. Each product lives in its own repo.

It runs a handful of personal products today and is shared as a working reference: the process, the scripts that enforce it, and the decisions behind both.

## The idea

- **Spec first.** No behaviour lands in code before a merged spec describes it. Decisions are recorded as ADRs and never deleted, only superseded.
- **Separate roles.** The agent that builds never reviews, and QA never sees how the code was built.
- **The owner decides at four gates only.** Everything else the factory decides and logs.
- **State lives in the repo**, not in a chat: each product's `REPORT.md`, open `lane` issues and `projects.yaml`.
- **Scripts drive the loop.** `scripts/next_step.py` reads a PR and prints the one next action, so the process doesn't depend on an agent's memory.

## Roles

| Role | Who | Does |
|---|---|---|
| Owner | a person | Answers yes/no at the gates. Never reads code or merges. |
| Coordinator | Claude in a Claude project chat | Plans, starts threads, drives PRs, merges, keeps `REPORT.md`. Never writes product code. |
| Implementer | one thread per spec (Opus) | Builds the spec lane by lane, one PR per lane. `agents/implementer.md` |
| Reviewer | one thread per spec, model by risk | Reviews each PR with no build context. `agents/reviewer.md` |
| QA | fresh threads (Sonnet) | Writes acceptance tests from the spec, then explores the live stand before acceptance. `agents/qa.md` |

## The flow

```
idea → ADR → spec → lanes (issues) → PR per lane → review → merge → QA → G4 acceptance
```

An idea first waits its turn in the product's queue, sorted against the product's goal (`skills/prioritize.md`). Once chosen:

1. **ADR.** The coordinator picks sensible defaults. Only one-way doors (data model, deletions, auth, money, external contracts) go to the owner.
2. **Spec** (`skills/spec.md`), with a test strategy and a task table.
3. **Lanes.** `scripts/open_lanes.py` turns the task table into issues. At most two lanes run at once, never on the same files.
4. **PRs** are driven with `scripts/next_step.py <pr> --repo <owner>/<product> --wait`: it checks the PR form, waits for CI and prints `ACTION`, `WAIT`, `NEEDS_OWNER` or `DONE`.
5. **Review by risk.** Low/medium risk: light or full review by a cheaper model, merge on green CI and approval. High risk: full review and a gate. At most two review rounds.
6. **Acceptance.** When every lane is merged, QA explores the dev stand, bugs get fixed, and the owner clicks through the demo in `REPORT.md`.

### Gates

| Gate | Owner approves |
|---|---|
| G1 ADR | one-way-door decisions only |
| G2 Spec | specs that contain a one-way door |
| G3 High risk | a PR labelled `risk:high` |
| G4 Acceptance | a finished spec, after clicking the demo |

Each gate is one yes/no card with a short digest and something to click: a prototype for visual decisions, the dev stand for acceptance. Details: `docs/process/gates.md`.

## Repo layout

| Path | What |
|---|---|
| `fleet.md` | The whole process in under 6000 bytes, for the coordinator |
| `docs/process/` | Detail loaded only when a step needs it: gates, QA, reports, access, CI time, new product |
| `docs/adr/` | Decisions about the factory itself, with context and consequences |
| `agents/` | Self-contained instructions for implementer, reviewer and QA threads |
| `skills/` | grill (idea → ADR), spec, review, preview (what to show at a gate), weed (weekly cleanup), sync (daily rule drift check), standup (weekday morning report) |
| `scripts/` | `next_step.py`, `brief.py` (a worker's brief), `open_lanes.py`, `door_check.py`, `lane_cost.py`, `risk_tier.py`, `proof.py` (proof of done), `pulse.py` (tails and weekly numbers), `remarks_check.py`, `memory_lint.py`, `bootstrap_product.sh`, `install_cloud_hooks.sh`, `setup_labels.sh`, `check_fleet.py` |
| `templates/` | Starting files for a product: `CLAUDE.md`, `PRODUCT.md`, `REPORT.md`, spec and ADR templates, PR and issue templates, QA tooling and workflows |
| `marrakunta/design` | The shared visual identity every product starts from (ADR 0011). Threads use it only as the `design-system` plugin and send gaps back with `/design-system:feedback` (ADR 0012) |
| `projects.yaml` | The products the factory runs |
| `tests/` | Tests for the scripts and QA tools (run in CI) |

## Start a product

1. Create an empty repo, then lay it out: `scripts/bootstrap_product.sh <path> <name>` and `scripts/setup_labels.sh <owner>/<name>`.
2. Add a row to `projects.yaml`.
3. Fill in the QA setup and the post-deploy smoke check as described in `docs/process/new-product.md`.
4. In the project chat, ask the coordinator to start: for example "Grill me on <feature> for <product>".

Each product repo then carries its own `CLAUDE.md` (rules), `PRODUCT.md` (how it works now, for the owner), `REPORT.md` (status), `specs/` and `docs/adr/`.

## Running it

The factory runs inside a Claude project: the project's instructions tell the coordinator to read `fleet.md`, and the factory and product repos are attached to the project. Every lane, review and QA pass runs as its own thread. Workers get a short brief from `scripts/brief.py` instead of reading the whole process, which keeps token use down (ADR 0003).

Owner-facing text (gate cards, `PRODUCT.md`, `REPORT.md` sections) is in Russian by design; everything agents read is in English.

Change the process by a PR to this repo. Process PRs are reviewed like `risk:low`.

## License

MIT, see `LICENSE`.

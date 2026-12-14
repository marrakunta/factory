# factory

Yuri's software factory: one orchestrator, many products. The process is in `fleet.md`; this repo holds only *how* we work. Each product has its own repo.

| Path | What |
|---|---|
| `fleet.md` | The process, for the orchestrator only: roles, gates, flow, review by risk, budget rules |
| `docs/process/` | Detail loaded only when a step needs it: gate digest, REPORT format, PRODUCT.md, new product |
| `skills/` | grill (idea → ADR), spec (ADR → spec), review (PR → verdict), weed (weekly doc weeding) |
| `agents/` | implementer and reviewer instructions |
| `scripts/next_step.py` | Prints the one next action for a PR; `--wait` waits for CI inside the script |
| `scripts/brief.py` | Prints a worker's whole brief (lane or review), so workers read only what they need |
| `scripts/open_lanes.py` | Opens lane issues from a spec's task table |
| `scripts/lane_cost.py` | Threads, review rounds and CI runs per lane, for REPORT.md |
| `scripts/check_fleet.py` | CI: fleet.md size limit, named files exist |
| `scripts/bootstrap_product.sh` | Lays out a new product folder from `templates/` |
| `scripts/setup_labels.sh` | Creates the labels a product repo needs |
| `templates/` | Starting files for every product |
| `projects.yaml` | The products the factory runs |
| `docs/adr/` | Decisions about the factory itself |

## Talking to the orchestrator
Use the "Factory" project in Claude. Write in the project chat, for example: "Continue unfold" or "Grill me on <feature> for unfold". Every lane and review runs as its own thread in the project.

## Yuri's four gates
| Gate | You | How |
|---|---|---|
| G1 ADR | accept one-way-door decisions (rare) | yes on a decision card in chat |
| G2 Spec | accept a spec with a one-way door (rare) | yes on a decision card in chat |
| G3 High risk | allow a risky change | yes on a decision card in chat |
| G4 Acceptance | accept a finished spec | click through the demo in REPORT.md, then yes on a card |

You never merge or comment on PRs; the orchestrator merges after your yes. Each card is a short digest: what we decide, what you will see, the recommendation.

The only product document to read is each product's `PRODUCT.md` (how it works now); status is in its `REPORT.md`.

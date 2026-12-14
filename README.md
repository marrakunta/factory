# factory

Yuri's software factory: one orchestrator, many products. The process is in `fleet.md`; this repo holds only *how* we work. Each product has its own repo.

| Path | What |
|---|---|
| `fleet.md` | The process: roles, gates, lanes, merge policy, REPORT format |
| `skills/` | grill (idea → ADR), spec (ADR → spec), review (PR → verdict) |
| `agents/` | implementer and reviewer instructions |
| `scripts/next_step.py` | Prints the one next action for a PR |
| `scripts/bootstrap_product.sh` | Lays out a new product folder from `templates/` |
| `scripts/setup_labels.sh` | Creates the labels a product repo needs |
| `scripts/lane.sh` | Worktrees for running a lane in Claude Code locally |
| `templates/` | Starting files for every product |
| `projects.yaml` | The products the factory runs |
| `docs/adr/` | Decisions about the factory itself |

## Talking to the orchestrator
Use the "Factory" project in Claude. Start a chat with, for example: "Continue unfold" or "Grill me on <feature> for unfold".

## Yuri's four gates
| Gate | You | How |
|---|---|---|
| G1 ADR | accept decisions | yes on a decision card in chat |
| G2 Spec | accept behaviours and tasks | yes on a decision card in chat |
| G3 High risk | allow a risky change | yes on a decision card in chat |
| G4 Acceptance | accept a finished spec | click through the demo in REPORT.md, then yes on a card |

You never merge or comment on PRs; the orchestrator merges after your yes.

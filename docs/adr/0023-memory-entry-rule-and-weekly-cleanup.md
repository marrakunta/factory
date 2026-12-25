# ADR 0023: What goes into project memory, and a Monday cleanup checked by a script

- Status: Accepted
- Date: 2026-12-25
- Door: two-way
- Extends: ADR 0014 D8 (memory size limit), ADR 0022 D4 (memory holds rules and pointers). Owner's yes in chat on 2026-12-25 to the harness research's next step "a rule for what goes into memory, and its cleanup every Monday".

## Context
On 2026-12-25 the project memory index had grown to 10.6 KB of standing rules, history and stale states (two reviews still "paused" days after they finished; a PR "open" after it was closed). The harness research thread (2026-12-25) found: memory fails less from size than from stale states a model believes without checking, and a hedge ("may be outdated") does not stop that, while overwriting the line does; append-style stores serve the superseded value often; an entry rule plus regular pruning beats saving everything. The weeding (`skills/weed.md`) trimmed only files over 4 KB and had no way to see stale lines.

## Decisions
- **D1. Entry rule** (`docs/process/memory.md`): save only the owner's standing rules and choices (dated), non-obvious environment facts, and pointers. Never live state (PR, deploy, "awaiting"), never what the repo records, never connector output or research bodies (pointer only).
- **D2. Form**: one dated fact per line; a new value overwrites its line; no hedges; notes under 4 KB with front matter; the index holds the rules summary and pointers only, under 3.5 KB; copy a note to `/archive/` before rewriting it.
- **D3. Monday cleanup inside the weeding**, no new scheduled task: the weeding thread dumps the notes to a scratch folder and runs `scripts/memory_lint.py`, which flags oversize notes, missing front matter, index lines that are not pointers, notes the index does not list, live-state words, hedges, and dated rules whose date has passed. Each flagged line is checked against its source and overwritten, archived or deleted. The owner's standing rules are never dropped; a temporary rule past its date is rewritten as ended.

## Options considered
| Option | For | Against |
|---|---|---|
| A separate scheduled memory task | Clear owner | One more thread a week; the weeding already runs Mondays |
| Prose rule only | No code | Stale lines are what slipped through prose before; a lint names them |
| Vector or external memory store | Search | The research found no gain at this size; adds a service |

## Consequences
- The lint matches words, so it can flag a line that is fine (a `STATE` word used for history); the weeding keeps such a line and says why in its PR.
- Dates in memory are written in full (`2026-12-28`), so the lint can see expired rules.

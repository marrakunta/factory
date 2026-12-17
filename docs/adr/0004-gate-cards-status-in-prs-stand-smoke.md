# ADR 0004: Gate cards from the merging thread, status inside work PRs, stand smoke, door check

- Status: Accepted
- Date: 2026-12-14
- Door: two-way

## Context
Four frictions on 2026-12-14 (unfold specs 003-004, sc-radio spec 001):
- The owner tapped a G3 card twice: his tap on the coordinator's card could not be forwarded to the lane thread that merges, and auto mode refused the merge on a peer's word.
- Status-only PRs (`REPORT.md`, `projects.yaml`, e.g. factory#12, #13) waited for someone to merge them: threads and the coordinator cannot push main.
- Threads could not open `*.up.railway.app`, so the owner was the first to see each live stand.
- Spec PRs went back twice only because a data-model decision was not marked as a one-way door.

## Decisions
- **D1.** A gate card is posted by the thread that will merge on the yes (lane thread for G3 and G4, spec thread for G1 and G2). The coordinator only re-shows it in chat.
- **D2.** No status-only PRs. `REPORT.md` and `projects.yaml` changes ride in the lane or spec PR they describe; the last lane PR carries only "pending acceptance"; after the owner's yes on the lane thread's own G4 card, that thread merges one follow-up PR with "Done / Accepted by the owner", exempt from review and the only allowed status-only PR. Supersedes the `[skip ci]` status commits of ADR 0003 D4.
- **D3.** Product repos run `stand-smoke` (GitHub Actions) after each Railway deploy of main: health plus first screen, in Playwright, against the stand. The two stand hosts are also on the cloud environment allowlist, so threads click through the stand before a G3 or G4 card.
- **D3a.** G3 shows the owner PR screenshots, not a Railway PR preview: PR environments are off to save money (the owner, 2026-12-14). The live stand is checked after merge by `stand-smoke`.
- **D4.** The spec template has a door checklist and a `Door:` header line; `scripts/door_check.py` flags unmarked decisions that touch data model, deletion, auth or secrets, money or external contracts. `next_step.py` runs it on spec PRs before review.

## Options considered
| Option | For | Against |
|---|---|---|
| Coordinator posts cards, forwards the tap | One place for the owner | Taps are not forwardable; double taps |
| Coordinator pushes status to main | No extra PR | Coordinator has no repo; auto mode blocks direct pushes |
| Door check in product CI | Runs without a thread | Copies the script into every product; factory is private |

## Consequences
The owner taps once per gate. Status lands with the work, so `REPORT.md` can lag a merge by one PR. A broken stand shows as a red `stand-smoke` check before the owner opens it. The keyword door check has false alarms; `(two-way: <why>)` silences one.

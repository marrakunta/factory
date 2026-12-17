# ADR 0011: The design system lives in its own repo

- Status: Accepted; D2 superseded by ADR 0012
- Date: 2026-12-17
- Door: two-way

## Context
The shared visual direction "Calm craft" (`design/DESIGN.md`, `design/trends.md`, `design/references/log.md`, `skills/design.md`) lived in this repo since #22. Its rhythm is research, not lanes: the owner drops references, a trend watch runs twice a month, and `DESIGN.md` changes after his yes. The owner asked on 2026-12-17 to run that work as its own project.

## Decisions
- **D1. Moved to `marrakunta/design`** with its history (`git filter-repo`). Paths there are repo-relative: `DESIGN.md`, `trends.md`, `references/log.md`, `skills/design.md`. The repo is private for now.
- **D2. The factory applies, the design project evolves.** (superseded by ADR 0012 D1 and D4: threads use the `design-system` plugin, gaps go as `/design-system:feedback` issues) Specs, UI lanes and UI reviews read `main` of `marrakunta/design` (attached read-only). The factory does not change that repo; a missing token or accent goes there as a PR after the owner's yes.
- **D3. No copies in products.** A product's merged spec states only what differs from `DESIGN.md`, as before (`skills/spec.md` 4c).
- **D4. The trend watch moves with it** and opens its PRs in `marrakunta/design`.

## Consequences
- UI threads need one more `add_repo` (read). If the repo is saved to this project's settings, threads get it without the call. (Superseded by ADR 0012: threads use the plugin, no `add_repo`.)
- The factory repo is smaller and public-facing; the design notes stay private until the owner decides otherwise.

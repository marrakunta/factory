# ADR 0012: Design rules come from the design-system plugin

- Status: Accepted
- Date: 2026-12-17
- Door: two-way
- Supersedes: ADR 0011 D2 (how the factory reads and changes the design system)

## Context
Since ADR 0011 factory threads attached `marrakunta/design` read-only and read its files directly. The design project now ships that repo as the Claude Code plugin `design-system`, with skills and commands that say how a product applies it. Two ways in (raw repo and plugin) would give threads two sources of instructions. The owner asked on 2026-12-17 that all UI work go through the plugin.

## Decisions
- **D1. The plugin is the only way in.** Specs, UI lanes, UI reviews and prototypes load the plugin, not the repo: skill `design-system:design-system` for any UI change, skill `design-system:designer` for new screens and prototypes. Threads no longer `add_repo` `marrakunta/design`. If the plugin is not loaded in a thread, the thread stops the UI part and tells the orchestrator; it does not fall back to reading the repo.
- **D2. Starter only for new web products.** A new web product starts with `/design-system:new-product` (Next.js + shadcn/ui, themed). A native iOS product (phrases) takes tokens and principles only, no starter. Existing products (unfold, sc-radio, music-bio) are not migrated to the starter: they apply the skill and the review to the screens they change.
- **D3. Review before the owner sees it.** `/design-system:review` runs, and its findings are fixed or listed, before any G1 or G2 card with a visual part, before G4 (alongside the QA screenshots) and on every UI PR. The gate digest says it ran.
- **D4. Gaps go back as feedback.** A missing token, a rule that did not work or a needed new pattern goes to the design project with `/design-system:feedback` (an issue in `marrakunta/design` labelled `from-product`). The factory never edits `DESIGN.md` or pushes to that repo; the product's merged spec wins until the system changes.
- **D5. Decisions cite sources.** Design choices in a spec or PR cite a reference or a principle ID from the plugin, aiming at Linear/Apple level in form and feel.

## Consequences
- ADR 0011 D1, D3 and D4 stand (the repo exists, no copies in products, the trend watch lives there). Its D2 is superseded by D1 and D4 here.
- A thread needs the plugin installed; a cloud thread that lacks it reports instead of guessing.
- One more review step before visual gates; it is cheap compared with the owner finding the issue on the stand.

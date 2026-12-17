---
name: design
description: Load for any UI work in any product (prototype, visual spec decision, UI lane, UI review) and for the design threads (references from the owner, trend watch). Keeps every product on the owner's shared visual direction.
---

# Design: one look across products

Source of truth: `factory/design/DESIGN.md` (tokens and rules, DESIGN.md format). Why each choice: `factory/design/trends.md`. The owner's references: `factory/design/references/log.md`. A product's merged spec wins over all of them.

## Prototype or visual spec
1. Read `design/DESIGN.md`. Start from its tokens; write in the spec only what differs for this product (accent, display face, special moments).
2. Prototype: light and dark, 360 and 1440 px, real copy, no lorem. Check the Do's and Don'ts list before you publish.
3. A product that is new to the family gets its accent and display face recorded in `DESIGN.md` front matter in the same factory PR.

## UI lane
- Use the product's tokens (CSS custom properties), never raw hex in components.
- Platform first (dialog, popover, anchor positioning, view transitions); libraries from the `DESIGN.md` Components list only.
- Self-check before the PR: contrast 4.5:1 both themes, focus ring visible, touch targets ≥ 44 px, `prefers-reduced-motion` and `prefers-reduced-transparency` honoured, no third-party font host.

## UI review
Add one line to the review: "Looks like the family: yes/no", naming any Don't it breaks. A broken Don't is P2; a contrast or focus failure is P1.

## References from the owner
When the owner drops a screenshot or link in chat:
1. Say in 2-3 lines what you see in it (type, colour, layout, motion) and what we could take.
2. Append one entry to `design/references/log.md`: date, link or project-files path, what he likes (his words), what we take, status `noted`.
3. If it changes a rule, propose the exact `DESIGN.md` change in one line and ask yes/no. After his yes, open a factory PR (`risk:low`) that changes `DESIGN.md`, sets the entry to `adopted`, and bumps the version note. Never change `DESIGN.md` without his yes.

## Trend watch (scheduled, every second Monday)
1. Skim the watch list at the bottom of `design/trends.md`: only items newer than "Last full scan".
2. Keep a finding only if it would change a rule in `DESIGN.md` or a line in the radar, with a source link you opened.
3. Nothing notable: change nothing, post nothing. Something notable: one factory PR (`risk:low`) updating `design/trends.md` (and a proposed `DESIGN.md` change, not applied), then at most 5 lines to the project chat with the link.

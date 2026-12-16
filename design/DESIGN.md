---
version: alpha
name: Calm craft (Yuri's design direction v0)
description: Shared visual direction for every factory product. Calm, precise, Apple-adjacent, content first; each product adds one accent and at most one display face.
colors:
  light:
    bg: "#FFFFFF"
    surface: "#F5F5F7"
    panel: "#FBFBFD"
    track: "rgba(118,118,128,0.12)"
    text: "#1D1D1F"
    text-secondary: "#6E6E73"
    hairline: "rgba(0,0,0,0.08)"
    bar: "rgba(255,255,255,0.78)"
    menu: "rgba(255,255,255,0.90)"
    success: "#1F8A4C"
    warning: "#B25E00"
    danger: "#D70015"
  dark:
    bg: "#0B0B0C"
    surface: "#1C1C1E"
    panel: "#141416"
    track: "rgba(118,118,128,0.24)"
    text: "#F5F5F7"
    text-secondary: "#A1A1A6"
    hairline: "rgba(255,255,255,0.10)"
    bar: "rgba(11,11,12,0.78)"
    menu: "rgba(44,44,46,0.92)"
    success: "#30D158"
    warning: "#FF9F0A"
    danger: "#FF453A"
  accents:
    unfold: { light: "#0A6CDB", dark: "#4C9BFF" }
    sc-radio: { light: "#1D1D1F", dark: "#F5F5F7", live: "#FF3B30" }
    music-bio: { light: "#B4532A", dark: "#F0956A" }
    phrases: { light: "#007AFF", dark: "#0A84FF" }
typography:
  ui: "-apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif"
  mono: "ui-monospace, 'SF Mono', Menlo, monospace"
  display-options: ["Newsreader", "Instrument Serif", "Inter Display", "Geist"]
  scale-px: { caption: 13, small: 15, body: 17, lead: 20, h3: 24, h2: 32, h1: 44, display: 64 }
  line-height: { body: 1.65, ui: 1.35, display: 1.08 }
  tracking: { body: "-0.01em", h1: "-0.02em", display: "-0.03em" }
  weights: { regular: 400, medium: 510, semibold: 600 }
rounded: { xs: 6, sm: 10, md: 16, lg: 22, xl: 26, pill: 9999 }
spacing: { base: 4, scale: [4, 8, 12, 16, 24, 32, 48, 64, 96], column-max: 680, page-max: 1200 }
motion:
  duration: { instant: 120ms, quick: 200ms, base: 320ms, slow: 560ms }
  easing: { out: "cubic-bezier(0.2, 0.8, 0.2, 1)", in-out: "cubic-bezier(0.65, 0, 0.35, 1)" }
  spring: { snappy: "stiffness 500, damping 32", gentle: "stiffness 260, damping 28" }
  press-scale: 0.97
components:
  button-primary: { height: 44, radius: pill, bg: accent, text: on-accent, weight: medium }
  button-quiet: { height: 44, radius: pill, bg: track, text: text }
  field: { height: 52, radius: xl, bg: surface, border: hairline }
  card: { radius: md, bg: surface, border: hairline, padding: 20 }
  floating-menu: { radius: pill, bg: menu, blur: 20px, border: hairline, shadow: "0 8px 30px rgba(0,0,0,0.12)" }
  bar: { bg: bar, blur: 20px, border-bottom: hairline }
---

# Calm craft: design direction v0

Owner: Yuri. Status: v0.1, 2026-12-16 (v0.1: landing "interface quilt", Yuri's yes). Source of the base look: unfold spec 004 (approved prototype https://claude.ai/artifact/6QanfeAsegMxaGTRxGaryo). Moodboard: see `design/README.md`. Trend radar behind each choice: `design/trends.md`.

A product's own merged spec always wins over this file. This file is the default a spec starts from, and what a reviewer checks "looks like us" against.

## Overview
Calm, precise, warm. The content is the hero; chrome recedes. It should feel like a well-made Apple app that a small studio built with care: quiet surfaces, one confident accent, generous space, motion that explains, never decorates. Not unique on purpose: current, tidy and beautiful, so Yuri's products read as one family.

Principles (in priority order):
1. **Content first, chrome recedes.** Navigation, toolbars and labels are quieter than the thing the user came for (Linear 2026: "don't compete for attention you haven't earned").
2. **One accent per product.** Neutrals do 90% of the work; the accent marks what you can act on and where you are.
3. **Structure is felt, not seen.** Hairlines and spacing over boxes and heavy shadows.
4. **Material only on floating chrome.** Blur (glass) for bars, menus and sheets that float over content; never under body text. Always readable with transparency off.
5. **Motion explains change.** Every animation answers "where did this come from, where did it go". Short, springy, interruptible; reduced-motion gets fades.
6. **Light and dark are equals.** Designed and screenshotted together; contrast 4.5:1 for text in both.
7. **AI without the tropes.** No sparkles, orbs, purple gradients or "magic" copy. AI output is just good text that streams in calmly, with its sources visible.

## Colors
- Neutrals above are shared by all products (Apple-like, slightly cool). Products may warm them (music-bio: warm white `#FBFAF7` ground) but keep the same lightness steps.
- One accent per product (table in front matter). The accent is used for: primary button, links, selection, focus ring, active underline. Never for large backgrounds.
- `accent-soft` = accent at 14% (light) / 22% (dark) for selection and highlight fills.
- Semantic colours only for real states (error, success, live). Don't reuse them as decoration.
- Write new tokens in OKLCH where a product needs derived shades (`oklch(from var(--accent) calc(l + 0.1) c h)`); keep hex for the shared base above so specs stay readable.
- Text on accent: check contrast; white fails on light accents in dark mode (unfold spec 004 §2.5 uses `#0B0B0C`). `contrast-color()` is in Interop 2026, use it once it ships everywhere.

## Typography
- UI text: the system stack (SF Pro on Apple devices). No web-font download for UI; no third-party font host at runtime (privacy, speed).
- Expression: a product may add **one** display face for headings, self-hosted woff2, variable if possible. Defaults by mood: editorial/personal → Newsreader or Instrument Serif; technical → Inter Display or Geist. music-bio's prototype uses Playfair Display; fine as a prototype, prefer Newsreader when it ships (better at screen sizes, variable).
- Body 17 px / 1.65 for reading surfaces, 15 px / 1.35 for dense UI. Big type gets negative tracking. Medium (510) instead of bold for UI emphasis.
- Numbers in tables and timers: `font-variant-numeric: tabular-nums`.

## Layout
- 4 px grid; spacing steps 4, 8, 12, 16, 24, 32, 48, 64, 96.
- Reading column max 680 px; pages max 1200 px; generous top space.
- Mobile first: every screen works at 360 px. Touch targets ≥ 44 px.
- Prefer container queries for components, media queries only for page layout.
- One primary action per screen.
- **Landing pages show the product, not illustrations** (v0.1, from the shadcn/ui reference): a short centred promise (display line, one lead, two pill buttons), then an "interface quilt": 3-4 columns of real task panels from the product on a `surface` stage, cards of unequal height, the bottom fading into the page. Panels hold the product's own objects and data; build representative ones when real screens don't exist yet.

## Elevation & Depth
- Level 0: `bg`. Level 1: `surface` cards with hairline border, no shadow. Level 2 (floating: menus, popovers, sheets): material (blur 20 px + translucent fill) + soft shadow `0 8px 30px rgba(0,0,0,.12)`.
- `@media (prefers-reduced-transparency: reduce)` → solid fill.
- Liquid Glass lesson (iOS 26 legibility backlash): glass is for chrome, tinted enough that text on it always passes contrast.

## Shapes
- Radii: 6 (chips inside controls), 10 (small controls), 16 (cards), 22 (message bubbles, sheets), 26 (composer), pill (buttons, menus, segmented controls).
- Concentric corners: inner radius = outer radius − padding.
- Icons: 1.5 px stroke line icons (Lucide on web, SF Symbols on iOS), 16–20 px, never filled-colour icon tiles.

## Motion & Micro-interaction
- Durations: 120 ms (press, hover), 200 ms (small reveals), 320 ms (panels, sheets), 560 ms (page-level). Easing `out` for entering, `in-out` for moving.
- Springs for anything the hand moves or that can be interrupted (sheets, pills, drag): Motion (motion.dev) in React; SwiftUI `.spring` on iOS.
- Press feedback: scale 0.97 at 120 ms.
- Navigation between views: CSS View Transitions (same-document) so the user sees where they went (unfold dive, music-bio chapter → track).
- Scroll-driven animations only for orientation (progress, sticky header shrink), never for hiding content.
- AI streaming: text appears in small fades (~150 ms per chunk), no blinking cursor block; "thinking" = a quiet shimmer on one line of secondary text.
- `prefers-reduced-motion: reduce` → opacity only, no movement.

## Voice & Content Strategy
- Short, plain, friendly; sentence case; no exclamation marks; no "AI magic" words.
- Empty states say what to do next in one line with one action.
- Errors say what happened and offer Retry; never blame the user.
- Russian UI copy follows the same rules (informal "ты" only where the product is personal).

## Components
Default stack for web products (React 19 + Vite, as unfold and sc-radio):
- **Platform first:** CSS custom properties, native `<dialog>`, Popover API, CSS anchor positioning, View Transitions, scroll-driven animations, container queries (all Interop 2026 focus areas). Reach for a library only when the platform lacks it.
- **When a product needs many controls:** shadcn/ui on Base UI (shadcn's default since July 2026), restyled with these tokens; copy only the components used.
- **Motion:** Motion (`motion/react`) for springs and layout animation; CSS for everything else.
- **AI text:** Streamdown for streaming markdown (unfold uses it); shadcn AI Elements as reference patterns for chat, sources and tool traces.
- **Icons:** Lucide, 1.5 stroke.
- **iOS (phrases):** SwiftUI system components, system materials and SF Symbols; tint = product accent. No custom chrome where the system has one.

Core component looks (see front matter for numbers): primary pill button, quiet pill button, rounded field with inline send, surface card, floating pill menu with blur, segmented control on `track`, blurred top bar, toast at the bottom centre.

## Do's and Don'ts
Do:
- Start every UI spec from these tokens and say what differs.
- Show light and dark side by side at 360 and 1440 px before asking Yuri.
- Use the accent sparingly: if everything is blue, nothing is.
- Make one moment per product delightful (unfold: dive transition; SC Radio: live sync pulse; music-bio: timeline scroll).

Don't:
- Gradient washes, purple-on-white, glowing orbs, sparkle icons, emoji as icons.
- Left-border "callout" cards, nested cards, shadows on every card.
- More than one display face, or a web font for body text.
- Bento grids for content that is really a list.
- Glass under body text; colour-only state; text under 4.5:1.
- Animations longer than 600 ms in product UI, or any that block input.

# Trend radar

What is current in UI, and what we do about it. Adopt = in `DESIGN.md` now. Trial = try in one product. Hold = watch. Avoid = we decided against. Each line cites a source. Updated by the trend watch (`skills/design.md`, "Trend watch") and when the owner sends references.

Last full scan: 2026-12-16.

## Adopt
- **Calm design**: fewer choices, more white space, restrained motion; AI products dropping orbs and sparkles. [wavespace 2027 trends](https://www.wavespace.agency/blog/ui-design-trends)
- **Chrome recedes, warmer restrained neutrals, softer separators** (Linear refresh, March 2026). [Linear: behind the latest design refresh](https://linear.app/now/behind-the-latest-design-refresh)
- **Platform CSS**: anchor positioning, container style queries, dialogs and popovers, scroll-driven animations, view transitions, `attr()`, plus `contrast-color()`, `shape()` (Interop 2026). [web.dev: Interop 2026](https://web.dev/blog/interop-2026)
- **OKLCH colour and relative colour syntax** for derived shades. [Chrome: modern colour guidance](https://developer.chrome.com/docs/modern-web-guidance/guides/visual-design/color), [MDN oklch()](https://developer.mozilla.org/docs/Web/CSS/color_value/oklch)
- **Spring physics motion** (Material 3 Expressive, Motion). [wavespace](https://www.wavespace.agency/blog/ui-design-trends)
- **DESIGN.md**: agent-readable design intent in one file (Google Stitch, open spec). This folder uses it. [Google blog](https://blog.google/innovation-and-ai/models-and-research/google-labs/stitch-design-md/), [spec](https://raw.githubusercontent.com/google-labs-code/design.md/main/docs/spec.md)
- **Debranding**: fewer colours, one variable family, simpler marks. [design-agent.dev, July 2026](https://design-agent.dev/blog/design-trends-july-2026-vol5/)
- **AI-native patterns**: streaming answers, prompt-first layouts, trust cues (sources, quotes), human in the loop. [wavespace](https://www.wavespace.agency/blog/ui-design-trends), [Smashing: design patterns for AI interfaces](https://www.smashingmagazine.com/2025/07/design-patterns-ai-interfaces/), [shadcn changelog: AI Elements, Human in the Loop](https://ui.shadcn.com/docs/changelog)
- **TL;DR first**: structured overview up front, details on demand (fits unfold peek/dive). [Webflow 2026 trends](https://webflow.com/blog/web-design-trends-2026)

## Trial
- **Serif comeback** as a counter to uniform AI aesthetics; high-contrast or classic serifs for display (music-bio). [Creative Bloq typography 2026](https://www.creativebloq.com/design/fonts-typography/breaking-rules-and-bringing-joy-top-typography-trends-for-2026)
- **Glassmorphism 2.0 / Liquid Glass**: tinted, hierarchy-first glass on floating chrome only. Legibility backlash on iOS 26 is the warning. [wavespace](https://www.wavespace.agency/blog/ui-design-trends), [MacRumors: Liquid Glass critiques](https://www.macrumors.com/2025/09/17/ios-26-liquid-glass-critiques/)
- **Kinetic / dynamic type** for one hero moment per product (Wrapped-style). [Webflow](https://webflow.com/blog/web-design-trends-2026), [Creative Bloq](https://www.creativebloq.com/design/fonts-typography/breaking-rules-and-bringing-joy-top-typography-trends-for-2026)
- **Infinite canvas** (dot grid, nodes) for maps: unfold conversation map. [Webflow](https://webflow.com/blog/web-design-trends-2026)
- **Generative UI**: screens assembled around context; the design system becomes the thing to audit. [design-agent.dev](https://design-agent.dev/blog/design-trends-july-2026-vol5/)

## Hold
- **Explosion of colour** (full palettes instead of one accent). Conflicts with principle 2; maybe for music-bio chapters only. [Webflow](https://webflow.com/blog/web-design-trends-2026)
- **Structural UI**: hard edges, bold serifs, dense layouts (Vercel, Gumroad, Are.na). [wavespace](https://www.wavespace.agency/blog/ui-design-trends)
- **Deliberate friction**: grain, texture, imperfection. [Creative Bloq](https://www.creativebloq.com/design/fonts-typography/breaking-rules-and-bringing-joy-top-typography-trends-for-2026)

## Avoid
- **Bento grids** for content that is a list. Fine for a landing page, not for our product screens. [wavespace](https://www.wavespace.agency/blog/ui-design-trends)
- **AI slop look**: Inter-on-white with purple gradients, cookie-cutter layouts. [Anthropic: improving frontend design through skills](https://claude.com/blog/improving-frontend-design-through-skills)

## Libraries and tools (state, December 2026)
- shadcn/ui: Base UI is the default primitive layer (July 2026), React Aria option, presets (`shadcn preset`), chat components, AI Elements, Human in the Loop. [changelog](https://ui.shadcn.com/docs/changelog)
- Motion (motion.dev) for React springs and layout animation; Streamdown for streaming markdown.
- Anthropic `frontend-design` skill (Claude Code plugin `anthropics/claude-code/plugins/frontend-design`): good anti-slop rules; we keep its spirit but override "avoid system fonts" for UI text (privacy and speed, unfold spec 004).

## Where to look (watch list)
Linear Now, Vercel/Geist, Apple Newsroom and HIG, Material Design blog, web.dev and WebKit blogs, shadcn changelog, motion.dev blog, Smashing Magazine, UX Collective, Creative Bloq, Webflow blog, Mobbin and Refero (real product screens), Godly and Land-book (sites).

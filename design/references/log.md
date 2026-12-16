# References log

Yuri's references and what we took from them. Newest first. Format per entry:

```
## YYYY-MM-DD: <short name>
- Source: <link or project-files path>
- Yuri: <what he likes, his words>
- Take: <what we take: type, colour, layout, motion>
- Status: noted | adopted (DESIGN.md vX) | rejected (why)
```

## 2026-12-16: shadcn/ui style (via Refero Styles)
- Source: https://refero.design/styles/200b455f-0b23-459c-99dc-421439de886b
- Yuri: "что скажешь?"
- Take: monochrome shell where the product itself is the hero ("interface quilt" of real task panels on a #f5f5f5 stage); weight 500 for UI hierarchy, 600 only for the display line with -0.05em tracking; black primary + pale-gray secondary pill buttons; 3-layer edge shadow `0 0 0 1px rgba(23,23,23,.05), 0 1px 3px rgba(0,0,0,.1), 0 1px 2px -1px rgba(0,0,0,.1)` as definition, not elevation. Fits Calm craft (neutral, chrome recedes). Differs: Geist instead of system font, 35-36 px controls (we keep 44 px on touch), no accent colour (matches SC Radio's monochrome).
- Also: Refero exports any style as DESIGN.md and has an MCP server, so future references can be pulled in that format.
- Status: adopted (DESIGN.md v0.1: landing "interface quilt"); rejected: 36 px desktop controls (Yuri kept 44 px everywhere)

## 2026-12-14: unfold restyle prototype
- Source: https://claude.ai/artifact/6QanfeAsegMxaGTRxGaryo
- Yuri: "выглядит и ощущается отлично, апрув"
- Take: the whole neutral base, blur bar and menu, pill controls, 680 px column, system font (unfold spec 004)
- Status: adopted (DESIGN.md v0)

## 2026-12-16: music autobiography prototype v3 (approved)
- Source: https://claude.ai/artifact/13xWJJdnbBrndUyC52KzyP (page "v3": phone and web)
- Yuri: "да, так лучше, принимаю" (12:23), after "сделай ещё более минималистично" and "где ютуб?"
- Take: list rows with only year, title and artist (no covers); expand in place; a 16:9 YouTube player as the hero of a track; desktop = list left, track right; Literata as music-bio's display face (Newsreader has no Cyrillic); chapter colours dropped for one accent
- Status: adopted (music-bio spec 001)

## 2026-12-16: music autobiography prototype v1
- Source: https://claude.ai/artifact/MZifQ2eFUicFHG8suLFWZv
- Yuri: "концептуально ок, визуально и по ux не нравится"
- Take: nothing visual; the concept (timeline by chapters, track card, share link) stays
- Status: rejected (look and UX)

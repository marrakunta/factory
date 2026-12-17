# Preview: show the owner the product at a gate

Load this only when you post a gate card. The owner must see the thing, not read about it. Add to the digest one line **Посмотреть:** with a link and what to click. Never ask for a yes on a visual change without it.

| Gate | What to give | Line to write |
|---|---|---|
| G1, G2, decision is visual | One-page clickable HTML prototype, no backend, published as an artifact | link + "нажми X, увидишь Y" |
| G3, risky PR | PR screenshots (Railway PR environments are off to save money) | link + "нажми X, увидишь изменение"; if nothing changes on screen, say "на экране ничего не меняется" |
| G4, finished feature | Dev environment URL (Railway, auto-updated from `main`) | link + the demo script from `REPORT.md` |

Threads can open the stands (`docs/process/access.md`). Before a G3 or G4 card, the thread that posts it opens the stand with Playwright, walks the demo script once and attaches a screenshot, so the owner is never the first to see a broken stand. Also check the `stand-smoke` run for main is green (`docs/process/stand-smoke.md`): it is the only check of the live stand before the owner opens it. If it is red or missing, fix that first or say so in the digest.

Design review first (ADR 0012): before a G1 or G2 card with a prototype and before a G4 card, run `/design-system:review` on the prototype or the stand URL (plugin `design-system`), fix what it finds or list it, and write the **Дизайн** line of the digest. Prototypes are built with the `design-system:designer` skill.

Rules:
- Environments use the fake model. Real Claude only when the owner sets the key in Railway settings; the key is never in code, prompts or chat.
- If the preview is not up (build failed, not connected yet), say so in the digest and fall back to screenshots in the PR. Do not ask for a yes without one of the two.
- Prototype: one self-contained HTML file, fake data, only the screens the decision is about.
- Railway setup lives in the product repo (`Dockerfile`, `railway.json`, `deploy/README.md`).

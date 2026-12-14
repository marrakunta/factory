# Preview: show Yuri the product at a gate

Load this only when you post a gate card. Yuri must see the thing, not read about it. Add to the digest one line **Посмотреть:** with a link and what to click. Never ask for a yes on a visual change without it.

| Gate | What to give | Line to write |
|---|---|---|
| G1, G2, decision is visual | One-page clickable HTML prototype, no backend, published as an artifact | link + "нажми X, увидишь Y" |
| G3, risky PR | Railway preview URL of that PR's environment | link + "нажми X, увидишь изменение"; if nothing changes on screen, say "на экране ничего не меняется" |
| G4, finished feature | Dev environment URL (Railway, auto-updated from `main`) | link + the demo script from `REPORT.md` |

Rules:
- Environments use the fake model. Real Claude only when Yuri sets the key in Railway settings; the key is never in code, prompts or chat.
- If the preview is not up (build failed, not connected yet), say so in the digest and fall back to screenshots in the PR. Do not ask for a yes without one of the two.
- Prototype: one self-contained HTML file, fake data, only the screens the decision is about.
- Railway setup lives in the product repo (`Dockerfile`, `railway.json`, `deploy/README.md`).

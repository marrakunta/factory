---
name: qa
description: Pre-G4 QA pass on the live dev stand. Run by the thread that owns the spec's last lane, after its PR is merged and deployed, before the G4 card.
---

# QA: Yuri gets a tested product

Yuri should never be the first to find an obvious bug. No G4 card until this pass is green.

## When
After the last lane's PR is merged, Railway has deployed it and the `stand-smoke` check on that main commit is green (`gh api repos/<owner>/<product>/commits/<sha>/check-runs`). The thread that owns the last lane runs it. It already knows the code, so no extra thread is needed.

## What
Use Playwright from the thread against the stand URL (threads can reach it; `docs/process/access.md`). Use throwaway data. The stand is shared with Yuri.
1. **The demo script.** Walk the exact G4 demo steps from `REPORT.md`, step by step, as Yuri will. Take a screenshot at each step that shows a result.
2. **Exploratory pass, about 15 minutes:**
   - empty, error and loading states
   - long and odd input (very long text, emoji, Cyrillic, pasted markdown)
   - fast double clicks, and back/forward and reload in the middle of a flow
   - light and dark theme
   - a narrow window (390 px) and a wide one (1440 px)
   - the console stays free of errors and failed requests
3. Check every acceptance scenario of the spec that the demo does not cover, at least once by hand.

## Results
- **Bug that breaks spec behaviour:** fix it in a `risk:`-labelled fix PR with a regression test. It gets a normal review and merge, then repeat the pass for what it touched.
- **Behaviour the spec does not describe, or gets wrong:** no code. Stop and tell the orchestrator; it opens a spec PR.
- **Polish and nice-to-have:** a `friction` issue, or a line under **Решил сам** if you chose a default.
- Save the screenshots to `/mnt/project-files/<product>/<spec>-qa/`. The G4 card's **Проверено** line (`docs/process/gates.md`) lists what was walked and found: "демо пройдено, 2 бага исправлено (#61, #62), консоль чистая".

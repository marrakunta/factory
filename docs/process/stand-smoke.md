# Stand smoke: check the dev stand after every deploy

Thread sandboxes cannot open `*.up.railway.app` (the cloud proxy refuses it), so before this check the owner was the first to see the live product. GitHub Actions can reach the stand, so it checks it for us.

## How it works
1. A merge to `main` makes Railway build and deploy. When the deploy is live, Railway posts a commit status (`<project> - <service>`, state `success`).
2. That status event starts `.github/workflows/stand-smoke.yml` in the product repo. It runs `playwright.stand.config.ts` (tests in `stand/*.stand.ts`) against `STAND_URL`: the health endpoint answers 200, the first screen renders with the right title and no console errors.
3. A red run shows as a failed `stand-smoke` check on that commit. Threads read it with `gh api repos/<owner>/<product>/commits/<sha>/check-runs` (REST works; the Actions run pages and repo variables are not reachable from threads).
4. You can start it by hand: `gh api -X POST repos/<owner>/<product>/actions/workflows/stand-smoke.yml/dispatches -f ref=main` (if the proxy refuses it, the owner can press "Run workflow" in Actions).

## Add it to a product
Copy from `factory/templates/`:
- `github/workflows/stand-smoke.yml` → `.github/workflows/`, fill `{{STAND_URL}}` and `{{WORKDIR}}` (the folder with `package.json` and `@playwright/test`).
- `stand/playwright.stand.config.ts` → `<WORKDIR>/`, `stand/smoke.stand.ts` → `<WORKDIR>/stand/`, fill the health path and page title.
`STAND_URL` can be overridden by a repo variable of the same name (GitHub → Settings → Variables).

## Rules
- Keep it short: what proves the deploy is alive. Feature coverage lives in `make verify`.
- The stand is shared with the owner: read-only checks, or throwaway data that does not show on his screens.
- Not a gate and not part of `make verify`. A red smoke after a merge is a `risk:low` fix lane, before any gate card that points the owner at the stand.

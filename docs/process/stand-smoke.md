# Stand smoke: check the dev stand after every deploy

Without this check the owner is the first to see a broken stand. Two runs of the same smoke protect him: the thread that merged runs it from its sandbox (the stand hosts are on the allowlist), and GitHub Actions runs it again when Actions are on. ADR 0004 D3, ADR 0018.

## After your merge (the thread that merged)
1. Wait for the deploy: `gh api repos/<owner>/<product>/commits/<merge sha>/status` shows Railway's status (`<project> - <service>`). `success` means the new version is live; `failure` means Railway kept the old one (the healthcheck or the build failed): fix forward in a new PR, nothing to revert on the stand.
2. Run the smoke against the stand: `STAND_URL=<stand url> npx playwright test -c playwright.stand.config.ts` in the product's `WORKDIR`. About one minute.
3. Red: wait 30 s and run it once more. Red twice: open a PR that only reverts your merge commit (`git revert <merge sha>`; its changed files must be exactly the files of that merge). If the product's `CLAUDE.md` allows merging such a revert without a card, merge it; otherwise post one card, "Revert <repo>#N and redeploy?". After the merge wait for the deploy, run the smoke again, tell the owner in one line what was reverted and why, and bring the fix back as a new PR through the normal path.
4. If the revert cannot deploy either, roll the service back to the last successful deployment with the Railway connector (it waits for the owner's tap) and tell the owner.
A new stand's host must be on the cloud allowlist before the smoke can run from a thread (`docs/process/access.md`).
A revert does not undo data. A PR that changes the data model is a one-way door and waits for the owner before it merges.

## How the Actions run works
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
- Not a gate and not part of `make verify`. A red smoke after a merge is reverted by the thread that merged (above); the fix is a new PR, before any gate card that points the owner at the stand.
- Each Railway service has a healthcheck path, so a version that does not start never replaces the working one. Turn on "Wait for CI" in the service when Actions are on.

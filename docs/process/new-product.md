# New product

1. Yuri creates an empty folder or repo name; the orchestrator runs `scripts/bootstrap_product.sh <path> <name>` (templates, CLAUDE.md, PRODUCT.md, REPORT.md) and adds a row to `projects.yaml`.
2. Claude Code on Yuri's Mac (or Yuri) creates the private GitHub repo, pushes it and runs `scripts/setup_labels.sh <owner>/<name>`.
3. In the product's CI workflow, cancel in-progress runs only for pull requests (`cancel-in-progress: ${{ github.event_name == 'pull_request' }}`), so a quick second merge never cancels main's run.
4. Add the post-deploy smoke (`docs/process/stand-smoke.md`) once the Railway stand exists.
5. Independent QA (`docs/process/qa.md`, every product, not only SC Radio): `bootstrap_product.sh` already copies `templates/qa/` to `qa/` and `qa.yml`, `qa-guard.yml` to `.github/workflows/` (WORKDIR `.`). Fill the `{{START_COMMAND}}` and `{{HEALTH_PATH}}` marks in `qa/playwright.qa.config.ts`, add Stryker (`npm i -D @stryker-mutator/core @stryker-mutator/vitest-runner`), set the globs in `qa/mutation.json`, add a `qa` target to `make verify` (see sc-radio's Makefile), give each spec a §3b, and run `python qa/tools/mutate_changed.py --all` once for the baseline. Monorepo (JS in a subfolder, e.g. unfold's `app/`): keep `qa/` at the repo root, set `node_dir` in `qa/mutation.json` and `NODE_DIR` in `qa.yml`, give `qa/` its own `package.json` for `@playwright/test`. Mutation covers TypeScript only; Python logic is not mutation-tested yet (known gap, say so in §3b).
6. First grill.

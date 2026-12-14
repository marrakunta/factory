# New product

1. Yuri creates an empty folder or repo name; the orchestrator runs `scripts/bootstrap_product.sh <path> <name>` (templates, CLAUDE.md, PRODUCT.md, REPORT.md) and adds a row to `projects.yaml`.
2. Claude Code on Yuri's Mac (or Yuri) creates the private GitHub repo, pushes it and runs `scripts/setup_labels.sh <owner>/<name>`.
3. In the product's CI workflow, cancel in-progress runs only for pull requests (`cancel-in-progress: ${{ github.event_name == 'pull_request' }}`), so a quick second merge never cancels main's run.
4. Add the post-deploy smoke (`docs/process/stand-smoke.md`) once the Railway stand exists.
5. Independent QA (`docs/process/qa.md`): copy `templates/qa/` to the product's `qa/` and `templates/github/workflows/qa.yml` and `qa-guard.yml` to `.github/workflows/` (fill `{{WORKDIR}}`), add Stryker (`npm i -D @stryker-mutator/core @stryker-mutator/vitest-runner`), set the globs in `qa/mutation.json`, and run `python qa/tools/mutate_changed.py --all` once for the baseline.
6. First grill.

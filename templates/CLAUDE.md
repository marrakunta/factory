# {{NAME}}

{{ONE_LINE_DESCRIPTION}}

## Verify locally
- `make verify` runs lint, unit tests and e2e. Nothing is done until it is green.
- UI changes: attach screenshots (and a short video for flows) to the PR.

## Map
- How the product works now, for the owner: `PRODUCT.md` (one page, Russian). The last lane of each spec updates it.
- Why things are the way they are: `docs/adr/` (accepted decisions win over your preferences).
- What matters now: `docs/focus.md` (the goal) and the open issues with a `queue:` label (the order).
- What to build: `specs/` (numbered decisions and behaviours; cite them in code as `// spec 001 §2.3`).
- Building blocks that exist: `docs/primitives.yaml`. Extend or reuse before adding new ones.
- Status for the owner: `REPORT.md`. The process itself lives in the `factory` repo (`fleet.md`).
- PR format: `.github/pull_request_template.md`. Friction you hit: `.github/ISSUE_TEMPLATE/friction.md`.

## Hard rules
- Done = merged to main with green CI. Never mark anything done before that.
- No secrets in code, logs or prompts. Never read or edit `.env*` files. On the Mac and in Remote Control `.claude/hooks/guard.py` blocks this, `rm -rf`, force-push, pushes to main and Railway deletions, and a hook formats each file you edit; in cloud threads only the git hooks run, so the rules hold there by your own care and you format before committing.
- Spec first, then code: build only behaviour a merged spec describes. Never delete a decision; mark it `superseded by` or `deprecated`.
- One-way-door changes (data model, deletions, auth, money, external contracts) wait for the owner.

# Guardrails as hooks

The hard rules that used to live only in prose are checked by the harness before every tool call (ADR 0009).

## What is blocked
`templates/.claude/hooks/guard.py`, a PreToolUse hook. Exit 2 stops the call and tells the agent why.

| Rule | Blocked | Still fine |
|---|---|---|
| env | reading, editing or grepping `.env`, `.env.local`, `.env.production`, ... (Bash, Read, Edit, Write, Grep) | `.env.example`, `.sample`, `.template`; `process.env`, `os.environ`; `.env` mentioned in a commit message or heredoc body |
| rm | `rm -rf` (any spelling, also `find -exec rm -rf`) | targets under `/tmp/`, build output and caches (`node_modules`, `dist`, `coverage`, `test-results`, ...) |
| push | `--force`, `-f`, `+ref`, `--mirror`; `--force-with-lease` outside `claude/*`; pushing or deleting `main`/`master` (also via `cd x &&`, `git -C x`, bare `git push` on main); `gh api` writes to `git/refs/heads/main` or `contents/` without `branch=` | `--force-with-lease` on your `claude/*` branch (reset after merge); merging PRs through the API; `marrakunta/ventures`, a data-only repo that commits to main by its own CLAUDE.md |
| railway | MCP `delete-*`, `set-variables`, `restore-*`, `reset-database-password`, `reset-bucket-credentials`, major upgrades and reverts, and the Railway agent tools (`railway-agent`, `run-cloud-agent-task`), which can do all of that themselves; CLI `railway delete/down/remove`, `railway variables --set` | reads, logs, `redeploy`, `railway up` |

There is no approval file and no bypass flag: the owner never runs commands, and an agent could write any approval file. A blocked step that is really needed goes to the owner as a yes/no card; they do it in the provider's UI or approves a change to `guard.py`. If the guard itself crashes it lets the call through and prints `factory guard error`, and every hook command allows the call when its script file is missing (an old checkout): a broken or absent guard must not stop every thread.

It is a seatbelt against mistakes, not a sandbox: `python -c` building a path at run time gets past it.

## Deny rules
`templates/.claude/settings.json` also carries `permissions.deny` for the file tools: `Read` and `Edit` of `.env`, `.env.local`, `.env.*.local`, `.env.development`, `.env.production`, `.env.staging`, `.env.test` at any depth (ADR 0019 D6). An explicit list, so `.env.example` stays readable. A deny rule wins over any allow rule and any hook answer; the guard still covers Bash. Like the Claude hooks, deny rules apply on the Mac and in Remote Control, not in cloud threads.

## Where each rule fires
| Mechanism | Cloud thread | Mac, Remote Control | CI |
|---|---|---|---|
| Deny rules, Claude hooks (`guard.py`, `format.py`) | no | yes, in a repo that carries `.claude/` | no |
| Git hooks `pre-push`, `pre-commit` (`core.hooksPath`) | yes | after running the installer | no |
| `next_step.py` (risk floor, PR form, deleted decisions, status-only PRs, QA coverage) | yes | yes | no |
| GitHub ruleset on `main` (`factory` only, and only once the owner imports it: not active on 2026-12-25; private product repos go without, ADR 0019 D8) | once imported | once imported | once imported |
| Tool permissions of the Railway connector on claude.ai | yes | for the account's connectors | no |
| Auto mode classifier (force-push, unapproved merges, production deploys; reads `CLAUDE.md`) | yes | yes | no |
| `qa-guard`, `check_fleet.py`, `make verify` | run by the thread until Actions return | same | yes |

A rule that a mechanism checks keeps its plain sentence in `CLAUDE.md` or the role file (ADR 0019 D10).

## Formatter
`templates/.claude/hooks/format.py`, a PostToolUse hook on Edit and Write. It formats the edited file with the product's own tool, found by walking up from the file: prettier from `node_modules/.bin` when a prettier config is in reach, `ruff format` when the nearest `pyproject.toml` has `[tool.ruff]`, `swift format` when a `.swift-format` is in reach. Formats only (no lint autofix). Silent and never failing when the tool or config is missing.

## Where the hooks load
- **The owner's Mac, Remote Control, single-repo sessions**: Claude Code starts inside the repo and reads its `.claude/settings.json`. `bootstrap_product.sh` copies `.claude/` into every new product; existing products get it in a follow-up PR each. The factory's own `.claude/settings.json` points at `templates/.claude/hooks/`.
- **Cloud project threads**: they start in the folder that holds all checkouts, and Claude Code never reads `.claude/settings.json` of sibling repos (only their CLAUDE.md; see anthropics/claude-code#52934). So the cloud environment's setup script installs the same hooks at user level:
  `if [ -f factory/scripts/install_cloud_hooks.sh ]; then bash factory/scripts/install_cloud_hooks.sh; else echo "WARNING: factory not cloned, cloud hooks NOT installed"; fi`
  It copies the hooks to `~/.claude/factory-hooks/` (so checking out an old factory commit cannot remove them) and points `~/.claude/settings.json` at them. Hooks are read once at session start; editing settings mid-session changes nothing.
  **Checked 2026-12-17, two fresh threads: the Claude hooks do not load there.** The cloud preloads Claude Code before the setup script finishes (preload 08:34:10, settings written 08:34:30), and hooks are read only at start. So in cloud threads the `.env`, `rm` and Railway rules stay prose-only.
  **What does hold in cloud threads: the push rules.** The installer also sets `git config --global core.hooksPath ~/.claude/factory-hooks/git`. git reads its config on every command, so `templates/.claude/hooks/git/pre-push` runs on every push from the first minute: no push or delete of main/master (except `marrakunta/ventures`), no non-fast-forward push outside `claude/*`. It sees the real refs, so it needs no command parsing. Like any git hook it is skipped by `git push --no-verify` or a `-c core.hooksPath=` override: a seatbelt, not a lock. The global path also hides repo-local `.git/hooks`, so a tool that installs there (`pre-commit install`, lefthook) will not run in cloud threads. Check: in a fresh thread, `git config --global core.hooksPath` prints the path and `git push origin HEAD:main` in a product repo is refused.
  **The commit rules hold there too** (ADR 0019 D5): `templates/.claude/hooks/git/pre-commit` refuses a commit that adds a `.env` file, a line with a live-looking key, or, in a public repo, an author email that is not a noreply address. git does not run it for cherry-pick, merge, rebase or revert.
  Re-checked 2026-12-20 (Claude Code 2.1.353): the docs now say outright that cloud project threads apply no repository permission rules, hooks or `env`, and the guard still does not fire there.

Tests: `tests/test_hooks.py` (every rule both ways, the formatter with fake tools, both installers).

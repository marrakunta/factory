# Guardrails as hooks

The hard rules that used to live only in prose are checked by the harness before every tool call (ADR 0009).

## What is blocked
`templates/.claude/hooks/guard.py`, a PreToolUse hook. Exit 2 stops the call and tells the agent why.

| Rule | Blocked | Still fine |
|---|---|---|
| env | reading, editing or grepping `.env`, `.env.local`, `.env.production`, ... (Bash, Read, Edit, Write, Grep) | `.env.example`, `.sample`, `.template`; `process.env`, `os.environ`; `.env` mentioned in a commit message or heredoc body |
| rm | `rm -rf` (any spelling) | targets under `/tmp/`, build output and caches (`node_modules`, `dist`, `coverage`, `test-results`, ...) |
| push | `--force`, `-f`, `+ref`, `--mirror`; `--force-with-lease` outside `claude/*`; pushing or deleting `main`/`master` (also via `cd x &&`, `git -C x`, bare `git push` on main); `gh api` writes to `git/refs/heads/main` or `contents/` without `branch=` | `--force-with-lease` on your `claude/*` branch (reset after merge); merging PRs through the API; `marrakunta/ventures`, a data-only repo that commits to main by its own CLAUDE.md |
| railway | MCP `delete-*`, `set-variables`, `restore-*`, `reset-database-password`, major upgrades and reverts; CLI `railway delete/down/remove`, `railway variables --set` | reads, logs, `redeploy`, `railway up` |

There is no approval file and no bypass flag: the owner never runs commands, and an agent could write any approval file. A blocked step that is really needed goes to the owner as a yes/no card; they do it in the provider's UI or approves a change to `guard.py`. If the guard itself crashes it lets the call through and prints `factory guard error`: a broken guard must not stop every thread.

It is a seatbelt against mistakes, not a sandbox: `python -c` building a path at run time gets past it.

## Formatter
`templates/.claude/hooks/format.py`, a PostToolUse hook on Edit and Write. It formats the edited file with the product's own tool, found by walking up from the file: prettier from `node_modules/.bin` when a prettier config is in reach, `ruff format` when the nearest `pyproject.toml` has `[tool.ruff]`, `swift format` when a `.swift-format` is in reach. Formats only (no lint autofix). Silent and never failing when the tool or config is missing.

## Where the hooks load
- **The owner's Mac, Remote Control, single-repo sessions**: Claude Code starts inside the repo and reads its `.claude/settings.json`. `bootstrap_product.sh` copies `.claude/` into every new product; existing products get it in a follow-up PR each. The factory's own `.claude/settings.json` points at `templates/.claude/hooks/`.
- **Cloud project threads**: they start in the folder that holds all checkouts, and Claude Code never reads `.claude/settings.json` of sibling repos (only their CLAUDE.md; see anthropics/claude-code#52934). So the cloud environment's setup script installs the same hooks at user level:
  `if [ -f factory/scripts/install_cloud_hooks.sh ]; then bash factory/scripts/install_cloud_hooks.sh; fi`
  It writes `~/.claude/settings.json`, pointing at `factory/templates/.claude/hooks/`, so a thread always runs the guard from the factory checkout of that session. Hooks are read once at session start; editing settings mid-session changes nothing.

Tests: `tests/test_hooks.py` (every rule both ways, the formatter with fake tools, both installers).

# ADR 0009: Hard rules enforced by hooks, not only by prose

- Status: Accepted
- Date: 2026-12-17
- Door: two-way

## Context
The rules "never read `.env*`", "nobody pushes main", "no force-push", "one-way doors wait for the owner" (Railway deletions, live variables) were text in CLAUDE.md and briefs. Text is followed most of the time; a hook is followed every time. The idea comes from a public agents boilerplate (velesnitski/php-agents-boilerplate: `guard.sh`, `format.sh`). The owner said yes on 2026-12-17 (items 1 and 3 of the comparison). Lint errors also reached CI that a formatter would have fixed at edit time.

## Decisions
- **D1. A PreToolUse guard blocks** `.env` access, `rm -rf` outside disposable folders, force-push, pushes to main and Railway deletions, restores and variable changes (`docs/process/guardrails.md` has the table). Python, so it runs on the Mac and in the cloud with no extra install.
- **D2. No approval mechanism.** Unlike the boilerplate's `approve.sh`, nothing unlocks a rule: the owner never runs commands, and any file an agent can create it can also create without asking. A needed blocked step goes to the owner as a card.
- **D3. Fail open on a guard bug, closed on a rule.** A crash, or a hook script missing from an old checkout, lets the call through (a crash with a visible error), so one bad regex never stops the whole fleet; tests pin every rule both ways.
- **D4. A PostToolUse formatter** runs the product's own formatter (prettier, ruff format, swift format) on the edited file. Formatting only; lint fixes stay in `make verify`.
- **D5. Two install paths.** Products carry `.claude/` (bootstrap copies it). Cloud project threads start above the repos and never read a repo's `.claude/settings.json`, so the environment setup script runs `scripts/install_cloud_hooks.sh`, which copies the hooks to `~/.claude/factory-hooks/` and installs them at user level. Until a fresh thread confirms it, cloud coverage is expected, not verified.

- **D6 (2026-12-17, after two fresh-thread checks).** Cloud project threads preload Claude Code before the setup script runs, so user-level Claude hooks never load there. The installer also sets a global git `core.hooksPath` with a `pre-push` hook that enforces the push rules (no main, no force outside `claude/*`); git reads it on every command. The `.env`, `rm` and Railway rules are enforced on the owner's Mac and in Remote Control, and stay prose in cloud threads.

## Consequences
- A mistaken destructive command stops with a reason instead of relying on the model to remember the rule.
- Railway variables can no longer be changed by a thread; the few real changes go through the owner.
- `ventures` keeps committing to main (its CLAUDE.md asks for it): it is the only entry in `DIRECT_PUSH_REPOS`.
- The guard matches commands by pattern, so a deliberate workaround (a path built at run time) gets past it. It is a seatbelt, not a sandbox.
- Cloud threads get the git push rules from the setup script; the rest of the guard covers local and Remote Control sessions only (D6).

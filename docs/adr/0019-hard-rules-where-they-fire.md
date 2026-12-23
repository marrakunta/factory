# ADR 0019: Hard rules are enforced where they actually fire

- Status: Accepted
- Date: 2026-12-20
- Door: two-way

## Context
An audit on 2026-12-20 listed 40 hard rules (never, always, must) in this repo and the four product repos: 13 already checked by a script or hook, 12 that a mechanism can check, 15 that need judgment and stay prose. The owner said yes to all seven proposed steps the same day.

What limits the choice of mechanism: a cloud project thread applies no permission rules, hooks or `env` from a repository's `.claude/settings.json` (Claude Code docs, "Settings in cloud sessions" and "What threads pick up from your repositories"; re-checked in a thread that day: the guard installed in `~/.claude/settings.json` did not fire). Deny rules and Claude hooks work only on the owner's Mac and in Remote Control. In a cloud thread the working mechanisms are git hooks through `core.hooksPath` (ADR 0009 D6), `next_step.py`, GitHub branch rules, the tool permissions of a claude.ai connector, and the auto mode classifier, which reads `CLAUDE.md`. GitHub Actions are off until 2027-01-01.

## Decisions
- **D1. Decisions are never deleted: `next_step.py` checks it.** A PR that removes a decision id (`- **§x.y**` in `specs/`, `- **Dn` in `docs/adr/`) without the same id on an added line, or deletes such a file, goes back to its thread before CI and review.
- **D2. No status-only PRs: `next_step.py` checks it.** A PR whose files are only `REPORT.md` and `projects.yaml` is closed, unless it is the G4 follow-up, which says "Accepted by the owner" in its title or body.
- **D3. UI changes carry screenshots: part of the PR form check.** A lane PR that changes UI source (not tests) names an image or video in its body, or says "no visible change" with the reason.
- **D4. QA tooling is `risk:high` by path.** `qa/**` except `qa/acceptance/`, `qa/pending.txt`, `qa/known-bugs.txt` and `qa/README.md`: these are the tools that judge every other PR. Extends ADR 0010 D1.
- **D5. A git `pre-commit` hook** next to `pre-push`, installed by `install_cloud_hooks.sh`: refuses a commit that adds a `.env` file, adds a line with a live-looking key (Anthropic, GitHub, AWS, Google, Slack, a private key), or, in a public repo (`marrakunta/factory`), is authored with an email that is not a noreply address. No bypass of its own; like every git hook it is skipped by `--no-verify`, git does not run it for cherry-pick, merge, rebase or revert, and it fails open on its own crash.
- **D6. Deny rules for the file tools** in `templates/.claude/settings.json` and this repo's `.claude/settings.json`: `Read` and `Edit` of `.env`, `.env.local`, `.env.*.local`, `.env.development`, `.env.production`, `.env.staging`, `.env.test` at any depth. An explicit list, so `.env.example` stays readable without a negation rule. `guard.py` keeps covering Bash and every other spelling. Fires on the Mac and in Remote Control only.
- **D7. Every product carries `.claude/`** (settings, `guard.py`, `format.py`), copied from `templates/.claude/` in one PR per product, `risk:high` by path. Until then the guard runs on the Mac only inside `factory`.
- **D8. `main` of `factory` gets a GitHub ruleset**: no deletion, no force-push, changes through a pull request. It is the only push rule that `--no-verify` cannot skip. Private product repos need a paid plan for rulesets: the owner decides separately. _Decided 2026-12-23 (owner's card): no paid plan for now. `main` of the private product repos stays covered by the git hooks and `next_step.py` only; do not ask again unless something changes._
- **D9. Destructive Railway tools are turned off in the connector** on claude.ai by the owner (deletions, restores, variable changes, password resets, the Railway agent tools): the same list as `RAILWAY_BLOCKED_OPS` in `guard.py`. This is the one Railway block that holds in cloud threads.
- **D10. Every hard rule keeps one plain sentence in `CLAUDE.md` or its role file**, also when a mechanism checks it: the auto mode classifier and project threads read that text, not the settings.
- **D11. Rules scoped to one role or skill stay prose** (reviewer never pushes, QA does not open implementation folders, scheduled sessions never pass a gate): a deny rule acts in every session and would block the sessions that may do it.

## Options considered
| Option | For | Against |
|---|---|---|
| Put everything in `.claude/settings.json` deny rules and Claude hooks, as the article suggests | One place, exact | Does not load in cloud threads, where most of the work runs |
| Wait for Actions and do it all in CI | Cannot be skipped by the author | Off until January; a CI check fires after the push, a git hook before the commit |
| Git hooks plus `next_step.py` now, CI later (chosen) | Fires in cloud threads today | Git hooks can be skipped with a flag: a seatbelt, not a lock |

## Consequences
- A deleted decision, a status-only PR and a UI PR without screenshots stop at the first `next_step.py` run instead of costing a review round.
- QA-tooling PRs now wait for G3 and get a Fable review.
- A key or `.env` file cannot be committed by mistake in a cloud thread; reading one there is still prose only (fresh clones hold none).
- Not verified yet: the deny rules of D6 in a real session on the Mac (cloud threads cannot run a nested Claude Code), and whether plugin hooks run in cloud threads. If they do, the guard moves into a plugin and D5 becomes its second line.

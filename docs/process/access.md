# Access: who can reach what

Read when a step is blocked, or before planning work that needs GitHub, Railway or the stands. Checked 2026-12-14.

## Coordinator (the project chat)
- **Has:** project memory, project files, starting threads, messages to threads, decision cards, the owner's connectors.
- **Has no repo, shell or `gh`, by design:** the chat stays light and cheap; repo work happens in threads. So the coordinator never reads code or runs `next_step.py` itself: it relays to a thread and reads its reply.
- **Cannot pass a gate to another thread:** a tap on a coordinator card is not attachable as the owner's approval. Gate cards are posted by the thread that merges (`docs/process/gates.md`).

## Threads (lanes, reviews, process work)
- **Repos:** every repo in the project settings (factory, the products being built, `bets`, the Ableton lab; not `ventures` or `design`) is cloned at start, via the Claude GitHub App. A thread pushes only its own `claude/...` branch.
- **`gh`: REST only** (`gh api`). GraphQL and `gh pr`/`gh issue` are refused. Draft/ready, review threads and auto-merge go through `gh api repos/<o>/<r>/pulls/<n>/ccr/...`.
- **Merging a PR works** (`PUT .../merge`). **Pushing main directly is blocked** by auto mode, so every change, status files included, goes through a PR.
- **Blocked GitHub paths:** deleting branches (`git/refs` DELETE → 403), deployments, environments, Actions variables and secrets. Check runs and commit statuses are readable.
- **PRs are opened under the owner's account**, so requesting his review fails (422); assign him instead.
- **Network:** package registries, GitHub and the hosts in the environment allowlist. Each product's dev stand (`*.up.railway.app`) is listed there by exact host; a new stand host must be added in Project settings → Cloud environment → Allowed domains (exact host). Other sites are refused by the proxy.
- **Connectors:** The owner's own (Railway, Gmail, Google Drive and Calendar, Notion, Linear). Railway tools are set to "always ask", so every Railway call waits for the owner's tap: use them only when the work needs it, never for a routine check (use the stand URL or the `stand-smoke` check instead).
- **The owner's computer:** reachable only when he links it to a thread (folder access or a Remote Control session); rules in `docs/process/threads.md`. Device folder tools disappear after a Remote Control session stops; the filesystem tools of the linked device still work.
- **Design feedback:** threads cannot open issues in the design repo; write the note to the project files and ask the orchestrator to pass it on.
- **Threads cannot start threads.** Ask the coordinator (`message_coordinator`, at most 2000 characters: point to a file instead of pasting).

## GitHub Actions (product CI)
- Reaches the internet, including the stands. `stand-smoke` checks each deploy (`docs/process/stand-smoke.md`).
- Has no Railway token and needs none: Railway deploys from GitHub on its own.
- **Off until 2027-01-01.** The private-repo free minutes ran out on 2026-12-15, so every workflow in the product repos and `factory` is disabled until 2027-01-01 (owner's yes, 2026-12-16). Until then the thread that owns a PR runs `make verify` (and `make qa` when the spec needs it) in its own sandbox and posts the result as a PR comment in the form below; `next_step.py` reads it in place of the checks. A new repo starts with Actions disabled too.
- **On 2027-01-01** re-enable each workflow (`gh api -X PUT repos/<owner>/<repo>/actions/workflows/<id>/enable`) and run the full CI on `main` of every product before the next lane starts. Set an Actions spending cap first (the owner, 2026-12-18: no paid minutes before January) and look at the use after a week. In `music-bio` enabling is not enough: its `ci.yml` runs only by hand, so put back the `pull_request:` and `push: branches: [main]` triggers too (its header comment says so). `berlin-drive` has no workflow for `make verify` at all: add one, until then its `verify` keeps coming from a Local CI report.

## Local CI report (ADR 0027 D4)
`next_step.py <pr>` prints this form with the head and the checks the PR needs. Run the checks on a clean checkout of exactly that commit, fill it in and post it as a comment on the PR:

```
Local CI at <full sha of the head>
- verify: passed (`make verify`: 835 unit, 69 e2e)
- qa-guard: passed (`python3 qa/tools/guard.py --base origin/main --labels risk:medium`: 0 problems)
- qa-trace: passed (`python3 qa/tools/trace.py`: no unknown tags)
- qa-acceptance: passed (`make qa`: 181 of 181, 4 only on the re-run)
```
- The first line starts the comment; each check is one line with `passed`, `failed` or `skipped`, then what ran. Notes go below in any words.
- A product without `qa/` needs only `verify`; `factory` needs only `process`.
- `skipped` counts only for `verify` and `qa-acceptance`, and only when the PR changes nothing but documents. The script checks the files itself.
- It counts for that commit only. After a push, also a merge of main, run the checks again. A later report for the same commit corrects an earlier one check by check.
- Before G4, with nobody able to dispatch `qa-mutation-full`: `- qa-mutation-full: passed (<score>)`.
- Where GitHub did run a check, its result wins. A red check whose job GitHub refused to start (billing) is not a result.

# ADR 0017: Token budget, second pass: short-lived standing threads, effort by work, scheduled tasks, research budget, no third-party savers

- Status: Accepted
- Date: 2026-12-18
- Door: two-way
- Supersedes: ADR 0013 D3 (lifetime of standing reviewer and QA threads only: per spec, was per product without an end)

## Context
The owner asked whether services, frameworks or skills can cut token use without losing quality. Checked on 2026-12-18:
- **Third-party savers do not save on Claude Code.** JetBrains (2026-07, rtk, 86 SkillsBench tasks, paired): cost +7.6 % at low effort, unchanged at high effort, quality unchanged, while the tool's own counter reported 96 M tokens saved. Kontext (2026-12; RTK, Caveman, Headroom, SWE-Pruner, Parsec; 22 tickets x 5 runs and 50-ticket long sessions): no tool reliably lowered the cost of coding work, and every reliable change was an increase (up to +14 % on Claude Code). ThePricer (2026-12, small sample): Context Mode +53 %, Caveman +8 %. The common reason: most of the bill is cached re-reads of the conversation, and a tool that rewrites context forces it to be cached again.
- **What the vendor's cost guide says works** (code.claude.com/docs/en/costs): small context, model by task, lower effort for simple work, instructions on demand instead of always loaded, short sessions. "Your first message after a break longer than the cache lifetime misses the cache and reprocesses your full context."
- **In this factory:** standing reviewer threads lived for days and were woken after long pauses; one scheduled check woke the same session twice a day for two days; scheduled tasks had no model set and one prompt did not ask for Sonnet; no rule on effort existed; about half of one day's threads were research on the strongest model with open-ended web search. The factory does not measure tokens: the cost line of `REPORT.md` was empty in three of four products, so the effect of these decisions is an estimate until the plan's usage page is compared week to week.

Sources, opened on 2026-12-18 (the third-party measurements are their authors' numbers, not reproduced here):
- JetBrains: https://blog.jetbrains.com/ai/2026/07/rtk-claude-code-token-savings/
- Kontext: https://kontext.security/blog/token-saving-tools-benchmark
- ThePricer: https://www.thepricer.org/how-much-do-claude-code-token-saving-tools-actually-save/
- Claude Code cost guide: https://code.claude.com/docs/en/costs

## Decisions
The owner chose the package on a decision card (2026-12-18).
- **D1. Standing reviewer and QA threads live for one spec.** They are reused by message within the spec, resolved when it passes G4, and replaced by a new thread after 24 h of quiet. For `factory`: one day of process PRs.
- **D2. Effort by work.** _Superseded by ADR 0025 D2._ `medium` for light, delta and closing reviews, `tweak` reviews and scheduled checks; the default elsewhere; `xhigh`/`max` only on the owner's ask. Spec and `risk:high` reviews and implementation are not lowered.
- **D3. Scheduled tasks run in a new thread each time**, switch themselves to Sonnet _(weeding 2026-12-21: they cannot; `switch_model` acts only on the owner's own words, and a task's model cannot be set either: tasks run on the project's model, see `docs/process/threads.md`)_, keep state in a project memory file and resolve themselves. They read `fleet.md` only when their skill names it (the daily rule sync compares against it).
- **D4. Research threads have a search budget:** standard search first, at most 15 searches and page reads before the first report, the count stated in the report.
- **D5. No third-party token savers** until an independent measurement on Claude Code shows a saving with unchanged task success.

## Options considered
| Option | For | Against |
|---|---|---|
| Install an output compressor or a terse-answer skill | Advertised 60-90 % | Measured: no saving or a higher bill; cloud threads would need it installed per session |
| Keep standing threads per product without an end (ADR 0013 D3) | Reviewer remembers earlier rounds | Every wake after a pause re-reads a growing history; memory of earlier specs is rarely used |
| Lower effort everywhere | Largest cut | Risks the quality of specs, `risk:high` reviews and code; rejected |
| Chosen: D1-D5 | Cuts re-reads and routine spend, strong models stay where they pay off | Effect not measured yet |

## Consequences
- A new spec costs one extra thread start per reviewer kind (about a brief, ~7 KB) and saves the re-read of the previous spec's review history on every later round.
- The Monday weeding checks that no standing thread outlived its spec and that every scheduled task follows D3.
- Revisit when the owner's weekly usage numbers from two weeks can be compared; D2 is dropped if a light review on `medium` misses a P1 that a later round or QA finds.

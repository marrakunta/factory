# Project memory: what goes in, and the Monday cleanup

Read before saving to the project memory, and in the Monday weeding (`skills/weed.md`). ADR 0023. Why: memory fails less from its size than from stale states that a later thread believes without checking (a summary that is wrong is worse than none), and an add-everything store answers worse than a small pruned one.

## What goes in (entry rule)
Save a line only if a later thread would otherwise have to ask the owner again or rediscover it the hard way:
- **The owner's standing rules and choices**, with the date he made them, in the rules note (the index carries a short summary).
- **Non-obvious facts about the environment**: what a tool, connector or the cloud refuses, where something lives, what failed and why.
- **Pointers**: where a doc, artifact, thread or file is, in one line.

Never save:
- **Live state**: a PR open or merged, "waits for an answer", "in progress", the version on a stand, a thread's progress. Read it from GitHub, `REPORT.md` and `scripts/proof.py` when needed.
- What the repo already records (code, specs, ADRs, history), or a copy of what a connector returned: save the pointer.
- Long research: it goes to a doc; memory keeps the pointer and the one decision that came from it.

## Form
- One fact, one line, with a date. A new value **overwrites** its line; never append "update:" lines, never hedge ("may be outdated", "provisional"): a hedged stale line is still believed.
- Each note under 4 KB with `name` and `description` front matter; the index (`MEMORY.md`) holds only the owner's rules summary and pointers, under 3.5 KB.
- Before the first edit of a note (a rewrite, or one changed or deleted line), copy its whole text to `/archive/<note>-<yyyy-mm-dd>.md`.

## Monday cleanup (part of the weeding)
1. With `memory_list` and `memory_read`, read every note under the project's memory folder (not `/archive/`) into a scratch folder, one file per note, same relative path. No memory tools in the session: skip this step and say so in the PR.
2. `python scripts/memory_lint.py <scratch folder> --today <yyyy-mm-dd>` prints one `MEM` line per problem: `TOO-BIG`, `NO-FRONT-MATTER`, `NOT-A-POINTER` (an index line without a note path), `STATE` (live-state words), `HEDGE`, `EXPIRED` (an "until <date>" that has passed), `UNLISTED` (a note the index does not point to).
3. For each line: check the claim against its source (GitHub, `REPORT.md`, `proof.py`, the thread), then overwrite the line with the current fact, move it to the archive, or delete it. Never retell a note; change only the lines named. Other threads write while you work, so the dump is only a snapshot: copy the note to the archive (Form above), re-read it just before the edit, and change the flagged line with `memory_str_replace` and that read's `if_version`. On a version conflict re-read and re-check the line; never retry blindly or write the whole note.
4. The owner's standing rules are never dropped: a rule leaves the rules note only when he changes or ends it, and the line then says so with the date. An expired temporary rule ("until 2026-12-28") is rewritten as ended, not silently removed. The weeding PR body lists every line changed or removed in the index's "Always" section and in the rules note, old text and new text, so the owner and the reviewer see each rule change.
5. Run the lint again until it prints nothing but `STATE` lines you checked and kept on purpose (rare: say why in the weeding PR). Put the counts (notes, bytes before and after, lines changed) in the weeding PR body.

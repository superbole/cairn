# Brief: move `MISTAKES.md` and `CREDENTIALS.md` to `~/.claude/logs/` (B164)

Opus · high · HITL/Auto. Runs unattended up to the PR; **stops once**, at the end, because the
settings change on each machine is his to make (an agent may not widen its own permissions).

**Prior decisions:** D67 and D68 (the write guard and when it asks or denies), D81 (`log_mistake.py`
reads categories from the file itself), D16 (nothing private in the shipped payload).

## Why

Found 2026-11-28 in workspace (its `BACKLOG.md` B199, issue `#194` there): with
`permissions.blockWritesOutsideWorkingDirectories` on (NB5 since 2026-11-27, NB1 from 2026-12-01),
no workspace session can write `~/.claude/MISTAKES.md`. Edit is refused, and Bash writes outside are
blocked too (workspace B196's `outsideWritesBlocked` counter). So the cross-project mistakes log
silently stops growing, and Friday's `/end-week` retro has nothing to read. `log_mistake.py` (B139)
fixed the format cost, not this.

**His call, 2026-11-28: a `~/.claude/logs/` folder.** Rejected: a file-scoped allow rule for the
one file (not clear it lifts the block for Bash as well as Edit, and every new log needs its own
rule). Never add `~/.claude` itself as a working directory: it holds `settings.json`, so the grant
would let an agent widen its own permissions.

## Do

- Move `MISTAKES.md` and `CREDENTIALS.md` (names and locations only, never values) to
  `~/.claude/logs/`. Respect `CLAUDE_CONFIG_DIR` the way the current code does.
- Keep the old path working for one release: a pointer file, or a fallback read. Decide which and
  say why (a symlink on Windows needs rights he may not have).
- Update every place that names the old path: `rules/CLAUDE.md`, the wrap skill (step 6a), every hook
  and tool (`log_mistake.py`, whatever creates the two files at session start), tests, docs. Grep
  for both file names; a negative grep needs a control.
- Migration: on first run, move the existing files if the new ones are absent; never overwrite.
- Then log the entry that could not be written on 2026-11-28 (the text is in workspace B199).

## Checkpoint

PR opened, tests passing. Report the one settings line he adds on each machine (NB5, NB1, and
DeepThought): `~/.claude/logs` in `additionalDirectories` of the user-level `~/.claude/settings.json`
(the project-level list does not reach scheduled sessions; see memory). He makes that edit.

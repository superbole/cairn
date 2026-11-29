# Brief: the shell-write guard denies on unattended runs (B163)

Opus · high · HITL/Plan. **Stops at the plan** for his approval of the detection rule, then builds,
tests and pushes.

**Prior decisions:** D67 (when the guard asks, and what counts as inside), D68 (this item's
answer), D38 (an `UNKNOWN` is honest, not a failure), D4 (a rule alone has failed before, so say what
checks each part).

## What he decided (D68, 2026-11-29)

`plugins/cairn/hooks/shell_write_guard.py` (v1.74.0, B138) answers `ask` when an outside path sits in
a write position, and only when `blockWritesOutsideWorkingDirectories: true` is set. With nobody
there, an `ask` waits forever. The run stalls and gives no reason, and a stalled run holds its
scheduled task (W11: one stuck run blocked `claude-inbox-check` for 20h).

So: **`deny` with a reason when the run is unattended, `ask` when he is there.** A run that cannot be
classified keeps `ask`, so a detection miss is never worse than today. Attended behaviour does not
change.

Why it matters now: SBOLE-NB5 has the write block on in `~/.claude/settings.json` and runs the AFK
firings (`cairn-afk-fri`, `cairn-afk-firing`, `cairn-afk-sun`) and the Monday tasks
(`monday-review`, `cairn-pr-review-monday-fallback`). NB1 takes the same block from 2026-12-01.

## The open part: how the hook knows nobody is there

Nothing in the plugin detects this today (searched 2026-11-29: no `is_unattended`/`is_scheduled`
helper). The plan must pick a signal and say how it was checked. Measure it on real payloads.
Don't assume. Candidates to measure, not decisions:

- Fields in the `PreToolUse` payload (`permission_mode`, any session source or entrypoint field).
  Capture a payload from a scheduled run and from an attended one and diff them.
- Something the scheduled tasks themselves can set (an env var in the task, or a marker the AFK
  prompt writes). It only works if every unattended path sets it, and the plan must list those paths.
- The `afk/` branch prefix the AFK firings work on. It is cheap, but it misses scheduled tasks that
  run on `main`, such as `claude-inbox-check` and the Monday tasks.
- Cursor's `beforeShellExecution`: the guard is wired there too. Say what the deny looks like there,
  or that Cursor keeps `ask` (an `AFK` item never runs in Cursor, per the rules).

Also check whether `auto` permission mode answers a hook's `ask` on its own. It was not measured on
2026-11-29. If it does, say what that changes.

## Done looks like

- The deny message names the target and says to report the write rather than work around the block.
- The tests in `test_shell_write_guard.py` cover attended→ask, unattended→deny and unknown→ask. The
  full suite passes, apart from the known `test_issue_host.py` (B162).
- Real evidence from one scheduled run on NB5: a deliberate outside write is denied, and the run
  finishes. Without it, file a dated watch for the first run after the install.
- Update the guard's own docstring (its FAILURE POSTURE paragraph) and the D67/D68 wording if the
  plan changes what they say. Bump the version, run `build_cursor.py`, write the CHANGELOG entry and
  push (this item is HITL, so it pushes).

# Brief: each machine's usage reaches the Friday review as a small summary in git (B54)

Opus · high · HITL/Plan. **Stops at the plan** for his approval of the summary's fields and of
where the script lives, then builds, tests, runs it once on this machine, and opens a PR.

**Prior decisions:** D85 (summary only, never raw transcripts), D86 (the summary folder may be
pushed by an unattended run), D16 (private names never enter the shipped payload), D68 (how a hook
tells a scheduled run from an attended one, if the script needs to know).

## Why, and the deadline

Workspace's Friday `/end-week` (on SBOLE-NB5) cannot measure NB1's half of the week. On 2026-11-27
its review said "Could not measure: NB1's half of the week, and so the combined work-account total",
and he asked: *"We must build something so that it can sync through Git and that NB5 can measure
everything."* (workspace `BACKLOG.md` B198, which this item now carries.) NB1 and NB5 cannot reach
each other directly; both reach the work git host, so git is the channel.

**Done when:** Fri 2026-12-04's `/end-week` on NB5 shows NB1 and NB5 totals side by side from
files in git. NB1 is worked on Tue and Thu. Its transcripts stay on disk 90 days
(`cleanupPeriodDays`), so a run on NB1 on Thursday evening still covers Tuesday.

## What he decided (2026-11-29)

- **Summary only** (D85). No raw transcripts anywhere: they carry mail bodies, meeting excerpts,
  tool output and profile terms (B54's own 2026-09-07 measurement: 35 files, 88.5 MB, profile terms
  in 19). "Start with just a summary and see how that goes."
- **The unattended push of that one folder is allowed** (D86), because it carries only the summary.
  The AFK "commit locally and stop before the push" rule stays for everything else. The commit
  takes that folder only, by explicit pathspec.
- **Where the script lives: recommended cairn**, next to `plugins/cairn/tools/timesheet.py` and
  `timesheet_sync.py`, which already read the local transcripts. He asked whether that is where the
  timesheet calculator sits (it is). Confirm at the plan; the alternative is workspace `scripts/`.
  If it ships in cairn, the output location is per-machine config (a work machine writes into the
  work `workspace`, DeepThought into its own), and no employer data ships in the plugin (D16).

## The summary (proposed in B198; the plan settles it)

Per SAST day and per session: tokens by model (input, cache creation, cache read, output, deduped by
`message.id`), call count, first-call context size, approval prompts and refusals by kind (workspace
B196's counters, `scripts/count-permission-prompts.py` there), first and last typed message of the
day (the timesheet's start and end, B82). Written to `docs/usage/<machine>/<YYYY-MM-DD>.json` in the
workspace repo. **No message text, no paths beyond a repo name, no tool output.**

Run it from a task that already fires on each machine, so nobody has to remember it. NB5's
`/end-week` then reads every machine's files after its `/start-day` pull.

## Replaces

`timesheet_sync.py`'s copy-the-transcripts transport (B54 option 1, "what it should have done from
the start"). Say in the plan whether `timesheet_sync.py` is retired or rewritten onto the summary.
B53 (the end-of-week driver) and B52 (Cursor) stay separate.

## Checkpoints

1. The plan: fields, location, which task runs it on each machine. **Stop for his approval.**
2. After building: tests pass, one real run here, the output read back for any text that should not
   be there (case-sensitive grep for profile terms; a negative grep needs a control).
3. PR opened. Setting it up on NB1 is his step on Tuesday; name it in the report.

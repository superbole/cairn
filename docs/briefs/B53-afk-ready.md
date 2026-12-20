**Not AFK-ready: B53 needs the reviewer's decision (Q1 to Q3 below), and its own gates (B52, B54) still hold. The finding: since D85 the weekly driver the entry asks for already exists outside this repo (the workspace Friday review), so what is left for cairn is one input to it, not a driver. Recommended: narrow B53 to that input and fold it into B54's plan (Q1 A).**

# B53 — there is no end-of-week driver, so the timesheet is still something to remember: groom brief

Backlog: `BACKLOG.md` B53 (issue #51), `Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-05`.
Written by the scheduled firing on 2026-12-20 against `origin/main` at `4525d61`. Every file:line
below was read at that commit. No other repo was opened: what this brief says about the workspace
Friday review is taken from cairn's own records (the B54 brief, D85, D86, `NEXT.md` Queue item 1).

**Prior decisions:** D85 (a machine sends a small derived summary, never raw
transcripts), D86 (an unattended run may push that summary folder), D16 (no employer data in the
shipped payload), the B54 brief (`briefs/usage-summary-via-git.md`, queued as `NEXT.md` item 1), the
B52 groom brief (`docs/briefs/B52-afk-ready.md`, Cursor hours), and `docs/backlog-triage.md:41`,
which parks B53 under P4 ("no current user, or waits on something else").

## The ask, as filed

A driver that runs `timesheet.py` across every contributing machine, merges the results, and leaves
the week's timesheet where it will be found on Monday. **Must not ship before B52 and B54.** HITL/Plan
because it produces a billed number: what counts as a week, how parallel sessions are billed, and
where the result lands are the reviewer's calls. Daily half is B38.

## What changed since the entry was filed

| Then (2026-09-05) | Now | Evidence |
|---|---|---|
| No weekly driver anywhere | A Friday review already runs weekly, as a scheduled task, in the work hub repo, and is the place the week is reviewed | B54 brief `:12-20` ("Workspace's Friday `/end-week` ... cannot measure [the second laptop's] half of the week"); `NEXT.md` Queue item 1 names its date |
| Cross-machine transport: `timesheet_sync.py` copying whole transcripts to a synced cloud folder | Decided: a small derived summary per machine and day, committed to the work hub repo (D85), pushed unattended (D86) | `docs/decisions.md:93-94`; B54 brief `:22-34` |
| `timesheet.py` merges machines by reading other machines' raw `projects` directories (`--projects`, deduped by session id) | Still true, and still the only merge it has | `plugins/cairn/tools/timesheet.py:69-79`, `:501-503`, `:537-538`; `collect()` `:243-259` |
| B52: Cursor hours invisible | Still true; stage 1 (the warning line) is groomed but not landed: `timesheet.py:73-74` and `:472` still say Cursor writes no transcript | B52 brief, stage 1 |

So the entry's "driver" exists, and its "merge" is being designed as B54. What no record yet
decides is whether the D85 summary carries **hours** in the shape `timesheet.py` computes them, or
only token and prompt counts. That is the part that is B53's.

## Two facts the plan has to respect

1. **A per-day total cannot be merged honestly across machines.** `timesheet.py` prints the overlap
   in every mode (`:44-45`) because parallel sessions are what "two clients billed for one hour"
   looks like. Overlap and `--attribution exclusive` are both computed from **intervals and the
   times of the user's messages** (`attribute()` `:338`, `_segments()` `:309`, `_nearest_user()`
   `:332`, fed by `read_session()`'s `users` list `:198`). Two machines' per-day totals summed give
   the `parallel` figure and nothing else; the cross-machine overlap (one person typing on two
   laptops in the same hour) is lost. To keep it, each machine has to send its intervals (start,
   end, attended, project) and its user-message times, which carry no text.
2. **`--csv` is not a safe summary source.** `emit_csv()` writes `s["title"]` (`:488`), and
   `read_session()` sets the title to the custom title **or the first prompt's text** (`:199`). A
   summary built from `--csv` would carry the first typed message of every untitled session, which
   is exactly the message text D85 rules out.

## Questions for the reviewer

### Q1. What is left of B53?

- **A. Narrow B53 to "the hours input to the D85 summary", and plan it inside B54.** B54's plan
  already fixes the summary's fields and which task writes it on each machine; B53 adds the hours
  fields (Q2) and a reader in `timesheet.py` that merges several machines' summaries (stage 1
  below). The Friday review stays where it is and reads the merged result. B53 closes when that
  lands; no separate driver is built.
- **B. Close B53 as covered:** the Friday review is the driver, and B54's first-and-last-message
  fields are enough of a timesheet for now. Cheapest; loses the attended/unattended split and the
  overlap figure that `timesheet.py` exists to print.
- **C. Keep B53 as a cairn-level driver for any user** (a `/cairn:week` skill, say), separate from
  the workspace review. The aim line ("a stranger installs ... and orients") does not call for it,
  and B38's brief already parks the daily half's driver on open questions.

Recommendation: **A**. It is one design (B54's) instead of two, and the hours fields are the only
part of B53 the summary does not already cover. Whether it is planned in B54's session or right
after is the reviewer's call; B54 is queued item 1 and is HITL/Plan, so the question can be put
there.

### Q2. Which hours fields does each machine send?

- **A. Per-day, per-project totals** (attended and unattended minutes, `parallel` attribution).
  Smallest. Sums across machines; loses cross-machine overlap and `exclusive` (fact 1).
- **B. Intervals:** for each session, `[start, end, attended]` stretches, the project name, the
  session id, and the times (no text) of the user's messages. Lets the reader rebuild
  overlap and both attributions across machines exactly as `timesheet.py` does for one.
- **C. Both:** totals for a quick read, intervals for the merge.

Recommendation: **B**. It is still text-free (timestamps, a repo name, a session id), so it stays
inside D85; it is the only option under which the merged week prints the same overlap figure a
single machine does. Size is not measured here; the stage 1 slice coalesces touching intervals to
keep it small. Titles are never sent (fact 2).

### Q3. The billing calls the entry reserves

These are not technical, and this brief does not pick them:

1. **What is a week:** `timesheet.py` uses Mon-Sun local (`week_bounds()` `:393`). The review runs
   on Friday, so a Fri-to-Thu week, or Mon-Fri plus a weekend carry-over, may be what is billed.
2. **Which attribution is billed:** the tool reports both and "never picks" (`:34-36`); the weekly
   result either prints both or names one.
3. **Where the result lands:** a file in the work hub repo beside the summaries, the Friday review's
   own report, or both. Billing codes are B55 and stay out of the shipped payload (D16).

## Stage 1 slice (AFK once Q1 = A and Q2 = B, after B54's plan fixes where summaries live)

Fields line to paste under B53 once narrowed:

`` `Sonnet` · effort `medium` · `AFK/Auto` ``

Files: `plugins/cairn/tools/timesheet.py`, `plugins/cairn/tools/test_timesheet.py`. A payload change,
so it gets the routine version bump at the attended pass. No change to `timesheet_sync.py` (B54
decides its fate).

1. `--export-intervals`: print one JSON object for the window: `{"version": 1, "since", "until",
   "sessions": [{"id": <full session id>, "project": <folder name>, "intervals": [[start, end,
   attended]], "users": [times]}]}`, ISO local times with offset. The FULL id (a UUID, no text),
   because `collect()` dedupes on `path.stem` (`:253`), and an 8-character id could never match a
   local transcript. **Never** `title`, prompt text, `cwd`, or any path. Reuses `collect()` and
   `intervals()` unchanged, then **coalesces** each session's touching intervals before writing.
   `intervals()` emits one stretch per gap, and an agent run is thousands of sub-second gaps, so an
   uncoalesced export of a long session runs to thousands of rows. Merge two touching intervals (one
   ends where the next starts) only when ALL of these hold, because each boundary that fails one of
   them can change the report:
   - the same `attended` flag;
   - both start on the same local date: `attribute()` books a segment to the day it STARTS in, so
     merging across midnight moves the after-midnight part to the previous day;
   - the shared boundary is not one of that session's user-message times: `exclusive` attribution
     picks a winner per segment from the nearest user message before the segment starts
     (`_nearest_user()` `:332`), so removing that edge can hand a stretch to the wrong project.
   With those three rules the union, the overlap and both attributions are unchanged; test 2's round
   trip and test 8 pin it.
2. `--from-export PATH` (repeatable): load exported files as sessions, deduped by id across files and
   against the local transcripts, then run `attribute()` and the normal report unchanged. Each
   loaded session is rebuilt into the dict `read_session()` returns (`:196-199`): `key` from
   `project_key()`, `short` from the id, `users` and `intervals` from the file, and a fixed title
   such as `(exported)` so `--sessions` still prints. Check `report()` for any other field it reads
   before relying on this list. A file with
   the wrong `version` is skipped with a `  ! ` line on stderr, the same channel as `source_notes()`
   (`:292`), never a crash. Each file's newest interval end is printed as its age, the same rule as
   a synced `--projects` root (`:81-86`): a stale export never looks current by omission.
3. Leave `--projects` as is; the docstring's TWO MACHINES section gains one paragraph naming the
   export as the D85 route.

Tests, in `test_timesheet.py`, fixtures only (`CLAUDE_CONFIG_DIR` pointed at a temp dir before
import, as it already does; never the real `~/.claude`):

1. An export of a fixture transcript whose first prompt is a distinctive string, and that has no
   custom title, does not contain that string, and contains no `cwd` and no path separator.
2. Round trip: the report from `--from-export` of one machine's export equals the report from its
   transcripts.
3. Two machines' exports with overlapping intervals: the merged report's overlap is non-zero and
   equals the overlap from the two transcript sets read together with `--projects`.
4. `--attribution exclusive` across two exports gives the overlapping stretch to the project with the
   most recent user message, same as from transcripts.
5. The same session id in an export and in the local transcripts is counted once.
6. A `version: 2` file and a non-JSON file are each skipped with one stderr line; exit code 0.
7. An export whose newest interval is ten days old prints its age on stderr.
8. Coalescing: a fixture run of 200 sub-second agent gaps exports as one interval; a run that
   crosses midnight exports as two, split at the first interval of the new day; and with two
   overlapping sessions, each with user messages inside the overlap, the `--attribution exclusive`
   report from the export equals the one from the transcripts.

Done: those tests pass, `python plugins/cairn/tools/run_tests.py --timeout=300` passes with no leak
reported. Wiring the export into each machine's summary task, and the Friday review's read of it, are
B54's and the work hub's, not this slice's.

## Out of scope

- B52 (Cursor hours): still a gate on any billed number from a Cursor-heavy machine.
- B54's own fields (tokens, prompts, refusals) and where its script lives.
- B55 (billing codes).
- Any change to the work hub's Friday review: another repo.

## Side note for the attended pass

`docs/backlog-triage.md:41` parks B53 under P4. If Q1 = A, move it beside B54 in that file and in
`BACKLOG.md`'s B54 entry ("hours fields: B53, brief `docs/briefs/B53-afk-ready.md`"). If Q1 = B,
close it with the reason "the Friday review is the driver (D85, D86)".

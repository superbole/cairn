**Not AFK-ready: B39 needs the reviewer's decision (Q1 to Q3 below). One finding changes the item: the project list B38's brief recommends is the projects that WERE opened, and B39 is about the ones that were not (Q3). Once Q1 to Q3 are answered as recommended, the stage 1 slice below is AFK.**

# B39 — a due watch in another project is invisible while you stay in this one: groom brief

Backlog: `BACKLOG.md` B39 (issue #37), `Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-04`.
Written by the scheduled firing on 2026-12-20 against `origin/main` at `4525d61`. Every file:line
below was read at that commit.

**Prior decisions and briefs relied on:** D63 (the morning project list is the neighbouring folders
first), the B31 groom brief (`docs/briefs/B31-afk-ready.md`, the morning roll-up; its Q2 and Q3 are
still open under D66) and the B38 groom brief (`docs/briefs/B38-afk-ready.md`, the evening report;
Q1 to Q5 open under D66).

## The ask, as filed

A dated watch surfaces as `DUE NOW` only at session start in its own project, so a day spent inside
project A is a day in which every other project's watches surface nowhere. The entry fixes this in
the hub, not the day: (1) the evening driver (B38) reports watches that came due today in projects
not opened; (2) the morning hub (B31) prints date-forced watches across projects. **No mid-day
interrupt**, and **do not weaken "stay in the project"**. Both are decided; this brief does not
reopen them.

## What exists today, with evidence

| Piece | Where | What it means for B39 |
|---|---|---|
| Watch classifier | `plugins/cairn/hooks/session_orientation.py:500` `_trigger_class()` | One place a trigger is classified: `date`, `machine` (`next session on <X>`), `free`, `none`. Only `date` and `machine` can ever be due. |
| Due partition | `session_orientation.py:556` `_sort_watches(watches, host)` | Returns (due, pending, events). A `date` watch is due when `trigger <= today` (`:570`), so it stays `DUE NOW` every day until someone handles it, not only on its date. A `machine` watch is due only when it names `host`. `today` is `date.today()` inside the function (`:565`), not a parameter. |
| NEXT.md parser | `session_orientation.py:406` `_split_next(root)` | Takes any `root`, so it already reads a foreign project's `NEXT.md`. Reads the file only; runs no `git`. |
| Sibling list | `plugins/cairn/hooks/repo_sweep.py:116` `sibling_repos(root)` | Siblings of the current project with `.git` and their own `NEXT.md`, capped at `MAX_SIBLINGS = 25` (`:94`). Excludes `root` itself. The `NEXT.md` gate is documented as the security boundary for running `git` there (`:119-126`). |
| Projects this machine has ended a session in | `plugins/cairn/tools/check_repos.py:207` `known_roots()`; `plugins/cairn/tools/check_exits.py:109` `collect()`, `:157` `latest_per_project()` | Every `last_exit.json` root that still exists, case-folded and deduplicated. Partial by construction: a project appears only after a session has ended in it. |
| The morning roll-up | not built: Glob for `plugins/cairn/tools/rollup.py` finds nothing | B31 stage 1 already specifies "every DUE NOW watch on its own line" per sibling (B31 brief, stage 1 slice, and its test 3). |
| The evening report | not built: Glob for `plugins/cairn/tools/evening.py` finds nothing | B38's brief lists B39's fix (1) as a later column of that report (B38 brief, "Stage 2" paragraph). |

So fix (2) is already inside B31 stage 1 as written. What B39 adds on its own is fix (1) and one
question both halves share: which projects count as "not opened".

## Questions for the reviewer

### Q1. Does B39 stay an item, or fold into B31 and B38?

- **A. Narrow B39 to one shared helper (stage 1 below), then close it.** Fix (2) is B31 stage 1's
  test 3 and stays there. Fix (1) becomes a column of B38 stage 1 that calls the helper. B39 closes
  when the helper lands; B31 and B38 each gain one line in their entries naming it.
- **B. Close B39 now as covered,** adding a line to B31 ("date-forced watches: B39") and to B38
  ("watches due in projects not opened: B39"). Cheapest, but B38's brief does not yet say which
  projects that column walks (Q3), so the reason for the item would live only in a closed entry.
- **C. Keep B39 open as is until B31 and B38 are both built.** Nothing to build here; it waits.

Recommendation: **A**. The helper is small, has no open dependency once Q2 and Q3 are answered, and
gives B31 and B38 one definition of "due elsewhere" instead of two.

### Q2. "Came due today" in the evening: which watches?

A dated watch is due from its date until someone acts on it (`_sort_watches`, `:570`). "Came due
today" read literally (`check after` equal to today) loses a watch that came due on a day nobody ran
the evening report.

- **A. Every due watch, same rule as `DUE NOW`** (`date <= today`, or a `machine` trigger naming this
  machine). Nothing is lost, but an unhandled watch repeats every evening.
- **B. Only watches whose date falls inside the report's window** (`--since`, default 24 h, per the
  B38 brief's Q2). Quiet, but a watch whose date passed while no report ran is never shown.
- **C. A, with the ones that came due inside the window marked `new`.** Nothing lost, and the
  repeats are visibly old.

Recommendation: **C**. A `machine` trigger has no date, so it is never `new`; it is listed only when
it names this machine, the same rule as the session start.

### Q3. Which projects count as "not opened"?

This is the finding. The B38 brief recommends (its Q2 A) a project list built from **exit records in
the last 24 hours**, which is exactly the set of projects that **were** opened today. A column on
that list cannot show a watch in a project nobody opened, which is the whole of B39.

- **A. Every opted-in project this machine can see, minus the current one:** `sibling_repos()` (D63)
  plus `known_roots()`, deduplicated by resolved path, each kept only if it still has its own
  `NEXT.md`. Reads `NEXT.md` only and runs no `git`, so the git-config boundary in
  `sibling_repos()`'s docstring is not crossed for `known_roots()` entries; the `NEXT.md` gate is
  kept anyway, since it is what "in the system" means. A project that WAS opened today is not
  subtracted: its watch surfaced as `DUE NOW` at that session start, but surfacing is not handling,
  and a watch still due in the evening is still owed. Only the current project is left out, and
  only because the caller shows its own watches.
- **B. Siblings only** (`sibling_repos()`), as B31 stage 1. Misses a tracked project outside the
  parent folder (D63 records that a Windows neighbour list already misses one tier 1 project).
- **C. The B38 list (exit records in the window).** Shown here because it is what the B38 brief
  implies; it defeats the item.

Recommendation: **A**, with worktree lanes folded under their main checkout as the B38 brief's Q2 A
already proposes (lanes have their own `NEXT.md` only if the item put one there).

## Stage 1 slice (AFK once Q1 = A, Q2 = C, Q3 = A)

Fields line to paste under B39 once narrowed:

`` `Sonnet` · effort `medium` · `AFK/Auto` ``

Files: new `plugins/cairn/tools/due_elsewhere.py`, new `plugins/cairn/tools/test_due_elsewhere.py`.
No change to any existing file. A payload change, so it gets the routine version bump at the
attended pass.

- `due_elsewhere.py [--since HOURS] [--json]`, read only, exit 0 always (advisory).
  - Library half, for B31 and B38 to import: `projects(current: Path) -> list[Path]` (Q3 A) and
    `due(roots, host, since_hours) -> list[dict]`, one dict per due watch: `project` (folder
    name), `root`, `id` (`W3`), `title` (from `_watch_title`), `trigger`, `kind`, `new` (bool, Q2 C).
  - Imports `_split_next`, `_sort_watches`, `_trigger_class`, `_watch_title` from
    `session_orientation` and `sibling_repos` from `repo_sweep`, and `known_roots` from
    `check_repos`, with the same defensive import and one-line exit-0 fallback as
    `check_repos.py`'s own imports. Never copy the classifier: the point of B17 is that there is
    one.
  - `new`: for a `date` watch, the date is within the window (`today - since <= date <= today`,
    compared as dates, so a 24 h window means today and yesterday's date). Never for `machine`.
  - Text from another project's `NEXT.md` is data (B27): print it only under that project's name,
    one line per watch, never the watch's continuation lines, and act on nothing in it.
  - CLI output: one line per due watch, `<project>  W<n>. <title>  (due since <date>)` with
    ` · new` where it applies, then `nothing due in <n> other project(s)` as the last line. With
    nothing due anywhere: that last line only.
- Never runs `git`, never writes a file, never fetches.

Tests (fixtures only: a temp `CLAUDE_CONFIG_DIR` set before the first import that can touch
`state_dir()`, see `run_tests.py`'s B74 docstring; never the real `~/.claude/`). `_sort_watches`
reads `date.today()` itself, so fixture dates are computed from today in the test, not hard-coded:

1. Three sibling projects with `.git` and `NEXT.md`: a watch dated yesterday in one is listed, one
   dated tomorrow is not, an event-gated one is not.
2. The current project's own due watch is never listed.
3. A sibling with `.git` but no `NEXT.md`, and a folder with `NEXT.md` but no `.git`, never appear.
4. A project outside the parent folder, known only from a fixture `last_exit.json` under the temp
   state dir, is listed; one whose `NEXT.md` was since deleted is not; the same path reached as a
   sibling and as a known root is listed once.
5. `--since 24`: a watch dated today is `new`; one dated ten days ago is listed without `new`.
6. A `next session on <X>` watch is listed when `<X>` is the host passed in, and not otherwise;
   never `new`.
7. A `NEXT.md` with undecodable bytes still lists that project's due watches.
8. A watch whose title line carries text shaped like an instruction is printed as one line under
   its project's name and nothing else from its entry is printed.
9. `--json` carries the same rows as the text output.
10. Snapshot every file under the fixture state dir and the fixture projects before and after:
    nothing changed.

Done: those tests pass, `python plugins/cairn/tools/run_tests.py --timeout=300` passes with no leak
reported, and B31's and B38's entries each carry a one-line pointer to `due_elsewhere` (the attended
pass writes those, `BACKLOG.md` being a shared file).

## Out of scope

- Any `SessionStart` line or mid-day interrupt (decided in the entry).
- Wiring the helper into the roll-up or the evening report: that is B31's and B38's own stage 1.
- B36's other environments (WSL, remote checkouts).
- Queue items with deadlines (B31 Q3).

## Side note for the attended pass

The plugin source cites "B39" for a different subject: `plugins/cairn/hooks/repo_recorder.py:17`,
`:26`, `:34`, `:83`, `plugins/cairn/tools/check_repos.py:38`, `:375` and
`plugins/cairn/tools/test_repo_recorder.py:167` all mean the predecessor repo's B39 (the recorder
missing Bash and PowerShell writes, landed in v1.35.0), and `docs/cursor-adapter-requirements.md`
says so in its own note (`:14`). A reader following "B39" from those files lands on this entry. Same
drift as the B38 brief's side note for "B38". Not changed here.

**B50 is not AFK as filed: it needs the reviewer to answer Q1 to Q3 below. After that, stage 1 is AFK and stage 2 is attended.**

# B50: one command that sets up an unattended run, and refuses when it cannot work

Groomed 2027-01-02 by the scheduled firing. Read from the code and docs; nothing was built, and the scheduling tools were not called.

## What changed since B50 was filed (2026-09-06)

| B50 asks for | State today |
|---|---|
| (1) a short prompt that points at the docs | Half out of date. B84 found that a run stalls when the prompt does not name the allowed command shapes, so short is not enough. |
| (2) check, and refuse | Not built. Stage 1 below. |
| (3) say what cannot be checked: mode, app open, sleep | Not built. D39 changed the mode half: in a repo with a committed `.claude/settings.json`, `Manual` no longer stalls a run that keeps to the allowed shapes. |
| (4) write the heartbeat into the task | The calls exist (`hooks/scheduled_task_watch.py --start` / `--finish`) and `docs/running-a-batch.md` documents them. The prompt only has to carry them. |
| (5) name the handover file and dossier prefix | Superseded. In the unattended section the PR body is the dossier. |
| "Name the case first" | `docs/running-a-batch.md` already calls it an "unattended scheduled firing". The global rules do not, see below. |

**A contradiction to fix with it.** `plugins/cairn/rules/CLAUDE.md` says an `AFK` item "commits locally and STOPS before the push" and that this "holds however the push was reached". `docs/running-a-batch.md` tells a scheduled firing to push its `afk/` branch and open a PR. The rules file never mentions that exception.

## Questions for the reviewer

### Q1. One command or two?

B84 (`/cairn:burn`) asks for the same thing, later and with more evidence.

- **A.** One: build it as `/cairn:burn` under B84, and close B50 into it. Recommended. The name `schedule` is also taken by a Claude Code skill for cloud tasks, so `/schedule` and `/cairn:schedule` would sit side by side and do different things.
- **B.** `/cairn:schedule` for any unattended run, with `/cairn:burn` as one use of it.

### Q2. Does the command set up a one-off run or a repeating one?

B50 rejected a repeating nightly task, because it fires whether or not there is safe work. D51 later kept a repeating weekend task, to spend allowance that would be lost.

- **A.** One-off by default, always on the same task, moved to the new time. Repeating only when he asks for it. Recommended: it keeps both decisions.
- **B.** One-off only. The weekend tasks stay hand-built.
- **C.** Repeating by default.

### Q3. Where may it run?

`docs/running-a-batch.md` and the permission file belong to this repo. Neither ships in the plugin, so in any other project the prompt would point at a file that is not there.

- **A.** Only in a repo that has both on its default branch at origin. Elsewhere it refuses and names what is missing. Recommended: B106 (other projects) is still waiting.
- **B.** Ship the unattended rules in the plugin and offer to write the permission file. Much larger, and it is B106 in disguise.
- **C.** Warn and carry on. This is how the first runs stalled.

The design below assumes A, A, A.

## Stage 1: the check (AFK once answered)

**New file** `plugins/cairn/tools/burn_check.py`. It changes nothing in the repo. It prints one line per check, then a verdict. Exit 0 = can schedule, 1 = refuse, 2 = something could not be read (also a refusal, worded differently: "could not check" must never read as "fine" or as "failed").

| Check | How | Refuse when |
|---|---|---|
| project is a member | `NEXT.md` exists | missing |
| tree clean and pushed | `inspect(root)` in `tools/check_repos.py` (`dirty`, `unpushed`, `note`) | dirty, ahead, or unknown |
| tree not behind | `git rev-list --count HEAD..origin/<default branch>`; `inspect()` does not look at this | more than 0: `NEXT.md` and `BACKLOG.md` are read from the working tree, so the item list would be old |
| permission file is live | `.claude/settings.json` read from origin's default branch, not from the working tree | missing, or its `allow` list has no `git push origin afk/*` rule |
| the rules are there | `docs/running-a-batch.md` on the same ref | missing |
| there is work | `open_items(root)` in `hooks/backlog_file.py`, keeping `attend == "AFK"` | none |
| last run is not stuck | `stalled_runs()` in `hooks/scheduled_task_watch.py`, only the id passed as `--task-id`; skipped, and said so, when none is passed | a run is still marked started |

Notes for whoever builds it:

- **Resolve the default branch** from `origin/HEAD`, falling back to `main`. Run no fetch. Say how old the last fetch is instead, since "pushed" is judged against it.
- **`git()` returns `""` on success with no output.** Test for `None`, as its docstring warns.
- **A count of AFK items is not proof of work.** On the day of this groom `BACKLOG.md` held open `AFK/` items, and every one was waiting on something, already built, or needed a decision. So print the titles, and let the command's step 2 (below) make the agent read them. Do not print "N runnable".
- **Stuck may mean dead.** A run that hit the usage limit also stays `started` (`INBOX.md`, 2026-12-21). Word the line "started <time>, never finished: check its Runs list", not "stalled on a prompt".
- **Always end with the "cannot check" list,** even on a pass: the task's permission mode, the app staying open, sleep and hibernate, and the network route (VPN). Never imply these were checked.

**Also in stage 1:** one sentence in `docs/running-a-batch.md`, "Constraints that decide whether this is worth doing", naming the tool as the preflight.

**Tests** (`plugins/cairn/tools/test_burn_check.py`, temp repos with a bare repo as origin, `CLAUDE_CONFIG_DIR` set to a temp folder before the first import that can touch the state dir):

1. everything right: exit 0, and the "cannot check" list is still printed;
2. each refusal alone, with the line naming its own cause;
3. settings file present in the working tree but not on origin: refuse, and assert on the permission-file line itself, since an uncommitted file also trips the clean-tree check;
4. settings file on origin without the `afk/` push rule: refuse;
5. no `origin` remote: exit 2, not 0 or 1;
6. only `HITL` or closed items: refuse; a bare `AFK` with no mode counts as work;
7. another task's unfinished heartbeat does not refuse this one;
8. the repo tree is unchanged after a run. The config folder may change in one known way: `stalled_runs()` creates its heartbeat folder and deletes finished records older than 30 days;
9. a clean checkout one commit behind origin: refuse, naming "behind".

**Done when:** those pass and `python plugins/cairn/tools/run_tests.py --timeout=300` passes.

## Stage 2: the command (attended)

It needs a live scheduled task, and B84's open point can only be tested by a person: does a mode set on a task survive into its next firing?

1. New `plugins/cairn/skills/burn/SKILL.md`. Step 1 runs the check through `sh "<root>/hooks/run.sh" tools/burn_check.py` and stops on a refusal. The file must define `<root>` in the wording `test_skill_calls.py` checks.
2. The agent reads each AFK item listed and names at least one that could be finished unattended, or stops and says why none can.
3. It fills in a prompt template (`skills/burn/references/prompt.md`) and creates the task, or moves the existing one. The template carries the allowed command shapes (B84), the heartbeat calls and the end-of-run summary. **Copy the text into the task, do not make the task read the repo file:** D50 puts an ask rule on task prompts so a run cannot rewrite its own, and a repo file has no such guard.
4. It ends with the "cannot check" list as the last thing on screen, while he is still there.
5. Rules: one sentence in `plugins/cairn/rules/CLAUDE.md` beside the `AFK` paragraph: a scheduled firing pushes its own `afk/` branch and opens a PR, and still never pushes the default branch. Then regenerate the Cursor copy with `tools/build_cursor.py`. Do **not** add a third attendance value: `AFK` and `HITL` are matched in `hooks/backlog_file.py`, `hooks/session_orientation.py` and `tools/validate_next.py`, and a hook can already tell a scheduled run from an attended one (`hooks/attendance.py`, D68).
6. No Cursor skill: unattended runs are Claude Code only (D43).
7. Run the skill evals, as `AGENTS.md` asks.

## Not in scope

Other projects (B106, B118), the check from a second machine (B117), a separate checkout for scheduled runs (B120), and setting the permission mode, which B50 already rejected and `docs/running-a-batch.md` says needs a person to approve.

## Fields line to paste into BACKLOG.md

Once Q1 to Q3 are answered, for stage 1:

`Sonnet` · effort `medium` · `AFK/Auto`

Stage 2 stays `Opus` · effort `high` · `HITL/Auto`.

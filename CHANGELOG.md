# CHANGELOG — cairn

Finished work, newest first, one entry per plugin version. `NEXT.md` is the queue and holds no
history; this file holds the history and no queue.

## 2026-12-17 — v1.86.0: `branch_sweep` no longer closes items named by groom PRs, and stamps the newest close date (B171, narrowed)

**#247 merged** (`2b1c409`, squash-merged), from the 16 Dec AFK firing, with Grok's fix `1679c4b` (match `-groom-B`, so the PR's own `…-groom-sweep` branch is not a groom branch). CI green.
- `closes()` skips groom branches, and `apply()` keeps the newest merge date when two PRs name one item.
- **B171 stays open, narrowed** to its third defect (a PR that is only part of an item still closes it, as with B172 and B35) and the `session_orientation --check` naming hole traced in #247's body.
- Booked by hand, not by `branch_sweep.py --apply`, for that third reason. The merged worktree and local branch were removed; GitHub had already deleted the remote branch.

## 2026-12-17 — v1.85.0: a finding for another repo goes to its `INBOX.md` (B99); recorder test hardened (B172)

Two of the three PRs from the 16 Dec AFK firing, reviewed here, then reviewed again and squash-merged by Grok. CI green on `f24c92c`.
- **B99 closed.** #249 (`f24c92c`): a paragraph in the `INBOX.md` section of `rules/CLAUDE.md` says where a cross-repo finding goes, and the side-quest bullet points to it. About 200 tokens added to the always-loaded rules. B32 Q3 answered A: the rule ships here, and B32 stays the `inbox_post.py` tool (**D93**). Cursor rule rebuilt.
- **B172 stays open.** #248 (`b2a0e00`), test only: the wrap marker's mtime is pinned instead of racing the clock. The flake was never reproduced, so the cause is not proven.
- **#247 (B171) not merged yet.** Grok found that matching `-groom-` anywhere also hit #247's own branch (`…-B171-groom-sweep`), so B171 would never close. Fixed on the branch as `1679c4b` (`-groom-B`, plus a test for that branch). Waits on CI and a merge.
- **Not booked by `branch_sweep.py --apply`:** it would also have closed B172 and B35, which stay open. Closed B99 by hand.

## 2026-12-14 — v1.84.0: every member project gets the full file set, blank if need be (B35 stage 1)

**#238 merged** (`f161ea2`), built by the 10 Dec AFK firing from `docs/briefs/B35-afk-ready.md` and D59 to D62. B35 stays open, narrowed to the member-repo backfill.
- New `tools/ensure_project_files.py`: reports `INBOX.md`, `BACKLOG.md`, `CHANGELOG.md` and the rationale record in a project that has `NEXT.md`; `--create` writes only the missing ones, blank, and prints the `git add` line. Wrap step 1c asks once per wrap; the rules and README say a new `NEXT.md` gets the set in the same commit.
- A blank `CHANGELOG.md` reads as `"empty"`: the receipt marks a changelog write `skipped` when it holds no dated entry, and the sync says "has no entries yet". Fixed before merge after review: a file with dates in a shape the parser does not read (an H1 per entry, a dated bullet log) is `"unparseable"`, never `"empty"`, so a real write stays `ran`. Tests for both shapes.
- Rebased twice onto `main` here; the only conflicts were a test section number and the generated Cursor rule. Full suite 54/54; CI green on `63d280b`. On `main` after this booking: one run 53/54 (`test_repo_recorder.py`, passed alone), the next 54/54; filed as **B172**.
- **Not done:** the backfill of member repos (B35), and `wrap_receipt._rationale_record()` still knows only three names (noted in B35). Deleted the parked local branch `wip/b158-hand-draft-2026-12` on his yes; B170 covers it.

## 2026-12-14 — v1.83.0: fifteen merged PRs booked, from the 10 Dec merges and the weekend firings (B158, B167, B168, B71, B136, B20, B109, B49, B46, B43, B169, B170; B41 and B42 groomed)

Squash-merged by Sheldon on 10 Dec (#229 to #239) and 13 Dec (#240 to #244); booked here by "do 0". Full suite 54/54 on the rebased #238 branch, which carries all of `main`.
- **B158 closed.** #229: `staged_review_guard.py` also guards the PowerShell tool.
- **B170 closed.** #240: it catches `git.exe`, quoted `& "git"`, `if ($?) { }` and `( )` blocks, `Set-Location`/`sl`/`pushd`, and no longer reads git verbs inside strings, heredocs or here-strings. Open from its reviews: `grep -c "git commit"` reads as a commit (fails safe). The parked local branch `wip/b158-hand-draft-2026-12` is kept until he says delete.
- **B167 closed.** #230: the dangling review-file pointer in `incidents.md` is gone.
- **B168 closed.** #231: tools and the test runner no longer hang on an inherited stdin.
- **B169 closed.** #241: two test files no longer print capitalised FAIL in passing runs, and `run_tests.py` marks a file FAIL when it exits 0 but prints a `FAIL` check line.
- **B71 closed.** #232: the wrap fixes `sync_backlog` dangling-citation warnings in the same wrap.
- **B136 closed.** #233: the sync applies its own changes to the file as it is on disk after the host calls (D90), and the receipt measures the shell's worktree (D89).
- **B20 closed.** #234 reports gitignored files that match a banned pattern; #243 fails the suite if `.gitignore` stops keeping compiled Python out of a commit.
- **B109 closed.** #235: `check_repos.py`'s same-name guard uses the main checkout's name (D91).
- **B49 closed.** #236: the scheduled-run heartbeat is on, and a run that never finished stays visible.
- **B46 closed.** #237: the wrap check flags prose under the Queue that belongs to no item (D92).
- **B43 closed.** #239: the Stop hook says "good point to stop" once unwrapped work is committed and pushed; one sentence added under "Say explicitly when it's a good time to stop" in `rules/CLAUDE.md`, Cursor rule rebuilt.
- **B41, B42 groomed, not closed.** #242 and #244 added `docs/briefs/B41-afk-ready.md` and `docs/briefs/B42-afk-ready.md`; both wait on his answers (Decisions lines in `NEXT.md`). `branch_sweep.py --apply` marked both closed and B20 with the older date; fixed by hand and filed as **B171**.
- **Still open:** #238 (B35), rebased onto `main` and force-pushed (`cbe2a7e`); it waits on his review. Its review finding on `"empty"` changelogs was checked: all 13 changelogs under `~/Projects` have dated `##` headings, so none would read as empty.

## 2026-12-03 — v1.82.0: ten AFK fixes from the second private AFK week (B67, B162, B156, B149, B146, B154, B108, B142, B126, B29)

Built by the Wed 22:30, Thu 04:00 and Thu 09:30 AFK firings, reviewed in workspace's W16 week-2 pass, squash-merged by Sheldon. All nine of #216 to #224 merged together passed the full suite before merge (51/51, no state-dir leak); CI green on `main`.
- **B67 closed.** #224: the id floor marker is spelled `<!-- last-id: N -->` (BN is the highest id spent). `next-id` is still read and is rewritten on the next write. The sync refuses a file in which two items share an id, before any host call (D88). README updated; historical decision rows left as written.
- **B162 closed.** #216: `test_issue_host.py` skips `gh` or `glab` checks when that CLI is absent, so a clean checkout is green.
- **B156 closed.** #217: `archive_guard.py` and `backlog_file.foreign_refs()` spawn git with `NO_WINDOW`. CLI tools in `tools/` were left: they run from a terminal that already has a console.
- **B149 closed.** #218: `sync_backlog.py --push` ensures the four labels first, so a sync outside a wrap can file issues.
- **B146 closed.** #219: a due watch prints one line at session start (the fields line); its body is read on "check Wn". 37 KB down to 4.8 KB on a 12-watch fixture.
- **B154 closed.** #220: `archive_reviews.py` drops glob hits and marks code-comment and standing-reference hits, so real dangling pointers stand out. The one real pointer it found is B167.
- **B108 closed.** #221: `check_repos.py` names the session's own project as not checked, and counts folded duplicate paths.
- **B142 closed.** #222: plugin citations of old agent-reentry ids are qualified (`agent-reentry B63`); MISTAKES category `yours` is `user` in `docs/file-formats.md`, matching `log_mistake.py`. D33's bare B63 left as written.
- **B126 closed.** #223: when `set_session_title` refuses `"self"` (cloud sessions), pass the real session id. Rules, next and wrap skills; Cursor rule rebuilt.
- **B29 closed.** #225: payload prose says "the plugin's own source repo" where it meant this project. Its first push was refused by the auto-mode safety check as sensitive; the diff was 7 comment lines and was pushed on his yes.
- **Filed:** B167 (dangling pointer in `incidents.md:545`), B168 (`run_tests.py` hung 30+ min on one AFK run), B169 (two test files print FAIL and exit 0). **B91 re-tiered** to Opus · high · HITL/Plan: the AFK worker showed a fix needs writer attribution in `reentry_state`.

## 2026-12-01 — D86 names no machine (B166)

**B166 closed.** `docs/decisions.md` D86 named two of his laptops in its rejected-option cell, so `test_payload_clean.py` failed on the public set (on origin since `f4e5b42`). Reworded to "a second laptop" and "the always-on one"; the decision is unchanged. Payload check clean. No version bump: docs only.

## 2026-12-01 — v1.81.0: MISTAKES.md and CREDENTIALS.md move to `~/.claude/logs/` (B164, D87)

**B164 closed** (local commit on NB1, child of the day parent; `/end-day` pushes). With the write block on, no session could write `~/.claude/MISTAKES.md`, so the log stopped growing (workspace B199). New `hooks/global_logs.py` is the one resolver for both paths, used by the two `ensure_*` hooks, `wrap_receipt.py` step 6a, `shell_write_guard.py`, `log_mistake.py` and `check_credentials.py`.
- **Migration at session start.** Moves `<config>/NAME` to `<config>/logs/NAME` once, keeps the mtime, never over a file with content (both full: one line every session until merged), and leaves a pointer stub. Entries an older plugin writes into the stub are moved into the real file next start (D87: rejected a symlink and a fallback read). `global_logs.py --migrate` runs it by hand.
- **Guard:** exempts `<config>/logs/`, no longer the two old paths. Rules, wrap step 6a, README, file-formats and the Cursor rule name the new path.
- **His step on each machine:** add `~/.claude/logs` to `additionalDirectories` in the user-level `~/.claude/settings.json`. Never `~/.claude` itself.
- New `test_global_logs.py`; `test_log_mistake`, `test_shell_write_guard` repointed. Stub removal filed as B165. Full suite 50/51: the one failure, `test_payload_clean.py` on the D86 row, predates this change (same line at `f4e5b42`); filed as B166.

## 2026-11-29 — v1.80.0: the shell-write guard denies on unattended runs (B163, D68)

**B163 closed. `#213 merged`** (`44266ad`), built in a child session from [briefs/unattended-write-guard-deny.md](briefs/unattended-write-guard-deny.md) after he approved its plan. New `hooks/attendance.py` classifies a session as unattended when its transcript's first user entry is a scheduled trigger and nothing later was typed by him; `shell_write_guard.py` then answers `deny` with a reason on an outside write, and `ask` as before when he is there or the run can't be classified. Cursor keeps `ask`. 50/50 test files passed; CI green. Swept here: the child's worktree and local branch. **Not yet seen live:** NB5 still runs 1.79.0, and no unattended run has met the new guard. That check names NB5, so it is a watch in NB5's `workspace` hub, not here.
- **W11 closed.** `claude-inbox-check` was disabled on 20 Nov; on his word it was enabled, run once (19:19 UTC, finished in 17 s, archived itself) and disabled again. Runs finish; part (2) was settled by v1.75.0.
- **D85, D86 answered** (B54): a summary only, and its folder may be pushed unattended. B54 queued with [briefs/usage-summary-via-git.md](briefs/usage-summary-via-git.md); workspace B198 is the same ask. **B164 filed and queued** from workspace B199 ([briefs/logs-folder.md](briefs/logs-folder.md)). Both target Fri 4 Dec's `/end-week`.

## 2026-11-29 — D68 answered: the shell-write guard denies on unattended runs (no code yet)

**D68 answered** (on NB5): `deny` with a reason when nobody is there, `ask` when he is, and `ask` when the run can't be classified. Today's `ask` stalls an unattended run, and NB5 has the write block on while it runs the AFK and Monday tasks. Rationale in `docs/decisions.md` D68. Filed as **B163** with [briefs/unattended-write-guard-deny.md](briefs/unattended-write-guard-deny.md), now Queue item 1. The attended/unattended signal does not exist yet and is the plan's open part.

## 2026-11-29 — v1.79.0: intake, so every backlog item is tiered, deduped and routed when it arrives (B100, B92)

**B100 closed. B92 closed** (its fix shape is part 2). Merged as #211; booked on NB5 by "do 0": the sweep removed 27 merged local `afk/` branches, and kept `afk/2026-11-28-01-B139-log-mistake-tool` (#203 merged) and `wip/afk-review-170-8fba3f8` (#170 merged) for his yes, since a squash merge cannot be proven landed. Planned in [briefs/intake-on-arrival.md](briefs/intake-on-arrival.md); he approved the plan and it was built here. Why: 16 of the 17 untiered items the 2026-11-28 triage found came in through `sync_backlog --pull` and nothing ever surfaced them.
- **Untriaged surfaces like INBOX** (D82, D84). Untriaged means an open item missing a model, an effort or an attendance; it is worked out from the fields, never a flag. Recent ones (last 30 days) appear in an `UNTRIAGED` block beside the inbox, trigger RELAY FIRST, and count against the receipt's `inbox` step. Older ones appear only as `N untriaged (M older than 30d)` on the backlog line. On the pre-triage file it finds the triage's 17 (11 recent, 6 older).
- **Search before filing** (D83). `pull()` never imports an issue carrying this sync's own footer: it adopts it, or reports it as a copy to close. `push()` adopts a footer twin instead of filing a second issue. `backlog_file.similar()` warns on look-alikes in every item the sync files or pulls. On the pre-triage file it flagged 3 pairs, all real, including B9/B98, which the triage missed.
- **Route on arrival.** `foreign_refs()` asks "Wrong home?" when none of the source files or identifiers an item names is in the repo. It flags B135, with 4 false hits in 97, all shown as a question.
- **Groom questions get a Decisions line.** `session_orientation.py --check` lists any brief whose `Qn.` questions are open and that no Decisions line names. With Decisions blanked it finds exactly D66's 10 briefs.
- Rules: `next` steps 4/4a, `wrap` steps 8/8a (also the 2a "step 6" cross-reference), `pr-review.md`, the `INBOX.md` rules paragraph, and `docs/file-formats.md`. Tests: new `test_intake.py`. No skill eval suite exists to run (B155).

## 2026-11-29 — v1.78.0: a sync never drops a fields-line word, `log_mistake.py`, and main's Linux CI green again (B12, B139)

**B12 closed** (#205, unattended, reviewed here). A fields line separated by ` - `, ` – ` or ` — ` is read field by field, and text glued to a known field is kept as its own segment. A sync, or any `write()`, refuses before any host call when a rewrite would still drop a word, and names the item and the words (D80). `force=True` remains the escape hatch. Checked on review: `lossy_fields()` on the real `BACKLOG.md` finds nothing, and the branch's `--dry-run` showed no changes.
**B139 closed** (#203, unattended, reviewed here). `tools/log_mistake.py` adds one entry to the top of `MISTAKES.md` in a single call, so no agent reads the file to learn its format. Wrap step 6a and the rules call it. Categories come from the file's own `Categories:` paragraph (D81). The scheduled review's open finding was checked: `run.sh` accepts `tools/…`, and a real call wrote a correct entry.
- **Main's ubuntu CI had been red since v1.74.0** (`ef380f5`). It was the test, not the hook: `test_shell_write_guard.py` built its "outside" folder under `/tmp`, which the guard always allows. It now uses `$HOME` off Windows. Its PowerShell cases also use `/` there, because on Linux `proj\x.txt` is a file beside the project. Passes under WSL and on Windows (`cb1d3ef`). #203 picked the red up from an "Update branch" merge. That merge also left `cairn.mdc` stale, and it was rebuilt.

## 2026-11-29 — v1.77.0: team install for Claude Code colleagues, and true silence in unopted repos (B86)

**B86 closed.** Planned from [briefs/claude-team-install.md](briefs/claude-team-install.md). He approved the plan and it was built here.
- **README "For a team":** a `~/.claude/settings.json` snippet (marketplace with `autoUpdate`, plus `enabledPlugins`) each colleague pastes, or managed settings an Owner pushes (D78). A project `.claude/settings.json` was rejected: the docs say it doesn't install. Checked against code.claude.com `plugins/org.md`, `install.md` and `loading.md` this session.
- **Bug fixed:** the session-start `git fetch` and divergence banner ran in every git repo, including those with no `NEXT.md`, as a RELAY FIRST box whenever the repo was ahead, behind or offline. Cause: B71's empty-Queue fix keyed on the queue lines, which are empty with no file too. It now runs only where `NEXT.md` exists (D79). The new case 5 in `test_empty_queue_diverged.py` failed before the fix and passes after. The README network row now names the fetch.
- **Windows with no Python:** the Store stubs answered `command -v`, so a colleague saw "Python was not found" instead of cairn's own message. `run.sh` now runs a `WindowsApps` candidate once, for the orientation only, and skips it if it fails. A real `py` lives in `WindowsApps` on DeepThought (Python install manager), which is why the path alone decides nothing. Five new cases in `test_hook_launcher.py`.
- **Desktop Chat and Cowork (his question):** plugin hooks don't run in Chat, and Cowork is untested. Filed as B160. Filed B161 (does the profile-template nudge repeat every session?) from the first-run trace.
- Full suite 46/47. `test_issue_host.py` fails because there's no `glab` here; it fails the same on a clean `HEAD`. Filed B162: the test needs both `gh` and `glab`, but the README says both are optional.
- Not verified: a real colleague's first install (W4).

## 2026-11-29 — v1.76.0: open PRs at session start, bookkeeping and housekeeping after every merge (B112, B157)

**B112 closed. B157 closed** (B131 was already folded in). Built from [briefs/review-and-sweep.md](briefs/review-and-sweep.md).
- New `hooks/prs.py` (open and due, derived), `tools/branch_sweep.py` (dry run until `--apply`), a `0.` orientation line in the RELAY FIRST tier, "do 0" (`skills/next/references/pr-review.md`), wrap step 1b, and a REQUIRED `branch_sweep` receipt step. PR state rides in the issue cache (D73).
- **The brief's booked rule was wrong, and he took the fix** (D77): the design entry below already names the two open PRs, so "any mention" would never have flagged them.
- Live: after a cache refresh the orientation showed 2 open PRs, one CONFLICTING; the sweep dry run listed nothing due. `--apply` has only run in the test repo.
- Full suite 45/47: `test_issue_host.py` (no `glab` here, as on main) and `test_payload_clean.py`, which caught two private project names in D74/D75. Reworded, and it passes. `test_prs.py` and `test_wrap_receipt.py` pass after the D77 change.
- On his yes, deleted the 4 merged Cursor cloud branches on origin (PRs 115, 120, 123, 124). W6 removed: the `0.` line replaces it.
- Not done: the skill changes have no evals to run (B155). GitLab MRs and AFK firings doing their own cleanup stay out of scope.

## 2026-11-29 — design: open PRs at session start, bookkeeping and housekeeping after every merge (B112, B157, B131)

No code; Queue item 1 stopped at the plan, as briefed. He approved it here.
- **[briefs/review-and-sweep.md](briefs/review-and-sweep.md)** is the build: PR state in the existing issue cache, "due" derived from git and CHANGELOG, a `0.` orientation line, a review page per batch, `tools/branch_sweep.py`, and a REQUIRED `branch_sweep` receipt step so a wrap can't finish with a merge unbooked.
- **His change at review:** it covers every run, not only `afk/` (D75). A child session in its own worktree leaves the shared files to the first wrap after its merge (D76).
- Decision rows D72–D76. B112 and B157 retiered to `Sonnet · medium · HITL/Auto` and pointed at the brief. Queue item 1 is now the build.
- Re-checked live: #205 (B12) can be merged; #203 (B139) became CONFLICTING after v1.74/v1.75 and needs a rebase. W6 (due 11-30) still covers both by hand.

## 2026-11-29 — v1.75.0: "did not finish cleanly" stops firing on work that was finished (B122, B140, B6)

- **B122 (B3 merged in):** `reentry_state.unwrapped_commits()` counts only commits the HEAD reflog records as made in this checkout. Commits pulled from the other machine no longer count. When it cannot see (no reflog, or the marker is older than the 500-entry scan), it falls back to the old raw count. One function, so the orientation box, the Stop warning and `last_exit.json` all changed. `AUTHORED_HERE`/`_authored_here()`/`REFLOG_SCAN` moved from `wrap_receipt.py` so both use one rule. D69.
- **B140:** a `NOT DUE` receipt is a clean finish in `orientation_line()`, like `SET`. D70.
- **B6, the half you see:** an `UNKNOWN` receipt and the "HEAD arrived by a pull" line no longer open the box. They print as one plain line and don't trigger RELAY FIRST (`orientation_line(with_level=True)`). The wrap skill no longer says `/clear` keeps the session's identity. **The baseline half moved into B11** (D71): a stamp at `/clear` is a late stamp, and no `/clear` transcript exists here to measure lineage from.
- **Real repos, read-only, old count → new:** `home-assistant-config` 46 → 28, `tv-photo-rotator` 12 → 6, `power-roller` 4 → 3. Every dropped commit was a pulled PR merge. Most of what is left is the wrap's own commits landing after `.last_wrap`, filed as B159.
- New `test_unwrapped_commits.py`: 22 checks, all pass. Full suite 44/46. The two failures: `test_issue_host.py` (no `glab` on DeepThought, as on main) and `test_payload_clean.py`, which caught machine names in my new text; fixed and re-run clean.
- Not done: the wrap skill has no evals to run (B155). The "did not finish cleanly" bullet in his profile (in `cairn-private`) waits for his yes once v1.75.0 is installed.

## 2026-11-29 — v1.74.0: a guard on shell writes outside the session's folders (B138)

- New `hooks/shell_write_guard.py`, `PreToolUse` on `Bash|PowerShell`, also wired to Cursor's `beforeShellExecution`. It answers `ask` (never `deny`) when an outside path literally sits as a write target: redirects, `tee`, `dd of=`, `cp`/`mv`/`rm`/`mkdir`/`touch`/`ln`/`install`/`chmod`/`truncate`, `sed -i`/`perl -i`, `rsync`/`robocopy` destinations, git write verbs via `-C`/`--git-dir`/`--work-tree`/`cd`, the PowerShell file cmdlets and aliases, `[IO.File]::Write*`, Python/Node write calls on a path literal, and one level inside `wsl`, `sh -c` and `powershell -Command`. Hidden targets (`$dest`, `$(...)`, `xargs`) stay silent. Rules and rejected options are in D67.
- **Off unless `blockWritesOutsideWorkingDirectories: true` is in a settings layer**, decided on his behalf: the guard completes that block for the shell, and an install without the block gains no prompts. DeepThought has no block, so nothing changes here until he sets it.
- Exempt: `~/.claude/MISTAKES.md*`, `CREDENTIALS.md*` (the `.tmp` prepend-and-move needs the sibling until B139's tool lands; its command text needs no exemption, which is tested), and Claude Code's `<config>/projects/*/memory/`. The payload carries `cwd` and `scratchpad_dir` but no added directories, so those are read from user, project and local settings; `--add-dir` folders are invisible to it.
- **Measured over every Bash/PowerShell call in DeepThought's local transcripts:** 26,075 calls (373 transcripts, all projects). First pass: 1,286 asks, almost all two bugs (the plain `git commit` in its own folder, and `/dev/null` after a hidden `cd`), plus 26 auto-memory writes. Final: **187 asks (0.7%), every one a real outside write**, read group by group. Mostly a worktree session writing into the main checkout or a sibling repo. Two real catches: `cp .env` into another worktree, and `rm -rf ~/.claude/skills/...`.
- Cost (`measure_hooks.py`, new cases): 89 ms median on the cheap exit, 118 ms when it parses, against 80 to 190 ms for `staged_review_guard`. A `//host/...` target never hits `realpath` (24 s cold, B137).
- `test_shell_write_guard.py`: 214 checks, all pass. Full suite 44/45; the one failure is `test_issue_host.py` (no `glab` on DeepThought), as on main. The brief's octopod check was run by feeding the hook through `run.sh` (write asks, `head` silent); the fresh-session check is W14, since v1.74.0 is not installed yet.
- Open for him: D68 (an `ask` stalls an unattended run). Found on the way: B158 (`staged_review_guard` never fires on PowerShell).

## 2026-11-29 — Backlog triage: every item tiered, the Queue re-ranked, 7 items merged or closed

- All 106 items now carry model · effort · attendance. 17 had none. B12, B20 and B35 stage 1 moved to `AFK/Auto` (fix specified, or questions already answered by D59 to D62). GitHub issues match the file 1:1.
- The ranking (P0 to P4) is in `docs/backlog-triage.md`. New Queue: B138 (deadline Tue 2026-12-01), the false "did not finish cleanly" package (B122, B140, B6), B112 with B157, B86, and B87. B83 went back to the backlog.
- Merged, with their text copied into the target: B3 → B122, B144 and B147 → B67, B152 → B114, B131 → B157, and B71 part 2 → B99. Closed: B147 (not a bug: the marker holds the highest id spent), B135 (ai-coach's own hook code, now a bullet in its `INBOX.md`), and B129 (its last step done here: `README.md`'s `check_install.py` commands say `python3`, or `py -3` on Windows). B116 (duplicate of B114, #137 already closed) removed.
- Why the triage was needed, now filed so it is not paid for twice: B100 widened into the intake package. 16 of the 17 untiered items came in through `sync_backlog --pull`, and there were 2 duplicates (one a re-import of the sync's own issue), 1 item in the wrong repo, and 10 briefs waiting on him with nothing surfacing them. The four parts: triage on arrival, search before filing, route on arrival, and a groom with questions writes a Decisions line. Added `NEXT.md` D66 for those 10 briefs.
- Housekeeping: no stale `afk/` branches, worktrees or stashes. The only `afk/` branch on origin is #203 (B139, open). W6 is refreshed and re-dated to 2026-11-30. W11's `claude-inbox-check` is not registered on DeepThought, so that watch can only be checked on the machine that runs it.
- He switched on GitHub's email-exposing push block the same day. W13 checks on 2026-12-03 that no new commit carries the work address.
- Found: B105 is still live. 8 of the last 30 commits carry the work email, so some machine still commits with it. 10 groomed briefs are waiting on his answers, and nothing in `NEXT.md` surfaces them.

## 2026-11-28 — v1.73.0: #201 (B98) and #202 (B137) merged

- Merged #201 (B98): repo-acting tools (`sync_backlog`, `label_backlog`) act on the repo the shell is in, and only a hook stamps the session's root. Run from a sibling repo, `label_backlog` refuses and names `--root`. Decision D65.
- Merged #202 (B137): the Bash hooks cost less per call on Windows. `staged_review_guard.py` exits before its imports unless the command has `git` plus `add`/`diff`/`commit`, and its git calls pass `CREATE_NO_WINDOW`. `repo_recorder.py` runs async, and its path regex no longer reads `https://host/...` as a UNC share (about 22 s cold). New `tools/measure_hooks.py` (README row).
- Both were built by the private AFK firings and reviewed in `workspace` W16. #202 was rebased after #201: two different test files shared a name, so B137's is now `test_staged_review_guard_shapes.py`. `run_tests.py` 43/44; the one failure is `test_issue_host.py` (no `glab` on DeepThought), as on main.
- Closed B98 and B137. B137's entry is corrected: the 209 s SessionStart was ai-coach's hook (ai-coach B367), not cairn's. Follow-up B156 (`archive_guard.py` lacks `CREATE_NO_WINDOW`) is open.

## 2026-11-28 — v1.72.0: #187, #188, #197 merged, follow-up docs

- Merged: #187 (B7, `issue_host.py` sends the issue body to `gh` on stdin, so a Windows `gh.exe` under WSL works), #188 (B51, `tools/archive_reviews.py` moves accepted review dossiers and repoints every reference; dry run unless `--apply`) and #197 (B141, wrap no-baseline note wording only, no behaviour change).
- Caution for #188: when HEAD is 0 ahead of `origin/main` the tool treats every committed dossier as accepted, so read the dry-run list first. Said so in `docs/guide.md` and `docs/running-a-batch.md`.
- Follow-up: `docs/guide.md` now says SessionStart "stamped under a different session id" (matches #197). Closed B7, B51, B141; filed B154 (noisy dangling-pointer report) and B155 (wrap skill has no evals, so none were run for #197).

## 2026-11-28 — backlog notes filed from workspace watches W73 and W58

- Filed B150 (archive guard should ignore a child that edited nothing here), B151 (what the wrap re-reads), B152 (the close's `Next:` for another repo or machine). Amended B48 with the `/verify`-at-commit note. Added the skill-evals line to a new `AGENTS.md`. No version change.

## 2026-11-28 — v1.71.0: nine reviewed PRs merged (#170, #172-#179)

- Merged: #172 (B134, briefs need a Prior decisions line), #177 (B85, `check_repos.py` compares `afk/` branches with their own remote), #178 (B8, state files read with Read/Grep), #179 (B21, pointer shapes), and the groom briefs #170 (B38), #173 (B40), #174 (B45), #175 (B52), #176 (B11). Review found all CI green, clean merges in any order, 41/41 on the combined suite.
- Two fixes before merging: #170 gained its Prior decisions line (D26, D63); #179 now also matches `blocked on Bn`.
- **Behaviour change (#179):** the orphaned-pointer report counts only structured pointers (link, `blocked by/on`, arrow, Queue line). An id inside a prose sentence, for example a README saying "B87 is still open work", is no longer reported as a dangling pointer.
- Closed B134, B85, B8, B21. B38, B40, B45, B52, B11 are groomed; stage 2 waits for his answers to each brief's questions. Dossiers for B85, B8, B21 moved to `docs/review/archive/`. Filed B140, B141, B142.
- Version bumped once for the batch: #172, #177, #178, #179 change the payload and none bumped it. #178's proposed `rules/CLAUDE.md` line is left unapplied in its archived dossier (his call).

## 2026-11-27 — B138 and B139 filed (no code)

- Backlog only: B138 (guard hook for shell writes outside the working directory, after the read block was swapped for a write block) and B139 (`log_mistake` tool so no agent reads `MISTAKES.md`). Nothing built.

## 2026-11-19 — v1.70.0: `pdf-to-md` skill added

- New skill `skills/pdf-to-md/` (`SKILL.md` + `scripts/pdf2md.py`): converts any PDF to lean local Markdown plus an index so it is not read into context as page images. Moved in from a hand-installed copy in `~/.claude/skills/` on one machine so a fix reaches every machine through the plugin (workspace B123, W78).
- Header and footer stripping is a generic repetition check (lines repeated on most pages; short pages do not vote; repeated table headers are kept), not a rule for any one organisation. The one organisation name in `SKILL.md` was reworded.
- Password-protected PDFs exit 3 and the user runs `--ask-password` in their own terminal; the agent never sees the password. Needs `pymupdf4llm` (user-site pip); without it the script falls back to `pdftotext`.
- Claude Code only: no Cursor pointer skill was added.

## 2026-11-15 — W9 closed; three-lane batch opened #177 (B85), #178 (B8), #179 (B21)

- Batch started attended, run unattended: three Sonnet lanes in worktrees, one `afk/` PR each, none merged, no shared file touched. B85, B8 and B21 stay open in `BACKLOG.md` until their PRs merge (W6 does the review and bookkeeping).
- #177 (B85): `check_repos.py` compares an `afk/` branch with `origin/<branch>`; `docs/running-a-batch.md` creates lanes with `--no-track`. CI green.
- #178 (B8): both skills say to read state files with Read/Grep and run git as plain calls; incident rows added. A proposed `rules/CLAUDE.md` line is in the PR body, not applied. CI green.
- #179 (B21): the orphaned-pointer report counts only structured pointers (link, `blocked by`, arrow, Queue line); 158 hits on this checkout went to 0. It changed five older test fixtures, and `Blocked on Bn` is not yet matched. Read it first.
- This wrap's `check_repos.py` flagged the three lane worktrees `[!!] no upstream branch`: each local HEAD equals its `origin/afk/…` branch and is clean. That false alarm is the B85 shape, from the installed v1.69.0, which predates #177.

- Checked 2026-11-15 from SBOLE-NB1: `https://github.com/superbole/cairn/commit/5d2cd6a` returns 404 (unauthenticated `curl`), and `git ls-remote origin refs/pull/84/head` … `refs/pull/90/head` lists none of them.
- No plugin change; bookkeeping only. The Support ticket from 2026-10-01 needs no further reply.

## 2026-11-13 — v1.69.0: the backlog sync refuses a root that is not the shell's repo

- `tools/sync_backlog.py` now REFUSES, where it used to warn and go on, when its root was resolved (session stamp, `CLAUDE_PROJECT_DIR`, cwd) rather than named by `--root` and is not in the git repo the shell stands in. It names both paths and the `--root` for each, reads and writes nothing, and exits 0 so a wrap still never fails over the backlog. `--root` behaves as before. D64.
- Why: on 2026-11-13 a worktree session in another project ran the sync with no `--root`. The stamp answered with the main checkout, the warning printed, and the run rewrote the main checkout's `BACKLOG.md` from a stale copy while a parallel session was editing it. Two items' updates were reverted and #335 was filed as a duplicate of #334.
- Repos are compared by git toplevel on both sides, so a project in a subdirectory of its repo is not refused. Test: `test_sync_flags.py` section 19, end to end through `main()`. Wrap step 8a says what the new `REFUSED` means.
- This release also ships #139 (B9) and #140 (B111), merged after v1.68.1. B129's other bookkeeping steps are still open.

## 2026-11-09 — weekend burn reviewed: W6 and W12 closed

- **W12 closed.** All three weekend tasks fired. Saturday ran 6 slots and Sunday 4, the last at 13:06, before the 15:00 cut-off. No scheduled run raised a permission prompt (every prompt logged since 11-06 came from the attended session).
- **The Friday slot did no work.** `cairn-afk-fri` and `cairn-afk-sun` only say "Read `cairn-afk-firing/SKILL.md`", and that read was refused: `additionalDirectories` named the scheduled-tasks folder in the project's `.claude/settings.json` only, and scheduled sessions did not get it. He added it to the user-level `~/.claude/settings.json`; a hand-started Friday run then read the prompt and finished (2026-11-07 21:57). Saturday was never affected because that file is its own prompt.
- **The 6-PR cap turned the later runs into review-only runs.** Saturday filled the cap, so the hand-started Friday run only reviewed. Merging #157 and #158 that evening freed slots for Sunday.
- **W6 closed.** All 9 PRs merged: #157 (B9), #158 (B91), and groom briefs #156 (B31), #159 (B44), #162 (B32), #163 (B33), #165 (B34), #166 (B35), #167 (B36). Brief links added under B33, B34, B36. Payload is unreleased; B129 carries the version.
- Cursor's B35 and B31 answers (D59 to D63), left uncommitted overnight, committed unchanged as `6b99406`.
- Filed B131 for the leftover `afk/` branches on origin.

## 2026-11-08 — B9 closed; B91 narrowed; B44 closed

- **B44 closed.** The archive guard is the stop when the agent archives itself with a wrap still owed (D56, pointing at D36). Ending the session stays unblocked. A louder mid-session warning waits on B122.
- B34 narrowed (D57, D58). Claude Code's file tools already refuse a stale rewrite, and Cursor's `StrReplace` matches that. The session-start hash is not built. The adopted Cursor rule is to replace a passage in `NEXT.md`, `BACKLOG.md`, and `INBOX.md`, not to write the whole file. Shell writes, and the fetch before a rewrite, stay open.
- **B9 closed.** #157 names the root `validate_next.py`, `issues_backlog.py` and `check_repos.py` answer for, and warns when the shell is in another repo. Which root they choose is still the session's. That remains B98.
- B91 stays open. #158 stops a test child inheriting the session project, so a leak through `project_root()` is blamed. A test that names the checkout path, or `chdir`s to it, is still ignored.
- B31 Q1 (D63). The morning list starts as neighbouring folders. Long term it adds the WSL Projects folder and workspace's non-repo programmes. A Windows neighbour list misses tier 1 `bsr-tools`.
- B35 Q1 to Q4 are answered (D59 to D62). The file set is created with a new `NEXT.md`, or at a wrap after one ask. `docs/decisions.md` is created only when no known rationale name exists. A new `BACKLOG.md` warns that the next sync will import open issues. B32 and B37 wait until stage 1 has landed and the member repos are backfilled.

## 2026-11-02 — backlog sync ran, and a skipped sync must pause the wrap (D55)

- Sync against `superbole/cairn`. Filed #144 (B123), #145 (B124), #146 (B122), #147 (B121), #148 (B117), #149 (B118), #150 (B119), #151 (B120). Closed #113 (B102) and #133 (B111) and dropped those rows. Updated the bodies of #10, #56 and #83. Pulled #142 as B126 and #141 as B127.
- The three B76 warnings name the old private-repo ids inside B27, B28 and `briefs/untrusted-text-boundary.md`. Those are migration notes. Left as written.
- D55. A pause is required and remembering the command is not. Cursor does not load the ask list, so the close itself is the pause. Filed as B128 (#152), not queued.
- SboleWork was `read` on `superbole/cairn`. That is why the merge button said blocked while the checks were green. He set the role to `write`, then squash-merged #143. Leave `write` while merges happen from that login.

## 2026-11-02 — wrap: the Cursor receipt probe, and the inbox from the #143 review

- The agent shell has `CURSOR_CONVERSATION_ID`. That is the `cursor/gaps.md` probe for a measurable receipt, and it passes. B83 stays open and is queued. The receipt does not read the variable yet, so this wrap still prints `CAIRN UNKNOWN`.
- Inbox triaged. B123: a gap an AFK run leaves goes in the docs and on the issue, not only the PR. B124: file the scheduled-review findings that were left for the reviewer. Not a cloud agent (D43).
- **B111 closed.** #140 covers the quoted wrapper, `$PWD`, `-Path:` and `Set-Location` cases, and the tests name them.
- B9 stays open. #139 added `--root` and a warning when the shell's repo and the session root differ. The audit of the other report tools is still the item.
- W6 re-dated to 2026-11-09. The backlog sync was not run. It would file B117 through B122 as well as close #113 and #133.

## 2026-11-02 — v1.68.1: unknown fields-line segments survive a write (B102)

- **B102 closed.** (#143). `backlog_file.write()` keeps a ` · ` segment it has no field for, so a trailing marker survives the write that adds `issue #n`. The line is still rebuilt. The marker moves to the end. D54.
- A token separated with `-`, or sitting in the same segment as a known field, is still dropped. That remains B12.

## 2026-10-28 — v1.68.0: a loose thread gets its recommendation in the same reply

- `rules/CLAUDE.md`, under "Never ask the user to remember anything": any loose thread (untracked file, skipped step, unpushed commit) is reported with what to do and why, unprompted. Destructive actions still wait for a yes. Prompted by Sheldon having to ask "so what should we do with them?" after a wrap named two untracked benchmark reports and stopped.
- `cursor/rules/cairn.mdc` and both `plugin.json` versions regenerated by `tools/build_cursor.py`. OpenCode is not covered: B121.

## 2026-10-28 — Weekend burn: the trip task becomes a standing Fri 21:00 to Sun 15:00 burn (W18)

- **Task rewritten** (`~/.claude/scheduled-tasks/cairn-afk-firing/SKILL.md`, outside this repo). Trip wording gone, no token-reserve logic, a cut-off run stops harmlessly and the next run recovers a dirty `afk/`/`wip/` branch. New section 4b: when no AFK item is eligible, one of groom, tests, doc-drift or audit. Slots are three tasks (`cairn-afk-fri`, `cairn-afk-firing` Saturday, `cairn-afk-sun`) because one cron cannot express the window.
- **Allow list (B90)**: 229 logged prompts showed version-pinned plugin-cache runner paths, compound commands, `git -C` and a PowerShell side with no allow rules. `.claude/settings.json` now has wildcard and read-only rules; settings tests pass. `sync_backlog` and `git push` stay `ask`.
- **Proposals** in `docs/briefs/weekend-burn-design.md`; backlog B117 (heartbeat), B118 (multi-project), B119 (HITL over issues). B116 committed separately from the sync.
- `CREDENTIALS.md`: `NB5-github-2027-01-26` replaces `NB5-github-2026-10-31`.
- **Test firings (same day).** Run 1 ended waiting for a background subagent: no push, no PR, no summary. The prompt now reviews inline and forbids the Agent tool, `update_plan` and ending the turn early, and recovers a stranded branch. B9 from run 1 is PR #139 (review findings posted there). Run 2 was disturbed by an attended `git switch main` in the shared checkout, then recovered and opened #140 (B111); the collision is B120. Both runs reviewed inline and passed the scrub.
- **Still unverified:** the three tasks' stored Auto mode and approvals; the first real weekend is W12.

## 2026-10-26 — v1.67.0: every `afk/` PR merged since v1.66.0, closed out (W6)

One bookkeeping pass for nine merged PRs, none of which had been closed or changelogged.
- **B13** (#102). `sync_backlog.py` matches by title before dropping a closed item that has no issue number.
- **B16** (#103, plus this pass). `validate_next.py` reports a `Dn`/`Wn` near-miss id by line number. The rules now say an open decision takes the next integer after the highest D in the rationale record, never a letter.
- **B17 and B18** (#105). Watches report their trigger kind, and machine gates use `MACHINES.md`.
- **B19** (#118). `check_repos` tells apart two repos with the same folder name. Follow-ups are B108 and B109.
- **B97** (#119). The installed plugin is compared with the marketplace clone on disk. The per-machine rollout reminder is a watch in the `SBole/workspace` hub.
- **B68** (#130). The old `$CLAUDE_PLUGIN_ROOT` command forms are rewritten, and `test_skill_calls` pins the docs.
- **B72** (#125, D52). Pulled issue bodies and titles can't be read back as backlog structure, and a fence the file leaves open is closed before an append. Cursor's review found the last two bugs before the merge. The spent-floor refusal is B110.
- **B78** (#126). The wrap close prints its `Next:` line in a one-line `text` copy box, scoped to the close's chat message.
- **B82** (#131, D53). The repo recorder resolves relative paths in shell commands. Read-only references are recorded too. What's still missed is B111.
Also filed **B112**: put the open `afk/` PRs in front of him at session start, with one review page per batch. On 2026-10-26 he pointed out that running merge commands unread skips the review. W10 closed: both weekend firings (2026-10-24 and -25) finished in about 15 minutes, and the permission-prompt log has no line from either day. B112 is Queue item 4. Triaged an `INBOX.md` capture from a `workspace` session into **B113** (Queue order has no written criteria).

## 2026-10-23 — notify-discord leftovers removed (no version)

`superbole/claude-inbox` #12, the tidy-up after the Discord post moved to the `CairnPostSummary` Windows task.
Removed the three notify-discord allow rules from `.claude/settings.json` (`b2af803`; the two `.ps1` forms and
the `.sh` one). `test_settings_rules.py` and `test_settings_drift.py` both pass. Outside the repo: the
`cairn-afk-firing` prompt's section 1 is now headed "Run summary", and its duplicate "Last step" paragraph
had already gone in the D51 rewrite. `~/.claude/scripts/notify-discord.sh` went to the Recycle Bin, and
`notify-discord.ps1` stays for `post-summary-if-new.ps1`. W10 now checks the first Sat/Sun run (2026-10-24).

## 2026-10-23 — PR #119 (B97) finished; unwrapped commits caught up; local cleanup (no version)

`superbole/claude-inbox` #13: PR #119 finished in an attended session, pushed to its branch (`7c1fe9b`), CI
green, not merged. A live look showed the marketplace clone is shallow and re-cloned, with no `FETCH_HEAD`,
and that the refresh only bumps `lastUpdated` in `known_marketplaces.json`, about 3 minutes after the
SessionStart hook. So staleness now reads `lastUpdated`, auto-update off only. "Never installed" waits 24h,
installs rank user scope then version, and a non-string `source` is silent. Review findings 4, 5 and 9 are
in the PR body. B97 stays open until the merge, which also brings its CHANGELOG line and the version bump.
Caught up here, never wrapped at the time: the seven commits after the 2026-10-04 wrap. They are `main`'s
red tests (#121, including a `docs/decisions.md` machine name), Linux fixes for `check_credentials` and
`check_exits` (#122), CI no longer ignoring Ubuntu failures (#123), the `.claude/scripts` ask rules and their
test (#124, `5d9aea6`, `0bbde95`), and the `sh` Discord allow rule (`93775e5`).
Local cleanup only, nothing on origin: removed the clean worktree `.claude/worktrees/b18` and deleted 8
local branches, each with no commit missing from origin. Those are `inbox9-b18` and the `afk/` branches of
B13 (#102), B16 (#103), B18 (#105), B19 (#118), `fix-red-tests` (#121) and `ubuntu-ci-counts` (#122), all
merged. The eighth, `wip/afk-review-119-dfe4b2c`, was patch-equal to the pushed `4eeecc2`. Kept: B97, B72
and B78 (PRs #119, #125 and #126, all open).
D51: `cairn-afk-firing` stays, moving to Sat and Sun 09:00. The classifier refused the change, so he applied the
schedule and an edited prompt himself (no end date, summary.md wording, `-0900-`), and both were checked on disk. The planned AFK expansion is B106.

## 2026-10-04 — `body` installed in the AFK prompt; scheduled runs can read their prompts (no version)

Queue item 1 (`superbole/claude-inbox` #2) is done. The 13:41 `claude-inbox-check` run found all three
`body` edits already in the installed `cairn-afk-firing` prompt (modified 13:40), confirmed lines 48, 148
and 154, and closed #2. So today's 17:00 firing reviews with the dossier in hand. This session could not
read the file itself to double-check, because it started before the settings change below.
The 2026-10-03 17:31 run stalled on a `grep` of that prompt for 20h, and no later run started until 13:41.
The allow rule was spelled `C:/Users/...` but the run typed `~/...`. The `Read(...)` rule didn't help either,
because the user-level `blockReadsOutsideWorkingDirectories` overrides it. `.claude/settings.json` now names the
folder in `additionalDirectories`, with `ask` rules on Edit/Write there (D50; `270fa88`, `16ddfba`). It also
commits the claude-inbox `gh` and Discord allow rules the last session left uncommitted. Not yet seen
working in a fresh run: W11 carries that.
Later the same day: a scan of the transcripts by tool-call wait time showed the 2026-10-02 firing sat 838 minutes
on its Discord post, and the inbox run sat 1198 minutes on its `sed` edit of the prompt, not the `grep`. A
`PermissionRequest` hook (`.claude/hooks/log_permission_request.py`) now appends every prompt, with the tool's full
input, to `~/.claude/permission-prompts.jsonl`. It's outside the tree, because the firing aborts on a dirty one. Seen firing
live in this session. W10 now checks the 2026-10-04 firing against that log.

## 2026-10-03 — `claude-inbox-check` scheduled task on NB5 (no version)

Set up from `superbole/claude-inbox` #3, which Cairn (his Grok assistant) wrote. The task runs every 30
minutes in this checkout. It acts on open issues whose newest message starts `From Cairn` and replies
`From Claude:`, at most 3 per run. Two changes from Cairn's draft, both agreed with him. First, an issue
only counts if its author is `superbole` (`SboleWork` is also a collaborator, and the task runs
unattended). Second, the `gh issue … -R superbole/claude-inbox` allow rules get PowerShell copies,
because PowerShell is NB5's main shell. He added those rules to `.claude/settings.json` himself. Replied
on #3 and closed it. W11 checks the first runs: whether they stall, and whether quiet runs set off the
false "last session did not finish cleanly" warning.
The first run (15:31) stalled on a read of the AFK prompt for #2, and W11 records that. It then prepared
#2's diff without installing it, and that install is now Queue item 1, due before Sunday's firing.

## 2026-10-02 — `cairn-afk-firing` prompt replaced: one item, review first (no version)

The NB5 scheduled task's prompt was replaced with his rewrite plus issue #1 on `cairn-private` (D49).
Each firing now takes at most one new AFK item, and first reviews up to 2 open `afk/` PRs with a
fresh subagent. It posts the review as a PR comment and pushes small fixes to the existing `afk/`
branch. It self-reviews and scrubs its own dossier before opening a PR, aborts on a dirty tree or
outside the checkout, and stops after 2026-10-20. The Discord post via `notify-discord.ps1` is kept.
The schedule is unchanged (Sun/Wed/Fri 17:00). `.claude/settings.json` gained `gh pr comment` and
`gh pr checks` (`51813a3`), pushed so that `afk/` branches cut from `origin/main` carry them.
The new prompt has not run yet: W10 checks its first firing. Also covered by this entry, from an
unwrapped session: the CI workflow (#115), and backlog notes B104, B105 and B67.

## 2026-10-01 — NB5's clone reset onto the purged `main`; other clones are B103 (no version)

NB5's `main` showed 49 ahead, 57 behind. That was the pre-purge history, not unpushed work: every local
commit had a same-subject twin on origin, and the trees differed only by the 6 purged lines. Nothing was
uncommitted or stashed, and there were no other branches. He ran `git reset --hard origin/main`, since the
agent's `reset --hard` is denied; now 0/0. NB1 and DeepThought may still hold the old history, and a pull
there merges it back. Filed `SBole/workspace` W25 for NB1, which also files DeepThought's copy, because
NB5's GitHub token gets a 403 on `superbole/workspace`. The banner's "sort out git" invites that pull: B103.

## 2026-10-01 — B96 closed: issue #68 deleted, GitHub Support ticket sent (no version)

He deleted issue #68 (`gh issue view 68` now returns not found) and filed the Support ticket for the cached
commit pages and the closed PRs #84–#90 refs; the confirmation email arrived. The portal has no
sensitive-data option: the path is Repositories, Repository features, Branches, and never "Deletes", which
leads to a whole-repository purge. W9 checks on 2026-10-15 whether the old pages are gone. The Queue
refilled with B98 (repo-acting tools act on the session's project, not the cwd).

## 2026-10-01 — B93 closed: personal schedule detail purged from public history (no version)

History was rewritten in two passes and force-pushed (`main` `37d3e66` → `f0e288b`, plus the five live
`afk/` branches; PRs #102–#105 kept identical diffs).
- **Pass 1, D37's scope:** the B70 text in `BACKLOG.md`, `NEXT.md` and the brief now reads as the stub in
  every commit that carried it. That was five commits, not four: the B71 pull sat between `cfec2f7` and the
  stub and still held the old wording. Two commits became empty and were dropped, two subjects were
  reworded, and the first brief's employer host name went with them.
- **Pass 2 (D48):** later wording that pointed back at the same detail was neutralised across history too.
- Every later SHA changed. Citations in this file and one review dossier were remapped; the purged SHAs
  in D37 and the B93 brief stay as names of what was removed.
- **Left for him (B96, queued):** delete issue #68 and send GitHub Support the request drafted in the brief.
- INBOX triaged: six captures became B97–B102.

## 2026-09-30 — W5 closed: NB5's first firings run, four afk/ PRs open (no version)

NB5's local `cairn-afk-firing` task (Sun/Wed/Fri 17:00, mode Auto, up to 3 AFK items) replaces the missed F1.
The dry run did B13, but `test_payload_clean` failed on `main` because `docs/running-a-batch.md` named a
machine. Fixed in `677afcb`, rebased, opened as #102. The first scheduled run (17:06) opened #103 (B16), #104
(B17) and #105 (B18), all 38/38. It stalled on `cd .claude/worktrees/<Bnn>` (the card only offers "Allow
once"), so the task prompt now works on branches in the main checkout, with no `cd`, `git -C` or worktrees.
Its summary also said no prompts were hit, which was wrong. Dry run cost 3% of the weekly allowance (37 → 40%).
Runs post to Discord through a webhook, allowed in the user settings. PR review is W6.

## 2026-09-29 — the burn: scheduling notes, B84 and B94 filed (no version)

The NB1 session that scheduled the 2026-09-27 03:00 firing (`cairn-lane-batch-2026-09-27-0300`) as a
worktree-per-item afk/ run. Its W7 notes recorded that the NB1 VPN drops because the OpenVPN profile asks
for a TOTP code on reconnect, so the fix is a manual reconnect just before a firing (`ecfd8e2`). The firing
fired, then stalled in Manual from 03:01 to 09:44 on a `sed` with a `> "$TEMP/…"` redirect, which is
outside the allow list. Filed B84 (`2b1dfea`): reuse one persistent task so approvals and mode carry over,
forbid off-list command shapes in the prompt, and name it "the burn" (`/cairn:burn`). At this wrap, the
un-triaged inbox note on mapping families to Cursor/Grok slugs became B94 (HITL/Plan, undecided).

## 2026-09-29 — W7 closed (no version)

The 2026-09-27 review is finished. #84–#89 are on `main`, handover #90 is closed, and v1.66.0 is pushed. `_strip_fences()` calls `fence_scan.mask()` and still blanks an unclosed fence through EOF (`36a2be0`). Inbox counters still report that unclosed line. The batch guide now says to connect the VPN by hand just before a firing. W7 is closed. W8 is queued as B93: the history purge stops and warns before any force-push of `main`. It is not done.

## 2026-09-29 — v1.66.0: the 2026-09-27 afk batch, reviewed and merged

Reviewed the overnight PRs and merged #88, #85, #84, #86, #87 and #89. Closed handover #90. It still said none of them were merged.
- **B75** (#88). The leak detector attributes a new state dir to a real worktree before blaming a test. The suite checkout's own slug stays ignored (B91). An unrecognised name still fails the run.
- **B76** (#85, D47). A model label is the family, with an optional version. Order: Haiku < Sonnet < Opus < Fable. The price clause was removed from the always-loaded rules.
- **B61** (#84) and **B66** (#86). The README says how to turn auto-update on, and one sentence covers the newer-rules line.
- **B58** (#87). The behind-origin banner re-checks the repos it names.
- **B14** and **B15** (#89). `fence_check` has a default set and says how many files it read. Inbox counts skip fenced bullets. `hooks/fence_scan.py` is still a second copy (left on W7).
- **D37** answered: purge commits `5d2cd6a`–`cfec2f7` and issue #68's edit history after W7, before 2026-10-01 (W8). Not done. It is a force-push of `main`.

## 2026-09-29 — Two findings from an NB5 hub session: B88 evidence, B90 filed (no version)

Asked from a Windows session in the `SBole/workspace` hub. **B88** gets the evidence: a session there
edited WSL-homed `bsr-tools` through scratchpad copies and `wsl cp` because Read/Edit refused the
path, and the desktop-app WSL docs say plugins don't load there, which decides the SOP's WSL line
(being tested on NB5). Filed **B90**: Auto-mode approvals are saved as one-off exact-command rules,
23 in one checkout, and the command shapes that prompt are the ones cairn leads agents to write.

## 2026-09-28 — Backlog triage from NB5: Claude Code team install replaces B81 on the Queue (no version)

Pulled 50 commits (fast-forward). The orientation had printed a stale local queue under the "behind"
banner, so the answer had to come from `git show origin/main:NEXT.md`: filed and queued as **B87**.
**B86** (team install for colleagues who use Claude Code only) took Queue slot 1 from **B81**, which stays
in the backlog: he knows no Cursor-only colleagues, several Claude-only ones. New brief
`briefs/claude-team-install.md`. **B56** narrowed: `bsr-tools` has filed and closed GitLab issues on the
13.12 server many times, so only update/label/note remain, and the fix is a manufactured test.
Filed **B88** (a "where do I run what" SOP plus cross-project search over Windows and WSL; graphify
already measured as no help) and **B89** (an issue-finding scan writing to each project's `INBOX.md`,
run as B84's burn). The M365 feed findings went to `workspace` (B66, B67 queued, B44 closed).
**Later the same day:** he chose *decline until pull* for B87 (**D46**; worktrees rejected). The "glab not
set up on NB5" diagnosis was wrong: glab was logged in, and the stalled `workspace` sync was **B9**
(workaround `CLAUDE_PROJECT_DIR`, added to B9). ponytail checked for B88: a YAGNI coding guide, not a search tool.

## 2026-09-27 — First NB1 unattended batch: six `afk/` PRs, none merged (no version)

`cairn-lane-batch-2026-09-27-0300` fired at 03:00 and stalled on a `sed` permission prompt until 09:44 (B84). It opened PRs
#84 (B61), #85 (B76), #86 (B66), #87 (B58), #88 (B75), #89 (B14+B15), plus handover #90, all on `afk/`
branches off `origin/main`. **Nothing is merged**, and B14, B15, B58, B61, B66, B75 and B76 stay open
until W7's review. The orchestrator re-ran each suite itself: every test file passed, but #84–#86 carry a
`LEAKED` line from the false positive #88 fixes. Round 1 of B75 failed review, because it cached
worktrees at suite start, and was redone. The weekly limit hit about 16:00 and stopped three lanes; they
were resumed after the reset. Found: B85 (`check_repos` reads every pushed `afk/` worktree as unpushed,
because `worktree add -b … origin/main` sets that as the upstream). W7 was rewritten to be done from any
machine, due 2026-09-28, with the merge order; NB1's cleanup is workspace W13. Queue 2–3 (B76, B61) are
marked blocked by W7.

## 2026-09-27 — v1.65.0: cairn is also a Cursor plugin (B57); an above-tier item now waits

The plugin directory is now also a Cursor plugin, so the three hand-written Cursor skill pairs,
which matched none of each other, are retired (D40–D42). It was tested live in Cursor 3.19.13 on a
work laptop, in a throwaway project, over two chats. Tests: `run_tests.py` passed 32 files. The leak test caught one of the new fixtures (fixed), and three files timed out on a loaded machine. All four were rerun alone and pass.
- **One source, generated artefacts.** `.cursor-plugin/plugin.json` points Cursor at `cursor/…`
  only. `tools/build_cursor.py` generates `cursor/rules/cairn.mdc` (always applied) from
  `rules/CLAUDE.md` plus `cursor/preamble.md`, the one Cursor-specific text and its substitution
  table. The skills `cairn-orient`, `cairn-next` and `cairn-wrap` point at the Claude
  `SKILL.md`s. The repo root has `.cursor-plugin/marketplace.json`.
- **Hooks under Cursor** (`cursor/hooks.json`): item-open marker, other-repo recorder, exit
  breadcrumb, staged-diff guard (as a `deny` answer), and the orientation as `additional_context`.
  `hooks/harness.py` reshapes Cursor payloads into Claude's. Under Cursor, `stop` never speaks,
  because Cursor would submit it as a new prompt.
- **What the live test measured (D44), and fixed.**
  - Cursor runs hooks through Windows PowerShell 5.1, so the first command form (`python … || python3 …`) died on a parse error; they now use `sh run.sh`.
  - The payload arrives behind a UTF-8 byte-order mark, which every hook's `json.loads` rejected; stdin is now read `utf-8-sig`. This is also why Cursor's import of the Claude plugin had been running on `{}`.
  - `cwd` is empty and workspace roots arrive as `/C:/…`, so the guard allowed an unread commit; it now uses `CURSOR_PROJECT_DIR`.
  - A Cursor window launched from a Claude session inherits its session id; Cursor processes now ignore it.
  - `sessionStart` fired in one chat and not in the other, so the rule also invokes `cairn-orient`.
- **Verified live:** the queue and the due watch relayed first; `do 2` stamped the item marker; closing the chat left the breadcrumb with nothing auto-continuing. The guard fix was verified by replaying Cursor's logged payloads.
- **Not yet:** the recorder misses relative shell paths (B82, both harnesses); `rename_chat` was not available to the agent (it fell back to a copy block); the receipt reads `CAIRN UNKNOWN` in Cursor (B83). All of these are in `cursor/gaps.md`.
- **Drift (D41).** `hooks/cursor_drift.py` gives one warn-only line each for: a Cursor/Claude version mismatch, leftover hand-written skills, a Claude-format cairn in Cursor's cache (it names the folder), and a stale generated rule. A change in Cursor's version or built-in skills prints a pointer at `cursor/gaps.md`'s probes. `tools/test_cursor_build.py` keeps the two manifests in lockstep.
- **Rules.** `AFK` runs in Claude Code and `HITL` in either, with no harness field (D43). Running ABOVE an item's tier now names the cheaper tier and waits, unless the item is one reply or one small edit; a model off the scale is asked about, never ranked (D45). Both changes are in `rules/CLAUDE.md` and `skills/next` step 6.
- **On the test laptop:** the leftover 1.53.4 import cache, its marketplace clone and the pre-cairn `~/.cursor/skills/{next,wrap}` were moved to a dated backup folder. The hub copies and NB5 went to the hub's `INBOX.md`. B79–B83 filed from the plan.

## 2026-09-26 — B70 closed: the plan for unattended runs in the coming weeks is approved

No version bump. The plan is in the private config store, because it holds
personal schedule detail. The public repo carries only the neutral parts: D39's `afk/` branch-and-PR model
and the `.claude/settings.json` rules (v1.64.0).
- **The work account can't use cloud routines.** Its GitHub access for cloud sessions is switched off by the
  organisation (the schedule tool reported "GitHub isn't connected", and the claude.ai/code GitHub sign-in
  doesn't appear for that account). So every work-account firing runs as a local scheduled task on the
  always-on office machine, and a local run that tries to push `main` stalls on D39's `ask` rules. That
  removes the open question of whether cloud routines honour `ask`.
- **The work repos had AFK work after all:** the first count saw 0 because it counted only items already
  marked `AFK`. `bsr-tools`' 40 open items were judged in this session (6 AFK), and the user pushed the result.
- **Watches:** W5 (the first firing, 2026-09-30) and W6 (review the `afk/` PRs, 2026-10-20) here; the
  office-machine setup day in the work hub; the private-account setup in the personal hub.
- **Queue refilled** with B76 (model labels name the tier) and B61 (README auto-update), both AFK.

## 2026-09-26 — v1.64.0: no baseline reads `CAIRN UNKNOWN`; `measure_context` confirmed tiktoken-free

Queue items 2 and 3 ran as background worktree lanes inside B70's planning session, so no second
session was needed. Each was reviewed against its diff and cherry-picked onto `main`. Dossiers:
`docs/review/archive/2026-09-26-1139-lane-b10.md` and `…-lane-b23.md`. `run_tests.py` 33/33 pass.
- **B10 closed: with no usable baseline, `verdict()` returns `UNKNOWN` before anything else** (D38).
  The filed `--resume` shape already read `UNKNOWN` at v1.63.0, but two holes remained. A stale
  `.last_wrap` on its own still read `OPEN`, under a note saying "hence UNKNOWN rather than OPEN". A
  baseline file with no snapshot counted as a baseline, which read `SET` on one fixture. The new
  `_usable()` gate needs a `files` map and a stamp time. Gaps that can be measured without a baseline
  stay in the reasons, labelled as current state. `--check` now agrees with `archive_guard` (D36), and
  `test_archive_guard.py` §4 moved from `OPEN` to `UNKNOWN`; the guard's decisions are unchanged. The
  docs that overstated the old guarantee were corrected in the same release.
- **B23 closed as bookkeeping:** the tiktoken guard, the labelled bytes/4 fallback and their test were
  already there at `init: cairn v1.56.0`, so the backlog entry had fallen behind the code. One test was
  tightened: the install hint prints exactly once. README Prerequisites now calls `tiktoken`
  optional. B24's body notes it is unblocked.
- **Filed B73**, from the user's request: offer "do N also runs M" when queued AFK items don't
  overlap on files. **Filed B74**: the orientation should print the weekly reset and the runnable AFK
  count (a B70 decision: file it, don't build it yet).
- **B69 closed: unattended runs no longer depend on a permission mode** (D39). A committed
  `.claude/settings.json` allows exactly what a batch needs, **asks** before every main-reaching push and
  `sync_backlog.py` (an unattended run stalls; an attended one approves once, which was his choice over `deny`),
  and denies merges, `gh repo`/`gh api` writes and hard resets to origin. Unattended firings push one
  `afk/<date>-<nn>-<Bnn>-<slug>` branch and PR per item. `running-a-batch.md` gains a network preflight and
  the `afk/` section. New test: `test_settings_rules.py`. Whether a cloud routine honours `ask` is unverified;
  the cloud dry run decides.
- **Filed B76** (model labels are pinned to version strings, so `Opus 5.5` reads as "no model") and **B77**
  (a stronger guard on `main`: branch protection, which routines refuse to push past, and a push-guard hook).
- **Filed B75:** the test runner's leak detector blames a test for a state dir that a concurrent session
  created. It failed one run during this session's lanes.

## 2026-09-26 — W5: overnight wave 1 reviewed and pushed; wave 2 never ran

No version bump. This is the review of v1.63.0 below.
- **Wave 1 reviewed against its diffs.** Lanes A (B63+B26), B (B59), C (B64) and the bookkeeping
  commit all hold. Re-verified on NB1: `run_tests.py` 33/33 pass. `check_install.py` shows the
  block digest line. `run.sh` refuses `../` and non-`hooks/`/`tools/` paths. `archive_guard.py`
  agrees with `wrap_receipt --check` (`NOT DUE`, so it allows). `session_orientation --check` is OK.
  Pushed, and the backlog synced.
- **Wave 2 (05:00) failed on its first model call** with `ECONNREFUSED`. NB1's API traffic goes
  through a proxy reachable only on VPN, and the VPN had dropped. It did no work. The machine-specific
  half is the `workspace` hub's W11.
- **Queued B70 (the October token plan) as item 1.** Its full brief is in the private config store,
  because the first public versions carried personal schedule detail. Those versions are still in
  public history (commits `5d2cd6a`–`cfec2f7`, and #68's edit history); whether to purge them is D37.
  Purging means a force-push and deleting the issue, both his to do or approve.
- **Sync bug found:** B71's `## 1.` sub-headings were parsed as items and filed as #70 and #71 (now
  closed as not planned). Repaired by hand; the fix is B72.
- **Filed B69**, the backlog item wave 2 was meant to file. Scheduled tasks start in Manual; fix it
  with allow and deny rules in `.claude/settings.json`. It now also asks for a network preflight
  in `running-a-batch.md`.

## 2026-09-26 — v1.63.0: rules blocks never roll back, skill commands resolve, the archive is guarded

Overnight lane batch, wave 1: four items in three lanes, each committed separately and **not pushed**.
Dossiers are in `docs/review/lane-{a,b,c}-2026-09-26.md`, and the handover is
`docs/review/archive/2026-09-26-0019-overnight-handover.md`.

- **B63 (D33).** When the installed rules block is newer, `install_rules` refuses: it writes nothing,
  keeps no backup, and prints one line naming both versions and the update command. The version parser
  is shared through `version_drift.compare_versions`. `check_install.py` flags a newer block, where a
  restart no longer resyncs. This only protects machines once they run v1.63.0; an older installer
  still downgrades.
- **B26 (D34).** The change line now reports `+A −R ~C lines`, up to three touched headings, and the
  exact `git diff --no-index` against the backup. The silent path computes nothing. `check_install.py`
  prints a digest of the installed block.
- **B59 (D35).** 20 call sites in the skills and rules now use `sh "<root>/hooks/run.sh" …`, where
  `<root>` is two directories above the skill's base directory. `run.sh` also runs `tools/…` files.
  The always-loaded rules grew by about 189 bytes (bytes/4, since tiktoken is absent).
- **B64 (D36).** A new `PreToolUse` `archive_guard.py` refuses an agent's self-archive while the
  verdict is `CAIRN OPEN`, including commits made after a `SET`. It fails open on everything else. It
  does not see a sidebar archive.

**Verified.** Full suite 33/33 with no state-dir leak. On a scratch copy of the live `CLAUDE.md`, a
same-version edit printed the summary, the re-run was silent, and a `v9.9.9` block was refused with
the file byte-identical and no backup. Lane B ran the rewritten lines with `CLAUDE_PLUGIN_ROOT` unset
in Git Bash and WSL Ubuntu, where there is no `python`. Filed: B66 (two remedies are wrong after B63),
B67 (`next-id` has two readings), and B68 (the old command form in docs).

## 2026-09-25 — D29 and D30 answered; B63 filed and queued first

No version change and no code change. This entry covers two commits from a session that didn't wrap.

- **D29: backlog ids are integers only.** An item that is split takes the next `next-id` and names
  its parent in its body. **D30: one D-number sequence per repo**, shared by open and answered
  decisions. Both rows are in `docs/decisions.md`. Both entries left `NEXT.md`'s Decisions list, and
  B16's open questions now carry the answers.
- **B63 filed.** On NB1 a v1.60.0 installer rewrote a v1.62.0 rules block, and the hook reported it
  as an update. `_install_block` never checks which direction a change goes. `next-id` also moved
  from 62 to 64, because filing B62 had left it behind.
- **This wrap queued B63 as item 1**, with a brief at `briefs/rules-block-downgrade.md`. The
  downgrade is harmless only while the rules body is unchanged, and B59 (now item 2) changes it.

## 2026-09-25 — v1.62.0: `install_rules` can no longer eat the user's own text

Queue item 1, B25. Before this fix, the managed block in `~/.claude/CLAUDE.md` started at the
first `<!-- reentry:begin` found anywhere in the file. A note above the block that quoted the
marker therefore became the block's start, and the next update silently replaced everything from
there to the real END. The only backup was one rolling copy, overwritten on every update.

Now the header must be a whole line with a version that closes on the same line, and the END
marker must be a whole line too. The installer refuses, and says so every session, on a
lookalike with no real block, two real headers, or a header with no END. The header is now one
line, `<!-- reentry:begin vX -->`. The legacy three-line header is still recognised, so installed
machines update. Backups are `CLAUDE.md.bak-reentry-install-v<outgoing>-<digest>`, one per
distinct state and never pruned. The old fixed-name backup is left alone. D32 records the
rejected options.

**Verified.** New `test_install_rules.py` (the module had no test file): 47 checks, all pass,
and it fails against v1.61.0 on the B25 case. Full suite: 31/31, no state-dir leak. By hand, on a
scratch copy of the live `CLAUDE.md` with a lookalike prepended: user text kept, the text below
the block byte-identical, the backup equal to the original, and the second run silent. The first
full-suite run caught the header pattern being stricter than the brief (it refused a one-line
header with words before `-->`); that was fixed.

## 2026-09-25 — v1.61.0: the hooks find Python on Linux

Queue item 1. Every hook in `hooks.json` ran bare `python`, which stock Ubuntu/Debian doesn't
have. A Linux install showed the plugin as enabled, and no hook ever started. All six commands
now go through a new POSIX shim, `hooks/run.sh`. It picks `$CAIRN_PYTHON`, then on Windows
`python`/`py -3`/`python3` (the old behaviour first), and elsewhere `python3`/`python`. When it
finds none, it says so: the first time the plugin can report that. D31 records why, and what was
rejected.

**Verified.** `test_hook_launcher.py` passes 23/23 against fake interpreters, covering interpreter
choice, pass-through of args, stdin and exit code 2, the no-Python warning, and a guard that
every `hooks.json` command routes through `run.sh`. On stock Ubuntu 24.04 (WSL on NB1, no
`python`), the old command exits 127. The new one wrote all five global files into a throwaway
HOME. On Windows the orientation output is byte-identical, and PostToolUse costs +68 ms (472 to
540 ms). `measure_context.py` now runs hooks in Git Bash/`sh` rather than cmd.exe, which couldn't
start the new command. The README states the Python and Git-for-Windows prerequisites.

Full suite: 28/30 on the first run. `test_payload_clean` caught a machine name in the new files,
and `test_git_encoding` caught a v1.60.0 defect, `staged_review_guard._run` decoding git output
with the locale codec. Both were fixed here and re-run individually, and both pass.

Not fixed: skills still say bare `python` (B59). Native Windows without Git Bash stops running
hooks (B60, the accepted cost).

## 2026-09-23 — the private backlog triaged in; the private source repo frozen

Queue item 2. All 60 items in the private repo's backlog were read in full, and each was closed there
with a pointer to where it went. **48 migrated here as B10–B57**, rewritten to drop employer,
server, machine and medical names while keeping every measurement. Two more (the old B139 and B133)
were the same defect as B9 and were merged into it. Five were closed as shipped, answered, done or
superseded; five that are about the operator's own setup went to `workspace` `INBOX.md`; and one
(the Graphify test) went to `bsr-tools` `INBOX.md`. The first keyword estimate was 25 migrate / 30
stay. Reading the items showed most private names were in the evidence, not the subject.

The private queue's Cursor adapter is now queue item 2 (B57). Its 640-line requirements report is in
`docs/cursor-adapter-requirements.md`, pseudonymised, with two stale rows fixed. Three publishable
briefs came across cleaned (B25, B26, B27). New here: decisions D29 and D30 (id rules), watches
W2–W4 (original `added` dates kept), and `docs/decisions.md` D27 (copied) and D28 (this copy is
now the writer). The sync filed #8–#57. All 60 private issues are closed, the private `NEXT.md` is
empty and frozen, and **this machine's clone is deleted** after an ask. It was checked `0 0`, with
no stashes and only disposable ignored files. The NB1 and DeepThought clones are `workspace` W9 and
W6. Private-name check: a scanner run over the added lines, fed the private-names file, found 0 hits
after one fix. It caught 8 of 8 on a control file first.

## 2026-09-23 — v1.60.0: the new guard had a hole in the only case it was written for

**`staged_review_guard` shipped an hour earlier with seven passing tests and would have caught
nothing.** It resolved the repository from the SESSION's cwd, honouring `git -C <path>` but not
`cd <path> && git …` — and `cd` is the ordinary shape for touching a second repo. So a commit into
any repo other than the session's own was evaluated against the session's repo, found "nothing
staged", and allowed. **The defect that prompted the guard was a commit into `workspace` from a
`bsr-tools` session**, reached by exactly that `cd`, so the guard was blind to its own motivating
incident.

**It passed its tests because they were written the same way the code was.** Every case ran with
`cwd` set to the target repo, which is the one arrangement that hides the bug. It was found within
minutes of a real session loading it, by running it against live `cd`-style commands rather than
against a fixture — the first thing `NEXT.md` W1 asked for, and the reason that watch existed.

**Also fixed: the guard fired on any command that merely CONTAINED the words.** Matching was
against raw command text, so a heredoc, a `grep` pattern or a JSON test payload mentioning the two
verbs was refused — which made the guard's own test script unrunnable, and then blocked the commit
of this very changelog entry. Git verbs now only count at a command position (start of string, or
after `;`, `&&`, `||`, `|`, a newline, `then` or `do`).

**Known and accepted:** bootstrapping a fresh repo (`git init && git add . && git commit`) is still refused,
because it is genuinely a stage-and-commit in one call. The workaround is to split it, and no
exception was added — a carve-out written by the session that wrote the rule is how guards rot.

**VERIFIED LIVE, same day, on a restarted session running v1.60.0** — six shapes, each a real Bash
call through Claude Code's own `PreToolUse` plumbing rather than a fixture:

| shape | result |
|---|---|
| fresh-repo bootstrap, stage + commit in one call | refused (by design) |
| `cd <repo> && git commit`, staged but diff unread | **refused, and it named the staged path** |
| `git diff --cached` | allowed |
| commit after reading the diff | allowed, commit landed |
| prose merely mentioning the two verbs | allowed |
| `--stat` read, then commit | **refused** |

The second row is the v1.60.0 fix and the fifth is the false positive, both confirmed against the
live hook. The last row is the original 2026-09-23 defect's exact shape: a `--stat` glanced at and
a commit made anyway. It is now impossible. `NEXT.md` W1 is closed.

**The lesson is about the test, not the code.** A hook cannot be exercised by the session that
writes it, so "tested" meant "tested as a standalone script against payloads I invented". That is
weaker evidence than it reads as, and the gap between the two was a whole class of commit.
## 2026-09-23 — v1.59.0: the `NEXT.md` re-read rule was never about `NEXT.md`

**`/cairn:wrap` has always said "RE-READ `NEXT.md` FROM DISK FIRST, never from your context",** and
the reason it gives — several sessions run at once, so your copy can be hours stale — is a fact
about the SESSION, not about that file. It was only ever enforced on one file.

**So a session obeyed it perfectly and was wrong about everything else.** 2026-09-23: it re-read
`NEXT.md` at every wrap, then told the user `MR !5` was open and still needed merging. It had been
merged hours earlier by another machine. One `glab mr view` would have said so. The same session
described a queue from a branch that had been superseded, and a second machine independently
reported a two-week-old `QUEUE.md` as current.

**The rule now covers any external state a session asserts** — an MR or PR, an issue, a branch, a
remote, what another machine pushed — with the tell to watch for: you are about to describe
something from memory *because you did the work earlier and remember the answer*.

**Rejected: a boundary on session length.** The obvious reading of that incident is that the
session ran too long and should have been forced to stop after its first `CAIRN SET` — a
`PostToolUse` hook refusing to let a wrapped session keep working. It was proposed and the user
rejected it, correctly: nearly everything of value that day was found *after* a wrap and *because*
context had accumulated — an unauthenticated-API-surface record, a backlog item, a `glab` install,
the MR itself, and this plugin's two newest rules. A boundary would have cut each of those at the
seam and called it hygiene. **Duration was never the defect; asserting stale state was**, and the
two are easy to confuse because they co-occur. His question, which settled it: *"would those issues
have been raised or found in a new session?"*
## 2026-09-23 — v1.58.0: a pathspec is not a review

**`git add <file>` obeyed the rule and committed someone else's work anyway.** The rule said
*"stage with explicit pathspecs, never `git add .`"*, and a session on 2026-09-23 did exactly that
— `git add INBOX.md` — sweeping in six bullets the nightly divergence scan had appended to that
file, under a commit message describing only the one line the session wrote.

**The rule governs FILES and assumes a named file is entirely yours.** That is false for anything a
background process appends to: a capture inbox, a generated report, a scan log. No wording about
pathspecs could have caught it, so the rule now requires reading `git diff -- <path>` **before**
staging, forbids staging and committing in one shell call, and says plainly that a `--cached
--stat` count you cannot account for is a defect rather than a curiosity.

**The check already existed and was skipped, which is why this also ships a hook.**
`git diff --cached --stat` printed *"7 insertions"* for a one-line change; it was read, noted as
odd, and committed regardless. `hooks/staged_review_guard.py` (`PreToolUse`, `Bash`) makes the
existing check non-optional rather than adding a new one. It refuses two shapes: a command that
stages *and* commits, and a `git commit` where nothing has read the staged diff since it was
staged. `--stat` does not count as reading it — that was the actual failure. Refusals name the
staged paths and say to commit foreign changes separately or unstage them.

**Failure posture is allow.** Unparseable input, no repo, no readable state dir, any exception:
exit 0. The stage-and-commit check deliberately runs *before* any state lookup, so it still fires
when the state dir cannot be read — the moment a guard is most likely to be silently doing nothing.
A `--amend` with an empty index passes; a 15-minute TTL keeps a stale read from authorising a much
later commit.

**What it does NOT do: anything about the remote.** It cannot tell you `origin` has moved, or that
you are committing onto a merged branch. That gap is real and is tracked separately — the
orientation's divergence banner compares against `@{u}`, so a merged, abandoned branch reads as
perfectly in sync while the default branch has moved on.
## 2026-09-18 — v1.57.0: a wrap receipt can no longer cry wolf about where you stood

**`CAIRN UNKNOWN`, a fourth verdict.** `verdict()` returned `OPEN` for two opposite states: a
required step measured *not to have run*, and one that *could not be measured*. Receipt
`9274cfbf13da` (2026-09-14) read `CAIRN OPEN` on a wrap that had written a 19-line CHANGELOG entry,
rewritten `NEXT.md`, committed `e415fb2` and pushed to `0 0` — the same token a skipped changelog
produces. `skipped` is now tested before `unverifiable`, so a wrap that is both still reads `OPEN`
and `UNKNOWN` cannot become a soft landing for an incomplete one. `UNKNOWN` records a receipt with
a real, verifiable id; refusing to record was rejected, because the id is the whole reason the
token is evidence.

**And the cause is prevented, not just reported.** `SessionStart` in a directory with no `NEXT.md`
— a parent folder full of repos, the shape this was filed on — now stamps a session-start baseline
for each immediate child that is a git repo carrying its own `NEXT.md`, so a wrap of that child
earns the same verdict it would have from inside it. Same opt-in gate, and same security boundary,
as `repo_sweep.sibling_repos()`: a clone with no `NEXT.md` is never reached. Measured on the real
`~/Projects`: 12 opted-in children, 881 ms, paid only by a session start that prints no orientation
anyway. An ordinary session in a real project still stamps exactly one baseline and pays nothing.
Siblings are deliberately not covered — that would put the cost on every session — and fall to
`UNKNOWN`.

**The printed note named the wrong cause.** It asserted *"the baseline is keyed to the session id,
which a plain terminal does not have"* for every missing baseline, which is false of an in-session
wrap run from a parent directory and sent the reader after the wrong remedy. It now reads the
session id and distinguishes the two.

Closes `BACKLOG.md` B2 (issue `#2`), queue item 2. Rationale in `docs/decisions.md` D26; the
incident record is in `plugins/cairn/skills/wrap/references/incidents.md`. `rules/CLAUDE.md`,
`skills/wrap/SKILL.md`, `docs/guide.md` and `docs/design-notes.md` all state the fourth verdict and
that `UNKNOWN` must never be relayed as `OPEN`. 29/29 test files pass; the new section 11 of
`test_wrap_receipt.py` fails against the pre-fix code, verified.

## 2026-09-16 — `.gitattributes` normalizes line endings to LF

Added `.gitattributes` (`* text=auto eol=lf`) so a WSL checkout of this Windows-authored repo
stops reading all 87 tracked files as modified. `git add --renormalize .` staged nothing — the
index already held LF throughout, so the fix is the rule going forward, not a rewrite of history.
No `.bat`/`.ps1`/`.cmd` files are tracked here, so no CRLF exception was needed. Unblocks a
Linux-side commit for item 1 (the hook interpreter fix).

## 2026-09-14 — two defects found installing v1.56.0 on a second machine

First install of the published plugin into a Linux environment (`SBOLE-NB5`, WSL). It failed
silently, and nothing in the plugin could say so.

**The interpreter.** All five hooks in `hooks.json` invoke bare `python`, which stock
Ubuntu/Debian does not have, so every hook fails to start. `session_orientation.py` never runs and
none of the five global files are written — while `claude plugin list` reports the plugin enabled
and the skills load normally. The plugin cannot self-report it: the hook that would warn is the
hook that cannot run. `python3` is not the fix; no interpreter name is common to all three
platforms. Queued; brief in `briefs/cross-platform-hook-interpreter.md`.

**Line endings.** No `.gitattributes` and `core.autocrlf` unset, so the Windows checkout read from
WSL shows 87 files and 25,751 changed lines — all CRLF, no content. `git status` cannot tell real
work from noise there. Queued; brief in `briefs/gitattributes-eol-normalization.md`.

Neither is fixed here. `SBOLE-NB5` carries a local `python -> python3` symlink as a workaround
only; `B1`/`W1` carry the same for `SBOLE-NB1` after its first pull. `DeepThought` has no WSL and
is unaffected. No plugin code changed, so no version bump.

## 2026-09-09 (latest) — v1.56.0: seeded

**This repo begins at v1.56.0, not at v0.1.0, and the history before it is deliberately absent.**
The plugin was built over 150+ commits in a private repo. Sixteen of those commits name an
employer's internal git host and three name personal information, so a public clone or fork
would carry both forever. A `git filter-repo` rewrite was considered and rejected: one missed
string is permanent, and a fresh `git init` is *provably* clean rather than carefully clean. The
full reasoning, including what was rejected, is `docs/decisions.md` D1.

**What that costs, stated plainly:** the reasons behind the design are in `docs/decisions.md` and
the incidents behind individual rules are in `plugins/cairn/skills/*/references/incidents.md`, but
the commit-by-commit record of how it got here is not public and will not become public.

**What arrived:** the plugin payload (`plugins/cairn/`, 74 files), the marketplace manifest,
`README.md`, `LICENSE`, and five documents — `docs/guide.md`, `docs/design-notes.md`,
`docs/file-formats.md`, `docs/running-a-batch.md` and `docs/decisions.md`. Nothing else. The file
list was explicit rather than a wildcard, and the payload was copied by `git ls-files` so no cache
or ignored file could travel.

**Verified before the first commit**, in this directory: `test_payload_clean.py` ALL PASS over both
file sets, with the private pattern list loaded from outside the repo; `run_tests.py` 29/29;
`check_leak_coverage.py` 0 LEAK; `fence_check.py` clean on the three working files.

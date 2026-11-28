# BACKLOG — cairn
<!-- next-id: 157 -->

Everything worth doing that is NOT in `NEXT.md`'s Queue. Unbounded and unordered —
the ordering that matters lives in the Queue, which is capped at 5 and refilled from here.

Items marked `queued` are on the Queue right now and stay listed here until the work lands.
Where the repo has GitHub Issues, `tools/sync_backlog.py` mirrors this file to them; the
file is the writer and Issues is the copy that survives a lost machine.

## B140. `wrap_receipt.py` `orientation_line()` reports a legitimate `NOT DUE` wrap as unfinished
`Opus` · effort `high` · `HITL/Plan` · added `2026-11-28` · issue `#189` · queued
Found by the B38 brief (docs/briefs/B38-afk-ready.md), confirmed by reading the code, NOT tested. In `plugins/cairn/hooks/wrap_receipt.py` `orientation_line()` (around line 1142), `if state != "SET":` returns "the previous session did not record a completed wrap" for a last verdict of `NOT DUE`. A session that correctly had nothing to wrap therefore looks unfinished at the next session start, which is the false alarm the user cannot hold an explanation for. Next step: reproduce with a recorded `NOT DUE` receipt, then decide whether `NOT DUE` is treated like `SET` there.

## B142. Old `agent-reentry` ids are still cited for different items; the user category has two names
`Sonnet` · effort `medium` · `AFK/Auto` · added `2026-11-28` · issue `#191`
Ids from the old `agent-reentry` numbering still sit in this repo and now name other items. "B38" in `plugins/cairn/hooks/issue_host.py` (lines 206, 244, 260) and `plugins/cairn/tools/check_install.py` (line 207) means the old gh-not-on-PATH fix, not this repo's B38 (evening wrap driver). "B62" in `plugins/cairn/hooks/wrap_receipt.py` (lines 35-36) and `plugins/cairn/skills/wrap/references/incidents.md`, and "B63" in `docs/decisions.md` D33 (also `check_install.py` lines 78, 371, 374), likewise. Fix: qualify each as `agent-reentry Bn` or repoint it. Also: the user category is called `yours` in `docs/file-formats.md` (line 191) but `user` everywhere else; pick one. Found by the 2026-11-28 batch review.

## B139. `log_mistake`: a tool that prepends one entry to `~/.claude/MISTAKES.md`, so no agent reads the file to learn its format
`Sonnet` · effort `medium` · `AFK/Auto` · added `2026-11-27` · issue `#192`
Raised 2026-11-27 by the session that swapped Sheldon's read block for a write block (see B138). Agents keep running `head -30 ~/.claude/MISTAKES.md` before adding an entry, to see the format and to put the entry at the top. That costs tokens every time and, under a read block, a permission prompt that holds the task up (his words that day: a permission that waits for him "can hold a task up"). With the write block the Edit tool can no longer change `MISTAKES.md` at all (it is outside every working directory, `outsideWritesBlocked`), so wrap step 6a's "append at the TOP" now fails with Edit. A shell write is the only route left.

**Do:** add `plugins/cairn/tools/log_mistake.py`: one call, arguments in, one entry out, the file never read by the agent:
`log_mistake.py --repo <name> --who agent|sheldon|process --what "<what went wrong>" --lesson "<lesson>" [--date YYYY-MM-DD] [--machine <id>]`
- Prepends the entry directly above the first existing `## ` entry (newest first). If there is no `## ` entry yet, append after the header. If the file is missing, create it with the standard header; the header text is what the plugin already writes on a fresh machine, so reuse that code, do not copy it.
- Honours `CLAUDE_CONFIG_DIR` (default `~/.claude`), same as wrap step 6a.
- Date defaults to today. The existing format has no machine slot, so record `--machine` only when passed, as the last words of the entry (decide in the build, say which in the CHANGELOG).
- Writes atomically (temp file in the same folder, then replace), re-reading the file immediately before the write, so two sessions logging at once cannot lose an entry.
- Prints the heading line it wrote, nothing else. Non-zero exit with a one-line reason on a bad `--who` or an empty `--what`.

**The exact format** (measured 2026-11-27 from the top of `~/.claude/MISTAKES.md`; it is looser than the wrap skill's own example, which shows two lines and no Lesson):

```
## 2026-11-27 -- workspace -- agent
<one paragraph, one line, no wrapping: what went wrong, plainly, 2 to 4 sentences.> **Lesson:** <one or two sentences: what changes next time.>
```

- Heading is `## YYYY-MM-DD -- <repo> -- <agent|sheldon|process>`. The wrap skill's text says `user` for the second category, but the file's own header and every entry use `sheldon`. The tool accepts `sheldon` and rejects `user`, or maps `user` to `sheldon` (pick one, say so in the CHANGELOG, and fix the skill text).
- One blank line before the heading, one paragraph body, one blank line after. Older entries vary (some have no Lesson, one has a blank line after the heading, `process` entries sometimes say `Pattern:`); the tool always writes the form above.
- File header (do not touch): `# Mistakes`, then a paragraph, then `Categories: **agent** ..., **sheldon** ..., **process** ...`.

**In the same change:**
1. `skills/wrap/SKILL.md` step 6a: replace the format description and example with "run `log_mistake.py` with these arguments, one call; never read or edit the file". Keep the category definitions and the "skip silently if nothing went wrong" sentence.
2. `rules/CLAUDE.md`, the `MISTAKES.md` bullet: say to log with the tool the moment a mistake is caught, and that no agent reads the file to learn the format.
3. Rebuild the Cursor rule (`tools/build_cursor.py`, `cairn.mdc`) and check `test_cursor_build.py`. Grep `skills/next/SKILL.md` and both `references/incidents.md` for any other place that sends an agent to open the file for its format.
4. Incident row: the write-block swap left Edit unable to write the file; the tool is the fix.
5. `test_log_mistake.py`, in a temp dir, never the real file: fresh file; existing file (new entry lands above the previous top entry, the rest byte-identical); missing file; bad `--who`; `CLAUDE_CONFIG_DIR` override; a Windows path.

**Tie to B138:** the guard must not ask for this tool. The tool writes through Python, so the command text is `python3 .../log_mistake.py ...` with no outside path in a write position, and no exemption is needed; B138's tests should prove that. The tool is useful without B138, because it removes the read.

**Verified vs not:** the file's top entries and wrap step 6a were read 2026-11-27. Nothing was built or run. Not checked: whether any other plugin or skill also writes the file.

## B138. A guard hook for shell writes outside the working directory, now that the read block is gone
`Opus` · effort `high` · `AFK/Auto` · added `2026-11-27` · issue `#193` · queued
Raised 2026-11-27 by the session that swapped Claude Code's read block for a write block. Measured on NB5, Claude Code 2.1.330. Sheldon changed `~/.claude/settings.json` from `"blockReadsOutsideWorkingDirectories": true` to `"blockWritesOutsideWorkingDirectories": true`, because 15 of 15 permission prompts in his start-day routine came from the read block, and at least 10 of those were compound commands that never left the folder (pipes through `sed`/`awk`/`sort`, a python heredoc, a `.ps1` script, `$env:` paths). A fresh-session test in auto mode then showed:
- reads outside the folder run unasked (intended);
- the Write tool into a sibling repo is refused (`outsideWritesBlocked`);
- a shell redirect (`echo ... > /c/Users/SheldonBole/Projects/octopod/x.txt`) **ran unasked**, approved only by the auto-mode classifier.

So the read block had been the only guard on shell writes into sibling repos, and the swap removed it. He chose to keep the swap and have cairn add a guard. Decision record in his `workspace` repo, `docs/decisions.md`: 2026-11-27 (the swap) and 2026-11-07 (option c). NB1 gets the same swap on Tuesday 2026-12-01, so the guard should land before then if possible.

**Ask:** a PreToolUse hook on `Bash` and `PowerShell` that **asks** (permission decision `ask`, never `deny`) when a command writes outside the session's working directory and its `additionalDirectories`. Plain reads must never ask: that is the whole point of the swap. Precedent for the hook shape and launcher: `plugins/cairn/hooks/staged_review_guard.py` (same event, same `run.sh` launcher). Read it and its test first. Reuse its input parsing and its "return before doing any work unless the command matches" shape, because B137 measured these per-call hooks at about 2s each on Windows.

**Write shapes to detect** (an outside path must appear as the target):
- redirects `>`, `>>`, `2>`, `&>`, `>|` (not `>&2`, `2>&1`, `/dev/null`, `NUL`);
- `tee`, `tee -a`, `dd of=`;
- `cp`, `mv`, `rm`, `rmdir`, `mkdir`, `touch`, `ln`, `install`, `chmod`, `truncate`, `sed -i`, `perl -i`, and the destination of `rsync`/`robocopy`;
- `git -C <other repo>` (and `--git-dir`/`--work-tree`) with a write verb: `add`, `commit`, `checkout`, `switch`, `reset`, `restore`, `merge`, `rebase`, `cherry-pick`, `stash`, `clean`, `push`, `pull`, `fetch`, `branch -d/-D`, `tag`; and `cd <other repo> && git <write verb>` (a `cd` re-roots the whole session);
- `wsl cp`/`wsl mv`/`wsl sh -c` with a redirect, and paths under `/mnt/c/...`;
- PowerShell: `Out-File`, `Set-Content`, `Add-Content`, `Copy-Item`, `Move-Item`, `Remove-Item`, `New-Item`, `Rename-Item`, `Clear-Content`, `Tee-Object`, their aliases (`sc`, `ac`, `cp`, `copy`, `mv`, `move`, `rm`, `del`, `ni`, `ri`), the `>`/`>>` operators, and `[IO.File]::Write*`;
- `python`/`node` one-liners and heredocs are not parsed, except when an outside path literally sits beside an obvious write call (`open(..., 'w')`, `write_text`, `shutil.`, `os.remove`) and that is cheap to see.

**"Outside" means:** the target resolves (after `~`, `$HOME`, `$env:USERPROFILE`, `/c/...` vs `C:\...` vs `/mnt/c/...` normalisation, `..` collapse, case-insensitive on Windows) to somewhere not under the session's working directory or any `additionalDirectories`. Read both from the hook input and `settings.json`/`settings.local.json`; verify what the hook payload actually carries, do not assume. Relative paths resolve against the hook's `cwd`.

**Exempt:** `~/.claude/MISTAKES.md` and `~/.claude/CREDENTIALS.md` (cairn itself tells agents to write both; `CLAUDE_CONFIG_DIR` respected), the session scratchpad and temp directory, `/dev/null` and `NUL`. B139's `log_mistake.py` writes through Python, so its command text has no outside path and needs no special case; add a test that proves it.

**Unknown, decide in the build:** how far a regex can parse compound commands (pipes, `&&`, `;`, subshells, quoting, `$(...)`, heredocs, variables like `$dest`). Rule: when a variable or substitution hides the target, do **not** ask; ask only when an outside path **literally appears** in a write position. A miss falls back to the auto-mode classifier, which is what runs today. Prefer false negatives to false positives: the swap exists because 15 of 15 prompts were noise, and a guard that asks on ordinary commands brings that back. Measure before shipping: run the guard over the last few hundred Bash/PowerShell calls in real transcripts (all projects) and count asks; every ask must be a real outside write. Record the count in the CHANGELOG.

**Other constraints:**
- The ask message names the outside target and the verb, in one line.
- Fail open: any parse error, missing field or exception returns no decision and never blocks work.
- Register in `hooks/hooks.json` beside `staged_review_guard`. Add to the Cursor build only if Cursor reads PreToolUse hooks (check; the unattended safeguards are Claude Code only, per the rules text).
- Check what an AFK firing does with an `ask` decision: an unattended run stalls on it. If AFK needs `deny` instead, that is a separate decision for Sheldon, not made here; state it in the plan.
- `test_shell_write_guard.py`: every verb above in an inside and an outside form, quoting, `~`, `/c/` vs `C:\`, `cd x && git commit`, plain-read pipelines that must stay silent (`sed`, `awk`, `sort`, `python - <<EOF`, a `.ps1` script, `$env:` paths), and the two exempt files.
- After the build, in a fresh session: the same `echo ... > /c/Users/SheldonBole/Projects/octopod/x.txt` must ask, and a `head` of that file must not. Delete the test file afterwards.

**Why it matters:** with the read block gone, only the auto-mode classifier stands between an agent in one repo and a shell write into a sibling repo. He works in several repos at once and cannot hold which agent touched what; the write block closes only the Write/Edit tools. **Related:** B137 (per-call hook cost), B139 (the MISTAKES tool). **Not verified:** nothing was built; every claim about the test is from the 2026-11-27 session's report, not re-run here.

## B131. Old `afk/` branches pile up on origin after their PRs are merged or closed
`Sonnet 5` · effort `medium` · `HITL/Auto` · added `2026-11-09` · issue `#168` · closed `2026-11-29`
**Merged into B157 at the 2026-11-29 triage**; the entry below is copied there.
Seen 2026-11-07: 22 `origin/afk/*` branches while only 6 PRs were open, the oldest from 2026-09-27 (`afk/2026-09-27-99-handover`, `afk/fix-red-tests`, `afk/ubuntu-ci-counts` and the September/October numbered ones). By 2026-11-09 every afk/ PR was merged, so all of them are leftovers. PRs are squash-merged, so `git branch -r --merged` cannot be trusted to say which landed. **Do:** for each branch, look up its PR with `gh pr list --head <branch> --state all`; list merged / closed-unmerged / no PR. Delete the merged ones on his yes (deleting a remote branch is destructive; a closed-unmerged one may hold unlanded work, so name those separately). Then decide whether the firing or the merge should delete the branch itself (GitHub's "automatically delete head branches" setting is one option, his to switch on).

## B130. No notion of a work package: related items scatter, and the refill picks unrelated work before the package is closed
`Opus` · effort `high` · `HITL/Plan` · added `2026-11-05` · issue `#153`
Reported 2026-11-05 by the user, about the previous week: when several related tasks went into the backlog, the agent and cairn steered him to unrelated items instead of closing off the one work package. Cause, as far as the mechanism goes: `BACKLOG.md` is unordered by design, the Queue is capped at 5, and the wrap's refill chooses by judgement with nothing that says "these belong together, finish them first". The case that raised it: a pentest remediation (one external deadline, a retest window, many findings).
Workaround given that day, no code change: file the package as ONE backlog item and ONE Queue slot whose brief is the checklist (one row per sub-task with a status), so "do 1" keeps returning to the package until it is closed. Sub-tasks are not separate backlog items.
To decide here: whether that workaround should simply be the documented rule (cheapest), or whether items get an optional `package:` field that the refill and the orientation respect (pull the rest of an open package before anything else; show "package X: 3 of 7 open" on one line). Rejected so far: GitLab milestones as the grouping, because nothing in cairn reads them, so they would not change what the next session offers. Check against how `sync_backlog.py` maps items to issues before adding a field.

## B129. Release bookkeeping for #139, #140 and #130
`Sonnet 5` · effort `medium` · `HITL/Auto` · added `2026-11-02` · issue `#154` · closed `2026-11-29`
**Closed at the 2026-11-29 triage:** the README `python3` fix landed in the triage wrap, and the rest had already shipped.
**2026-11-28 triage: mostly done.** Both `plugin.json` files are at 1.73.0 and B111 is gone. B116 was removed in the triage commit. The only step left is 3, `python` → `python3` in `README.md` (lines 43 and 205). Do it in the next attended bookkeeping pass, then close this.
Moved here 2026-11-02 from `superbole/claude-inbox` #16 (closed with a pointer to this item), so the 30-minute `claude-inbox-check` stops listing it. Sheldon approved it on 29 Oct. The inbox task refused it then because it pushes to main and was meant for an attended session. **Run it attended, in this checkout on NB5.**

State on 29 Oct: #140 (B111) was squash-merged as `731cb46` and #139 (B9) as `099c10c`, on top of `e63b75a` (v1.68.0). #137 is closed as a duplicate of #136. #139's 4 follow-ups are noted on #109 (B98). Measured 2026-11-02: `plugin.json` is still 1.68.1, there is no v1.69.0 tag, and the checkout is level with origin. B111 no longer has a heading here, so check whether its close already landed. B116 still exists.

1. `git pull --ff-only` on main.
2. `BACKLOG.md`: close B111 (#133). Mark B9 (#56) part-done: `--root` and the root-source line landed in #139, and the rest stays with B98/#109. Remove B116 (#137, a duplicate of B114/#136).
3. `README.md`, around line 204: change `python plugins/cairn/tools/check_install.py` to `python3 plugins/cairn/tools/check_install.py` (`py -3` on Windows), as noted in #130's PR body. Add `README.md` to the `test_skill_calls.py` Section 5 scan if it passes cleanly.
4. CHANGELOG entries for #139 and #140, and bump both `plugin.json` files to 1.69.0. Rebuild `cairn.mdc` if the release step does that. Fold in anything merged since (#143 is the B102 replay PR from 2026-11-02) if its bookkeeping has not landed. Added 2026-11-09: #157 (B9 report root) and #158 (B91 test env) changed the payload and are merged unreleased; their CHANGELOG lines are already in the 2026-11-08 entry, so the release only needs the version.
5. Run the tests, commit, and push to main without force. CI must be green.
6. Run `sync_backlog.py` once so the unnumbered items get issue numbers and #133 closes. If it hangs (#138), stop and check GitHub for duplicates before retrying.

Ask Sheldon before any reset or force-push. **Why it matters:** `workspace` Queue item 4 (idle `claude-inbox-check` sessions) is blocked on this checkout being wrapped.

## B128. A wrap that skips the backlog sync, and does not ask, is unfinished
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-11-02` · issue `#152`
D55. Sheldon, 2026-11-02: a pause is fine, and he must not have to remember to ask for the sync. Claude Code already pauses, because `sync_backlog.py` is an ask rule (D39) and the card appears on its own. Cursor does not read `.claude/settings.json`. The wrap that morning skipped the sync and left a sentence after "good place to stop." He then had to remember the command. **Do:** `wrap_receipt.py` gains a required step. Sync did not run, and the close did not ask, and the verdict cannot look finished. The ask is in the close, before the session can be called done. Yes runs the sync. An AFK run still stops before the sync, same held go-ahead as the push (D39). **Rejected:** porting the ask list into Cursor, and a skill sentence alone (D4, D5: a checklist the agent must remember has already failed). **Checkpoint:** stop at the plan. One receipt step, both harnesses. Cursor has no permission card, so the close is the pause until it does.

## B123. An AFK run's leftover gap goes in the docs and on the issue
`Sonnet 5` · effort `medium` · `HITL/Auto` · added `2026-11-02` · issue `#144`
Sheldon, 2026-11-02, reviewing #143. A gap written only under "What it chose not to do" in the PR body is not recorded. The rule: every gap a firing finds is written into the cairn docs and onto the GitHub or GitLab issue. Today the firing puts it in the dossier (`docs/running-a-batch.md`, the unattended section; the firing prompt at `~/.claude/scheduled-tasks/cairn-afk-firing/SKILL.md` section 6). It cannot edit `BACKLOG.md` or run the sync, so it cannot file the issue. Docs other than `docs/decisions.md` and `README.md` are not shared files, and nothing tells the run to edit them. The attended bookkeeping pass is not required to copy the gap across. #143 was the example. The hyphen case was already B12 and was not mentioned. **Do:** the firing writes the exact doc sentence and the exact issue sentence in the dossier. If the doc is not a shared file, the firing edits it in the same PR. The attended pass writes the issue and is not finished until both exist. The rule lands in `docs/running-a-batch.md` and in the firing prompt. Checkpoint: that prompt is outside the repo, so stop before editing it.

## B124. File the scheduled-review findings that were left for the reviewer
`Opus 5` · effort `high` · `HITL/Auto` · added `2026-11-02` · issue `#145`
Sheldon, 2026-11-02, after merging #143. He asked whether a Cursor cloud agent should harvest findings left in scheduled-review comments. No. D43: cloud agents are not oriented, and this job writes `BACKLOG.md` and issues. An unoriented pass will re-file items that already exist (#118's "session's own project is not checked" is already B108). Read 2026-11-02 from the GitHub API. Use the last word in each thread. No fix was pushed, and the rest was left for the reviewer, on #102, #103, #105, #118, #119, #125, and the fifth review on #126. #125's two holes and #131's doc mismatch were fixed in later commits. #126's later review of `a052c1c` says not to tighten those tests further. #139 leaves "the new first output line breaks positional parsers" open, and a later firing called the same PR looks-right with 2 low findings. #140 and #143 have no review comments. For each leftover, search `BACKLOG.md` and file only the ones with no item. Checkpoint: show that list and stop before adding the items.

## B122. "Did not finish cleanly" fires on commits made on ANOTHER machine, so a user who always wraps still sees it
`Opus` · effort `high` · `HITL/Plan` · added `2026-10-29` · issue `#146` · queued
**Reported 2026-10-29 by Sheldon, on SBOLE-NB5 in `workspace`:** the orientation said *"The last session on this machine didn't finish cleanly: 12 commits since the last wrap"*. He says it happens regularly, it makes him nervous, and he tries never to end a session without a wrap. **Cause (read in `hooks/reentry_state.py` `unwrapped_commits`, line ~431):** the count is `git rev-list <sha in .claude/.last_wrap>..HEAD`. The marker is per machine, but HEAD is the shared branch, so every commit pulled from another machine counts as "unwrapped" here. That day NB1 had committed and pushed (a wrap, plus a scheduled-task change) while NB5 held the older marker, so NB5 reported NB1's wrapped work as an unfinished session. **Not verified:** how many of the 12 were NB1's and how many NB5's own; check with `git log --format='%h %an %s' <marker>..HEAD` against the machine names. **Why it matters:** the warning is the one thing that makes him doubt a clean state, and a user who does everything right sees it anyway, so it stops carrying information. **Decide first:** (a) count only commits this machine made, which needs the machine id in the marker or the commit trailer; (b) count only commits since the marker that are NOT reachable from a wrap commit on any machine, so pulling a wrapped session clears it; (c) when a pull brings in a wrap commit, advance the marker. (b) or (c) is probably right; (a) needs a trailer on every commit. **Out of scope:** the separate "item opened, never wrapped" box, which is measured differently (`hooks/item_open.py`). Touches the same code as `dirty_tree_warning.py:144` and `session_orientation.py:790`, so fix both messages together. **Also holds the louder Stop warning that B44 declined to build (2026-11-08, D56).** Do not make that warning louder until this count stops including the other machine's commits.

**Absorbed B3 (#3) at the 2026-11-29 triage.** Its entry, verbatim:

`reentry_state.unwrapped_commits()` counts `rev-list <.last_wrap>..HEAD`, and `.claude/.last_wrap`
is gitignored — so it only knows wraps made on the machine reading it. A wrap on one machine,
pulled to another, makes the second raise **"THE LAST SESSION DID NOT FINISH CLEANLY — N commits
since the last wrap"** (`session_orientation.py` ~l.709, `dirty_tree_warning.py` ~l.146) about
work that was wrapped properly.

**Observed 2026-09-23, `workspace` on SBOLE-NB5:** 12 commits flagged. NB5's marker said `6b4fdaa`;
NB1 had since wrapped twice (`df5378f`, `323d835`, each with a CHANGELOG entry and a `NEXT.md`
rewrite), and the rest were committed inbox/backlog captures. Reconciling it cost a session's
first round of work and found nothing wrong.

**Proposed fix:** count from the NEWER of the local marker and the newest commit reachable from
HEAD that is wrap-shaped — touches both `CHANGELOG.md` and `NEXT.md`, or subject starts `wrap:`.
`last_commit_is_wrap_shaped()` already sits beside it and only looks at HEAD; generalise it to
"newest such commit" (`git log -1 --format=%H -- CHANGELOG.md` intersected with `NEXT.md`, scoped
by `_scope(root)`).

**Ruled out:**
- **Tracking the marker in git** — every wrap would commit it, and two machines wrapping the same
  day conflict on it. The gitignore is deliberate (`reentry_state.py` docstring).
- **Changing `wrap_receipt.py`** — not needed. The receipt is the verdict and keys to the session
  baseline, not this count; this is only the orientation's nudge. Leave the receipt alone.

**Accepted risk:** a session that commits CHANGELOG + NEXT.md together without running `/cairn:wrap`
reads as wrapped here. That commit IS the substance of a wrap, and the receipt still catches the
missing steps, so the D4 false-wrap failure does not recur through this path.

**Why it matters:** this box also carries uncommitted-file warnings. Firing it on every machine
switch — his normal NB1↔NB5 pattern — trains him to skip it (the cry-wolf boundary, `item_open.py`).

## B121. The rules reach Claude Code and Cursor but not OpenCode, or any other harness
`Opus` · effort `high` · `HITL/Plan` · added `2026-10-28` · issue `#147`
Found 2026-10-28 while making "a loose thread gets its recommendation in the same reply" a standing rule (v1.68.0). Sheldon wants rules like that to hold across every AI tool he uses: Claude, Cursor, OpenCode, whatever comes next. Today `rules/CLAUDE.md` is the one source: `install_rules.py` writes it into `~/.claude/CLAUDE.md` and `tools/build_cursor.py` generates `cursor/rules/cairn.mdc` from it, so Claude Code and Cursor are covered by one edit. OpenCode is not: a search of this repo for it found nothing, and `~/.config/opencode` holds only `service.json`. **Decide first:** is a third generated target (an `AGENTS.md` block, which OpenCode and several other tools read) worth it, or is one tool-neutral `AGENTS.md` the shipped form and the Claude and Cursor files become views of it. Check what OpenCode actually loads (global rules path, hooks) before designing; Cursor's `cursor/gaps.md` is the model for recording what a harness cannot do. **Not in scope:** hooks and the orientation for OpenCode, which need their own measurement.

## B115. `sync_backlog.py` hangs on SBOLE-NB1 after filing the issue, and never writes the issue number back
`Opus 5` · effort `high` · `HITL/Auto` · added `2026-10-27` · issue `#138`
**Found live 2026-10-27 in `cairn` on SBOLE-NB1 (Windows, Git Bash, cairn 1.67.0), filing B114.** Ran
`CLAUDE_PROJECT_DIR=<cairn> sh <root>/hooks/run.sh tools/sync_backlog.py` from a `workspace` session, as the memory note
on running cairn tools against a sibling repo says to. **Run 1** (120 s tool timeout) printed nothing and returned;
afterwards `gh issue list -R superbole/cairn` showed the new issue (#136, labels `backlog, hitl`), but `BACKLOG.md` still
had no `issue` token on B114 and the tree was clean. **Run 2** (`timeout 90`) printed nothing and exited 124. So the
filing step worked and the step that records the number in the file, or something after it, did not finish.
**Consequence.** The file stays the writer only if the number lands in it. Without it, the next sync would file a
duplicate; I wrote `issue #136` by hand to stop that. A hang inside a wrap also looks like a skip, and `sync_backlog`
is meant to never fail a wrap, so the wrap could stall instead.
**Not yet known:** which call blocks (a `gh` call waiting on a prompt or pager, the credential store from Git Bash, the
inbound-issues pull, or the label step); whether it reproduces on NB5 or in WSL; whether it needs `CLAUDE_PROJECT_DIR`
pinned. `workspace`'s own sync on the same machine ran fine the same day (`backlog synced with SBole/workspace (GitLab)`),
and that is GitLab through `glab`, so suspect the GitHub path. `gh issue list` and `gh auth status` returned quickly.
**First step:** run it with Python's `-X faulthandler` and `GH_DEBUG=api`, or per-call timing, to find the blocking
call; then add a per-call timeout so a hang becomes a one-line "skipped, timed out at <call>" instead of silence.
**Ruled out:** auth (`gh auth status` is fine); the item itself (the issue was created).

## B114. The wrap's `Next:` handle only ever names a Queue item, even when DUE watches are the better next thing
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-10-27` · issue `#136`
**Found live 2026-10-27 in `workspace` on SBOLE-NB1.** The session opened with 10 DUE NOW watches and a
2-item Queue. He asked to "check W32" (a due watch); it was done and wrapped. The close then said
*"Next: Queue item 1 (airtool PROD recovery), needs a fresh Opus session"*, although 9 more watches were due and several
were cheap, `Sonnet`, `HITL/Auto` and runnable on this very machine (W30 `run on NB1`, W25, W2). He asked:
*"shouldn't Cairn be pointing us at doing the next watch rather?"*
**Why it happens.** `skills/wrap` step 9 says "what's next, with model, effort and attendance/mode" and step 7 defines
the Queue as "actionable RIGHT NOW", so the handle is read off the Queue alone. A DUE watch is by definition
startable today (that is the watch test), but nothing tells the close to compare the two lists. Watches that name a
machine (`run on NB1`) are the strongest case: the agent is already on that machine and is the only session that can do them.
**Questions for the design, not answers:** (1) should the handle prefer a DUE watch that is runnable on this machine
over a Queue item that needs a different tier, or only list it beside the Queue item? (2) Does a `HITL` Queue item
that stops at every server change (as item 1 here does) rank below a cheap `AFK`-able watch? (3) The Queue is capped at 5 and
sorted by priority; a due watch has no priority field, so ranking needs one or a rule (machine match, then age).
(4) The same blind spot probably exists in `/cairn:next`'s "do N" invitation: it offers "check Wn" but the
close never mentions it.
**Ruled out:** moving due watches into the Queue automatically (the Queue is a deliberate cap of 5 and a watch is a
trigger, not a priority). **Evidence:** this session's transcript, wrap close of 2026-10-27 (`workspace`, CAIRN SET be71f8fcbf89).

**Absorbed B152 (#196) at the 2026-11-29 triage.** Its entry, verbatim:

His point at the 2026-11-09 wrap: the close named an item for another repo and machine ("bsr-tools ... on NB1") without saying where to run it, so he could not act on it. **Ask:** when the next item belongs to another repo, the handle and the Queue line name the folder (Windows or WSL path) and the machine, and say "open a session there". **Second half:** the close should give **today's** next when the Queue's top item is for a later day. **Related:** B114 and B116 (the handle only ever names a Queue item, even when DUE watches are the better next thing). Do together with them so the handle is designed once.

## B104. A wrap where NEXT.md needs no edit can never reach `CAIRN SET`, and `archive_guard` then blocks archiving
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-10-02` · issue `#117`
**Found live 2026-10-02 in `workspace` on SBOLE-NB5.** The session started 1 behind, pulled
(`pull --ff-only`, `f4213033`, which added W25 to `NEXT.md`), then did backlog-only work: rewrote one
`BACKLOG.md` item (B73) that is not on the Queue, wrote `CHANGELOG.md`, committed, pushed, stamped
`.last_wrap`. Nothing in `NEXT.md` needed to change: B73 is not queued, and the user turned down adding a
new Decision. `wrap_receipt.py --record` gave `CAIRN OPEN · 8210ac0787fe` with exactly one `!` line:
`next_rewrite: NEXT.md changed since session start, but the change arrived by pull --ff-only`. Then
`archive_guard.py` blocked `archive_session("self")` on that OPEN, after the user had said yes to archiving.
**Why it happens.** `tracked_step("next_rewrite", ...)` in `hooks/wrap_receipt.py` has three outcomes:
`ran` (this session changed it, per the D21 reflog provenance), `skipped` (pull-arrived change, the B122
branch) and `skipped` (byte-identical). `next_rewrite` is in `REQUIRED`. So "nothing in NEXT.md needs to
change" has no honest route to SET. The only ways out are an empty edit made to satisfy the tool, which
is the impersonation D4/B87 exist to stop, or archiving by hand from the sidebar, which the guard's own
message points to.
**Not the B122 false green coming back.** D21 is right that a pull must not tick `ran`. The gap is the
other side: the receipt can't tell "the wrap reviewed NEXT.md and it was already right" from "the wrap
never looked."
**Ruled out:** an empty or cosmetic `NEXT.md` edit (gaming the receipt). Treating byte-identical as `n/a`
(it is the exact state of a wrap that skipped step 7, which is what the step exists to catch).
**Candidates to design with him:**
(1) An explicit, receipt-recorded `--next-unchanged` declaration that marks the step `declared`, not
`ran`, so the table shows it as a claim. It passes `REQUIRED` but is never quietly upgraded.
(2) Derive "nothing to change" from facts: no Queue item's backlog entry was touched, the Queue still
has 3 or more items, no `INBOX.md` bullets were triaged and no watch is due. Only then count `next_rewrite`
as `n/a`.
(3) Let `archive_guard` treat an OPEN whose only `!` line is `next_rewrite` differently (it's weaker).
Whatever lands, the receipt must still go OPEN for a wrap that never opened `NEXT.md` when it had a
reason to (the B87 case). Read D4, D21 and `skills/wrap/references/incidents.md` (B87, B122) first.

## B11. A baseline keyed only by session id does not survive a crash-and-resume
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-06` · issue `#9`
Groomed 2026-11-28: brief merged; stage 2 waits for his answers to the brief's questions.
Was `agent-reentry` B106 (migrated 2026-09-23). **Half of it shipped:** v1.57.0's `CAIRN UNKNOWN` is
the "distinct token for blindness" this item asked for. The fix that remains is (2) below.

**Found live 2026-09-06.** Every wrap step ran and pushed; `--record` printed `CAIRN OPEN` three
times with `next_rewrite`, `changelog` and `commit` all reading *"no session baseline"*.
`wrap_receipt.baseline()` reads `wrap_baseline/<session_id>.json`; `session_id()` reads
`CLAUDE_CODE_SESSION_ID` first and resolved to an id for which **no file was ever stamped**. The
directory held 13 files, three created *during* the wrap under other ids, all carrying the correct
session-start head. **Reproducer (from the operator):** the session errored mid-run, was retried
several times, then Claude was closed and reopened — each attempt stamped its own baseline, and the
survivor came up with an id none of them wrote. **The failure is correlated with the need**: a
crashed-and-resumed session is exactly the one whose wrap most needs a trustworthy verdict.

**The remaining fix — survive a resume.** Candidates: key the baseline by project + wall-clock
window rather than id; or, finding none for this id, adopt the most recent one **whose head is an
ancestor of HEAD** and say in the table that it was inherited. **Never adopt silently** — a marker
shared across sessions has been reverted once already as worse than none.

**Unexplained anomaly to start from:** ~25 minutes earlier, `--check` from the *same shell* found a
baseline. Later `session_id()` resolved to an id with no file. `_prune()` only deletes past 7 days,
and `stamp_baseline()` writes only under its own id — so either `CLAUDE_CODE_SESSION_ID` changed
value inside one shell, or something stamped under ids that shell never reported. Not chased.
**Cannot be done:** stamping a baseline late — it hashes current files as "session start" and turns
an honest "cannot tell" into a false `skipped` or a false `NOT DUE`.
**Related:** B10, B6 (`/clear` gives a new id and no stamp — the same mechanism, a different trigger).

## B12. `sync_backlog.py` silently DROPS a fields-line token it cannot parse, and reports success
`Opus 5` · effort `high` · `AFK/Auto` · added `2026-09-09` · issue `#10`
Was `agent-reentry` B141 (migrated 2026-09-23). **Caused real data loss, invisibly.** Four new items
were written with ASCII hyphens as field separators instead of the middot `·` the parser splits on.
The sync rewrote the file, could not see `AFK/Auto`/`HITL/Auto` as a field, and emitted a canonical
fields line **without it** — then printed `8 change(s)` and exited 0.

Before: `` `Sonnet 5` - effort `medium` - `AFK/Auto` - added `2026-09-09` ``
After:  `` `Sonnet 5` · effort `medium` · added `2026-09-09` · issue `#131` ``

v1.68.1 (#143, B102) keeps a segment the parser has no field for when the separator is the middot. A hyphen-separated line, and a token mixed into a segment that also holds a known field, are still dropped. That is this item.

Attendance/mode is required on every item; an item without it reads as unclassified and the next
wrap cannot know a value was ever there. **The tool already has the right pattern and does not apply
it here:** an unparseable item HEADING gets `backlog sync REFUSED`, no host call, nothing touched
(added after 13 headings / 206 lines came one write from being lost in another repo, 2026-09-03). A
fields line gets best-effort parse and silent normalisation.
**Fix: normalise on READ, refuse on LOSS.** Accept `-`, `—` and `·` when parsing; before writing,
compare tokens to be emitted against tokens read, and if a recognised field would disappear, refuse
and name the item. A rewrite that loses a field must never be reported as a change count.

## B20. The disclosure checker cannot see gitignored files, and every `.pyc` embeds the username
`Opus 5` · effort `high` · `AFK/Auto` · added `2026-09-09` · issue `#18`
Was `agent-reentry` B140 (migrated 2026-09-23). Running the tests creates `__pycache__/`, and **every
`.pyc` embeds the absolute path of its source** — verified by reading the bytes (byte 5052 of one
`.pyc` holds `C:\Users\<username>\Projects\...`). That is one of the GENERIC patterns
`test_payload_clean.py` bans, and would be caught instantly in a source file. **But the checker
cannot see it:** `tracked_files()` runs `git ls-files --cached --others --exclude-standard`, so
anything `.gitignore` matches is invisible. The protection is supplied entirely by `.gitignore`, and
nothing checks that `.gitignore` still contains the line.

1. **`.gitignore` is load-bearing for DISCLOSURE, not tidiness**, and no doc says so. The seed got
   it right for another reason (copied with `git ls-files`, fresh `.gitignore` before the first
   `git add`); a directory copy would have left 39 `.pyc` files one `git add .` from publication.
2. **The checker should report ignored files that match a banned pattern** — a count and the
   pattern name, not a scan — so the operator learns the guard is `.gitignore`, not the tool.
**Related:** B30 (a `~` directory in a repo, fixed by trusting the same unchecked file).

## B22. A NEW decision can contradict an OLD one, and nothing notices
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-08` · issue `#20`
Was `agent-reentry` B127 (migrated 2026-09-23). **Self-inflicted, which makes it better evidence.** An
agent recorded `docs/decisions.md` D22 **without reading D1's cell**; D22 contradicted D1, a brief
was rewritten to match D22, and a backlog item was filed praising the "catch". D22 now stands
superseded by its own correction (see the row). **The gap is the reverse of what was first
described:** not a brief drifting from a decision, but a new decision row contradicting an existing
one, in a project whose central rule is *read the record before deviating from it*.

**Why nothing sees it:** `wrap_receipt.py`'s `briefs` step checks a brief link **resolves**, not that
it agrees; the dangling-pointer scan (B21) finds refs to ids **going away**, not refs that are
**wrong**; `validate_next.py` checks fields in one `NEXT.md`. The whole family is "does the pointer
resolve", never "does the target still say the same thing".
**Candidates, none chosen:** (1) decisions carry their consequences as a list of files, and the
check is that each was touched in the same commit — caught this exactly, but only for files someone
listed; (2) a linked brief must be newer than the newest decision it cites — an mtime standing in for
agreement, **do not build alone**; (3) at wrap, list Queue-linked briefs unchanged since the last
decision row and ASK — report-only, but needs precision discipline (B21) before shipping. Re-read
any mechanism against the correction above: here both files were self-consistent at every step.

## B24. Nothing tracks the always-loaded context budget, and the files have grown since the last trim
`Opus 5` · effort `high` · `HITL/Auto` · added `2026-09-07` · issue `#22`
**Unblocked 2026-09-26 (B23 closed).** `measure_context.py` runs without `tiktoken`, and it
already did at `init: cairn v1.56.0`. It prints a labelled bytes/4 estimate and exits 0. So the
"real number" below can now be measured on any machine. Re-measure it; don't reuse the
2026-09-07 table, which the files have outgrown.
Was `agent-reentry` B117 (migrated 2026-09-23). Trim work shipped (v1.12.0 trimmed the rules, v1.12.1
an audit tool), then the files kept growing — the expected outcome of a budget nobody owns: every
rule added since was justified individually and none weighed against a ceiling. Measured 2026-09-07:

| File | Bytes | Lines |
|---|---|---|
| `plugins/cairn/rules/CLAUDE.md` | 25,433 | 370 |
| `plugins/cairn/skills/wrap/SKILL.md` | 48,025 | 718 |
| `plugins/cairn/skills/next/SKILL.md` | 14,460 | 224 |

Older trim briefs opened on *"the wrap is 5,113 tokens"* — stale in the direction that matters; do
not revive them. `rules/CLAUDE.md` is paid unconditionally, every session, every machine. No backlog
item held a measurement and no trigger fires when the file grows. **Blocked on B23 for the real
number:** fix it, measure, then decide whether the ceiling is a row in `docs/decisions.md` or a check
in the suite. **Also decide:** is a brief pointer into a *different* repo allowed at all (one such
pointer went dead when that clone was deleted), or must briefs be copied in?

## B27. Third-party text reaches session context unmarked — label at `pull()`, neutralise at the printer
`Opus 5` · effort `high` · `HITL/Auto` · added `2026-09-06` · issue `#25`
Brief: [briefs/untrusted-text-boundary.md](briefs/untrusted-text-boundary.md)
Was `agent-reentry` B102 (migrated 2026-09-23); decision row **D10**. **Live now: this repo is public
and its issues sync.** File content prints into the same stream as the `[to the agent]` lines the
agent is told to obey, separated only by a two-space indent nothing checks. `sync_backlog.pull()`
writes a remote issue's `title` and `body` verbatim into `BACKLOG.md`, so anyone who can file an issue
has a route in. Wider than first stated: `## Decisions` and `## Watching` have **no entry-count cap**,
a DUE watch's body prints whole, no sink has a per-line cap, `_decision_title`/`_watch_title` fall
back to the whole raw line, and `backlog_file.summary_lines()` never consults `inbound`. Two
chokepoints, not ten print sites: `backlog_file.parse()` and `session_orientation._read()`. **Never
`render()`.** Stops once, on the cap for Decisions/Watching and the DUE body.

## B28. Four on-disk identifiers still say `reentry` after the rename to `cairn`
`Opus 5` · effort `high` · `HITL/Auto` · added `2026-09-07` · issue `#26`
Was `agent-reentry` B111 (migrated 2026-09-23). D18 renamed the plugin (v1.51.0); four identifiers
naming **live state on every installed machine** were deliberately left:

| Identifier | Refs | What renaming it orphans |
|---|---|---|
| `<!-- reentry:begin -->` / `:end` | 33 | the managed block in every `~/.claude/CLAUDE.md` — a new marker writes a SECOND block and leaves the first loaded forever |
| `~/.claude/reentry-profile.md` | 31 | the profile, the `@`-import line, `.bak-reentry-profile` backups |
| `~/.claude/reentry-state/` | 163 | every wrap marker, exit record, baseline, archive-offer and item-open marker — losing them makes the next session report a false "did not finish cleanly" |
| `~/.claude/reentry-private-names.txt` | 5 | the disclosure check falls to GENERIC-only and reports `PARTIAL`, quietly |

**A migration, not a rename:** write the new name; on startup move old → new when old exists and new
does not; then leave old alone forever. `reentry:begin` is the sharp one — the installer must
*remove* an old-marker block in the pass that writes the new one. **Not part of this:**
`reentry_state.py` (internal module, no on-disk footprint), `CHANGELOG.md` and archived records (the
record of what happened under the old name). Until this lands, `install_rules.py` says *"the cairn
rules block"* while writing `reentry:begin`.
**Since v1.62.0 (B25, D32) the header is a whole-line match** (`_BEGIN_LINE` in `install_rules.py`) —
the new marker's parser must stay one; never reintroduce a prefix search.

## B29. The payload still says `agent-reentry` in prose, in a repo called `cairn`
`Sonnet 5` · effort `medium` · `AFK/Auto` · added `2026-09-09` · issue `#27`
Was `agent-reentry` B137 (migrated 2026-09-23), which absorbed the still-open half of `agent-reentry`
B125. **A quality problem, not a disclosure one** — the name is published by decision (D1, D25).
Deferred during the seed because a wide editorial pass inside an irreversible commit was the wrong
risk (v1.50.0 records a de-personalising edit that reversed a sentence's meaning). Measured 2026-09-09:

| Where | What |
|---|---|
| `tools/check_install.py` :10, :37, :41, :137 | docstrings and a walk-up comment — **no user-facing string**; an earlier claim of a printed `not in an agent-reentry checkout` was stale |
| `tools/sync_backlog.py:12`, `tools/label_backlog.py:25` | docstring prose citing measurements |
| `tools/test_settings_drift.py:252`, `tools/test_version_drift.py:9` | comments |
| `skills/wrap/SKILL.md:90`, `skills/wrap/references/incidents.md` (×3) | provenance — **LEAVE ALONE** (D15: the measurement is the evidence) |
| ~20 test fixture names | plausible sample data — **LEAVE ALONE** |

**Only the first three rows are in scope.** Say "the plugin's own source repo" where the sentence
means *this project*; keep the name where the sentence is a dated record. **No bare find-and-replace.**
Renaming the old repo's remote is moot — its local clones are being removed and it is frozen.

## B30. The system's shell instructions are POSIX idiom, and a private file landed inside a repo because of it
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-07` · issue `#28`
Was `agent-reentry` B119 (migrated 2026-09-23). **Live incident 2026-09-07, following a watch's step
verbatim** on a Windows machine: `git clone <private-store-url> ~/.claude-private/<repo>`.
**PowerShell expands `~` only for cmdlets and providers, never for arguments to a native
executable**, so git got a literal `~` as a RELATIVE path and created a directory named `~` inside the
current repo — holding the private profile, inside the repo that was about to spawn a public twin,
untracked and one `git add .` from publication. The explicit-pathspec rule caught it by luck. Fixed in
passing: the watch's commands now use `"$env:USERPROFILE\..."` and `~/` is in `.gitignore`.

**Still open, the two things NOT fixed:**
1. **Nothing detects a private file that has landed inside a project.** `check_leak_coverage.py` can
   see the private store (v1.54.0, D23) but deliberately does not look INSIDE the project for one —
   that is a presence question, not coverage, and needs its own vocabulary. Whether
   `test_payload_clean.py`'s public-set walk would have caught it is **unverified** — check first.
   The v1.46.0 containment guard refuses such a path as a SOURCE but says nothing about a file sitting there.
2. **Every command the system hands the user is POSIX** — `rules/CLAUDE.md`, both skills, briefs and
   watches emit `~/...`, `cp`, `rm -rf`, `$VAR`, and on Windows `~`-to-native-exe is silently wrong.
   Sweep every fenced command in the payload, then decide: emit PowerShell-correct paths, state the
   shell per block, or a check grepping for `~` beside a native exe (`git`, `python`, `claude`, `gh`).
**Ruled out:** telling users to run these in bash — a rule about which shell is something to remember.

## B31. Cross-project roll-up: the morning chooser across every opted-in project
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-08-28` · issue `#29`
Was `agent-reentry` B2 (migrated 2026-09-23). Its two briefs stayed in the private repo (they name
the operator's portfolio); **write a fresh brief here when this is pulled**, from what follows.
Asked for from a work laptop: is there a projects-wide `/cairn:next` for planning a work week?

**What is built (measured 2026-09-08) — roughly one slice of four:**
- **Shipped:** `hooks/repo_sweep.py` — sweeps every sibling repo with `.git` AND its own `NEXT.md`,
  one cached behind-count line, capped at 25, reports and never pulls. It answers only *"folders next
  to this one on THIS machine"*.
- **Shipped, stage 1 of 2:** `tools/check_exits.py` — reads `~/.claude/reentry-state/*/` and reports
  which projects ended dirty or unwrapped. Stage 2 (a `SessionStart` one-liner) is deliberately absent.
- **Not built:** anything that reads another project's `NEXT.md` **contents** — no queue extraction,
  no `DUE NOW` count, no inbox count, no foreign `.last_wrap`. `sibling_repos()` tests only existence,
  as a security gate. No portfolio-catalog reader either.

**Decided — do not reopen:** after the morning pick, **stay in the project until wrap or block**
(the operator's own call, 2026-09-04; hub-after-every-item is the morning question asked all day).
The hub is a morning act that prints per-project top-2 plus date-forced watches, and a *project* is
picked. Concurrent projects are parallel sessions, not one chat hopping. Every opted-in project owns
its own `NEXT.md`, so the scraper is total, not best-effort. **No machine pin** — that belonged to
the Cursor half, now B57. **Do not re-merge them.**
**Decomposed separately:** B36 (multi-environment sweep), B37 (walk other inboxes), B38 (evening wrap
driver), B39 (a watch coming due elsewhere while you stay put — the hole "stay" leaves).
**Q1 decided 2026-11-08 (D63).** Stage 1 is neighbouring folders only. Long term the list adds the WSL Projects folder (`~/Projects`, that half is B36) and the non-repo programmes kept in workspace. A Windows neighbour list misses tier 1 `bsr-tools`, which is WSL only and does have a `NEXT.md` there. `bfm` is tier 1 on Windows and is a neighbour. Groom brief: `docs/briefs/B31-afk-ready.md`. Q2 and Q3 are still open.
**Open when pulled:** the input source — the old brief assumed a portfolio catalog file; the shipped
sweep rejected that for siblings and deferred it to B36. Surfacing measured at ~483 vs ~5,437 tokens
for the two designs considered; keep the cheap one.
**Asked for again 2026-09-25:** with 90 minutes left on a Friday and the weekly token budget half
spent, the user wanted to ask cairn *"what should I spend this on?"* across every project, rather
than an agent reasoning it out ad hoc. The ad-hoc answer needed: each project's Queue, due watches,
a risk signal (an item marked as a production/outage hazard outranks a feature), and the time and
token budget available. The last two are new inputs beyond the per-project top-2 decided above.
**Asked for again 2026-10-01**, as a morning act or on a command: look across every project, raise
the next priority, and flag deadlines. Today's example: a queue item in a sibling repo whose window
closed that same day was seen only because the agent happened to open that repo's `BACKLOG.md` to
file something else. The session-start sweep reported the repo as 3 behind and nothing more. That
is the "date-forced watches" half of the decision above, and it needs to cover queue items with a
stated deadline, not just watches. Related: B95 (the roll-up should print briefs as links).

## B32. A finding about ANOTHER project has nowhere to go — make `INBOX.md` the cross-project mailbox
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-04` · issue `#30`
Was `agent-reentry` B54 (migrated 2026-09-23). **Incident:** asked whether it had logged an issue in
another project, a session answered *"No — only logged it in MISTAKES.md"*. Recorded, and recorded
where the owning project will never read. A session in A that finds work for B can only carry it in
chat (the thing this plugin exists to prevent) or rewrite B's files (the concurrent-rewrite hazard).

**Design — `INBOX.md` already is the right file:** a foreign session **appends** one bullet to B's
`INBOX.md` — never `NEXT.md`/`BACKLOG.md`, which their owner rewrites wholesale. B's next session
surfaces it with no new mechanism. One line, provenance, no interpretation:
`- [from <project> · <machine> · YYYY-MM-DD] <what> — <why it matters> → <path or evidence>`.
**Post and move on; never read the target's files** (operator's constraint: *"we must try not to
waste current context"*). **Not an issue by default** — that creates a second writer (BACKLOG.md is
the writer, Issues the copy). **The one case an issue IS right:** the target is not cloned here; then
`gh issue create -R` / `glab`, saying why the normal path was bypassed. **Push the append at once** —
an unpushed append is invisible on the other machine; say so in chat if it fails.
**Build:** (1) `tools/inbox_post.py --project <name|path> --note "..."` — append atomically, commit
with an explicit pathspec, push, one-line report, `--issue` fallback; (2) a rule: `MISTAKES.md` is a
pattern log, not a delivery mechanism — log AND post; (3) a wrap step cross-referencing touched repos
against posts made. **Depends on** B35 (every project has an `INBOX.md`) and B56 (verified writes). **Waits (D62) until B35 stage 1 has landed and the member repos are backfilled.** Its own questions are still open. Groom brief: `docs/briefs/B32-afk-ready.md`.

## B33. Several sessions at once — the concurrency rules are implicit
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-04` · issue `#31`
Was `agent-reentry` B55 (migrated 2026-09-23). Operator: *"the problem is the cross checking and
messaging in one session about work in another session."* Separate repos fix file conflicts and none
of the coordination; the messaging half is B32. v1.59.0 generalised the re-read rule to all external
state; the rest is still unwritten:
- **One writing working tree per repo**, any number of read-only ones; a second writer takes a
  **worktree or a separate clone**. *A branch is NOT isolation* — `git checkout -b` does not isolate
  uncommitted files; two harnesses shared one tree with a dirty `BACKLOG.md` on 2026-09-04.
- **A foreign session may only append** (B32 depends on this being a rule).
- **The handoff is a wrap boundary:** wrap → fetch → push → cut the worktree from `origin/main` →
  hand over → end the session. The operator rejected a "donor stops writing until done" hold: *a hold
  is state somebody has to remember*. This also kills a second defect: a worktree cut mid-session
  from a local HEAD **19 commits behind origin** inherited a stale base and four items collided on ids.
- **When isolation fires:** the tree is dirty, another session is known live, or `git worktree
  list` already shows a second checkout.
- Subagent `isolation: worktree` is a different mechanism — it pointed agents at the wrong repo once
  (eight dirty trees) — not the independent-session rule.
**Build:** (1) write these into `rules/CLAUDE.md` and `/cairn:wrap`; (2) a cheap "is another session
live here?" marker at `SessionStart`, warn never block; (3) feed it into B31. **Do not build a lock**
— a stale lock on a machine walked away from is worse than the race. **B34 is the mechanical half.**

**Groomed 2026-11-07 (#163): [brief](docs/briefs/B33-afk-ready.md).** The live-session marker can reuse the `_sessions` stamps, no new state. Q1 to Q4 open; stage 1 is AFK once Q2 and Q3 are answered. Relevant to B120: stage 1 would show an attended session that a scheduled firing is active in the same tree.

## B34. Make concurrency safety MECHANICAL — stamp the file hash at read, check it before rewrite
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-04` · issue `#32`
Was `agent-reentry` B68 (migrated 2026-09-23). Operator's question: *"can we make it by design?"* — the
honest answer had been **no, the ordering saved it**. A second session appended to the inbox and ran a
full wrap while this one worked; nothing was lost only because this session had already pushed.
Reverse the order and a wholesale `NEXT.md` rewrite from a stale copy deletes the other's edits **and
looks perfectly correct**. *"Re-read from disk before rewriting"* is an instruction to the party most
likely to be wrong; this repo's incident record is agents reasoning past instructions.

**Mechanism:** (1) at `SessionStart`, while it has the bytes, store sha256 of `NEXT.md`,
`BACKLOG.md`, `CHANGELOG.md` in this session's `state_dir()` (`wrap_receipt.py` already stamps these —
reuse, add no state); (2) before any wrap rewrite, re-hash and compare; different → **name the file
and what changed**, and hold the rewrite until it is re-read; (3) the wrap **fetches before it
rewrites**, offering `--ff-only`, never pulling unasked.
**Known blind spot:** local hashes catch a sibling on the same disk only. Two sessions collided four
times across a worktree and the main checkout while every file hashed identical, because each side's
changes were unpushed — a fetch makes *content* current without making *id allocation* safe; stamp
the allocation, not only the bytes. **Why a hash, not a lock:** no lifetime, no cleanup, fails open.
**Scope: three files only**; `INBOX.md` is append-only and does not race.

**Measured 2026-11-08 in Claude Code (D57).** `Write` refuses after an outside change ("File has been modified since read"). `Edit` applies only if its `old_string` is unchanged, so the other session's lines survive; otherwise it refuses. Shell writes (`sed`, `cp`, `python`, a heredoc) have no protection. Parts (1) and (2), the session-start snapshot, are not needed for Claude Code's own file tools. **Cursor, same day, scratch files outside the repo.** `Write` does not check. After a shell change it wrote the whole file and the shell's line was gone. `StrReplace` refused a `old_string` that was no longer there ("The string to replace was not found in the file"). A `StrReplace` of an unchanged line applied, and the shell's other line survived. **Decided 2026-11-08 (D58).** In Cursor, change `NEXT.md`, `BACKLOG.md`, and `INBOX.md` by replacing a passage, not by writing the whole file. The rule is new, and it lives in `cursor/preamble.md`. The session-start checksum is not built. **Still open:** shell writes to those three files, by an agent or by cairn's own tools. Part (3), the fetch before a rewrite, is still open.
**Groomed 2026-11-08 (#165): [brief](docs/briefs/B34-afk-ready.md).** Its Q1 (measure the harness first) is answered by D57 above. Q2 and Q3 are still open; if Q3 is A, B87 also covers part (3).

## B35. Every tracked project gets the FULL file set, blank if need be — not just `NEXT.md`
`Opus 5` · effort `high` · `AFK/Auto` · added `2026-09-04` · issue `#33`
**2026-11-28 triage: re-tiered `AFK/Auto` for stage 1,** because D59 to D62 answered all four questions. It unblocks B32, B37 and the INBOX half of B99.
Was `agent-reentry` B57 (migrated 2026-09-23). Operator: *"All projects should get all the .md files
necessary for the plugin to work! Even if those files are blank."* Only `NEXT.md` is guaranteed; the
rest are created lazily. **Why lazy is wrong:** absence carries two meanings — a missing `NEXT.md`
means *not in the system* (correct), a missing `INBOX.md` in a member means *nobody wrote one yet* —
and B32's mailbox turns that into a real failure. **Measured on one laptop 2026-09-04:** Windows tree
12 repos, all have `NEXT.md`, **1** has `INBOX.md`, 5 `BACKLOG.md`, 4 `CHANGELOG.md`; WSL tree 6
repos, all `NEXT.md`, **0** `INBOX.md`, 0 `BACKLOG.md`, 2 `CHANGELOG.md`.

**The set:** `NEXT.md` (membership, unchanged), `INBOX.md`, `BACKLOG.md`, `CHANGELOG.md`, the
rationale record — header only. **Blank means BLANK:** legacy inboxes shipped example bullets and a
scanner counted four phantom items (see B15). **Does not change opt-in.**
**Two enforcement questions:** (1) *a new project appears* — no daemon; `SessionStart` is
silent without `NEXT.md` by contract, so creation likely happens **whoever writes `NEXT.md` writes
all five** (a skill-side job — decide, don't assume); (2) *a fresh install on an existing tree* — no
backfill; a report-first tool that lists missing files and creates them only when asked fits the
existing `check_*` / `validate_next.py` pattern. **Build:** `tools/ensure_project_files.py`
(idempotent, same shape as `ensure_mistakes_file.py`), run only where `NEXT.md` exists; document the
set in `rules/CLAUDE.md` and `README.md`. A multi-repo bootstrap is the largest fan-out yet — one repo
at a time, explicit pathspecs, report each.

**Q1 decided 2026-11-08 (D59): A.** Report by default, create only with `--create`. A new `NEXT.md` is followed by the blank set in the same commit. A wrap asks once whether to create the missing files in that commit. **Q2 decided 2026-11-08 (D60): A.** Look for `docs/decisions.md`, `DECISIONS.md`, `docs/adr/`, `docs/decisions/`, and `references/incidents.md`. Create `docs/decisions.md` only when none of those exists. The search stays on those names. **Q3 decided 2026-11-08 (D61): A.** Create `BACKLOG.md` with the set, and the same question says the next sync will import the open issues. **Q4 decided 2026-11-08 (D62): A.** B32 and B37 wait until stage 1 has landed and the member repos are backfilled. After that, a missing `INBOX.md` in a member means it was never backfilled. Groom brief: `docs/briefs/B35-afk-ready.md`.

## B36. The git sweep is per-machine-and-cwd — Windows, WSL and remote checkouts are never swept together
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-04` · issue `#34`
Was `agent-reentry` B59 (migrated 2026-09-23). Extends `repo_sweep.py`, which fetches *siblings of
cwd*. The ask is one report over **every clone the user owns**: the Windows tree, the WSL tree, and
checkouts on remote servers. "Siblings of cwd" cannot express that — WSL is not a sibling of Windows
and a server is not on this filesystem. Needs a project list plus a machine list as input, not a
directory listing. Report only: behind / ahead / dirty / **unreachable said as unreachable**, then
offer a pull list; never pull unasked; stop on conflict. **Name the environment, not just the repo** —
one repo on Windows, in WSL and on a server is three rows (B40 is why).
**Groomed 2026-11-08 (#167): [brief](docs/briefs/B36-afk-ready.md).** Stage 1 is AFK once Q1 to Q3 are answered.

## B37. Nothing ever walks the other projects' `INBOX.md` files
`Sonnet 5` · effort `medium` · `AFK/Auto` · added `2026-09-04` · issue `#35`
Was `agent-reentry` B60 (migrated 2026-09-23). Orientation counts *this* project's inbox; the morning
ask is "reconcile all the inboxes". **Blocked on B35 (D62).** Stays blocked until B35 stage 1 has landed and the member repos are backfilled. Measured 2026-09-04, 1 of 18 repos had an `INBOX.md`. After the backfill, a missing `INBOX.md` in a member means it was never backfilled. Report counts and due-looking bullets per project; **read-only** — a foreign session
appends and the owner triages (B32).

## B38. Evening wrap is per-session; there is no driver over the machine
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-04` · issue `#36`
Groomed 2026-11-28: brief merged; stage 2 waits for his answers to the brief's questions.
Was `agent-reentry` B61 (migrated 2026-09-23). `/cairn:wrap` closes the repo you stand in; the evening
ask is "wrap everything, push, archive, so the other machine tomorrow does not skip a beat" — today N
wraps from a remembered list. Drive it from what this machine touched (`check_repos.py`,
`check_exits.py`): wrapped? clean? pushed? Offer a wrap where not. Don't wrap a repo another agent is
in (B33). Report push failures honestly. Finish with one line naming the remotes the *other* machine
should pull tomorrow — that is B36's input. Weekly half is B53.

## B39. A due watch in another project is invisible while you stay in this one
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-04` · issue `#37`
Was `agent-reentry` B64 (migrated 2026-09-23). The hole in "stay in the project until wrap or block"
(B31). A dated watch surfaces as `DUE NOW` only at session start in its own project, so a day inside
project A is a day in which B..N's watches surface nowhere. **Fix in the hub, not the day:** (1) the
evening driver (B38) reports watches that came due today in projects not opened; (2) the morning hub
(B31) prints date-forced watches across projects. **No mid-day interrupt** — it re-creates the
rejected per-session roll-up. **Do not weaken "stay"**; it is the right choice for re-entry cost.

## B40. `state_dir()` hashes the resolved path, so one repo has several separate memories
`Sonnet 5` · effort `medium` · `HITL/Plan` · added `2026-09-04` · issue `#38`
Groomed 2026-11-28: brief merged; stage 2 waits for his answers to the brief's questions.
Was `agent-reentry` B63 (migrated 2026-09-23). `state_dir()` keys on `root.resolve()`, so one repo
checked out on Windows, in WSL (`/mnt/c/...` *or* `~/Projects/...`) and on a server is **separate
silos** for wrap markers, item-open markers, dirty-tree breadcrumbs and timesheet rows. Git-tracked
files sync; plugin memory does not — a wrap on Windows does not close the WSL tree, and nothing says
so. **Document it as a constraint first**; aliasing (shaped like `timesheet.py`'s `PROJECT_ALIASES`)
is a later design. **Related:** B3 (wraps on another machine are invisible — the git-side twin of this).

## B41. `~/.claude` content is global by location, local by content, and backed up nowhere
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-05` · issue `#39`
Was `agent-reentry` B77 (migrated 2026-09-23). `~/.claude` is not a git repo, so `CREDENTIALS.md`,
`MISTAKES.md`, `MACHINES.md` and every `projects/*/memory/*.md` exist on exactly one machine,
unversioned. The plugin creates three of them (`ensure_credentials_file.py`,
`ensure_mistakes_file.py`, `MACHINES.md`) **empty** and has no opinion about their contents
travelling. Lose the machine and the credential inventory — whose whole purpose is surviving the
moment something needs rotating — goes with it. **Live symptom:** `MACHINES.md` was populated on one
machine of three, so `run on <machine>` checks (and B18's fix) are inert on the others.
**Why HITL/Plan:** every mechanism is the user's call — a private git repo (needs a credential per
machine), a synced folder (no versioning, conflict copies), or a plugin export into a repo — and the
blast radius includes a credential inventory (names and locations only, never values). The profile
already solved this for one file (D7/D19's private store); decide whether the same store carries the rest.

## B42. Nothing detects a commitment made in chat that never reached disk
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-06` · issue `#40`
Was `agent-reentry` B98 (migrated 2026-09-23). Operator, after catching three in one session: *"How
do we stop this from happening?"* A session about the re-entry system delivered three follow-ups in
chat, wrote none down, and left the FINISHED item at Queue position 1. **Third instance in two days**
(`MISTAKES.md`). The rule is in `rules/CLAUDE.md`, both skills, and printed as an always-on
`[to the agent]` line every session — in context, and broken anyway. A fourth copy is the
intervention that has already failed three times (the D4 shape).

**Shape: a `Stop`-hook detector.** Stop hooks receive `transcript_path`, so the last reply is
readable. Signal: the reply contains future-commitment phrasing **AND** `NEXT.md`/`BACKLOG.md` are
unchanged since session start (reuse `wrap_receipt.py`'s baseline hashes; add no state). Phrases from
real instances: *before you, next session, still needs, outstanding, then run, you should, worth
checking, keep an eye, after the deploy, at some point, we should also, don't forget, remember to*.
Downgrade when the reply cites a `Bn`/`Wn`/`Dn` or a `NEXT.md`/`BACKLOG.md` path. **One line, never
blocks, never fails the verdict** (D5/D6). **Rejected:** a stricter rule (failed 3×); blocking the
Stop (fires on read-only sessions); doing it at wrap (the sessions that lose commitments are the ones
that never wrap); an LLM judge (per-turn model call, non-deterministic, breaks zero-deps).
**Second hole, same plan:** an item STARTED this session with `NEXT.md` unchanged — `item_open.py`
stamps the start but only warns next session, and says "abandoned", not "finished but never cleared".
**Fourth instance, the first measured (2026-09-09):** a committed, pushed CHANGELOG entry claimed a
brief, a backlog id and a closed watch in a *sibling* repo; none existed there, and the sibling was
clean and `0 0`. A cross-repo claim is mechanically checkable — `check_repos.py` checks repos the
session *touched*, and this one was never touched. Parsing the wrap's own entry for `<repo>/<path>`
and `` `<repo>` B<n> `` shapes and stat-ing them is a far smaller job than the general case.

## B43. Nothing detects a good stopping point — the wrap nudge was never mechanised
`Opus 5` · effort `high` · `AFK/Auto` · added `2026-09-07` · issue `#41`
Was `agent-reentry` B113 (migrated 2026-09-23). Operator: *"the plugin hasn't been doing this for a
while now — suggesting I wrap and start a new session."* **What exists:** `dirty_tree_warning.py` on
`Stop`/`SessionEnd`, once-per-*worsening* (a per-turn warning became wallpaper). **What doesn't:**
searched `hooks/` and `tools/` for `good (point|time) to (stop|end|wrap)`, `suggest.*wrap`, `natural
breakpoint` — **zero hits**; the phrase lives only in prose (`rules/CLAUDE.md`, `skills/wrap/SKILL.md`,
its `incidents.md`). *Uncommitted work* is detected; *a phase completing* is an instruction to
remember — the B42/D4 shape. A phase boundary is not a git fact. **Candidates:** a `Stop` heuristic (a
queue item's brief done, a version bump, a CHANGELOG entry since `.last_wrap`) with the same
anti-wallpaper gate; session age / turns since `.last_wrap`. **Rejected in advance:** a louder skill
sentence. **Read `MISTAKES.md` first** (42 entries at filing) as the evidence of which signal helps.

## B45. `MISTAKES.md` is written and never read
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-04` · issue `#43`
Groomed 2026-11-28: brief merged; stage 2 waits for his answers to the brief's questions.
Was `agent-reentry` B62 (migrated 2026-09-23). The file exists on every machine and `/cairn:wrap`
appends to it; **nothing reviews it**, and its justification is that a recurring pattern gets
*designed against* — which needs a reader. Not a dashboard: a skill or a dated review cadence that
reads the log, clusters repeats, proposes **one** rule or tool change, and writes an `incidents.md`
row if accepted. **Never auto-edit `rules/CLAUDE.md` unasked** — it installs to every machine.

## B46. Narrative accumulates in `NEXT.md` between the Queue and `## Decisions`, where no budget applies
`Sonnet 5` · effort `medium` · `AFK/Auto` · added `2026-09-07` · issue `#44`
Was `agent-reentry` B108 (migrated 2026-09-23); only the design question migrates — the file it was
found in is frozen. **Measured:** eleven italic paragraph blocks, ~80 lines, every one a dated
narrative of a past session, several already false (a "Queue is at 4" note contradicted by the header
above it; a fix described as new after it shipped). Each block was a reasonable single addition;
nothing removes one, because a wrap edits only what it is changing. **The footer has an 8-line budget
and a truncation marker; this region has neither** — same always-loaded cost, no ceiling.
**Decide:** should `session_orientation.py --check` (or `validate_next.py`) flag it — a line count, or
a date older than N days in a non-footer paragraph — rather than relying on a wrap noticing?

## B47. The wrap cannot tell whether the session's work left the user-facing docs behind
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-06` · issue `#45`
Was `agent-reentry` B93 (migrated 2026-09-23). **Answered by the operator: DETECT and REPORT, offer per
session** — `docs/decisions.md` D5. Three existing rules are prose: `wrap/SKILL.md` step 3a, and two
same-commit rules (version bump → README check; `SKILL.md` rule → `incidents.md` check). The gap is
the change with no version bump, or one that leaves `docs/guide.md` / `docs/design-notes.md` behind.
**Shape, copying `hooks/archive_offer.py`:** diff this session's committed paths against the docs
that claim to explain them; one line per stale doc (*"`docs/guide.md` last changed at v1.42.0; this
session changed `hooks/wrap_receipt.py`"*); update / file it / skip, **skip is first-class and does
not re-nag**; the verdict is unaffected. **Hard part, design before code — which doc covers which
behaviour:** a path→docs map in the project (explicit, travels, one more file); a convention (zero
config, wrong for other projects); recency only (fires constantly). State the check's horizon next
to it: it cannot see a doc that is wrong without being old.

## B48. Nothing knows how much code has shipped since anyone last read it
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-06` · issue `#46`
Was `agent-reentry` B94 (migrated 2026-09-23). **Answered in D6:** code review is **offered at the
COMMIT step with a running total**; security review is trigger-based. B47's pattern does not transfer
— for docs, detection is free and the fix costs; for code, **the detection is the cost** (an agent
pass). Only *"N source files committed, no review ran"* is free. The operator's correction: a
per-session offer where skip leaves no residue means twenty reasonable skips hide thousands of lines.
So: *"committed 312 lines this session · **1,847 lines across 12 sessions unreviewed since
2026-08-24**"* — per-volume, not per-calendar. A lane batch is then a special case, not a second
trigger. **Security:** when a touched file constructs a `subprocess`, reads/writes `CREDENTIALS.md` /
a token, or talks to the issue host, the offer names `/security-review` instead and says which file.
**The marker (last-reviewed sha) must be committed IN the repo**, not in `state_dir()` (B40); a stale
one over-counts, which fails safe. **Open:** what counts as source (Python and hook JSON, not
Markdown)? Threshold, or always shown at the commit offer? Does a partial review reset the whole count?
**Added 2026-11-28 (his point, 2026-11-07):** the same offer at commit also runs `/verify` when the change is code. The agent runs it; it is never his to remember. Fold into the commit-step offer's design above, not a second trigger.

## B49. A scheduled unattended run that never got going looks identical to one with nothing to do
`Sonnet 5` · effort `medium` · `AFK/Auto` · added `2026-09-06` · issue `#47`
Was `agent-reentry` B89 (migrated 2026-09-23). **Measured:** a 05:00 batch fired into a session left
in `Manual` mode and sat **four and a half hours** on a permission dialog for a read of one backlog
entry, completing only when a human woke and clicked. The mode half is now written in
`docs/running-a-batch.md` (`AFK/Manual` is a contradiction). **What's missing is any way to find out it
stalled:** no commits, no dossier, no handover is *bit-for-bit identical* to "fired, found no eligible
work, stopped early" — which that doc calls the design working.
**Fix — a heartbeat first:** the task's first act stamps `~/.claude/reentry-state/<task-id>.started`
(wall-clock and sha); its last act marks it `finished`. Orientation can then say *"a scheduled run
started 09:29 and never finished"* or *"was due 05:00 and has not started"*. **Extended by the
operator's question** — one reader of `~/.claude/scheduled-tasks/` at session start reporting
**armed** (what will fire, and when — the one that matters), **spent** (offer deletion at wrap, never
unasked), **started-never-finished**. **Rejected:** inferring from mtimes (a 09:48 mtime, and 09:29
recorded nowhere); the plugin setting the mode (cannot, and should not); a kill timeout (a run blocked
on a prompt is not a run gone wrong); the plugin deleting tasks itself.

## B50. Scheduling an unattended run is hand-built from memory every time — it should be `/cairn:schedule`
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-06` · issue `#48`
Was `agent-reentry` B91 (migrated 2026-09-23). The creation half of B49. The 05:00 batch was a
~60-line prompt restating from memory the push prohibition, the sync prohibition, the lane partition,
the dossier shape, the handover and the `AFK`-only rule — all already on disk — then fired into
`Manual` mode. **The vocabulary lacks this case:** `AFK`/`HITL` describe attendance *during a
session the user started*; a scheduled run is a third thing — nobody present until morning, composing
work met cold. `rules/CLAUDE.md` says nothing about it. **Name the case first.**
**The skill should:** (1) compose a short prompt pointing at `docs/running-a-batch.md`, `NEXT.md`,
`BACKLOG.md`; (2) check what it can and **refuse** — tree clean and pushed, eligible `AFK` items exist,
`NEXT.md` present; (3) state what it cannot check before the user walks away — permission mode (`Auto`
or `Accept Edits`, never `Manual`), app staying open, sleep settings; (4) write B49's heartbeat into
the task; (5) name the handover file and dossier prefix from the scheduled start. **Rejected:**
leaving it as prose (written the same day it failed); a recurring nightly cron (fires with or without
safe work); the skill setting the mode.

## B52. `timesheet.py` on a Cursor laptop reports the wrong machine's work, confidently
`Sonnet 5` · effort `medium` · `HITL/Auto` · added `2026-09-04` · issue `#50`
Groomed 2026-11-28: brief merged; stage 2 waits for his answers to the brief's questions.
Was `agent-reentry` B65 (migrated 2026-09-23). Verified from a Cursor shell: the script runs (no Claude
Code import), reads `~/.claude/projects/`, and reports the few *Claude Code* sessions there — read as
"this week's work on this laptop", silently wrong where most hours are spent in Cursor. Cursor does
write transcripts, at `~/.cursor/projects/<slug>/agent-transcripts/<uuid>/<uuid>.jsonl`, but the
schema is `{"role": ..., "message": {...}}` — no `type`, no structured `timestamp`, no `cwd`, no
`custom-title`; user turns carry a clock inside the prompt text, assistant turns none.
**Pick one:** a Cursor backend in the reader, agent-gap duration marked `unverified`; or a
`sessionEnd` hook appending `{session_id, cwd, duration_ms, reason}` to a gitignored jsonl (loses
overlap attribution, survives schema change). **Rejected:** a derived ledger beside `NEXT.md` (a
second store that drifts). **Land the guard first:** refuse, or loudly caveat, when a Cursor transcript
tree exists and `~/.claude/projects/` is near-empty. `timesheet.py` also asserts twice that "Cursor
writes no transcript" — false; fix the comments.

## B53. There is no end-of-WEEK driver, so the timesheet is still something to remember
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-05` · issue `#51`
Was `agent-reentry` B78 (migrated 2026-09-23). Operator: *"a global wrap at the end of the work day…
And then also one for the end of the week that then calculates the timesheets automatically."* Daily
half is B38; this is only the weekly half. A driver that runs `timesheet.py` across every
contributing machine, merges, and leaves the result where it will be found on Monday. **Must NOT ship
before B52 and B54** — today it would be confidently wrong on the machine with most hours, and the
cross-machine transport has an unresolved design defect. **HITL/Plan:** it produces a number that is
billed against; what counts as a week, parallel sessions, and where it lands are the user's calls.

## B54. `timesheet_sync.py` copies whole session transcripts where a digest would do
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-07` · issue `#52`
Was `agent-reentry` B120 (migrated 2026-09-23). **Measured 2026-09-07, running the tool's own
documented command:** it copied **35 files, 88.50 MB** of raw `~/.claude/projects/*.jsonl` to a synced
cloud folder on an employer tenant. Case-sensitive `grep -ral -F` over the copies found the user's
personal-profile terms in up to **19 of 35** files and `CREDENTIALS` in 14 — **an earlier `-i` pass
returned a false all-clear on these files and is not a usable check.** Transcripts quote the profile
every session, so the transcript set is a larger disclosure than the profile the rules already keep
off employer infrastructure. **Exposure resolved:** one event, one machine, about an hour; purged
from both machines and BOTH stages of the tenant recycle bin (a first-stage or local delete alone was
not enough). Diagnostic worth keeping: a cloud **placeholder** (`RECALL_ON_DATA_ACCESS | OFFLINE |
REPARSE_POINT | SPARSE_FILE`, 88 MB Length, 24 KB on disk) is evidence of what the cloud still holds,
and `du` on it proves nothing.
**Still the item — the default:** `timesheet.py` needs **timestamps and project names**; the tool
ships entire transcripts because copying a directory was cheapest. **Options:** (1) sync a derived
per-session digest (`sessionId`, project, first/last timestamp) — kills the disclosure; needs a format
and a reader; (2) keep the transport, move the destination; (3) refuse when the destination resolves
inside a corporate sync folder unless overridden. **(1) is what it should have done from the start.**
The tool is not in any daily sync, so nothing re-uploads unattended — until someone follows the docs.

## B55. `timesheet.py` reports by directory name, not by the billing code timesheets are filled in with
`Sonnet 5` · effort `medium` · `HITL/Auto` · added `2026-09-08` · issue `#53`
Was `agent-reentry` B126 (migrated 2026-09-23; the actual codes stay private). Timesheets are filled
in per **project number and activity**; `timesheet.py` already derives per-project hours and handles
renamed directories via `PROJECT_ALIASES`, but reports by **directory name**, so the last step is
manual mapping from memory. **The gap is one mapping, not a feature:** an optional table, directory →
(project code, group, activity), resolved from the user's private config, **absent by default and
silent when absent**, consumed to emit rows in the timesheet's shape. Codes are employer data; the
mechanism ships, the content never does (the D16/profile split). **Not an id:** a billing code is an
attribution axis and changes when funding changes; an item id must never change — two fields.

## B56. GitLab writes: create and close are proven on a 2021 server; update, label and note are not
`Sonnet 5` · effort `medium` · `HITL/Auto` · added `2026-09-03` · issue `#54`
**Measured 2026-09-28 (SBOLE-NB5), and the answer to "check first" below.** `bsr-tools` (WSL, on the
13.12.15 server) has filed and closed issues through `sync_backlog.py` many times — e.g.
`c3ddb98` (close #85, file #86 #87), `02b215d` (#88), `17c81f4` (close #88, file #89), `e73054e`
(close #86, file #90 #91); 40 of its 42 items carry an issue number. So `issue create --yes` and
`issue close` work against the old server. **Still unproven:** `issue update --description-file`,
`issue update --label`, `label create --color '#…'`, and `issue note` on a closed issue.
**The fix is a manufactured test, not waiting for it to happen:** on a throwaway GitLab project (never
`bsr-tools` or another real repo), a scratch `BACKLOG.md` that forces each of the four writes once, then
reads the issue back with `glab api` to check the server did what the argv claimed. `HITL` because it
writes to the employer's host: it stops for him before the first write and says which project.
Was `agent-reentry` B50 (migrated 2026-09-23). **Check first whether it has run since** — a `glab`
backlog sync has reported success in at least one WSL work repo (see B5), which may already be the
evidence. v1.34.0's GitLab backend was verified for **reads** only; every write —
`issue create --yes`, `issue close` + `issue note`, `issue update --description-file`,
`issue update --label`, `label create --color '#…'` — is pinned by `test_issue_host.py` at argv level,
which proves the intended flags and nothing about the server. `glab api version` on the one instance
used returned **13.12.15** (mid-2021) against `glab` 1.116.0, and `personal_access_tokens/self` 404s
there (a 14.x endpoint). Token scope was measured as `api`, so scope is not the risk. **Watch for:**
`--yes` unsupported (would hang, not fail), `issue note` on a closed issue, `#` in label colours. Any
fix belongs in `GitLabHost`, not callers. **Related:** B7 (the same write path failing on WSL + `gh.exe`).

## B3. "Commits since the last wrap" ignores wraps made on another machine
`Opus 5` · effort `high` · `HITL/Auto` · added `2026-09-23` · issue `#3` · closed `2026-11-29`
**Merged into B122 at the 2026-11-29 triage**; the entry below is copied there.
`reentry_state.unwrapped_commits()` counts `rev-list <.last_wrap>..HEAD`, and `.claude/.last_wrap`
is gitignored — so it only knows wraps made on the machine reading it. A wrap on one machine,
pulled to another, makes the second raise **"THE LAST SESSION DID NOT FINISH CLEANLY — N commits
since the last wrap"** (`session_orientation.py` ~l.709, `dirty_tree_warning.py` ~l.146) about
work that was wrapped properly.

**Observed 2026-09-23, `workspace` on SBOLE-NB5:** 12 commits flagged. NB5's marker said `6b4fdaa`;
NB1 had since wrapped twice (`df5378f`, `323d835`, each with a CHANGELOG entry and a `NEXT.md`
rewrite), and the rest were committed inbox/backlog captures. Reconciling it cost a session's
first round of work and found nothing wrong.

**Proposed fix:** count from the NEWER of the local marker and the newest commit reachable from
HEAD that is wrap-shaped — touches both `CHANGELOG.md` and `NEXT.md`, or subject starts `wrap:`.
`last_commit_is_wrap_shaped()` already sits beside it and only looks at HEAD; generalise it to
"newest such commit" (`git log -1 --format=%H -- CHANGELOG.md` intersected with `NEXT.md`, scoped
by `_scope(root)`).

**Ruled out:**
- **Tracking the marker in git** — every wrap would commit it, and two machines wrapping the same
  day conflict on it. The gitignore is deliberate (`reentry_state.py` docstring).
- **Changing `wrap_receipt.py`** — not needed. The receipt is the verdict and keys to the session
  baseline, not this count; this is only the orientation's nudge. Leave the receipt alone.

**Accepted risk:** a session that commits CHANGELOG + NEXT.md together without running `/cairn:wrap`
reads as wrapped here. That commit IS the substance of a wrap, and the receipt still catches the
missing steps, so the D4 false-wrap failure does not recur through this path.

**Why it matters:** this box also carries uncommitted-file warnings. Firing it on every machine
switch — his normal NB1↔NB5 pattern — trains him to skip it (the cry-wolf boundary, `item_open.py`).

## B4. A merged feature branch reads as in-sync, so the orientation shows a stale NEXT.md silently
`Opus 5` · effort `high` · `HITL/Auto` · added `2026-09-23` · issue `#4`
The divergence banner compares HEAD to `@{u}`. A checkout left on a feature branch after its MR
merged is `0 0` against its own upstream with a clean tree — no banner, no warning — while the
default branch has moved on and rewritten `NEXT.md`. The orientation then relays the branch's copy.

**Observed 2026-09-23, NB5 WSL `bsr-tools`:** sat on `feat/pen-test-headers-53` after MR !5 merged.
`0 0` against `origin/feat/pen-test-headers-53`; `master` was **41** commits behind `origin/master`
by the time it was noticed (3+ at first sighting), and those commits included wraps rewriting
`NEXT.md`. Fixed by hand: `git switch master && git merge --ff-only origin/master`.

**Candidate fix:** when the current branch is not the default branch, also compare HEAD to
`origin/<default>` (from `git symbolic-ref refs/remotes/<remote>/HEAD`, remote taken from `@{u}` —
several repos' upstream is not `origin`). If HEAD is an ancestor of it (`merge-base --is-ancestor`),
say *"this branch is merged; <default> is N ahead — switch?"*. Offer, never switch unasked.

**Ruled out:** comparing to the default branch always — an unmerged feature branch is legitimately
behind master, and warning on every one would be wallpaper. The ancestor test is what makes it
specific to the merged-and-forgotten case.

## B6. `/clear` starts a new session with no baseline, so its wrap reads `CAIRN UNKNOWN`
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-23` · issue `#6` · queued
**Root cause, measured 2026-09-23 on NB5 (CLI, WSL, `bsr-tools`):** `/clear` gives the session a
**new `session_id`** (a new transcript file, `8116a414…`, whose first entry is the `/clear` itself)
but cairn stamps no baseline for it, on two layers:
1. `hooks/hooks.json` — the `SessionStart` matcher is `startup|resume`, so the hook never runs on
   `source: clear`.
2. `hooks/session_orientation.py` `_is_reentry_moment()` — even if it did run, `main()` returns on
   `clear`/`compact` **before** `wrap_receipt.stamp_baseline(root)`.

So every receipt taken after a `/clear` is `CAIRN UNKNOWN`, even when the whole wrap ran (the
`bsr-tools` session this was found in: CHANGELOG, NEXT.md, commit and push all verifiably happened,
receipt `UNKNOWN`, then the next session opened with "did not finish cleanly"). **Not WSL- or
CLI-specific:** it happens anywhere `/clear` is used. The session started from the project dir, so
this is not B5 or the parent-dir case.

**Also wrong:** `skills/wrap/SKILL.md` (the model-switch table) says `/clear` "keeps the session's
identity". The transcript shows a new session id.

**Likely fix (decide in Plan):** add `clear` to the matcher, and in `main()` stamp the baseline for a
`clear` source **silently** (no relay, since the 2026-08-22 incident about relaying the queue
mid-session still applies), then return. `compact` keeps its session id, so it stays excluded. Open
question: should a `clear` also count as a re-entry for relay purposes, since the context really is
empty afterwards?

## B5. The wrap receipt cannot verdict a sibling repo — hit 3x in one legitimate multi-repo session
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-23` · issue `#5`
`wrap_receipt.py --record` against any repo other than the session's own project prints `CAIRN
UNKNOWN` ("no session baseline to compare HEAD against"), even when that repo is clean, committed
and pushed. **This is the case B2's fix deliberately left out** (`docs/decisions.md` D26: *"rooted
in project A, working in project B … falls to UNKNOWN — covering it would put the cost on every
ordinary session"*).

**Observed 2026-09-23:** one session worked across `bsr-tools`, `workspace` and `cairn`; 2 of the 3
repos could only ever read `UNKNOWN`. The same pattern again the same day: a `workspace` session on
NB5 committed to `cairn` and to WSL repos. Cross-repo work is his normal pattern, not an edge case.

**Why it matters:** the rules make the receipt the one thing to trust over English. A mechanism that
cannot answer for most of the repos a session touches pushes the verdict back onto prose — the
failure it exists to prevent.

**Decide before building (hence Plan):** is D26's cost estimate still right given it now fires
routinely? A cheap option to cost: stamp a baseline for a sibling repo lazily, on the first write
the PostToolUse recorder sees there (`touched_repos.py` already records which repos were touched),
so the cost lands only on sessions that actually cross repos. Not related to agent-reentry B143
(no-baseline reads SKIPPED in the session's OWN repo).

**Same pattern in `tools/sync_backlog.py` (seen 2026-09-23):** run from inside `cairn` during a
`bsr-tools` session, it synced **`bsr-tools`** ("synced with issr/bsr-tools"). It resolves the
project from the session and ignores the cwd, and it has no `--root` flag. Setting
`CLAUDE_PROJECT_DIR=$PWD` works around it. That run wrote nothing, but only because nothing had
changed in bsr-tools.

## B62. A machine inbox: show the GitHub issues labelled for THIS machine at session start
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-25` · issue `#62`
**Asked for 2026-09-25**, the durable half of `workspace` D8. One user can have several hubs that no
single machine opens. This user has two repos called `workspace`: a private GitHub one for the personal
machine, and one on the employer's GitLab for the work laptops. So a machine-gated watch filed in the
wrong hub never surfaces where it's needed.
Routing by hand (D8 option 1) fixes each case. This fixes the class.
**Shape:** issues on one GitHub repo, the user's inbox (their private personal hub), labelled
`machine:<id>` with the id from `MACHINES.md`. The orientation lists the open ones for this machine in
every session, whatever project is open, from a cache the detached refresh keeps (no network on the
hot path, same as the inbound-issue cache). Opt-in via an env var beside `REENTRY_PROFILE_SOURCE`, so
a stranger's install is silent. Any machine with `gh` can file into it. On 2026-09-25 a work laptop's `gh` was
already the user's personal account with `repo` scope, so the work laptops can write today.
**Ruled out:** `glab` on the personal machine filing into the employer host (puts an employer token on a
personal machine); a file in `cairn-private` (no phone access, and B112 gave that repo one job on
purpose); a corporate planner such as Microsoft Planner (employer tenant, and not readable by agents there). **Open for the plan:**
how an inbox item is closed (by the machine that acts on it, and with what evidence), and whether it
also lands in that hub's `BACKLOG.md` or stays a session-start line only. `HITL/Plan` because the
design is still open.

## B60. Native Windows without Git for Windows can't run any hook since v1.61.0
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-25` · issue `#60`
Accepted cost of D31. When Git for Windows is absent, Claude Code runs shell-form hooks through
PowerShell (code.claude.com/docs/en/hooks), which can't start `sh "…/run.sh"`. Before v1.61.0
the bare `python "…"` command ran there. The README now lists Git for Windows as a Windows
prerequisite. The bet is that nobody using a git-centric plugin lacks it, and that bet is
**unmeasured**.

Reopen only if someone is actually seen in that configuration. **Options then:** a PowerShell
twin (`run.ps1`) plus a way to pick it. `hooks.json` has no per-platform branch, and the `shell`
field is per hook, not per OS, so that "way" is the whole problem. Or exec-form `args`, if a
future Claude Code adds per-platform commands. Rejected already (D31): a sh/PowerShell polyglot
command string, because of CommandNotFound noise on every PowerShell hook call.

## B67. The `next-id` marker has two readings, and the parser and the people disagree
`Opus 5` · effort `high` · `AFK/Auto` · added `2026-09-26` · issue `#65`
Found in the 2026-09-26 overnight batch's bookkeeping. `backlog_file.next_id()` returns
`max(parsed, marker, origin) + 1`, so the code reads `<!-- next-id: N -->` as **the highest id already
spent**. The name, and every hand edit, read it as **the next free id**: the 2026-09-25 wrap filed B64
and set the marker to 65 ("next-id moved from 62 to 64, because filing B62 had left it behind" in
`CHANGELOG.md`), after which `next_id()` answered **66**, skipping 65. The direction is the safe one (it
skips, never collides), which is why nothing has failed, but a hand edit made in the other reading
could lower the floor by one. **Decide:** keep the code's semantics and say so where people edit it
(the marker comment `render()` writes, `docs/file-formats.md`, the wrap skill's backlog step), or
rename the marker (`<!-- last-id: N -->`, reading the old spelling on the way in). Either way the
parser keeps accepting the old marker. B65 was never filed; nothing needs renumbering.

**It has now COLLIDED (2026-10-02, SBOLE-NB5), so "the safe direction" no longer holds.** A `workspace`
session filing a cairn item read `next-id: 103` as "next free" and wrote `## B103.`. But B103 already
existed (#114, hand-written in `0bb6347`; the sync in `f5b608e` raised the marker 102 → 103 to match).
It was only caught because a `--dry-run` listed "B103" against both #114 and a new issue, and was
renumbered by hand to B104 (#117). **And the sync did not refuse:** with two `## B103.` headings in the
file, both the dry run and the real run went ahead and filed an issue for the second. B79's
`duplicates()` only feeds `summary_lines()` at session start, so a duplicate made mid-session goes out to
the host before anything flags it. **Add to the fix:** `sync_backlog.py` refuses, the same way it refuses
unparseable headings, when `duplicates()` is non-empty, before any host call.

**Absorbed B144 (#186) at the 2026-11-29 triage.** His call settles the "decide" above: rename the marker (read the old name, write the new). Its entry, verbatim:

In `hooks/backlog_file.py`, `<!-- next-id (quoted): N -->` is a floor: `read_next_id_marker()` returns N, `next_id()` returns max(items, marker, origin) + 1, and `write()` stores the highest id spent. So `next-id (quoted): 167` means B167 is taken and B168 is next. The name reads the other way.

On 2026-11-23 an agent read it as "next free", called the sync's 167 an off-by-one and hand-edited it to 168 (reverted). An earlier hand edit in the same repo left it at 165 when the highest item was B164, which suggests the same misreading. The over-read is harmless (the floor only rises and wastes an id); an under-read would reuse an id.

Fix (user's call: "the name needs to be improved"): rename the marker to say what it holds, e.g. `last-id` or `highest-id-used`. Read the old and new names, write only the new one, so files on every machine migrate on their next sync. A comment under the old name is not enough.

Ruled out: changing its meaning, because existing files on several machines rely on the floor semantics (B75, B80).

Moved from the user's work `workspace` backlog (B168 there).

**Absorbed B147 (#183) at the 2026-11-29 triage, as evidence, not a bug:** in ai-coach on 2026-11-22 the sync wrote `next-id: 346` after B346 was filed. That is correct under the floor reading, and the report expected "highest + 1", the same misreading the rename fixes.

## B71. Wrap: act on sync_backlog dangling-citation warnings inline; prefer gh/glab for cross-repo backlog items
`Sonnet` · effort `medium` · `AFK/Auto` · added `2026-09-26` · issue `#69`
Two related findings from an ai-coach wrap session (2026-09-26), both about how an agent
should behave when cairn-relevant work surfaces from inside a *different* project's session.

### 1. A named, unambiguous sync warning got deferred instead of fixed

`sync_backlog.py` closed ai-coach's B141 and printed:

    backlog: 3 reference(s) elsewhere still name an item this sync is about to drop (B141) —
    they will point at nothing once BACKLOG.md is rewritten; fix them by hand:
      · BACKLOG.md:1319 — ...
      · BACKLOG.md:1709 — ...
      · BACKLOG.md:1724 — ...

The session reported this to the user as a heads-up for later ("doesn't block anything —
a note for whoever next touches those entries") instead of just fixing it. The user pushed
back: *"why didn't you do this automatically?"* — correctly. The warning named exact files,
exact lines, and an unambiguous fix (repoint the citation to the CHANGELOG entry that has
the real narrative). There was no judgement call left to defer.

**Proposed fix:** `skills/wrap/SKILL.md` step 8a (or wherever `sync_backlog.py`'s output is
handled) should say plainly: a dangling-citation warning is fixed in the same wrap turn it is
printed in, not logged as a note — unless the fix is genuinely ambiguous (multiple plausible
targets, or the citation's meaning is unclear), in which case *that* ambiguity is what gets
surfaced, not the mechanical fact that something needs fixing.

Part 2 (cross-repo backlog items go through gh/glab) moved to B99 at the 2026-11-29 triage.

## B73. Offer "do N covers N, M" when a queue item can run other queued AFK items as its own lanes
`Opus 5` · effort `high` · `AFK/Auto` · added `2026-09-26` · issue `#74`
**Requested 2026-09-26**, on seeing the orientation say that queue item 1 (B70) runs items 2 and 3
as background worktree subagents, so one "do 1" covers all three: *"I like this, we should provide
this as an option when it's possible."* Today that only happened because B70's hand-written brief
said so. Nothing in the mechanism detects or offers it.
**Why it matters:** the user does not want parallel sessions, because they have overlapped before.
One attended session that also drives the queued AFK items as lanes uses the tokens that would
otherwise go unspent, without a second session to remember or collide with. It is the
`docs/running-a-batch.md` shape, but attended and started from a single queue pick.
**When it is possible** (all of these must hold, and most are already rules in `running-a-batch.md`):
the extra items are `AFK` (a lane cannot ask the user anything); their owned files are disjoint from
each other and from the lead item; at most four lanes run at once; each lane runs at its own item's
model (`Agent` `model:`) with `isolation: "worktree"`; lanes touch no shared file (`NEXT.md`,
`BACKLOG.md`, `CHANGELOG.md`, `README.md`, `docs/decisions.md`, `plugin.json`), and the lead session
does all the bookkeeping. A `HITL` lead item is fine, and arguably the best case, because the user is
present to review each lane when it reports.
**Design to decide:** (a) the wrap writes it: when refilling the Queue, it checks the AFK items'
briefs for owned files, and if they are disjoint it adds a `with: 2, 3` marker to the lead item. The
orientation prints "do 1 also runs 2 and 3 as lanes". (b) `/cairn:next` works it out at pick time
from the briefs. (a) is recommended: it is decided once, with the whole file in view, and it is
visible before anyone picks. (b) re-derives it on every pick and hides it until then. Either way a
brief has to declare its owned files, which briefs do not do consistently today. Declaring them is
probably the first step.
**Where:** `skills/wrap/SKILL.md` (queue refill, step 7), `skills/next/SKILL.md` (step 6), the
orientation hook's queue rendering, the brief template, and `docs/running-a-batch.md`.
**Ruled out:** a second parallel session per item, because the user has rejected that.

## B74. The orientation should say when the weekly allowance resets, and how much AFK work is runnable
`Opus 5` · effort `high` · `AFK/Auto` · added `2026-09-26` · issue `#75`
**Decided 2026-09-26 in B70's planning session: file it, don't build it yet.** The weekly allowance
is use-it-or-lose-it, but the only place the reset time lives is the user's profile (prose, in their
private store). So nothing reminds anyone on the day it matters. By the time someone notices unused
budget, the reset has usually passed. The orientation already prints `N runnable AFK`, and it is the
one thing read every session.
**Design:** an optional `resets:` declaration mapping account → weekday + local time (e.g.
`work: Sun 16:00`, `private: Thu 15:00`), plus which account each machine uses. `MACHINES.md` already
maps hostname → machine id, so the account can sit beside it or in the profile. The orientation adds
one line when the reset is less than about 48h away: `work allowance resets in 29h · 24 AFK items
runnable`. **Do not print a percentage used:** `tools/measure_usage.py --window` measures only the
5-hour window, and inventing a weekly figure is the bare-constant failure. If a real weekly source
appears later, add it then. **Silent when undeclared**, the same as every other opt-in, so a stranger's
install is unchanged.
**Where:** `hooks/session_orientation.py` (the line), the reader (MACHINES.md or the profile, which
has to be decided), `docs/file-formats.md`, and the README's opt-in list. **Ruled out:** hard-coding
this user's reset times anywhere in the plugin, since they are personal and the plugin is public.

## B77. Guard `main` against unattended pushes with something stronger than permission patterns
`Opus 5` · effort `high` · `HITL/Auto` · added `2026-09-26` · issue `#78`
**From B69's lane (v1.64.0), dossier `docs/review/archive/2026-09-26-1225-lane-b69.md` §5.** `.claude/settings.json`
now **asks** before every push that can reach `main`. A local unattended run therefore stalls rather than
pushes. But patterns cannot close everything: quoted or escaped verbs, git aliases, `exec`/`xargs`
wrappers, `GIT_CONFIG_*` injection, globs, and a run writing a script and executing it with an allowed
interpreter. That last one cannot be closed by a pattern or a hook. The `afk/` and `tools/*` allows also
match six push forms and some sync forms by construction, so the `ask` rules are load-bearing. And the
routines docs say a cloud routine runs "without stopping for approval", which may mean `ask` is simply
approved there. The cloud dry run tests that.
**The strongest candidate is GitHub-side:** the routines docs say a routine **refuses to push to a
protected branch**
(https://code.claude.com/docs/en/routines.md#repositories-and-branch-permissions). Routines push as the
user's own GitHub identity, so a ruleset cannot tell a routine from him at GitHub. But the refusal is
the routine's own check, so protecting `main`, while his attended pushes still work through an admin
bypass, may stop routines cold. **Unverified.** Test it on a throwaway repo before relying on it.
Changing a repo setting is his to approve (HITL).
**Also proposed:** a project `PreToolUse` push-guard hook that resolves a push's real destination with
`git push --dry-run --porcelain` and refuses anything that reaches `main`, plus a `pre-push` git hook
(its limit: it is not installed in a fresh cloud clone unless `core.hooksPath` is committed and honoured).
**Ruled out:** `deny` in `settings.json`, because it also refuses his attended wraps (his decision,
2026-09-26).

## B79. Review the unattended `afk/` PRs in Cursor's diff view, and say so where the review is queued
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-27` · issue `#79`
**From B57's plan (2026-09-27), D43.** `AFK` items run in Claude Code and each pushes one `afk/…` branch
and PR (D39). Reviewing those is `HITL` work that Cursor does better than a terminal: the whole diff
in the editor, file by file, with inline edits. W6 is exactly this job. **To decide:** whether W6's
brief and the wrap's `afk/` push-stop wording name Cursor as the preferred harness for the review,
and whether `cairn-next` should offer to open the PR's branch. **Not this:** routing `AFK` items to
Cursor, which D43 rejected.

## B80. A cross-model second opinion before a `HITL` merge, on the cheapest non-Anthropic model
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-27` · issue `#80`
**From B57's plan (2026-09-27).** Cursor ships `review` and `review-security` built-in skills and
non-Anthropic models (Grok, Cursor's own Composer, GPT). A review of a Claude-written change by a
different model family catches a different class of mistake. It should use the cheapest such model
on the Pro licence. **Not `Auto`:** it can route to a Claude model, and then the review is not a
second opinion. **Probes first, both unverified:** which models are cheapest on the licence, and
whether `Auto` reports which model it used. **To decide:** where in the wrap, or in the `afk/` PR
review (B79), the step sits, and whether it is offered or required.

## B81. Team install for colleagues who use Cursor only
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-27` · issue `#81`
Brief: [briefs/cursor-team-install.md](briefs/cursor-team-install.md). Pulled to refill the Queue at B57's wrap, 2026-09-27.
**Taken off the Queue 2026-09-28, kept in the backlog.** He knows of no colleague who uses only
Cursor, but several who use only Claude Code, so B86 (the Claude Code team install) took its slot.
Kept on purpose: no such colleague *today* is not a reason to drop the option.
**From B57's plan (2026-09-27).** This is the Cursor half of the aim that "a stranger installs from
this repo and orients in their own project with no manual setup". Cursor has team marketplaces and
account-level installs (cursor.com/docs/plugins). An account-level install lands on every machine
that shares the account, which is right for cairn and wrong for anything machine-specific (the
requirements report, §3). **Unverified:** whether a team marketplace can host a GitHub repository
that is not in the team's organisation, and whether auto-refresh needs the Cursor GitHub App on
`superbole/cairn`. Blocked on nothing; start from `README.md`'s "Using it from Cursor".

## B83. Make the wrap receipt measurable in Cursor (today it reads `CAIRN UNKNOWN`)
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-27` · issue `#83`
**From B57 (v1.65.0), `plugins/cairn/cursor/gaps.md`.** The receipt's baseline is keyed by session id
(B72: never machine-global). Cursor gives hooks a `session_id`, but the agent's shell, where
`wrap_receipt.py --record` runs, had no session variable (checked 2026-09-26). So every Cursor wrap
reads `UNKNOWN`. That is honest, and D38 makes it harmless, but it is blind. Cursor processes also
ignore any inherited Claude session id since v1.65.0, because a Cursor window launched from a Claude
session carries that id. **Candidates:** a `beforeSubmitPrompt` hook stamps `{project → session_id}`
and the receipt adopts it only when exactly one live Cursor session holds that project; or a probe
finds a session variable in a later Cursor. **The constraint to respect:** B72's reverted
machine-global stamp. Two concurrent chats in one project must not share a baseline.

**Probe passed 2026-11-02, on this machine, in the agent shell.** `CURSOR_CONVERSATION_ID` is set. `wrap_receipt.py` does not read it, so this wrap still prints `CAIRN UNKNOWN`. The id is per chat, which is the shape that keeps two chats from sharing a baseline. Stops at the plan for how the receipt adopts it. Do not stamp a baseline late: that hashes the current files as session start and turns a blind receipt into a false one (B11).

## B84. "Burn tokens": a named `/cairn:burn` that schedules ONE persistent task and survives Manual
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-27` · issue `#91`
**Found 2026-09-27, NB1.** The 03:00 firing (`cairn-lane-batch-2026-09-27-0300`) did fire, and the VPN held.
It stalled on its 6th command at 03:01 and sat until a human approved at 09:44. The command was
`git show origin/main:BACKLOG.md > "$TEMP/bl.md"; sed -n …`. `sed` is not on the allow list, and a
redirect to a file outside the project is not covered either, so in `Manual` it became a prompt. The
next stall was the same shape: `python plugins/cairn/tools/run_tests.py … > "$TEMP/b61-tests.txt"`. The
allow list (D39, B69) is right. The prompt text still let the run write commands outside it. Third
Manual stall in a row (2026-09-06, 2026-09-25, 2026-09-27).
**Three fixes, one item:**
1. **One persistent task, rescheduled, not a new one-shot each night.** The app stores tool approvals
   on the TASK and reapplies them on later runs, and the mode is set per task in the Scheduled
   sidebar. A fresh `taskId` every night throws both away, which is why Auto has to be set again
   every time. Keep `cairn-burn` and move its `fireAt` with `update_scheduled_task`. **Unverified:**
   whether a mode set on a task survives into its next firing. Test it on the first reuse.
2. **The prompt forbids the shapes that miss the allow list:** no `>`/`>>` redirects, no `$VAR`, no
   `sed`/`awk`/`cat` (use Read/Grep/the file tools), no `cd && …` into paths outside the repo. The
   task prompt is where the allowed shapes are named, so name them. Alternatively, add narrowly
   scoped allows (e.g. `Bash(sed -n *)`). Weigh that against D39's point that `*` spans spaces.
3. **A named command and a reminder.** He never knows what to call this. It is a local scheduled task
   (a "routine" is the cloud kind) running `docs/running-a-batch.md`. Name it **the burn**: `/cairn:burn`
   picks the AFK items, creates or reschedules `cairn-burn`, and ends with a preflight checklist he
   acts on while still at the keyboard: set the task to **Auto** in the Scheduled sidebar (first time
   only, if 1 holds); reconnect the VPN (TOTP, see W7); lid open; app open. The SessionStart hook
   already lists registered tasks, so it can also print "a burn is scheduled; is it set to Auto?"
   when `cairn-burn` has a future `fireAt`. Rename the doc's "lane batch" to "burn" where it is
   user-facing.
**Ruled out:** `defaultMode` in the project file (D39: `auto` is ignored there). Push notifications as
the reminder (blocked on the work account). A cloud routine (GitHub blocked on the work account).

## B86. Team install for colleagues who use Claude Code only
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-28` · issue `#93` · queued
Brief: [briefs/claude-team-install.md](briefs/claude-team-install.md). Took B81's Queue slot 2026-09-28.
**He said, 2026-09-28:** he knows of no colleague who uses only Cursor, but several who use only
Claude Code. One person can already install cairn from the marketplace (README). What is missing is
a way to hand it to a team without walking each person through it, and a check of what a colleague
who is not the maintainer actually gets on first run. B81 (the Cursor-only version) stays in the backlog.

## B87. When the checkout is behind, orient from origin's `NEXT.md`, and never start an item on a stale base
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-28` · issue `#94` · queued
**Found 2026-09-28, SBOLE-NB5.** `main` was 50 commits behind `origin/main`. The banner said so, but the
queue it printed came from the stale local `NEXT.md`: two of its three items had already been replaced
on origin, and a new decision (D37) wasn't shown. The agent had to `git show origin/main:NEXT.md` by
hand to give a true answer. He agreed the fix below ("then the user is never seeing a stale queue").
**Shape:** when HEAD is strictly behind `@{u}` and `NEXT.md` has no uncommitted or unpushed local
change, print the orientation from `git show @{u}:NEXT.md`, labelled *from origin, local is N behind*,
then offer the pull. It's a local read of a ref the detached fetch already updated, so the hot path
still makes no network call. If `NEXT.md` *does* have local changes, show the local file and say
origin differs; don't merge the two.
**The case he asked about, a pull refused and then an item started that exists only on origin:**
the brief is not on disk, the item may already be done on another machine, and any id minted
collides (B33: 19 behind, four items collided). So the agent must not start it on the stale checkout.
**Decided 2026-09-28 (D46): decline until he pulls.** Say in one line that the item exists only on
origin and a pull unblocks it. A worktree off `origin/main` was considered and rejected: he doesn't yet
follow worktree workflows.
**Related:** B4 (a merged feature branch reads as in-sync), B33/B34 (concurrency), B36, B58.

## B88. "Where do I run what?" — an SOP, and a cross-project search that crosses Windows and WSL
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-28` · issue `#95`
**Asked for 2026-09-28:** *"I'm still having issues with knowing where I should be running what
from … This needs a plan session."* The trigger: asked about Planner/Outlook ingestion, the agent searched
only `cairn`, said nothing existed, and was wrong. The flows, the reader (`scripts/propose-queue.ps1`)
and the `inflow` brief all live in `workspace`, on purpose (cairn D20: cairn doesn't grow an
employer-specific Graph client). The layout is correct, and neither he nor an agent can find things in it.
**Two halves, one plan session:**
1. **The SOP.** A short written procedure: which machine, which repo or hub (there are two `workspace`s),
   Windows or WSL, Claude Code or Cursor, for each kind of work. It is his, so it probably belongs with
   the profile or in `workspace`, not in the shipped rules. The plan decides where.
2. **A cairn tool: find which project owns X.** A search over every opted-in project's `NEXT.md`,
   `BACKLOG.md`, `docs/decisions.md` and briefs, across **both** sweep roots. Today the sibling sweep
   is per-cwd and never sees Windows and WSL together (B36). Candidate: `/cairn:find <term>`, and a
   rule that an agent runs it before saying something does not exist.
**Would graphify have helped? Measured, no:** `workspace` B62's graphify test (2026-09-27) had the graph
beat grep on 0 of 3 questions, and it maps code inside one repo, not who owns what across repos.
`workspace` B64 (orientation maps in each repo's `AGENTS.md`) is the code-level half of this problem.
**Would ponytail have helped? No:** github.com/dietrichgebert/ponytail (read 2026-09-28) is a YAGNI
guide that steers an agent toward writing less code, and it works inside one project. It doesn't search
across repos or record who owns what. **Related:** B31 (cross-project roll-up), B36.
**More evidence, 2026-09-29 (NB5).** A Windows desktop session in the `SBole/workspace` hub was used
to change the WSL-homed `bsr-tools`. Read/Edit refused the path (`blockReadsOutsideWorkingDirectories`),
so it edited scratchpad copies and `wsl cp`'d them back: whole-file overwrites, no reviewed diff, and a
CRLF risk. The SOP needs a rule for that moment: **stop and name the session to open; never work
around the boundary.** The hub now says so in its `AGENTS.md` (its `docs/decisions.md`, 2026-09-29).
**One unknown decides the SOP's WSL line.** The desktop-app WSL docs (code.claude.com/docs/en/desktop-wsl,
read 2026-09-29) list plugins as not working there yet. If so, cairn is silent in every desktop WSL
session, and WSL repos should go to `claude` in a WSL terminal instead. Being tested on NB5
(`SBole/workspace` W7, brief section dated 2026-09-29); the result gets written here.
**RESULT, 2026-09-30 (NB5): PASS.** A new desktop-app session with the WSL environment in `bsr-tools`
printed cairn's orientation and queue on "hi" (newest cairn cached in WSL is 1.60.0). Plugins
DO load there, so the docs page is stale or wrong for cairn. The SOP's WSL line is the desktop app's WSL
environment, same as a `claude` terminal in WSL. Not measured: whether the staged-review guard and the wrap
receipt fire there too; only the SessionStart hook was seen.

## B89. An issue-finding scan: a scheduled AFK run that files findings into each project's `INBOX.md`
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-28` · issue `#96`
**Asked for 2026-09-28:** *"I'm struggling to find time to get to everything and a bot that can log
issues sounds wonderful right now!"* 13 of 17 tracked projects (Windows and WSL) have empty or nearly
empty queues. He corrected the reading of that: an empty `NEXT.md` means nothing *has been added
yet*, not that nothing needs doing.
**Shape agreed in chat:** a local scheduled task on NB5 (cloud routines can't reach GitHub or the
work account), running as B84's "burn" so it spends the weekly allowance before the reset. For each
project on an opt-in list he keeps, it reads the code and writes up to N findings as `INBOX.md`
bullets. `INBOX.md` is the existing seam that cairn triages at session start, so no new mechanism is
needed to surface them. It commits locally and doesn't push (AFK). It never files to the issue host
directly, because the file is the writer and the host is the copy.
**Will it find issues nobody has identified? Yes, of the kind a code reviewer finds:** bugs, failing or
missing tests, dead code, committed secrets, stale dependencies, docs that contradict the code,
TODO/FIXME debt, and a first seed backlog for a project that has none. **No, for product-level gaps**
(what users need next); those need him. Each bullet must carry `file:line` evidence and be deduped
against `BACKLOG.md`, `NEXT.md` and `INBOX.md`, or the inbox becomes noise he learns to skip.
**Open for the plan:** reaching WSL projects from a Windows task (B36), the cap per project per run,
which model scans (cost against the allowance), and how a rejected finding stops being re-filed.
**Related:** B84, B74 (the reset and how much AFK work is runnable), B31.

## B90. Auto-mode approvals pile up as one-off exact-command rules, and cairn's command shapes cause most
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-29` · issue `#97`
**Asked 2026-09-28:** why a Windows session in a hub kept stopping for approval on read-only commands
in Auto mode. **Measured in that checkout on NB5, 2026-09-29:** `.claude/settings.local.json` held 23
allow rules, 8 of them one-off compound strings like `Bash(cd "<plugin cache>/1.58.0" && grep -rn ...)`.
Each approval is saved as that exact string, never matches again, and so never reduces a future prompt.
**The shapes that prompted are the ones cairn leads an agent to write:** `cd` into the plugin cache to
read hooks, `git -C` on sibling repos, `git fetch` (writes `.git`, a protected path that still prompts
in Auto mode per code.claude.com/docs/en/permission-modes), `wsl.exe` hops, and `&&`/`;` chains that
mix a fetch with reads. One prompt, `sed -n '/^## Queue/,/^## Decisions/p' NEXT.md | grep ...`, has no
documented cause; the guess (unchecked) is that `sed` can write, so it isn't classed read-only.
**Fix directions for the plan:** (1) rules text: one command per call, absolute paths, no `cd`
outside the working folder, fetch in its own call; (2) a vetted set of pattern allow rules for
cairn's own read-only calls (`git -C * status|log|rev-list|diff`, the `--check` tools) that
`check_settings.py` offers to add; (3) say so when `settings.local.json` is full of one-off compound
rules. **Check B77 first:** any allowlist here must not widen what can push to `main`.
The per-checkout cleanup is `SBole/workspace` B69.

## B91. The leak detector ignores a new state dir for the suite checkout's own slug
`Sonnet 5` · effort `medium` · `AFK/Auto` · added `2026-09-29` · issue `#99`
Accepted with #88 (B75), not queued. A test that writes the checkout the suite is running in is ignored, because that checkout is a real worktree. Refusing to ignore that slug fails the suite whenever it runs inside a live worktree, which is how a batch re-runs its own lanes. An unrecognised name still fails the run. Do not close this by blaming every real worktree.

**Narrowed 2026-11-07 (#158).** `run_tests.py` no longer passes the session variables to test children, so a leak via `project_root()` is blamed. Still ignored: a test that names the checkout path itself, or `chdir`s to it. Left open for that residue.

## B92. sync_backlog: an interrupted run re-files items it already created, and pull then re-imports the duplicates
`Opus` · effort `high` · `AFK/Auto` · added `2026-09-29` · issue `#98`
**Found 2026-09-29 in `ai-coach`.** `tools/sync_backlog.py` was started from the Bash tool. That shell's sandbox made network calls slow, so the call hit its 180s timeout and was stopped. By then it had already created GitHub issues #217 and #218 for B174/B175, but it never wrote `issue #N` back into `BACKLOG.md`. The next run, from PowerShell, saw two items with no issue and filed them again as #219/#220. On a later sync, the pull step imported #217/#218 as new items B177/B178, duplicating both.

**Why it matters:** an interrupted sync duplicates work, and the next wrap re-imports the duplicates as inbound items. Those look like someone else filed them.

**Fix shape:** before filing an item that has no `issue`, search the open issues for an exact title match, or a `Synced from BACKLOG.md (item Bn)` footer, and adopt the match instead of creating a new one. Or write each issue number back to the file right after its create, not in one batch at the end.

Cleanup done by hand: #217/#218 closed as duplicates, B177/B178 removed.

## B94. Map Claude family and effort onto Cursor and Grok model slugs
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-29` · issue `#101`
**Triaged from INBOX.md at the 2026-09-29 wrap; nothing decided yet.** Captured verbatim below. It needs his
call on whether a non-Anthropic row may stand in for a family (D45 says off-scale: name it and ask) or only
records effort, and whether the preamble should name slugs at all (D47: the label is the family). Stops at the plan.

**Map Claude family and effort onto Cursor and Grok.** Captured 2026-09-29. Not decided. D45 still says Cursor `Auto` and any non-Anthropic model (Grok, Composer, GPT) is off the scale: name it and ask, do not call it above or below. D47 says the label is the family, Haiku < Sonnet < Opus < Fable, and effort is separate. The preamble says `high` is that model's thinking or Max variant and `medium` is the standard one, and to pick the current model of the family. It names no slug. The slugs below are the ones this session's subagent list offered on 2026-09-29. The picker may have more. A blank cell means it was not in that list, not that Cursor lacks it. Two Sonnet highs were both listed, so "current of the family" is not one slug.

| Claude label | effort | Cursor slug, Claude | Cursor slug, Grok |
|---|---|---|---|
| Haiku | high | `claude-4.5-haiku-thinking` | `grok-4.7-high` |
| Haiku | medium | | `cursor-grok-4.6-medium` |
| Sonnet | high | `claude-sonnet-5-5-high` and `claude-4.5-sonnet-thinking` | `grok-4.7-high` |
| Sonnet | medium | | `cursor-grok-4.6-medium` |
| Opus | high | `claude-opus-5-thinking-high` | `grok-4.7-high` |
| Opus | medium | `claude-opus-5-5-medium` | `cursor-grok-4.6-medium` |
| Fable | high | `claude-fable-5-1-thinking-high` | `grok-4.7-high` |
| Fable | medium | | `cursor-grok-4.6-medium` |

This chat ran as `grok-4.7-high`. The Grok column is the same two slugs on every row: effort only, not a family. Also in that list and also off the scale: `composer-2.5-fast`, `gemini-3.8-flash-high`, `gpt-5.6-sol-medium`, `muse-spark-1.3-high`. Triage should say whether the preamble names these slugs, and whether a Grok row is allowed to stand in for a Claude family or only records the effort.

## B95. Briefs are not clickable in the orientation relay, and a watch has no brief link at all
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-10-01` · issue `#106`
**Found 2026-10-01** at a session start in the operator's work portfolio hub. He went to click a due
watch's brief to follow its steps and found no link anywhere in the relay. Three separate gaps:

1. **Queue items reference a brief as a code span, not a link.** The hub's `NEXT.md` writes
   `` brief: `BACKLOG.md` B39 ``. `session_orientation.py` echoes the line as written, so the
   orientation shows a code span. The `[to the agent]` line (line 1329) does ask for
   `[brief](link)`, but the agent copied the path as written instead of turning it into a link. That
   is the expected way for it to go wrong, because the rule says "path copied from `NEXT.md`".
   `validate_next.py` accepts the code span, so nothing catches it.
2. **A brief that is a BACKLOG section has no address of its own.** "B39" inside `BACKLOG.md` is a
   heading, not a file. A link to `BACKLOG.md` opens at the top of a long file. A
   `BACKLOG.md:<line>` link works in the desktop app, but a line number written into `NEXT.md`
   goes stale as soon as the file changes. Whether heading anchors (`#b39-…`) work in the app's
   file pane has not been tested.
3. **The watch shape has no brief field.** A watch's steps live inline in `NEXT.md`. The hook prints a
   due watch in full, but the agent shortens it in the relay, and nothing links to the watch's own
   `NEXT.md:<line>`, so the full steps are not one click away. Some watches name a brief file in
   their prose (`docs/briefs/x.md`), also as a code span.

**Fix shape, not decided:** (a) have the hook render any brief path it can resolve as a markdown
link, with a line suffix for a BACKLOG item or a watch, computed at print time so it never goes
stale; (b) let `validate_next.py` warn on a code-span brief reference; (c) add an optional
`→ [brief](path)` to the watch shape, or have the relay always link a due watch to its own
`NEXT.md` line. (a) alone covers most of it, because nobody has to edit a file to get the links.
(d), the operator's suggestion 2026-10-01 and the simplest: make the section labels themselves links.
"DUE NOW" and "Also watching" link to `NEXT.md`'s `## Watching`, "WHERE YOU LEFT OFF" to `## Queue`.
One link per section instead of one per item, and it works without a per-watch brief field. Untested:
whether a `#watching` anchor opens at the heading in the desktop app's file pane. If it doesn't, the
hook can print `NEXT.md:<line of the heading>`, computed at print time.
**Ruled out:** asking agents to write links by hand. That is the rule that failed here.

## B99. Rule gap: nothing says where a finding for ANOTHER repo goes
`Opus 5` · effort `high` · `AFK/Auto` · added `2026-09-30` · issue `#110`
**Triaged from INBOX.md at the 2026-10-01 wrap.** Captured verbatim:

(2026-09-30, Sheldon agreed) **Rule gap: nothing says where a finding for ANOTHER repo goes.** `rules/CLAUDE.md` says no project is tracked from a hub on another's behalf, but not how to file a cross-repo finding, so the item above got parked in workspace's own backlog. Proposed rule for `rules/CLAUDE.md` (mechanism, not profile: identical on every machine): a finding that belongs to another repo goes into THAT repo's `INBOX.md` (commit + push there, explicit pathspec), never the current repo's backlog. The profile's machine-gated rule (watch goes to the machine's workspace hub) stays as the one exception. Prefer INBOX over filing an issue directly, because INBOX gets triaged into a full item; see next bullet.

**Absorbed B71 part 2 (#69) at the 2026-11-29 triage.** It proposed `gh issue create` for a cross-repo finding, which conflicts with the INBOX rule above. B32's design settles it: append to the target's `INBOX.md`, and file an issue only when that repo is not cloned here. Its text, verbatim:

**2.** Cross-repo backlog additions should go through gh/glab, not a local edit

The above surfaced a broader question: when a session working in project A notices something
that belongs in project B's (e.g. cairn's own) `BACKLOG.md`, editing B's file locally means a
checkout, a commit, and a push from a session that has no other reason to be in that repo —
and risks exactly the concurrent-edit collision the whole system exists to prevent, just
against the *tooling's own* repo instead of a project repo. This is live right now: cairn is
being edited on NB1 while this finding came from a DeepThought session in ai-coach.

`sync_backlog.py` already has the reconciliation path for this — an issue that exists on the
host but isn't yet in `BACKLOG.md` is pulled in and marked `inbound` on that repo's own next
wrap. So the round-trip already exists; it's just not named as the default.

**Proposed fix:** document in `rules/CLAUDE.md` or `skills/wrap/SKILL.md`: when a session
notices a backlog-worthy item for a DIFFERENT project (including cairn itself) than the one
it is working in, file it via `gh issue create` / `glab issue create` against that repo,
never by editing its `BACKLOG.md`/`NEXT.md` locally. Local edits to a project's own re-entry
files stay reserved for sessions actually working in that project (or, for cairn specifically,
actual plugin development — editing rules/skills/hooks, which needs a real checkout anyway).

This issue itself was filed this way, from the ai-coach session that found it, as a live
instance of the proposed rule.

## B100. An issue the OWNER files directly is never triaged
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-30` · issue `#111`
**Triaged from INBOX.md at the 2026-10-01 wrap.** Captured verbatim:

(2026-09-30, Sheldon asked) **An issue the OWNER files directly is never triaged.** `sync_backlog.py --pull` appends any unseen open issue as a bare BACKLOG item (no model/effort/attendance, no brief), and the orientation flags it only when `inbound` (author != owner). Issues he files himself, from his phone say, land silently as unjudged items. They should get INBOX treatment: surfaced at session start as un-triaged captures and triaged into a full item (fields, brief, or a Queue/Watching/Decisions slot), same as an INBOX bullet. Options: pull them into `INBOX.md` instead of BACKLOG, or mark pulled items `untriaged` and have the orientation list them with the inbox.

## B101. Unattended runs: three command shapes the allow list misses, and approvals don't carry over
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-30` · issue `#112`
**Triaged from INBOX.md at the 2026-10-01 wrap.** Captured verbatim:

(2026-09-30, from a workspace session on NB5) **Unattended runs: three command shapes the allow list misses, and approving them doesn't carry over.** In `cairn-afk-firing` runs, `cd .claude/worktrees/<Bnn>`, `git -C <worktree> …` (with pipes to `head`/`wc`) and a `W=…;` compound all prompted. The card offered only "Allow once", with no always option, so a tool approval is NOT stored on the scheduled task for Bash, despite the tool docs, and each unattended run would stall there. Worked around in the task prompt: one branch at a time in the main checkout (`git switch -c afk/… origin/main`), no worktrees. Durable fix for `running-a-batch.md` / `.claude/settings.json` (B84/B90 family): either allow the worktree shapes, or drop worktrees from the unattended section. Also: **a run's own "permission prompts: none" line was wrong** (it hit two), so the summary can't be the detector for stalls; B49's heartbeat is the right half. And **the scheduler's `nextRunAt` already shows the NEXT slot while today's is inside its jitter window** (17:00 + 322 s showed Friday at 17:02), which looks like a skipped run and isn't.

## B103. After a history rewrite on origin, the divergence banner invites the pull that undoes it
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-10-01` · issue `#114`
**Triaged from INBOX.md at the 2026-10-01 wrap.** Sibling of B87 (orient from origin when behind). NB1 application: `SBole/workspace` W25. Captured verbatim:

(2026-10-01, NB5 session) **After the B93 purge, every other clone still holds the purged history, and nothing stops it being pushed back.** NB5's `main` showed "49 ahead, 57 behind". `git log --cherry-mark main...origin/main` showed every local commit had a same-subject twin on origin, and `git diff main aff0839` was only the 6 purged lines ("France trip", `plans/2026-10-trip.md`). Fixed on NB5 by `git reset --hard origin/main`; he ran it, because the agent's `reset --hard` is denied. **Per machine:** NB1 and DeepThought must each run the same reset before ANY push from their cairn clone, unless that clone did the purge itself (the B93 CHANGELOG entry doesn't say which machine did). A `git pull` there merges the old history back in, and the next push republishes it. File one watch per hub (NB1 → `SBole/workspace`, DeepThought → `superbole/workspace`); this session couldn't, because reads outside `cairn` are blocked. **Mechanism gap (this repo):** the divergence banner says "sort out git", which reads as "pull". It should spot a history rewrite on origin (local-only commits that all have patch-equivalent or same-subject twins on origin) and say "origin was rewritten: reset to origin/main, do not pull or push", never offer a merge. Related: B87.

## B105. Remove work email from commit history and prevent it in future commits
`Sonnet` · effort `medium` · `HITL/Auto` · added `2026-10-02` · issue `#116`
**Still leaking, 2026-11-28 triage:** 8 of the last 30 commits on `main` (all of 2026-11-27 and 2026-11-28, from `9e3a4fb` to `831eac6`) carry the work address, so at least one machine still commits with it and the GitHub push block is not on. DeepThought's `user.email` is the noreply address.
Every commit on `main` and on the `afk/` branches is authored with a non-noreply organisational email address. Nothing scrubs commit metadata: `test_payload_clean` covers only tracked files.

**Prevent (do now, on every machine)**
- [ ] GitHub → Settings → Emails: enable **Keep my email addresses private** and **Block command line pushes that expose my email**.
- [ ] `git config --global user.email "10409989+superbole@users.noreply.github.com"` on NB5 and every other machine that pushes here, including the machine the scheduled AFK firing runs on.
- [ ] If the work address is still needed for the work git host, scope it with `includeIf "gitdir:<work path>/"` so it applies only there.
- [ ] Optional: add a check (a hook or a test) that refuses commits whose author or committer email isn't the noreply address.

**Clean up history (after leave, once #102–#105 and later afk PRs are merged or closed)**
- [ ] Rewrite the author and committer emails with `git filter-repo --mailmap`, then force-push `main` and delete or re-push the remaining branches. Note: this changes every SHA and breaks open PRs.
- [ ] Re-clone or hard-reset every machine that has a copy.
- [ ] Ask GitHub Support to purge cached commit pages and PR refs, as was done for W9.
- [ ] Check the other repos for the same address.

## B106. Expand AFK firings to every cairn-managed project
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-10-23` · issue `#129`
**Not yet: wait until the open `afk/` PRs on this repo are cleared** (2026-10-23: #119, #125, #126). His plan, relayed
via Cairn on 2026-10-23, with "nothing to do on that yet". Today `cairn-afk-firing` works only on `superbole/cairn`
(Sat and Sun 09:00 under D51). A plan has to settle how one firing picks a project and how backlogs on other hosts
(GitLab work repos) fit. Work-account runs must stay local NB5 scheduled tasks, because cloud routines can't reach
GitHub there. It also has to keep the rule that an AFK PR touches no shared file.

## B108. check_repos: say that the session's own project is not checked
`Sonnet` · effort `medium` · `AFK/Auto` · added `2026-10-23` · issue `#128`
Follow-up from #118 (B19), from both scheduled reviews.

The output never says that the session's own project is excluded, so a count like "3 touched, 2 rows" can't be reconciled. #118's own hypothesis names this as the cause of the original incident.

Suggested fix: add a one-line footer, such as `(this session's project <name> is not checked here)`. Small related gaps: two named forms of one repo, and a named path that is also a `--known` root, both fold silently. `add()` already returns False in those cases, so they could be counted into the header note too.

## B109. check_repos: same-name protection misses worktree and subdirectory sessions
`Opus` · effort `high` · `AFK/Auto` · added `2026-10-23` · issue `#127`
Follow-up from #118 (B19), from both scheduled reviews.

`check_repos.py` matches the session's project by `project_root().resolve().name`. In a worktree session (for example `b19-xyz`) or a subdirectory session, a lone `cairn` row therefore stays bare, which is the original incident shape one level up.

Suggested fix: resolve the project to its main repo toplevel name first, for example via `git rev-parse --git-common-dir`, and fall back to `project_root()`. This needs a decision on which root counts as "the project".

## B110. Refuse to file an item whose id was already spent (B72's third part)
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-10-26` · issue `#132`
Follow-up from #125 (B72), which contained pulled issue bodies but left this part of the entry undone.
B72's entry asked for defence in depth: if the parser sees an item number at or below the spent floor
that isn't already in the file, `sync_backlog.py` should refuse to file it, before any host call,
instead of filing it as a new issue under a reused id. #125 closed the path that produced the spent ids
(a pulled body or title read back as item headings), but nothing stops the next path.

Not done in #125 because every signal tried gave false refusals. The `next-id` marker has two readings
(B67), and an unfiled item numbered below a filed one is legitimate when two machines allocate offline.
Candidate signal: the id is at or below origin's highest and absent from origin's file. It misses only
when the bad heading was already pushed. **Needs B67's decision on what the marker means first.**

## B112. Put the open `afk/` PRs in front of him: a Queue line at session start and one review page per batch
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-10-26` · issue `#134` · queued
Raised 2026-10-26 in the W6 pass. Asked to run three `gh pr merge` commands, he pointed out that this
merges without anyone reading the PRs, which defeats the review, and that the review should be
presented to him. Today the only reminder is W6, a dated watch he has to notice, and the review means
reading three PR bodies and diffs on GitHub.

Proposed, agreed in chat as the direction:
1. The session-start hook prints **"0. Review N open afk/ PRs"** above Queue item 1, with links,
   whenever `afk/` PRs are open on the project's host, and nothing when none are. Read it from the
   issue-host cache if possible, so orientation makes no extra network call.
2. The attended review builds **one page per batch**, a card per PR: what it does in two lines, the
   calls made on his behalf first (they need his yes), the reviewer's verdict after reading the dossier
   against the diff plus anything measured, CI, and the link. `docs/running-a-batch.md` already asks
   for this page; no firing makes it.
3. The merge stays his (`gh pr merge` is denied, D39). He presses Squash and merge per card.
4. Bookkeeping follows in the same session. W6 then shrinks to that.

Evidence for the review step itself: on 2026-10-26 a review with Cursor found two real bugs in #125
(a fence the file leaves open, a newline in a title) that four scheduled reviews and an attended pass
had missed. Fixed in `8d332c7` before the merge.

## B113. Queue order has no written criteria, and a repo nobody opens is never re-sorted
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-10-26` · issue `#135`
Captured in `INBOX.md` on 2026-10-26 by a session in `workspace` that was building its portfolio status page,
and triaged at this repo's wrap the same day. The wrap rule says the Queue is in "PRIORITY order, most important
first, RE-SORTED at every wrap", but what makes an item first is left to the wrapping agent. And a repo that is
never opened is never wrapped, so its order never moves: on NB5, the `broad-mobile`, `sti4shs` and
`team-dashboard` Queues had gone 52 to 55 days unchanged.

Proposed: (1) a one-line "why first" on Queue item 1, so the order states its reason; (2) a hook warning when the
`## Queue` section has not changed in N days. `workspace` measures that with
`git log -1 -L '/^## Queue/,/^## [A-Z]/:NEXT.md' -s`, and flags it on its own side meanwhile
(`scripts/portfolio-status.ps1`, its W31 Monday review). HITL/Plan because N and where the warning shows are his
call, and (2) overlaps the existing 30-day staleness flag on watches.

## B117. Weekend burn heartbeat: a dead-man's check from another machine
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-10-28` · issue `#148`
**From `workspace` W18.** NB5 has no WiFi after a reboot until someone logs in (W20), so a missed weekend and the
Discord post both vanish with it. Design is in `docs/briefs/weekend-burn-design.md` section 5: each firing comments its
summary on one `superbole/claude-inbox` issue (allow rule exists), and a task on DeepThought or NB1 alerts by Discord if
no comment appears by Friday 22:00. **His calls:** which machine, and a second copy of `CAIRN_DISCORD_WEBHOOK` there
(record it in `CREDENTIALS.md`). **Ruled out:** a check on NB5 itself (dies with it), and reading Discord (no API).

## B118. Weekend burn across projects: which projects, and a separate scoped token per host
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-10-28` · issue `#149`
Three tiers in `docs/briefs/weekend-burn-design.md` section 4: cairn (on), other `superbole/*` repos (one fine-grained
PAT each), CSIR GitLab repos (own task, own MR-only token, counts-only Discord line). Opt-in by a line in each project's
`NEXT.md`. **His calls:** the repo list per tier and creating every token; nothing is widened until he does.
CSIR detail never reaches GitHub, personal detail never reaches `pta-git2`.

## B119. Weekend burn HITL: a firing files a question issue, a later run continues after the answer
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-10-28` · issue `#150`
Sketch in `docs/briefs/weekend-burn-design.md` section 7, reusing `superbole/claude-inbox`: one `burn-question` issue per
stuck item (cap 3 open), he answers from his phone, a later firing takes the answered item as a normal one. Needs allow
rules for `gh issue create` on claude-inbox only. Related: B89, B84.

## B120. An attended session and a scheduled firing share one checkout, and they destroy each other's work
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-10-28` · issue `#151`
**Found in the 2026-10-28 test firings.** Firing 2 was dispatched into the cairn checkout while an attended session ran
`git switch main` in the same directory. The firing's `afk/` branch and its commit vanished mid-run, it wrote an
`ABORTED` summary (which the Windows poster sends to Discord), then carried on to a different item and succeeded, so one run
produced two contradictory summaries. Nothing detects either side coming in: the firing checks a clean tree only at the
start. **Also seen:** the first firing ended its turn waiting for a background subagent (no push, no PR, no summary, status
"succeeded"), so run status says nothing about whether the work finished. **Options for the plan:** a dedicated worktree or
clone for scheduled runs (the cleanest; costs a clone and a fetch per run), a lock file the attended hooks respect, or the
firing re-checking `git branch --show-current` before each commit. A summary that is written early must not be followed by
more work (prompt rule added 2026-10-28, unenforced). **Ruled out:** telling him not to touch the checkout during slots
(it is the thing he cannot hold). **Related:** B84, B117, W12.

## B126. set_session_title(session_id: "self") is refused in cloud sessions
`Sonnet` · effort `medium` · `AFK/Auto` · added `2026-11-02` · issue `#142`
Found 2026-10-31 in a Claude Code cloud session (cairn 1.68.0, superbole/bikeabout).

The rules and `skills/next/SKILL.md:180` say `set_session_title(session_id: "self")` renames the current session (verified 2026-08-20 in the desktop app, see `skills/wrap/references/incidents.md:236`). In a cloud session it fails with:

`session_id must be a session id from list_sessions (session_… or cse_…)`

Passing the session's real id worked.

**Fix:** where the rules and skills say `"self"`, add the fallback: if `"self"` is refused, use the current session's real id (in the cloud the agent can get it; in the desktop app `list_sessions` excludes the current session, which is why `"self"` exists). Record the cloud result beside the 2026-08-20 incident so the two harnesses' behaviour is both on file.

## B127. Cloud sessions trip every first-run message, every session (profile template seed, rules install)
`Opus` · effort `high` · `HITL/Auto` · added `2026-11-02` · issue `#141`
Found 2026-10-31 running cairn 1.68.0 in a Claude Code cloud session on superbole/bikeabout (installed by the environment setup script: `claude plugin marketplace add superbole/cairn` + `claude plugin install cairn@superbole`; test PR superbole/bikeabout#42).

A cloud session starts on a fresh container every time, so every "first run on this machine" path in the SessionStart hooks fires in **every** cloud session:

1. `hooks/ensure_profile_file.py` seeds the 3061-byte profile TEMPLATE and prints: `[to the agent] Created /root/.claude/reentry-profile.md -- this machine had none. It is a TEMPLATE: tell the user it is theirs to fill in, and that REENTRY_PROFILE_SOURCE carries it between machines.` So every cloud session asks the user to fill in a profile that will be thrown away. The private profile must NOT be supplied to the cloud (it names medical history), so this prompt can never be satisfied there.
2. `hooks/install_rules.py:316` prints `Installed the cairn rules into /root/.claude/CLAUDE.md (v1.68.0) ... They are NOT in your context yet` every session. **Unverified** whether that is true in the cloud (the reporting agent claimed the rules were already loaded, but its reasoning was wrong: the setup script installs the plugin, not the rules). Check whether CLAUDE.md written by a SessionStart hook is in that session's context before changing the message.

**Candidate fix:** detect an ephemeral cloud container (Claude Code on the web sets an env var for this; believed to be `CLAUDE_CODE_REMOTE`, verify before relying on it) and stay silent on the profile seed there: say once per session at most that no profile is present, with no request to fill it in. Rules install can stay, minus a wrong "not in context" claim if (2) turns out false.

**What worked, for the record:** orientation printed (`STAY QUIET`), `/cairn:next` and `/cairn:wrap` available, the wrap's NEXT.md/CHANGELOG.md edits landed on the `claude/...` branch and in the PR, and the verdict was `CAIRN SET` (baseline is stamped in the same container, so cloud wraps are fully measurable). Worth a short "Cloud sessions" section in the README with the two setup-script lines and "wrap edits ride in the issue's own PR".

**Ruled out (not bugs):** `check_repos.py` printing `No record` after an Edit inside the project (the recorder only records writes OUTSIDE the project, by design); a `push_check.py` ALERT after a deliberate push (the agent ran the held-push check on a non-held push); `staged_review_guard` blocking stage+commit in one call (correct).

## B133. /cairn:closeout — a coordinator-run backlog close-out (proven on ai-coach, 206→125 issues)
`Opus` · effort `high` · `HITL/Plan` · added `2026-11-09` · issue `#164`
Proven on `forge-ai-coach`, 2026-11-04 to 11-07: **206 open issues down to 125, 11 revs deployed (314–324), with little of Sheldon's time.** His verdict: *"this has worked very well to kill a lot of issues without too much of my time"*, plus *"How do we do this again?"* This issue is the playbook until it becomes a skill (`/cairn:closeout`), and it lists the cairn defects the run exposed.

#### The shape

1. **One coordinating parent session that never does the work.** It starts child sessions, reads only their ~400-character turn notes, runs the backlog sync, and keeps the plan. Its own context stayed small for four days.
2. **Wave 0, verify before fixing (one child, AFK).** An agent per backlog item checks whether the claim is still true, whether the stated cause is what the code does, whether the scope is right, and whether it still serves the aim. Two adversarial refuters must agree before anything closes. Result on 201 items: 16 closed, 81 rewritten (cause or scope wrong), 28 kept after a refuter objected, 76 still true. **Closing comes from fixing, not from verifying.** The value of Wave 0 is the 81 corrected entries and a theme grouping. It also triages stale watches (46 checked: 27 closed, 10 re-scoped).
3. **A wave-plan file:** themes, the files each touches, a collision table, and which pairs can run in parallel. Hot files (`reply_handler.py`, `gateway.py`, `weekly_planner.py` here) force themes to run one at a time.
4. **Wave 1, one child per theme**, in its own worktree, each ending in merge, deploy and wrap. Two or three at once only where the collision table allows.
5. **Wave 2, a keep-or-close sitting with the user** for the HITL/Plan ideas. These are not defects.
6. **The user's calls arrive mid-flight.** A child that needs the user stops, and the parent relays it in one line. Decisions get their own small child session.

#### Rules that made it work

- **Every child brief ends with what the final message opens with** (items closed, left open and why, revs deployed). That makes the 400-character note enough for the parent.
- **Children never run `sync_backlog.py`.** The parent runs it once, after merges, with nothing else merging. See the defects below.
- **Put the coordinator's remaining plan on disk at the start**, as a `NEXT.md` watch. Here it lived only in the parent session for three days (W135 was written late).
- **Pace against the weekly allowance, not the 5-hour window.** Three Opus children at once exhausted a 5-hour window; one theme child costs about 10–15% of the weekly allowance. Pause with a dated watch at the reset.
- **The verify fan-out runs in waves of about 30, one script at a time, under a 95% ceiling**, with a `STATE.md` resume file and a self-scheduled resume after each reset. On 09-03, 179 agents launched at once all died within about 100 seconds. In this run, each verifier cost about 9% of a 5-hour window and each refuter about 7%.
- **A turn started by a child's note cannot start a session**, only propose a card. The user clicking each next wave turned out to be a good checkpoint, so keep it.

#### Defects it exposed (cairn's to fix)

- **#155:** `sync_backlog.py` resolves to the main checkout even from a worktree, and its read-modify-write spans minutes. It twice overwrote another child's closes mid-merge. It also makes the wrap receipt and the archive guard measure the wrong tree.
- **Watch numbers collide between parallel children.** Two children both created W133. Backlog items have a `next-id` marker, but watches have no allocator.
- **`next-id` is not enforced.** A session filed B257–B258 without bumping it (logged in MISTAKES.md). The sync or a hook should refuse that.
- **The sync silently defers a closed item until a CHANGELOG entry names it (B45),** and says so only in a line that is easy to miss.
- **A dirty main checkout blocks every worktree's deploy** (ai-coach fixed its own guard as B260; the general point is the same as #155).

#### What to build

A `/cairn:closeout` skill that turns the above into steps: starting the coordinator, the Wave 0 brief and the refute stage (the scripts are in `forge-ai-coach` `dev/workflows/backlog_verification.js` and `watch_audit.js`), the wave-plan template with a collision table, the child-brief template, the sync-after-merge rule, the pacing rule and the dated pause watch. The ai-coach run's artefacts, for reference: `docs/sweeps/2026-11-04_wave_plan.md`, `logs/backlog_verify/STATE.md` (gitignored), and NEXT.md W135.

## B135. The auto-push hook fires on every Bash commit, not just after a deploy
`Sonnet` · effort `medium` · `HITL/Auto` · added `2026-11-09` · issue `#160` · closed `2026-11-29`
**Closed at the 2026-11-29 triage: moved back to `forge-ai-coach`** as an `INBOX.md` bullet there (its commit on 2026-11-29). None of the code is in this repo.
**2026-11-28 triage: the code is not in this repo.** A search of the whole repo outside this file for `flyctl`, `postdeploy` and `_is_deploy_command` finds nothing, so `postdeploy_push.py` and `predeploy_staleness_check.py` are `forge-ai-coach`'s own project hooks. Proposed: move it back there and close it here.
Moved from superbole/forge-ai-coach B144 (it is a cairn plugin change, not an ai-coach one). The ai-coach entry, verbatim:

`Sonnet 5` · effort `medium` · `HITL/Auto` · added `2026-09-07` · issue `#188`
`.claude/settings.json`'s `PostToolUse` block declares two `git push` hooks gated
`"if": "Bash(flyctl deploy*)"` and `"if": "PowerShell(flyctl deploy*)"` — *"Pushing to remote
after deploy..."*. Observed twice on 2026-09-07, in the rev 265 session, with **no deploy in
either tool call**: `git commit` alone left `git ls-remote origin main` already at the new SHA,
and `git reflog show refs/remotes/origin/main` reads `update by push` for both. No git hook
exists (`.git/hooks/` holds only `.sample` files) and no `push.*` config is set, so the
`PostToolUse` entry is the only candidate and its `if` predicate is not gating what it says.

**Why it matters beyond tidiness.** The reentry attendance contract says an `AFK` item *"commits
locally and STOPS before the push"*, and an `HITL` item stops where it needs Sheldon. Rev 265 was
run as `HITL/Auto` and the push was deliberately held — he was told a decision point existed
before the code left the machine, and it did not. **An agent cannot honour a held push against a
hook that fires after its own tool call.** Either the `if` is fixed, or the contract for this
repo has to say the push is automatic; a rule that the harness silently overrides is worse than
no rule. Logged in `~/.claude/MISTAKES.md` (2026-09-07).

Check the `if` key is a supported predicate in this Claude Code version at all before assuming a
syntax error — if it is silently ignored on an unrecognised key, every conditional hook in that
file is unconditional, including the two `predeploy_*` ones, and `predeploy_staleness_check.py`
is the blocking one that B138 is already about.

**2026-11-05 verification:** proposed already fixed but a refuter disagreed, so it stays open: Refuted.
The symptom survives on a narrower path. postdeploy_push.py:20-22 pushes whenever _is_deploy_command() is
true. That function (predeploy_staleness_check.py:224-227) is true for ANY command naming 'flyctl deploy'
unless it starts with git/grep/rg, and its own self-test asserts 'cd x && flyctl deploy' -> True (:241).
So a commit like `cd <repo> && git commit -m "... flyctl deploy ..."` triggers the push. On a clean tree
ahead of origin (an AFK held-push state) nothing blocks it first, so held commits get pushed. Re-scoped to
that path: only an actual deploy command may trigger the push.

## B136. From a git worktree, sync_backlog and wrap_receipt act on the MAIN checkout
`Opus` · effort `high` · `AFK/Auto` · added `2026-11-09` · issue `#155`
Found 2026-11-06 in ai-coach (Wave 1 session T1, worktree .claude/worktrees/silly-varahamihira-621809).

- tools/sync_backlog.py, run with cwd = the worktree, read and rewrote the MAIN checkout's BACKLOG.md, not the worktree's. It read the file at start and wrote at the end (~5+ min of host calls later). The main checkout was fast-forwarded in between, so the write reverted 8 'closed' stamps another session had merged (issues #113 #114 #194 #215 #224 #251 #253 #281 stayed open, and the file un-closed them). That is a lost update even without worktrees: the read-modify-write spans the whole network phase.
- wrap_receipt.py --record reads the main checkout's .claude/.last_wrap (45890b19) while HEAD is the worktree's (10e01022), so the marker step reads SKIP after a correct stamp in the worktree. It also attributes NEXT.md/CHANGELOG/commit to 'merge origin/main' when the last commit is a merge, though this session's own commits precede it.

Fix shapes: resolve the project root with git rev-parse --show-toplevel from cwd, not --git-common-dir. In sync_backlog, re-read the file just before writing and apply only its own changes (drop closed items, add issue numbers), or refuse if the file changed since the read. The same project's predeploy guard has the same root bug (ai-coach B260, issue #301 there).

## B144. BACKLOG.md next-id marker holds the highest id used, but its name says next
`Sonnet` · effort `medium` · `AFK/Auto` · added `2026-11-28` · issue `#186` · closed `2026-11-29`
**Merged into B67 at the 2026-11-29 triage**; the entry below is copied there.

In `hooks/backlog_file.py`, `<!-- next-id (quoted): N -->` is a floor: `read_next_id_marker()` returns N, `next_id()` returns max(items, marker, origin) + 1, and `write()` stores the highest id spent. So `next-id (quoted): 167` means B167 is taken and B168 is next. The name reads the other way.

On 2026-11-23 an agent read it as "next free", called the sync's 167 an off-by-one and hand-edited it to 168 (reverted). An earlier hand edit in the same repo left it at 165 when the highest item was B164, which suggests the same misreading. The over-read is harmless (the floor only rises and wastes an id); an under-read would reuse an id.

Fix (user's call: "the name needs to be improved"): rename the marker to say what it holds, e.g. `last-id` or `highest-id-used`. Read the old and new names, write only the new one, so files on every machine migrate on their next sync. A comment under the old name is not enough.

Ruled out: changing its meaning, because existing files on several machines rely on the floor semantics (B75, B80).

Moved from the user's work `workspace` backlog (B168 there).

## B145. A land step for children (/cairn:land), so a child need not wrap
`Opus` · effort `high` · `HITL/Plan` · added `2026-11-28` · issue `#185`

Decided 2026-11-23 in a repo that runs a day-parent rhythm: child sessions *land* their item (user-facing docs, CHANGELOG, NEXT, BACKLOG, MISTAKES, one commit, no push, no receipt) and the day wraps once at the end, because a full `/cairn:wrap` per child was a large share of the week's tokens (about 18 wraps that week).

Today the land steps live only in that repo's child-brief template, and its end-of-day skill writes each landed repo's `.claude/.last_wrap` by hand after pushing, so the next session does not report "did not finish cleanly". That is a stopgap: it stamps a marker no receipt checked.

Wanted in cairn:
1. A `land` skill (`/cairn:land`) with its own receipt: docs, changelog, next, commit measured; push and sync explicitly not required.
2. The session-start hook accepts a land receipt as finished.
3. Wrap step 3a's "the doc that explains it is part of the change" made explicit for user guides and READMEs, not only cairn's own files.

Name: "land" is the user's choice of word, over a second meaning of "wrap".

Moved from the user's work `workspace` backlog (B165 there).

## B146. SessionStart hook prints full due-watch bodies: ~4.7K tokens per session in busy projects
`Sonnet` · effort `medium` · `AFK/Auto` · added `2026-11-28` · issue `#184`
**Found by:** workspace session on SBOLE-NB1, W79 usage investigation (2026-11-22). Full numbers: `docs/usage/2026-11-16-nb1-overhead.md` in the work `workspace` repo (not on GitHub).

**What:** The SessionStart hook prints each due watch's full dated history on every session start. In the `workspace` project that was 27.6 KB (~6.9K tokens); 18.7 KB (~4.7K tokens) was the 11 due-now watch bodies. In bfm and cairn the same hook output is only ~10.3 KB (~2.6K tokens).

**Why it matters:** It is paid on every session, and again on every resume or compaction that re-runs the hook. It is about 5% of a ~92.7K-token session start (median across 13 NB1 sessions, week of 2026-11-16).

**Proposal:** Print one line per due watch (id, title, model/effort/mode, age). The hook already tells the user "Say 'check Wn' and I will read its prompt off disk", so the body is read on demand. Estimated saving: ~3.5K tokens per session in a project with many due watches.

**Not decided:** whether to cap the number of due watches shown, and whether the Queue entries (2.7 KB) should get the same one-line treatment.

**Also measured, not part of this item:** the cairn rules block in `~/.claude/CLAUDE.md` is ~8.4K tokens. Every rule there is tied to an incident, so trimming it needs `incidents.md` read first.

**Done when:** the hook output for a project with 10+ due watches is under ~12 KB and "check Wn" still shows the full body.

## B147. sync_backlog.py wrote next-id 346 while B346 already existed
`Sonnet` · effort `medium` · `AFK/Auto` · added `2026-11-28` · issue `#183` · closed `2026-11-29`
**Closed at the 2026-11-29 triage: not a bug.** Folded into B67 as evidence for the marker rename.
**2026-11-28 triage: not a bug.** `backlog_file.next_id()` returns `max(items, marker, origin) + 1`, and `write()` stores the highest id spent, so `346` after filing B346 is correct. This is the misreading B144 is about. Proposed: close it into B144.
In ai-coach on 2026-11-22, BACKLOG.md had `<!-- next-id (quoted): 345 -->` and a session added B345 and B346 by hand. `tools/sync_backlog.py` filed both (#382, #383 in superbole/forge-ai-coach) and rewrote the marker to `next-id (quoted): 346`, which is already taken. Fixed by hand to 347 in ai-coach 5b9372f. Expected: next-id = highest Bn in the file + 1. Untraced: whether it increments the old marker by one per run instead of recomputing from the file.

## B148. Fan-out: child side findings and 'keep open' notes are lost, and CAIRN SET cannot see it
`Opus` · effort `high` · `HITL/Plan` · added `2026-11-28` · issue `#181`
#### What happened (ai-coach, 2026-11-19)

A parent session ran 15 AFK child sessions (one backlog item each), merged their branches, closed the items and wrapped. `wrap_receipt.py --record` printed `CAIRN SET`. Afterwards the user asked whether one child's side finding had been captured. It had not, and reading all 15 full reports found five losses:

- One child found a production data-loss bug (a state file off the persistent volume, reset by every deploy). The brief forbade it from editing `BACKLOG.md`/`NEXT.md` (to avoid merge conflicts between 15 parallel branches) and gave it no other channel, so it wrote the finding to the side-session notes folder, outside every repo. No wrap step reads that folder.
- Three children reported "part of this item is not done; keep it open". The parent closed all three whole.
- One child asked for a pre-existing bug it found to be filed as its own item. It was not.

#### Why the mechanism did not catch it

1. **Child reports reach the parent cut to 400 characters.** The findings were all past that point. The parent read 2 of 15 reports in full, and closed items from the summary plus the diff.
2. **A fan-out brief that says "don't touch the backlog" removes the side-quest channel** that the always-loaded rules require ("record a side quest thoroughly"), and nothing replaces it.
3. **The receipt measures steps that leave residue in this repo.** "Every child's report was harvested" leaves no residue, so `CAIRN SET` was accurate about the steps and blind to this. The user read SET as "nothing lost": *"I nearly closed without checking, because I have confidence in Cairn."*

#### Proposed fix

- **Fan-out briefs give children a channel that merges.** For example, "append side findings and anything left open to `INBOX.md` on your branch". The parent's merge then carries them, and wrap step 8 already refuses to finish with un-triaged INBOX bullets. Unioning INBOX conflicts is trivial. This reuses an existing gate and adds no new one.
- **Wrap step: harvest linked children.** For each session this one started (`list_sessions {"linked": true}`, archived included), read the full final report (`list_events`) and triage every "side finding", "untraced", "left open" or "should stay open" line into the backlog before closing the item it belongs to. Belongs with #164's coordinator playbook.
- **Receipt:** if this session started linked sessions, add a step (`children`) that is `?` unless the harvest was recorded. A wrap with unharvested children then reads OPEN or shows a visible `?`, not a clean SET.
- **Also a gate:** never close a backlog item whose child report says part of it stays open. Close it with a remainder item instead.

Related: #164 (close-out coordinator), #155.

## B149. sync_backlog.py run on its own fails in a new repo: it never ensures the labels
`Sonnet` · effort `medium` · `AFK/Auto` · added `2026-11-28` · issue `#180`
**Found 2026-11-19, first sync of a brand-new repo (superbole/route-browser).**

`sync_backlog.py --root <repo>` was run directly, not through `/cairn:wrap`. Both items failed with
`could not add label: 'backlog' not found (stays local)`. The labels only exist once
`tools/label_backlog.py --ensure` has run, and only the wrap's step runs it, before the sync.

So any sync outside a wrap (a session syncing after merging a child, a user saying "sync them",
a new repo's first push) fails the same way. It fails loudly and loses nothing (the items stay
local), but it reads as broken, and a user asked why a globally installed plugin needs
"something special" per repo.

**Fix:** have `sync_backlog.py --push` call the same idempotent ensure (`issue_host` create_label,
"already exists" swallowed) before filing, so the label step cannot be skipped. `label_backlog.py`
keeps its second job, naming issues with no attendance label.

Worked around here with `gh label clone superbole/cairn -R superbole/route-browser`.

## B150. The archive guard should ignore a child session that edited nothing in this repo
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-11-28` · issue `#194`
Found in the workspace day-parent trial (workspace B137 xv, 2026-11-13). A child session's own `archive_session` was blocked by cairn's `archive_guard` because the child shared the parent's folder, and that folder's wrap receipt read `CAIRN OPEN` until the parent wrapped. The child had edited nothing in that repo, so the OPEN was not its to clear and it could not clear it. Interim rule in workspace: the parent archives its children after the parent's own wrap. That works but puts one more ordering on the parent to remember. **Ask:** the guard ignores (or only warns for) a session that made no writes in that repo, read from the session's own write record, not from the shared folder's receipt. **Related:** B104 (a different cause of the same block: a wrap that needs no `NEXT.md` edit can never reach SET), B148 (fan-out children and the receipt). **Open:** what counts as a write record for a session that only ran commands; whether "warn" or "ignore" is the safer default.

## B151. Look at what the wrap re-reads, and whether steps can read less
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-11-28` · issue `#195`
Session-report on NB5, 24 Oct to 7 Nov 2026: 657M tokens, 96.7% of them cache reads. `/cairn:wrap` used 14.9% of the total (445 calls) and cairn's scheduled runs 10.0% (9 runs of 8 to 10M tokens each). **That is token share, not cost share:** cache reads are cheap, so the share overstates the bill. Related data point, 2026-11-23: a wrap cost about 3.7M tokens a time on the work account (see the day-parent decision in B148's neighbourhood, where children land and the day wraps once). **Ask:** find what the wrap re-reads per call (NEXT.md, BACKLOG.md, CHANGELOG.md, briefs, skill references) and whether steps can read less, for example grep for the heading instead of reading the file. Measure with `tools/measure_context.py` before changing anything; stops at a plan. The scheduled runs' 8 to 10M each is a separate question for the same pass.

## B152. The close's `Next:` line for another repo or machine must say where to run it
`Opus 5` · effort `high` · `HITL/Plan` · added `2026-11-28` · issue `#196` · closed `2026-11-29`
**Merged into B114 at the 2026-11-29 triage**; the entry below is copied there.
His point at the 2026-11-09 wrap: the close named an item for another repo and machine ("bsr-tools ... on NB1") without saying where to run it, so he could not act on it. **Ask:** when the next item belongs to another repo, the handle and the Queue line name the folder (Windows or WSL path) and the machine, and say "open a session there". **Second half:** the close should give **today's** next when the Queue's top item is for a later day. **Related:** B114 and B116 (the handle only ever names a Queue item, even when DUE watches are the better next thing). Do together with them so the handle is designed once.

## B154. `archive_reviews.py`'s "pointing at nothing" report is mostly noise
`Sonnet` · effort `medium` · `AFK/Auto` · added `2026-11-28` · issue `#198`
Found on the 2026-11-28 dry run of the tool from #188. Of 12 hits, about 9 are not missing dossiers: `docs/review/orientation.md`, `recorder.md`, `isolation.md`, `timesheet.md` and `orchestrator-notes.md` are names in code comments that never existed as files; `docs/review/user-guide.md` is a standing reference that stays; `CHANGELOG.md:380` is a `lane-{a,b,c}` glob. One looks real and pre-existing: `plugins/cairn/skills/next/references/incidents.md:545` points at `docs/review/archive/2026-09-05-orientation.md`, which does not exist (fix that pointer by hand). **Ask:** filter names that appear only in code comments and glob patterns, or mark them as such in the report, so the real dangling pointers stand out.

## B155. The wrap skill has no evals
`Opus` · effort `high` · `HITL/Plan` · added `2026-11-28` · issue `#199`
`AGENTS.md` says to run a changed skill's evals with skill-creator, but `plugins/cairn/skills/wrap/` holds only `SKILL.md` and `references/`; no eval suite exists anywhere in the repo (searched 2026-11-28 for `eval` paths). #197 changed the wrap skill's wording with nothing to run. **Ask:** decide what a wrap eval would check (the receipt token is quoted, steps run in order, the no-baseline note wording) and whether `claude plugin eval` or skill-creator runs it; plan first, do not build blind.

## B156. `archive_guard.py` spawns git without `CREATE_NO_WINDOW`
`Sonnet` · effort `medium` · `AFK/Auto` · added `2026-11-28` · issue `#200`
`plugins/cairn/hooks/archive_guard.py` `_toplevel()` (around line 75) calls
`subprocess.run(["git", "rev-parse", "--show-toplevel"], ...)` with no `creationflags`. Every
other subprocess call in the plugin passes `reentry_state.NO_WINDOW`, and without it a
console window can flash on Windows. It fires once per archive, not per tool call, so the
B137 AFK run (held commit `9c41cb0`, dossier `cairn-B137-dossier.md` on DeepThought) left it
alone. Fix: pass `creationflags=NO_WINDOW` like the other hooks. One line.

## B157. Post-merge bookkeeping and housekeeping run on their own, never on request
`Opus` · effort `high` · `HITL/Plan` · added `2026-11-28` · issue `#204` · queued
**His words, 2026-11-28, after merging seven AFK PRs:** "I shouldn't need to ask you to do bookkeeping and housekeeping, this should be built into Cairn and The Work System where appropriate." Today nothing notices that an `afk/` PR was merged. The work happens only when he asks for it, so it gets forgotten. **Evidence:** route-browser B1 was merged 2026-11-24 (#4) and stayed `queued` in its `BACKLOG.md` and `NEXT.md` until 2026-11-28. 13 merged `afk/` branches and 5 worktrees were still on DeepThought. Extends B112 (step 4 says "bookkeeping follows in the same session" but nothing triggers it) and folds in B131 (stale remote branches).

**What the sweep does, per `afk/` PR merged since the last sweep** (all done by hand on 2026-11-28 in `workspace`, see its W16 handover):
- *Bookkeeping, in the repo the PR merged into:* mark the item `closed` in `BACKLOG.md`. Drop it from `NEXT.md`, renumber, and update anything `blocked by` / "after #N" it. Write a CHANGELOG entry from the PR body's what/verification sections, dated on or after the close date, because `sync_backlog` defers a close with no later CHANGELOG entry naming it (B45). Add the decision rows the PR body or dossier proposes, renumbered against the file. In cairn, also bump both `plugin.json` files and rebuild `cairn.mdc` (`test_cursor_build.py` fails otherwise). Then `sync_backlog.py`, and commit its write-back separately.
- *Housekeeping:* for each local `afk/` branch whose PR is merged and whose tip equals the PR's `headRefOid` (PRs are squash-merged, so `--merged` is useless): `git worktree remove`, `git branch -D`, delete the remote branch if it is still there, then `worktree prune`. Move the dossiers to `.afk-worktrees/archive/`. Branches of CLOSED-unmerged PRs are listed for his yes, never deleted (cairn's `afk/2026-09-27-99-handover` #90 and `afk/2026-09-30-03-B17-watch-trigger-kind` #104 are both still on origin).
- *Conflicts made by a merge:* when merging one PR makes another conflicting, rebase it, re-run the tests and force-push with lease. On 2026-11-28 #201 merged first, #202 then had an add/add conflict on a test file, and it was resolved this way.

**Shape to decide (stop at the plan):**
1. Trigger. The session-start orientation prints "0. Bookkeeping due: N afk/ PRs merged since the last sweep" in the `RELAY FIRST` tier, beside B112's "review N open". It should read from the issue-host cache, with no extra network call at start. `/cairn:wrap` gets a step that runs the sweep, so a wrap after merging cannot finish without it (a receipt step?).
2. The mechanical half as a tool (`tools/afk_sweep.py`, dry run unless `--apply`, like `archive_reviews.py`): branches, worktrees, dossiers, the `closed` marks, the sync. The prose half (CHANGELOG, decision rows) stays with the agent, from the PR body.
3. The work-system half lives in `workspace` `docs/afk-weekly-prompt.md`: each firing could do the local housekeeping for PRs merged since the last firing at its start. That is local only, so the AFK no-push rule is not touched. Bookkeeping commits that need a push stay attended.
**Constraints:** the merge stays his (D39; on 2026-11-28 `gh pr merge` was denied twice). Never delete a branch whose tip is not the merged head. **Prior decisions:** D39, D65, B45's close rule.

**Absorbed B131 (#168) at the 2026-11-29 triage.** Its entry, verbatim:

Seen 2026-11-07: 22 `origin/afk/*` branches while only 6 PRs were open, the oldest from 2026-09-27 (`afk/2026-09-27-99-handover`, `afk/fix-red-tests`, `afk/ubuntu-ci-counts` and the September/October numbered ones). By 2026-11-09 every afk/ PR was merged, so all of them are leftovers. PRs are squash-merged, so `git branch -r --merged` cannot be trusted to say which landed. **Do:** for each branch, look up its PR with `gh pr list --head <branch> --state all`; list merged / closed-unmerged / no PR. Delete the merged ones on his yes (deleting a remote branch is destructive; a closed-unmerged one may hold unlanded work, so name those separately). Then decide whether the firing or the merge should delete the branch itself (GitHub's "automatically delete head branches" setting is one option, his to switch on).


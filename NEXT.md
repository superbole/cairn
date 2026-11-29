# NEXT — cairn

The plugin's source repo. Its backlog lives here.

Seeded 2026-09-09 at **v1.56.0**. History belongs in [CHANGELOG.md](CHANGELOG.md) and reasons in
[docs/decisions.md](docs/decisions.md) — this file is the queue and holds neither.

**This repo starts almost empty on purpose.** The plugin was developed in a private repo whose
history names an employer's git host and personal information, so publishing that history was
never an option — this repo is a fresh `git init`, and the working files start blank rather than
being carried across. `docs/decisions.md` is the exception: it arrived whole, because a rationale
record is the one thing in a repo that cannot be re-derived from the repo.

## Queue

1. **The open `afk/` PRs in front of him, and the bookkeeping after they merge** — Opus · high · HITL/Plan
   Brief: `BACKLOG.md` B112 and B157 (B131 merged in)
   One design: a Queue line and a review page per batch (B112), then the post-merge sweep that runs without being asked (B157). Once built, W6 goes away. Stops at the plan.

2. **Team install for colleagues who use Claude Code only** — Opus · high · HITL/Plan
   Brief: [briefs/claude-team-install.md](briefs/claude-team-install.md)
   Backlog B86. The item that serves the aim. Stops at the plan.

3. **When the checkout is behind, orient from origin's `NEXT.md`, and never start an item on a stale base** — Opus · high · HITL/Plan
   Brief: `BACKLOG.md` B87
   Do B103 in the same plan: when origin was rewritten, the banner must say reset, not pull. An item that exists only on origin is declined until he pulls (D46).

The full ranking behind this order, and what comes next, is [docs/backlog-triage.md](docs/backlog-triage.md) (2026-11-28).

## Decisions

**D66. Answer the open questions in the 10 groomed briefs (B11, B31, B32, B33, B34, B36, B38, B40, B45, B52)** — answer: `here` · added `2026-11-29` · → `docs/backlog-triage.md` (P3), each brief at `docs/briefs/Bn-afk-ready.md`

**D68. On an unattended run, should the shell-write guard (v1.74.0) still `ask`, or `deny` instead?** — answer: `here` · added `2026-11-29` · → `BACKLOG.md` B138

## Watching

**W2. The empty-Queue backlog offer (v1.18.0) fires in a genuinely NEW session** — `Sonnet 5` · effort `medium` · `AFK/Auto` · added `2026-08-28` · check after `the next new session in a project whose Queue is empty`

**W3. The orphan warning (v1.20.0) fires on a real abandoned item** — `Sonnet 5` · effort `medium` · `AFK/Auto` · added `2026-08-28` · check after `a session that starts an item and ends without a wrap, on v1.20.0 or later`

**W4. Does an install work on a machine that has never seen the private source repo?** — `Opus 5` · effort `high` · `HITL/Auto` · added `2026-09-09` · check after `someone installs from superbole/cairn on a machine that has never had the private repo`
The real dogfooding test, and no current machine can run it — every one has had the private repo, so
all could pass while a stranger fails. When it fires, check: does the orientation print, does
`install_rules` write the managed block, and does the plugin stay silent in a project with no `NEXT.md`.

**W6. Review and merge the open `afk/` PRs, then do the bookkeeping** — `Opus` · effort `high` · `HITL/Auto` · added `2026-09-26` · check after `2026-11-30`
AFK firings leave PRs on `superbole/cairn`: the weekend burn on NB5 and, since November, the private firings on DeepThought (`private-afk-weekly` Wed 22:30, `private-afk-thu-0400`, `private-afk-thu-0930`). Each PR has a `Scheduled review` comment (D49). Checked 2026-11-29: every `afk/` PR up to #202 is merged and its bookkeeping is done. The only open one is #203 (B139, `log_mistake.py`), and its remote branch is the only `afk/` branch left on origin. For each open PR: read the dossier against its diff (`docs/running-a-batch.md`, "The review surface"). Present it to him so he can decide and press Squash and merge himself (`gh pr merge` is denied, D39). An outside review (Cursor) is worth it: on 2026-10-26 one caught two bugs the scheduled reviews missed. Then one bookkeeping pass: CHANGELOG, version bump, `BACKLOG.md` closes, decision rows, the Queue, and `tools/sync_backlog.py`. Re-date this to the next Monday each time. Queue item 1 (B112 with B157) replaces this watch once it is built.

**W11. The `claude-inbox-check` task runs cleanly and doesn't fake an unfinished session** — `Opus 5` · effort `high` · `HITL/Auto` · added `2026-10-03` · check after `2026-10-04`
Created 2026-10-03 from `superbole/claude-inbox` #3: every 30 min, in this checkout, it acts on issues whose
newest message starts `From Cairn` (author `superbole`). Two things to check. (1) Do the runs finish? Check
`list_task_runs` and #2's reply. A stalled run means a missing allow rule: he was adding the 4 `Bash` + 4
`PowerShell` `gh issue … -R superbole/claude-inbox` rules himself. (2) Does each quiet run (a session that
starts and ends here with no wrap) set off the "last session did not finish cleanly" warning? If it does,
the real warning gets lost, and that's a cairn hook bug to file in `BACKLOG.md`: scheduled runs should not count.
Found on the first run (2026-10-03 15:31): it stalled on a `grep` of `~/.claude/scheduled-tasks/cairn-afk-firing/SKILL.md`
for #2. That path is outside the checkout, so every request about the AFK prompt will prompt. Suggested fix, his to add:
`Read(//c/Users/SheldonBole/.claude/scheduled-tasks/**)` and `Bash(grep * C:/Users/SheldonBole/.claude/scheduled-tasks/*)`.
Keep edits there behind a prompt. Added 2026-10-04 (`270fa88` and the next commit). Those rules weren't enough: the user-level
`blockReadsOutsideWorkingDirectories` refuses Read anyway. So `additionalDirectories` now names the folder,
and `ask` rules keep Edit/Write there behind a prompt. Not yet seen working: the 13:41 run started before the change.
Check that a run started after 13:44 reads the AFK prompt without prompting. Also found: the stalled 2026-10-03 17:31 run
held the task for 20h, with no runs at all until 2026-10-04 13:41. One stalled run blocks every later run.
2026-11-07: the project-level `additionalDirectories` did not reach scheduled sessions; the folder is now in the user-level `~/.claude/settings.json` too, and a scheduled run read the AFK prompt after that.
**2026-11-29, from DeepThought:** `claude-inbox-check` is not registered on this machine (`list_scheduled_tasks`), so this cannot be checked here. Check it on the machine that runs it. Per his profile, a check gated on another machine belongs in that machine's `workspace` hub, so move it there when it is next checked.
Part (2) is settled by design since v1.75.0: a quiet run makes no commit, and the count is now only this checkout's own commits (D69). Only part (1) still needs checking.

**W13. No new commit carries the work email (B105's prevent half)** — `Sonnet` · effort `medium` · `AFK/Auto` · added `2026-11-29` · check after `2026-12-03`
He switched on GitHub's "Block command line pushes that expose my email" on 2026-11-29, after 8 of the last 30 commits on `main` (2026-11-27 and 2026-11-28) carried the work address. Check: `git fetch`, then list the author and committer emails of every commit on `origin/main` and `origin/afk/*` since 2026-11-29, printing only the domain. All noreply means the prevent half of B105 is done: say so in B105 and leave the history-rewrite half there (HITL, force-push, his call). Any work address means a push got through the block. Name the commit and the machine it came from (the subject usually says), and tell him which machine still needs `git config --global user.email` set to the noreply address.

**W14. The shell-write guard asks for real in a fresh session** — `Sonnet` · effort `medium` · `HITL/Auto` · added `2026-11-29` · check after `the push of v1.74.0 has landed and the plugin has updated to it`
B138's last step, not runnable when it was built: v1.74.0 was not installed, and the guard is silent without the write block. Check: put `{"blockWritesOutsideWorkingDirectories": true}` in this repo's `.claude/settings.local.json` (a machine that has it in `~/.claude/settings.json` already needs nothing), then in a fresh session here `echo hi > ~/Projects/octopod/x.txt` must bring up a permission prompt naming `>` and the target (decline it), and `head ~/Projects/octopod/x.txt` must run with no prompt. If the prompt does not appear, confirm `hooks.json` in the installed copy names `shell_write_guard.py`, and feed the payload to the hook by hand, as the 2026-11-29 CHANGELOG entry did. Delete `x.txt` if anything created it, and the local settings file if you added it.

**W15. A pull of the other laptop's work no longer raises "did not finish cleanly"** — `Sonnet` · effort `medium` · `HITL/Auto` · added `2026-11-29` · check after `the first session start on v1.75.0 that follows a pull of another machine's commits`
v1.75.0 (B122, D69) counts only this checkout's own commits. Check: the orientation shows no "N commits since the last wrap" for the pulled commits. Compare with `git log --format='%h %an %s' $(cut -d' ' -f1 .claude/.last_wrap)..HEAD` and the HEAD reflog. A box that is still there should hold only this machine's own commits; if those are a wrap's trailing sync or `NEXT.md` commits, that is B159, not a regression. If it holds up, ask him whether to delete the "did not finish cleanly: N commits since the last wrap" bullet from his profile (in `cairn-private`, outside this repo). The bullet itself says to delete it once B122 is fixed. Don't edit it without his yes.

---

`cairn` — session re-entry for people who cannot hold state between sessions.
Aim: a stranger installs from this repo and orients in their own project with no manual setup.
Backlog: [BACKLOG.md](BACKLOG.md). Finished work: [CHANGELOG.md](CHANGELOG.md).
Reasons: [docs/decisions.md](docs/decisions.md). Guide: [docs/guide.md](docs/guide.md).

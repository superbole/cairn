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

1. **Each machine's usage reaches the Friday review as a small summary in git** — Opus · high · HITL/Plan
   Brief: [briefs/usage-summary-via-git.md](briefs/usage-summary-via-git.md) (`BACKLOG.md` B54)
   First because it has a date: Fri 4 Dec's `/end-week` must show NB1 beside NB5, and NB1 has to run it by Thursday evening. Stops at the plan for the fields and where it lives.

2. **Move `MISTAKES.md` and `CREDENTIALS.md` to `~/.claude/logs/`** — Opus · high · HITL/Auto
   Brief: [briefs/logs-folder.md](briefs/logs-folder.md) (`BACKLOG.md` B164)
   Under the write block no workspace session can log a mistake, so Friday's retro has none to read. Stops at the PR: the settings line on each machine is his.

3. **When the checkout is behind, orient from origin's `NEXT.md`, and never start an item on a stale base** — Opus · high · HITL/Plan
   Brief: `BACKLOG.md` B87
   Do B103 in the same plan: when origin was rewritten, the banner must say reset, not pull. An item that exists only on origin is declined until he pulls (D46).

4. **Third-party text reaches session context unmarked** — Opus · high · HITL/Auto
   Brief: [briefs/untrusted-text-boundary.md](briefs/untrusted-text-boundary.md)
   Backlog B27. Live because this repo is public. v1.76.0 adds PR titles as one more route.

5. **Make the wrap receipt measurable in Cursor via `CURSOR_CONVERSATION_ID`** — Opus · high · HITL/Plan
   Brief: `BACKLOG.md` B83
   The probe passed: the per-chat id is in the agent shell. Stops at the plan for how the receipt adopts it. Never stamp a baseline late (B11, B72).

The full ranking behind this order, and what comes next, is [docs/backlog-triage.md](docs/backlog-triage.md) (2026-11-28).

## Decisions

**D66. Answer the open questions in the 10 groomed briefs (B11, B31, B32, B33, B34, B36, B38, B40, B45, B52)** — answer: `here` · added `2026-11-29` · → `docs/backlog-triage.md` (P3), each brief at `docs/briefs/Bn-afk-ready.md`

## Watching

**W2. The empty-Queue backlog offer (v1.18.0) fires in a genuinely NEW session** — `Sonnet 5` · effort `medium` · `AFK/Auto` · added `2026-08-28` · check after `the next new session in a project whose Queue is empty`

**W3. The orphan warning (v1.20.0) fires on a real abandoned item** — `Sonnet 5` · effort `medium` · `AFK/Auto` · added `2026-08-28` · check after `a session that starts an item and ends without a wrap, on v1.20.0 or later`

**W4. Does an install work on a machine that has never seen the private source repo?** — `Opus 5` · effort `high` · `HITL/Auto` · added `2026-09-09` · check after `someone installs from superbole/cairn on a machine that has never had the private repo`
The real dogfooding test, and no current machine can run it — every one has had the private repo, so
all could pass while a stranger fails. When it fires, check: does the orientation print, does
`install_rules` write the managed block, and does the plugin stay silent in a project with no `NEXT.md`.
The silence check has a test since v1.77.0 (`test_empty_queue_diverged.py` case 5). A colleague following the README's "For a team" snippet is the likely way this fires.

**W13. No new commit carries the work email (B105's prevent half)** — `Sonnet` · effort `medium` · `AFK/Auto` · added `2026-11-29` · check after `2026-12-03`
He switched on GitHub's "Block command line pushes that expose my email" on 2026-11-29, after 8 of the last 30 commits on `main` (2026-11-27 and 2026-11-28) carried the work address. Check: `git fetch`, then list the author and committer emails of every commit on `origin/main` and `origin/afk/*` since 2026-11-29, printing only the domain. All noreply means the prevent half of B105 is done: say so in B105 and leave the history-rewrite half there (HITL, force-push, his call). Any work address means a push got through the block. Name the commit and the machine it came from (the subject usually says), and tell him which machine still needs `git config --global user.email` set to the noreply address.

**W14. The shell-write guard asks for real in a fresh session** — `Sonnet` · effort `medium` · `HITL/Auto` · added `2026-11-29` · check after `the push of v1.74.0 has landed and the plugin has updated to it`
B138's last step, not runnable when it was built: v1.74.0 was not installed, and the guard is silent without the write block. Check: put `{"blockWritesOutsideWorkingDirectories": true}` in this repo's `.claude/settings.local.json` (a machine that has it in `~/.claude/settings.json` already needs nothing), then in a fresh session here `echo hi > ~/Projects/octopod/x.txt` must bring up a permission prompt naming `>` and the target (decline it), and `head ~/Projects/octopod/x.txt` must run with no prompt. If the prompt does not appear, confirm `hooks.json` in the installed copy names `shell_write_guard.py`, and feed the payload to the hook by hand, as the 2026-11-29 CHANGELOG entry did. Delete `x.txt` if anything created it, and the local settings file if you added it.

**W15. A pull of the other laptop's work no longer raises "did not finish cleanly"** — `Sonnet` · effort `medium` · `HITL/Auto` · added `2026-11-29` · check after `the first session start on v1.75.0 that follows a pull of another machine's commits`
v1.75.0 (B122, D69) counts only this checkout's own commits. Check: the orientation shows no "N commits since the last wrap" for the pulled commits. Compare with `git log --format='%h %an %s' $(cut -d' ' -f1 .claude/.last_wrap)..HEAD` and the HEAD reflog. A box that is still there should hold only this machine's own commits; if those are a wrap's trailing sync or `NEXT.md` commits, that is B159, not a regression. If it holds up, ask him whether to delete the "did not finish cleanly: N commits since the last wrap" bullet from his profile (in `cairn-private`, outside this repo). The bullet itself says to delete it once B122 is fixed. Don't edit it without his yes.

**W16. The `0.` line and the sweep work on a real merge** — `Sonnet` · effort `medium` · `HITL/Auto` · added `2026-11-29` · check after `the first session start on v1.76.0 here`
W6's replacement (B112, B157). Check: the orientation shows `0. Review …` while cairn PRs 203 and 205 are open (203 was CONFLICTING on 2026-11-29). "do 0" reviews them on one page and he merges. After a merge, a later session start shows `0. Bookkeeping due`, and the wrap receipt's `branch_sweep` step reads `SKIP` until it is booked. If no `0.` line appears, run `issues_backlog.py --refresh --report` and read `prs_error` in the project's `issues.json`.

---

`cairn` — session re-entry for people who cannot hold state between sessions.
Aim: a stranger installs from this repo and orients in their own project with no manual setup.
Backlog: [BACKLOG.md](BACKLOG.md). Finished work: [CHANGELOG.md](CHANGELOG.md).
Reasons: [docs/decisions.md](docs/decisions.md). Guide: [docs/guide.md](docs/guide.md).

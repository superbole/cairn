# Open PRs in front of him at session start, and bookkeeping and housekeeping after every merge

`Sonnet` · effort `medium` · `HITL/Auto` · from `BACKLOG.md` B112 and B157 (B131 folded in) ·
designed and approved 2026-11-29 · decisions D72–D76

**Prior decisions:** D39 (the merge is his), D65 (`--root`), D72, D73, D74, D75, D76

The design is settled. This brief is for building it. If something below turns out to be wrong
when you meet the code, stop and say what, rather than redesigning it.

## Why

Today the only reminder of open PRs is W6, a dated watch. Reviewing means reading PR bodies and
diffs on GitHub, and nothing notices a merge, so the bookkeeping waits until he asks. In his words,
2026-11-28: *"I shouldn't need to ask you to do bookkeeping and housekeeping."* On 2026-11-29 he
said this applies to **every run**, not only AFK firings (D75). The evidence: route-browser B1 merged
2026-11-24 and was still `queued` on 11-28, and 13 merged branches and 5 worktrees were still on
DeepThought.

He usually presses merge on GitHub between sessions. So the next session start is the only point
that can notice a merge, and the wrap is the only point that can refuse to finish without the
bookkeeping.

## Who does what (D76)

- **Parent session, or any session working on main:** `/cairn:wrap` does the bookkeeping and the
  housekeeping (step 6 below). It sees every merged branch, the children's included.
- **Child session in its own worktree:** commits, pushes its branch or opens its PR, reports, and
  stops. It does **not** write `CHANGELOG.md`, `NEXT.md` or `BACKLOG.md`. Its work hasn't merged,
  so a close would be premature, and parallel children would all conflict on the top of CHANGELOG.
  It can't remove the worktree it is running in. The first wrap after its merge books it and sweeps
  it. AFK PRs already work this way.
- **Child session in the parent's checkout on main:** the full `/cairn:wrap`, like any session.

Write that as a short paragraph in `plugins/cairn/rules/CLAUDE.md`, under "Handing work back to the
session that started you", naming D76.

## Facts the design rests on (measured 2026-11-29; line numbers drift, so search)

- `plugins/cairn/hooks/session_orientation.py` already makes one network call (`git fetch`, 8 s,
  `_divergence_warning`) and spawns a detached `issues_backlog.py --refresh` at each start.
  `issues.json` in `state_dir(root)` (`reentry_state.py`) holds open issues only, no PRs. Its
  format is `{"repo","issues","at","host"}` (`_build`), with `error`/`error_at` on failure. Wrap
  step 8a refreshes it live.
- `IssueHost` (`hooks/issue_host.py`) has no PR method, and no code calls `gh pr list`.
- Queue items are counted by `_QUEUE_ITEM_RE`. The RELAY FIRST tier is the inline `urgent`
  boolean, with its prose a few hundred lines below and the tier table in `docs/design-notes.md`.
- `wrap_receipt.py`: a REQUIRED step can report `n/a` (as `briefs` and `inbox` do). Add a step in
  `steps()` with `put()`.
- `backlog_file.write()` sets `closed \`YYYY-MM-DD\`` (`_CLOSED_RE`). B45 (`changelog_status`) keeps a
  close unless a later dated CHANGELOG heading names the item.
- CHANGELOG already cites PRs as `#201 (B98)`, so "is this PR booked?" is a grep for `#<n>`.
- `delete_branch_on_merge` is on for cairn, tv-photo-rotator and power-roller, and off for
  route-browser. So remote branches mostly delete themselves.
- AFK worktrees are at `Projects/.afk-worktrees/<repo>-<slug>`, with their dossiers beside them and
  an `archive/` folder.
- The template for the tool is `plugins/cairn/tools/archive_reviews.py`: a dry run by default,
  `--apply`, `--root`, `Refused` → exit 1, never commits.

## Build

1. **PR state goes into the existing cache, with no new network call at start (D73).** Add `prs()`
   to `GitHubHost`: `gh pr list --state all --limit 50 --json
   number,title,headRefName,headRefOid,state,mergedAt,url,mergeable`. Every head, not only `afk/`
   (D75). GitLab returns `None`, with a `ponytail:` note naming MRs as the upgrade. `_build` stores
   the result as `"prs"`. A PR-list failure must not fail the issue refresh, and the reverse. One
   session of staleness is fine, because the wrap refreshes the cache and checks it.
2. **Due is derived from state, with no marker (D72).** New `plugins/cairn/hooks/prs.py`, pure, used
   by the orientation, the receipt and the tool.
   - *open* = the cached OPEN PRs.
   - *due* = MERGED PRs with `mergedAt >= FLOOR`, where FLOOR is the ship date, so older history
     never shows up as owed. A PR is due if CHANGELOG.md doesn't mention `#<n>` (bookkeeping owed),
     or a local branch or worktree for its head still exists (housekeeping owed).
   - It is idempotent: once both are done, the PR stops being due.
3. **Orientation.** Inside `if nxt:`, between the header and the queue loop, print
   `0. Review N open PRs — #n Bnn title (link)…` and/or
   `0. Bookkeeping due: N PRs merged… / N branches-worktrees to clean`. Print nothing when both are
   empty. Both feed `urgent`, the RELAY FIRST prose and the tier table. The branch and worktree
   count reads local git only.
4. **"do 0" runs the review, then the sweep, in one session.** `/cairn:next` routes it to a new
   `plugins/cairn/skills/next/references/pr-review.md`. For each PR:
   - Read the diff against the PR body (the dossier, for AFK PRs) and any `Scheduled review` comment.
   - Settle any "needs the reviewer's check" finding by running the check.
   - Note CI and `CONFLICTING`.

   Then publish ONE Artifact page per batch, with a card per PR: what it does (2 lines), the calls
   made on his behalf FIRST, the verdict, CI and the link. Offer an outside (Cursor) review in one
   line. He presses Squash and merge (D39; `gh pr merge` stays denied). A PR that a merge made
   conflicting gets rebased, re-tested and pushed with `--force-with-lease`. Then run the sweep,
   then `/cairn:wrap`.
5. **`plugins/cairn/tools/branch_sweep.py` does the mechanical half.** A dry run unless `--apply`,
   with `--root` per D65. It lists merged PRs live and filters them through `prs.due`.
   - A worktree whose HEAD == `headRefOid` gets `git worktree remove`. A local branch whose tip ==
     `headRefOid` gets `git branch -D`. Then `git worktree prune`. PRs are squash-merged, so
     `--merged` is useless for these.
   - **Any other local branch or extra worktree** (his ask; e.g. ai-coach's 22 stale `claude/*`
     branches and 3 detached worktrees under `.claude/worktrees/`) is removed without asking ONLY
     when it has provably landed: its tip is an ancestor of `origin/main`, or equals a MERGED PR's
     `headRefOid`, and the worktree is clean. Everything else is listed as "stays" with its last
     commit date, for his yes. It is never deleted.
   - The dossier, if any, moves to `.afk-worktrees/archive/`, with the folder derived from the
     worktree path.
   - The `Bnn` in the branch name gets `closed <mergedAt date>` via `backlog_file.write()`.
   - **Remote branches are never deleted by the tool, only reported (D74).** Branches of PRs that
     were closed without merging (cairn #90 and #104 are still on origin) are listed for his yes.
   - It prints the prose half per PR for the agent to write: a CHANGELOG entry citing
     `**Bnn closed.**` and `#n`, the NEXT.md lines naming Bnn (drop, renumber, fix `blocked by`),
     any decision rows the dossier proposes, and in cairn the version bump plus `build_cursor.py`.
   - Then `sync_backlog.py`, with its write-back committed separately. The tool never commits.
6. **A wrap can't finish with a merge unbooked.** `/cairn:wrap` gets step 1b: the
   `branch_sweep.py` dry run. If anything is due, apply it and do the prose half before step 2, so
   B45's dated entry follows the close. `wrap_receipt.py` gets a REQUIRED step `branch_sweep`, read
   from the cache that step 8a refreshed:
   - `n/a` when nothing is due, or the host is not GitHub.
   - `skipped` when due PRs remain.
   - `ran` when this session cleared some.
   - A cache `error` gives `n/a` with the error in the detail. It is not `UNKNOWN`.
7. Version bump, `build_cursor.py`, CHANGELOG. Delete W6 from `NEXT.md` once this ships. Close B112,
   B157 and B131.

Out of scope: AFK firings doing their own housekeeping (`workspace` `docs/afk-weekly-prompt.md` §2),
GitLab MRs, and pointing ai-coach's `check_dirty_tree.py` at the tool (a later ai-coach change).

## Verification

- `plugins/cairn/tools/test_prs.py`: open and due from a fixture cache plus a tmp repo. Cover a
  CHANGELOG mention, a branch present and absent, the floor date, and a differing tip that is kept.
- A dry-run and apply test for `branch_sweep.py` on a tmp repo with a fake worktree, including an
  unlanded branch and a dirty worktree that must both survive.
- New-step cases in `test_wrap_receipt.py`, and `test_cursor_build.py` after the bump.
- Live in cairn: run `issues_backlog.py --refresh`. The orientation should then show
  `0. Review N open PRs` with whatever is open at the time, and the `branch_sweep.py` **dry run**
  should list nothing due (everything up to #202 is booked). Don't `--apply` live without showing
  him the dry run first.

## Stops

None planned. It is `HITL`, so it pushes. Destructive deletes of anything not provably landed wait
for his yes, which the tool enforces by listing rather than deleting.

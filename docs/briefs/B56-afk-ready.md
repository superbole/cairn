**B56 is not AFK as filed: the proof run writes to the employer's GitLab and needs the reviewer to name the project (Q1). A small code part (stage 1) is AFK now.**

# B56: prove the GitLab writes (update, label, label create, note)

Groomed 2026-12-26 by the scheduled firing. Nothing here was run against a GitLab server.

## Question for the reviewer

**Q1. Which throwaway GitLab project may the proof run write to?** Never a real work repo.

- **A.** A new, empty private project that the reviewer creates for this and deletes afterwards. Recommended: nothing real can be touched and the four labels do not exist yet, so `label create` is really exercised.
- **B.** An existing scratch project. `label create` only runs for labels it lacks, so delete `backlog`, `displaced`, `afk` and `hitl` there first.
- **C.** Do not run it; wait for a real wrap to exercise the writes. Two of them would still fail unseen (below) unless stage 1 lands.

## Found while grooming: two failed writes are silent

- `plugins/cairn/tools/sync_backlog.py` `push()`: `host.add_labels(it["issue"], want)` discards the result. A rejected label update prints nothing.
- `plugins/cairn/hooks/issue_host.py` `GitLabHost.close()`: the `issue note` result is discarded. A failed note prints nothing.

So "the sync ran clean" is not evidence for either. Every write in stage 2 must be read back.

## Stage 1 (AFK): make both failures visible

- `sync_backlog.py`: when `add_labels` returns not ok, append `  ! B<n> — could not label #<issue>: <err>` to the log. The item is still kept.
- `issue_host.py` `GitLabHost.close()`: when the note fails, return `(True, "closed, but the comment failed: <err>")`. The close still counts.
- `sync_backlog.py` close branch: when `ok` is true and `err` is non-empty, log it after the `closed #N` line.
- No change to `GitHubHost.close()`: it sends the comment in the same command.

**Tests** (fixtures only, no real CLI):
- `plugins/cairn/tools/test_issue_host.py`, beside the existing close checks: note fails, close succeeds -> ok is true and the message names the comment; both succeed -> empty message.
- A fake host whose `add_labels` returns `(False, "boom")` driven through `sync_backlog.push()` -> one `!` line, item kept. Put it in `plugins/cairn/tools/test_sync_flags.py`, beside the existing `sb.push(` tests.

**Done when:** both failures appear in the sync output, and `run_tests.py --timeout=300` passes.

## Stage 2 (HITL): the proof run, after Q1

In a scratch directory outside any project: `git init`, add the throwaway project as `origin`, and write a `BACKLOG.md` with one open item (with an `Opus`/`HITL` fields line) and a `CHANGELOG.md` with a dated heading. Stop and name the project before the first write. `tools/` paths are under the plugin root.

| Write | How to force it | Read back with `glab api` |
|---|---|---|
| `label create --color '#…'` | `tools/label_backlog.py --root <scratch> --ensure` | `projects/:id/labels`: four labels with their colours |
| (create, already proven) | `tools/sync_backlog.py --root <scratch> --push` | `projects/:id/issues/<n>` |
| `issue update --label` | change the item from `HITL` to `AFK`, push again | `labels` has `afk`. `hitl` is expected to stay: the call only adds |
| `issue update --description` | change the item's body text and title, push again | `title` and `description` match the file |
| `issue note` on a closed issue | add a `closed` date to the item and a CHANGELOG line naming it, push again | `projects/:id/issues/<n>/notes` has the "Done" note; `state` is `closed` |

The B56 entry calls the description flag `--description-file`. `glab` has no such flag and the code uses `--description` (B58), so that is the one to prove.

Watch for: a command that hangs instead of failing (a prompt), and `#` in label colours. Any fix belongs in `GitLabHost`, not in callers. It needs a machine that is logged in to that GitLab host.

## Fields line to paste into BACKLOG.md

For stage 1:

`Sonnet 5` · effort `medium` · `AFK/Auto`

After stage 1 lands, set it back to `Sonnet 5` · effort `medium` · `HITL/Auto` for stage 2.

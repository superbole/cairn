**Not AFK-ready: B42 needs the reviewer's decision (Q1 to Q4 below). Stage 1 (a Stop-turn detector for future-commitment phrasing with `NEXT.md`/`BACKLOG.md` unchanged) becomes AFK once Q1 and Q2 are answered (Q3 and Q4 then take their recommended answers unless the reviewer says otherwise). Stage 2 (the cross-repo claim check) and stage 3 (the "finished but never cleared" item) are separate and smaller.**

# B42 — a commitment made in chat never reaches disk: groom brief

Backlog: `BACKLOG.md` B42 (issue #40), `Opus 5` · effort `high` · `HITL/Plan` · added `2026-09-06`.
Written by the scheduled firing on 2026-12-13 against `origin/main` at `88a7588`. Every file:line
below was read at that commit. No transcript was read: the transcript shape is described from
the code that already reads one (`hooks/attendance.py`), not from a sample.

**Prior decisions:** `docs/decisions.md` has no row on B42 or on a commitment detector (searched
for `B42` and `commitment`). Bearing on this item: D4 (a verdict is a quotation, never prose), D5
and D6 (a detection is reported and never changes the verdict). The entry's own rejections stand:
a stricter rule, blocking every Stop, doing it at wrap, and an LLM judge.

**Not the same B42:** `tools/check_exits.py:7` says "STAGE 1 OF B42". That is the numbering of the
private repo this one was seeded from (its subject is aggregating exit records, and it shipped).
It is not this entry. Worth a one-word fix at the attended pass so a reader does not take this
entry as half done.

## The ask, as filed

A session promised three follow-ups in chat, wrote none down, and left a finished item at Queue
position 1. The rule against this is in `rules/CLAUDE.md`, both skills and a `[to the agent]` line,
and was broken anyway, so a fourth copy of the rule is not the fix. The entry proposes a `Stop`-hook
detector: future-commitment phrasing in the last reply **and** `NEXT.md`/`BACKLOG.md` unchanged since
session start, one line, never blocking, never touching the verdict. Two further holes are filed in
the same entry: an item started this session whose `NEXT.md` line was never cleared, and a
cross-repo claim (a brief, a backlog id, a closed watch in a sibling repo) that does not exist there.

## What exists today, with evidence

| Piece | Where | What it means for B42 |
|---|---|---|
| A `Stop` hook already runs every turn | `hooks/hooks.json:70-79` wires `dirty_tree_warning.py` | B42 needs no new hook registration. Its check can run inside `_handle_stop()` and join that hook's one `systemMessage`. |
| That hook's anti-nag rule | `dirty_tree_warning.py:109-125`: warn only when the state got **worse** than the last warning, per-session record `stop-<session>.json` | The same record can hold "commitment warned for reply hash X", so the line is said once per new reply, never every turn. |
| B43 already speaks at the same moment | `dirty_tree_warning.py:115-152` ("Good point to stop") | Two messages from one hook in one turn must be one `systemMessage`. Adding B42 there keeps it to one. |
| Session-start hashes of `NEXT.md` and `BACKLOG.md` | `wrap_receipt.py:179` (`TRACKED`), `baseline(root, session)` `:407`, `_changed(root, base, name)` `:448` | "Unchanged since session start" is already measurable with no new state, as the entry asks. `_changed()` is private; the detector should call a small public wrapper rather than reach in. |
| Session id inside a hook | `dirty_tree_warning.py:101` reads `event["session_id"]`; `wrap_receipt.session_id()` `:244` reads the env | The Stop event's id can be passed to `baseline(root, session)` directly. |
| Reading the transcript | `hooks/attendance.py:39-47` `_main_transcript(payload)` picks `transcript_path`, preferring the main session file over a subagent's | Reuse it. Nothing in the plugin reads the **last assistant reply** yet. |
| Cursor's `stop` | `dirty_tree_warning.py:198-204`: Cursor submits a printed message as the next prompt (B57), so the hook stays silent there | Cursor gets no B42 line either. Stated limit, not a gap to fix here. |
| "Item started, never closed" | `item_open.py:167-217`: reported at the NEXT session as "started ... and never closed" | Entry's stage 3: the wording says abandoned, and nothing speaks in the same session. |

## Questions for the reviewer

**Q1. Who hears the line: the user, or the agent?** This decides whether the detector can fix
anything.
- (a) **The user** (`systemMessage`, as `dirty_tree_warning.py` does today). Cheapest, never
  changes the session's flow. But the user then has to say "write it down", which is the carrying
  `rules/CLAUDE.md` says never to put on them ("Never ask the user to remember anything").
- (b) **The agent, once.** A Stop hook may return `decision: block` with a `reason`; Claude Code
  then continues the turn with that reason as its instruction. Guarded by the event's
  `stop_hook_active` flag (never block twice in a row) and by the per-reply record, it fires at
  most once per offending reply, and the agent writes the item down itself. The entry rejected
  "blocking the Stop" because it fires on read-only sessions; with the phrase-and-unchanged gate
  it fires only where a commitment was detected. **Recommended**, because only (b) removes the
  carrying. Cost: a false positive costs one extra agent turn instead of one line of noise.
  Not checked in this run: the exact current shape of the Stop hook's block output.
- (c) Both: block once for the agent, and show the user a one-line note that it happened.

**Q2. How strict is the phrase gate?** The rules now require a loose thread to get its
recommendation **in the same reply** ("A loose thread gets its recommendation in the SAME reply",
`rules/CLAUDE.md`). So "you should push this now" is the rule being followed, not broken, and the
entry's list includes *you should* and *then run*.
- (a) **Future-only phrases.** Keep the phrases that point past this session (*next session,
  at some point, keep an eye, after the deploy, worth checking later, don't forget, remember to,
  we should also, still needs, outstanding*); drop *you should* and *then run*, which are present-tense
  recommendations. **Recommended.**
- (b) The entry's full list, accepting more false positives.
- (c) (a) plus a second tier for *you should* that fires only when the reply also names a time
  word (*tomorrow, next week, later, after*).

**Q3. Fire in a project with no `NEXT.md`?** The rules say: offer `NEXT.md` once, at the natural
stopping point, when work with a future appears in a non-member project. A commitment detector is
exactly that signal.
- (a) **Members only** (`NEXT.md` exists). The non-member offer stays a rule. **Recommended** for
  stage 1: it keeps the change inside the system's own opt-in.
- (b) Also in non-members, worded as the one-time `NEXT.md` offer, and remembered per project so
  it is never repeated.

**Q4. Which downgrade cites count as "written down"?** The entry downgrades a reply that cites a
`Bn`/`Wn`/`Dn` or a `NEXT.md`/`BACKLOG.md` path. But citing an EXISTING id ("this is B12's job")
does not write anything new, and the hash gate already tells whether the files changed.
- (a) **Drop the cite downgrade; the hash gate alone decides.** If `NEXT.md` or `BACKLOG.md`
  changed this session, stay silent. **Recommended**: one signal, measured, not inferred from prose.
- (b) Keep the cite downgrade as the entry wrote it.

## Stage 1: buildable as soon as Q1 and Q2 are answered

Fields line to paste into `BACKLOG.md` for stage 1: `Sonnet` · effort `medium` · `AFK/Auto`
(if Q1 is (b) or (c), keep `Opus` · `high`, because the block path needs care).

- **New `plugins/cairn/hooks/commitment_scan.py`**, pure functions, no git, no network:
  - `last_reply(transcript_path) -> str | None`: read only the tail of the JSONL (cap the read,
    e.g. the last 512 KB, because transcripts run to many MB), walk back to the last real user
    prompt (a `user` entry whose content is not a `tool_result`), and join the `text` blocks of
    every `assistant` entry after it. A turn has several assistant entries when tools ran.
    None on any read or parse problem.
  - `commitments(text) -> list[str]`: the matched phrases, after removing fenced code blocks and
    inline code spans (a reply quoting this list must not trip it), case-insensitive,
    word-bounded. The phrase list per Q2, as a module constant with a comment naming each source
    instance.
- **`plugins/cairn/hooks/wrap_receipt.py`**: a public `changed_since_start(root, session, name)`
  that wraps `_usable(baseline(...))` and `_changed()`. Returns None when not measurable.
  Open PR #238 also changes this file, so a firing will treat it as busy until #238 lands; the
  wrapper is small enough to rebase by hand if the reviewer wants stage 1 sooner.
  `_changed()` compares content only, so a `NEXT.md` change that a pull or another concurrent
  session brought in reads as "changed" and silences the detector for the rest of the session.
  `_changed_by_session()` (`wrap_receipt.py:547`) already answers "did THIS session change it",
  at the cost of an `attribution()` call (a reflog read and `git status`) per Stop. Either is
  defensible: `_changed()` fails quiet (a missed line), `_changed_by_session()` is the precise
  answer but costs git calls every turn. The build should pick one and say which in its PR;
  `_changed()` is the cheaper default.
- **`plugins/cairn/hooks/dirty_tree_warning.py`** `_handle_stop()`: when `NEXT.md` exists (Q3),
  the reply has commitments, and neither `NEXT.md` nor `BACKLOG.md` changed since start (both
  measurable; any None means stay silent, never guess), add one line naming at most three matched
  phrases and saying where they go (`NEXT.md` Watching for a dated or event trigger, `BACKLOG.md`
  otherwise). Record the reply's hash in the existing `stop-<session>.json` so the same reply is
  never flagged twice. Under Q1 (b), return the block form once, honouring `stop_hook_active`.
  - **The check must not sit behind the tree-state gates.** `_handle_stop()` returns None before
    building any line when the root is not a repo (`:95-96`), when the tree is no worse than at
    the last warning (`:124-125`, the common case: a clean tree on an ordinary turn), and when
    there is no state directory (`:128-129`). A commitment line added among the existing lines
    would therefore never fire on a clean tree, which is most turns. Compute the commitment line
    independently and join it with the tree lines, so either can speak alone. Bypass only the
    "no worse" gate. Keep the other two: with no repo there is no baseline to measure against,
    and with no state directory there is no record, so the same reply would be flagged on every
    turn, which is the wallpaper `:126-127` exists to prevent.
  - **The record is rewritten whole every turn.** `_save()` at `:122` writes a fresh dict of
    `paths`, `unwrapped`, `landed` and `at`, so a reply-hash key stored by the new check is
    dropped on the next turn. Carry the key forward in that same `_save()` call, and test that
    it survives a turn with no commitment.
- **Tests, fixtures only** (new `plugins/cairn/tools/test_commitment_scan.py` for the pure
  functions, and a section in `plugins/cairn/tools/test_stop_nudge.py`, which already drives
  `dirty_tree_warning.py`'s Stop branch, for the wiring):
  - a reply with "next session we should also..." and unchanged files: flagged;
  - the same reply after `NEXT.md` changed: silent;
  - the phrases inside a fenced block or backticks: silent;
  - "you should push this now" under Q2 (a): silent;
  - the same reply on the next turn: silent (the record);
  - no baseline for the session: silent;
  - a transcript whose last turn has tool calls between two assistant text entries: both texts read;
  - a truncated or non-JSON last line: no crash, silent;
  - CRLF line endings in the transcript: read.
- **Done when:** the full suite passes, and the hook says nothing in a session whose replies hold
  no commitment (the common case), which the tests cover by a plain reply fixture.

## Stage 2: the cross-repo claim (the entry's fourth instance)

Smaller and fully mechanical, so it may be the better first build. At `/cairn:wrap`, parse the
CHANGELOG entry this session wrote for `` `<repo>` B<n> `` and `<repo>/<path>` shapes, resolve each
repo through the same lookup `tools/check_repos.py` uses, and report any id or path that does not
exist there. Report only, never the verdict (D5). Needs one answer: is a sibling's checkout found
by directory name next to this one, and what happens when it is not on this machine (say
"not checkable here", never "missing").
It edits `skills/wrap/SKILL.md`, which open PR #238 also changes, so build it after #238 lands.
Fields line once that is answered: `Sonnet` · effort `medium` · `AFK/Auto`.

## Stage 3: "finished but never cleared"

`item_start.py` stamps the item at `UserPromptSubmit` and `item_open.py` reports it only at the next
session. The same Stop check could say, once, "item N was started this session and `NEXT.md` has not
changed" when the session also made commits. It shares stage 1's gate and record, so build it after
stage 1, not before.

## Not checked

- The current Stop event schema. The plugin's code reads `session_id` (`dirty_tree_warning.py:101`)
  and `transcript_path` (`attendance.py:43`, from another hook event). `stop_hook_active` and the
  `decision: block` output are from the Claude Code hooks documentation, not read in this run.
  Also unchecked: whether the event now carries the last message itself, which would remove the
  transcript read.
- Whether two plugins' Stop hooks returning `systemMessage` in one turn both show.
- How often the phrases occur in ordinary replies. A cheap measurement before choosing Q2: run
  `commitments()` over a week of the reviewer's own transcripts on one machine, attended, and count.

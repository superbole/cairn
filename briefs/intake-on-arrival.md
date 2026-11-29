**Plan approved 2026-11-29** (from the B100 plan session). Build from this file. Backlog: `BACKLOG.md` B100, also closes B92.

# B100: Intake. Every item is tiered, deduped and routed when it arrives

## Context
The 2026-11-28 triage was expensive, and nearly everything it fixed came in one way. 16 of the 17 untiered items arrived through `sync_backlog --pull`. Because their author was the owner, none was marked `inbound`, so nothing ever surfaced them. The triage also found 2 duplicates (B114 and B116 had identical titles; B3 and B122 were the same bug in different words), 1 item in the wrong repo (B135, ai-coach code), and 10 groomed briefs with questions that nothing in `NEXT.md` showed.

The goal is to fix intake, so that afterwards only small, signal-driven re-ranks are needed (B113).

D4 and D5 apply: a rule on its own has failed before. So every part below is backed by a **tool check**. It detects and reports, and never blocks the whole wrap.

**Your calls (2026-11-29):**
- Untriaged items added in the last 30 days are listed and trigger RELAY FIRST. Older ones appear only as a count.
- Items pulled during a wrap are tiered in that same wrap. The receipt's `inbox` step counts the listed untriaged items, the same way it counts INBOX bullets.

## Design

### Part 1: untriaged items surface like INBOX bullets
- **"Untriaged" is worked out from the fields. It is not a new flag.** It means an open item that is not queued and is missing `model`, `effort` or `attend`, as `backlog_file.parse()` already reads them.
  - No new word on the fields line, so nothing has to be kept in step with the parser or with B12's `_KNOWN_FIELD_RES`.
  - It also covers the existing stale backlogs in other repos with no migration.
- **`plugins/cairn/hooks/backlog_file.py`:**
  - Add `untriaged(items, days=30) -> (recent, older)`.
  - Extend `summary_lines()` (571-605) to add `, N untriaged (M older than 30d)` to the BACKLOG line.
  - "Recent" means `added` falls within the last 30 days. An item with no `added` counts as older.
- **`plugins/cairn/hooks/session_orientation.py`:**
  - Just after the INBOX block (1563-1577), print `UNTRIAGED — N backlog item(s) with no model/effort/attendance`, followed by `Bn. title` lines. Reuse the `MAX_INBOX_ITEMS` cap.
  - Add the recent list to `urgent` (1174) and to the silent-return guard (1237), so the item triggers RELAY FIRST like an inbox bullet.
- **`plugins/cairn/hooks/wrap_receipt.py`:**
  - The `inbox` step (779-793) passes only when INBOX bullets == 0 **and** recent untriaged == 0.
  - Its detail text names which of the two is left.
- **`plugins/cairn/tools/sync_backlog.py`:** after the pull, print `pulled N, untriaged: B210, B211 (tier them now)`. This lets the wrap act on them in the same run.

### Part 2: search before filing
- **Pull adopts its own copies (B92's pull half).**
  - In `pull()` (571-633), an issue whose body has the `` Synced from `BACKLOG.md` (item Bn) `` footer is never imported.
  - If item Bn is in the file without an issue, the issue is adopted (its number is set on Bn).
  - Otherwise the sync reports `#N is a copy of Bn (#M): close it as a duplicate`. This is report only, because `--pull` makes no host writes (test §4).
- **Push adopts before creating (B92's push half, folded in).**
  - Before `host.create` (469), an open, unclaimed issue whose footer names this Bn is adopted instead of a new one being created.
  - This closes B92. The remote listing is already in hand, so no extra call is needed.
- **Similarity warning.**
  - Add `backlog_file.similar(item, items)`. It scores word overlap between stemmed titles with stopwords removed, plus shared backticked path and identifier tokens. It uses stdlib only (`re`, maybe `difflib`).
  - The sync runs it on every item about to be created and every item it pulls, and prints `⚠ B210 looks like B3 (shared: …). Merge it, or leave it if they differ`.
  - **It warns and does not hold** (D5).
  - The threshold is set by measurement (see Verification). It must flag B3/B122 and B114/B116, and give 0 false pairs across the current open items.
  - If no threshold manages both, ship exact and footer matching only, and record that in the decision row.

### Part 3: route on arrival
- Add `backlog_file.foreign_refs(root, item)`. It collects backticked tokens from the title and body that look like code: a path, a file extension, or a snake_case identifier. It takes up to 5 and checks each with `git grep -q -F`.
- If 2 or more are named and **none** is found, it returns them.
- The UNTRIAGED listing shows `⚠ names flyctl, postdeploy: none are in this repo. Wrong home?`. The sync's pull and create lines show the same thing.
- This is calibrated on B135's text, taken from git history (`f88ab60^`).

### Part 4: a groom that ends in questions gets a Decisions line
- A groom PR is unattended, so it cannot touch `NEXT.md` (`docs/running-a-batch.md:278-283`). The line is therefore written by the attended bookkeeping, and a check catches it if that is missed.
- **`session_orientation.py --check`** (`check_next()`, 864-910), which wrap step 7 already runs, gains one count. It counts briefs under `briefs/` and `docs/briefs/` that meet all of these:
  - They have `Qn.` question headings.
  - Fewer of their questions are marked `Qn answered` in the top lines (the B31/B34/B35 convention) than there are questions.
  - No `## Decisions` line in `NEXT.md` names the brief's `Bn` or its filename.
  - Their backlog item is not closed.
- That count is printed as `N brief(s) with open questions and no Decisions line: B44-afk-ready.md`. Today it should find B44, which is not in D66.
- **`skills/next/references/pr-review.md`** (the post-merge sweep): a merged groom PR adds the Decisions line in its bookkeeping commit.

### Rule text (short, each one pointing at its check)
- **`skills/next/SKILL.md`:**
  - Step 4: fix the stale "GitHub issues" wording, and triage the UNTRIAGED list together with the inbox.
  - Step 4a: "unjudged" becomes "untriaged", with the 30-day split.
- **`skills/wrap/SKILL.md`:**
  - Step 8: triaging means INBOX plus UNTRIAGED.
  - Step 8a: tier the items the sync names, act on similarity and route warnings, and search before hand-filing. The sync's warnings are the check.
  - Fix the "step 6" cross-reference in 2a; it should point to step 7.
- **`rules/CLAUDE.md`:** in the `INBOX.md` paragraph, add one clause: "…and the UNTRIAGED backlog items listed beside it."
- **Docs:**
  - `docs/file-formats.md`: the untriaged definition.
  - `docs/decisions.md`:
    - D80: untriaged is worked out from the fields; a flag was rejected.
    - D81: warn on similarity, don't hold.
    - D82: the 30-day split and the receipt counting.
  - `CHANGELOG.md` entry.
  - Version **v1.78.0** in `plugin.json`.
- **`BACKLOG.md`:** close B100 and B92.

## Order and overlap
- Open PR #205 (B12) edits `backlog_file.py` and `sync_backlog.py`. Review and merge it first ("do 0"), then branch from main, to avoid a rebase.
- Steps: part 1, then part 2, then part 3, then part 4, then rules and docs, then version, then wrap. One branch, one PR.

## Verification
- New checks in the existing standalone test scripts, run with `python plugins/cairn/tools/run_tests.py`, which must print ALL PASS:
  - `test_backlog_file.py`:
    - `untriaged()` with the recent/older split
    - the `summary_lines` count
    - `similar()` on the B3/B122 and B114/B116 titles
    - `foreign_refs()` on B135's body against this repo
  - `test_sync_flags.py`:
    - pull skips and adopts footer copies
    - push adopts an issue with a footer instead of creating one
    - pull prints the untriaged list
  - `test_session_orientation.py`:
    - the UNTRIAGED block
    - a recent item triggers RELAY FIRST
    - an older item is count only
    - the `--check` count of briefs with open questions
  - Receipt test: the `inbox` step is skipped while a recent untriaged item exists.
- Measurement, with real output shown:
  - Run `similar()` over every pair of open items in the current `BACKLOG.md`, plus B3, B116 and B122 restored from git. Report the threshold and the false pairs.
  - Run `session_orientation.py --check` on this repo and show the briefs it lists.
  - Run the orientation on the 2026-11-27 `BACKLOG.md` (`git show c818508^:BACKLOG.md` or the nearest commit before the triage) in a temp copy. It should list the 16 untriaged items.
- `sync_backlog.py --dry-run` on this repo: no adoption or duplicate lines are expected now.
- Per `AGENTS.md`, run the skill-creator evals for `next` and `wrap` after their SKILL.md edits.
- HITL: stops once, at your review of the PR. It is attended, so it pushes.

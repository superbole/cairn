# Backlog triage — 2026-11-28

A snapshot ranking of all 106 `BACKLOG.md` items. GitHub issues mirror the file 1:1: 99 open issues, none missing from the file, and none in the file closed on GitHub except B116, which was removed. Tier fields (model, effort, attendance) now sit on every item. It ranks against the aim in `NEXT.md`, "a stranger installs and orients with no manual setup", and against his standing pain: false alarms and things he has to remember. **This is a snapshot.** The Queue is the live order. Re-rank from here at the next refill, not from memory.

## P0: this week

| # | Item | Tier | Why now |
|---|---|---|---|
| 1 | **B105** prevent half: GitHub "Block command line pushes that expose my email", plus `user.email` set to noreply on every machine | his 5 min | 8 of the last 30 commits (2026-11-27 and 2026-11-28) carry the work address in a public repo |
| 2 | **B138** shell-write guard hook | Opus · high · AFK/Auto | NB1 makes the read-block swap on Tue 2026-12-01 |
| 3 | **False "did not finish cleanly" package**: B122 (absorbs B3), B140, B6 | Opus · high · HITL/Plan | His profile names this as the alarm that frightens him every session. All three have the same symptom. |

## P1: next into the Queue

| Item | Tier | Note |
|---|---|---|
| **B100 intake package (added 2026-11-29)**: tier, dedupe and route each item when it arrives; a groom with questions writes a Decisions line | Opus · high · HITL/Plan | 16 of the 17 untiered items came in through `sync_backlog --pull`. Fixing intake is what makes this the last big pass. |
| B112 + B157 (absorbs B131): PR review page and post-merge sweep | Opus · high · HITL/Plan | Designed as one piece. Shrinks W6 to nothing. |
| B86 team install, Claude Code | Opus · high · HITL/Plan | The aim |
| B87 + B103 + B4: stale orientation when behind, rewritten or merged | Opus · high · HITL/Plan | One banner, one plan |
| B27 untrusted issue text reaches context | Opus · high · HITL/Auto | Public repo, and the brief exists |
| B83 Cursor baseline from `CURSOR_CONVERSATION_ID` | Opus · high · HITL/Plan | Probe passed. Moved out of the Queue for P0. |
| B149 sync fails in a new repo (labels) | Sonnet · medium · AFK/Auto | The first thing a stranger hits |
| B146 one line per due watch at session start | Sonnet · medium · AFK/Auto | About 3.5K tokens every session, in every busy project |

## P2: AFK burn fodder (specified, no decision left)

Cheapest first: B156 (one line), B142, B154, B108, B126, B149, B146, B144 (absorbs B147), B67 (the refuse-on-duplicate half), B29, B91, B71 (part 1), B12, B20, B92, B136, B109, B35 stage 1 (unblocks B32 and B37), and the stage 1s of B11, B40 and B52 (their briefs say AFK-ready). Then B43, B49, B73, B74, B99.
AFK PRs touch no shared file (`README.md`, `docs/decisions.md`, `plugin.json` and so on). B129's leftover README fix is attended for that reason.

## P3: design, needs his answers (HITL/Plan)

- **Groomed briefs waiting on his questions:** B11 stage 2, B31 (Q2, Q3), B32, B33, B34 (Q2, Q3), B36, B38, B45, B40 stage 2, B52 stage 2. Since 2026-11-29 they are `NEXT.md` **D66**, answered in one sitting.
- **Wrap and receipt:** B104, B5, B128, B145, B148, B150, B151, B155, B114 (absorbs B152).
- **Queue mechanics:** B130, B113, B100, B110 (after B67).
- **Unattended runs:** B84, B101, B120, B90, B77, B50, B123, B124.
- **Other:** B133 (`/cairn:closeout`, proven, and the right tool for the next pass like this one), B121, B42, B47, B48, B22, B30, B28, B24, B41, B127, B88, B89, B62.

## P4: park (no current user, or waits on something else)

B60 (reopen only if someone is seen without Git for Windows; it reads like a watch, not an item), B81 (no Cursor-only colleague exists), B79, B80, B94 (Cursor and Grok), B53, B54, B55, B52 stage 2 (timesheet), B56 and B115 (need NB1 or NB5, so per the profile their watch belongs in `workspace`), B106, B117, B118, B119 (wait for the review backlog to clear, as B106 says), B39 and B37 (wait on B31 and B35).

## Closes and merges (applied 2026-11-29 at his yes; B135 went to ai-coach's `INBOX.md`)

| Item | Action | Evidence |
|---|---|---|
| B116 | **Removed** | Duplicate of B114. #137 was already closed as not planned, and B129 said to remove it. |
| B147 | Close into B144 | `next_id()` = highest spent + 1, so 346 after B346 is correct |
| B135 | Move back to `forge-ai-coach` | `flyctl`, `postdeploy` and `_is_deploy_command` appear nowhere in this repo |
| B3 | Merge into B122 | Same root cause (`unwrapped_commits`). B3's wrap-shaped-commit fix is B122's option (c). |
| B144 | Merge into B67 | Same marker. His call (rename it) answers B67's "decide". |
| B152 | Merge into B114 | B152 says to design them together |
| B131 | Merge into B157 | B157 says it folds B131 in |
| B71 part 2 | Merge into B99 | Same rule. B32's design (INBOX append, issue only when the repo is not cloned) settles the conflict. |
| B129 | Close after the README line | The version half shipped (1.73.0) |

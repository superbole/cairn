**B48 is not AFK as filed: it needs the reviewer to answer Q1 to Q3 below. After that the build is AFK.**

# B48: show how much code has shipped since anyone last reviewed it

Groomed 2026-12-26 by the scheduled firing. Read from the code; nothing was built or run.

## Already decided

`docs/decisions.md` D6: code review is **offered at the commit step** with a running count of source lines since the last review (per volume, not per calendar). Security review is trigger-based. Neither runs at the wrap close or on a schedule. The backlog entry adds: the marker (last reviewed sha) is committed in the repo, and the same offer also runs `/verify` when the change is code.

## Questions for the reviewer

**Q1. What counts as source?**

- **A.** Everything except `*.md`, lock files and binaries. No setup. Recommended.
- **B.** A named list (`*.py`, `*.sh`, `hooks.json`). Exact here, wrong for other projects.
- **C.** A, plus `skills/**/SKILL.md` and the rules file, since in this repo that prose is behaviour.

**Q2. Threshold, or always shown?**

- **A.** Always shown at the commit offer when the count is above zero. Recommended: a threshold is a number nobody can justify yet.
- **B.** Shown only above N lines.

**Q3. Does a partial review reset the count?**

- **A.** No. Only a review of the whole range moves the marker; a partial one leaves it. Recommended: one sha cannot say which files were covered, and over-counting fails safe.
- **B.** Yes, any review moves it.
- **C.** Per-file record. Exact, and much more to build and keep.

The design below assumes A, A, A.

## Design

**New file** `plugins/cairn/hooks/review_debt.py`, shaped like `hooks/archive_offer.py` (uses `reentry_state.git` and `project_root`; exit 0 always).

- **Marker:** `.cairn-reviewed` at the repo root, one line: `<sha> <YYYY-MM-DD>`. Committed. Not under `state_dir()` and not under `.claude/`.
- `--check`: lines = added plus deleted from `git diff --numstat <sha>` (marker to the working tree, so the change about to be committed counts), skipping excluded files, `-` binary rows and the marker file itself (it is not Markdown, so it would otherwise count as source). Untracked files are not in that diff: count the lines of those listed by `git ls-files --others --exclude-standard`. The commit count is `<sha>..HEAD`. Known limit: another session's uncommitted edits in the tree are counted too.
- `--mark`: write `HEAD` and today. Run only after a whole-range review **and after the reviewed change is committed**; then commit the marker on its own. Marked before that commit, `HEAD` does not contain the reviewed lines and they would be counted again. `--mark` refuses, and says why, while uncommitted or untracked source lines exist.

**Output, four distinct states:**

| State | Output |
|---|---|
| no marker | `no review recorded in this project` and how to start (`--mark`) |
| marker sha unknown here (rebase, shallow clone) | `cannot count: the reviewed commit <sha> is not in this checkout`, never a zero |
| count is zero | nothing |
| count above zero | `<n> source lines unreviewed since <date> (<k> commits)` |

The entry's example says "across 12 sessions". Git does not record sessions, so the line gives commits.

**Security trigger:** if a changed source file in the range contains `subprocess`, `CREDENTIALS.md`, a name containing `TOKEN`, or an issue-host call, the line names `/security-review` and that file. Match `gh` and `glab` as whole words (`\bgh\b`): a plain `gh ` also matches "through " and "high ". A text match, so say "mentions", not "does".

**Wiring:** `plugins/cairn/skills/wrap/SKILL.md` step 4: before committing, run `--check`; if it prints a count, offer review / skip (skip is first-class, the number keeps growing). When the change includes source, run `/verify` first without asking. Record the reason in `skills/wrap/references/incidents.md`. The wrap receipt is not touched. Limit: this covers only the wrap's commit step, so commits made mid-session show up in the count at the next wrap, not when they are made.

**Tests** (`plugins/cairn/tools/test_review_debt.py`, temp git repos, no real `~/.claude/`): no marker; count across two commits; uncommitted and untracked lines included; Markdown and binary excluded; unknown sha says "cannot count"; commit then `--mark` then zero (the marker itself not counted); `--mark` refuses with uncommitted source; CRLF marker file; security line fires on `gh issue` and not on "through ".

**Done when:** those cases pass and `run_tests.py --timeout=300` passes. README line and version bump belong to the attended pass.

## Fields line to paste into BACKLOG.md

Once Q1 to Q3 are answered:

`Sonnet 5` · effort `medium` · `AFK/Auto`

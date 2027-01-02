**B28 is not AFK as filed: it needs the reviewer to answer Q1 and Q2 below. With the recommended answers it shrinks to a small docs change, which is AFK.**

# B28: the on-disk names that still say `reentry`

Groomed 2027-01-02 by the scheduled firing, against v1.86.0. Read from the code; nothing was built or renamed.

**Prior decisions:** D18 (the rename to `cairn`, which left these names on purpose), D7 (the profile file and its import line), D32 (the block header is a whole-line match), D33 (an older plugin never rolls a newer block back), D87 (how `MISTAKES.md` and `CREDENTIALS.md` were moved).

## What carries the old name today

| Name | Lines in `plugins/cairn` | Where code builds or matches it |
|---|---|---|
| `<!-- reentry:begin` / `:end` | 35 | `hooks/install_rules.py`, `hooks/version_drift.py`, `tools/check_install.py` |
| `~/.claude/reentry-state/` | 36 | `hooks/reentry_state.py` (two places), `hooks/cursor_drift.py`, `hooks/scheduled_task_watch.py`, `tools/check_exits.py`, `tools/check_repos.py`, `tools/run_tests.py` |
| `~/.claude/reentry-profile.md` | 20 | `hooks/ensure_profile_file.py`, `hooks/install_rules.py` (the import line) |
| `~/.claude/reentry-private-names.txt` | 4 | `tools/test_payload_clean.py` |

Not listed in B28, same question:

- the settings variables `REENTRY_PROFILE_SOURCE` and `REENTRY_PRIVATE_NAMES`. They sit in each user's `settings.json`, which the plugin only reads, so no migration can rename them;
- the backup suffixes `.bak-reentry-install-…` and `.bak-reentry-profile`.

Some code comments say "B28" and mean something else: in `hooks/machine_identity.py` and `hooks/session_orientation.py` it is the old private repo's B28, the machine mapping. Leave those alone.

## Two hazards B28 does not mention

**1. An older plugin adds a second rules block.** `_find_block()` in `install_rules.py` looks only for `<!-- reentry:begin`. Once the file holds only `<!-- cairn:begin`, any copy of the plugin from before the rename finds no block, and puts its own above the new one. The rules are then loaded twice. D33 does not help, because it compares versions only after a block is found. Old and new copies have run on one machine on the same day before; that is why D33 exists.

*Way out:* the new block keeps one line that starts with the old marker but is not a valid header, for example `<!-- reentry:begin has moved: this block is now cairn:begin -->`. The current code treats such a line as malformed, writes nothing and says so. This comes from reading `_find_block()`; it has not been tried.

**2. Things outside this repo read the state folder by full path.** When another run has marked the machine as busy that day, the stored prompt of this scheduled firing reads two heartbeat files under `reentry-state/_scheduled_tasks/` to see whether that run is over. If it cannot read one, it stops without writing a summary. So after a rename, one leftover busy mark could stop that day's firings with very little to show for it. Other stored prompts were not checked.

## Questions for the reviewer

### Q1. Rename them at all?

- **A.** No. Keep the four names for good, record it as a decision, and say in the docs that `reentry` is the on-disk name. Recommended: nothing is broken by the old name, and both hazards above disappear. What it costs is one explained oddity for a new user.
- **B.** New installs get the new names, existing machines keep the old ones. Nothing is moved, so no live state can be lost. But both names must be supported from then on, and every doc that gives a path has to give two.
- **C.** Move every machine, as B28 proposes. One name in the end. It is the most work, it carries both hazards, and it must be watched on each machine.

B and C get dearer with each new install, so if the name matters for strangers, decide before the plugin is advertised.

### Q2. And the two settings variables?

- **A.** Leave them, whatever Q1 says. Recommended: they are typed once, and only a person can change them.
- **B.** Accept a `CAIRN_…` name as well, with the new one winning when both are set. Only worth it with Q1 B or C.

## If Q1 is A (AFK)

Docs and one comment; no behaviour changes.

1. `docs/file-formats.md`: a short "Names on disk" section listing the four names and two variables, with one sentence: they predate the rename to `cairn` and stay, because they name live state on installed machines. In the same file, "the files `reentry` reads and writes" (line 3) and "the reentry system itself" (the `MISTAKES.md` section) are about the plugin, so they become `cairn`.
2. `hooks/install_rules.py`: the comment "B28 will rename the marker itself: keep whatever replaces this a whole-line match" becomes "The marker keeps its old name (B28): installed files carry it."
3. Leave `docs/decisions.md` to the attended pass. Draft row: *Do the on-disk `reentry` names get renamed? No. They name live state, an older plugin copy would add a second rules block, and stored task prompts read the folder by path.*

**Done when:** a search for "B28 will rename" finds nothing under `plugins/`, and `python plugins/cairn/tools/run_tests.py --timeout=300` passes. The comment ships in the plugin, so the attended pass decides whether it needs a version bump on its own or can ride with the next release.

## If Q1 is B or C (attended)

Write a full plan first. It must cover at least:

- **One function per name** that returns the path in use, called from every place in the table. `run_tests.py` keeps its own copy of the state path on purpose: if that copy is missed, its leak check watches an empty folder and always passes.
- **The marker:** the parser, `version_drift.py` and `check_install.py` accept both; the block keeps the line from hazard 1; `_install_block()` refuses a rules text that contains either marker, as it does for the old one now.
- **The profile:** the import line, `rules/CLAUDE.md` and `cursor/preamble.md` all give the path as fixed text. The profile must exist under the new name before a block that imports it is written.
- **Only for C:**
  - Move the state folder in one rename. If that fails (on Windows an open file can block it), keep using the old folder and try again next session. Never copy half of it.
  - A session still running the old version recreates the old folder and writes its wrap and exit records there. Decide whether those are picked up, as `hooks/global_logs.py` does for the two logs, or lost.
  - Update the stored task prompts on each machine the same day. They are outside the repo and each edit asks him first.

Tests use a temp `CLAUDE_CONFIG_DIR`: a fresh install; an existing one; both names present; a second run that changes nothing; and the v1.86.0 `_find_block()` logic run against a new block, which must refuse.

## Fields line to paste into BACKLOG.md

With Q1 A:

`Sonnet` · effort `medium` · `AFK/Auto`

With Q1 B or C:

`Opus` · effort `high` · `HITL/Plan`

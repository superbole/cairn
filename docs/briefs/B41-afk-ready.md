# B41 groom: the global files under `~/.claude` that live on one machine only

**This entry needs the reviewer's decision before any build. Questions and options are below. Stage 1 can be AFK the moment Q1 is answered yes.**

Groomed by the scheduled firing, 2026-12-12, from `BACKLOG.md` B41 (issue #39) and the code it names. Nothing was built.

## What B41 says, checked against the code

| Claim in B41 | What the code says now |
|---|---|
| `CREDENTIALS.md` and `MISTAKES.md` exist on one machine, unversioned | True. Both live at `<config>/logs/` since v1.81.0 (`hooks/global_logs.py:34`, `:50-59`, D87). They are created empty by `hooks/ensure_credentials_file.py:66-75` and `hooks/ensure_mistakes_file.py`. Nothing copies, syncs or backs them up. |
| `MACHINES.md` is created empty and filled by hand per machine | True. `hooks/machine_identity.py:118-132` writes a template; `_load_table()` (`:135`) reads `<config>/MACHINES.md` only. Its docstring (`:42-48`) says "the user fills in the real rows once, by hand", on every machine. |
| `projects/*/memory/*.md` exist on one machine | True, and not cairn's files: Claude Code writes them. Their directory name is derived from the project's local path, so the same repo has a different memory folder on each machine and on WSL. |
| "The profile already solved this for one file" | True, and there are now two. `REENTRY_PROFILE_SOURCE` copies the profile in, one direction, with a backup (`hooks/ensure_profile_file.py:226-289`, D7). `REENTRY_PRIVATE_NAMES` makes the disclosure checker read its list in place from the store (`tools/test_payload_clean.py:137-158`). Both refuse a relative path and a path inside the current project (D11). D19 puts that store in its own single-purpose repo outside every project. |
| Live symptom: `MACHINES.md` filled in on one machine of three | Not re-measured here; the firing reads no other machine. |

## The four files are not one problem

The B41 entry treats them as one, but they differ in who writes them, and that decides the mechanism.

| File | Writers | Same on every machine? | What a copy needs |
|---|---|---|---|
| `MACHINES.md` | one person, rarely | **Yes**: the fleet table is one fact | One-direction copy or in-place read, exactly like the profile. No merge. |
| `CREDENTIALS.md` | any machine, when a secret is created, moved or revoked | Yes in intent: the inventory is of the whole fleet | Multi-writer. A one-direction copy loses the other machines' edits. |
| `MISTAKES.md` | every machine, append-only | No: each machine appends its own entries | Append-only merge (per-machine files, or a union merge). |
| `projects/*/memory/` | Claude Code, per project | No: keyed by local path | A path-to-project mapping. Not cairn's file format. |

## Questions for the reviewer

**Q1. Does the D19 private store carry `MACHINES.md`?**
- (a) **Yes, read in place.** A new `REENTRY_MACHINES` env var names the store's copy. `machine_identity._load_table()` reads it when set, with the D11 refusals. Recommended: one copy, nothing to go stale, the same shape as `REENTRY_PRIVATE_NAMES`.
- (b) Yes, copied in, like the profile. Works offline when the store is not cloned, but adds a second copy that can drift.
- (c) No. Keep filling it in per machine.

**Q2. `CREDENTIALS.md` and `MISTAKES.md`: what carries them?**
- (a) The store, with **one file per machine** (`logs/MISTAKES.<machine-id>.md`), and readers concatenate them. No merge conflicts ever. It needs `MACHINES.md` (Q1) to name the machine, and changes every reader of the two files.
- (b) The store, one file each, with `merge=union` in its `.gitattributes`. Few code changes. A union merge can interleave two machines' entries and never says so. That is harmless for an append-only log, but less so for an inventory whose rows get edited.
- (c) A synced folder. No versioning, and conflict copies appear silently. B41 lists this and its cost.
- (d) Leave them local. Report only: one session-start line when a global file has never been backed up. Detection, not a fix.

**Q3. Who runs git in the store?** D7 says "the plugin syncs nothing itself". Today the store's own sync script pulls it (D19). A plugin that writes `MISTAKES.md` into a git clone and commits it would break D7. Options: (a) keep D7: the plugin writes the files and the store's own script commits and pushes them; (b) relax D7 for the store only.

**Q4. Are the Claude Code memory folders in scope?** Recommended: no. They are not cairn's format, and their path keys differ per machine. If yes, it needs its own entry.

## Stage 1: buildable as soon as Q1 is (a)

Fields line to paste into `BACKLOG.md` for stage 1: `Sonnet` · effort `medium` · `AFK/Auto`

- **`plugins/cairn/hooks/machine_identity.py`**: a `_table_path()` that returns the `REENTRY_MACHINES` path when it is set, absolute, an existing file and not inside the current project. Otherwise it returns `<config>/MACHINES.md`. `_load_table()` reads `_table_path()`. `ensure_file()` creates nothing when the env var names a readable file. A refused value gets one `[to the agent]` line, as `ensure_profile_file._refusal()` does (`:193-223`), because silence would look like "not set".
- The containment check needs the project root, and today nothing passes one: `session_orientation.py:1088` calls `machine_identity.ensure_file()` with no arguments, and `_load_table()` takes none either. Thread `project_root` through both, the way `ensure_profile_file.ensure(root)` gets it (`session_orientation.py:1059`). With no root, skip only the containment test, as `ensure_profile_file.ensure()` does.
- `_load_table()` has more callers than `ensure_file()`, and every one reads the table with no root today: `table_says_here()` (`machine_identity.py:213`, called from `session_orientation.py:334`), `is_known_machine()` (`:241`), `mismatch_warning()` (`:265`, called from `session_orientation.py:1206`), and `tools/validate_next.py:397`, which calls `mi._load_table()` directly. Each one that gets no root would read an in-project `REENTRY_MACHINES` file unchecked. Two ways to close it, and the build picks one and says which: (a) resolve the root inside `_table_path()` from the cwd's git toplevel when none is passed, so every caller is covered with no signature change; or (b) pass the root at each call site named above (`session_orientation.py:334`, `:1088`, `:1206`, `validate_next.py:397`) and through `is_known_machine()`'s own fallback. (a) is fewer edits; (b) matches how `ensure_profile_file` is called. Either way, add a test that a caller passing no root still refuses an in-project path.
- Reuse, don't copy: the containment test is `ensure_profile_file._contained_in_project()` (`:168-190`). Import it, or move it to a shared helper both modules use.
- **`plugins/cairn/tools/test_machine_identity.py`**, fixtures only, using `CLAUDE_CONFIG_DIR` and a temp store:
  - env unset: the table is read from config, as today;
  - env set to a file outside the project: that table wins, and `ensure_file()` creates nothing;
  - a relative path is refused with a line;
  - a path inside the project is refused with a line, and the config copy is used;
  - env set but the file is missing: the config copy is used, with no line (the same quiet rule as `ensure_profile_file._source()`, `:146-160`).
- Docs, for the attended pass (shared files): one line in `README.md` wherever it documents `REENTRY_PROFILE_SOURCE` (where that is was not checked), and a decisions row for Q1.
- **Done when:** the full suite passes, and on a machine whose `<config>/MACHINES.md` is the empty template, a `run on <id>` annotation is checked against the store's table.

Stage 2 (Q2 to Q4) stays `Opus` · effort `high` · `HITL/Plan` until they are answered.

## Not checked

- Whether the store's sync script would pick up a new file without changes. It lives outside this repo.
- How many machines have a filled-in `MACHINES.md` today.
- Whether `CLAUDE_CONFIG_DIR` is set anywhere in practice. Every path above follows it, as the existing code does.

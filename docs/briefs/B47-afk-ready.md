**B47 is not AFK as filed: it needs the reviewer to answer Q1 (how a project says which doc covers which code). After that the build is AFK.**

# B47: report user-facing docs the session's work left behind

Groomed 2026-12-26 by the scheduled firing. Read from the code; nothing was built or run.

## Already decided

`docs/decisions.md` D5: the wrap **detects and reports**, offers update / file it / skip per doc, and the verdict is unaffected. A docs gap is never `CAIRN OPEN`.

## Question for the reviewer

**Q1. How does a project say which doc explains which code?**

- **A.** An explicit map file in the project. Recommended: it travels with the repo, it is exact, and a project without one hears nothing. Cost: one more file that can itself go stale.
- **B.** A built-in convention (`docs/*.md` explains all code). No setup, but it is wrong for other projects and flags on nearly every code change.
- **C.** Recency only (doc older than the code). No setup, fires constantly. The entry already marks this as the weak one.

The design below assumes **A**. If the answer is B or C, this brief needs rewriting.

## Design under A

**Map file:** `docs/doc-map.md`, one line per doc:

```
- docs/guide.md: plugins/cairn/hooks/*.py, plugins/cairn/skills/*/SKILL.md
- docs/file-formats.md: plugins/cairn/tools/sync_backlog.py
```

Patterns are matched with `fnmatch.fnmatchcase` against repo-relative paths with `/`. Note that `*` also crosses `/`. Lines inside a code fence and lines of any other shape are ignored.

**New file** `plugins/cairn/hooks/doc_drift.py`, shaped like `hooks/archive_offer.py`:

- `--check`: read the map; take the session's paths from `wrap_receipt.attribution(root, wrap_receipt.baseline(root))["paths"]`. A doc is flagged when a mapped path is in that set and the doc is not. One line per doc: the doc, the date of its last commit, one changed path.
- `--skip <doc>`: record the skip in `state_dir()`, keyed by **session id and doc**. Not by HEAD: the wrap's own commits move HEAD and would ask again.
- Exit 0 always. It never touches the receipt's verdict.

**Three outputs that must stay distinct:**

| State | Output |
|---|---|
| no map file | nothing |
| map present, `paths` is `None` (no baseline or reflog) | one line: cannot tell, with the `reason` from `attribution()` |
| map present, nothing flagged | one line that says what was checked |

Every non-empty output ends with the horizon: it cannot see a doc that is wrong without being behind.

**Known limit:** `paths` includes every uncommitted file in the tree, so another session's unfinished edit can raise a flag. Say "changed in this tree" in the message, not "you changed".

**Wiring:** `plugins/cairn/skills/wrap/SKILL.md` step 3a runs `--check` before the commit, so an update lands in the same commit, and offers update / file it / skip. Record the reason in `skills/wrap/references/incidents.md`.

**Also:** describe the map in `docs/file-formats.md`. Shared-file and release work (README opt-in line, version bump) belongs to the attended pass.

**Tests** (`plugins/cairn/tools/test_doc_drift.py`, temp git repos, no real `~/.claude/`): flagged; doc also changed -> not flagged; skip holds across a new commit; no map -> silent; no baseline -> "cannot tell"; Windows-style and CRLF map lines; a fenced example line is ignored.

**Done when:** those cases pass and `run_tests.py --timeout=300` passes.

## Fields line to paste into BACKLOG.md

Once Q1 is answered A:

`Sonnet 5` · effort `medium` · `AFK/Auto`

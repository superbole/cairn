#!/usr/bin/env python3
"""Report, and on `--create` write, the file set every member project carries (B35).

    python plugins/cairn/tools/ensure_project_files.py                # report this repo
    python plugins/cairn/tools/ensure_project_files.py --create       # write what is missing
    python plugins/cairn/tools/ensure_project_files.py --root PATH    # another repo

THE SET. `NEXT.md` (membership, never created here), `INBOX.md`, `BACKLOG.md`, `CHANGELOG.md`
and the rationale record. Before this, only `NEXT.md` was guaranteed and the rest appeared
lazily, so absence meant two things: a missing `NEXT.md` means *not in the system*, but a missing
`INBOX.md` in a member meant only *nobody wrote one yet*. With the set guaranteed, absence in a
member means one thing: never backfilled (D62).

REPORT FIRST, CREATE ON ASKING (D59). A created file is untracked until committed, so a hook
that wrote these at session start would dirty every member repo in sessions about something
else. So this tool writes nothing by default, and `--create` is run at two moments only: right
after a session writes a new `NEXT.md`, and in `/cairn:wrap` after one yes. It never runs git
itself; it prints the `git add` line for the caller.

BLANK MEANS BLANK (B15). A legacy inbox shipped example bullets and a scanner counted four
phantom items. No bullet, fenced or not, goes in a created file, and the blank `CHANGELOG.md` has
no dated heading (`backlog_file._changelog_unreadable_reason()` reads it as `"empty"`).
`BACKLOG.md` is `backlog_file.render([])`, never a hand-written copy of its shape.

THE RATIONALE RECORD HAS NO FIXED NAME (D60). These are the names that count; a new one is one
line in `RATIONALE_NAMES`. If any exists it is reported and nothing is created; otherwise
`docs/decisions.md` is. The search stays on these names: a whole-tree search would take a copied
example for the record.

A NEW BACKLOG.md ARMS THE SYNC (D61). The next wrap's `sync_backlog.py` imports every open issue
not in the file as an `inbound` item, so the report says so, with the count from the
session-start issues cache when there is one. No network.

Exit 0 always (2 for a bad command line): this answers a question, it never fails a wrap.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hooks"))
import backlog_file                                          # noqa: E402

# Checked in order; the first that exists is the record. A trailing `/` is a directory that
# counts when it holds any file; `**/` is any depth, matched against tracked files only.
RATIONALE_NAMES = ("docs/decisions.md", "DECISIONS.md", "docs/adr/", "docs/decisions/",
                   "**/references/incidents.md")
RATIONALE_DEFAULT = "docs/decisions.md"

INBOX = """# INBOX

Capture anything here, one bullet per thought. Each session triages the bullets into `NEXT.md`
or `BACKLOG.md` and clears the file.
"""

CHANGELOG = """# CHANGELOG

Finished work, newest first: one dated entry per session that shipped something.
"""

DECISIONS = """# Decisions

Why this project is the way it is. One row per decision, written when it is made, naming the
option that was rejected and what it cost. Open questions live in `NEXT.md`, not here.

| D | Decision | Rejected option and its cost |
|---|---|---|
"""

_NW = {"creationflags": 0x08000000} if sys.platform == "win32" else {}


def _git(cwd: Path, *args: str) -> str | None:
    try:
        r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=10, **_NW)
    except Exception:
        return None
    return r.stdout if r.returncode == 0 else None


def resolve_root(given: str | None) -> Path:
    """`--root` or the cwd, lifted to its git toplevel. Never the session's stamped project:
    that can be a different repo from the one the shell stands in (B9)."""
    start = Path(given).expanduser() if given else Path.cwd()
    top = _git(start, "rev-parse", "--show-toplevel")
    return Path(top.strip()) if top and top.strip() else start


def rationale_record(root: Path) -> str | None:
    """The relative path of the first known rationale name that exists, else None."""
    for name in RATIONALE_NAMES:
        if name.startswith("**/"):
            out = _git(root, "ls-files", "--", f":(glob){name}")
            hits = sorted(ln for ln in (out or "").splitlines() if ln.strip())
            if hits:
                return hits[0]
        elif name.endswith("/"):
            d = root / name
            if d.is_dir() and any(p.is_file() for p in d.rglob("*")):
                return name
        elif (root / name).is_file():
            return name
    return None


def _import_note(root: Path) -> str:
    """What the next sync will pull into a new BACKLOG.md (D61). Cache only, no network."""
    try:
        import issues_backlog
        paths = issues_backlog._paths(root)
        cache = issues_backlog._load(paths[0]) if paths and paths[0].is_file() else None
    except Exception:
        cache = None
    if cache and cache.get("repo"):
        n = len(cache.get("issues") or [])
        return f"the next sync will import its {n} open issue(s) from {cache['repo']} as inbound items"
    return "the next sync will import any open issues as inbound items, if this repo has an issue host"


def plan(root: Path) -> list[tuple[str, str | None, str]]:
    """(relative path, content or None if present, report line) for each file in the set."""
    rows = []
    for name, content in (("INBOX.md", INBOX),
                          ("BACKLOG.md", backlog_file.render([], root.name)),
                          ("CHANGELOG.md", CHANGELOG)):
        if (root / name).exists():
            rows.append((name, None, f"  present   {name}"))
        else:
            note = f"  ({_import_note(root)})" if name == "BACKLOG.md" else ""
            rows.append((name, content, f"  missing   {name}{note}"))
    found = rationale_record(root)
    if found:
        rows.append((found, None, f"  present   {found}  (rationale record)"))
    else:
        rows.append((RATIONALE_DEFAULT, DECISIONS,
                     f"  missing   {RATIONALE_DEFAULT}  (rationale record: none of the known names exists)"))
    return rows


def run(root: Path, create: bool) -> list[str]:
    if not (root / "NEXT.md").is_file():
        return [f"ensure_project_files: no NEXT.md in {root.name}, so it is not a member project. "
                f"Nothing to do."]
    rows = plan(root)
    missing = [(rel, content) for rel, content, _ in rows if content is not None]
    if not create:
        out = [f"ensure_project_files: {root.name}"] + [line for _, _, line in rows]
        if missing:
            out.append(f"{len(missing)} missing. Run with --create to write them blank.")
        else:
            out.append("The set is complete.")
        return out
    out, made = [f"ensure_project_files: {root.name} --create"], []
    for rel, content in missing:
        target = root / rel
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            # Exclusive create: a file that appeared since `plan()` is never overwritten.
            with open(target, "x", encoding="utf-8", newline="\n") as fh:
                fh.write(content)
        except Exception as e:
            out.append(f"  FAILED    {rel}: {type(e).__name__}: {e}")
            continue
        made.append(rel)
        out.append(f"  created   {rel}")
    if made:
        out.append("Stage them with: git add " + " ".join(made))
    else:
        out.append("Nothing created." if not missing else "Nothing could be created.")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ensure_project_files.py",
                                 description=__doc__.splitlines()[0])
    ap.add_argument("--root", help="the project (default: git toplevel of the cwd)")
    ap.add_argument("--create", action="store_true", help="write the missing files blank")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    for line in run(resolve_root(a.root), a.create):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""The mechanical half of the after-merge bookkeeping and housekeeping (B157, D72-D76).

    python plugins/cairn/tools/branch_sweep.py              # dry run, the default
    python plugins/cairn/tools/branch_sweep.py --apply
    (--root DIR to point at another checkout; default is the current directory's repo)

REMOVES, with `--apply`, only what has provably landed: a clean worktree or a local branch whose
tip equals a MERGED PR's head, or is an ancestor of origin/main. Never the main checkout, this
session's worktree, a locked or dirty one, `main`/`master`, or anything sitting exactly at
origin/main (it has no work of its own, so it cannot be told from one that just started).
Everything else is listed under "stays" for his yes.

ALSO: moves a removed worktree's dossier to `.afk-worktrees/archive/`, and marks the `Bnn` in an
unbooked PR's branch name `closed` in BACKLOG.md, except a groom PR's item and any item named by
`--keep-open B<n>[,B<n>]` (a PR that was only part of it, B171). REMOTE branches are only
reported (D74).
It prints the prose half per PR for the agent to write. It never commits and never syncs.
"""
import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "hooks"))
import backlog_file  # noqa: E402
import issue_host  # noqa: E402
import prs as prs_mod  # noqa: E402
from reentry_state import git  # noqa: E402

AFK_DIR = ".afk-worktrees"


class Refused(Exception):
    pass


def run(root, *args):
    out = git(root, *args, timeout=60)
    if out is None:
        raise Refused(f"git {' '.join(args)} failed")
    return out


def plan(root, prs, floor=prs_mod.FLOOR):
    """(due, worktrees to remove, branches to delete, ["stays" lines])."""
    owed = prs_mod.due(root, prs, floor)
    heads = {p.get("headRefOid") for p in prs if p.get("state") == "MERGED"} - {None, ""}
    base = git(root, "rev-parse", "--verify", "-q", "origin/main") or ""

    def landed(sha):
        if sha in heads:
            return True
        return bool(base) and sha != base and \
            git(root, "merge-base", "--is-ancestor", sha, base) is not None

    def stays(what, sha, why):
        when = git(root, "log", "-1", "--format=%cs", sha) or "?"
        return f"{what} (last commit {when}): {why}"

    trees, kept, remove, held = prs_mod.worktrees(root), [], [], set()
    for w in trees:
        why = prs_mod.why_kept(w) or ("" if landed(w["head"]) else "not provably landed")
        if not why:
            remove.append(w)
            continue
        held.add(w["branch"])
        if not w["main"]:
            kept.append(stays(f"worktree {w['path']}", w["head"], why))
    delete = []
    for name, sha in prs_mod.branches(root).items():
        if name in ("main", "master"):
            continue
        if name in held:
            kept.append(stays(f"branch {name}", sha, "checked out in a worktree that stays"))
        elif landed(sha):
            delete.append(name)
        else:
            kept.append(stays(f"branch {name}", sha, "not provably landed"))
    return owed, remove, delete, kept


def dossiers(repo, w):
    """[(from, to)] for the dossiers beside an AFK worktree: `<worktree>[-*].md` or
    `<repo>-Bnn-dossier.md`. A bare `Bnn-dossier.md` could be another repo's, so it stays."""
    folder = w["path"].parent
    if folder.name != AFK_DIR:
        return []
    found = set(folder.glob(w["path"].name + "-*.md")) | {folder / (w["path"].name + ".md")}
    n = prs_mod.bnn({"headRefName": w["branch"]})
    if n:
        found.add(folder / f"{repo}-B{n}-dossier.md")
    return [(f, folder / "archive" / f.name) for f in sorted(found) if f.is_file()]


def groom(pr):
    """A groom PR writes a brief for an item; the item stays open. Its branch has the groom
    slot right before the item id (`afk/<date>-01-groom-B42-x`), so a fix branch whose slug
    merely contains "groom" (`afk/<date>-01-B171-groom-sweep`) is not one."""
    return "-groom-B" in (pr.get("headRefName") or "")


def keep_numbers(values):
    """`--keep-open B172,35 --keep-open B35` -> {172, 35}. Raises Refused on anything else, so a
    typo never quietly closes the item it meant to keep."""
    out = set()
    for value in values or []:
        for part in value.split(","):
            part = part.strip()
            if not part:
                continue
            digits = part[1:] if part[:1] in "Bb" else part
            if not digits.isdigit():
                raise Refused(f"--keep-open {part!r} is not an item id like B172")
            out.add(int(digits))
    return out


def closes(root, owed, keep=()):
    """[(item number, merge date)] for unbooked PRs whose branch names an open backlog item.
    A groom PR closes nothing, nor does an item in `keep` (a PR that was only part of it, B171);
    with two PRs on one item the newest merge date wins."""
    still_open = {i["n"] for i in backlog_file.open_items(root)}
    newest = {}
    for d in owed:
        n = prs_mod.bnn(d["pr"])
        if d["book"] and n in still_open and not groom(d["pr"]) and n not in keep:
            newest[n] = max(newest.get(n, ""), d["pr"]["mergedAt"][:10])
    return list(newest.items())


def apply(root, remove, delete, marks):
    if marks:
        dates = dict(marks)
        items = backlog_file.parse(root)
        for item in items:
            if item["n"] in dates and not item["closed"]:
                item["closed"], item["queued"] = dates[item["n"]], False
        try:
            backlog_file.write(root, items)
        except backlog_file.Unreadable as e:
            raise Refused(str(e))
    repo = prs_mod.worktrees(root)[0]["path"].name
    for w in remove:
        moves = dossiers(repo, w)
        run(root, "worktree", "remove", str(w["path"]))      # never --force
        for src, dst in moves:
            dst.parent.mkdir(exist_ok=True)
            if dst.exists():
                print(f"  dossier NOT moved, {dst} exists: {src}")
            else:
                shutil.move(str(src), str(dst))
    for name in delete:
        run(root, "branch", "-D", name)
    run(root, "worktree", "prune")


def remote_report(root, prs):
    """Remote branches of merged or closed PRs that are still on origin. Reported only."""
    out = git(root, "ls-remote", "--heads", "origin", timeout=30)
    if out is None:
        return ["  could not list origin's branches"]
    live = {ref.removeprefix("refs/heads/"): sha for sha, ref in
            (line.split("\t") for line in out.splitlines() if "\t" in line)}
    still_open = {p.get("headRefName") for p in prs_mod.open_prs(prs)}
    lines = []
    for p in prs:
        name = p.get("headRefName")
        if p.get("state") == "OPEN" or name in still_open or name not in live \
                or name in ("main", "master"):
            continue
        moved = "" if live.pop(name) == p.get("headRefOid") else ", has commits past the PR"
        verb = "merged" if p["state"] == "MERGED" else "closed WITHOUT merging"
        lines.append(f"  origin/{name}: #{p['number']} {verb}{moved}")
    return lines


def report(root, prs, applied, owed, remove, delete, marks, kept, keep=frozenset()):
    done = (lambda past, would: past if applied else would)
    print(f"merged PRs that owe something: {len(owed)}")
    print(f"{done('removed', 'would remove')}: {len(remove)} worktree(s)")
    for w in remove:
        print(f"  {w['path']} [{w['branch'] or 'detached'}]")
    print(f"{done('deleted', 'would delete')}: {len(delete)} local branch(es)")
    for name in delete:
        print(f"  {name}")
    print(f"{done('marked closed', 'would mark closed')} in BACKLOG.md: "
          + (", ".join(f"B{n} ({day})" for n, day in marks) or "none"))
    named = {prs_mod.bnn(d["pr"]) for d in owed if d["book"]}
    if keep:
        print("kept open (--keep-open): " + ", ".join(
            f"B{n}" + ("" if n in named else " (no unbooked PR names it)") for n in sorted(keep)))
    if marks and not applied:
        print("  Read each of those PRs' bodies first. An item the PR only partly did stays open:"
              " re-run with --keep-open B<n>[,B<n>] (B171).")
    print(f"stays, delete only on his yes: {len(kept)}")
    for line in kept:
        print(f"  {line}")
    remote = remote_report(root, prs)
    print(f"remote branches left on origin (never deleted by this tool): {len(remote)}")
    for line in remote:
        print(line)
    unbooked = [d["pr"] for d in owed if d["book"]]
    if unbooked:
        print("\nPROSE HALF, yours to write (from each PR body):")
    for pr in unbooked:
        item = f"B{prs_mod.bnn(pr)}" if prs_mod.bnn(pr) else "no Bnn in the branch name"
        partial = prs_mod.bnn(pr) in keep
        print(f"  #{pr['number']} ({item}) {pr.get('title', '')}\n    {pr.get('url', '')}")
        print(f"    - CHANGELOG.md: an entry dated {pr['mergedAt'][:10]} or later citing "
              f"#{pr['number']} and saying "
              + ("a groomed note and a `## Decisions` line (the item stays open)" if groom(pr)
                 else f"**{item} stays open.** and what is left of it" if partial
                 else f"**{item} closed.**" if prs_mod.bnn(pr) else f"`#{pr['number']} merged`"))
        if partial:
            print(f"    - BACKLOG.md: a dated line on {item} saying what landed and what is left")
        elif prs_mod.bnn(pr) and not groom(pr):
            print(f"    - NEXT.md: drop {item}, renumber, fix any `blocked by` / 'after' naming it")
        print("    - add any decision rows the PR body proposes")
        if (root / "plugins/cairn/tools/build_cursor.py").is_file():
            print("    - if it changed the plugin: bump both plugin.json versions, run build_cursor.py")
    if unbooked or marks:
        print("  then tools/sync_backlog.py, and commit its write-back separately")


def main(argv=None, prs=None, floor=prs_mod.FLOOR):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--dry-run", action="store_true", help="the default")
    ap.add_argument("--keep-open", action="append", metavar="B<n>[,B<n>]",
                    help="items a merged PR only partly did: never marked closed (B171)")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        keep = keep_numbers(a.keep_open)
        root = Path(run(a.root, "rev-parse", "--show-toplevel"))
        if prs is None:                      # live; `prs` is only passed by the test
            host, err = issue_host.detect(root)
            if host is None:
                print(f"branch_sweep: nothing to do - {err}")
                return 0
            prs, err = host.prs()
            if prs is None:
                if not err:
                    print(f"branch_sweep: nothing to do - {host.name} PRs are not supported")
                    return 0
                raise Refused(err)
        owed, remove, delete, kept = plan(root, prs, floor)
        marks = closes(root, owed, keep)
        if a.apply:
            apply(root, remove, delete, marks)
    except Refused as e:
        print(f"branch_sweep: refused - {e}", file=sys.stderr)
        return 1
    print(f"branch_sweep: {root}")
    report(root, prs, a.apply, owed, remove, delete, marks, kept, keep)
    if not a.apply:
        print("dry run: nothing changed. Re-run with --apply.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

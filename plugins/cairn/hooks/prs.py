#!/usr/bin/env python3
"""Open and due PRs, DERIVED from the cached PR list, CHANGELOG.md and local git (D72, D73).

No network and no marker. A MERGED PR is due while CHANGELOG.md hasn't booked it (see
`booked()`; bookkeeping owed) or a removable local branch or worktree still sits at its head
(housekeeping owed). Doing the work is what clears it.

"Removable" is what `tools/branch_sweep.py --apply` would actually delete. A dirty, locked or
current worktree, or a tip that moved past the merged head, is NOT owed: counting it would
block every wrap on something only his yes can delete.

PRs are squash-merged, so a branch is matched on its tip == `headRefOid`, never `--merged`.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import backlog_file  # noqa: E402
from reentry_state import git, state_dir  # noqa: E402

# The day this shipped. Older merges never show up as owed.
FLOOR = "2026-11-29"


def cache(root: Path) -> dict:
    """The issue-host cache (`issues_backlog.py` writes it). {} when there is none."""
    try:
        data = json.loads((state_dir(root) / "issues.json").read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def open_prs(prs: list | None) -> list[dict]:
    return [p for p in prs or [] if p.get("state") == "OPEN"]


def merged_since(prs: list | None, floor: str = FLOOR) -> list[dict]:
    return [p for p in prs or []
            if p.get("state") == "MERGED" and (p.get("mergedAt") or "") >= floor]


def cites(text: str, number: int) -> bool:
    return bool(re.search(r"#%d(?!\d)" % number, text or ""))


def booked(text: str, pr: dict) -> bool:
    """A mention written while the PR was still open must not count (D77). So: an entry dated
    AFTER the merge day citing `#n`, or one ON that day that also says `Bnn closed` (`#n merged`
    when the branch names no item). A PR that was only part of its item is booked the same day
    as `Bnn stays open` or `Bnn narrowed` (B171); `stays open until` is a pre-merge note, not a
    booking. A CHANGELOG with no dated heading falls back to any citation,
    so an unrecognised shape never blocks a wrap for good (as B45/B83)."""
    clean = "\n".join(backlog_file._strip_fences((text or "").splitlines()))
    heads = list(backlog_file._CHANGELOG_DATE_RE.finditer(clean))
    if not heads:
        return cites(clean, pr["number"])
    day = (pr.get("mergedAt") or "")[:10]
    done = (r"(?<![\w-])B%d (?:closed|stays open(?!,? until)|narrowed)" % bnn(pr)) \
        if bnn(pr) else (r"#%d merged" % pr["number"])
    for i, h in enumerate(heads):
        entry = clean[h.start():heads[i + 1].start() if i + 1 < len(heads) else len(clean)]
        if cites(entry, pr["number"]) and (
                h.group(1) > day or (h.group(1) == day and re.search(done, entry))):
            return True
    return False


def worktrees(root: Path) -> list[dict]:
    """Every worktree: {path, head, branch ('' if detached), locked, main, current}."""
    out: list[dict] = []
    for line in (git(root, "worktree", "list", "--porcelain") or "").splitlines():
        key, _, value = line.partition(" ")
        if key == "worktree":
            out.append({"path": Path(value), "head": "", "branch": "", "locked": False,
                        "main": not out})
        elif out and key == "HEAD":
            out[-1]["head"] = value
        elif out and key == "branch":
            out[-1]["branch"] = value.removeprefix("refs/heads/")
        elif out and key == "locked":
            out[-1]["locked"] = True
    here = git(root, "rev-parse", "--show-toplevel")
    for w in out:
        w["current"] = bool(here) and w["path"].resolve() == Path(here).resolve()
    return out


def branches(root: Path) -> dict[str, str]:
    out = git(root, "for-each-ref", "--format=%(objectname) %(refname:short)", "refs/heads")
    return {name: sha for sha, _, name in
            (line.partition(" ") for line in (out or "").splitlines()) if name}


def why_kept(w: dict) -> str:
    """Why a worktree must not be removed whatever its tip is. "" when nothing stops it."""
    if w["main"]:
        return "the main checkout"
    if w["current"]:
        return "this session is in it"
    if w["locked"]:
        return "locked"
    status = git(w["path"], "status", "--porcelain")
    if status is None:
        return "its status cannot be read"
    return "uncommitted or untracked files" if status else ""


def due(root: Path, prs: list | None, floor: str = FLOOR) -> list[dict]:
    """[{pr, book, worktrees, branches}] for each merged PR that still owes something."""
    merged = merged_since(prs, floor)
    if not merged:
        return []
    try:
        changelog = (Path(root) / "CHANGELOG.md").read_text(encoding="utf-8", errors="replace")
    except OSError:
        changelog = None            # no CHANGELOG, no bookkeeping to owe (as B45)
    trees, tips = worktrees(root), branches(root)
    out = []
    for pr in merged:
        head = pr.get("headRefOid") or ""
        wts = [w for w in trees if head and w["head"] == head and not why_kept(w)]
        held = {w["branch"] for w in trees if w not in wts}
        brs = [n for n, sha in tips.items()
               if head and sha == head and n not in held and n not in ("main", "master")]
        book = changelog is not None and not booked(changelog, pr)
        if book or wts or brs:
            out.append({"pr": pr, "book": book, "worktrees": wts, "branches": brs})
    return out


def bnn(pr: dict) -> int | None:
    m = re.search(r"(?:^|[/-])[Bb](\d+)(?=$|[/-])", pr.get("headRefName") or "")
    return int(m.group(1)) if m else None


def orientation_lines(root: Path, floor: str = FLOOR) -> list[str]:
    """The `0.` lines above the queue, from the cache alone. [] when nothing is owed."""
    prs = cache(root).get("prs")
    out = []
    waiting = open_prs(prs)
    if waiting:
        named = []
        for p in waiting[:5]:
            item = f"B{bnn(p)} " if bnn(p) else ""
            title = re.sub(r"^B\d+:\s*", "", p.get("title") or "")[:60]
            named.append(f"#{p['number']} {item}{title} ({p.get('url', '')})"
                         + (" CONFLICTING" if p.get("mergeable") == "CONFLICTING" else ""))
        if len(waiting) > 5:
            named.append(f"… {len(waiting) - 5} more")
        noun = "PR" if len(waiting) == 1 else "PRs"
        out.append(f"0. Review {len(waiting)} open {noun} — " + "; ".join(named))
    owed = due(root, prs, floor)
    if owed:
        parts = []
        unbooked = [f"#{d['pr']['number']}" for d in owed if d["book"]]
        if unbooked:
            parts.append(f"{len(unbooked)} merged, not in CHANGELOG ({', '.join(unbooked)})")
        left = sum(len(d["worktrees"]) + len(d["branches"]) for d in owed)
        if left:
            parts.append(f"{left} branches-worktrees to clean")
        out.append("0. Bookkeeping due: " + " / ".join(parts))
    return out

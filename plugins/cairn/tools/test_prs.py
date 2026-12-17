"""prs.py and branch_sweep.py on a throwaway repo: open, due, the floor, what survives --apply.

    python plugins/cairn/tools/test_prs.py
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PLUGIN = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent).resolve()
sys.path[:0] = [str(PLUGIN / "hooks"), str(PLUGIN / "tools")]
NW = {"creationflags": 0x08000000} if os.name == "nt" else {}
os.environ["CLAUDE_CONFIG_DIR"] = tempfile.mkdtemp(prefix="cairn-cfg-")

import backlog_file  # noqa: E402
import branch_sweep  # noqa: E402
import issues_backlog  # noqa: E402
import prs  # noqa: E402

fails = []


def check(label, got, want=True):
    ok = got == want
    print(("  ok   " if ok else "  FAIL ") + label + ("" if ok else f"   got={got!r} want={want!r}"))
    if not ok:
        fails.append(label)


def git(cwd, *args):
    return subprocess.run(("git", *args), cwd=cwd, capture_output=True, text=True, check=True,
                          timeout=30, **NW).stdout.strip()


top = Path(tempfile.mkdtemp(prefix="cairn-sweep-")).resolve()
root, afk = top / "repo", top / ".afk-worktrees"
root.mkdir()
afk.mkdir()
git(root, "init", "-q", "-b", "main")
git(root, "config", "user.email", "t@example.com")
git(root, "config", "user.name", "T")
(root / "CHANGELOG.md").write_text("# CHANGELOG\n\n## 2026-12-01\n\n#9 merged\n", encoding="utf-8")
(root / "BACKLOG.md").write_text(
    "# BACKLOG\n\n## B1. One\nadded `2026-11-01` · queued\n\n## B2. Two\nadded `2026-11-01`\n",
    encoding="utf-8")
git(root, "add", "-A")
git(root, "commit", "-qm", "old")
old = git(root, "rev-parse", "HEAD")
git(root, "commit", "-qm", "main", "--allow-empty")
git(root, "update-ref", "refs/remotes/origin/main", "HEAD")


def work(name):
    """A branch with one commit of its own, not on main."""
    git(root, "checkout", "-q", "-b", name)
    git(root, "commit", "-qm", name, "--allow-empty")
    sha = git(root, "rev-parse", "HEAD")
    git(root, "checkout", "-q", "main")
    return sha


merged = work("afk/x-B1-thing")
dirty = work("afk/x-B2-dirty")
unlanded = work("wip/unlanded")
git(root, "branch", "stale", old)                  # an ancestor of origin/main
git(root, "branch", "just-started", "main")        # sits exactly at origin/main
wt, wt_dirty = afk / "repo-one", afk / "repo-two"
git(root, "worktree", "add", "-q", str(wt), "afk/x-B1-thing")
git(root, "worktree", "add", "-q", str(wt_dirty), "afk/x-B2-dirty")
(wt_dirty / "scratch.txt").write_text("x", encoding="utf-8")
(afk / "repo-B1-dossier.md").write_text("dossier", encoding="utf-8")


def pr(number, branch, sha, state="MERGED", at="2026-12-01T10:00:00Z"):
    return {"number": number, "title": f"t{number}", "headRefName": branch, "headRefOid": sha,
            "state": state, "mergedAt": at if state == "MERGED" else None, "url": f"u/{number}"}


LIST = [pr(10, "afk/x-B1-thing", merged), pr(11, "afk/x-B2-dirty", dirty),
        pr(12, "open-one", "0" * 40, "OPEN"), pr(9, "booked", "1" * 40),
        pr(5, "ancient", "3" * 40, at="2026-01-01T00:00:00Z")]
FLOOR = "2026-11-29"

print("\n1. open and due")
check("only the OPEN one is open", [p["number"] for p in prs.open_prs(LIST)], [12])
owed = {d["pr"]["number"]: d for d in prs.due(root, LIST, FLOOR)}
check("unbooked merges are due, a cited one and a pre-floor one are not", sorted(owed), [10, 11])
check("#9 in CHANGELOG does not cite #90", prs.cites("#90", 9), False)
check("the clean worktree at the head is owed", [w["path"] for w in owed[10]["worktrees"]], [wt])
check("its branch is owed", owed[10]["branches"], ["afk/x-B1-thing"])
check("a dirty worktree and its branch are not owed",
      (owed[11]["worktrees"], owed[11]["branches"]), ([], []))


def books(day, body, branch="afk/x-B5-y"):
    return prs.booked(f"## {day} t\n\n{body}\n", pr(20, branch, "4" * 40))


check("a mention before the merge day does not book it", books("2026-11-30", "#20 B5 closed"), False)
check("same day, `can be merged` does not book it", books("2026-12-01", "#20 can be merged"), False)
check("same day with `Bnn closed` does", books("2026-12-01", "#20 **B5 closed.**"))
check("same day, no item, `#n merged` does", books("2026-12-01", "#20 merged", "chore"))
check("a later-dated citation does", books("2026-12-02", "see #20"))
check("no dated heading falls back to a citation",
      prs.booked("# C\n#20\n", pr(20, "chore", "4" * 40)))
moved = [pr(13, "wip/unlanded", "2" * 40)]
check("a branch whose tip differs from the head is not owed",
      prs.due(root, moved, FLOOR)[0]["branches"], [])
(prs.state_dir(root) / "issues.json").write_text(__import__("json").dumps({"prs": LIST}))
lines = prs.orientation_lines(root, FLOOR)
check("two `0.` lines", [ln[:3] for ln in lines], ["0. ", "0. "])
check("they name the open PR and the unbooked ones",
      "#12" in lines[0] and "#10" in lines[1] and "2 branches-worktrees" in lines[1])

print("\n2. a failed PR list keeps the cache's other half, and --ingest keeps the PRs")
issues_backlog.ingest(root, "o/r", "o", "[]", "github")
check("ingest keeps the cached PRs", len(prs.cache(root)["prs"]), len(LIST))

print("\n3. dry run changes nothing")
before = (prs.branches(root), len(prs.worktrees(root)), (root / "BACKLOG.md").read_bytes())
check("exit 0", branch_sweep.main(["--root", str(root)], prs=LIST, floor=FLOOR), 0)
check("nothing moved",
      (prs.branches(root), len(prs.worktrees(root)), (root / "BACKLOG.md").read_bytes()), before)

print("\n4. --apply")
check("exit 0", branch_sweep.main(["--root", str(root), "--apply"], prs=LIST, floor=FLOOR), 0)
left = sorted(prs.branches(root))
check("landed branches go; unlanded, dirty, just-started and main stay",
      left, ["afk/x-B2-dirty", "just-started", "main", "wip/unlanded"])
check("clean worktree removed", wt.exists(), False)
check("dirty worktree survives with its file", (wt_dirty / "scratch.txt").is_file())
check("dossier archived", (afk / "archive" / "repo-B1-dossier.md").is_file())
items = {i["n"]: i for i in backlog_file.parse(root)}
check("B1 closed on the merge date, no longer queued",
      (items[1]["closed"], items[1]["queued"]), ("2026-12-01", False))
check("B2 closed too: its PR merged, dirt or not", items[2]["closed"], "2026-12-01")
(root / "CHANGELOG.md").write_text("# C\n\n## 2026-12-02\n\n#9 #10 #11\n", encoding="utf-8")
check("booked and cleaned: nothing is due", prs.due(root, LIST, FLOOR), [])

print("\n5. closes(): groom PRs close nothing, the newest merge date wins")
cl = top / "closes"
cl.mkdir()
(cl / "BACKLOG.md").write_text(
    "# BACKLOG\n\n## B20. Twenty\nadded `2026-11-01`\n\n## B42. Forty-two\nadded `2026-11-01`\n",
    encoding="utf-8")
owe = lambda n, br, at: {"book": True, "pr": pr(n, br, "5" * 40, at=at)}
got = branch_sweep.closes(cl, [
    owe(243, "afk/2026-12-13-01-B20-x", "2026-12-13T10:00:00Z"),      # newest first, as gh lists
    owe(244, "afk/2026-12-13-01-groom-B42-x", "2026-12-13T10:00:00Z"),
    owe(234, "afk/2026-12-10-01-B20-x", "2026-12-10T10:00:00Z")])
check("groom B42 not closed; B20 gets the newer date", got, [(20, "2026-12-13")])
check("groom() matches the branch name only",
      (branch_sweep.groom(pr(1, "afk/d-01-groom-B4-x", "")), branch_sweep.groom(pr(1, "afk/d-B4-x", ""))),
      (True, False))
# Grok on #247: this PR's own branch has "groom" in its slug and must still close B171
check("a fix whose slug says groom is not a groom PR",
      branch_sweep.groom(pr(247, "afk/2026-12-16-01-B171-groom-sweep", "")), False)

print("\n%s" % ("ALL PASS" if not fails else "FAILED: %s" % fails))
sys.exit(1 if fails else 0)

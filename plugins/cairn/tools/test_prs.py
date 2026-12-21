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
# B171: a PR that was only part of its item is booked on the merge day as "stays open"
check("same day, `Bnn stays open` books a partial PR",
      books("2026-12-01", "- **B5 stays open.** #20 (`b2a0e00`), test only"))
check("same day, `Bnn stays open, narrowed` does", books("2026-12-01", "#20 B5 stays open, narrowed"))
check("same day, `Bnn narrowed` does", books("2026-12-01", "#20 B5 narrowed (D57)"))
check("same day, `stays open until the merge` is a pre-merge note, not a booking",
      books("2026-12-01", "#20 in the PR body. B5 stays open until the merge"), False)
check("same day, `stays open, until the merge` is a pre-merge note too",
      books("2026-12-01", "#20 in the PR body. B5 stays open, until the merge"), False)
check("another item staying open does not book this one",
      books("2026-12-01", "#20 B51 stays open"), False)
check("same day, `B5 stays open` without citing #20 does not book it",
      books("2026-12-01", "B5 stays open"), False)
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

print("\n6. --keep-open: a PR that was only part of its item closes nothing (B171)")
got = branch_sweep.closes(cl, [
    owe(243, "afk/2026-12-13-01-B20-x", "2026-12-13T10:00:00Z"),
    owe(248, "afk/2026-12-14-01-B42-x", "2026-12-14T10:00:00Z")], keep={42})
check("kept B42 not closed; B20 still is", got, [(20, "2026-12-13")])
check("ids parse with or without B, comma-separated and repeated",
      branch_sweep.keep_numbers(["B172,35", " b9 ", "B35"]), {172, 35, 9})
for bad in (["B17x"], ["#172"], ["B"]):
    try:
        branch_sweep.keep_numbers(bad)
        check(f"--keep-open {bad} is refused", False)
    except branch_sweep.Refused:
        check(f"--keep-open {bad} is refused", True)
check("no --keep-open keeps nothing", branch_sweep.keep_numbers(None), set())

kp = top / "keep"
kp.mkdir()
git(kp, "init", "-q", "-b", "main")
git(kp, "config", "user.email", "t@example.com")
git(kp, "config", "user.name", "T")
(kp / "CHANGELOG.md").write_text("# C\n\n## 2026-12-01\n\nnothing yet\n", encoding="utf-8")
(kp / "BACKLOG.md").write_text(
    "# BACKLOG\n\n## B7. Seven\nadded `2026-11-01`\n\n## B8. Eight\nadded `2026-11-01`\n",
    encoding="utf-8")
git(kp, "add", "-A")
git(kp, "commit", "-qm", "base")
git(kp, "update-ref", "refs/remotes/origin/main", "HEAD")
KP = [pr(30, "afk/x-B7-part", "6" * 40, at="2026-12-14T10:00:00Z"),
      pr(31, "afk/x-B8-whole", "7" * 40, at="2026-12-14T10:00:00Z")]
import contextlib  # noqa: E402
import io  # noqa: E402
out = io.StringIO()
with contextlib.redirect_stdout(out):
    rc = branch_sweep.main(["--root", str(kp), "--keep-open", "B7,B99"], prs=KP, floor=FLOOR)
text = out.getvalue()
check("dry run with --keep-open exits 0", rc, 0)
check("it would close only B8", "would mark closed in BACKLOG.md: B8 (2026-12-14)" in text)
check("it says B7 is kept and B99 names no unbooked PR",
      "kept open (--keep-open): B7, B99 (no unbooked PR names it)" in text)
check("the prose half says B7 stays open, not closed",
      "**B7 stays open.**" in text and "**B7 closed.**" not in text)
check("and does not tell it to drop B7 from NEXT.md", "drop B7" not in text)
check("B8's prose half is unchanged", "**B8 closed.**" in text and "drop B8" in text)
out = io.StringIO()
with contextlib.redirect_stdout(out):
    branch_sweep.main(["--root", str(kp)], prs=KP, floor=FLOOR)
check("without --keep-open the dry run points at it",
      "re-run with --keep-open" in out.getvalue())
with contextlib.redirect_stdout(io.StringIO()):
    rc = branch_sweep.main(["--root", str(kp), "--apply", "--keep-open", "B7"], prs=KP, floor=FLOOR)
items = {i["n"]: i for i in backlog_file.parse(kp)}
check("--apply --keep-open B7: exit 0", rc, 0)
check("B7 stays open, B8 is closed", (items[7]["closed"], items[8]["closed"]), (None, "2026-12-14"))
before = (kp / "BACKLOG.md").read_bytes()  # B7 still open: an apply that ran would close it
err = io.StringIO()
with contextlib.redirect_stderr(err):
    rc = branch_sweep.main(["--root", str(kp), "--apply", "--keep-open", "7x"], prs=KP, floor=FLOOR)
check("a bad --keep-open refuses before touching anything",
      (rc, "refused" in err.getvalue(), (kp / "BACKLOG.md").read_bytes() == before), (1, True, True))
(kp / "CHANGELOG.md").write_text(
    "# C\n\n## 2026-12-14\n\n- **B7 stays open.** #30, part one\n- **B8 closed.** #31\n",
    encoding="utf-8")
check("booked as `stays open` / `closed`: nothing is due", prs.due(kp, KP, FLOOR), [])

print("\n%s" % ("ALL PASS" if not fails else "FAILED: %s" % fails))
sys.exit(1 if fails else 0)

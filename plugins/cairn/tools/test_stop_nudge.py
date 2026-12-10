"""B43: the Stop hook says "good point to stop" once, when unwrapped work is committed AND pushed.

    python plugins/cairn/tools/test_stop_nudge.py

Throwaway repo with a bare-local origin; `CLAUDE_CONFIG_DIR` points at a temp dir.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HOOKS = Path(sys.argv[1] if len(sys.argv) > 1
             else Path(__file__).resolve().parent.parent / "hooks").resolve()
sys.path.insert(0, str(HOOKS))
NW = {"creationflags": 0x08000000} if os.name == "nt" else {}
os.environ["CLAUDE_CONFIG_DIR"] = str(Path(tempfile.mkdtemp(prefix="cairn-cfg-")))

import dirty_tree_warning as dtw                             # noqa: E402

fails = []


def check(label, got, want=True):
    ok = got == want
    print(("  ok   " if ok else "  FAIL ") + label + ("" if ok else f"   got={got!r} want={want!r}"))
    if not ok:
        fails.append(label)


def run(root, *args):
    subprocess.run(args, cwd=root, capture_output=True, text=True, timeout=30,
                   stdin=subprocess.DEVNULL, **NW)


def commit(root, name):
    (root / name).write_text("x\n", encoding="utf-8")
    run(root, "git", "add", "-A")
    run(root, "git", "commit", "-qm", f"edit {name}")


base = Path(tempfile.mkdtemp(prefix="cairn-b43-"))
origin, root = base / "origin.git", base / "here"
run(base, "git", "init", "-q", "--bare", str(origin))
root.mkdir()
run(root, "git", "init", "-q", "-b", "main")
run(root, "git", "config", "user.email", "t@example.com")
run(root, "git", "config", "user.name", "t")
(root / ".gitignore").write_text(".claude/\n", encoding="utf-8")
commit(root, "seed.txt")
run(root, "git", "remote", "add", "origin", str(origin))
run(root, "git", "push", "-q", "-u", "origin", "main")
(root / ".claude").mkdir()
sha = subprocess.run(("git", "rev-parse", "HEAD"), cwd=root, capture_output=True, text=True,
                     stdin=subprocess.DEVNULL, **NW).stdout.strip()
(root / ".claude" / ".last_wrap").write_text(sha + "\n", encoding="utf-8")

event = {"session_id": "b43-test"}
stop = lambda: dtw._handle_stop(root, event) or ""            # noqa: E731

print("\nB43: good-point-to-stop nudge")
check("wrapped and pushed, nothing new -> silent", stop(), "")
commit(root, "a.txt")
msg = stop()
check("a new unpushed commit -> the existing commits-since-wrap warning", "since the last wrap" in msg)
check("  and not the stop nudge yet", "Good point to stop" in msg, False)
run(root, "git", "push", "-q")
msg = stop()
check("pushed -> good point to stop", "Good point to stop" in msg)
check("  naming the wrap command", "/cairn:wrap" in msg)
check("next turn, same state -> silent (no wallpaper)", stop(), "")
check("and the turn after -> still silent", stop(), "")
(root / "dirty.txt").write_text("y\n", encoding="utf-8")
check("a dirty tree is not a stopping point", "Good point to stop" in stop(), False)
(root / "dirty.txt").unlink()
commit(root, "b.txt")
stop()
run(root, "git", "push", "-q")
check("new work pushed -> re-armed, says it once more", "Good point to stop" in stop())
check("  then silent again", stop(), "")
(root / ".claude" / ".last_wrap").write_text(
    subprocess.run(("git", "rev-parse", "HEAD"), cwd=root, capture_output=True, text=True,
                   stdin=subprocess.DEVNULL, **NW).stdout.strip() + "\n", encoding="utf-8")
check("after a wrap -> silent", stop(), "")
run(root, "git", "branch", "-q", "--unset-upstream")
commit(root, "c.txt")
stop()
check("no upstream -> never claims it landed", "Good point to stop" in stop(), False)

print("\nFAILED: %d" % len(fails) if fails else "\nall passed")
sys.exit(1 if fails else 0)

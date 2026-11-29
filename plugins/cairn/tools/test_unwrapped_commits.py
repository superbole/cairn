"""Coverage for the false "did not finish cleanly" package (v1.75.0: B122, B140, B6).

    python plugins/cairn/tools/test_unwrapped_commits.py

1. B122: `reentry_state.unwrapped_commits()` counts only commits THIS checkout made. A
   commit pulled from another machine is not this machine's unfinished session.
2. B140: a `NOT DUE` receipt is a clean finish in `wrap_receipt.orientation_line()`.
3. B6: an `UNKNOWN` receipt, or a pull-only HEAD move, is not an alarm, and the orientation
   prints it without the "DID NOT FINISH CLEANLY" box.

Throwaway repos under `tempfile.mkdtemp()` with a bare-local origin; `CLAUDE_CONFIG_DIR`
and the session id point at fixtures, never the real `~/.claude/`.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HOOKS = Path(sys.argv[1] if len(sys.argv) > 1
             else Path(__file__).resolve().parent.parent / "hooks").resolve()
sys.path.insert(0, str(HOOKS))
NW = {"creationflags": 0x08000000} if os.name == "nt" else {}

os.environ["CLAUDE_CONFIG_DIR"] = str(Path(tempfile.mkdtemp(prefix="cairn-cfg-")))
os.environ["CLAUDE_CODE_SESSION_ID"] = "test-session-unwrapped"

import reentry_state as rs                                   # noqa: E402
import wrap_receipt                                          # noqa: E402

fails = []


def check(label, got, want=True):
    ok = got == want
    print(("  ok   " if ok else "  FAIL ") + label + ("" if ok else f"   got={got!r} want={want!r}"))
    if not ok:
        fails.append(label)


def run(root, *args):
    subprocess.run(args, cwd=root, capture_output=True, text=True, timeout=30, **NW)


def head_of(root):
    return subprocess.run(("git", "rev-parse", "HEAD"), cwd=root, capture_output=True,
                          text=True, timeout=30, **NW).stdout.strip()


def commit(root, name, text="x\n", message=None):
    (root / name).write_text(text, encoding="utf-8")
    run(root, "git", "add", "-A")
    run(root, "git", "commit", "-qm", message or f"edit {name}")


def ident(root, who):
    run(root, "git", "config", "user.email", f"{who}@example.com")
    run(root, "git", "config", "user.name", who)


def setup(name):
    """(this machine's checkout, the other machine's checkout). Marker at the shared start."""
    base = Path(tempfile.mkdtemp(prefix=f"cairn-{name}-"))
    origin = base / "origin.git"
    run(base, "git", "init", "-q", "--bare", str(origin))
    seed = base / "seed"
    seed.mkdir()
    run(seed, "git", "init", "-q")
    ident(seed, "seed")
    (seed / "NEXT.md").write_text("# NEXT\n\n## Queue\n", encoding="utf-8")
    (seed / "CHANGELOG.md").write_text("# CHANGELOG\n", encoding="utf-8")
    (seed / ".gitignore").write_text(".claude/\n", encoding="utf-8")
    run(seed, "git", "add", "-A")
    run(seed, "git", "commit", "-qm", "init")
    run(seed, "git", "push", "-q", str(origin), "HEAD:refs/heads/main")
    here, other = base / "here", base / "other"
    for where, who in ((here, "here"), (other, "other")):
        run(base, "git", "clone", "-q", "-b", "main", str(origin), str(where))
        ident(where, who)
        (where / ".claude").mkdir()
    (here / ".claude" / ".last_wrap").write_text(head_of(here) + "\n", encoding="utf-8")
    return here, other


def other_publishes(other, name):
    run(other, "git", "pull", "-q", "--ff-only")
    commit(other, name)
    run(other, "git", "push", "-q", "origin", "HEAD")


print("\n1. B122: commits pulled from the other machine are not unwrapped here")
here, other = setup("b122")
check("nothing since the marker -> 0", rs.unwrapped_commits(here), 0)
other_publishes(other, "theirs1.txt")
run(here, "git", "pull", "-q", "--ff-only")
check("a fast-forward pull of their commit -> still 0", rs.unwrapped_commits(here), 0)
commit(here, "mine.txt")
check("my own commit -> 1", rs.unwrapped_commits(here), 1)
other_publishes(other, "theirs2.txt")
run(here, "git", "pull", "-q", "--no-rebase", "--no-edit")
check("a merge pull: their commit and the merge are not counted, mine still is",
      rs.unwrapped_commits(here), 1)
raw = int(subprocess.run(("git", "rev-list", "--count",
                          (here / ".claude" / ".last_wrap").read_text().split()[0] + "..HEAD"),
                         cwd=here, capture_output=True, text=True, **NW).stdout.strip())
check("(the raw count really is larger)", raw > 1)

saved = rs.REFLOG_SCAN
rs.REFLOG_SCAN = 1
check("marker older than the scanned reflog -> the raw count", rs.unwrapped_commits(here), raw)
rs.REFLOG_SCAN = saved

run(here, "git", "config", "core.logallrefupdates", "false")
shutil.rmtree(here / ".git" / "logs", ignore_errors=True)
check("no reflog at all -> the raw count", rs.unwrapped_commits(here), raw)

here2, _ = setup("b122-amend")
commit(here2, "a.txt")
run(here2, "git", "commit", "-q", "--amend", "-m", "amended")
check("an amended commit is still mine -> 1", rs.unwrapped_commits(here2), 1)


print("\n2. B140: a NOT DUE receipt is a clean finish")
here, other = setup("b140")
wrap_receipt.stamp_baseline(here)
body = wrap_receipt.record(here)
check("(fixture) the idle session records NOT DUE", body["verdict"], "NOT DUE")
check("NOT DUE at the current HEAD -> silent", wrap_receipt.orientation_line(here), None)
other_publishes(other, "theirs.txt")
run(here, "git", "pull", "-q", "--ff-only")
got = wrap_receipt.orientation_line(here, with_level=True) or ("", True)
check("NOT DUE then a pull -> names the pull", "pull" in got[0])
check("  and calls it NOT DUE, not SET", "NOT DUE" in got[0] and " SET " not in got[0])
check("  and it is not an alarm", got[1], False)
check("the default call still returns a plain string",
      isinstance(wrap_receipt.orientation_line(here), str))


print("\n3. B6: UNKNOWN is not an alarm, OPEN is")
here_u, _ = setup("b6-unknown")
body = wrap_receipt.record(here_u)                      # no baseline stamped for this id
check("(fixture) no baseline records UNKNOWN", body["verdict"], "UNKNOWN")
got = wrap_receipt.orientation_line(here_u, with_level=True)
check("UNKNOWN -> a line, not an alarm", (bool(got and got[0]), got and got[1]), (True, False))

here_o, _ = setup("b6-open")
wrap_receipt.stamp_baseline(here_o)
commit(here_o, "work.txt")
body = wrap_receipt.record(here_o)
check("(fixture) unwrapped work records OPEN", body["verdict"], "OPEN")
got = wrap_receipt.orientation_line(here_o, with_level=True)
check("OPEN -> an alarm", bool(got and got[1]), True)


print("\n4. B6: the orientation keeps UNKNOWN out of the alarm box")


def orient(root):
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(root), "PYTHONIOENCODING": "utf-8",
           "CLAUDE_CODE_SESSION_ID": "test-session-orient"}
    p = subprocess.run((sys.executable, str(HOOKS / "session_orientation.py")),
                       input=json.dumps({"source": "startup", "session_id": "test-session-orient"}),
                       cwd=root, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=env, timeout=120, **NW)
    return p.stdout + p.stderr


out = orient(here_u)
check("UNKNOWN only: the receipt line is printed", "UNKNOWN" in out)
check("UNKNOWN only: no DID NOT FINISH CLEANLY box", "DID NOT FINISH CLEANLY" in out, False)
out = orient(here_o)
check("OPEN: the box appears", "DID NOT FINISH CLEANLY" in out)

print()
if fails:
    print(f"{len(fails)} FAILED")
    sys.exit(1)
print("all passed")

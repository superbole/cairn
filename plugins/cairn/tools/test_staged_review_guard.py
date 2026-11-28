"""`staged_review_guard.py` credits `git -C <repo> diff --cached` to THAT repo (B98).

    python plugins/cairn/tools/test_staged_review_guard.py

The guard records "the staged diff was read" per repo and refuses a commit until it has been.
`git -C ~/Projects/x diff --cached` failed its `isdir` test on the raw `~`, so the read was
credited to the SESSION's repo and the commit in `x` stayed blocked. Only `cd x && git diff
--cached` cleared it. Every case here runs the real hook in a subprocess against real git repos,
with `CLAUDE_CONFIG_DIR` and the home directory both pointed into a temp dir.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1
            else Path(__file__).resolve().parent.parent).resolve()
GUARD = ROOT / "hooks" / "staged_review_guard.py"
NW = {"creationflags": 0x08000000} if os.name == "nt" else {}

BASE = Path(tempfile.mkdtemp(prefix="staged-guard-"))
ENV = {**os.environ, "CLAUDE_CONFIG_DIR": str(BASE / "cfg"), "HOME": str(BASE),
       "USERPROFILE": str(BASE), "PYTHONIOENCODING": "utf-8"}
ENV.pop("CURSOR_VERSION", None)
ENV.pop("CURSOR_PROJECT_DIR", None)
fails = []


def check(label, got, want):
    ok = got == want
    if not ok:
        fails.append(label)
    print(f"   {'ok  ' if ok else 'FAIL'} {label}" + ("" if ok else f"  got={got!r} want={want!r}"))


def git(repo, *args):
    subprocess.run(("git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args),
                   cwd=repo, capture_output=True, check=True, **NW)


def repo(name):
    d = BASE / name
    d.mkdir()
    git(d, "init", "-q")
    return d


def guard(command, cwd):
    payload = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}
    return subprocess.run((sys.executable, str(GUARD)), input=json.dumps(payload), env=ENV,
                          cwd=str(cwd), capture_output=True, text=True, **NW).returncode


session, other = repo("session"), repo("other")


def stage(name):
    (other / name).write_text("x\n", encoding="utf-8")
    git(other, "add", name)
    return guard(f"git -C {other} add {name}", session)


print("1. control: a commit in another repo with nothing read is refused")
stage("a.txt")
check("refused (exit 2)", guard("git -C ~/other commit -m a", session), 2)

print("\n2. `git -C ~/other diff --cached` from the session's shell clears it")
check("the read is allowed", guard("git -C ~/other diff --cached", session), 0)
check("the commit in other is now allowed", guard("git -C ~/other commit -m a", session), 0)

print("\n3. a relative `-C` is joined onto where the shell stands, not the hook's own cwd")
git(other, "commit", "-qm", "a")
stage("b.txt")
check("refused before the read", guard("git -C ../other commit -m b", session), 2)
check("the read is allowed", guard("git -C ../other diff --cached", session), 0)
check("the commit is allowed", guard("git -C ../other commit -m b", session), 0)

print("\n4. the read is credited to `other`, not to the session's repo")
(session / "s.txt").write_text("s\n", encoding="utf-8")
git(session, "add", "s.txt")
guard("git add s.txt", session)
guard("git -C ~/other diff --cached", session)
check("a session commit is still refused", guard("git commit -m s", session), 2)

print("\n%s" % ("ALL PASS" if not fails else "FAILED: %s" % fails))
sys.exit(1 if fails else 0)

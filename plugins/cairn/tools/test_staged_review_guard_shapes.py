"""Every shape `staged_review_guard.py` refuses, and the ones it must let through (B137).

    python plugins/cairn/tools/test_staged_review_guard_shapes.py [<plugin root>]

Written when B137 moved the guard's cheap exits in front of its imports and its `git rev-parse`
spawn. A guard made faster by answering early is the easy way to make it quietly weaker, so this
pins the refusals: run it against the old hook and the new one and the results must match.
Drives the hook as a subprocess with real PreToolUse payloads, in a throwaway git repo and a
throwaway CLAUDE_CONFIG_DIR, both deleted on exit.
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1
            else Path(__file__).resolve().parent.parent).resolve()
HOOK = ROOT / "hooks" / "staged_review_guard.py"
NW = {"creationflags": 0x08000000} if os.name == "nt" else {}
fails = []


def check(name, got, want):
    ok = got == want
    print(("  ok   " if ok else "  FAIL ") + name + ("" if ok else f"   got={got!r} want={want!r}"))
    if not ok:
        fails.append(name)


with tempfile.TemporaryDirectory(prefix="staged-guard-", ignore_cleanup_errors=True) as tmp:
    base = Path(tmp)
    repo = base / "repo"
    repo.mkdir()
    env = {k: v for k, v in os.environ.items()
           if k not in ("CLAUDE_PROJECT_DIR", "CLAUDE_CODE_SESSION_ID", "CLAUDE_SESSION_ID")}
    env["CLAUDE_CONFIG_DIR"] = str(base / "cfg")

    def git(*args):
        subprocess.run(("git", "-c", "user.name=t", "-c", "user.email=t@t", *args), cwd=repo,
                       capture_output=True, env=env, **NW)

    def guard(command, cwd=repo, tool="Bash"):
        payload = {"hook_event_name": "PreToolUse", "tool_name": tool,
                   "tool_input": {"command": command}, "cwd": str(cwd)}
        return subprocess.run((sys.executable, str(HOOK)), input=json.dumps(payload), cwd=cwd,
                              capture_output=True, text=True, env=env, **NW).returncode

    git("init", "-q")
    (repo / "a.txt").write_text("a\n")

    print("\n1. no state needed")
    check("a command with no git in it is allowed", guard("ls -la"), 0)
    check("git add && git commit in ONE call is refused", guard("git add a.txt && git commit -m x"), 2)
    check("...also when it reaches the repo by cd", guard(f'cd "{repo}" && git add -A; git commit -m x',
                                                          cwd=base), 2)
    check("git named only inside a string is not a command", guard('echo "git add x && git commit"'), 0)

    print("\n2. a commit needs a read of the staged diff after staging")
    git("add", "a.txt")
    check("git add is allowed (and stamps staged_at)", guard("git add a.txt"), 0)
    check("commit with nothing read is refused", guard("git commit -m x"), 2)
    check("git status is allowed", guard("git status"), 0)
    check("...and is not a read: commit still refused", guard("git commit -m x"), 2)
    check("git diff --cached --stat is allowed", guard("git diff --cached --stat"), 0)
    check("...and is not a read: commit still refused", guard("git commit -m x"), 2)
    check("git -C <repo> commit from outside is refused", guard(f'git -C "{repo}" commit -m x',
                                                                cwd=base), 2)
    check("cd <repo> && git commit from outside is refused", guard(f'cd "{repo}" && git commit -m x',
                                                                   cwd=base), 2)
    check("git diff --cached is allowed", guard("git diff --cached"), 0)
    check("...and counts: commit allowed", guard("git commit -m x"), 0)
    check("the read is spent: the next commit is refused again", guard("git commit -m x"), 2)
    check("re-staging after a read needs a new read", (guard("git diff --cached"),
                                                       guard("git add a.txt"),
                                                       guard("git commit -m x")), (0, 0, 2))

    print("2b. PowerShell tool (B158)")
    ps = lambda c, **k: guard(c, tool="PowerShell", **k)
    check("PS: add; commit in ONE call is refused", ps("git add a.txt; git commit -m x"), 2)
    check("PS: add -and commit is refused", ps("git add a.txt -and git commit -m x"), 2)
    check("PS: & git add; & git commit is refused", ps("& git add a.txt; & git commit -m x"), 2)
    check("PS: add on one line, commit on the next is refused", ps("git add a.txt\ngit commit -m x"), 2)
    check("PS: commit with an unread staged diff is refused", (ps("git add a.txt"), ps("git commit -m x")), (0, 2))
    check("PS: diff --cached then commit is allowed", (ps("git diff --cached"), ps("git commit -m x")), (0, 0))
    check("PS: git named only inside a string is allowed", ps('Write-Output "run git commit later"'), 0)

    print("2c. shapes B158 still missed (B170); a.txt is staged and unread throughout")
    check("PS: git.exe commit is refused", ps("git.exe commit -m x"), 2)
    check("PS: GIT.EXE commit (any case) is refused", ps("GIT.EXE commit -m x"), 2)
    check('PS: & "git" commit is refused', ps('& "git" commit -m x'), 2)
    check("PS: & 'C:\\...\\git.exe' commit is refused",
          ps("& 'C:\\Program Files\\Git\\cmd\\git.exe' commit -m x"), 2)
    check("PS: if ($?) { git commit } is refused", ps("if ($?) { git commit -m x }"), 2)
    check("PS: git add; if ($?) { git commit } in ONE call is refused",
          ps("git add a.txt; if ($?) { git commit -m x }"), 2)
    check("PS: (git add x); git commit in ONE call is refused", ps("(git add a.txt); git commit -m x"), 2)
    check("PS: (git add x) counts as staging: an earlier read no longer covers the commit",
          (ps("git diff --cached"), ps("(git add a.txt)"), ps("git commit -m x")), (0, 0, 2))
    for verb in ("Set-Location", "sl", "pushd", "Push-Location", "Set-Location -Path",
                 "Push-Location -LiteralPath"):
        check(f"PS: {verb} <repo>; git commit from outside is refused",
              ps(f'{verb} "{repo}"; git commit -m x', cwd=base), 2)
    # The no-false-positive twins: the same words as text, not as commands. A commit match
    # here would be refused (exit 2), because the staged diff is still unread.
    check("PS: the if-block inside a string is allowed", ps('Write-Output "if ($?) { git commit -m x }"'), 0)
    check("PS: git.exe commit inside a string is allowed", ps("Write-Output 'git.exe commit -m x'"), 0)
    check("PS: (git add x) as a search pattern is allowed",
          ps("Select-String -Pattern '(git add a.txt); git commit' -Path notes.txt"), 0)
    check("Set-Location; git commit as a grep pattern is allowed",
          guard('grep -n "Set-Location x; git commit -m x" notes.txt'), 0)
    check("the shapes inside a heredoc body are allowed",
          guard("cat <<'EOF' > notes.txt\nif ($?) { git commit -m x }\ngit.exe commit -m y\n"
                "& \"git\" commit -m z\nEOF"), 0)
    check("the shapes inside a PowerShell here-string are allowed",
          ps("$m = @'\n& \"git\" commit -m x\n(git add a.txt)\n'@\nWrite-Output $m"), 0)
    check("a real commit AFTER a heredoc is still refused",
          guard("cat <<'EOF' > notes.txt\nhello\nEOF\ngit commit -m x"), 2)
    check("an apostrophe in prose does not hide the next line's commit",
          ps("Write-Output don't\ngit commit -m x"), 2)
    check("an unterminated heredoc does not hide the commit after it",
          guard("cat <<EOF > notes.txt\ngit commit -m x"), 2)
    # Blanking strings must not hide a command handed to another shell as a string.
    check('bash -c "git add && git commit" is still refused',
          guard('bash -c "git add a.txt && git commit -m x"'), 2)
    check("powershell -Command '...; git commit' is still refused",
          guard("powershell -NoProfile -Command 'git commit -m x'"), 2)
    check('cmd /c "git commit" is still refused', guard('cmd /c "git commit -m x"'), 2)
    check('PS: iex "git commit" is still refused', ps('iex "git commit -m x"'), 2)
    check("eval 'git commit' is still refused", guard("eval 'git commit -m x'"), 2)
    # Scheduled review of 7c89729: `-C` was still read with a lowercase `git` only, and a
    # double-quoted `$(...)` (which runs) was blanked like plain text.
    check("PS: git.exe -C <repo> commit from outside is refused",
          ps(f'git.exe -C "{repo}" commit -m x', cwd=base), 2)
    check("PS: GIT -C <repo> commit from outside is refused",
          ps(f'GIT -C "{repo}" commit -m x', cwd=base), 2)
    check('PS: & "git" -C <repo> commit from outside is refused',
          ps(f'& "git" -C "{repo}" commit -m x', cwd=base), 2)
    check('echo "$(git commit)" runs the commit: refused', guard('echo "$(git commit -m x)"'), 2)
    check('PS: Write-Output "$(git commit)" runs the commit: refused',
          ps('Write-Output "$(git commit -m x)"'), 2)
    check("a single-quoted '$(git commit)' does not run: allowed", guard("echo '$(git commit -m x)'"), 0)
    # Scheduled review of b945d3d: an escaped quote shifted the pairing, and the command's tail
    # was blanked as if it were a string. Main's hook caught this one through its `&&`.
    check('bash -c "echo \\"hi\\" && git commit" is still refused',
          guard('bash -c "echo \\"hi\\" && git commit -m x"'), 2)
    check("PS: -Command with a backtick-escaped quote, then git commit, is still refused",
          guard('powershell -Command "Write-Output `"hi`"; git commit -m x"'), 2)
    check("a path ending in a backslash does not shift the next string: allowed",
          ps('Write-Output "C:\\repo\\" "git commit later"'), 0)
    check("PS: if ($?) { git diff --cached } is a read: commit allowed",
          (ps("if ($?) { git diff --cached }"), ps("git commit -m x")), (0, 0))

    print("\n3. nothing staged")
    git("commit", "-q", "-m", "x")
    check("commit with nothing staged is allowed", guard("git commit -m x"), 0)
    check("outside any repo is allowed", guard("git commit -m x", cwd=base), 0)

print(f"\n{'ALL PASS' if not fails else 'FAILED: ' + repr(fails)}")
sys.exit(1 if fails else 0)

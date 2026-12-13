#!/usr/bin/env python3
"""PreToolUse(Bash|PowerShell): refuse `git commit` when the staged diff has not been read.

WHY THIS EXISTS (2026-09-23, `workspace`)
-----------------------------------------
The rule in `rules/CLAUDE.md` said "stage with explicit pathspecs, never `git add .`"
and a session obeyed it exactly -- `git add INBOX.md` -- while committing six bullets a
scheduled task had appended to that file, under a message describing only the one line
the session wrote.

The rule governs WHICH FILES you stage. It quietly assumes a named file is entirely
yours, which is false for any file a background process appends to: a capture inbox, a
generated report, a scan log. So a pathspec is not a review, and the rule could not have
caught it.

The signal WAS there and was skipped: `git diff --cached --stat` printed "7 insertions"
for a one-line change. Read, noted as odd, committed anyway. So this guard does not add a
new check -- it makes the existing one non-optional, which is the only part that failed.

WHAT IT DOES NOT DO
-------------------
It says nothing about the REMOTE. Whether `origin` has moved, whether you are about to
commit onto a merged or abandoned branch, whether another machine pushed first -- none of
that is visible here and none of it is this hook's job. `push_check.py` and the
orientation's divergence banner cover their own parts of that; the gap between them is
tracked separately.

FAILURE POSTURE
---------------
Any error, any uncertainty, any unparseable input: exit 0 and allow. A guard that blocks
work because it could not read its own state is worse than the defect it prevents.
"""
from __future__ import annotations

import sys

# B137: this runs before EVERY Bash call, and only `git add`, `git diff` and `git commit` matter
# to it. Answer everything else before the imports below, which are most of this hook's own
# cost. Safe on raw bytes: JSON never escapes ASCII letters, so a command the RE_* patterns
# match always contains `git` and one of the three verbs, and a stray match (a path with
# "github" in it) only falls through to the full check.
_RAW = b""
if __name__ == "__main__":
    try:
        _RAW = sys.stdin.buffer.read()
    except Exception:
        sys.exit(0)
    # Lowered: PowerShell runs `GIT.EXE commit` as readily as `git commit` (B170).
    _LOW = _RAW.lower()
    if b"git" not in _LOW or not (b"add" in _LOW or b"diff" in _LOW or b"commit" in _LOW):
        sys.exit(0)

import json
import os
import re
import subprocess
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness                                                    # noqa: E402

ALLOW = 0
BLOCK = 2

# A read is only good for this long. Long enough that a diff read at the top of a turn
# still counts when the commit lands a few tool calls later; short enough that a diff
# read half an hour and several edits ago does not.
READ_TTL_SECONDS = 900

# Set by main() once the payload is read; decides how a refusal is spoken (see _refuse).
_CURSOR = False


def _run(args, cwd):
    try:
        p = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=15,
                           creationflags=0x08000000 if os.name == "nt" else 0)  # NO_WINDOW
        return p.stdout if p.returncode == 0 else ""
    except Exception:
        return ""


def _repo_root(cwd):
    out = _run(["git", "rev-parse", "--show-toplevel"], cwd)
    return out.strip() or None


# A git verb only counts at a COMMAND POSITION -- start of string, or after a
# separator. Without this the guard fires on any command that merely CONTAINS the
# words, such as a heredoc, a grep pattern or a JSON payload literal, which made its
# own test script unrunnable (2026-09-23).
# PowerShell adds `&` (call operator; also covers `&&`) and `-and` / `-or`.
# B170 adds `{` and `(`: PowerShell 5.1 has no `&&`, so agents chain with
# `git add x; if ($?) { git commit }`, and `(git add x)` is a command too.
_AT_CMD = r"(?:^|[\n;|&{(]|\|\||-and\b|-or\b|\bthen\b|\bdo\b)\s*"
# The git executable: `git`, `git.exe`, any case (PowerShell does not care), optionally
# path-qualified (`C:\Program Files\Git\cmd\git.exe`). A quoted form (`& "git"`) reaches
# here unquoted, because `_code()` keeps a quoted string that names git (B170).
_GIT = r"(?:[^\s;&|{}()\"']*[\\/])?(?i:git(?:\.exe)?)\s+(?:-C\s+\S+\s+)?"
RE_ADD = re.compile(_AT_CMD + _GIT + r"add\b")
RE_COMMIT = re.compile(_AT_CMD + _GIT + r"commit\b")
RE_DIFF = re.compile(_AT_CMD + _GIT + r"diff\b")
# `cd` and its PowerShell spellings, with PowerShell's optional `-Path` / `-LiteralPath` (B170).
RE_CD = re.compile(_AT_CMD + r"(?i:cd|chdir|sl|Set-Location|pushd|Push-Location)\s+"
                   r"(?i:-(?:Literal)?Path\s+)?(\"[^\"]+\"|'[^']+'|[^\s;&|{}()]+)")
# Same git spellings as `_GIT` (`git.exe`, any case, `& "git"`), or `git.exe -C <repo> commit`
# is judged in the session's cwd instead of <repo>. `-C` itself stays case-sensitive: `-c` is
# a different git flag.
RE_DASH_C = re.compile(r"(?i:git(?:\.exe)?)[\"']?\s+(?:--\w[\w-]*\s+)*-C\s+(\"[^\"]+\"|'[^']+'|\S+)")

# What `_code()` blanks before the verb patterns run, so the same words inside a string
# literal, a heredoc body or a PowerShell here-string are not mistaken for commands (B170).
# Single-line quotes only: an apostrophe in a comment must not swallow the next real line.
_HEREDOC_START = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_][\w-]*)\1")
_HERESTRING = re.compile(r"@(['\"])[ \t]*\r?\n.*?\r?\n\1@", re.S)
_QUOTED = re.compile(r"\"[^\"\n]*\"|'[^'\n]*'")
_GIT_NAME = re.compile(r"(?i)(?:.*[\\/])?git(?:\.exe)?")


def _blank_heredocs(s):
    """Drop each heredoc's body, keeping its `<<EOF` line and its terminator line. A heredoc
    with no terminator is left as it is: an unfinished one is not evidence of anything."""
    out, pos = [], 0
    while True:
        m = _HEREDOC_START.search(s, pos)
        if not m:
            break
        eol = s.find("\n", m.end())
        if eol < 0:
            break
        end = re.compile(r"^[ \t]*" + re.escape(m.group(2)) + r"[ \t]*\r?$", re.M).search(s, eol + 1)
        if not end:
            break
        out.append(s[pos:eol + 1])
        pos = end.start()
    out.append(s[pos:])
    return "".join(out)


# A quoted argument to a shell's `-c` / `-Command` / `cmd /c`, or to `eval` / `iex` /
# `Invoke-Expression`, IS a command (`bash -c "git add x && git commit"`), so it is unquoted,
# not blanked; the `;` puts its first word at command position.
_SHELL_ARG = re.compile(r"(?i)(?:(?:^|\s)(?:-(?:l?c|command)|/[ck])"
                        r"|(?:^|[\s;|&{(])(?:eval|iex|Invoke-Expression))\s*$")


def _code(command):
    """The command as code: heredoc bodies, here-strings and quoted strings blanked, except
    a quoted string that is only the git executable (`& "git" commit`), which becomes `git`,
    and a shell's `-c` / `-Command` argument, which is kept as code.
    `cd` and `-C` paths are read from the raw command, not from this."""
    s = _HERESTRING.sub('""', _blank_heredocs(command))

    def one(m):
        inner = m.group(0)[1:-1]
        if _GIT_NAME.fullmatch(inner):
            return "git"
        if _SHELL_ARG.search(s, 0, m.start()):
            return ";" + inner
        # A double-quoted `$(...)` runs, in bash and in PowerShell alike, so
        # `echo "$(git commit -m x)"` is a commit; its `(` is a command position.
        if m.group(0)[0] == '"' and "$(" in inner:
            return " " + inner + " "
        # An opening quote right after `\` or a backtick is an escaped quote, so the pairing
        # has drifted: in `bash -c "echo \"hi\" && git commit"` this "string" is the tail of
        # the command. Kept as code (fail-safe), never blanked (scheduled review of b945d3d).
        if m.start() > 0 and s[m.start() - 1] in "\\`":
            return " " + inner + " "
        return '""'
    return _QUOTED.sub(one, s)


def _cwd_for(command, hook_cwd):
    """Where the git command will ACTUALLY run.

    `git -C <path>` wins, then the last `cd <path>` in the command, then the session's
    cwd. The `cd` case is not an edge case: `cd <repo> && git commit` is the ordinary
    shape for touching a second repository, and while it was unhandled the guard
    silently evaluated the SESSION's repo instead -- reporting "nothing staged" and
    allowing the commit. That is the exact multi-repo situation the guard was written
    for, so it passed its standalone tests and would have caught nothing in practice
    (found 2026-09-23 by running it against a real session).

    Both paths are expanded (`~`) and a relative one is joined onto where the shell stands, not
    onto this hook process's own cwd. `git -C ~/Projects/x diff --cached` used to fail the
    `isdir` test on the raw `~`, fall back to the session's repo, and record the read THERE,
    so the commit in `x` was still refused (B98).
    """
    def _dir(raw, base):
        path = os.path.join(base, os.path.expanduser(raw.strip("\"'")))
        return path if os.path.isdir(path) else None

    last = None
    for m in RE_CD.finditer(command):
        last = _dir(m.group(1), last or hook_cwd) or last
    m = RE_DASH_C.search(command)
    return (m and _dir(m.group(1), last or hook_cwd)) or last or hook_cwd


def _state_path(root):
    try:
        from reentry_state import state_dir
        return Path(state_dir(Path(root))) / "staged_review.json"
    except Exception:
        return None


def _load(path):
    try:
        return json.loads(path.read_text())
    except Exception:
        return {}


def _save(path, data):
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))
    except Exception:
        pass


def main() -> int:
    try:
        # Cursor wires this to `beforeShellExecution`, whose payload has a bare `command` and
        # no `tool_name`; `harness.normalise` reshapes it into the Bash call read below (B57).
        # stdin was already read at the top of the file; this is `harness.read_event()` on it.
        payload = harness.normalise(json.loads(_RAW.decode("utf-8-sig") or "{}"))
    except Exception:
        return ALLOW
    global _CURSOR
    _CURSOR = harness.is_cursor(payload)

    if payload.get("tool_name") not in ("Bash", "PowerShell"):
        return ALLOW
    command = (payload.get("tool_input") or {}).get("command") or ""
    if "git" not in command.lower():
        return ALLOW
    code = _code(command)
    # Only add, diff and commit read or write this guard's state. `git status`, `git log` and
    # the rest answer here, before the `git rev-parse` spawn below (B137).
    if not (RE_ADD.search(code) or RE_DIFF.search(code) or RE_COMMIT.search(code)):
        return ALLOW

    hook_cwd = payload.get("cwd") or os.getcwd()
    cwd = _cwd_for(command, hook_cwd)
    root = _repo_root(cwd)
    if not root:
        return ALLOW
    now = time.time()

    # Checked BEFORE any state lookup: this shape is wrong on its face and needs no
    # history to judge. It also has to survive a state dir that cannot be read, which is
    # exactly when a guard is most likely to be quietly doing nothing.
    if RE_ADD.search(code) and RE_COMMIT.search(code):
        return _refuse(
            "This command stages and commits in one step, so nothing reads the diff in "
            "between. That is how six lines written by a scheduled task were committed "
            "under a message describing one (2026-09-23).",
            _run(["git", "diff", "--cached", "--name-only"], cwd).split(), command,
        )

    state_file = _state_path(root)
    if state_file is None:
        return ALLOW
    state = _load(state_file)

    # A diff that shows staged content counts as the review. `git show` of a commit does
    # not -- that is reading history, not what is about to become history.
    reads_staged_diff = RE_DIFF.search(code) and "--stat" not in code
    stages = RE_ADD.search(code)
    commits = RE_COMMIT.search(code)

    if stages:
        state["staged_at"] = now
        state.pop("read_at", None)
        _save(state_file, state)
        return ALLOW

    if reads_staged_diff:
        state["read_at"] = now
        _save(state_file, state)
        return ALLOW

    if commits:
        if "--amend" in code and not _run(["git", "diff", "--cached", "--name-only"], cwd).strip():
            return ALLOW
        staged = _run(["git", "diff", "--cached", "--name-only"], cwd).split()
        if not staged:
            return ALLOW
        read_at = state.get("read_at")
        staged_at = state.get("staged_at")
        fresh = read_at and (now - read_at) < READ_TTL_SECONDS
        after_staging = read_at and (not staged_at or read_at >= staged_at)
        if fresh and after_staging:
            state.pop("read_at", None)
            state.pop("staged_at", None)
            _save(state_file, state)
            return ALLOW
        return _refuse(
            "Nothing has read the staged diff since it was staged.",
            staged, command,
        )

    return ALLOW


def _refuse(why, staged, command) -> int:
    listing = "\n".join(f"  - {p}" for p in staged[:20]) or "  (could not list staged paths)"
    more = f"\n  … and {len(staged) - 20} more" if len(staged) > 20 else ""
    text = (
        "BLOCKED by cairn staged_review_guard.\n\n"
        f"{why}\n\n"
        "Staged now:\n" + listing + more + "\n\n"
        "Run `git diff --cached` (without --stat) and READ it, then commit as a separate\n"
        "call. A pathspec is not a review: capture files, generated files and anything a\n"
        "scheduled task appends to can carry lines you did not write. If the diff contains\n"
        "changes that are not yours, commit them separately under their own message, or\n"
        "unstage them — do not fold them into yours.\n"
    )
    if _CURSOR:
        # Cursor blocks on a `deny` answer and shows `agent_message` to the agent. Exit 0 on
        # purpose: `cursor/hooks.json` chains `python … || python3 …`, and a non-zero exit would
        # run the guard a second time with empty stdin, which allows.
        print(json.dumps({"permission": "deny", "user_message": why, "agent_message": text}))
        return ALLOW
    sys.stderr.write(text)
    return BLOCK


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(ALLOW)

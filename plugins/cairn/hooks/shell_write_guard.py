#!/usr/bin/env python3
"""PreToolUse(Bash|PowerShell): ASK before a shell command writes outside the session's folders,
and DENY instead on an unattended run (D68).

WHY THIS EXISTS (B138, 2026-11-27)
----------------------------------
The user swapped `blockReadsOutsideWorkingDirectories` for `blockWritesOutsideWorkingDirectories`
in `~/.claude/settings.json`: 15 of 15 prompts in a start-day routine came from the read block,
and at least 10 of those were commands that never left the folder. The write block closes the
Write and Edit tools only. A fresh-session test then showed `echo ... > <sibling repo>/x.txt`
running unasked, approved only by the auto-mode classifier. The read block had been the only
guard on shell writes into a sibling repo, and the swap removed it. This puts one back, for the
shell only, and only for writes.

WHAT IT ASKS ON
---------------
Only when an outside path LITERALLY appears as the target of a write: a redirect, `tee`, `dd of=`,
`cp`/`mv`/`rm`/`mkdir`/`touch`/`ln`/`install`/`chmod`/`truncate`, `sed -i`/`perl -i`, the
destination of `rsync`/`robocopy`, a git write verb in another repo (`git -C`, `--git-dir`,
`--work-tree`, or after a `cd`), the PowerShell file cmdlets and their aliases,
`[IO.File]::Write*`, and a Python/Node write call whose first argument is a path literal.
`wsl ...`, `sh -c "..."` and `powershell -Command "..."` are looked inside, one level deep.

A target hidden behind a variable or a substitution (`$dest`, `$(...)`, `xargs`) is NOT asked on.
That miss falls back to the auto-mode classifier, which is exactly what ran before this hook. The
swap exists because prompts were noise; a guard that asks on ordinary commands brings that back,
so every judgement call here goes towards silence.

"Outside" is: not under the project dir, the hook's `cwd`, any `additionalDirectories` in the
user, project or local settings file, the session scratchpad, or the temp dir. The config dir's
`logs/` folder (`MISTAKES.md`, `CREDENTIALS.md`, B164) is exempt, because cairn tells agents to write
there. The hook
payload carries `cwd` and `scratchpad_dir` but no added directories (measured against the hooks
docs, 2026-11-29), so a directory added only with `--add-dir` or in the app is not seen here.

OFF UNLESS THE WRITE BLOCK IS ON. With no `blockWritesOutsideWorkingDirectories: true` in any
settings layer, this hook says nothing: it completes that block for the shell, and a machine or a
user without the block has chosen open writes for every tool.

ASK WHEN SOMEONE IS THERE, DENY WHEN NOBODY IS (D68, B163)
------------------------------------------------------
An `ask` on a scheduled run waits for a person who is not there: the run stalls with no reason
given and holds its task (W11 measured 20h). So when `attendance.classify` says the run is
unattended, the answer is `deny`, with a reason that names the target and tells the agent to
report the write rather than work around the block. Attended and unknown both keep `ask`. Cursor
always keeps `ask`: an `AFK` item never runs there, and its payload has no scheduled-run origin.

FAILURE POSTURE
---------------
Any parse error, unbalanced quote, missing field or exception: no decision, exit 0. It denies
only on a positive "unattended" classification; anything the classifier cannot read is "unknown"
and gets the `ask` it had before B163.
"""
from __future__ import annotations

import json
import sys

# B137: this runs before every shell call. An outside path needs one of these markers in the
# command; anything without one answers here, before the imports and the parse below.
_MARKERS = (":\\", ":/", "~", "..", "$HOME", "${HOME}", "$env:", "%USERPROFILE%", "/")


def _cheap_exit(command: str) -> bool:
    if not any(m in command for m in _MARKERS):
        return True
    # A bare "/" is everywhere (relative paths). It only matters at the START of a word.
    if not any(m in command for m in _MARKERS[:-1]):
        return not any(command.startswith("/") or f"{c}/" in command
                       for c in (" ", "\t", "\n", "'", '"', "=", ">", "("))
    return False


import os                                                          # noqa: E402
import re                                                          # noqa: E402

NT = os.name == "nt"
EXEMPT = "<exempt>"

# --- tokenizing ---------------------------------------------------------------------------------

_OPCHARS = ";&|<>"
_BREAK = " \t\r\n()" + _OPCHARS
_HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][\w-]*)\1")
_PS_HERE = re.compile(r"@(['\"])\r?\n.*?\r?\n\1@", re.S)


def _strip_heredocs(s: str) -> str:
    """Drop heredoc bodies (and PowerShell here-strings), keeping the `<<EOF` marker."""
    s = _PS_HERE.sub("''", s)
    out, lines, i = [], s.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        delims = [m.group(2) for m in _HEREDOC.finditer(line)]
        i += 1
        for d in delims:
            while i < len(lines) and lines[i].strip() != d:
                i += 1
            i += 1
    return "\n".join(out)


def tokenize(s: str, ps: bool):
    """[(kind, text, start, end)], kind "w" (word, quotes removed) or "op"."""
    toks, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c in " \t\r":
            i += 1
        elif c == "#" and (i == 0 or s[i - 1] in " \t\n;"):
            while i < n and s[i] != "\n":
                i += 1
        elif c in "\n()":
            toks.append(("op", c, i, i + 1))
            i += 1
        elif c in _OPCHARS:
            j = i
            while j < n and s[j] in _OPCHARS:
                j += 1
            toks.append(("op", s[i:j], i, j))
            i = j
        else:
            buf, start = [], i
            while i < n and s[i] not in _BREAK:
                c = s[i]
                if c == "'":
                    j = s.find("'", i + 1)
                    if j < 0:
                        raise ValueError("unbalanced '")
                    buf.append(s[i + 1:j])
                    i = j + 1
                elif c == '"':
                    j = i + 1
                    while j < n and s[j] != '"':
                        if not ps and s[j] == "\\" and j + 1 < n and s[j + 1] in '"\\$`':
                            j += 1
                        j += 1
                    if j >= n:
                        raise ValueError('unbalanced "')
                    part = s[i + 1:j]
                    buf.append(part if ps else re.sub(r'\\(["\\$`])', r"\1", part))
                    i = j + 1
                elif c == "\\" and not ps and i + 1 < n:
                    if s[i + 1] != "\n":                       # `\<newline>` continues the line
                        buf.append(s[i + 1])
                    i += 2
                else:
                    buf.append(c)
                    i += 1
            toks.append(("w", "".join(buf), start, i))
    return toks


def segments(toks):
    """Simple commands: [(words, redirect_targets)]."""
    segs, words, redirs, i = [], [], [], 0
    while i < len(toks):
        kind, text, start, _ = toks[i]
        if kind == "w":
            words.append(text)
        elif ">" in text:
            if words and words[-1].isdigit() and toks[i - 1][3] == start:
                words.pop()                                    # the `2` of `2>`
            nxt = toks[i + 1] if i + 1 < len(toks) else None
            if nxt and nxt[0] == "w":
                if not (text.endswith("&") and (nxt[1].isdigit() or nxt[1] == "-")):
                    redirs.append(nxt[1])
                i += 1
        elif "<" in text:
            if i + 1 < len(toks) and toks[i + 1][0] == "w":
                i += 1                                         # input file / heredoc word
        else:
            segs.append((words, redirs))
            words, redirs = [], []
        i += 1
    segs.append((words, redirs))
    return [s for s in segs if s[0] or s[1]]


# --- paths --------------------------------------------------------------------------------------

_VARS = ("HOME", "USERPROFILE", "TEMP", "TMP", "TMPDIR", "LOCALAPPDATA", "APPDATA")
_VAR_RE = re.compile(r"^(?:\$env:(\w+)|\$\{(\w+)\}|\$(\w+)|%(\w+)%)", re.I)


def _real(p: str) -> str:
    # realpath folds 8.3 short names (`SHELDO~1`, which the temp dir uses) into long ones. Never on
    # a `//host/...` path: that is a network lookup, measured at 24 s cold (B137).
    unc = p.startswith(("//", "\\\\"))
    try:
        p = os.path.realpath(p) if NT and not unc else os.path.normpath(p)
    except Exception:
        p = os.path.normpath(p)
    return os.path.normcase(p)


def resolve(raw: str, base):
    """Absolute, comparable path; EXEMPT for null devices; None when it cannot be known."""
    t = raw.strip()
    if not t:
        return None
    low = t.lower()
    if low in ("nul", "nul:", "$null", "con") or low.startswith("/dev/"):
        return EXEMPT
    m = _VAR_RE.match(t)
    if m:
        name = next(g for g in m.groups() if g)
        if name.upper() not in _VARS:
            return None
        val = os.path.expanduser("~") if name.upper() in ("HOME", "USERPROFILE") \
            else os.environ.get(name.upper()) or os.environ.get(name)
        if not val:
            return None
        t = val + t[m.end():]
    elif t == "~" or t.startswith(("~/", "~\\")):
        t = os.path.expanduser("~") + t[1:]
    if "$" in t or "`" in t or "%" in t or "\n" in t:
        return None
    if NT:
        t = t.replace("\\", "/")
        m = re.match(r"^(?:/mnt/|//|/)([a-zA-Z])(?=/|$)", t)
        if m:
            t = m.group(1) + ":/" + t[m.end():].lstrip("/")
        if re.match(r"^[A-Za-z]:/", t) or t.startswith("/"):
            return _real(t)
    elif os.path.isabs(t):
        return _real(t)
    if base is None:
        return None
    return _real(os.path.join(base, t))


def _under(p: str, root: str) -> bool:
    return p == root or p.startswith(root.rstrip("\\/") + os.sep)


# --- what each command writes -------------------------------------------------------------------

_PREFIX = {"sudo", "nohup", "time", "command", "builtin", "exec", "env", "xargs", "nice",
           "{", "}", "!", "if", "then", "elif", "else", "do", "while", "until"}
_ALL_ARGS = {"rm", "rmdir", "mkdir", "touch", "truncate", "chmod", "tee", "mv", "unlink"}
_LAST_ARG = {"cp", "install", "ln", "rsync"}
_VALUED = {"truncate": {"-s", "-r"}, "mkdir": {"-m"}, "touch": {"-d", "-r", "-t"},
           "install": {"-m", "-o", "-g"}, "chmod": {"--reference"}, "rsync": {"-e"}}
# PowerShell cmdlets: which positional is a written path ("first", "copy" = Destination only,
# "move" = both), and the aliases that only mean this inside PowerShell.
_PS_CMDLETS = {
    "set-content": "first", "add-content": "first", "out-file": "first", "tee-object": "first",
    "new-item": "first", "remove-item": "first", "rename-item": "first", "clear-content": "first",
    "copy-item": "copy", "move-item": "move",
}
_PS_ALIASES = {"sc": "set-content", "ac": "add-content", "ni": "new-item", "ri": "remove-item",
               "del": "remove-item", "erase": "remove-item", "rd": "remove-item",
               "rni": "rename-item", "ren": "rename-item", "clc": "clear-content",
               "copy": "copy-item", "cpi": "copy-item", "move": "move-item", "mi": "move-item",
               "md": "new-item"}
_PS_PATH = ("-path", "-literalpath", "-filepath", "-pspath")
_PS_DEST = ("-destination",)
_PS_VALUED = {"-value", "-encoding", "-itemtype", "-type", "-name", "-newname", "-filter",
              "-include", "-exclude", "-inputobject", "-credential", "-stream", "-width",
              "-delimiter", "-variable"}
_CD = {"cd", "pushd", "chdir", "set-location", "sl", "push-location"}
_SHELLS = {"sh": False, "bash": False, "zsh": False, "powershell": True, "pwsh": True}
_GIT_WRITE = {"add", "commit", "checkout", "switch", "reset", "restore", "merge", "rebase",
              "cherry-pick", "stash", "clean", "push", "pull", "fetch", "branch", "tag", "rm",
              "mv"}

_LIT = r"""r?(['"])([^'"\n]+)\1"""
_CALLS = [re.compile(p) for p in (
    r"\bopen\(\s*" + _LIT + r"""\s*,\s*[a-z]*(['"])[rbt]*[wax+]""",
    r"\bPath\(\s*" + _LIT + r"\s*\)\.(?:write_text|write_bytes|touch|mkdir|unlink|rmdir)\(",
    r"\b(?:os\.(?:remove|unlink|rmdir|removedirs|makedirs|mkdir)|shutil\.(?:rmtree|move))\(\s*"
    + _LIT,
    r"\bshutil\.(?:copy\w*|move)\([^,()]+,\s*" + _LIT,
    r"\.(?:writeFileSync|appendFileSync|writeFile|appendFile|rmSync|unlinkSync|mkdirSync|"
    r"rmdirSync)\(\s*" + _LIT,
    r"\[(?:System\.)?IO\.(?:File|Directory)\]::(?:Write\w*|Append\w*|Delete|Create\w*)\(\s*"
    + _LIT,
)]


def _opts(words, valued):
    """Positional words, skipping `-x` options and the value after each valued one."""
    out, skip, after = [], False, False
    for w in words:
        if skip:
            skip = False
        elif after or not w.startswith("-") or w == "-":
            out.append(w)
        elif w == "--":
            after = True
        elif w in valued:
            skip = True
    return out


def _ps_args(words):
    """(positionals, named path values, named destination values) for a PowerShell cmdlet."""
    pos, paths, dests, i = [], [], [], 0
    while i < len(words):
        w = words[i]
        low = w.lower()
        if low.startswith("-") and len(low) > 1:
            name = low.split(":", 1)[0]
            val = w.split(":", 1)[1] if ":" in w else (words[i + 1] if i + 1 < len(words) else "")
            inline = ":" in w
            if any(p.startswith(name) for p in _PS_PATH) and len(name) >= 3:
                paths.append(val)
            elif any(p.startswith(name) for p in _PS_DEST) and len(name) >= 3:
                dests.append(val)
            elif name not in _PS_VALUED:
                i += 1
                continue                                       # a switch
            i += 1 if inline else 2
            continue
        pos.append(w)
        i += 1
    split = lambda xs: [p.strip() for x in xs for p in x.split(",") if p.strip()]
    return split(pos), split(paths), split(dests)


def writes(command: str, cwd, ps: bool, depth: int = 0):
    """[(verb, raw target, base)] for every write whose target literally appears."""
    out = []
    for rx in _CALLS:
        for m in rx.finditer(command):
            out.append(("write call", m.group(2).replace("\\\\", "\\"), cwd))
    base = cwd
    for words, redirs in segments(tokenize(_strip_heredocs(command), ps)):
        out += [(">", r, base) for r in redirs]
        words = list(words)
        while words and (words[0].lower() in _PREFIX or re.match(r"^\w+=", words[0])
                         or (words[0].startswith("-") and len(words) > 1)):
            words.pop(0)
        if words and words[0].lower() in ("wsl", "wsl.exe"):
            words.pop(0)
            while words and words[0].startswith("-"):
                flag = words.pop(0)
                if flag in ("-d", "-u", "--cd", "--distribution", "--user") and words:
                    words.pop(0)
        if not words:
            continue
        name = re.split(r"[\\/]", words[0])[-1].lower()
        name = name[:-4] if name.endswith(".exe") else name
        args = words[1:]
        if ps and name in _PS_ALIASES:
            name = _PS_ALIASES[name]
        if name in _CD:
            pos, paths, _ = _ps_args(args) if ps else (_opts(args, set()), [], [])
            target = (paths or pos or ["~"])[0]
            r = None if target == "-" else resolve(target, base)
            base = r if r and r != EXEMPT else None
        elif name in _SHELLS and depth < 1:
            at = next((k for k, a in enumerate(args) if a.lower() in ("-c", "-command")), None)
            if at is not None and at + 1 < len(args):
                inner = " ".join(args[at + 1:]) if _SHELLS[name] else args[at + 1]
                try:
                    out += writes(inner, base, _SHELLS[name], depth + 1)
                except ValueError:
                    pass
        elif name == "git":
            out += _git(args, base)
        elif name in _ALL_ARGS:
            out += [(name, a, base) for a in _opts(args, _VALUED.get(name, set()))]
        elif name in _LAST_ARG:
            tdir = [args[i + 1] for i, a in enumerate(args[:-1]) if a == "-t"]
            tdir += [a.split("=", 1)[1] for a in args if a.startswith("--target-directory=")]
            pos = _opts(args, _VALUED.get(name, set()) | {"-t"})
            dests = tdir or (pos[-1:] if len(pos) >= 2 else [])
            if name == "rsync":
                dests = [d for d in dests if not re.match(r"^[^/\\]{2,}:", d)]   # host:path
            out += [(name, d, base) for d in dests]
        elif name == "robocopy":
            pos = [a for a in args if not re.match(r"^/[A-Za-z]+(:.*)?$", a)]
            out += [(name, d, base) for d in pos[1:2]]
        elif name == "dd":
            out += [(name, a[3:], base) for a in args if a.startswith("of=")]
        elif name == "sed" and any(re.match(r"^-[A-Za-z]*i|^--in-place", a) for a in args):
            out += [(name + " -i", f, base)
                    for f in _script_files(args, {"-e", "--expression", "-f", "--file"}, False)]
        elif name == "perl" and any(re.match(r"^-\w*i", a) for a in args):
            out += [(name + " -i", f, base) for f in _script_files(args, {"-e", "-E"}, True)]
        elif name in _PS_CMDLETS:
            kind = _PS_CMDLETS[name]
            pos, paths, dests = _ps_args(args)
            if kind in ("first", "move"):
                out += [(name, p, base) for p in (paths or pos[:1])]
            if kind in ("copy", "move"):
                out += [(name, d, base) for d in (dests or pos[1:2])]
    return out


def _script_files(args, script_flags, cluster_e):
    """Files edited in place by sed/perl: positionals minus the script. `cluster_e`: perl's
    `-pe 'script'`, where a flag cluster ending in `e` takes the script as its value."""
    files, has_script, skip = [], False, False
    for a in args:
        if skip:
            skip = False
        elif a in script_flags or (cluster_e and re.match(r"^-\w*[eE]$", a)):
            has_script, skip = True, True
        elif not a.startswith("-"):
            files.append(a)
    return files if has_script else files[1:]


def _git(args, base):
    target, i = (resolve(".", base) if base else None), 0
    while i < len(args) and args[i].startswith("-"):
        a = args[i]
        if a in ("-C", "--git-dir", "--work-tree") and i + 1 < len(args):
            target = resolve(args[i + 1], base)
            i += 2
        elif a.startswith(("--git-dir=", "--work-tree=")):
            target = resolve(a.split("=", 1)[1], base)
            i += 1
        elif a == "-c":
            i += 2
        else:
            i += 1
    if i >= len(args) or target is None or target == EXEMPT:
        return []
    verb, rest = args[i], args[i + 1:]
    if verb not in _GIT_WRITE:
        return []
    if verb == "branch" and not any(a in ("-d", "-D", "--delete", "-m", "-M") for a in rest):
        return []
    if verb == "tag" and (not rest or rest[0] in ("-l", "--list")):
        return []
    if verb == "stash" and rest and rest[0] in ("list", "show"):
        return []
    return [("git " + verb, target, None)]                   # target already resolved


# --- roots and settings -------------------------------------------------------------------------

def _config_dir() -> str:
    return os.path.expanduser(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude")


def _settings(project: str):
    out = []
    for p in (os.path.join(_config_dir(), "settings.json"),
              os.path.join(project, ".claude", "settings.json"),
              os.path.join(project, ".claude", "settings.local.json")):
        try:
            with open(p, encoding="utf-8-sig") as f:
                d = json.load(f)
            if isinstance(d, dict):
                out.append(d)
        except Exception:
            pass
    return out


def _flag(d: dict) -> bool:
    perms = d.get("permissions") if isinstance(d.get("permissions"), dict) else {}
    return d.get("blockWritesOutsideWorkingDirectories") is True or \
        perms.get("blockWritesOutsideWorkingDirectories") is True


def asks(payload: dict, force: bool = False):
    """[(verb, display path)] the guard would ask about. `force` skips the write-block gate."""
    tool = payload.get("tool_name")
    if tool not in ("Bash", "PowerShell"):
        return []
    command = (payload.get("tool_input") or {}).get("command") or ""
    if not isinstance(command, str) or _cheap_exit(command):
        return []
    cwd = payload.get("cwd") or os.getcwd()
    # Cursor labels every shell call `Bash`, and on Windows its shell is PowerShell.
    ps = tool == "PowerShell" or (NT and payload.get("_harness") == "cursor")
    found = writes(command, cwd, ps)
    if not found:
        return []
    project = os.environ.get("CLAUDE_PROJECT_DIR") or cwd
    roots = [project, cwd, payload.get("scratchpad_dir"), os.environ.get("TEMP"),
             os.environ.get("TMP"), os.environ.get("TMPDIR"), "/tmp", "/var/tmp"]
    try:
        import tempfile
        roots.append(tempfile.gettempdir())
    except Exception:
        pass
    for r in payload.get("workspace_roots") or []:                 # Cursor, multi-root
        if isinstance(r, str):
            roots.append(r[1:] if len(r) > 2 and r[0] == "/" and r[2] == ":" else r)
    layers = _settings(project)
    if not force and not any(_flag(d) for d in layers):
        return []
    for d in layers:
        extra = (d.get("permissions") or {}).get("additionalDirectories") or []
        roots += [r for r in extra if isinstance(r, str)]
    roots = [x for x in (resolve(r, project) for r in roots if r) if x and x != EXEMPT]
    # `<config>/logs/`, the folder cairn tells agents to write (MISTAKES.md, CREDENTIALS.md and any
    # later log, with their temp files). Since v1.81.0 (B164) the old `<config>/MISTAKES.md` and
    # `CREDENTIALS.md` are pointer stubs and no longer exempt: a write there belongs in logs/.
    logs = _real(os.path.join(_config_dir(), "logs"))
    exempt = (logs + os.sep, logs + "/")
    # Claude Code's own auto-memory, `<config>/projects/<project>/memory/`: the system prompt tells
    # every agent to write there, and 26 of the first measurement's asks were exactly that.
    projects = _real(os.path.join(_config_dir(), "projects"))
    memory = re.compile(re.escape(projects + os.sep) + r"[^\\/]+[\\/]memory(?:[\\/]|$)")
    out = []
    for verb, raw, base in found:
        p = raw if verb.startswith("git ") else resolve(raw, base)
        if not p or p == EXEMPT or p == logs or p.startswith(exempt) or memory.match(p) \
                or any(_under(p, r) for r in roots):
            continue
        out.append((verb, raw))
    return out


def main() -> int:
    try:
        raw = sys.stdin.buffer.read()
        payload = json.loads(raw.decode("utf-8-sig") or "{}")
    except Exception:
        return 0
    cursor = False
    if isinstance(payload, dict) and (payload.get("cursor_version") or "--harness" in sys.argv):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import harness
        cursor = harness.is_cursor(payload)
        payload = harness.normalise(payload)
    if not isinstance(payload, dict):
        return 0
    found = asks(payload)
    if not found:
        return 0
    verb, target = found[0]
    more = f" (and {len(found) - 1} more)" if len(found) > 1 else ""
    msg = f"cairn: `{verb}` writes outside this session's folders, to {target}{more}"
    if cursor:
        print(json.dumps({"permission": "ask", "user_message": msg, "agent_message": msg}))
        return 0
    decision = "ask"
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import attendance
        if attendance.classify(payload) == attendance.UNATTENDED:
            decision = "deny"
            msg = (f"cairn: unattended run, so this was refused rather than left waiting for an "
                   f"approval nobody can give. `{verb}` writes outside this session's folders, to "
                   f"{target}{more}. Do not work around this block (another tool, a variable, a "
                   f"copy elsewhere). Report the write you needed in the run's summary so a "
                   f"person can do it or approve it.")
    except Exception:
        decision = "ask"
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                             "permissionDecision": decision,
                                             "permissionDecisionReason": msg}}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)

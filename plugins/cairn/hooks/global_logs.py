#!/usr/bin/env python3
"""Where the two global logs live, `<config>/logs/MISTAKES.md` and `<config>/logs/CREDENTIALS.md`,
and the one-time move from `<config>/` (B164, v1.81.0).

WHY A FOLDER OF ITS OWN
-----------------------
With `permissions.blockWritesOutsideWorkingDirectories` on, a session cannot write anything outside
its working directories: the Edit tool is refused and Bash writes are blocked too (found
2026-11-28, workspace B199). `~/.claude/MISTAKES.md` sat directly in the config dir, so no session
could log a mistake and the Friday retro had nothing to read. The fix is a folder that holds only
the logs, which each machine adds to `additionalDirectories` in its user-level settings. Never
`~/.claude` itself: it holds `settings.json`, so that grant would let an agent widen its own
permissions. `MACHINES.md` stays in `<config>/`: sessions read it, they do not write it.

THE OLD PATH BECOMES A POINTER STUB (D87)
-----------------------------------------
Rejected: a symlink (needs Developer Mode or admin on Windows) and a fallback read of the old path
(two live files, and a writer that picks the wrong one splits the log without a sound). The stub is
a plain file that says where the log went, so anything that still reads the old path (an agent's
`cat`, another repo's skill, a human) is told. An older plugin's `log_mistake.py` still prepends
entries to it; those land below the stub's last line and `migrate()` moves them into the real file
at the next session start, then rewrites the stub. Nothing is lost while machines update at
different times.

RULES (same as the `ensure_*` hooks): never fail the session, never overwrite a file that holds
content, say what happened in one line only when something happened. Honours `CLAUDE_CONFIG_DIR`.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

LOGS_DIRNAME = "logs"
MISTAKES = "MISTAKES.md"
CREDENTIALS = "CREDENTIALS.md"
NAMES = (MISTAKES, CREDENTIALS)

STUB_MARK = "<!-- cairn: this file has moved (B164) -->"
STUB_END = "<!-- cairn: anything below this line is moved to the new file at the next session start -->"


def config_dir() -> Path:
    override = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    if override:
        return Path(override).expanduser()
    return Path.home() / ".claude"


def logs_dir() -> Path:
    return config_dir() / LOGS_DIRNAME


def mistakes_path() -> Path:
    return logs_dir() / MISTAKES


def credentials_path() -> Path:
    return logs_dir() / CREDENTIALS


def old_path(name: str) -> Path:
    return config_dir() / name


def stub_text(name: str) -> str:
    return (f"{STUB_MARK}\n"
            f"# {name} has moved\n\n"
            f"It now lives at `{logs_dir() / name}` (cairn v1.81.0, B164), a folder that can be\n"
            f"added to `additionalDirectories` so sessions under the write block can still write it.\n"
            f"Read and write it there, not here.\n\n"
            f"{STUB_END}\n")


def _norm(raw: bytes) -> str:
    text = raw.decode("utf-8", errors="replace")
    if text.startswith("﻿"):
        text = text[1:]
    return text.replace("\r\n", "\n")


def is_stub(text: str) -> bool:
    return text.lstrip().startswith(STUB_MARK)


def strays(text: str) -> str:
    """What was written into a stub after its last line, stripped. Empty when nothing was."""
    at = text.find(STUB_END)
    return "" if at < 0 else text[at + len(STUB_END):].strip("\n")


def _first_entry(lines: list) -> int | None:
    """Index of the first `## ` line outside a fenced block (the header's example is fenced)."""
    fence = None
    for i, line in enumerate(lines):
        s = line.lstrip()
        if s.startswith("```") or s.startswith("~~~"):
            mark = s[:3]
            fence = mark if fence is None else (None if mark == fence else fence)
            continue
        if fence is None and line.startswith("## "):
            return i
    return None


def merge(name: str, target_text: str, extra: str) -> str:
    """TARGET_TEXT with EXTRA folded in. Mistakes are newest first, so they go above the first
    entry; anything else is appended under a line saying where it came from."""
    lines = target_text.split("\n")
    if name == MISTAKES:
        at = _first_entry(lines)
        if at is not None:
            head = lines[:at]
            while head and head[-1] == "":
                head.pop()
            return "\n".join(head + [""] + extra.split("\n") + [""] + lines[at:])
    while lines and lines[-1] == "":
        lines.pop()
    note = [] if name == MISTAKES else [f"<!-- moved here from the old path {old_path(name)} -->"]
    return "\n".join(lines + [""] + note + extra.split("\n") + [""])


def _write(path: Path, text: str, newline: str = "\n") -> None:
    data = text.replace("\n", "\r\n") if newline == "\r\n" else text
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_bytes(data.encode("utf-8"))
    os.replace(tmp, path)


def migrate(name: str, header: str = "") -> str | None:
    """Move `<config>/NAME` to `<config>/logs/NAME` once, and fold in anything written to the stub
    since. HEADER seeds the new file if strays arrive before it exists. Returns one report line
    when it did something (or found a conflict), else None."""
    old, new = old_path(name), logs_dir() / name
    try:
        raw = old.read_bytes()
    except FileNotFoundError:
        return None
    text = _norm(raw)
    newline = "\r\n" if b"\r\n" in raw else "\n"

    if is_stub(text):
        extra = strays(text)
        if not extra:
            return None
        current = _norm(new.read_bytes()) if new.exists() else ""
        new.parent.mkdir(parents=True, exist_ok=True)
        _write(new, merge(name, current, extra) if current else extra + "\n", newline)
        if _norm(old.read_bytes()) == text:          # unchanged since read: safe to reset
            _write(old, stub_text(name), newline)
        return (f"[to the agent] Moved entries written to the old {old} into {new}. Something on "
                "this machine still writes the old path (an older cairn, or a skill that names it).")

    if new.exists():
        if _norm(new.read_bytes()).strip() == text.strip():
            _write(old, stub_text(name), newline)    # same content twice: keep one, point to it
            return None
        return (f"[to the agent] Both {old} and {new} hold content, so neither was moved (B164). "
                f"Merge the old one into {new} by hand, then replace it with a pointer: run "
                f"`hooks/global_logs.py --stub {name}`.")

    new.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(new, "xb") as fh:                  # never overwrite: a racing session wins
            fh.write(raw)
    except FileExistsError:
        return None
    st = old.stat()
    os.utime(new, (st.st_atime, st.st_mtime))        # a move is not an append (wrap receipt 6a)
    if old.read_bytes() == raw:
        _write(old, stub_text(name), newline)
    else:                                            # written in between: keep both, say so
        return (f"[to the agent] {old} changed while it was being moved to {new}; both are kept. "
                "Merge by hand.")
    return f"[to the agent] Moved {old} to {new} (B164); the old path is now a pointer to it."


def write_stub(name: str) -> str:
    old = old_path(name)
    _write(old, stub_text(name))
    return f"{old} is now a pointer to {logs_dir() / name}"


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "--stub" and args[1] in NAMES:
        print(write_stub(args[1]))
    elif args == ["--migrate"]:
        for n in NAMES:
            print(migrate(n) or f"{n}: nothing to move")
    else:
        print("usage: global_logs.py --migrate | --stub MISTAKES.md|CREDENTIALS.md", file=sys.stderr)
        sys.exit(2)

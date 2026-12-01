#!/usr/bin/env python3
"""Prepend one entry to `~/.claude/logs/MISTAKES.md`, so no agent has to read the file to log a mistake.

    sh "<root>/hooks/run.sh" tools/log_mistake.py --repo <name> --who <category> \\
        --what "<what went wrong>" [--lesson "<what changes next time>"] \\
        [--date YYYY-MM-DD] [--machine <id>]

Prints the heading line it wrote and nothing else. A bad `--who`, an empty `--what` or `--repo`,
or a malformed `--date` exits 2 with a one-line reason on stderr and writes nothing.

WHY THIS EXISTS (B139). Agents kept running `head -30 ~/.claude/MISTAKES.md` before adding an
entry, to learn the format and to find the top. That costs tokens every time and, where reads
outside the working directory are blocked, a permission prompt that holds the run up. Where WRITES
outside it are blocked instead, the Edit tool cannot change the file at all, so `/cairn:wrap`
step 6a's "append at the TOP" had no route left but a shell write. One call with the text as
arguments removes both: the agent never reads the file, and the write goes through Python.

WHAT IT WRITES. Newest first, directly above the first existing `## ` entry, outside any fenced
block (the plugin's own header carries a fenced `## YYYY-MM-DD ...` example, which is not an
entry). With no entry yet, the new one goes at the end, after the header. A missing file is
created with the header `hooks/ensure_mistakes_file.py` writes on a fresh machine, imported here,
never copied:

    ## 2026-11-27 -- <repo> -- <category>
    <what, one line> **Lesson:** <lesson, one line> (machine: <id>)

One blank line before the heading, the body directly under it, one blank line after. Newlines
inside `--what` and `--lesson` are folded to spaces, because an entry is one paragraph on one
line. `**Lesson:**` is left out when `--lesson` is not given (older entries vary that way too),
and the machine suffix only appears when `--machine` is passed.

CATEGORIES. Read from the file's own `Categories:` paragraph (the bold names in it), so a file
whose owner renamed a category keeps using its own name. `agent`, `user` and `process` are always
accepted. When the file declares exactly one name besides `agent` and `process`, `--who user` is
written as that name, so the generic word and the file's own word land the same way. Anything
else is refused rather than guessed.

CONCURRENT WRITERS. The file is read, the new text built, then re-read immediately before the
write; if another session changed it in between, the entry is rebuilt on the fresh text (up to a
few times). The write itself goes to a temp file in the same folder and is moved over the target
with `os.replace`, so a reader never sees half a file. A narrow window between the last re-read
and the replace remains; two sessions logging in the same millisecond is accepted as rare.

Honours `CLAUDE_CONFIG_DIR` (default `~/.claude`) through `hooks/global_logs.py`, which every
reader and writer of the file shares. Keeps
the file's line endings (CRLF stays CRLF) and a UTF-8 BOM if it has one.
"""
import argparse
import datetime
import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "hooks"))

import ensure_mistakes_file                                   # noqa: E402
import global_logs                                            # noqa: E402

FILENAME = "MISTAKES.md"
BASE_CATEGORIES = ("agent", "user", "process")
_BOLD = re.compile(r"\*\*([A-Za-z][A-Za-z0-9_-]*)\*\*")
_FENCE = re.compile(r"^\s{0,3}(```|~~~)")
_BOM = chr(0xFEFF)                         # spelled out: a literal BOM here is invisible
_RETRIES = 5


class UsageError(Exception):
    """A bad argument. The message is the one line printed to stderr."""


def config_dir() -> Path:
    return global_logs.config_dir()


def target_path() -> Path:
    """`<config>/logs/MISTAKES.md` (B164). Never the old `<config>/MISTAKES.md`: that is a
    pointer stub from v1.81.0, and an entry written there waits for the next session start."""
    return global_logs.mistakes_path()


def _one_line(text: str) -> str:
    return " ".join((text or "").split())


def declared_categories(text: str) -> list:
    """Bold names in the `Categories:` paragraph (that line through the next blank line), lowercased."""
    names, inside = [], False
    for line in text.splitlines():
        if not inside and line.lstrip().startswith("Categories:"):
            inside = True
        elif inside and not line.strip():
            break
        if inside:
            for name in _BOLD.findall(line):
                if name.lower() not in names:
                    names.append(name.lower())
    return names


def resolve_category(who: str, text: str) -> str:
    """The category to write for WHO, given the file's text. Raises UsageError if unknown."""
    who = (who or "").strip().lower()
    declared = declared_categories(text)
    custom = [n for n in declared if n not in ("agent", "process")]
    if who == "user" and len(custom) == 1:
        return custom[0]
    if who in BASE_CATEGORIES or who in declared:
        return who
    allowed = sorted(set(BASE_CATEGORIES) | set(declared))
    raise UsageError("unknown --who %r: use one of %s" % (who, ", ".join(allowed)))


def build_entry(date: str, repo: str, category: str, what: str,
                lesson: str = "", machine: str = "") -> tuple:
    """(heading, entry lines) for one entry, every field already validated."""
    heading = "## %s -- %s -- %s" % (date, repo, category)
    body = what
    if lesson:
        body += " **Lesson:** " + lesson
    if machine:
        body += " (machine: %s)" % machine
    return heading, [heading, body]


def _first_entry_index(lines: list):
    """Index of the first `## ` line outside a fenced block, or None."""
    fence = None
    for i, line in enumerate(lines):
        m = _FENCE.match(line)
        if m:
            marker = m.group(1)
            if fence is None:
                fence = marker
            elif marker == fence:
                fence = None
            continue
        if fence is None and line.startswith("## "):
            return i
    return None


def insert_entry(text: str, entry: list) -> str:
    """TEXT (newline-normalised to \\n, no BOM) with ENTRY prepended above the first entry."""
    lines = text.split("\n")
    at = _first_entry_index(lines)
    if at is None:
        while lines and lines[-1] == "":
            lines.pop()
        out = lines + ([""] if lines else []) + entry + [""]
        return "\n".join(out)
    head = lines[:at]
    while head and head[-1] == "":
        head.pop()
    out = head + ([""] if head else []) + entry + [""] + lines[at:]
    return "\n".join(out)


def _read(path: Path):
    """(text with \\n newlines, newline style, had BOM), or None if the file does not exist."""
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return None
    text = raw.decode("utf-8")
    bom = text.startswith(_BOM)
    if bom:
        text = text[1:]
    newline = "\r\n" if "\r\n" in text else "\n"
    return text.replace("\r\n", "\n"), newline, bom


def _write_atomic(path: Path, text: str, newline: str, bom: bool) -> None:
    data = (_BOM if bom else "") + (text.replace("\n", "\r\n") if newline == "\r\n" else text)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".mistakes-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data.encode("utf-8"))
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def log(repo: str, who: str, what: str, lesson: str = "", date: str = "",
        machine: str = "", path: Path = None) -> str:
    """Prepend one entry and return its heading line. Raises UsageError on a bad argument."""
    repo, what, lesson, machine = (_one_line(repo), _one_line(what),
                                   _one_line(lesson), _one_line(machine))
    if not what:
        raise UsageError("--what is empty: say what went wrong")
    if not repo:
        raise UsageError("--repo is empty: name the project the mistake happened in")
    if date:
        try:
            # normalised, so `2026-1-5` (which strptime accepts) is written as `2026-01-05`
            date = datetime.datetime.strptime(date.strip(), "%Y-%m-%d").date().isoformat()
        except ValueError:
            raise UsageError("--date %r is not YYYY-MM-DD" % date)
    else:
        date = datetime.date.today().isoformat()
    path = path or target_path()

    for _ in range(_RETRIES):
        current = _read(path)
        if current is None:
            text, newline, bom = ensure_mistakes_file.HEADER, "\n", False
        else:
            text, newline, bom = current
        category = resolve_category(who, text)
        heading, entry = build_entry(date, repo, category, what, lesson, machine)
        new_text = insert_entry(text, entry)
        if _read(path) == current:          # nobody wrote in between: commit it
            _write_atomic(path, new_text, newline, bom)
            return heading
    raise RuntimeError("%s kept changing while this entry was written; not written" % path)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Prepend one entry to MISTAKES.md.")
    p.add_argument("--repo", required=True)
    p.add_argument("--who", required=True)
    p.add_argument("--what", required=True)
    p.add_argument("--lesson", default="")
    p.add_argument("--date", default="")
    p.add_argument("--machine", default="")
    args = p.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    try:
        heading = log(args.repo, args.who, args.what, args.lesson, args.date, args.machine)
    except UsageError as exc:
        print("log_mistake: %s" % exc, file=sys.stderr)
        return 2
    except Exception as exc:
        print("log_mistake: not written: %s" % exc, file=sys.stderr)
        return 1
    print(heading)
    return 0


if __name__ == "__main__":
    sys.exit(main())

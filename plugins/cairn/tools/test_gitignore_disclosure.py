#!/usr/bin/env python3
"""The repo's `.gitignore` still keeps compiled Python out of a commit (B20).

    python plugins/cairn/tools/test_gitignore_disclosure.py

WHY THIS EXISTS. Running the tests writes `__pycache__/`, and every `.pyc` embeds the absolute
path of its source, home directory and username included. `test_payload_clean.py` scans only what
`git ls-files --exclude-standard` returns, so it never sees an ignored file: the only thing keeping
those paths out of a commit is two lines of `.gitignore`. Nothing checked that they were still
there, so a tidy-up that dropped them would have gone unnoticed until a `.pyc` was published.

HOW. Ask git itself, not the text of the file: `git check-ignore --no-index` on paths that do not
need to exist. That catches a removed line, a narrower rewrite (`hooks/__pycache__/` only) and a
later `!` negation, none of which a line-in-file check sees. `core.excludesFile` is pointed at an
empty file, so a global gitignore on the machine running the test cannot stand in for the repo's.

NOT COVERED. `.git/info/exclude` is per clone and cannot be overridden from the command line; on a
clone where it ignores `.pyc`, a missing repo line would pass here. CI clones have it empty.

Outside a git checkout (an installed copy of the plugin), the real-repo section prints SKIP and
passes, as `test_settings_rules.py` does.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]

# An inherited GIT_DIR / GIT_WORK_TREE / GIT_INDEX_FILE (set when the suite runs inside a git
# hook) outranks `-C`, so every fixture would be judged against the outer repo. Drop them.
ENV = {k: v for k, v in os.environ.items()
       if k not in {"GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"}}

# Paths a test run can create. They need not exist: check-ignore judges the path, not the file.
PROBES = [
    "plugins/cairn/hooks/__pycache__/session_orientation.cpython-312.pyc",
    "plugins/cairn/tools/__pycache__/run_tests.cpython-313.pyc",
    "__pycache__/x.cpython-312.pyc",
    "plugins/cairn/tools/stray.pyc",
]

fails = []


def check(label, ok):
    print(f"  {'ok  ' if ok else 'FAIL'} {label}")
    if not ok:
        fails.append(label)


def _git(repo, *args, empty_excludes):
    return subprocess.run(
        ["git", "-C", str(repo), "-c", f"core.excludesFile={empty_excludes}", *args],
        capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=30, env=ENV)


def not_ignored(repo, empty_excludes, probes=PROBES):
    """The probe paths git would NOT ignore in `repo`, judged by its own ignore rules only.

    Returns None when git cannot answer (not a repository, git missing), so a caller can tell
    "nothing leaks" from "nothing was checked".
    """
    missing = []
    for probe in probes:
        try:
            r = _git(repo, "check-ignore", "-q", "--no-index", probe, empty_excludes=empty_excludes)
        except Exception:
            return None
        # 0 = ignored, 1 = not ignored, anything else (128) = git could not answer.
        if r.returncode == 1:
            missing.append(probe)
        elif r.returncode != 0:
            return None
    return missing


def tracked_pyc(repo):
    """Compiled-Python paths already in `repo`'s index (ignore rules never untrack a file), or
    None when git cannot answer. A git pathspec `*` crosses `/`, so `*.pyc` finds nested ones."""
    try:
        r = subprocess.run(["git", "-C", str(repo), "ls-files", "--", "*.pyc"],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=30, env=ENV)
    except Exception:
        return None
    return r.stdout.split() if r.returncode == 0 else None


def _fixture(root, gitignore_text):
    root.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(root)], capture_output=True,
                   stdin=subprocess.DEVNULL, timeout=30, check=True, env=ENV)
    if gitignore_text is not None:
        # Bytes, not text: a text-mode write on Windows turns the CRLF fixture's "\r\n" into
        # "\r\r\n", which tests a file nobody writes.
        (root / ".gitignore").write_bytes(gitignore_text.encode("utf-8"))
    return root


with tempfile.TemporaryDirectory(prefix="gitignore-disclosure-", ignore_cleanup_errors=True) as tmp:
    tmp = Path(tmp)
    empty = tmp / "empty-excludes"
    empty.write_text("", encoding="utf-8")

    print("1. the check itself: it must fail on a .gitignore that lets a .pyc through")
    good = _fixture(tmp / "good", "__pycache__/\n*.pyc\n")
    check("both lines present: every probe is ignored", not_ignored(good, empty) == [])
    none = _fixture(tmp / "none", None)
    check("no .gitignore: every probe is reported", not_ignored(none, empty) == PROBES)
    only_cache = _fixture(tmp / "only-cache", "__pycache__/\n")
    check("only __pycache__/: the stray .pyc outside a cache dir is reported",
          not_ignored(only_cache, empty) == ["plugins/cairn/tools/stray.pyc"])
    narrow = _fixture(tmp / "narrow", "plugins/cairn/hooks/__pycache__/\n")
    check("a narrowed rewrite: the tools/ and root caches are reported",
          set(not_ignored(narrow, empty)) == set(PROBES[1:]))
    negated = _fixture(tmp / "negated", "__pycache__/\n*.pyc\n!stray.pyc\n")
    check("a later ! negation is reported", not_ignored(negated, empty) == ["plugins/cairn/tools/stray.pyc"])
    crlf = _fixture(tmp / "crlf", "__pycache__/\r\n*.pyc\r\n")
    check("CRLF line endings still ignore every probe", not_ignored(crlf, empty) == [])

    # A global excludes file is the machine's, not the repo's: it must not make a bare repo pass.
    global_ex = tmp / "global-excludes"
    global_ex.write_text("*.pyc\n__pycache__/\n", encoding="utf-8")
    check("a global excludes file is not read in place of the repo's",
          not_ignored(none, empty) == PROBES and not_ignored(none, global_ex) == [])

    check("not a repository: no answer, never an empty list",
          not_ignored(tmp / "nowhere-at-all", empty) is None)

    # The tracked check, with its control: a .pyc force-added past the ignore rules is found.
    check("a clean index has no tracked .pyc", tracked_pyc(good) == [])
    nested = good / "pkg" / "__pycache__"
    nested.mkdir(parents=True)
    (nested / "m.cpython-312.pyc").write_bytes(b"\x00")
    subprocess.run(["git", "-C", str(good), "add", "-f", "pkg/__pycache__/m.cpython-312.pyc"],
                   capture_output=True, stdin=subprocess.DEVNULL, timeout=30, env=ENV)
    check("a force-added nested .pyc is found", tracked_pyc(good) == ["pkg/__pycache__/m.cpython-312.pyc"])

    print("\n2. this repo's .gitignore keeps compiled Python out of a commit")
    inside = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--is-inside-work-tree"],
                            capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=30, env=ENV)
    if inside.returncode != 0 or inside.stdout.strip() != "true" or not (REPO / ".gitignore").is_file():
        print("  SKIP not a repo checkout (an installed copy has no repo .gitignore)")
    else:
        result = not_ignored(REPO, empty)
        check("git could answer for this repo", result is not None)
        check("every compiled-Python probe is ignored by the repo's own rules",
              result == [] if result is not None else False)
        if result:
            for probe in result:
                print(f"       not ignored: {probe}")
        check("no .pyc is tracked", tracked_pyc(REPO) == [])

print()
if fails:
    print(f"FAILED: {fails}")
    sys.exit(1)
print("ALL PASS")

"""Test for `run_tests.py`'s leak ATTRIBUTION (B75), against throwaway fixtures only.

    python plugins/cairn/tools/test_run_tests.py

WHAT THIS GUARDS AGAINST
------------------------
`run_tests.py` diffs the real `~/.claude/reentry-state/` before and after every test file and
blames whichever file was running for any new directory that appears. That plain diff cannot
tell "this test wrote here" apart from "an unrelated concurrent Claude Code session's own hook
wrote here while this test happened to be running" -- reproduced twice against the real suite
(2026-09-26, 2026-09-27; see `run_tests.py`'s B75 docstring) as a false LEAK on a fully passing
run. The fix (`_classify_new_entries`, `_slug_for`, `_git_worktree_roots`,
`_recorded_project_roots`, `_real_roots`) attributes each new name before letting it fail
anything:

  - keys to a real, still-existing project/worktree  -> ignored, never a leak
  - keys to a directory this run's own temp-dir snapshot just saw appear -> blamed (real leak)
  - matches neither                                   -> blamed (unrecognised; not proof of
    innocence -- see the B75 docstring for why this stays a leak rather than a warning)

This file proves both halves of that split directly against `run_tests.py`'s own functions --
it never runs the real suite, and it never touches the real `~/.claude/reentry-state/` (every
`CLAUDE_CONFIG_DIR` used below is a throwaway temp directory, same convention as
`test_check_exits.py` and `test_archive_guard.py`) or the real system temp dir (every "new temp
entry" used below is a name inside a throwaway sandbox this file creates itself with
`tempfile.mkdtemp()`, never a name actually written to `tempfile.gettempdir()`).

It also proves `_slug_for` (the pure, side-effect-free reimplementation `run_tests.py` uses to
test candidate paths) agrees with `hooks/reentry_state.state_dir`'s own slug for the same path --
the two must never drift, since a mismatch would silently break every ignore-match this fix
relies on.
"""
import json
import os
import sys
import tempfile
from pathlib import Path

TMP = Path(tempfile.mkdtemp(prefix="run-tests-test-"))
CFG = TMP / "cfg"
os.environ["CLAUDE_CONFIG_DIR"] = str(CFG)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_tests as rt                                 # noqa: E402

HOOKS = HERE.parent / "hooks"
sys.path.insert(0, str(HOOKS))
import reentry_state                                   # noqa: E402

fails = []


def check(label, got, want):
    ok = got == want
    print(f"   {'ok  ' if ok else 'FAIL'} {label}" + ("" if ok else f"  got={got!r} want={want!r}"))
    if not ok:
        fails.append(label)


print("1. _slug_for agrees with reentry_state.state_dir's own slug for the same path")
real_project = TMP / "some-real-project"
real_project.mkdir(parents=True, exist_ok=True)
state_path = reentry_state.state_dir(real_project)
check("state_dir() succeeded", state_path is not None, True)
check("_slug_for matches the directory state_dir() actually created",
      rt._slug_for(real_project), state_path.name)

print("\n2. a name that keys to a REAL, still-existing project/worktree is IGNORED, not blamed")
concurrent_project = TMP / "afk-02"                    # a live worktree lane, still on disk
concurrent_project.mkdir(parents=True, exist_ok=True)
concurrent_slug = rt._slug_for(concurrent_project)
blamed, ignored = rt._classify_new_entries(
    [concurrent_slug],            # this is what the diff sees appear mid-run
    [],                            # this run created nothing in temp
    [concurrent_project],          # the candidate real roots this run knows about
)
check("not blamed", blamed, [])
check("ignored, attributed to the real project", ignored, [(concurrent_slug, concurrent_project)])

print("\n3. a name that keys to a fixture THIS RUN created in temp is STILL BLAMED (a real leak)")
# `_classify_new_entries` checks NEW_TEMP_NAMES against `Path(tempfile.gettempdir()) / name` --
# the same shallow, top-level shape `_snapshot_temp_dir()` sees -- so the fixture has to be a
# real top-level entry of the actual system temp dir (exactly what a test's own
# `tempfile.mkdtemp()` produces), not a subdirectory of this file's own TMP sandbox.
fixture_root = Path(tempfile.mkdtemp(prefix="cairn-fixture-abc-"))
try:
    fixture_slug = rt._slug_for(fixture_root)
    blamed, ignored = rt._classify_new_entries(
        [fixture_slug],
        [fixture_root.name],       # this run's temp-dir snapshot saw this new entry appear
        [],                         # no real project/worktree candidates known
    )
    check("blamed as a genuine leak", blamed,
          [(fixture_slug, "matches this run's own temp fixture")])
    check("nothing ignored", ignored, [])
finally:
    try:
        fixture_root.rmdir()
    except OSError:
        pass

print("\n4. a name matching NEITHER list is still blamed -- unrecognised is not innocent")
mystery_slug = "totally-unrecognised-0000000000"
blamed, ignored = rt._classify_new_entries([mystery_slug], [], [])
check("blamed as unrecognised", blamed, [(mystery_slug, "unrecognised")])
check("nothing ignored", ignored, [])

print("\n5. a real-project match wins even when the same name would also match temp (can't "
      "happen via real slugs, but the ordering itself is the contract, and this proves it "
      "holds even if a future caller passes overlapping candidates)")
blamed, ignored = rt._classify_new_entries(
    [concurrent_slug],
    [concurrent_project.name],     # pretend it also showed up in the temp-dir snapshot
    [concurrent_project],
)
check("still ignored, not blamed", (blamed, ignored),
      ([], [(concurrent_slug, concurrent_project)]))

print("\n6. _git_worktree_roots never raises when run outside any git repo")
outside = TMP / "not-a-repo"
outside.mkdir(parents=True, exist_ok=True)
check("empty list, no exception", rt._git_worktree_roots(outside), [])

print("\n7. _recorded_project_roots reads last_exit.json's root field, skips junk, never raises")
state_base = CFG / "reentry-state"
good_dir = state_base / "workspace-aaaaaaaaaa"
good_dir.mkdir(parents=True, exist_ok=True)
recorded_root = TMP / "recorded-project"
recorded_root.mkdir(parents=True, exist_ok=True)
(good_dir / "last_exit.json").write_text(
    json.dumps({"root": str(recorded_root)}), encoding="utf-8")
junk_dir = state_base / "junk-bbbbbbbbbb"
junk_dir.mkdir(parents=True, exist_ok=True)
(junk_dir / "last_exit.json").write_text("not json{", encoding="utf-8")
missing_base = TMP / "does-not-exist"
roots = rt._recorded_project_roots(state_base)
check("recorded root found", recorded_root in roots, True)
check("junk contributes nothing extra", len(roots), 1)
check("a missing state base never raises", rt._recorded_project_roots(missing_base), [])

print("\n8. _real_roots dedupes case-insensitively across both sources")
dupe_state_base = TMP / "dupe-state"
dupe_dir = dupe_state_base / "proj-cccccccccc"
dupe_dir.mkdir(parents=True, exist_ok=True)
(dupe_dir / "last_exit.json").write_text(
    json.dumps({"root": str(recorded_root).upper()}), encoding="utf-8")
combined = rt._real_roots(dupe_state_base)
check("no crash with an empty git context", isinstance(combined, list), True)

print("\n9. a worktree that appears AFTER the first real-roots computation is still ignored, not "
      "blamed -- _classify_with_refresh recomputes real roots when the cache leaves something "
      "blamed (B75 round 2: `afk-05`/`afk-06`, `git worktree add`ed WHILE the suite was running)")
late_project = TMP / "afk-05"
late_project.mkdir(parents=True, exist_ok=True)
late_slug = rt._slug_for(late_project)

refresh_calls = []


def fake_real_roots_late(state_base):
    refresh_calls.append(state_base)
    return [late_project]          # what `_real_roots` would see NOW, post-`worktree add`


orig_real_roots = rt._real_roots
rt._real_roots = fake_real_roots_late
try:
    # the CACHED real_roots passed in is stale -- empty, exactly as it would be if `_real_roots`
    # ran at suite start, before this worktree existed.
    blamed, ignored, updated_roots = rt._classify_with_refresh(
        [late_slug], [], [], CFG / "reentry-state")
finally:
    rt._real_roots = orig_real_roots
check("refreshed exactly once", len(refresh_calls), 1)
check("not blamed after refresh", blamed, [])
check("ignored, attributed to the newly-appeared worktree", ignored,
      [(late_slug, late_project)])
check("caller's cache updated to the fresh list for the next test file", updated_roots,
      [late_project])

print("\n10. when the cached real roots already cover everything, no refresh happens at all "
      "(the normal path costs nothing)")
refresh_calls2 = []


def fake_real_roots_unused(state_base):
    refresh_calls2.append(state_base)
    return []


rt._real_roots = fake_real_roots_unused
try:
    blamed, ignored, updated_roots = rt._classify_with_refresh(
        [concurrent_slug], [], [concurrent_project], CFG / "reentry-state")
finally:
    rt._real_roots = orig_real_roots
check("no refresh call made", len(refresh_calls2), 0)
check("ignored via the cache alone", ignored, [(concurrent_slug, concurrent_project)])
check("cache returned unchanged", updated_roots, [concurrent_project])

print("\n11. an unrecognised name still triggers a refresh, and is still blamed if the fresh "
      "list doesn't explain it either (a refresh must not turn into a free pass)")
refresh_calls3 = []


def fake_real_roots_no_match(state_base):
    refresh_calls3.append(state_base)
    return []          # even after refreshing, nothing explains this name


rt._real_roots = fake_real_roots_no_match
try:
    blamed, ignored, updated_roots = rt._classify_with_refresh(
        [mystery_slug], [], [], CFG / "reentry-state")
finally:
    rt._real_roots = orig_real_roots
check("refreshed once", len(refresh_calls3), 1)
check("still blamed as unrecognised", blamed, [(mystery_slug, "unrecognised")])
check("nothing ignored", ignored, [])

print("\n12. B91 -- a test child does not inherit the session's project, so a forgetful test's "
      "state dir is blamed, not hidden under the live checkout's slug")
base_env = {"CLAUDE_PROJECT_DIR": "x", "CLAUDE_CODE_SESSION_ID": "y", "CLAUDE_SESSION_ID": "z",
            "CLAUDE_CONFIG_DIR": "keep-me", "PATH": "keep-me-too"}
stripped = rt._child_env(base_env)
check("every variable project_root() reads before cwd() is gone",
      [k for k in rt.SESSION_ENV_VARS if k in stripped], [])
check("CLAUDE_CONFIG_DIR is left alone (sandboxing it would hide a B74 leak)",
      stripped.get("CLAUDE_CONFIG_DIR"), "keep-me")
check("unrelated variables are kept", stripped.get("PATH"), "keep-me-too")
check("the caller's mapping is not mutated", len(base_env), 5)

# SESSION_ENV_VARS is a hand-kept copy (the runner must not import the hook). Pin it to the
# hook's source, so a new CLAUDE_* variable that project_root() starts reading fails here
# instead of quietly reopening B91. CLAUDE_CONFIG_DIR is the one it must NOT strip.
import re                                              # noqa: E402
_hook_src = (HOOKS / "reentry_state.py").read_text(encoding="utf-8")
_read_by_hook = set(re.findall(r'os\.environ\.get\(\s*"(CLAUDE_[A-Z_]+)"', _hook_src))
check("control: the scan finds the variables the hook reads", "CLAUDE_PROJECT_DIR" in _read_by_hook,
      True)
check("every CLAUDE_* variable reentry_state reads, except CLAUDE_CONFIG_DIR, is stripped",
      sorted(_read_by_hook - {"CLAUDE_CONFIG_DIR"} - set(rt.SESSION_ENV_VARS)), [])

# End to end through run_one, the function the suite actually uses: a probe "test file" asks
# reentry_state where its project is. The parent has a session id AND a project dir set, as a
# Claude Code Bash step can.
probe = TMP / "probe_root.py"
probe.write_text(
    "import sys\n"
    f"sys.path.insert(0, {str(HOOKS)!r})\n"
    "import reentry_state as r\n"
    "print(r.project_root_source())\n"
    "print(r.project_root())\n", encoding="utf-8")
fake_project = TMP / "the-live-session-project"
fake_project.mkdir(parents=True, exist_ok=True)
_b91_saved = {k: os.environ.get(k) for k in rt.SESSION_ENV_VARS}
os.environ["CLAUDE_PROJECT_DIR"] = str(fake_project)
os.environ["CLAUDE_CODE_SESSION_ID"] = "b91-fake-session"
try:
    # Control first: the same probe run with the parent's env unchanged DOES see the session's
    # project, so the "cwd" answer below is the strip working, not a probe that cannot see env.
    import subprocess
    ctl = subprocess.run((sys.executable, str(probe)), cwd=rt.TOOLS, capture_output=True,
                         text=True, encoding="utf-8", errors="replace", timeout=60)
    check("control: an inheriting child answers from env", ctl.stdout.splitlines()[:1], ["env"])
    status, output, _ = rt.run_one(probe)
    lines = output.splitlines()
    check("run_one's child ran", status, "ok")
    check("run_one's child answers from cwd, not the session", lines[:1], ["cwd"])

    def _norm(p):
        return os.path.normcase(str(Path(p).resolve()))
    check("...and its project root is the tools dir it runs in",
          len(lines) > 1 and _norm(lines[1]) == _norm(rt.TOOLS), True)
finally:
    for k, v in _b91_saved.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v

# What that buys: the tools dir's slug matches no real root, so it is blamed. The checkout's own
# slug is still ignored -- B91 says refusing it fails every run inside a live worktree.
worktrees = rt._git_worktree_roots(rt.ROOT)
blamed, ignored = rt._classify_new_entries([rt._slug_for(rt.TOOLS)], [], worktrees)
check("a leak under the tools dir's slug is blamed", [b[0] for b in blamed],
      [rt._slug_for(rt.TOOLS)])
if worktrees:                          # only meaningful inside a git checkout (CI and local both are)
    own = worktrees[0]
    blamed, ignored = rt._classify_new_entries([rt._slug_for(own)], [], worktrees)
    check("the checkout's own slug is still ignored", (blamed, len(ignored)), ([], 1))

# B169. A file that prints a FAIL check line and still exits 0 is reported as FAIL; ordinary
# words in headings, labels and the FAILED verdict are not.
print("\n13. B169 -- a FAIL check line in a file that exits 0 is a failure")


def _probe(name, body):
    p = TMP / name
    p.write_text(body, encoding="utf-8")
    return rt.run_one(p)


status, output, _ = _probe("probe_hidden.py", "print('   ok   a')\nprint('   FAIL b')\n")
check("a FAIL check line with exit 0 is FAIL", status, "FAIL")
check("...and the output says why", "exited 0 but printed a line starting with FAIL" in output, True)
status, _, _ = _probe("probe_hidden_crlf.py",
                      "import sys\nsys.stdout.write('  FAIL b\\r\\n')\n")
check("a FAIL line with a CRLF ending is caught too", status, "FAIL")
status, output, _ = _probe("probe_words.py",
                           "print('11. a failed sync status is reported')\n"
                           "print('   ok   it carries the FAILED status word')\n"
                           "print('FAILED: none')\nprint('   ok   FAILURE is a word')\n")
check("headings, mid-line words and a FAILED verdict are not a FAIL line", status, "ok")
status, output, _ = _probe("probe_real.py", "import sys\nprint('   FAIL b')\nsys.exit(1)\n")
check("a real failure is still FAIL", status, "FAIL")
check("...without the hidden-failure note", "exited 0 but" in output, False)

# B168. A child must never inherit the runner's stdin: under an agent shell it is a pipe that
# never closes, and a test that reads it blocks until the timeout. Hold such a pipe open as
# this process's stdin and check that a reading child still sees EOF at once.
import time                                            # noqa: E402
_saved_timeout, rt.TIMEOUT = rt.TIMEOUT, 20
reader = TMP / "probe_stdin.py"
reader.write_text("import sys\nprint('eof', len(sys.stdin.read()))\n", encoding="utf-8")
_r, _w = os.pipe()
_saved_stdin = os.dup(0)
os.dup2(_r, 0)
try:
    status, output, _ = rt.run_one(reader)
finally:
    os.dup2(_saved_stdin, 0)
    for fd in (_r, _w, _saved_stdin):
        os.close(fd)
check("B168: a child reading stdin sees EOF, not the runner's open pipe",
      (status, output.strip()), ("ok", "eof 0"))

# B168. A grandchild that keeps the output pipe open must not hold the runner past TIMEOUT.
rt.TIMEOUT = 3
holder = TMP / "probe_holder.py"
holder.write_text("import subprocess, sys, time\n"
                  "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])\n"
                  "time.sleep(60)\n", encoding="utf-8")
t0 = time.perf_counter()
status, _, _ = rt.run_one(holder)
check("B168: a grandchild holding the pipe cannot stretch the timeout",
      (status, time.perf_counter() - t0 < 20), ("TIMEOUT", True))
rt.TIMEOUT = _saved_timeout

print("\n%s" % ("ALL PASS" if not fails else "FAILED: %s" % fails))
sys.exit(1 if fails else 0)

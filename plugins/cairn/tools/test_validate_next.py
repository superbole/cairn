#!/usr/bin/env python3
"""Test for `validate_next.py` (B36), against throwaway fixtures only.

    python plugins/cairn/tools/test_validate_next.py

WHY FIXTURES, NOT THE REAL PORTFOLIO
-------------------------------------
`validate_next.py` was written and tuned against real `NEXT.md` files under `~/Projects` (see the
dossier for the actual, pasted output) -- that is where the two regressions below were CAUGHT,
not where they are guarded. A test that read those files would be non-deterministic (today's
result depends on whatever anyone last wrote in nine other repos) and would stop protecting
anything the day someone fixes those files by hand. So every case here builds its own throwaway
`NEXT.md` under a temp directory.

TWO REAL REGRESSIONS THIS FILE EXISTS TO PIN DOWN
---------------------------------------------------
1. `session_orientation._split_next` truncates the Queue at `MAX_NEXT_LINES` (24) for its own,
   correct reason (SessionStart shows one screen) -- and this repo's own 5-item Queue runs past
   that, so calling it unmodified silently validated only the first two items. Section 3 below
   pins the fix (`_split_next_full`, which lifts the cap for the duration of one call).
2. `backlog_file._ATTEND_RE`'s tail assertion requires `·` or end-of-line after the mode --
   true almost everywhere, false in `workspace`'s own `NEXT.md`, whose "portfolio meta" queue
   lines put `` `HITL/Auto` — brief: ... `` right after the mode with an em-dash, no `·`.
   Unmodified, this reported "missing attendance/mode" on all five of that file's real, correct
   items. Section 4 pins the em-dash fix.

Also covers the missing-field/contradiction findings themselves (the actual point of B36), the
`check after` must-be-last rule, and that an unrecognised flag stops in argparse rather than
falling through to checking the default project (the same regression class `test_sync_flags.py`
and `test_check_exits.py` already guard -- see `tools/test_sync_flags.py`'s own docstring for the
incident).

SECTIONS 14-20 (B79 / B81) -- added by the lane-C validate/banner pass, 2026-09-06
------------------------------------------------------------------------------------
14-15 pin `check_duplicate_ids` (B79): two entries sharing a `Wn` or `Dn` are reported by name,
never silently merged or resolved. 16-20 pin B81's addition to `session_orientation.py`'s
`_divergence_warning` -- the banner now names NEXT.md/BACKLOG.md/CHANGELOG.md specifically when
the commits making up a divergence touch one of them, using real throwaway git fixtures (a bare
`origin` plus clones, same pattern as `test_repo_sweep.py`/`test_empty_queue_diverged.py`; no
network, no real checkout). This file is the only place lane C could unit-test that change --
`test_empty_queue_diverged.py`, the existing integration test for the same function, belongs to a
different lane in this batch -- so it exercises `session_orientation._divergence_warning` and
`._numbering_hazard_files` directly via `vn.so`, per the batch's own hard rule to prove the
changed path fails soft: a missing root (19), a root that exists but is not a git repository at
all -- the practical Windows stand-in for "unreadable", since simulating a permission-denied file
is not reliable on this machine (19), and a repo with no `origin` at all (18).
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import validate_next as vn                              # noqa: E402


def _git(cwd, *args):
    r = subprocess.run(("git", *args), cwd=cwd, capture_output=True, text=True,
                       env={"GIT_TERMINAL_PROMPT": "0", **os.environ})
    if r.returncode != 0:
        raise RuntimeError(f"git {args} failed in {cwd}: {r.stderr}")
    return r.stdout.strip()


def _make_bare(base, name):
    p = base / name
    _git(base, "init", "--bare", "-q", str(p))
    # Force the branch name regardless of this machine's `init.defaultBranch` -- same reasoning
    # as `test_repo_sweep.py`'s own helper: left to ambient config, a clone of the still-empty
    # bare repo can pick a different default branch than the one later pushes create.
    _git(p, "symbolic-ref", "HEAD", "refs/heads/main")
    return p


def _make_clone(base, origin, name):
    p = base / name
    _git(base, "clone", "-q", str(origin), str(p))
    _git(p, "config", "user.email", "t@t.com")
    _git(p, "config", "user.name", "t")
    return p


def _commit_and_push(repo, fname, content="x"):
    (repo / fname).write_text(content, encoding="utf-8")
    _git(repo, "add", fname)
    _git(repo, "commit", "-q", "-m", f"add {fname}")
    _git(repo, "push", "-q", "origin", "HEAD:main")

fails = []


def check(label, got, want):
    ok = got == want
    print(f"   {'ok  ' if ok else 'FAIL'} {label}" + ("" if ok else f"  got={got!r} want={want!r}"))
    if not ok:
        fails.append(label)


def exits(label, fn, code):
    try:
        fn()
    except SystemExit as e:
        check(label, e.code, code)
        return
    check(label, "no SystemExit", code)


def write(body: str) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="validate-next-"))
    (tmp / "NEXT.md").write_text(body, encoding="utf-8")
    return tmp


def problems_only(lines):
    """Drop the header line `validate()` returns; keep just the `  - ...` findings."""
    return [ln[4:] for ln in lines if ln.startswith("  - ")]


print("1. no NEXT.md here -- nothing to check, and that is success, not a gap")
tmp_empty = Path(tempfile.mkdtemp(prefix="validate-next-empty-"))
ok, lines, counts = vn.validate(tmp_empty)
check("ok", ok, True)
check("says so", "nothing to check" in lines[0], True)
check("no counts for a file that doesn't exist", counts, {})

print("\n2. a clean file, real convention on both lists (queue bare, watch backticked)")
CLEAN = """# NEXT — fixture

## Queue

1. **First item** — Opus 5 · high · HITL/Plan
   Brief: none.
2. **Second item** — Sonnet 5 · medium · AFK/Auto

## Watching

**W1. A watch** — `Sonnet 5` · effort `medium` · `AFK/Auto` · added `2026-08-01` · check after `2026-09-01`

---
footer line, ignored
"""
ok, lines, counts = vn.validate(write(CLEAN))
check("clean file: ok", ok, True)
check("clean file: 2 queue items counted", counts["queue_items"], 2)
check("clean file: 1 watch counted", counts["watches"], 1)
check("clean file: no problems", counts["problems"], 0)

print("\n3. B36's own defect -- a queue item and a watch with NO attendance/mode field at all")
MISSING_ATTEND = """# NEXT — fixture

## Queue

1. **No mode here** — Sonnet 5 · medium

## Watching

**W1. No mode either** — `Opus 5` · effort `high` · added `2026-08-01` · check after `2026-09-01`
"""
ok, lines, counts = vn.validate(write(MISSING_ATTEND))
problems = problems_only(lines)
check("not ok", ok, False)
check("queue item flagged missing attendance/mode",
      any("Queue item 1" in p and "missing attendance/mode" in p for p in problems), True)
check("watch flagged missing attendance/mode",
      any("Watch W1" in p and "missing attendance/mode" in p for p in problems), True)
check("queue item's model/effort are NOT flagged -- they really are present",
      any("Queue item 1" in p and "missing model" in p for p in problems), False)

print("\n4. missing model, missing effort, each reported on its own")
MISSING_MODEL_EFFORT = """# NEXT — fixture

## Queue

1. **No model** — high · HITL/Auto
2. **No effort** — Opus 5 · HITL/Auto
"""
ok, lines, counts = vn.validate(write(MISSING_MODEL_EFFORT))
problems = problems_only(lines)
check("item 1 missing model", any("Queue item 1" in p and "missing model" in p for p in problems), True)
check("item 2 missing effort", any("Queue item 2" in p and "missing effort" in p for p in problems), True)
check("item 1 does not ALSO claim missing effort (it has one)",
      any("Queue item 1" in p and "missing effort" in p for p in problems), False)

print("\n5. the two forbidden contradictions, queue and watch")
CONTRADICTIONS = """# NEXT — fixture

## Queue

1. **Backwards A** — Opus 5 · high · AFK/Plan
2. **Backwards B** — Sonnet 5 · medium · HITL/Bypass

## Watching

**W1. Backwards C** — `Opus 5` · effort `high` · `AFK/Plan` · added `2026-08-01` · check after `2026-09-01`
"""
ok, lines, counts = vn.validate(write(CONTRADICTIONS))
problems = problems_only(lines)
check("AFK/Plan flagged on item 1", any("Queue item 1" in p and "AFK/Plan" in p for p in problems), True)
check("HITL/Bypass flagged on item 2", any("Queue item 2" in p and "HITL/Bypass" in p for p in problems), True)
check("AFK/Plan flagged on the watch", any("Watch W1" in p and "AFK/Plan" in p for p in problems), True)

print("\n6. a watch missing `added`, and one with no parseable `check after`")
WATCH_GAPS = """# NEXT — fixture

## Watching

**W1. No added date** — `Opus 5` · effort `high` · `AFK/Auto` · check after `2026-09-01`
**W2. No check after** — `Opus 5` · effort `high` · `AFK/Auto` · added `2026-08-01`
"""
ok, lines, counts = vn.validate(write(WATCH_GAPS))
problems = problems_only(lines)
check("W1 missing added", any("Watch W1" in p and "missing `added`" in p for p in problems), True)
check("W2 no parseable check after",
      any("Watch W2" in p and "no parseable" in p for p in problems), True)

print("\n7. `check after` must be LAST -- flagged when added comes after it instead")
CHECK_AFTER_ORDER = """# NEXT — fixture

## Watching

**W1. Out of order** — `Opus 5` · effort `high` · `AFK/Auto` · check after `2026-09-01` · added `2026-08-01`
"""
ok, lines, counts = vn.validate(write(CHECK_AFTER_ORDER))
problems = problems_only(lines)
check("flagged as out of order", any("not the LAST field" in p for p in problems), True)

print("\n8. an unrecognised mode is a DIFFERENT complaint from a missing one")
BAD_MODE = """# NEXT — fixture

## Queue

1. **Weird mode** — Opus 5 · high · HITL/Sometimes
"""
ok, lines, counts = vn.validate(write(BAD_MODE))
problems = problems_only(lines)
check("flagged as not recognised, not as missing",
      any("not one of Auto/Manual/Accept Edits/Plan/Bypass" in p for p in problems), True)
check("not ALSO reported as missing", any("missing attendance/mode" in p for p in problems), False)

print("\n9. REGRESSION -- the Queue truncation cap must not hide items past line 24")
many = ["# NEXT — fixture", "", "## Queue", ""]
for i in range(1, 11):
    many.append(f"{i}. **Item {i}** — Sonnet 5 · medium · AFK/Auto")
    many.append(f"   Brief: some note that pads this out on its own continuation line, item {i}.")
    many.append(f"   A second continuation line, so ten items alone clear the old 24-line cap.")
MANY_ITEMS = "\n".join(many) + "\n"
ok, lines, counts = vn.validate(write(MANY_ITEMS))
check("all ten items were actually counted, not truncated at MAX_NEXT_LINES",
      counts["queue_items"], 10)
check("and the file is clean (every one of the ten really is well-formed)", ok, True)

print("\n10. REGRESSION -- workspace's em-dash-after-mode queue convention is NOT a false positive")
EM_DASH_STYLE = """# NEXT — fixture (portfolio meta style)

## Queue

1. **project-x** — some context here — `Sonnet 5` · effort `medium` · `HITL/Auto` — brief: `BACKLOG.md` item 7
"""
ok, lines, counts = vn.validate(write(EM_DASH_STYLE))
check("no false 'missing attendance/mode' on the em-dash-after-mode style", ok, True)
check("one queue item counted", counts["queue_items"], 1)

print("\n11. --json emits parseable structure with the same verdict")
import json                                             # noqa: E402
import io                                                # noqa: E402
import contextlib                                        # noqa: E402

clean_root = write(CLEAN)
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = vn.main(["--json", str(clean_root)])
check("exit 0", rc, 0)
payload = json.loads(buf.getvalue())
check("json ok true", payload["ok"], True)
check("json counts present", payload["queue_items"], 2)

print("\n12. a NEXT.md path handed in directly resolves to its own parent directory")
next_file = clean_root / "NEXT.md"
check("path-to-file resolves like path-to-dir",
      vn._resolve_root(str(next_file)) == vn._resolve_root(str(clean_root)), True)

print("\n13. --help and an unknown flag stop in argparse, before checking anything")
exits("--help exits 0", lambda: vn.main(["--help"]), 0)
exits("-h exits 0", lambda: vn.main(["-h"]), 0)
exits("--bogus-flag exits 2", lambda: vn.main(["--bogus-flag"]), 2)

print("\n14. B79 -- duplicate Wn/Dn ids are reported, naming both titles, never silently merged")
DUPLICATE_IDS = """# NEXT — fixture

## Queue

## Decisions

**D1. First answer needed** — answer: `ask the spec` · added `2026-08-09`
**D1. Second, different, question** — answer: `here` · added `2026-08-20`

## Watching

**W1. First watch** — `Opus 5` · effort `high` · `AFK/Auto` · added `2026-08-01` · check after `2026-09-01`
**W1. Second watch, different trigger** — `Sonnet 5` · effort `medium` · `HITL/Auto` · added `2026-08-05` · check after `2026-09-10`
**W2. Unique, not fighting with anything** — `Opus 5` · effort `high` · `AFK/Auto` · added `2026-08-01` · check after `2026-09-01`
"""
ok, lines, counts = vn.validate(write(DUPLICATE_IDS))
problems = problems_only(lines)
check("not ok", ok, False)
check("W1 duplicate reported once, naming both titles",
      any(p.startswith("Watch id W1 used 2 times") and "First watch" in p and "Second watch" in p
          for p in problems), True)
check("D1 duplicate reported once, naming both titles",
      any(p.startswith("Decision id D1 used 2 times") and "First answer needed" in p
          and "Second, different, question" in p for p in problems), True)
check("W2, the non-duplicate, is not reported as fighting over anything",
      any(p.startswith("Watch id W2") for p in problems), False)
check("counts still count all 2 decisions and 3 watches -- duplicates are reported, not dropped",
      (counts["decisions"], counts["watches"]), (2, 3))

print("\n15. B79 -- no duplicates is still a clean file (regression: the new check adds no noise)")
ok, lines, counts = vn.validate(write(CLEAN))
check("clean file, no decisions at all: still ok", ok, True)
check("clean file: 0 decisions counted, not an error", counts["decisions"], 0)
check("clean-file message now also says no id was used twice",
      "no Wn/Dn used twice" in lines[0], True)

print("\n16. B81 -- the divergence banner names the file when it is among the diverging commits")
tmp16 = Path(tempfile.mkdtemp(prefix="validate-next-hazard-"))
origin16 = _make_bare(tmp16, "origin.git")
behind16 = _make_clone(tmp16, origin16, "behind")
_commit_and_push(behind16, "NEXT.md", "# NEXT — fixture\n\n## Queue\n")
# Advance origin without `behind16` knowing, via a separate pushing clone -- same technique as
# `test_repo_sweep.py`'s `behind_two` and `test_empty_queue_diverged.py`'s `_pusher`. This push
# is the one that touches NEXT.md a second time, which is the hazard.
pusher16 = _make_clone(tmp16, origin16, "_pusher")
_commit_and_push(pusher16, "NEXT.md",
                 "# NEXT — fixture\n\n## Queue\n\n1. **New item** — Sonnet 5 · medium · AFK/Auto\n")
msg16 = vn.so._divergence_warning(behind16)
check("banner fires (behind origin)", msg16 is not None and "BEHIND origin" in msg16, True)
check("banner names NEXT.md specifically", "NEXT.md" in (msg16 or ""), True)
check("banner states the meaning, near-verbatim from the B81 brief",
      "published items or watches you cannot see" in (msg16 or ""), True)

print("\n17. B81 -- ordinary divergence that never touches a numbering file stays plain")
tmp17 = Path(tempfile.mkdtemp(prefix="validate-next-nohazard-"))
origin17 = _make_bare(tmp17, "origin.git")
behind17 = _make_clone(tmp17, origin17, "behind")
_commit_and_push(behind17, "seed.txt")
pusher17 = _make_clone(tmp17, origin17, "_pusher")
_commit_and_push(pusher17, "unrelated.txt")
msg17 = vn.so._divergence_warning(behind17)
check("banner fires (behind origin)", msg17 is not None and "BEHIND origin" in msg17, True)
check("no numbering-hazard sentence when nothing touched NEXT/BACKLOG/CHANGELOG",
      "published items or watches you cannot see" in (msg17 or ""), False)

print("\n18. B81 -- no git remote at all: no crash, plain None, the pre-existing contract")
local_only18 = Path(tempfile.mkdtemp(prefix="validate-next-noremote-"))
_git(local_only18, "init", "-q", "-b", "main")
_git(local_only18, "config", "user.email", "t@t.com")
_git(local_only18, "config", "user.name", "t")
(local_only18 / "f.txt").write_text("x", encoding="utf-8")
_git(local_only18, "add", "f.txt")
_git(local_only18, "commit", "-q", "-m", "init")
msg18 = vn.so._divergence_warning(local_only18)
check("no remote -> None, not a crash", msg18, None)

print("\n19. B81 -- _numbering_hazard_files never raises against a broken/missing root")
missing19 = Path(tempfile.mkdtemp(prefix="validate-next-missing-")) / "does_not_exist"
not_a_repo19 = Path(tempfile.mkdtemp(prefix="validate-next-notrepo-"))   # exists, no .git at all
raised = False
try:
    hazard_missing = vn.so._numbering_hazard_files(missing19, "main", 1, 0)
    hazard_notrepo = vn.so._numbering_hazard_files(not_a_repo19, "main", 1, 0)
except Exception:
    raised = True
    hazard_missing = hazard_notrepo = None
check("never raises against a nonexistent cwd or a real dir that is not a git repo at all",
      raised, False)
check("nonexistent cwd reports no hazard rather than guessing", hazard_missing, set())
check("no-git-repo-at-all reports no hazard rather than guessing", hazard_notrepo, set())

print("\n20. B81 -- with nothing to compare (both zero), no git is even invoked")
hazard20 = vn.so._numbering_hazard_files(Path(r"C:\definitely\not\a\real\path"), "main", 0, 0)
check("behind=ahead=0 short-circuits to empty set", hazard20, set())

print("\n21. B76 -- model labels are the FAMILY, optional version; junk and prose are refused")
FAMILY = """# NEXT — fixture

## Queue

1. **Newer Opus release** — Opus 5.5 · high · AFK/Auto
2. **Top tier** — Fable 5.1 · high · HITL/Auto
3. **Family only** — Opus · high · HITL/Plan
4. **Old style still fine** — Sonnet 5 · medium · AFK/Auto
5. **Haiku item** — Haiku · medium · AFK/Auto

## Watching

**W1. Backticked family** — `Fable` · effort `high` · `AFK/Auto` · added `2026-08-01` · check after `2026-09-01`
**W2. Backticked version** — `Opus 5.5` · effort `high` · `AFK/Auto` · added `2026-08-01` · check after `2026-09-01`
"""
ok, lines, counts = vn.validate(write(FAMILY))
check("every family / family+version label passes", ok, True)
check("no problems at all", problems_only(lines), [])

JUNK = """# NEXT — fixture

## Queue

1. **Unknown family** — Gemini 3 · high · AFK/Auto
2. **Three-part version** — Opus 5.5.5 · high · AFK/Auto
3. **Ask about Opus pricing** — high · AFK/Auto
4. **No space** — Opus5 · high · AFK/Auto

## Watching

**W1. Unknown backticked** — `GPT 5` · effort `high` · `AFK/Auto` · added `2026-08-01` · check after `2026-09-01`
"""
ok, lines, counts = vn.validate(write(JUNK))
problems = problems_only(lines)
for n, why in ((1, "an unknown family"), (2, "`Opus 5.5.5`"),
               (3, "a family word in the TITLE, with no model field"), (4, "`Opus5`")):
    check(f"queue item {n}: {why} reads as missing model",
          any(f"Queue item {n}" in p and "missing model" in p for p in problems), True)
check("watch with an unknown backticked family reads as missing model",
      any("Watch W1" in p and "missing model" in p for p in problems), True)
check("the model check does not bleed into effort (every item has one)",
      any("missing effort" in p for p in problems), False)

print("\n22. B16 -- a malformed Dn/Wn id is reported by line number, not left invisible")
NEAR_MISS = """# NEXT — fixture

## Queue

## Decisions

**D1. A real decision** — answer: `here` · added `2026-08-09`
**D-a. The live incident's shape** — answer: `here` · added `2026-09-08`
**Da. No separator**
**Decision pending on this** — answer: `here` · added `2026-09-08`

## Watching

**W1. A real watch** — `Opus 5` · effort `high` · `AFK/Auto` · added `2026-08-01` · check after `2026-09-01`
**WORKOUT** (not a note) -- atlas W24's continuation line, must NOT be flagged
**Why:** prose continuation, must NOT be flagged
**Wa. Letter id** — `Opus 5` · effort `high` · `AFK/Auto` · added `2026-08-01` · check after `2026-09-01`

```
**D-b. fenced example, not structure**
```

---
**D-c. in the footer, not the Decisions section**
"""
ok, lines, counts = vn.validate(write(NEAR_MISS))
problems = problems_only(lines)
near = [p for p in problems if "id is not" in p]
check("not ok", ok, False)
check("`**D-a.` reported with its line number (8)",
      any(p.startswith("Line 8:") and "D-a." in p and "D<number>" in p for p in near), True)
check("`**Da.` with no fields at all is still id-shaped, reported (line 9)",
      any(p.startswith("Line 9:") for p in near), True)
check("`**Decision pending...` carries `·` fields, reported (line 10)",
      any(p.startswith("Line 10:") for p in near), True)
check("`**Wa.` under Watching reported as a watch (line 17)",
      any(p.startswith("Line 17:") and "W<number>" in p for p in near), True)
check("`**WORKOUT**` continuation prose is NOT flagged",
      any("WORKOUT" in p for p in near), False)
check("`**Why:**` continuation prose is NOT flagged", any("Why:" in p for p in near), False)
check("a fenced example is NOT flagged", any("D-b" in p for p in near), False)
check("a line in the footer is NOT flagged", any("D-c" in p for p in near), False)
check("the real D1 and W1 are NOT flagged", any("D1." in p or "W1." in p for p in near), False)
check("exactly four near-misses", len(near), 4)

print("\n23. B16 -- a D-shaped line under ## Watching is not a watch near-miss (and vice versa)")
CROSS = """# NEXT — fixture

## Decisions

**Wa. a W-shape where decisions live**

## Watching

**Da. a D-shape where watches live**
"""
ok, lines, counts = vn.validate(write(CROSS))
check("neither is reported -- each check only runs in its own section",
      [p for p in problems_only(lines) if "id is not" in p], [])

# B17/B18 below judge machine gates against ~/.claude/MACHINES.md, so they run against an EMPTY
# throwaway config dir: the real table on whatever machine runs this suite must never change an
# outcome. Section 28 swaps in its own table explicitly.
_EMPTY_CFG = Path(tempfile.mkdtemp(prefix="validate-next-cfg-"))
_SAVED_CFG = os.environ.get("CLAUDE_CONFIG_DIR")
os.environ["CLAUDE_CONFIG_DIR"] = str(_EMPTY_CFG)

print("\n24. B17 -- every watch's trigger kind is reported: date, machine gate, or free text")
from datetime import date as _date, timedelta as _td      # noqa: E402
_fresh = (_date.today() - _td(days=5)).isoformat()
TRIGGERS = f"""# NEXT — fixture

## Queue

## Watching

**W1. Dated** — `Opus 5` · effort `high` · `AFK/Auto` · added `2026-08-01` · check after `2026-09-01`
**W2. Machine gate** — `Opus 5` · effort `high` · `AFK/Auto` · added `2026-08-01` · check after `the next session on LAPTOP1`
**W3. Bare machine gate** — `Opus 5` · effort `high` · `AFK/Auto` · added `2026-08-01` · check after `next session on BigDesk`
**W4. Old free text** — `Opus 5` · effort `high` · `AFK/Auto` · added `2026-08-01` · check after `when the deploy ships`
**W5. Fresh free text** — `Opus 5` · effort `high` · `AFK/Auto` · added `{_fresh}` · check after `someone reports it`
"""
ok, lines, counts = vn.validate(write(TRIGGERS))
kinds = {t["watch"].split(".")[0]: t["kind"] for t in counts["watch_triggers"]}
check("classified per watch", kinds,
      {"W1": "date", "W2": "machine", "W3": "machine", "W4": "free", "W5": "free"})
check("machine id captured without the `the next session on` prefix",
      [t["machine"] for t in counts["watch_triggers"] if t["kind"] == "machine"],
      ["LAPTOP1", "BigDesk"])
check("free text is INFORMATIONAL: file still validates ok", ok, True)
check("free text adds no findings", problems_only(lines), [])
check("report says free text is never DUE NOW",
      any("W4." in ln and "FREE TEXT" in ln and "never DUE NOW" in ln for ln in lines), True)
check("an old free-text watch says it is already flagged stale",
      any("W4." in ln and "already flagged stale" in ln for ln in lines), True)
check("a fresh free-text watch says when it will be flagged",
      any("W5." in ln and f"flagged in {vn.so.STALE_WATCH_DAYS - 5}d" in ln for ln in lines), True)
check("date and machine lines say how they become due",
      (any("W1." in ln and "date `2026-09-01`" in ln for ln in lines),
       any("W2." in ln and "machine gate `LAPTOP1`" in ln for ln in lines)), (True, True))
check("informational lines are not `  - ` findings (exit code unaffected)",
      any(ln.startswith("  - ") for ln in lines), False)

print("\n25. B17 -- the report and the live DUE NOW decision agree, by construction")
_, _, watches23, _ = vn._split_next_full(write(TRIGGERS))
due23, pending23, events23 = vn.so._sort_watches(watches23, host="CORP-LAPTOP1")
due_ids = sorted(vn.so._watch_title(e).split(".")[0] for _t, e in due23)
check("on CORP-LAPTOP1: the past date and the LAPTOP1 gate are DUE, nothing free-text is",
      due_ids, ["W1", "W2"])
free_ids = {t["watch"].split(".")[0] for t in vn.watch_triggers(watches23) if t["kind"] == "free"}
due_anywhere = set()
for h in ("CORP-LAPTOP1", "BigDesk", "anything", ""):
    d, _p, _e = vn.so._sort_watches(watches23, host=h)
    due_anywhere |= {vn.so._watch_title(e).split(".")[0] for _t, e in d}
check("no host makes a free-text watch DUE -- what the report claims", free_ids & due_anywhere,
      set())

print("\n26. B17 -- a free-text watch with no `added` says the timer cannot start either; "
      "a missing trigger is 'none'")
NO_FLOOR = """# NEXT — fixture

## Queue

## Watching

**W1. No floor at all** — `Opus 5` · effort `high` · `AFK/Auto` · check after `eventually`
**W2. No trigger** — `Opus 5` · effort `high` · `AFK/Auto` · added `2026-08-01`
"""
ok, lines, counts = vn.validate(write(NO_FLOOR))
check("not ok -- but because of the missing `added`/`check after` findings, not free text",
      (ok, any("W1" in p and "missing `added`" in p for p in problems_only(lines))),
      (False, True))
check("W1 note says the timer cannot start",
      any("W1." in ln and "timer cannot start" in ln for ln in lines), True)
check("W2 kind is none", [t["kind"] for t in counts["watch_triggers"]], ["free", "none"])

print("\n27. B17 -- --json carries the per-watch trigger kinds")
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = vn.main(["--json", str(write(TRIGGERS))])
payload = json.loads(buf.getvalue())
check("json exit 0 with free-text watches", rc, 0)
check("json watch_triggers kinds", [t["kind"] for t in payload["watch_triggers"]],
      ["date", "machine", "machine", "free", "free"])

print("\n28. B17 + B18 -- one mechanism: the trigger line and the never-fires note agree")
import machine_identity as _mi                           # noqa: E402
_cfg28 = Path(tempfile.mkdtemp(prefix="validate-next-cfg28-"))
(_cfg28 / _mi.MACHINES_FILENAME).write_text(
    "| Hostname | Id |\n|---|---|\n| BigDesk | BD |\n| SPARE-BOX | SPARE |\n", encoding="utf-8")
_today = _date.today()
GATES = f"""# NEXT — fixture

## Queue

## Watching

**W1. Short id** — `Opus 5` · effort `high` · `AFK/Auto` · added `2026-08-01` · check after `the next session on BD`
**W2. Typo id** — `Opus 5` · effort `high` · `AFK/Auto` · added `2026-08-01` · check after `the next session on ZQXJ7`
**W3. Prose** — `Opus 5` · effort `high` · `AFK/Auto` · added `2026-08-01` · check after `next session on any machine after the deploy ships`
**W4. On the boundary** — `Opus 5` · effort `high` · `AFK/Auto` · added `{(_today - _td(days=vn.so.STALE_WATCH_DAYS)).isoformat()}` · check after `someone reports it`
**W5. From the future** — `Opus 5` · effort `high` · `AFK/Auto` · added `{(_today + _td(days=3)).isoformat()}` · check after `someone reports it`
**W6. Past date** — `Opus 5` · effort `high` · `AFK/Auto` · added `2026-08-01` · check after `2026-09-01`
"""
_, _, watches28, _ = vn._split_next_full(write(GATES))
os.environ["CLAUDE_CONFIG_DIR"] = str(_cfg28)
try:
    by_host = {h: {t["watch"].split(".")[0]: t.get("machine_status")
                   for t in vn.watch_triggers(watches28, h)} for h in ("BigDesk", "SPARE-BOX")}
    check("on the machine it names, the short id is `here` (the table decided)",
          by_host["BigDesk"]["W1"], "here")
    check("from another machine in the table it is `known`, not `here`",
          by_host["SPARE-BOX"]["W1"], "known")
    check("a typo id is `unknown` from either", (by_host["BigDesk"]["W2"],
                                                  by_host["SPARE-BOX"]["W2"]),
          ("unknown", "unknown"))
    lines28 = vn.trigger_notes(vn.watch_triggers(watches28, "SPARE-BOX"))
    check("#104's wrong wording is gone: no 'hostname containing it' promise",
          any("opens on a hostname containing it" in ln for ln in lines28), False)
    check("a known gate says it was checked against this machine's table only",
          any("W1." in ln and "this machine's table only" in ln for ln in lines28), True)
    notes28 = vn.machine_trigger_notes(watches28, "SPARE-BOX")
    check("notes are exactly the `unknown` gates", sorted(n.split(":")[0] for n in notes28),
          ["Watch W2. Typo id", "Watch W3. Prose"])
    check("prose captured as a machine gate says it reads as prose",
          any("W3." in n and "reads as prose" in n for n in notes28), True)
    check("...and the typo id does not", any("W2." in n and "prose" in n for n in notes28), False)
    check("the boundary day reads stale, by the hook's own predicate",
          any("W4." in ln and "already flagged stale" in ln for ln in lines28), True)
    check("a future `added` is not a negative age",
          any("W5." in ln and "after today" in ln and "added -" not in ln for ln in lines28),
          True)
    check("a past date says DUE NOW since that day",
          any("W6." in ln and "DUE NOW since that day" in ln for ln in lines28), True)

    _saved_load = _mi._load_table
    def _boom():
        raise OSError("MACHINES.md unreadable")
    _mi._load_table = _boom
    try:
        ok28, lines28b, counts28 = vn.validate(write(GATES))
    except Exception as exc:             # the #105 crash
        ok28, lines28b, counts28 = None, [repr(exc)], {}
    finally:
        _mi._load_table = _saved_load
    check("an unreadable MACHINES.md no longer makes validate() raise", ok28, True)
    check("...and says the gate was not checked rather than passing it silently",
          any("W1." in ln and "could not be read" in ln for ln in lines28b), True)
    check("...and invents no never-fires note it could not check", counts28.get("notes"), 0)
finally:
    os.environ["CLAUDE_CONFIG_DIR"] = str(_EMPTY_CFG)

print("\n29. B9 -- the report names the root it answers for, and warns when the shell is elsewhere")
# Still under _EMPTY_CFG, so a session stamp written by project_root() lands in the temp dir.
import reentry_state as _rs                               # noqa: E402
_B9_ENV = ("CLAUDE_PROJECT_DIR", "CLAUDE_CODE_SESSION_ID", "CLAUDE_SESSION_ID")
_b9_saved = {k: os.environ.pop(k, None) for k in _B9_ENV}
_b9_cwd = os.getcwd()
try:
    _b9 = Path(tempfile.mkdtemp(prefix="validate-next-b9-"))
    repo_a, repo_b, plain = _b9 / "a", _b9 / "b", _b9 / "plain"
    for _p in (repo_a, repo_b, plain):
        _p.mkdir()
    _git(repo_a, "init", "-q")
    _git(repo_b, "init", "-q")
    (repo_a / "sub").mkdir()
    (repo_a / "NEXT.md").write_text(CLEAN, encoding="utf-8")

    same = _rs.root_report("t", repo_a, "env", cwd=repo_a)
    check("same repo: one line, no warning", len(same), 1)
    check("first line names root and source",
          same[0] == f"t root: {repo_a} (from env)", True)
    check("shell in a subdirectory of the same repo: no warning",
          len(_rs.root_report("t", repo_a, "session-stamp", cwd=repo_a / "sub")), 1)
    check("root is a subdirectory, shell at its toplevel: no warning",
          len(_rs.root_report("t", repo_a / "sub", "env", cwd=repo_a)), 1)

    other = _rs.root_report("t", repo_a, "session-stamp", cwd=repo_b, hint="Pass it.")
    check("shell in a different repo: a warning line", len(other), 2)
    check("...naming where the shell is, the root, the source and the hint",
          all(s in other[1] for s in ("WARNING", str(repo_b.resolve()), str(repo_a),
                                      "session-stamp", "Pass it.")), True)

    check("a root named on the command line never warns",
          len(_rs.root_report("t", repo_a, "argument", cwd=repo_b)), 1)
    check("a session-scoped caller (warn_on_cwd=False) never warns",
          len(_rs.root_report("t", repo_a, "env", cwd=repo_b, warn_on_cwd=False)), 1)
    # `plain` sits in a temp dir; only meaningful if no enclosing repo exists above it.
    if _rs.toplevel(plain) is None:
        check("shell outside any git repo: no warning",
              len(_rs.root_report("t", repo_a, "env", cwd=plain)), 1)
    check("a root that does not exist never raises",
          len(_rs.root_report("t", _b9 / "gone", "env", cwd=repo_b)) >= 1, True)

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = vn.main([str(repo_a)])
    out = buf.getvalue().splitlines()
    check("PATH given: exit 0", rc, 0)
    check("PATH given: first line is the root, from argument",
          out[0] == f"NEXT.md validate root: {repo_a} (from argument)", True)
    check("PATH given: verdict follows on line 2", out[1].startswith("NEXT.md validate: OK"), True)

    # The B9 incident: session project A, shell cd-ed into B, no PATH.
    os.environ["CLAUDE_PROJECT_DIR"] = str(repo_a)
    os.chdir(repo_b)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = vn.main([])
    out = buf.getvalue().splitlines()
    check("no PATH: answers for the session root, from env",
          out[0] == f"NEXT.md validate root: {repo_a} (from env)", True)
    check("no PATH, shell in another repo: line 2 is the warning",
          "WARNING" in out[1] and str(repo_b.resolve()) in out[1], True)
    check("...with the validator's own hint", "Pass that repo's path" in out[1], True)

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        vn.main(["--json"])
    payload = json.loads(buf.getvalue())
    check("--json carries root_source", payload.get("root_source"), "env")
    check("--json carries the warning in root_report", len(payload.get("root_report", [])), 2)

    os.chdir(repo_a)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        vn.main([])
    check("no PATH, shell in the session repo: no warning",
          any("WARNING" in ln for ln in buf.getvalue().splitlines()), False)

    import issues_backlog as _ib                          # noqa: E402
    os.chdir(repo_b)
    ib_lines = _ib.root_lines(repo_a)
    check("issues_backlog.root_lines names the cache root",
          ib_lines[:1] == [f"issues cache root: {repo_a} (from env)"], True)
    check("issues_backlog.root_lines warns when the shell is in another repo",
          len(ib_lines) == 2 and "WARNING" in ib_lines[1], True)
finally:
    os.chdir(_b9_cwd)
    for k, v in _b9_saved.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v

print("\nB46. prose under `## Queue` that belongs to no item has a budget in check_next")


def _prose_flagged(body):
    return any("prose under" in ln for ln in vn.so.check_next(write(body))[1])


_ITEM = "1. **Item** — Opus · high · AFK/Auto\n   Brief: none.\n   One sentence.\n"
_TAIL = "\n## Decisions\n\nprose here is not the Queue's\n\n---\nfooter\nfooter\nfooter\nfooter\n"
_HEAD = "# NEXT\n\npreamble\npreamble\npreamble\npreamble\n\n## Queue\n\n"
check("at the budget: quiet (preamble, indented lines, comments, other sections not counted)",
      _prose_flagged(_HEAD + _ITEM + "\n<!--\nc\nc\nc\nc\n-->\na\n\nb\nc\n" + _TAIL), False)
check("one over the budget: flagged",
      _prose_flagged(_HEAD + _ITEM + "\n_a_\n\n_b_\n\n_c_\n\n_d_\n" + _TAIL), True)
check("an empty Queue holding narrative is flagged too",
      _prose_flagged(_HEAD + "a\nb\nc\nd\n"), True)
check("counted past the relay's MAX_NEXT_LINES truncation",
      _prose_flagged(_HEAD + _ITEM + "   more\n" * 40 + "a\nb\nc\nd\n" + _TAIL), True)

if _SAVED_CFG is None:
    os.environ.pop("CLAUDE_CONFIG_DIR", None)
else:
    os.environ["CLAUDE_CONFIG_DIR"] = _SAVED_CFG

print("\n%s" % ("ALL PASS" if not fails else "FAILED: %s" % fails))
sys.exit(1 if fails else 0)

#!/usr/bin/env python3
"""The CAIRN receipt — turn the wrap VERDICT from a claim into a quotation (BACKLOG.md B87).

WHY THIS EXISTS
---------------
Reported by the user 2026-09-06, having been told twice by WORKSTATION that a session was
wrapped when `/cairn:wrap` had never been invoked. Both reports were confident, both
were plausible, and both were reached the way a careful agent would reach them — clean
tree, `0 0` against origin, nothing obviously outstanding. **The failure mode is not
laziness, it is diligence pointed at the wrong evidence.**

`rules/CLAUDE.md` already demands the verdict rather than the git mechanics, and already
says *"a clean tree is not a wrapped session"*. Both rules were followed. What neither
rule can do is make the verdict CHECKABLE: it is a sentence, composed by the party that
would have had to do the work, from inputs it can read without doing any of it.

WHY THE TOKEN CARRIES AN ID, AND NOT JUST A COINED WORD
---------------------------------------------------------
B87's sketch was "a coined token only the wrap tool can emit". A fixed string does not
survive contact with the actual threat: the token has to be documented in
`skills/wrap/SKILL.md` for the skill to instruct quoting it, and that file is read by the
agent BEFORE it wraps. A fixed string in the agent's context is a string the agent can
type. Coining defeats reaching for the word unprompted; it does not defeat copying it out
of the instructions, which is the same diligent-and-wrong failure one level up.

So the line carries a RECEIPT ID — a hash over the receipt body (steps, HEAD, session,
timestamp). An agent can fabricate a plausible id; it cannot fabricate one that survives
`--verify`, and fabricating a structured identifier is a different act from speaking
English. Be honest about the size of that: it raises impersonation from "a sentence anyone
would write" to "a fabricated identifier one command contradicts". That is a large jump.
It is not proof, and nothing here should be described as proof.

WHY THE NEXT SESSION VERIFIES, AND NOT HIM
--------------------------------------------
A receipt only they could check is a receipt nobody checks — the same defect as agent-reentry B62
(`MISTAKES.md` is written and never read). `session_orientation.py` verifies the last
receipt at `SessionStart` and says so in the box they already reads, which is exactly where
both false reports would have surfaced the next morning. No new habit is required of them.

FOUR STATES PER STEP, NEVER FEWER
-----------------------------------
Same family as `archive_offer.py`'s B35 note and `push_check.py`'s `CANNOT_CHECK` reasons:
a value covering two opposite states is the defect this whole file exists to catch.

    ran           measured residue found
    skipped       measured absent, and the step was required
    n/a           measured absent, and the step is legitimately conditional
    unverifiable  the step leaves no residue; this tool cannot know either way

`unverifiable` is never rendered as a tick. Surveying the tree, the memory pass, the
session rename (the current title cannot be read back, by design) and the close itself are
permanently in it, and saying so is the point: it tells them how much the token is claiming.

WHERE THE STATE LIVES
----------------------
`state_dir(root)`, outside the repo — same reasoning as `archive_offer.py` and
`item_open.py`: a marker written by code into the repo makes `git status` dirty, and this
marker's job is to survive being checked by a hand that is also checking git status.
`.claude/.last_wrap` stays exactly where it is and keeps its current job; the receipt
supersedes it as EVIDENCE without moving it.

The BASELINE is keyed by session id, never machine-global — B72's reverted first attempt
is the precedent: The user runs several sessions at once, and a machine-global "last known
state" means session A stamps it and session B reads it as its own.

REJECTED
----------
- **A stricter rule in `rules/CLAUDE.md`.** Two bold rules aimed at exactly this were in
  context both times it went wrong. The rule change that ships with this is a change of
  KIND (quote a measurement) not of emphasis.
- **A `SessionEnd` hook that refuses to end an unwrapped session.** That is B40/B43, and a
  different problem: this one happens mid-session, long before any exit hook fires.
- **Trusting `.last_wrap` alone as the receipt.** It cannot distinguish "wrapped now" from
  "wrapped two sessions ago and nothing has moved since", which is precisely the state both
  false reports were made in.
- **A verdict the tool can only emit for success.** "No wrap needed" was the exact sentence
  produced, so a tool owning only the affirmative leaves the impersonation intact one door
  down. All four verdicts below come from here or none of them do.

THE FOURTH VERDICT, AND THE FOREIGN ROOT  (B2, 2026-09-18)
-----------------------------------------------------------
`verdict()` used to return `OPEN` for two opposite states: a step that was MEASURED not to
have run, and a step that could not be measured at all. A session started in a directory
that is not the project it works in -- `~/Projects`, say, which is not itself a repo -- gets
no session-start baseline for that project, so `next_rewrite`, `changelog` and `commit` are
all blind, and the receipt read `CAIRN OPEN` on a wrap that had done every one of them.

That is the cry-wolf failure the verdict exists to prevent, one level down: an `OPEN` meaning
*you stood in the wrong place* is indistinguishable from an `OPEN` meaning *you skipped the
changelog*, and a reader who learns to discount the first discounts the second too. So the
two states are now two verdicts -- `OPEN` when a required step was measured skipped,
**`UNKNOWN`** when none was skipped but some could not be measured. `skipped` is tested
first, so a wrap that is both incomplete AND blind still reads `OPEN`; `UNKNOWN` is reachable
only when the measuring apparatus is missing, never when the work is.

`UNKNOWN` still RECORDS a receipt with a real id. Refusing to record was the other option and
it is worse: the id and `--verify` are the whole reason the token is evidence, so a refusal
leaves the agent with nothing to quote, which is precisely the gap prose walks into.

And prevention comes first: `stamp_child_baselines()` below means the ordinary foreign-root
session -- a parent directory whose child repos are the real projects -- gets a real baseline
and therefore a real verdict, so `UNKNOWN` is the backstop rather than the everyday answer.

NO BASELINE MEANS NO `OPEN` EITHER  (B10, 2026-09-26)
------------------------------------------------------
B2 made the BLIND steps honest; the steps that need no baseline stayed able to decide the
verdict alone. With no baseline, a stale `.last_wrap`, an INBOX bullet or a dangling brief link
still read `skipped`, and `skipped` outranks `unverifiable`, so the receipt printed `CAIRN OPEN`
directly under a note saying *"hence UNKNOWN rather than OPEN"*. Reproduced against v1.63.0: a
session that did nothing at all, in a project whose marker an earlier session left behind,
read `OPEN`. That is the exact cry-wolf `archive_guard.py` already refuses to act on (D36).

The reason is structural, not a detail: `OPEN` asserts *a wrap was owed and a step of it was
not done*, and "owed" is what the baseline measures (`_nothing_to_wrap`). Without one, the tool
cannot tell a skipped step from a step nobody needed, so **no usable baseline reads `UNKNOWN`,
always** -- and the facts the other steps did measure ride along in the reasons, labelled as
current state rather than as this session's omissions. The `skipped`-before-`unverifiable`
ordering still holds wherever a baseline exists; this only removes the case where there was
nothing to order against.

A baseline that is present but unusable (no `files` map, no stamp time) counts as none. Before
this, one such file made `_changed()` report every tracked file as changed -- a comparison never
made -- which read `SET` on one fixture and printed "changed since session start" about a file
nobody touched on another. See `_usable()`.

REJECTED here: stamping lazily inside `--record` (compares the tree to itself and reads all
green -- the dangerous direction), and reading no baseline as `NOT DUE` (hides a real wrap).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:                                    # fence-aware bullet counting (B15); a missing
    import fence_scan                  # sibling must never cost a wrap receipt.
except Exception:
    fence_scan = None                  # type: ignore[assignment]
from reentry_state import (AUTHORED_HERE, REFLOG_SCAN,  # noqa: E402,F401
                           WRAP_MARKER_REL, _authored_here, dirty_paths, git,
                           project_root, state_dir, toplevel)

SCHEMA = 1

# The coined stem. Chosen by the user 2026-09-06 from a shortlist (see
# `docs/wrap-receipt-design.md`): a cairn is a marker deliberately left on a trail so you
# can find your way back, which is what a wrap is FOR them. Grepped against the whole repo
# at the time of choosing: zero prior uses, so any occurrence is this mechanism's.
STEM = "CAIRN"

RECEIPT_NAME = "wrap_receipt.json"
BASELINE_SUBDIR = "wrap_baseline"
BASELINE_TTL_DAYS = 7

# How many child projects one foreign-root session start will stamp a baseline for. Matches
# `repo_sweep.MAX_SIBLINGS` and exists for the same reason: a bound on a loop whose length is
# a directory listing the user controls, not a limit anyone is near. Measured 2026-09-18
# against the real `~/Projects`: 12 opted-in children, 881 ms for the lot (73 ms each, almost
# all of it the `git rev-parse` subprocess spawn). Paid ONLY when the session's own root has
# no NEXT.md -- an ordinary session in a real project stamps exactly one baseline, as before,
# and this constant never comes into it.
MAX_CHILD_BASELINES = 25

# Forensic only. The predicate needs `head` and `at`, both present in schema-1 baselines,
# so old ones keep working and there is no window where sessions go blind. It exists
# because B106's investigation was conducted by reading these files by hand, and a version
# marker is what let that reading be conclusive. `BASELINE_TTL_DAYS` retires v1 on its own.
BASELINE_SCHEMA = 2

# Files whose content is hashed at session start so a later rewrite is MEASURABLE rather
# than asserted. `NEXT.md` is the load-bearing one — step 7 is the step the whole wrap
# exists for, and "the file changed" is not evidence on its own, because any session can
# edit it. Only a change against the hash as it stood at SESSION START is.
TRACKED = ("NEXT.md", "CHANGELOG.md", "BACKLOG.md", "INBOX.md")

# "The file changed since session start" is NOT the same question as "this session changed
# the file", and a `git pull` is the whole difference (B122). So every content hash above is
# conjoined with a second signal that GIT ITSELF writes as a side effect of the act: the
# HEAD reflog. `AUTHORED_HERE`, `_authored_here()` and `REFLOG_SCAN` live in
# `reentry_state.py` since v1.75.0, because `unwrapped_commits()` asks the same question
# (B122's orientation half) and one rule must answer both.

# A wrap that skipped one of these is not a wrap.
REQUIRED = ("next_rewrite", "changelog", "commit", "branch_sweep", "briefs", "inbox",
            "marker")

# Measured, but "did not happen" is a legitimate outcome — `n/a`, never `skipped`.
CONDITIONAL = ("decisions", "mistakes")

# No residue exists. Listed so the receipt states its own limits rather than implying
# coverage it does not have.
UNVERIFIABLE = {
    "tree_survey": "step 1 is an input to later steps, not an output",
    "memory": "the memory dir is keyed by host path; this tool cannot map it reliably",
    "session_rename": "the current session title cannot be read back, by design",
    "close": "prose",
}

# What a blind step says when the cause is "no baseline". Deliberately short: the receipt
# states the missing baseline ONCE, at the top, and each row only points back at it (B10).
NO_BASELINE = "not measured: no session-start baseline"

# The first reason of every no-baseline verdict. `_print_receipt` recognises it so the fact is
# printed once, as the note at the top, rather than again under the table.
NO_BASELINE_REASON = ("no session-start baseline for this session here, so whether a wrap was "
                      "owed, and whether it ran, cannot be measured")

_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+\.md)\)")
# B15: the shared definition lives in fence_scan.py now (fence_check.py and
# session_orientation.py's INBOX counter use the exact same pattern). Kept as a fallback
# only so a missing sibling degrades to the old fence-blind behaviour, never a crash.
_BULLET_RE = fence_scan.BULLET_RE if fence_scan else re.compile(r"^\s*[-*]\s+\S")


# --------------------------------------------------------------------------- baseline

def _baseline_dir(root: Path) -> Path | None:
    directory = state_dir(root)
    if directory is None:
        return None
    path = directory / BASELINE_SUBDIR
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        return None
    return path


def _prune(directory: Path) -> None:
    cutoff = time.time() - BASELINE_TTL_DAYS * 86400
    try:
        for old in directory.glob("*.json"):
            if old.stat().st_mtime < cutoff:
                old.unlink()
    except OSError:
        pass


def session_id() -> str:
    """This process's Claude Code session id, sanitised. "" when there is none.

    Same read as `reentry_state._session_id()`, duplicated rather than imported because
    that one is private and this module is also invoked as a bare CLI from a shell with
    no session at all — an empty result is a normal outcome here, not an error.

    "" inside a Cursor process too, for the same reason as there: Cursor inherits a launching
    Claude session's id, and a receipt keyed on it would judge the wrong session.
    """
    if os.environ.get("CURSOR_VERSION") or os.environ.get("CURSOR_PROJECT_DIR"):
        return ""
    raw = (os.environ.get("CLAUDE_CODE_SESSION_ID")
           or os.environ.get("CLAUDE_SESSION_ID") or "")
    return "".join(c if c.isalnum() or c in "-_" else "-" for c in raw.strip())[:128]


def _digest(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    except OSError:
        return None


def stamp_baseline(root: Path, session: str = "", force: bool = False) -> bool:
    """Record the state of the tracked files at SESSION START. Best-effort, always silent.

    Returns True if it wrote a baseline, False if it declined or could not.

    WRITE-ONCE PER SESSION, and that is the whole of B134 (2026-09-09). This used to
    overwrite unconditionally, while its own comment at the call site asserted the thing it
    did not enforce -- *"stamp the hashes NOW, while nothing in this session has touched
    them"*, which holds only if `session_orientation.main()` runs exactly once. Re-run it
    and every tracked step is then measured against a MID-session snapshot, so a genuine
    rewrite reads `byte-identical to session start` and the verdict is a false `CAIRN OPEN`.
    Measured live: a baseline stamped at 14:05:45 on a commit the session had itself just
    made, after an earlier receipt in the same session had correctly said `ran`.

    An agent triggered it by running the hook by hand to preview its output, but the rules
    payload already documents that orientation text can reappear on a compaction refill --
    so a client that re-fires `SessionStart` does this to a session that did nothing
    unusual, and that session cannot tell: the receipt reads as one that skipped its steps.

    `force=True` is the ONE legitimate re-stamp and it is reserved for the explicit
    `--stamp-baseline` CLI flag, where an operator is deliberately asking. The automatic
    caller must never pass it. B122 rejected an automatic re-stamp for a different reason
    (it needed whoever ran the pull to remember to call something); this closes the same
    door from the other side.

    Nothing is stranded by declining: baselines are keyed by session id and `baseline()`
    reads only this session's own (B72), so a later session gets a different filename and
    `_prune()` clears the abandoned one on TTL.
    """
    session = session or session_id()
    if not session:
        return False
    directory = _baseline_dir(root)
    if directory is None:
        return False
    if not force and (directory / f"{session}.json").is_file():
        return False
    _prune(directory)
    body = {
        "schema": BASELINE_SCHEMA,
        "at": time.time(),
        # The anchor the reflog window is measured from (B122). Deliberately NOT accompanied
        # by an origin sha: this is stamped from `session_orientation.main()` BEFORE
        # `_divergence_warning` fetches, so any origin position recorded here is the stale
        # one. What a pull leaves behind is already on disk, written by git.
        "head": git(root, "rev-parse", "HEAD") or "",
        "files": {name: _digest(root / name) for name in TRACKED},
    }
    try:
        (directory / f"{session}.json").write_text(json.dumps(body), encoding="utf-8")
    except OSError:
        return False
    return True


def _opted_in_children(root: Path) -> list[Path]:
    """Immediate subdirectories of `root` that are git repos carrying their own NEXT.md.

    THE `NEXT.md` REQUIREMENT IS THE SECURITY BOUNDARY, NOT ONLY AN OPT-IN FILTER — the same
    gate, for the same reason, as `repo_sweep.sibling_repos()`, whose docstring argues it at
    length. `stamp_baseline()` runs `git rev-parse` inside whatever this returns, and git
    executes the TARGET repo's own config (`core.pager`, `core.fsmonitor`, `core.sshCommand`,
    aliases). So the set of directories reachable from here is the set that can influence this
    process, and the only thing bounding it is that a repo must have joined this system by
    having its own `NEXT.md`. A clone dropped under the parent directory is inert until
    someone puts a `NEXT.md` in it. **Do not widen this gate to "has a `.git`".**

    IMMEDIATE children only, deliberately. `~/Projects/cairn` is depth 1 from `~/Projects`,
    which is the shape B2 was filed on; `~/Projects/group/repo` is not caught, and recursing
    to find it would mean walking — and then running git inside — directories nobody opened.
    A project nested deeper falls to the `UNKNOWN` verdict, which is honest, rather than to a
    wider scan, which is not free.

    Sorted, and any unreadable entry is skipped rather than raised: this runs on the
    SessionStart path, where nothing is worth failing an orientation over.
    """
    out: list[Path] = []
    try:
        candidates = sorted(root.iterdir(), key=lambda q: q.name.lower())
    except Exception:
        return []
    for child in candidates:
        try:
            if not child.is_dir():
                continue
            if not (child / ".git").exists():
                continue             # not a repo — an ordinary folder
            if not (child / "NEXT.md").is_file():
                continue             # not opted into this system — see docstring
        except OSError:
            continue
        out.append(child)
        if len(out) >= MAX_CHILD_BASELINES:
            break
    return out


def stamp_child_baselines(root: Path, session: str = "") -> list[Path]:
    """Stamp a session-start baseline for each opted-in child project of `root` (B2).

    THE WHOLE OF B2's PREVENTION HALF. A baseline can only be taken at SESSION START — it is
    a snapshot of the tracked files before this session touched them — and it is keyed by
    `state_dir(<project>)`, which is derived from the project's own resolved path. So a
    session that starts in `~/Projects` and does all its work in `~/Projects/cairn` gets no
    baseline for `cairn`: the SessionStart hook stamped nothing, because `~/Projects` has no
    `NEXT.md`, and by the time anything reveals which child the session cares about the files
    have already changed. There is no later moment to recover — hence stamping every
    candidate up front rather than resolving one lazily.

    CALLED ONLY WHEN `root` ITSELF HAS NO `NEXT.md`, and that gate is what makes the cost
    zero for everyone else: an ordinary session in a real project stamps exactly one baseline
    and never reaches this function. A root with no `NEXT.md` is not a project, so a session
    standing there is either in a parent directory (the B2 case) or somewhere unrelated, and
    in the unrelated case `_opted_in_children()` returns nothing.

    Measured 2026-09-18 against the real `~/Projects`: 12 opted-in children, 881 ms total.
    That is paid at a session start which prints no orientation at all, so nobody is waiting
    on it. Re-measure before quoting this as current.

    Deliberately NOT extended to SIBLINGS (a session rooted in project A that works in
    project B). That case would put the same cost on EVERY ordinary session, which is the
    trade `repo_sweep` already refused inline for the same portfolio; it falls to `UNKNOWN`.

    Returns the projects actually stamped. Best-effort and silent throughout, like
    `stamp_baseline()` itself — a baseline is never worth failing an orientation over.
    """
    session = session or session_id()
    if not session:
        return []
    stamped: list[Path] = []
    for child in _opted_in_children(root):
        try:
            if stamp_baseline(child, session):
                stamped.append(child)
        except Exception:
            continue
    return stamped


def baseline(root: Path, session: str = "") -> dict | None:
    """This session's own baseline, or None — never another session's (B72)."""
    session = session or session_id()
    if not session:
        return None
    directory = _baseline_dir(root)
    if directory is None:
        return None
    try:
        data = json.loads((directory / f"{session}.json").read_text(encoding="utf-8"))
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def _usable(base: dict | None) -> dict | None:
    """`base` if it is a baseline that can actually be measured against, else None (B10).

    "A baseline loaded" is not `bool(base)`. Every measuring branch needs the `files` snapshot
    (what the tracked files hashed to at session start) and `at` (when -- the marker's
    inherited-sha check and both mtime steps compare against it). A dict missing either is not
    a snapshot, and measuring against it asserts comparisons that were never made: with no
    `files`, `_changed()` read every tracked file as changed. `head` may be "" -- a repo with no
    commits at session start -- because attribution already reads that as blind.

    Applied at every entry point that takes a baseline, so a caller that hands one in raw (the
    archive guard, the tests) gets the same answer as `record()`. `baseline()` itself still
    returns the raw file, so `--stamp-baseline` can say truthfully that it REPLACED one.
    """
    if not isinstance(base, dict):
        return None
    if not isinstance(base.get("files"), dict):
        return None
    at = base.get("at")
    if isinstance(at, bool) or not isinstance(at, (int, float)) or at <= 0:
        return None
    return base


# ------------------------------------------------------------------------ step checks

def _changed(root: Path, base: dict, name: str) -> bool | None:
    """True/False if measurable against the baseline, None if it is not.

    A file the snapshot does not MENTION is unmeasured, not "absent at session start": the two
    used to share `.get(name) -> None`, so a baseline written before a name joined `TRACKED`
    reported that file as created this session (B10, same one-value-two-states family).
    """
    base = _usable(base)
    if base is None:
        return None
    files = base["files"]
    if name not in files:
        return None
    before = files.get(name)
    if before is None and not (root / name).is_file():
        return None
    return _digest(root / name) != before


# ------------------------------------------------------------------- attribution (B122)

def _reflog_window(root: Path, base: dict | None) -> list[tuple[str, str]] | None:
    """The HEAD reflog entries ABOVE this session's baseline head. None = cannot see.

    `None` AND `[]` ARE OPPOSITE ANSWERS AND MUST NEVER BE CONFLATED. `[]` is "HEAD has
    not moved this session"; `None` is "there is no reflog to read, so a pull cannot be
    told from a commit". Test with `is None`, never with a bare `if not` — the same
    distinction `reentry_state.git()` draws between `""` and `None`.

    Anchored on the baseline SHA, deliberately not on `base["at"]`. Reflog resolution is
    one second and `at` is a float, so a time anchor either drops a commit made inside the
    stamp's own second or (when floored) admits the commit that preceded the stamp. The
    sha is already recorded, and it removes the clock from the predicate entirely — which
    also means a mid-session clock adjustment cannot corrupt a verdict.
    """
    anchor = (base or {}).get("head") or ""
    if not anchor:
        return None
    out = git(root, "reflog", "show", "--format=%H|%gs", "-n", str(REFLOG_SCAN), "HEAD")
    if out is None:
        return None                     # no reflog: a mirror, or core.logAllRefUpdates off
    window: list[tuple[str, str]] = []
    for line in out.splitlines():
        sha, _, subject = line.partition("|")
        if sha == anchor:
            return window               # newest-first, so everything above is this session
        window.append((sha, subject))
    return None                         # anchor not in the scanned entries — cannot see


def attribution(root: Path, base: dict | None) -> dict:
    """What THIS session actually touched, according to git. Computed once per receipt.

    Keys: `window` (reflog entries above the baseline), `commits` (those this tree
    composed), `paths` (repo-relative paths this session changed, committed or not).
    Any of them may be None, meaning unmeasurable — which propagates to `unverifiable`.
    """
    base = _usable(base)
    window = _reflog_window(root, base)
    # WHY it cannot see, not just THAT it cannot. Without this the printer had to name a cause,
    # and it named the wrong one: a bare `--check` outside a Claude Code session has no session id
    # and therefore no baseline, and the receipt reported "no HEAD reflog in this checkout" -- one
    # message for two opposite states, in the file that exists to stop exactly that.
    if base and (base.get("head") or ""):
        reason = "" if window is not None else "the baseline HEAD is not in this checkout's reflog"
    else:
        # No cause asserted here: "a bare CLI run" is one of THREE ways to have none (B2, B10),
        # and the printer's note, which can read the session id, is where the cause is named.
        reason = "no session-start baseline"
    commits = None if window is None else [s for s, subj in window if _authored_here(subj)]

    paths: set[str] | None = None
    if commits is not None:
        # `dirty_paths`, not `git diff --name-only HEAD`: porcelain `-uall` also catches
        # UNTRACKED files, so a project whose NEXT.md was never committed keeps its
        # attribution instead of silently losing it.
        dirty = dirty_paths(root)
        if dirty is not None:
            paths = set()
            for line in dirty:
                entry = line[3:].strip().strip('"').replace("\\", "/")
                # A porcelain rename is `R  old -> new`; both sides were touched here.
                for part in entry.split(" -> "):
                    part = part.strip().strip('"')
                    if part:
                        paths.add(part)
            if commits:
                # `--ignore-missing` so one gc'd sha (a rebase leftover) cannot lose the
                # whole call; `--no-walk` so only these commits are listed, not history.
                out = git(root, "log", "--no-walk", "--ignore-missing", "--name-only",
                          "--format=", *commits)
                if out is None:
                    paths = None
                else:
                    paths |= {ln.strip().replace("\\", "/")
                              for ln in out.splitlines() if ln.strip()}
    return {"window": window, "commits": commits, "paths": paths, "reason": reason}


def _changed_by_session(root: Path, base: dict, attrib: dict, name: str) -> bool | None:
    """True only when the content moved AND git says this tree moved it. None = cannot tell.

    B10 named this function as the source of a false `False` ("`paths` is `[]`, not `None`,
    when attribution can see nothing"). Re-measured against v1.63.0 it no longer is: with no
    baseline `_changed()` is None and returns first, and `attribution()` only builds `paths`
    once a reflog window exists. The explicit guard below keeps that true by construction
    rather than by the order of two calls -- a False from here is read as "measured, and this
    session did not touch it", which is the claim nobody gets to make without a baseline.
    """
    if _usable(base) is None:
        return None
    changed = _changed(root, base, name)
    if changed is None:
        return None
    paths = attrib.get("paths")
    if paths is None:
        return None
    return bool(changed and name in paths)


def work_head(root: Path, base: dict | None, attrib: dict | None = None) -> str:
    """Where this session actually started working — after any pull, merge or reset.

    B122's "record the pulled head" option, DERIVED rather than recorded: the baseline is
    stamped before `_divergence_warning` fetches, so a recorded origin sha would be the
    stale one.
    """
    base = _usable(base)
    attrib = attribution(root, base) if attrib is None else attrib
    for sha, subject in (attrib.get("window") or []):
        if not _authored_here(subject):
            return sha
    return (base or {}).get("head") or ""


def _queue_briefs(root: Path) -> tuple[int, list[str]]:
    """(links checked, links that point at a file which does not exist)."""
    try:
        lines = (root / "NEXT.md").read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return 0, []
    in_queue = False
    checked, missing = 0, []
    for line in lines:
        if line.startswith("## "):
            in_queue = line.strip().lower().startswith("## queue")
            continue
        if not in_queue:
            continue
        for target in _LINK_RE.findall(line):
            if target.startswith(("http://", "https://", "#")):
                continue
            checked += 1
            if not (root / target).exists():
                missing.append(target)
    return checked, missing


def _inbox_bullets(root: Path) -> tuple[int, int | None] | None:
    """(un-triaged bullet count, unclosed-fence line or None). None if there's no INBOX.md.

    B15: a bullet inside a fenced code block (an intake contract's own example bullets,
    say) is not a real un-triaged item, so fenced lines are excluded before counting. An
    unclosed fence is reported back rather than silently blanked to EOF -- see
    fence_scan.py's docstring for why an INBOX.md count treats that risk the opposite way
    BACKLOG.md/CHANGELOG.md parsing does.
    """
    path = root / "INBOX.md"
    if not path.is_file():
        return None
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    if fence_scan:
        scan_lines, unclosed_at = fence_scan.strip_bullets_in_fences(lines)
    else:
        scan_lines, unclosed_at = lines, None
    count = sum(1 for ln in scan_lines if _BULLET_RE.match(ln) and not ln.lstrip().startswith("<!--"))
    return count, unclosed_at


def _rationale_record(root: Path) -> Path | None:
    """The project's rationale record, whatever it calls itself. None if it has none."""
    for candidate in ("docs/decisions.md", "docs/DECISIONS.md", "DECISIONS.md"):
        if (root / candidate).is_file():
            return root / candidate
    return None


def _mistakes_path() -> Path:
    import global_logs                  # `<config>/logs/MISTAKES.md` since v1.81.0 (B164)
    return global_logs.mistakes_path()


def _mtime_after(path: Path, when: float) -> bool | None:
    try:
        return path.stat().st_mtime >= when
    except OSError:
        return None


def _arrival(attrib: dict, with_sha: bool = True) -> str:
    """How the newest change that was NOT this session's arrived — for the detail line.

    Naming the verb is what turns "wrong" into "instructive": the receipt says the file
    moved by `pull --ff-only`, rather than silently declining to tick a step. `with_sha`
    is off where the caller already prints that sha.
    """
    for sha, subject in (attrib.get("window") or []):
        if not _authored_here(subject):
            verb = subject.split(":", 1)[0].strip() or "an unnamed git operation"
            return f"`{verb}`" + (f" ({sha[:8]})" if with_sha else "")
    return "a change from outside this session"


def _sweep_state(root: Path, base: dict | None, attrib: dict) -> tuple[str, str]:
    """(state, detail) from the cache step 8a refreshed. A cache error is `n/a`, never UNKNOWN."""
    import prs as prs_mod
    cached = prs_mod.cache(root)
    if cached.get("prs_error"):
        return "n/a", f"the PR list could not be fetched: {cached['prs_error']}"
    listed = cached.get("prs")
    if listed is None:
        return "n/a", "no PR list cached for this project (not GitHub, or never refreshed)"
    owed = prs_mod.due(root, listed)
    if owed:
        names = ", ".join(f"#{d['pr']['number']}" for d in owed[:5])
        return "skipped", f"{len(owed)} merged PR(s) still owe bookkeeping or cleanup: {names}"
    # "this session cleared some": CHANGELOG books a merge now that it did not at work start
    head = work_head(root, base, attrib) if base else ""
    if head and _changed_by_session(root, base, attrib, "CHANGELOG.md"):
        before = git(root, "show", f"{head}:CHANGELOG.md") or ""
        now = (root / "CHANGELOG.md").read_text(encoding="utf-8", errors="replace")
        booked = [p["number"] for p in prs_mod.merged_since(listed)
                  if prs_mod.booked(now, p) and not prs_mod.booked(before, p)]
        if booked:
            return "ran", "booked this session: " + ", ".join(f"#{n}" for n in booked)
    return "n/a", "no merged PR owes anything"


def steps(root: Path, base: dict | None, attrib: dict | None = None) -> dict:
    """Every step's state, measured. Never raises — this runs inside a hook path.

    `attrib` is `attribution()`'s result, passed in so `record()` computes it once. Left
    optional and keyword-only-by-convention so every existing caller keeps working. NOT
    memoised in a module dict: the test suite calls this twice on one fixture with a
    mutation in between, and a cache would serve the second call stale.
    """
    out: dict[str, dict] = {}

    def put(name, state, detail=""):
        out[name] = {"state": state, "detail": detail}

    # Gated on a baseline that can actually be measured against, not on `bool(base)` (B10).
    base = _usable(base)
    have_base = base is not None
    base_head = (base or {}).get("head") or ""
    base_at = float((base or {}).get("at") or 0)
    attrib = attribution(root, base) if attrib is None else attrib
    session_shas = attrib.get("commits")

    def tracked_step(name, filename, ran_detail, idle_detail, blind_detail):
        if not have_base:
            # The idle and pull branches below are CLAIMS about a comparison with the
            # session-start snapshot. With no snapshot there is no comparison to report.
            put(name, "unverifiable", NO_BASELINE)
            return
        state = _changed_by_session(root, base, attrib, filename)
        if state is None:
            put(name, "unverifiable", blind_detail)
        elif state:
            put(name, "ran", ran_detail)
        elif _changed(root, base, filename):
            # The whole of B122: content moved, but not by anything this session did.
            put(name, "skipped",
                f"{filename} changed since session start, but the change arrived by "
                f"{_arrival(attrib)} — not from this session")
        else:
            put(name, "skipped", idle_detail)

    # --- step 7: the rewrite the whole wrap exists for -------------------------------
    tracked_step("next_rewrite", "NEXT.md",
                 "NEXT.md rewritten here this session",
                 "NEXT.md is byte-identical to session start",
                 "no HEAD reflog above the baseline — cannot tell a rewrite from a pull")

    # --- step 2: the CHANGELOG entry ---------------------------------------------------
    tracked_step("changelog", "CHANGELOG.md",
                 "CHANGELOG.md written here this session",
                 "CHANGELOG.md untouched",
                 "no CHANGELOG.md, or no HEAD reflog above the baseline")
    # B35: a blank CHANGELOG.md created this session (`ensure_project_files.py --create`)
    # hashes as "written here", but it holds no entry, and the step is the entry.
    if out["changelog"]["state"] == "ran":
        try:
            import backlog_file
            empty = backlog_file._changelog_unreadable_reason(root) == "empty"
        except Exception:
            empty = False
        if empty:
            put("changelog", "skipped",
                "CHANGELOG.md was written this session but holds no dated entry")

    # --- step 4: the commit --------------------------------------------------------------
    head = git(root, "rev-parse", "HEAD") or ""
    if not head:
        put("commit", "unverifiable", "not a git repo, or no commits yet")
    elif not have_base:
        put("commit", "unverifiable", NO_BASELINE)
    elif session_shas is None:
        put("commit", "unverifiable",
            "this checkout keeps no HEAD reflog, so a commit cannot be told from a pull")
    elif session_shas:
        put("commit", "ran",
            f"commit {session_shas[0][:8]} created here this session"
            + (f" (+{len(session_shas) - 1} more)" if len(session_shas) > 1 else ""))
    elif head != base_head:
        # HEAD moved and none of it was ours. This sentence IS the bug, printed.
        put("commit", "skipped",
            f"HEAD moved {base_head[:8]} -> {head[:8]} by {_arrival(attrib, False)}, "
            f"not by a commit from this session")
    else:
        put("commit", "skipped", f"HEAD unchanged at {head[:8]} since session start")

    # --- step 1b: no merged PR left unbooked (B157, D72) --------------------------------
    try:
        put("branch_sweep", *_sweep_state(root, base, attrib))
    except Exception:
        put("branch_sweep", "n/a", "not measured: the PR cache or local git could not be read")

    # --- step 3: every queue item's brief resolves --------------------------------------
    checked, missing = _queue_briefs(root)
    if not checked:
        put("briefs", "n/a", "no brief links in the Queue to check")
    elif missing:
        put("briefs", "skipped",
            "%d brief link(s) point at a missing file: %s" % (len(missing), ", ".join(missing[:3])))
    else:
        put("briefs", "ran", f"{checked} brief link(s) resolve")

    # --- step 8: INBOX drained -----------------------------------------------------------
    inbox_result = _inbox_bullets(root)
    if inbox_result is None:
        put("inbox", "n/a", "no INBOX.md in this project")
    else:
        bullets, unclosed_at = inbox_result
        if unclosed_at is not None:
            # An unclosed fence means bullets past that point were NOT counted, so this
            # step cannot be certified `ran` no matter what the (incomplete) count reads —
            # doing so would be exactly B15's bug one level up: a silently wrong "drained".
            put("inbox", "skipped",
                f"INBOX.md has an unclosed fence starting at line {unclosed_at} — bullets "
                "after it were not counted, so this cannot be measured as drained; "
                "check the file by hand")
        else:
            put("inbox", "ran" if bullets == 0 else "skipped",
                "INBOX.md is empty" if bullets == 0 else f"{bullets} un-triaged bullet(s) remain")
    # B100/D84: a backlog item that arrived with no tier is an inbox bullet by another route.
    # Only the RECENT ones count (the ones the orientation lists), so a stale backlog in a
    # repo nobody has groomed cannot hold every wrap at OPEN.
    try:
        import backlog_file
        untri = backlog_file.untriaged(backlog_file.parse(root))[0]
    except Exception:
        untri = []
    if untri:
        ids = ", ".join(f"B{i['n']}" for i in untri[:8]) + (" …" if len(untri) > 8 else "")
        prev = out.get("inbox") or {"state": "n/a"}
        note = f"{len(untri)} backlog item(s) with no model/effort/attendance: {ids}"
        put("inbox", "skipped",
            note if prev["state"] in ("n/a", "ran") else f"{prev['detail']}; {note}")

    # --- step 5b: the wrap marker --------------------------------------------------------
    try:
        marked = (root / WRAP_MARKER_REL).read_text(encoding="utf-8").split()[0]
    except (OSError, IndexError):
        marked = ""
    if not head:
        put("marker", "unverifiable", "no HEAD to compare the marker against")
    elif not marked:
        put("marker", "skipped", "no .claude/.last_wrap")
    elif marked != head:
        put("marker", "skipped", f".last_wrap is {marked[:8]}, HEAD is {head[:8]}")
    elif not have_base:
        # "stamped this session" is a claim about WHEN, and `base_at` is the only clock this
        # tool has. Without it a matching sha may be inherited -- the hole the branch below
        # closes when it can (B10: no positive claims about comparisons never made).
        put("marker", "unverifiable",
            f".last_wrap == HEAD ({head[:8]}), but with no session-start baseline it cannot "
            f"be told whether it was stamped this session or inherited")
    elif _mtime_after(root / WRAP_MARKER_REL, base_at) is False:
        # An INHERITED marker: it names the right sha but was written before this session
        # began, which is the hole B122's last paragraph describes. An honest wrap always
        # rewrites the marker during the session, so this can never cause a false `skipped`.
        put("marker", "skipped",
            f".last_wrap == HEAD ({head[:8]}) but was written before this session started "
            f"— inherited from an earlier one, not stamped here")
    else:
        put("marker", "ran", f".last_wrap == HEAD ({head[:8]}), stamped this session")

    # --- step 2a: the rationale record (conditional) ------------------------------------
    record = _rationale_record(root)
    if record is None:
        put("decisions", "n/a", "this project has no rationale record")
    elif not have_base:
        put("decisions", "unverifiable", NO_BASELINE)
    else:
        # mtime alone greens on a pull — the rationale record is tracked and routinely
        # pulled — so conjoin it with git's attribution, same as the tracked files above.
        touched = _mtime_after(record, base_at)
        try:
            rel = str(record.relative_to(root)).replace("\\", "/")
        except ValueError:
            rel = record.name
        paths = attrib.get("paths")
        ours = None if paths is None else rel in paths
        if ours is None:
            put("decisions", "unverifiable",
                f"{record.name} exists but this checkout keeps no HEAD reflog")
        else:
            put("decisions", "ran" if (touched and ours) else "n/a",
                f"{record.name} written here this session" if (touched and ours)
                else f"{record.name} untouched — legitimate when no decision was made")

    # --- step 6a: MISTAKES.md (conditional) ----------------------------------------------
    # Deliberately still mtime-only, unlike every check above. `~/.claude/logs/MISTAKES.md` lives
    # OUTSIDE the repo, so no `git pull` can touch it and B122 cannot reach here — mtime is
    # not a weak signal here, it is the only signal there is.
    mistakes = _mistakes_path()
    if not have_base:
        put("mistakes", "unverifiable", NO_BASELINE)
    elif not mistakes.is_file():
        # Measurably not appended to — the plugin creates this file on every machine, so
        # its absence is a fact, not a blind spot. Distinct from the unreadable case below:
        # collapsing the two would be the same "one value, two opposite states" defect this
        # file exists to catch.
        put("mistakes", "n/a", "no MISTAKES.md on this machine yet")
    else:
        touched = _mtime_after(mistakes, base_at)
        if touched is None:
            put("mistakes", "unverifiable", "MISTAKES.md exists but could not be read")
        else:
            put("mistakes", "ran" if touched else "n/a",
                "MISTAKES.md appended this session" if touched
                else "MISTAKES.md untouched — legitimate when nothing went wrong")

    for name, why in UNVERIFIABLE.items():
        put(name, "unverifiable", why)

    return out


def measurements(root: Path, base: dict | None, held: bool = False,
                 attrib: dict | None = None) -> dict:
    """Facts that already have their own tool. Quoted into the receipt, never re-derived.

    Only `push_check.py` (B86) qualifies. It answers a question this receipt needs, at a
    point in the procedure that has already happened when the receipt is recorded (step 5),
    and it has its own carefully-reasoned `CANNOT_CHECK` reason codes — re-implementing it
    here would be a second, inevitably-divergent copy of a check this repo has already
    argued out once.

    `held` IS REQUIRED, AND IT IS NOT A GUESS THE TOOL CAN MAKE
    ------------------------------------------------------------
    `push_check` answers ONE question: *did a stop-before-push hold?* Its `ALERT` means
    "HEAD moved this wrap and nothing is ahead of origin, so something pushed the work
    without being asked". After an ORDINARY wrap that pushed on purpose, that is exactly the
    state — HEAD moved, ahead is 0 — so calling it unconditionally makes every successful
    wrap print `something pushed the work without being asked`. Caught 2026-09-06 in this
    file's own first live run, one commit after it shipped.

    That is the alarm-fatigue failure this repo already knows by name and which
    `push_check.py`'s own docstring warns about for `ahead == 0`: a warning that fires in a
    benign common state gets read as normal and skipped, which destroys the alarm for the
    case that matters. Whether the push was INTENDED is not visible in git; only the caller
    knows. So the wrap declares it (`--record --held` on the `AFK` stop path), and the
    default records the counts as plain facts with no verdict attached.

    `archive_offer.py` deliberately does NOT belong in here, even though B87 names it as
    the model to copy. Step 10 runs AFTER the receipt is recorded, so every receipt would
    freeze an `archive` reading of `NEVER_ASKED` — true at the instant it was taken, wrong
    within a minute, and signed into a receipt id as though it were settled. A value that
    is nearly always the same is a value that trains them to skip the line. It stays what it
    already is: a live check run at verdict time, printed beside the token and outside the
    id (see `advisory()`).
    """
    out: dict[str, str] = {}
    if held:
        try:
            import push_check
            # `since` is what separates push_check's two readings of `ahead == 0` — "this
            # wrap committed nothing" from "something pushed it unasked".
            #
            # NOT the raw baseline head: after a pull that is the PRE-pull sha, so
            # push_check sees "HEAD moved" and can fire its `ALERT` — *something pushed the
            # work without being asked* — on a session that committed nothing (B122, same
            # family). `work_head()` is where this session actually started working.
            result = push_check.check(root, since=work_head(root, base, attrib) or None)
            out["push"] = f"{result.get('status', '?')} — {result.get('message', '')}"
        except Exception:
            out["push"] = "CANNOT_CHECK — push_check unavailable in this checkout"
        return out
    branch = git(root, "rev-parse", "--abbrev-ref", "HEAD") or "?"
    counts = git(root, "rev-list", "--left-right", "--count", f"origin/{branch}...HEAD")
    parts = counts.split() if counts else []
    if len(parts) == 2 and all(x.lstrip("-").isdigit() for x in parts):
        out["push"] = (f"behind {parts[0]}, ahead {parts[1]} against origin/{branch} "
                       f"(counts only — no stop was declared, so nothing is asserted about "
                       f"whether a push was intended)")
    else:
        out["push"] = (f"CANNOT_CHECK — no origin/{branch} ref in this checkout, so the "
                       f"push position cannot be read")
    return out


def advisory(root: Path) -> str:
    """The archive-offer state, read LIVE. Printed beside the token, never inside the id."""
    try:
        import archive_offer
        if archive_offer.pending(root):
            return "PENDING — a declined archive offer is still outstanding"
        if not archive_offer.asked_marker_used(root):
            return "NONE — no outstanding archive offer for the current HEAD"
        if archive_offer.asked_at_head(root):
            return "NONE — asked and resolved at the current HEAD"
        return "NEVER_ASKED — no record step 10 ran for this HEAD"
    except Exception:
        return "CANNOT_CHECK — archive_offer unavailable in this checkout"


# ----------------------------------------------------------------------------- verdict

def _receipt_path(root: Path) -> Path | None:
    directory = state_dir(root)
    return None if directory is None else directory / RECEIPT_NAME


def last_receipt(root: Path) -> dict | None:
    path = _receipt_path(root)
    if path is None:
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def receipt_used(root: Path) -> bool:
    """Whether this project has EVER recorded a receipt.

    Gates every "no cairn" complaint, exactly the way `archive_offer.asked_marker_used()`
    gates `NEVER_ASKED`. Without it, every project that has ever wrapped would be told, at
    its very next session, that its last wrap left no receipt — true, useless, and the
    alarm-fatigue failure this repo already knows by name.
    """
    path = _receipt_path(root)
    return path is not None and path.is_file()


def _receipt_id(body: dict) -> str:
    payload = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:12]


def _nothing_to_wrap(root: Path, base: dict | None, attrib: dict | None = None) -> bool:
    """True when there is genuinely nothing a wrap would do.

    Deliberately strict, and deliberately measured against THIS SESSION's baseline rather
    than against the last receipt alone: "wrapped two sessions ago and nothing has moved"
    is exactly the state both false reports were made in, so a verdict that cannot see the
    current session's own activity would reproduce the bug it exists to catch.

    This was B122's SECOND consumer of the two contaminated signals, and the one place the
    fix loosens a verdict: a session that pulled and did nothing now reads `NOT DUE` rather
    than `OPEN`. That is the correct answer — nothing happened here that this session owes a
    wrap for, and the pulled commits carry the other machine's receipt. Inherited-but-
    unwrapped commits stay covered by `session_orientation._left_behind_warning`,
    `reentry_state.uses_wrap_ritual` and `orientation_line`.
    """
    if git(root, "rev-parse", "HEAD") is None:
        return False
    changes = dirty_paths(root)
    if changes is None or changes:
        return False
    base = _usable(base)
    if base is None:
        return False                    # cannot see this session's activity — never claim
    attrib = attribution(root, base) if attrib is None else attrib
    if attrib.get("commits") is None or attrib.get("paths") is None:
        return False                    # blind: never claim `NOT DUE` while it cannot see
    if attrib["commits"]:
        return False                    # THIS session committed; something is owed a wrap
    for name in TRACKED:
        if _changed_by_session(root, base, attrib, name):
            return False
    return True


def verdict(root: Path, base: dict | None, step_states: dict,
            attrib: dict | None = None) -> tuple[str, list[str]]:
    """(`SET` | `NOT DUE` | `OPEN` | `UNKNOWN`, reasons). All four come from here, or none do.

    `OPEN` and `UNKNOWN` are the two halves of what used to be one answer (B2), and the
    ORDER of the two tests below is the whole guarantee. Once a baseline exists, `skipped` —
    measured absent — is checked FIRST, so a wrap that both skipped a step and could not
    measure another still reads `OPEN`. `UNKNOWN` is reachable only when NOTHING was measured skipped and something
    could not be measured at all: the apparatus is missing, not the work.

    That ordering is what stops `UNKNOWN` becoming the soft landing an incomplete wrap gets.
    Do not reverse it, and do not fold `unverifiable` back into `OPEN` "to be safe" — an
    `OPEN` that cries wolf teaches the reader to discount the `OPEN` that does not, which is
    the failure the verdict exists to prevent.

    WITH NO USABLE BASELINE THE ANSWER IS `UNKNOWN`, BEFORE ANYTHING ELSE IS LOOKED AT (B10).
    `OPEN` means "a wrap was owed and part of it was not done"; the baseline is what measures
    "owed", so without one a stale marker left by an earlier session is indistinguishable from
    one this session forgot. The steps that were still measurable (marker, inbox, briefs) are
    not dropped -- they follow `NO_BASELINE_REASON` in the reasons, worded as current state.
    This test comes FIRST and returns only `UNKNOWN`, so `step_states` cannot talk a
    no-baseline session into `SET` or `NOT DUE` however they read: that is the direction B10's
    own rejected fix (a lazy stamp inside `--record`) would have gone wrong in.
    """
    if _usable(base) is None:
        gaps = [f"{n}: {step_states[n]['detail']} (current state; with no baseline this "
                f"cannot be attributed to this session)"
                for n in REQUIRED if step_states.get(n, {}).get("state") == "skipped"]
        return "UNKNOWN", [NO_BASELINE_REASON] + gaps
    if _nothing_to_wrap(root, base, attrib):
        return "NOT DUE", ["no commits, no file changes and a clean tree since session start"]
    skipped = [name for name in REQUIRED if step_states.get(name, {}).get("state") == "skipped"]
    blind = [name for name in REQUIRED
             if step_states.get(name, {}).get("state") == "unverifiable"]
    if skipped:
        return "OPEN", [f"{n}: {step_states[n]['detail']}" for n in skipped]
    if blind:
        return "UNKNOWN", [f"{n}: {step_states[n]['detail']}" for n in blind]
    return "SET", []


def _token(state: str, receipt_id: str = "") -> str:
    return f"{STEM} {state}" + (f" · {receipt_id}" if receipt_id else "")


def record(root: Path, session: str = "", held: bool = False) -> dict:
    """Compute everything, write the receipt, return it. The wrap's final measurement.

    `held=True` only on the `AFK` stop path, where the wrap committed locally and deliberately
    did NOT push — see `measurements()` for why this cannot be inferred.
    """
    session = session or session_id()
    base = _usable(baseline(root, session))
    attrib = attribution(root, base)
    step_states = steps(root, base, attrib)
    state, reasons = verdict(root, base, step_states, attrib)
    body = {
        "schema": SCHEMA,
        "at": time.time(),
        "head": git(root, "rev-parse", "HEAD") or "",
        "branch": git(root, "rev-parse", "--abbrev-ref", "HEAD") or "",
        "session": session,
        "verdict": state,
        "reasons": reasons,
        "steps": step_states,
        "measurements": measurements(root, base, held, attrib),
        "held": held,
        "baseline": bool(base),
        # Was git's own attribution readable? A fact about HOW the measurement was taken,
        # so it belongs inside the signature, alongside `baseline` which it mirrors.
        "attributed": attrib.get("paths") is not None,
        "attribution_reason": attrib.get("reason") or "",
    }
    body["id"] = _receipt_id(body)
    # Added AFTER the id is minted, on purpose: the archive offer is read live at verdict
    # time and must never be signed into the receipt. See `measurements()`.
    body["advisory"] = advisory(root)
    # Also after the id, and for a different reason: `baseline` (a bool) is already signed
    # above, so this adds no new fact to the signature -- it only makes the one that
    # diagnosed B134 in a single line READABLE. Nothing was looking at it.
    body["baseline_at"] = float((base or {}).get("at") or 0)
    path = _receipt_path(root)
    if path is not None:
        try:
            path.write_text(json.dumps(body, indent=1), encoding="utf-8")
        except OSError:
            pass
    return body


def verify(root: Path, receipt_id: str) -> tuple[bool, str]:
    """Does `receipt_id` name a receipt actually on disk, for the current HEAD?"""
    data = last_receipt(root)
    if data is None:
        return False, "no receipt has ever been recorded for this project"
    stored = data.get("id") or ""
    if stored != receipt_id:
        return False, (f"no receipt with id {receipt_id} — the most recent is {stored} "
                       f"({data.get('verdict', '?')})")
    head = git(root, "rev-parse", "HEAD") or ""
    if head and data.get("head") and data["head"] != head:
        return False, (f"receipt {receipt_id} is real but was recorded at "
                       f"{str(data['head'])[:8]}; HEAD is now {head[:8]}")
    return True, (f"receipt {receipt_id} verified — {data.get('verdict')} at "
                  f"{time.strftime('%Y-%m-%d %H:%M', time.localtime(float(data.get('at', 0))))}")


def orientation_line(root: Path, with_level: bool = False):
    """One line for the SessionStart box, or None when there is nothing worth saying.

    Silent unless this project has recorded at least one receipt (`receipt_used`) — the
    same opt-in discipline as everywhere else in this plugin. A project that has never
    used the mechanism is never nagged about not using it.

    `with_level=True` returns `(line, alarm)` instead (B6, v1.75.0). `alarm` is False for
    the lines that say nothing went wrong -- `UNKNOWN` (unmeasured is not unfinished, and
    the rules call relaying it as `OPEN` a bug) and "HEAD arrived by a pull" -- so the
    orientation can print them without the "DID NOT FINISH CLEANLY" box.
    """
    line, alarm = _orientation_line(root)
    if with_level:
        return (line, alarm) if line else None
    return line


def _orientation_line(root: Path) -> tuple[str | None, bool]:
    if not receipt_used(root):
        return None, False
    data = last_receipt(root)
    if data is None:
        return None, False
    head = git(root, "rev-parse", "HEAD") or ""
    when = time.strftime("%Y-%m-%d %H:%M", time.localtime(float(data.get("at", 0))))
    state = data.get("verdict", "?")
    if state == "UNKNOWN":
        # NOT "did not wrap" (B2). The previous session may have wrapped perfectly; what the
        # receipt records is that it could not be measured from where that session stood.
        # Saying otherwise here would reintroduce the cry-wolf the fourth verdict removed.
        # The cause is read off the receipt, not assumed (B10): "from where it was started"
        # was wrong for a `--resume` in the project itself, and for a blind reflog.
        why = ("it had no session-start baseline here" if data.get("baseline") is False
               else "its steps could not be measured")
        return (f"Last {STEM}: UNKNOWN at {when} — the previous session's wrap could not be "
                f"measured ({why}), so whether it ran is unrecorded."), False
    # B140: `NOT DUE` is a session that correctly had nothing to wrap -- as clean as `SET`.
    # It used to fall into the branch below and read "did not record a completed wrap".
    if state not in ("SET", "NOT DUE"):
        return (f"Last {STEM}: {state} at {when} — the previous session did not record a "
                f"completed wrap."), True
    if head and data.get("head") and data["head"] != head:
        # Third place B122 reached: HEAD moving is not the same as commits being made here.
        # A pull AFTER a wrap used to print "commits after a wrap are not covered by it" at
        # a session that had committed nothing. Same primitive, anchored on the receipt.
        window = _reflog_window(root, {"head": data["head"]})
        if window is not None and not any(_authored_here(s) for _, s in window):
            return (f"Last {STEM} {state} at {when} ({str(data['head'])[:8]}); HEAD is now "
                    f"{head[:8]}, which arrived by {_arrival({'window': window})} — nothing "
                    f"has been committed here since."), False
        return (f"Last {STEM} {state} at {when} ({str(data['head'])[:8]}), but HEAD has moved "
                f"since — commits after a wrap are not covered by it."), True
    return None, False


# --------------------------------------------------------------------------------- CLI

def _common_dir(top: Path) -> Path | None:
    out = git(top, "rev-parse", "--git-common-dir")
    if not out:
        return None
    p = Path(out)
    return (p if p.is_absolute() else top / p).resolve()


def shell_worktree(root: Path, cwd: Path | None = None) -> Path:
    """`root`, moved into the git WORKTREE the shell stands in when that is another worktree
    of the same repository (B136). Otherwise `root` unchanged.

    `project_root()` answers with the session's root, which for a session that started in the
    main checkout and works in a worktree is the main checkout. HEAD, the reflog and
    `.claude/.last_wrap` are per worktree, so the receipt then measured a checkout this session
    did not commit in: the marker read SKIP after a correct stamp in the worktree, and the
    steps were credited to the main checkout's `merge origin/main`.

    Only a worktree of the SAME repository is followed. A shell in an unrelated repo keeps the
    session's root: that is B2's foreign-root case, not this one. The session-start baseline
    was stamped for the session's root, so a moved receipt usually has none and reads
    `UNKNOWN`. That is the honest answer: a measurement of the wrong checkout read `OPEN`.
    """
    here = toplevel(cwd if cwd is not None else Path.cwd())
    there = toplevel(root)
    if here is None or there is None or here == there:
        return root
    mine, theirs = _common_dir(here), _common_dir(there)
    if mine is None or mine != theirs:
        return root
    try:
        return here / Path(root).resolve().relative_to(there)
    except ValueError:
        return here


def _print_receipt(body: dict, root: Path | None = None) -> None:
    # Say it FIRST, not in a footnote. Three of the six REQUIRED steps are measured against a
    # baseline the SessionStart hook writes, keyed to the session id -- so a run without one
    # CANNOT answer them, and the table below is eight `?` rows that look like a broken tool
    # rather than a wrong place to stand. Measured twice on 2026-09-08: the same `--check` was
    # pasted from a PowerShell prompt on two machines, read as a result both times, and it was
    # not one.
    #
    # B2 -- there are TWO ways to have no baseline and they have opposite remedies, and this
    # note used to assert the first for both: "a plain terminal does not have [a session id]"
    # is simply false of a real in-session wrap run from a parent directory, which is the case
    # B2 was filed on. One message for two opposite states is the defect this whole file
    # exists to catch, so the cause is now read off the session id rather than assumed.
    #
    # B10 -- and a THIRD way, which this note used to misname as the second: a `--resume` or a
    # crash-restart in the project itself, where SessionStart never stamped for this session id.
    # B141 -- not "never ran": hooks.json runs SessionStart on `startup|resume`, so a resume
    # DOES stamp. What leaves this id without one is a stamp under a different id.
    # The note is also now the ONLY place the missing baseline is stated: the rows point back at
    # it, and the attribution line and the reason that would repeat it are not printed.
    no_base = (body.get("baseline") is False if "baseline" in body else
               (body.get("attributed") is False
                and "baseline" in (body.get("attribution_reason") or "")))
    if no_base:
        where = f" for {root}" if root is not None else ""
        print()
        print("  NOTE: no session-start baseline, so this tool cannot tell whether a wrap was")
        print("  owed or whether it ran. The verdict is UNKNOWN, never OPEN or SET, and each")
        print("  `?` row below that says so is this same fact. A missing measurement, not a")
        print("  failure.")
        if body.get("session"):
            print(f"  This process HAS a session id ({body['session'][:24]}), but no usable")
            print(f"  baseline was stamped{where}. A baseline is written at SessionStart, for")
            print("  the directory the session started in. Either this session")
            print("  started somewhere else, or SessionStart stamped this project under a")
            print("  different session id (a --resume or a crash-restart can do that).")
            print("  The wrap may have run in full, and this tool cannot say either way.")
        else:
            print("  The baseline is keyed to the session id, which a plain terminal does not")
            print("  have. Run this from INSIDE a Claude Code session to get a real answer.")
    order = list(REQUIRED) + list(CONDITIONAL) + list(UNVERIFIABLE)
    glyph = {"ran": "ran ", "skipped": "SKIP", "n/a": "n/a ", "unverifiable": "  ? "}
    for name in order:
        info = body["steps"].get(name)
        if not info:
            continue
        print(f"  [{glyph.get(info['state'], '  ? ')}] {name:<15} {info['detail']}")
    print()
    for key, value in body.get("measurements", {}).items():
        print(f"  {key:<17} {value}")
    # B134 — the tracked steps are only as good as WHEN this was taken, and that was
    # invisible: a baseline silently re-stamped mid-session made a real rewrite read
    # `byte-identical to session start`. Stated, not judged against a threshold — a
    # session-start baseline is normally the oldest thing in the session, and anyone
    # reading a surprising SKIP can now see in one line whether it is.
    if body.get("baseline_at"):
        stamped = time.strftime("%H:%M:%S", time.localtime(body["baseline_at"]))
        age = max(0, int((body.get("at", time.time()) - body["baseline_at"]) / 60))
        print(f"  {'baseline':<17} stamped {stamped}, {age}m before this receipt")
    if body.get("advisory"):
        print(f"  {'archive':<17} {body['advisory']}   (live, not part of the id)")
    # Printed only when there is something to say: without a HEAD reflog, a pull and a
    # commit are indistinguishable and the steps above degrade to `unverifiable` (B122).
    if body.get("attributed") is False and not no_base:
        why = body.get("attribution_reason") or "cause not recorded"
        print(f"  {'attribution':<17} UNAVAILABLE — {why}, so a pull cannot be told from a commit")
    print()
    if body["verdict"] != "SET":
        reasons = [r for r in body.get("reasons", [])
                   if not (no_base and r == NO_BASELINE_REASON)]
        for reason in reasons:
            print(f"  ! {reason}")
        if reasons:
            print()
    print(_token(body["verdict"], body["id"]))


def main(argv: list[str] | None = None) -> int:
    try:                                # Windows consoles default to cp1252 and would
        sys.stdout.reconfigure(encoding="utf-8")   # mangle the em-dashes below (B33).
    except Exception:                   # Inside main(), never at import: this module is
        pass                            # imported BY a hook, and reconfiguring another
                                        # program's stdout as a side effect of import is
                                        # not this file's business.
    args = (argv if argv is not None else sys.argv[1:])
    session_root = project_root()
    root = shell_worktree(session_root)
    if root != session_root and args:
        print(f"receipt root: {root} — the worktree this shell is in, not the session's "
              f"{session_root} (B136)")
    if not args:
        print("usage: wrap_receipt.py --record [--held] | --check [--held] | "
              "--verify <id> | --stamp-baseline")
        return 2
    if args[0] == "--stamp-baseline":
        # The one legitimate re-stamp (B134): an operator asking explicitly. Say whether it
        # REPLACED an existing one -- overwriting a real session-start snapshot is how a
        # genuine rewrite comes to read `byte-identical to session start`.
        had = baseline(root) is not None
        wrote = stamp_baseline(root, force=True)
        if wrote and had:
            print("baseline REPLACED — the previous session-start snapshot for this session "
                  "is gone, so steps measured against it now compare to right now")
        elif wrote:
            print("baseline stamped")
        else:
            print("no baseline written (no session id, or no writable state dir) — "
                  "the receipt will report `unverifiable`, never a guess")
        return 0
    if args[0] == "--record":
        body = record(root, held="--held" in args)
        _print_receipt(body, root)
        return 0 if body["verdict"] in ("SET", "NOT DUE") else 1
    if args[0] == "--check":
        base = _usable(baseline(root))
        attrib = attribution(root, base)
        step_states = steps(root, base, attrib)
        state, reasons = verdict(root, base, step_states, attrib)
        # `session` carried here too, though `--check` mints no id: the printer's NOTE reads it
        # to tell "no session at all" from "a session that started elsewhere" (B2), and `--check`
        # from a foreign root is the commoner of the two ways to meet that question.
        body = {"steps": step_states, "verdict": state, "reasons": reasons,
                "session": session_id(),
                "baseline": base is not None,
                "measurements": measurements(root, base, "--held" in args, attrib),
                "attributed": attrib.get("paths") is not None,
                "attribution_reason": attrib.get("reason") or "",
                "advisory": advisory(root), "id": ""}
        _print_receipt(body, root)
        print("  (--check does not record; only --record emits a receipt id)")
        return 0 if state in ("SET", "NOT DUE") else 1
    if args[0] == "--verify":
        if len(args) < 2:
            print("usage: wrap_receipt.py --verify <id>")
            return 2
        ok, message = verify(root, args[1])
        print(("OK — " if ok else "FAILED — ") + message)
        return 0 if ok else 1
    print("usage: wrap_receipt.py --record [--held] | --check [--held] | "
              "--verify <id> | --stamp-baseline")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
